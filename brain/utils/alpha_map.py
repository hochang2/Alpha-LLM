"""
alpha_map.py — Alpha research coverage map: what we've tested vs what's available.

Cross-references docs/brain_datafields.csv (2646 available fields, with WorldQuant-wide
competition/coverage metadata) against our own Supabase history (alphas, experiments,
worldquant_results, submitted) to answer:

  - Which Brain fields/categories have WE actually used, and with what results?
  - Which high-opportunity (high coverage, low external competition) categories
    have we not touched at all?

Field usage is extracted from `alphas.expression` by tokenizing on word boundaries
and intersecting with the known field-id set (verified: zero collisions with
brain_operators.csv operator names, so this is safe without an AST parser).

Run: python brain/utils/alpha_map.py           (digest only — refresh the CSVs)
    python brain/utils/alpha_map.py --plot     (also regenerate the PNG charts)
Output (always):
    docs/alpha_map_category.csv        — category-level rollup (fields available vs used, pass rate, opportunity)
    docs/alpha_map_fields.csv          — field-level detail, only fields we've actually used
    docs/alpha_map_dataset.csv         — dataset-level rollup, one level below category
    docs/alpha_map_candidates.csv      — unused, high-opportunity fields per category (next-batch shortlist)
    docs/alpha_map_rework.csv          — fields tried >=3x with 0 PASS (avoid reusing as-is)
    docs/alpha_map_submitted.csv       — full expression + categories for every alpha submitted to the portfolio
    docs/alpha_map_hypothesis_tags.csv     — bounded, one row per knowledge_tags.py tag: does this
                                              economic mechanism actually pass in this dataset (aggregate, incl. exhausted)
    docs/alpha_map_hypothesis_frontier.csv — one row per currently-actionable hypothesis (promising/
                                              exploring/unexplored). Exhausted hypotheses (>=3 tries, 0 PASS)
                                              drop out of this file and live only in the tag aggregate above,
                                              so it stays bounded as batches accumulate — full history is a
                                              deliberate drill-down via lineage.py, not part of this digest.
Output (only with --plot):
    ml/reports/alpha_map.png            — coverage bar chart + submitted-combo strip + tested-field card list
    ml/reports/alpha_submitted_tree.png — dendrogram: root -> category -> submitted alpha -> fields used

The CSVs are the daily research digest — cheap to regenerate (no plotting), and
meant to be read by Claude (not just a human) at the start of a research session,
before designing new alpha candidates. The PNGs are for on-demand human review
only and are never produced unless --plot is passed explicitly.
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from db import _get_client, SUPABASE_ENABLED

DATAFIELDS_CSV = Path(__file__).resolve().parent.parent.parent / "docs" / "brain_datafields.csv"
DOCS_DIR       = Path(__file__).resolve().parent.parent.parent / "docs"
REPORTS_DIR    = Path(__file__).resolve().parent.parent.parent / "ml" / "reports"

FIELD_TOKEN_RE = re.compile(r"[a-zA-Z_][a-zA-Z0-9_]*")


def load_fields() -> pd.DataFrame:
    df = pd.read_csv(DATAFIELDS_CSV)
    df["alphaCount"] = pd.to_numeric(df["alphaCount"], errors="coerce").fillna(0)
    df["userCount"]  = pd.to_numeric(df["userCount"],  errors="coerce").fillna(0)
    df["coverage"]   = pd.to_numeric(df["coverage"],   errors="coerce").fillna(0)
    df["opportunity"] = df["coverage"] / (df["alphaCount"] + 1)
    return df


def fetch_our_history() -> pd.DataFrame:
    """One row per (alpha, experiment, result), with submitted flag."""
    sb = _get_client()

    alphas = sb.table("alphas").select("id,expression").execute().data
    experiments = sb.table("experiments").select("id,alpha_id,decay,neutralization").execute().data
    results = sb.table("worldquant_results") \
        .select("experiment_id,brain_alpha_id,sharpe,fitness,passed,fail_reason").execute().data
    submitted_ids = {r["brain_alpha_id"] for r in sb.table("submitted").select("brain_alpha_id").execute().data}

    alpha_by_id = {a["id"]: a["expression"] for a in alphas}
    exp_to_alpha = {e["id"]: e["alpha_id"] for e in experiments}

    rows = []
    for r in results:
        exp_id = r["experiment_id"]
        alpha_id = exp_to_alpha.get(exp_id)
        expr = alpha_by_id.get(alpha_id)
        if expr is None:
            continue
        rows.append({
            "alpha_id":       alpha_id,
            "expression":     expr,
            "brain_alpha_id": r.get("brain_alpha_id"),
            "sharpe":         r.get("sharpe"),
            "fitness":        r.get("fitness"),
            "passed":         r.get("passed"),
            "fail_reason":    r.get("fail_reason"),
            "submitted":      r.get("brain_alpha_id") in submitted_ids,
        })
    return pd.DataFrame(rows)


def extract_fields(expression: str, field_ids: set) -> set:
    tokens = set(FIELD_TOKEN_RE.findall(expression))
    return tokens & field_ids


def build_field_usage(history: pd.DataFrame, field_ids: set) -> pd.DataFrame:
    """One row per (field, experiment result) — a field used in N expressions gets N rows."""
    recs = []
    for _, row in history.iterrows():
        used = extract_fields(row["expression"], field_ids)
        for f in used:
            recs.append({
                "field_id": f,
                "sharpe":   row["sharpe"],
                "fitness":  row["fitness"],
                "passed":   row["passed"] == "PASS",
                "submitted": row["submitted"],
            })
    return pd.DataFrame(recs)


def category_rollup(fields_df: pd.DataFrame, usage_df: pd.DataFrame) -> pd.DataFrame:
    used_field_ids = set(usage_df["field_id"]) if not usage_df.empty else set()
    fields_df = fields_df.copy()
    fields_df["used_by_us"] = fields_df["id"].isin(used_field_ids)

    cat_meta = fields_df.groupby("category_name").agg(
        n_fields_total   = ("id", "count"),
        n_fields_used    = ("used_by_us", "sum"),
        avg_coverage     = ("coverage", "mean"),
        avg_alpha_ct     = ("alphaCount", "mean"),
        avg_opportunity  = ("opportunity", "mean"),
    )
    cat_meta["our_coverage_pct"] = (cat_meta["n_fields_used"] / cat_meta["n_fields_total"] * 100).round(2)

    if not usage_df.empty:
        field_to_cat = fields_df.set_index("id")["category_name"]
        usage_df = usage_df.copy()
        usage_df["category_name"] = usage_df["field_id"].map(field_to_cat)
        cat_results = usage_df.groupby("category_name").agg(
            n_experiments = ("field_id", "count"),
            n_pass        = ("passed", "sum"),
            n_submitted   = ("submitted", "sum"),
            best_sharpe   = ("sharpe", "max"),
            best_fitness  = ("fitness", "max"),
        )
        cat_meta = cat_meta.join(cat_results, how="left")
    else:
        for c in ["n_experiments", "n_pass", "n_submitted", "best_sharpe", "best_fitness"]:
            cat_meta[c] = 0

    cat_meta[["n_experiments", "n_pass", "n_submitted"]] = \
        cat_meta[["n_experiments", "n_pass", "n_submitted"]].fillna(0).astype(int)
    cat_meta["pass_rate"] = (cat_meta["n_pass"] / cat_meta["n_experiments"].replace(0, pd.NA) * 100).round(1)

    return cat_meta.sort_values("avg_opportunity", ascending=False)


def field_detail(fields_df: pd.DataFrame, usage_df: pd.DataFrame) -> pd.DataFrame:
    if usage_df.empty:
        return pd.DataFrame()
    agg = usage_df.groupby("field_id").agg(
        n_experiments = ("field_id", "count"),
        n_pass        = ("passed", "sum"),
        n_submitted   = ("submitted", "sum"),
        best_sharpe   = ("sharpe", "max"),
        best_fitness  = ("fitness", "max"),
    ).reset_index()
    meta = fields_df[["id", "description", "category_name", "dataset_name", "coverage", "alphaCount", "opportunity"]]
    out = agg.merge(meta, left_on="field_id", right_on="id", how="left").drop(columns=["id"])
    return out.sort_values("n_experiments", ascending=False)


def dataset_rollup(fields_df: pd.DataFrame, usage_df: pd.DataFrame) -> pd.DataFrame:
    """One level below category — splits e.g. Fundamental into 'Fundamental Data' vs 'Footnotes'."""
    used_field_ids = set(usage_df["field_id"]) if not usage_df.empty else set()
    fields_df = fields_df.copy()
    fields_df["used_by_us"] = fields_df["id"].isin(used_field_ids)

    meta = fields_df.groupby(["category_name", "dataset_name"]).agg(
        n_fields_total  = ("id", "count"),
        n_fields_used   = ("used_by_us", "sum"),
        avg_coverage    = ("coverage", "mean"),
        avg_alpha_ct    = ("alphaCount", "mean"),
        avg_opportunity = ("opportunity", "mean"),
    )
    meta["our_coverage_pct"] = (meta["n_fields_used"] / meta["n_fields_total"] * 100).round(2)

    if not usage_df.empty:
        field_to_ds = fields_df.set_index("id")[["category_name", "dataset_name"]]
        u = usage_df.join(field_to_ds, on="field_id")
        ds_results = u.groupby(["category_name", "dataset_name"]).agg(
            n_experiments = ("field_id", "count"),
            n_pass        = ("passed", "sum"),
            n_submitted   = ("submitted", "sum"),
            best_sharpe   = ("sharpe", "max"),
        )
        meta = meta.join(ds_results, how="left")
    else:
        for c in ["n_experiments", "n_pass", "n_submitted", "best_sharpe"]:
            meta[c] = 0

    meta[["n_experiments", "n_pass", "n_submitted"]] = \
        meta[["n_experiments", "n_pass", "n_submitted"]].fillna(0).astype(int)
    meta["pass_rate"] = (meta["n_pass"] / meta["n_experiments"].replace(0, pd.NA) * 100).round(1)

    return meta.sort_values(["category_name", "avg_opportunity"], ascending=[True, False])


def candidate_fields(fields_df: pd.DataFrame, usage_df: pd.DataFrame, per_category: int = 8) -> pd.DataFrame:
    """Unused, directly-usable (MATRIX) fields ranked by opportunity within each category —
    a shortlist to pull from when designing the next alphas.py batch."""
    used_field_ids = set(usage_df["field_id"]) if not usage_df.empty else set()
    mask = (~fields_df["id"].isin(used_field_ids)) & (fields_df["type"] == "MATRIX") & (fields_df["coverage"] > 0.3)
    cand = fields_df[mask].copy()
    cand = cand.sort_values(["category_name", "opportunity"], ascending=[True, False])
    top = cand.groupby("category_name").head(per_category)
    return top[["category_name", "dataset_name", "id", "description", "coverage", "alphaCount", "opportunity"]]


def rework_fields(fields_df: pd.DataFrame, usage_df: pd.DataFrame, min_experiments: int = 3) -> pd.DataFrame:
    """Fields we've tried repeatedly with zero PASS — signals 'change approach', not 'reuse as-is'."""
    if usage_df.empty:
        return pd.DataFrame()
    agg = usage_df.groupby("field_id").agg(
        n_experiments = ("field_id", "count"),
        n_pass        = ("passed", "sum"),
    ).reset_index()
    stuck = agg[(agg["n_experiments"] >= min_experiments) & (agg["n_pass"] == 0)]
    meta = fields_df[["id", "description", "category_name", "dataset_name"]]
    out = stuck.merge(meta, left_on="field_id", right_on="id", how="left").drop(columns=["id"])
    return out.sort_values("n_experiments", ascending=False)


