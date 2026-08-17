"""
experiment_memory.py — Experiment Memory (Step 6).

Pulls raw expression-level history per shortlisted field_id from Supabase
(alphas/experiments/worldquant_results/submitted) — i.e. "what expressions
have we actually tried that use this field, and how did they do." This is
distinct from diagnosis.py's field_baseline.parquet numbers (a single-field
baseline test) — this is real multi-field alpha expressions from past
batches, useful context for Step 7 usage-hypothesis generation ("field X has
mostly been tried alone / combined with Y before").

Reuses brain/utils/alpha_map.py's fetch_our_history() + extract_fields()
(FIELD_TOKEN_RE tokenization) rather than reimplementing expression parsing —
same tokenization must stay in one place so alpha_map.py digests and this
pipeline never silently disagree on what "uses field X" means.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "utils"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from alpha_map import fetch_our_history, extract_fields
from db import SUPABASE_ENABLED


def get_field_experiment_history(field_ids: list[str]) -> pd.DataFrame:
    """One row per (field_id, expression that used it, result). Empty
    DataFrame (not an error) if Supabase isn't configured — Step 6 is
    optional context, not a hard dependency for the rest of the pipeline."""
    if not SUPABASE_ENABLED:
        return pd.DataFrame(columns=["field_id", "alpha_id", "expression", "brain_alpha_id",
                                      "sharpe", "fitness", "passed", "fail_reason", "submitted"])
    try:
        history = fetch_our_history()
    except Exception:
        return pd.DataFrame(columns=["field_id", "alpha_id", "expression", "brain_alpha_id",
                                      "sharpe", "fitness", "passed", "fail_reason", "submitted"])
    if history.empty:
        return pd.DataFrame(columns=["field_id", "alpha_id", "expression", "brain_alpha_id",
                                      "sharpe", "fitness", "passed", "fail_reason", "submitted"])

    field_id_set = set(field_ids)
    rows = []
    for _, row in history.iterrows():
        used = extract_fields(row["expression"], field_id_set)
        for fid in used:
            rows.append({
                "field_id": fid,
                "alpha_id": row["alpha_id"],
                "expression": row["expression"],
                "brain_alpha_id": row.get("brain_alpha_id"),
                "sharpe": row.get("sharpe"),
                "fitness": row.get("fitness"),
                "passed": row.get("passed") == "PASS",
                "fail_reason": row.get("fail_reason"),
                "submitted": bool(row.get("submitted")),
            })
    return pd.DataFrame(rows)


def summarize_field_experiments(history: pd.DataFrame, field_ids: list[str]) -> pd.DataFrame:
    """Per-field rollup: n_experiments, n_pass, n_submitted, best_sharpe,
    plus up to 3 example expressions (most recent-looking / distinct) for
    Step 7 context. Fields with zero history get a zero-row, not an omission."""
    rows = []
    for fid in field_ids:
        sub = history[history["field_id"] == fid] if not history.empty else pd.DataFrame()
        if sub.empty:
            rows.append({
                "field_id": fid, "n_experiments": 0, "n_pass": 0, "n_submitted": 0,
                "best_sharpe": None, "best_fitness": None, "example_expressions": [],
            })
            continue
        examples = sub["expression"].drop_duplicates().head(3).tolist()
        rows.append({
            "field_id": fid,
            "n_experiments": int(len(sub)),
            "n_pass": int(sub["passed"].sum()),
            "n_submitted": int(sub["submitted"].sum()),
            "best_sharpe": float(sub["sharpe"].max()) if sub["sharpe"].notna().any() else None,
            "best_fitness": float(sub["fitness"].max()) if sub["fitness"].notna().any() else None,
            "example_expressions": examples,
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    from field_corpus import load_corpus
    corpus = load_corpus()
    sample_ids = corpus["field_id"].sample(5, random_state=0).tolist()
    hist = get_field_experiment_history(sample_ids)
    summary = summarize_field_experiments(hist, sample_ids)
    print(summary.to_string())