def submitted_detail(fields_df: pd.DataFrame, field_ids: set, history: pd.DataFrame) -> pd.DataFrame:
    """Every alpha actually submitted to the portfolio, with its full (often
    compound, multi-category) expression and the categories it draws on —
    the thing the field-level card list can't show on its own."""
    if history.empty:
        return pd.DataFrame()
    sb = _get_client()
    sub_rows = sb.table("submitted").select("brain_alpha_id,self_corr_value,submitted_by").execute().data
    if not sub_rows:
        return pd.DataFrame()
    sub_df = pd.DataFrame(sub_rows)

    hist_sub = history[history["submitted"]].drop_duplicates(subset=["brain_alpha_id"])
    merged = hist_sub.merge(sub_df, on="brain_alpha_id", how="left")
    if merged.empty:
        return pd.DataFrame()

    field_to_cat = fields_df.set_index("id")["category_name"]

    def cats_for(expr: str) -> str:
        used = extract_fields(expr, field_ids)
        cats = sorted({field_to_cat.get(f) for f in used if f in field_to_cat.index})
        return " + ".join(cats) if cats else "—"

    merged["categories"] = merged["expression"].apply(cats_for)
    cols = ["brain_alpha_id", "expression", "categories", "sharpe", "fitness", "self_corr_value", "submitted_by"]
    return merged[cols].sort_values("sharpe", ascending=False)


# ── Hypothesis rollup: is this economic mechanism actually working here? ──────────
#
# Mirrors the field-level pattern above (fetch -> rollup) but joins through
# hypotheses/hypothesis_tags/alphas.hypothesis_id instead of expression-token
# extraction. See the "Scalability" note in the design: this must stay bounded as
# batches accumulate, so exhausted hypotheses (classified via the same _classify()
# used for fields, below) are folded into the tag aggregate only, never listed
# individually in the frontier CSV.

def fetch_hypotheses() -> pd.DataFrame:
    """One row per registered hypothesis, tags attached as a list column."""
    sb = _get_client()
    hyps = sb.table("hypotheses") \
        .select("id,key,batch_label,observation,knowledge_text,justification").execute().data
    if not hyps:
        return pd.DataFrame()
    hyp_tags = sb.table("hypothesis_tags").select("hypothesis_id,tag").execute().data
    tags_by_hyp = defaultdict(list)
    for t in hyp_tags:
        tags_by_hyp[t["hypothesis_id"]].append(t["tag"])
    for h in hyps:
        h["tags"] = tags_by_hyp.get(h["id"], [])
    return pd.DataFrame(hyps)


def fetch_hypothesis_results() -> pd.DataFrame:
    """One row per (hypothesis, experiment result), via alphas.hypothesis_id."""
    sb = _get_client()
    alphas = sb.table("alphas").select("id,hypothesis_id").execute().data
    experiments = sb.table("experiments").select("id,alpha_id").execute().data
    results = sb.table("worldquant_results").select("experiment_id,sharpe,fitness,passed").execute().data

    hyp_by_alpha = {a["id"]: a["hypothesis_id"] for a in alphas if a.get("hypothesis_id")}
    exp_to_alpha = {e["id"]: e["alpha_id"] for e in experiments}

    rows = []
    for r in results:
        hyp_id = hyp_by_alpha.get(exp_to_alpha.get(r["experiment_id"]))
        if hyp_id is None:
            continue
        rows.append({
            "hypothesis_id": hyp_id,
            "sharpe":  r.get("sharpe"),
            "fitness": r.get("fitness"),
            "passed":  r.get("passed") == "PASS",
        })
    return pd.DataFrame(rows)


def hypothesis_detail(hyps: pd.DataFrame, results: pd.DataFrame) -> pd.DataFrame:
    """One row per hypothesis: n_experiments/n_pass + status bucket, full text attached.
    Status reuses _classify() (defined below) so a hypothesis is judged by the exact
    same pass/warning/rework bar as a field, plus 'untested' for 0-experiment rows
    (freshly registered, batch still running)."""
    if hyps.empty:
        return pd.DataFrame()
    if results.empty:
        agg = pd.DataFrame(columns=["hypothesis_id", "n_experiments", "n_pass", "best_sharpe", "best_fitness"])
    else:
        agg = results.groupby("hypothesis_id").agg(
            n_experiments = ("hypothesis_id", "count"),
            n_pass        = ("passed", "sum"),
            best_sharpe   = ("sharpe", "max"),
            best_fitness  = ("fitness", "max"),
        ).reset_index()

    out = hyps.merge(agg, left_on="id", right_on="hypothesis_id", how="left")
    out[["n_experiments", "n_pass"]] = out[["n_experiments", "n_pass"]].fillna(0).astype(int)
    out["status"] = out.apply(
        lambda r: "untested" if r["n_experiments"] == 0 else _classify(r["n_pass"], r["n_experiments"]),
        axis=1,
    )
    out["pass_rate"] = (out["n_pass"] / out["n_experiments"].replace(0, pd.NA) * 100).round(1)
    return out


_HYPOTHESIS_STATUS_LABEL = {"pass": "promising", "warning": "exploring", "untested": "unexplored", "rework": "exhausted"}


def hypothesis_frontier(detail: pd.DataFrame) -> pd.DataFrame:
    """Currently-actionable hypotheses only. Exhausted ones (status == 'rework', i.e.
    >=3 tries with 0 PASS) are dropped here — they still count in hypothesis_tag_rollup(),
    just not with their own row, which is what keeps this file bounded over time."""
    if detail.empty:
        return detail
    frontier = detail[detail["status"] != "rework"].copy()
    frontier["status"] = frontier["status"].map(_HYPOTHESIS_STATUS_LABEL)
    frontier["tags"] = frontier["tags"].apply(lambda t: ", ".join(t) if isinstance(t, list) else t)
    cols = ["key", "status", "tags", "n_experiments", "n_pass", "pass_rate", "best_sharpe",
            "best_fitness", "batch_label", "observation", "knowledge_text", "justification"]
    return frontier[cols].sort_values(["status", "best_sharpe"], ascending=[True, False])


def hypothesis_tag_rollup(detail: pd.DataFrame) -> pd.DataFrame:
    """Bounded to ~len(KNOWLEDGE_TAGS) rows regardless of how many batches have run.
    This is the 'does this economic theory actually work in this dataset' table —
    covers exhausted hypotheses too, but only in aggregate (n_exhausted count)."""
    if detail.empty:
        return pd.DataFrame()
    exploded = detail.explode("tags").rename(columns={"tags": "tag"})
    exploded = exploded[exploded["tag"].notna()]
    if exploded.empty:
        return pd.DataFrame()

    agg = exploded.groupby("tag").agg(
        n_hypotheses  = ("key", "nunique"),
        n_experiments = ("n_experiments", "sum"),
        n_pass        = ("n_pass", "sum"),
        best_sharpe   = ("best_sharpe", "max"),
        avg_sharpe    = ("best_sharpe", "mean"),
    ).reset_index()
    n_exhausted = exploded[exploded["status"] == "rework"].groupby("tag")["key"].nunique()
    agg = agg.merge(n_exhausted.rename("n_exhausted"), on="tag", how="left")
    agg["n_exhausted"] = agg["n_exhausted"].fillna(0).astype(int)
    agg["avg_sharpe"] = agg["avg_sharpe"].round(3)
    agg["pass_rate"] = (agg["n_pass"] / agg["n_experiments"].replace(0, pd.NA) * 100).round(1)
    return agg.sort_values("pass_rate", ascending=False)


# ── Report view: coverage bar chart (top) + tested-field card list (bottom) ──

_SEQ_BLUE = "#2a78d6"   # sequential hue — magnitude only, same color on every bar

# Only "pass" and "rework" get individual cards — those are the two states worth
# a name-level look. "warning" (tried a couple times, no verdict yet) and
# "untested" both fold into a single grouped count per category instead, so the
# card list stays roughly the same size as the team runs more batches, rather
# than growing one card per field tried.
_STATUS = {
    "pass":         {"fill": "#0ca30c", "text": "#ffffff", "label": "PASS at least once"},
    "warning":      {"fill": "#fbd88a", "text": "#0b0b0b", "label": "Tried <3x, 0 PASS (grouped)"},
    "rework":       {"fill": "#d03b3b", "text": "#ffffff", "label": "Tried ≥3x, 0 PASS — needs rework"},
    "untested":     {"fill": "#e5e4dd", "text": "#52514e", "label": "Not yet tried"},
}


def _classify(n_pass: int, n_experiments: int) -> str:
    if n_pass > 0:
        return "pass"
    if n_experiments >= 3:
        return "rework"
    return "warning"


def _draw_label(ax, xc: float, yc: float, text: str, width_in: float,
                 fontsize: float, color: str, weight: str = "normal") -> None:
    """Draw text centered at (xc, yc) in an axes whose data units equal inches;
    truncate with an ellipsis (or skip below ~3 chars of room) so a box never
    overflows its neighbor."""
    max_chars = int(width_in / (0.0072 * fontsize))
    if max_chars < 3:
        return
    if len(text) > max_chars:
        text = text[: max_chars - 1].rstrip() + "…"
    ax.text(xc, yc, text, ha="center", va="center", fontsize=fontsize, color=color, fontweight=weight)


def _chip_width(*lines: str, char_w: float = 0.062, pad: float = 0.16, min_w: float = 0.9) -> float:
    longest = max((len(t) for t in lines), default=0)
    return max(min_w, longest * char_w + pad * 2)


# Categorical hues for category-combination identity, assigned in this fixed
# order (biggest combo first) — shared between the compact combo strip in
# plot_report and the full plot_submitted_tree so the same combo always gets
# the same color across both charts.
_CAT_HUES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948"]


def _combo_order(submitted_df: pd.DataFrame) -> list:
    """Distinct category-combination labels among submitted alphas, biggest group
    first (ties keep first-appearance order, which is sharpe-descending)."""
    if submitted_df.empty:
        return []
    counts = {}
    for label in submitted_df["categories"]:
        counts[label] = counts.get(label, 0) + 1
    return sorted(counts, key=lambda g: -counts[g])


def plot_report(cat_meta: pd.DataFrame, fdet: pd.DataFrame, submitted_df: pd.DataFrame, out_path: Path):
    """Three-part report: a sorted horizontal bar chart of category coverage,
    a compact strip of the category-combinations currently submitted to the
    portfolio (a teaser, not the full breakdown — see plot_submitted_tree for
    that), and a per-category card list of the fields we've actually tested
    (colored by test outcome, PASS/rework shown individually — everything
    else grouped so this stays readable as more batches run). Chosen over a
    tiled tree map because the real data here is only 7 categories and a few
    dozen tested fields — a table/list reads far better than thousands of
    forced tiny tiles for that shape of data.
    """
    order = cat_meta.sort_values("our_coverage_pct", ascending=True)  # ascending so top bar = highest in barh
    cats = order.index.tolist()
    n_cat = len(cats)

    fig_w = 20
    left_in, right_in = 1.75, 0.5
    content_w = fig_w - left_in - right_in

    # ── bar panel sizing ──
    bar_h_in = 3.6 + 0.35 * n_cat

    # ── dry-run chip wrap to size the list panel ──
    pad_l, pad_r = 0.25, 0.25
    chip_gap, row_h, row_gap = 0.14, 0.62, 0.14
    header_h = 0.4
    section_gap = 0.22
    usable_w = content_w - pad_l - pad_r

    order_desc = cat_meta.sort_values("our_coverage_pct", ascending=False)
    section_heights = {}
    section_chip_rows = {}
    for cat, crow in order_desc.iterrows():
        cat_fields = fdet[fdet["category_name"] == cat].sort_values("n_experiments", ascending=False) \
            if not fdet.empty else fdet
        n_untested = int(crow["n_fields_total"]) - int(crow["n_fields_used"])
        chips = []
        n_no_signal = 0
        for _, fr in cat_fields.iterrows():
            status = _classify(int(fr["n_pass"]), int(fr["n_experiments"]))
            if status == "warning":
                n_no_signal += 1
                continue
            sub = f"{int(fr['n_experiments'])}x · {int(fr['n_pass'])} pass"
            w = _chip_width(str(fr["field_id"]), sub, min_w=0.95)
            chips.append((str(fr["field_id"]), sub, status, w))
        if n_no_signal > 0:
            label = f"+{n_no_signal} tried, no signal"
            chips.append((label, "", "warning", _chip_width(label, min_w=1.3)))
        if n_untested > 0:
            label = f"+{n_untested} untested"
            chips.append((label, "", "untested", _chip_width(label, min_w=1.1)))

        rows, cur_row, cur_w = [], [], 0.0
        for chip in chips:
            w = chip[3]
            if cur_row and cur_w + chip_gap + w > usable_w:
                rows.append(cur_row)
                cur_row, cur_w = [], 0.0
            cur_row.append(chip)
            cur_w += (chip_gap if cur_row[:-1] else 0) + w
        if cur_row:
            rows.append(cur_row)

        section_chip_rows[cat] = rows
        section_heights[cat] = header_h + len(rows) * row_h + max(len(rows) - 1, 0) * row_gap

    list_h_in = sum(section_heights.values()) + section_gap * (n_cat - 1) + 0.3

    # ── compound-alpha combo strip sizing: a compact teaser row under the bar
    # chart showing which category combinations are currently submitted — full
    # per-alpha breakdown lives in plot_submitted_tree, this is just "what exists".
    combo_order = _combo_order(submitted_df)
    combo_counts = {}
    for label in submitted_df["categories"] if not submitted_df.empty else []:
        combo_counts[label] = combo_counts.get(label, 0) + 1

    combo_header_h, combo_row_h, combo_row_gap, combo_chip_gap = 0.36, 0.52, 0.12, 0.16
    combo_texts = {label: f"{label}  ·  {combo_counts[label]} alpha" + ("s" if combo_counts[label] != 1 else "")
                   for label in combo_order}
    combo_rows, cur_row, cur_w = [], [], 0.0
    for label in combo_order:
        w = _chip_width(combo_texts[label], char_w=0.072, pad=0.22, min_w=1.4)
        if cur_row and cur_w + combo_chip_gap + w > usable_w:
            combo_rows.append(cur_row)
            cur_row, cur_w = [], 0.0
        cur_row.append((label, w))
        cur_w += (combo_chip_gap if cur_row[:-1] else 0) + w
    if cur_row:
        combo_rows.append(cur_row)
    combo_h_in = combo_header_h + (max(len(combo_rows), 1)) * combo_row_h + \
        max(len(combo_rows) - 1, 0) * combo_row_gap + 0.15

    top_margin_in, gap_in, gap2_in, bottom_margin_in = 0.95, 0.45, 0.35, 0.3
    fig_h = top_margin_in + bar_h_in + gap_in + combo_h_in + gap2_in + list_h_in + bottom_margin_in

    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#fcfcfb")

    # ── top panel: coverage bar chart ──
    ax_bar = fig.add_axes([left_in / fig_w, (fig_h - top_margin_in - bar_h_in) / fig_h,
                            content_w / fig_w, bar_h_in / fig_h])
    y_pos = range(n_cat)
    bar_vals = order["our_coverage_pct"].tolist()
    ax_bar.barh(y_pos, bar_vals, height=0.58, color=_SEQ_BLUE, edgecolor="none", zorder=3)
    ax_bar.set_yticks(list(y_pos))
    ax_bar.set_yticklabels(cats, fontsize=12, fontweight="bold", color="#0b0b0b")
    ax_bar.set_xlim(0, max(bar_vals) * 1.4)
    ax_bar.set_xticks([])
    for spine in ax_bar.spines.values():
        spine.set_visible(False)
    ax_bar.tick_params(left=False)
    max_val = max(bar_vals) or 1
    for y, cat in zip(y_pos, cats):
        row = cat_meta.loc[cat]
        n_used, n_tot = int(row["n_fields_used"]), int(row["n_fields_total"])
        pct = row["our_coverage_pct"]
        n_exp, n_pass = int(row["n_experiments"]), int(row["n_pass"])
        pass_rate = row["pass_rate"]
        # "submitted" is a per-alpha fact, not a per-category one (a submitted alpha
        # is usually compound, spanning several categories' fields) — so it's counted
        # honestly once, in the "Submitted to Portfolio" section below, not split here.
        pass_txt = f" · {pass_rate:.0f}% pass" if pd.notna(pass_rate) else ""
        ax_bar.text(pct + max_val * 0.035, y, f"{n_used}/{n_tot} fields ({pct:.1f}%)",
                    va="center", ha="left", fontsize=10.5, fontweight="bold", color="#0b0b0b")
        ax_bar.text(pct + max_val * 0.035, y - 0.30, f"{n_exp} sims{pass_txt}",
                    va="center", ha="left", fontsize=8.5, color="#898781")

    fig.text(left_in / fig_w, (fig_h - 0.42) / fig_h, "Alpha Research Map",
              fontsize=19, fontweight="bold", color="#0b0b0b", va="top")
    total_used = int(fdet["field_id"].nunique()) if not fdet.empty else 0
    total_fields = int(cat_meta["n_fields_total"].sum())
    fig.text(left_in / fig_w, (fig_h - 0.72) / fig_h,
              f"Bar = share of each category's Brain fields we've ever used in an expression — "
              f"{total_used} / {total_fields} fields tested overall ({total_used / total_fields * 100:.1f}%)",
              fontsize=10.5, color="#52514e", va="top")

    # ── combo strip panel: which category combinations are currently submitted ──
    list_bottom_in = bottom_margin_in
    combo_bottom_in = list_bottom_in + list_h_in + gap2_in
    ax_combo = fig.add_axes([left_in / fig_w, combo_bottom_in / fig_h, content_w / fig_w, combo_h_in / fig_h])
    ax_combo.set_xlim(0, content_w)
    ax_combo.set_ylim(0, combo_h_in)
    ax_combo.axis("off")

    y_cur = combo_h_in - combo_header_h
    n_submitted = len(submitted_df)
    header_txt = f"Submitted Combinations ({n_submitted} alpha" + ("s" if n_submitted != 1 else "") + \
        (f", {len(combo_order)} combo" + ("s" if len(combo_order) != 1 else "") if combo_order else "") + ")"
    ax_combo.text(pad_l, y_cur + combo_header_h * 0.35, header_txt,
                  fontsize=12.5, fontweight="bold", color="#0b0b0b")
    ax_combo.text(content_w - pad_r, y_cur + combo_header_h * 0.35, "full breakdown: alpha_submitted_tree.png",
                  fontsize=8.5, color="#898781", ha="right")
    ax_combo.hlines(y_cur + 0.06, pad_l, content_w - pad_r, color="#e1e0d9", linewidth=1)

    if not combo_order:
        ax_combo.text(pad_l, y_cur - combo_row_h * 0.5, "No alphas submitted yet.",
                      fontsize=9.5, color="#898781", va="center")
    else:
        for row in combo_rows:
            x_cur = pad_l
            y0 = y_cur - combo_row_h
            for label, w in row:
                hue = _CAT_HUES[combo_order.index(label) % len(_CAT_HUES)]
                box = FancyBboxPatch((x_cur, y0), w, combo_row_h,
                                      boxstyle="round,pad=0,rounding_size=0.08",
                                      facecolor=hue, edgecolor="none", linewidth=0, zorder=2)
                ax_combo.add_patch(box)
                _draw_label(ax_combo, x_cur + w / 2, y0 + combo_row_h / 2, combo_texts[label],
                            w - 0.16, 9, "#ffffff", weight="bold")
                x_cur += w + combo_chip_gap
            y_cur -= combo_row_h + combo_row_gap

    # ── bottom panel: tested-field card list, grouped by category ──
    ax_list = fig.add_axes([left_in / fig_w, list_bottom_in / fig_h, content_w / fig_w, list_h_in / fig_h])
    ax_list.set_xlim(0, content_w)
    ax_list.set_ylim(0, list_h_in)
    ax_list.axis("off")

    y_cur = list_h_in
    for cat, crow in order_desc.iterrows():
        rows = section_chip_rows[cat]
        y_cur -= header_h
        n_used, n_tot = int(crow["n_fields_used"]), int(crow["n_fields_total"])
        ax_list.text(pad_l, y_cur + header_h * 0.35, cat, fontsize=12.5, fontweight="bold", color="#0b0b0b")
        ax_list.text(pad_l + len(cat) * 0.105 + 0.15, y_cur + header_h * 0.35,
                     f"({n_used}/{n_tot} fields tested)", fontsize=9.5, color="#898781")
        ax_list.hlines(y_cur + 0.06, pad_l, content_w - pad_r, color="#e1e0d9", linewidth=1)

        for row_chips in rows:
            x_cur = pad_l
            y0 = y_cur - row_h
            for label, sub, status, w in row_chips:
                st = _STATUS[status]
                box = FancyBboxPatch((x_cur, y0), w, row_h,
                                      boxstyle="round,pad=0,rounding_size=0.06",
                                      facecolor=st["fill"], edgecolor="#fcfcfb", linewidth=1.0, zorder=2)
                ax_list.add_patch(box)
                if sub:
                    _draw_label(ax_list, x_cur + w / 2, y0 + row_h * 0.66, label, w - 0.12, 8.5,
                                st["text"], weight="bold")
                    _draw_label(ax_list, x_cur + w / 2, y0 + row_h * 0.27, sub, w - 0.12, 7.3,
                                st["text"])
                else:
                    _draw_label(ax_list, x_cur + w / 2, y0 + row_h * 0.5, label, w - 0.12, 8.5,
                                st["text"], weight="bold")
                x_cur += w + chip_gap
            y_cur -= row_h + row_gap
        y_cur += row_gap  # undo trailing gap from loop
        y_cur -= section_gap

    # legend (drawn in the gap between the bar chart and the list)
    ax_leg = fig.add_axes([left_in / fig_w, (list_bottom_in + list_h_in) / fig_h, content_w / fig_w, 0.01])
    ax_leg.axis("off")
    ax_leg.set_xlim(0, content_w)
    ax_leg.set_ylim(0, 1)
    lx = 0.0
    for key in ["pass", "warning", "rework", "untested"]:
        st = _STATUS[key]
        ax_leg.add_patch(plt.Rectangle((lx, 0.0), 0.16, 1.0, facecolor=st["fill"], edgecolor="none", clip_on=False))
        ax_leg.text(lx + 0.22, 0.5, st["label"], fontsize=9.5, color="#0b0b0b", va="center", clip_on=False)
        lx += 0.22 + len(st["label"]) * 0.075 + 0.45

    plt.savefig(out_path, dpi=150, facecolor="#fcfcfb")
    plt.close()


# ── Submitted-alpha tree: root -> category -> alpha -> fields used ──
# A real dendrogram rather than a card list, so the compound (multi-field)
# structure of each submitted alpha reads directly as branches instead of a
# text blob. Each alpha gets its own copy of the field leaves it uses (no
# shared/merged nodes across alphas) — that keeps this a strict tree instead
# of a DAG layout problem, which is the right tradeoff while every submitted
# alpha so far sits in a single category. A genuinely cross-category compound
# alpha would need a different (graph, not tree) layout — fine to defer since
# the team flagged that compound-alpha combinatorics may cap this approach
# anyway as more get submitted.


def _elbow(ax, x0, y0, x1, y1, color="#c3c2b7", lw=1.3):
    xm = (x0 + x1) / 2
    ax.plot([x0, xm, xm, x1], [y0, y0, y1, y1], color=color, linewidth=lw, zorder=1, solid_capstyle="round")


def plot_submitted_tree(fields_df: pd.DataFrame, field_ids: set, submitted_df: pd.DataFrame, out_path: Path):
    """Left-to-right dendrogram of every alpha submitted to the portfolio:
    root -> category group -> alpha -> the fields its expression uses.
    """
    if submitted_df.empty:
        fig = plt.figure(figsize=(8, 2), facecolor="#fcfcfb")
        fig.text(0.05, 0.6, "Submitted Alpha Tree", fontsize=16, fontweight="bold", color="#0b0b0b")
        fig.text(0.05, 0.3, "No alphas submitted yet.", fontsize=10.5, color="#898781")
        plt.savefig(out_path, dpi=150, facecolor="#fcfcfb")
        plt.close()
        return

    field_to_cat = fields_df.set_index("id")["category_name"]

    groups = {}  # category label -> list of (alpha_row, [field_ids])
    for _, r in submitted_df.iterrows():
        used = sorted(extract_fields(r["expression"], field_ids))
        groups.setdefault(r["categories"], []).append((r, used))
    # same ordering (and therefore hue assignment) as the combo strip in plot_report
    group_names = _combo_order(submitted_df)

    # ── sizing (1 data unit = 1 inch) ──
    leaf_h, leaf_gap = 0.32, 0.08
    min_alpha_h, alpha_gap = 0.72, 0.24
    min_cat_h, cat_gap = 0.9, 0.45
    root_w, alpha_w = 2.6, 4.4
    col_gap = 0.6

    # category box width must fit the longest group label ("Fundamental + Option +
    # Price Volume" and similar compound-category joins can run well past a fixed
    # width) — size it to content, bold-weight-aware, capped so a pathological
    # all-category combo still falls back to _draw_label's own ellipsis-truncation.
    cat_w = min(5.4, max(2.7, max((_chip_width(g, char_w=0.078, pad=0.22, min_w=0) for g in group_names), default=2.7)))

    all_leaf_labels = {f for fields in groups.values() for _, fs in fields for f in fs}
    leaf_w = min(2.3, max((_chip_width(f) for f in all_leaf_labels), default=1.2))

    x_root_l = 0.3
    x_root_r = x_root_l + root_w
    x_cat_l = x_root_r + col_gap
    x_cat_r = x_cat_l + cat_w
    x_alpha_l = x_cat_r + col_gap
    x_alpha_r = x_alpha_l + alpha_w
    x_leaf_l = x_alpha_r + col_gap
    x_leaf_r = x_leaf_l + leaf_w
    fig_w = x_leaf_r + 0.4

    # pass 1: bottom-up sizing per group / per alpha
    group_layout = []
    for gname in group_names:
        alphas = groups[gname]
        alpha_blocks = []
        for r, fs in alphas:
            n_leaves = max(len(fs), 1)
            leaf_block_h = n_leaves * leaf_h + (n_leaves - 1) * leaf_gap
            block_h = max(leaf_block_h, min_alpha_h)
            alpha_blocks.append((r, fs, block_h, leaf_block_h))
        cat_h = sum(b[2] for b in alpha_blocks) + alpha_gap * (len(alpha_blocks) - 1)
        cat_h = max(cat_h, min_cat_h)
        group_layout.append((gname, alpha_blocks, cat_h))

    total_h = sum(g[2] for g in group_layout) + cat_gap * (len(group_layout) - 1)
    fig_h = total_h + 1.1

    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#fcfcfb")
    top_pad = fig_h - 0.75
    ax = fig.add_axes([0, (0.35) / fig_h, 1, top_pad / fig_h])
    ax.set_xlim(0, fig_w)
    ax.set_ylim(0, top_pad)
    ax.axis("off")

    fig.text(0.3 / fig_w, (fig_h - 0.35) / fig_h, "Submitted Alpha Tree",
              fontsize=17, fontweight="bold", color="#0b0b0b", va="top")
    fig.text(0.3 / fig_w, (fig_h - 0.62) / fig_h,
              f"{len(submitted_df)} alphas actually submitted to the portfolio, broken down to the fields each one uses",
              fontsize=10, color="#52514e", va="top")

    # pass 2: assign y-centers top-down, then draw
    y_cur = top_pad
    cat_centers = []
    for gi, (gname, alpha_blocks, cat_h) in enumerate(group_layout):
        cat_top = y_cur
        hue = _CAT_HUES[gi % len(_CAT_HUES)]
        alpha_centers = []
        for r, fs, block_h, leaf_block_h in alpha_blocks:
            block_top = y_cur
            a_cy = block_top - block_h / 2
            # leaves, centered within the block
            n_leaves = max(len(fs), 1)
            ly = block_top - (block_h - leaf_block_h) / 2
            for f in fs:
                leaf_cy = ly - leaf_h / 2
                box = FancyBboxPatch((x_leaf_l, leaf_cy - leaf_h / 2), leaf_w, leaf_h,
                                      boxstyle="round,pad=0,rounding_size=0.05",
                                      facecolor="#e5e4dd", edgecolor="#fcfcfb", linewidth=0.8, zorder=2)
                ax.add_patch(box)
                _draw_label(ax, x_leaf_l + leaf_w / 2, leaf_cy, f, leaf_w - 0.1, 8.2, "#52514e", weight="bold")
                _elbow(ax, x_alpha_r, a_cy, x_leaf_l, leaf_cy)
                ly -= leaf_h + leaf_gap
            if not fs:
                _elbow(ax, x_alpha_r, a_cy, x_leaf_l, a_cy)
                _draw_label(ax, x_leaf_l + leaf_w / 2, a_cy, "(no fields parsed)", leaf_w - 0.1, 7.5, "#898781")

            # alpha node
            abox_h = min(min_alpha_h, block_h)
            abox = FancyBboxPatch((x_alpha_l, a_cy - abox_h / 2), alpha_w, abox_h,
                                   boxstyle="round,pad=0,rounding_size=0.07",
                                   facecolor="#f2f6fc", edgecolor=hue, linewidth=1.4, zorder=2)
            ax.add_patch(abox)
            self_corr = r.get("self_corr_value")
            corr_txt = f" · SelfCorr {self_corr:.2f}" if pd.notna(self_corr) else ""
            by_txt = f" · {r['submitted_by']}" if pd.notna(r.get("submitted_by")) else ""
            _draw_label(ax, x_alpha_l + alpha_w / 2, a_cy + abox_h * 0.20, str(r["brain_alpha_id"]),
                        alpha_w - 0.2, 10, "#0b0b0b", weight="bold")
            _draw_label(ax, x_alpha_l + alpha_w / 2, a_cy - abox_h * 0.22,
                        f"Sharpe {r['sharpe']:.2f} · Fitness {r['fitness']:.2f}{corr_txt}{by_txt}",
                        alpha_w - 0.2, 8, "#52514e")

            alpha_centers.append(a_cy)
            y_cur -= block_h + alpha_gap
        y_cur += alpha_gap
        cat_bottom = y_cur
        cat_cy = (cat_top + cat_bottom) / 2

        cbox = FancyBboxPatch((x_cat_l, cat_cy - 0.45), cat_w, 0.9,
                               boxstyle="round,pad=0,rounding_size=0.08",
                               facecolor=hue, edgecolor="none", linewidth=0, zorder=2)
        ax.add_patch(cbox)
        _draw_label(ax, x_cat_l + cat_w / 2, cat_cy + 0.16, gname, cat_w - 0.2, 10.5, "#ffffff", weight="bold")
        _draw_label(ax, x_cat_l + cat_w / 2, cat_cy - 0.18, f"{len(alpha_blocks)} alpha" + ("s" if len(alpha_blocks) != 1 else ""),
                    cat_w - 0.2, 8.5, "#ffffff")

        for a_cy in alpha_centers:
            _elbow(ax, x_cat_r, cat_cy, x_alpha_l, a_cy)

        cat_centers.append(cat_cy)
        y_cur -= cat_gap

    root_cy = top_pad / 2
    rbox = FancyBboxPatch((x_root_l, root_cy - 0.45), root_w, 0.9,
                           boxstyle="round,pad=0,rounding_size=0.08",
                           facecolor="#0b0b0b", edgecolor="none", linewidth=0, zorder=2)
    ax.add_patch(rbox)
    _draw_label(ax, x_root_l + root_w / 2, root_cy + 0.16, "Submitted Alphas", root_w - 0.2, 10.5, "#ffffff", weight="bold")
    _draw_label(ax, x_root_l + root_w / 2, root_cy - 0.18, f"{len(submitted_df)} total", root_w - 0.2, 8.5, "#ffffff")

    for cat_cy in cat_centers:
        _elbow(ax, x_root_r, root_cy, x_cat_l, cat_cy)

    plt.savefig(out_path, dpi=150, facecolor="#fcfcfb")
    plt.close()


def main():
    if not SUPABASE_ENABLED:
        print("[!] SUPABASE_URL / SUPABASE_KEY not set in brain/.env")
        sys.exit(1)

    print("Loading brain_datafields.csv ...")
    fields_df = load_fields()
    field_ids = set(fields_df["id"])
    print(f"  {len(fields_df)} fields total")

    print("Fetching our Brain history from Supabase ...")
    history = fetch_our_history()
    print(f"  {len(history)} experiment results across {history['alpha_id'].nunique()} alphas")

    usage_df = build_field_usage(history, field_ids)
    print(f"  {usage_df['field_id'].nunique() if not usage_df.empty else 0} distinct fields used by us")

    cat_meta = category_rollup(fields_df, usage_df)
    cat_path = DOCS_DIR / "alpha_map_category.csv"
    cat_meta.to_csv(cat_path)
    print(f"  Saved: {cat_path}")

    fdet = field_detail(fields_df, usage_df)
    field_path = DOCS_DIR / "alpha_map_fields.csv"
    fdet.to_csv(field_path, index=False)
    print(f"  Saved: {field_path}")

    ds_meta = dataset_rollup(fields_df, usage_df)
    ds_path = DOCS_DIR / "alpha_map_dataset.csv"
    ds_meta.to_csv(ds_path)
    print(f"  Saved: {ds_path}")

    cand = candidate_fields(fields_df, usage_df)
    cand_path = DOCS_DIR / "alpha_map_candidates.csv"
    cand.to_csv(cand_path, index=False)
    print(f"  Saved: {cand_path}")

    rework = rework_fields(fields_df, usage_df)
    rework_path = DOCS_DIR / "alpha_map_rework.csv"
    rework.to_csv(rework_path, index=False)
    print(f"  Saved: {rework_path}")

    submitted = submitted_detail(fields_df, field_ids, history)
    submitted_path = DOCS_DIR / "alpha_map_submitted.csv"
    submitted.to_csv(submitted_path, index=False)
    print(f"  Saved: {submitted_path}")

    print("Fetching hypothesis history from Supabase ...")
    try:
        hyps    = fetch_hypotheses()
        hresult = fetch_hypothesis_results()
        hdetail = hypothesis_detail(hyps, hresult)

        frontier = hypothesis_frontier(hdetail)
        frontier_path = DOCS_DIR / "alpha_map_hypothesis_frontier.csv"
        frontier.to_csv(frontier_path, index=False)
        print(f"  Saved: {frontier_path}  ({len(frontier)} actionable hypotheses)")

        tag_rollup = hypothesis_tag_rollup(hdetail)
        tag_path = DOCS_DIR / "alpha_map_hypothesis_tags.csv"
        tag_rollup.to_csv(tag_path, index=False)
        print(f"  Saved: {tag_path}  ({len(tag_rollup)} tags)")
    except Exception as e:
        frontier, tag_rollup = pd.DataFrame(), pd.DataFrame()
        print(f"  [!] hypothesis tables not available yet ({e}) — run the migration in docs/GUIDE.md section 2-1b first")

    if "--plot" in sys.argv:
        REPORTS_DIR.mkdir(exist_ok=True)
        png_path = REPORTS_DIR / "alpha_map.png"
        plot_report(cat_meta, fdet, submitted, png_path)
        print(f"  Saved: {png_path}")

        tree_path = REPORTS_DIR / "alpha_submitted_tree.png"
        plot_submitted_tree(fields_df, field_ids, submitted, tree_path)
        print(f"  Saved: {tree_path}")
    else:
        print("  (skipped PNG charts — pass --plot to regenerate ml/reports/alpha_map.png + alpha_submitted_tree.png)")

    print("\n=== Category Map (sorted by external opportunity) ===")
    print(cat_meta[["n_fields_total", "n_fields_used", "our_coverage_pct",
                     "avg_opportunity", "n_experiments", "n_pass", "pass_rate", "n_submitted"]].to_string())

    print("\n=== Dataset Breakdown ===")
    print(ds_meta[["n_fields_total", "n_fields_used", "our_coverage_pct",
                    "avg_opportunity", "n_experiments", "n_pass", "pass_rate"]].to_string())

    print("\n=== Candidate fields for next batch (unused, high opportunity) ===")
    print(cand.to_string(index=False))

    if not rework.empty:
        print("\n=== Fields tried repeatedly with 0 PASS (rework, don't reuse as-is) ===")
        print(rework.to_string(index=False))

    if not tag_rollup.empty:
        print("\n=== Knowledge tag track record (does this mechanism work here?) ===")
        print(tag_rollup.to_string(index=False))

    if not frontier.empty:
        print("\n=== Actionable hypotheses (promising / exploring / unexplored) ===")
        print(frontier[["key", "status", "tags", "n_experiments", "n_pass", "best_sharpe"]].to_string(index=False))


if __name__ == "__main__":
    main()
