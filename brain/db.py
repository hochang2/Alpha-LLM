"""
db.py — Supabase insert helpers for Brain simulation results.

Requires in brain/.env:
    SUPABASE_URL=https://xxxxxxxxxxxx.supabase.co
    SUPABASE_KEY=eyJ...service_role_key...

Usage in run.py (after DB is configured):
    from db import insert_result
    insert_result(row, submitted_by="member1")
"""
import os
import hashlib
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

SUPABASE_ENABLED = bool(os.getenv("SUPABASE_URL")) and bool(os.getenv("SUPABASE_KEY"))

_client = None


def _get_client():
    global _client
    if _client is None:
        try:
            from supabase import create_client
        except ImportError:
            raise RuntimeError("supabase package not installed: pip install supabase")
        url = os.getenv("SUPABASE_URL")
        key = os.getenv("SUPABASE_KEY")
        if not url or not key:
            raise RuntimeError("SUPABASE_URL / SUPABASE_KEY missing in brain/.env")
        _client = create_client(url, key)
    return _client


def upsert_hypothesis(key: str, meta: dict, created_by: str = "unknown") -> str | None:
    """Upsert a pre-simulation hypothesis (idempotent on `key`) and its tags.

    meta dict keys: tags (list[str]), knowledge, observation, justification,
    specification (optional), batch_label (optional).

    Returns hypothesis_id (UUID), or None if DB not configured.
    """
    if not SUPABASE_ENABLED:
        return None

    sb = _get_client()

    hyp_resp = sb.table("hypotheses").upsert({
        "key":            key,
        "batch_label":    meta.get("batch_label"),
        "observation":    meta.get("observation"),
        "knowledge_text": meta.get("knowledge"),
        "justification":  meta.get("justification"),
        "specification":  meta.get("specification"),
        "created_by":     created_by,
    }, on_conflict="key").execute()
    hypothesis_id = hyp_resp.data[0]["id"]

    tags = meta.get("tags") or []
    if tags:
        sb.table("hypothesis_tags").upsert(
            [{"hypothesis_id": hypothesis_id, "tag": t} for t in tags],
            on_conflict="hypothesis_id,tag",
        ).execute()

    return hypothesis_id


def insert_result(row: dict, submitted_by: str = "unknown", hypothesis_id: str | None = None) -> str | None:
    """Insert one CSV row into Supabase (alphas + experiments + worldquant_results + yearly_stats).

    Returns experiment_id (UUID) on success, None if DB not configured.
    """
    if not SUPABASE_ENABLED:
        return None

    sb = _get_client()
    expr = str(row.get("expression", ""))
    expr_hash = hashlib.md5(expr.strip().lower().encode()).hexdigest()

    # Upsert alpha (idempotent — same expression reuses existing row)
    alpha_payload = {
        "expression":        expr,
        "expression_hash":   expr_hash,
        "generation_method": "HUMAN",
        "created_by":        submitted_by,
    }
    if hypothesis_id is not None:
        alpha_payload["hypothesis_id"] = hypothesis_id
    alpha_resp = sb.table("alphas").upsert(alpha_payload, on_conflict="expression_hash").execute()
    alpha_id = alpha_resp.data[0]["id"]

    # Insert experiment config
    exp_resp = sb.table("experiments").insert({
        "alpha_id":      alpha_id,
        "region":        row.get("region", "USA"),
        "universe":      row.get("universe", "TOP3000"),
        "delay":         int(row.get("delay", 1)),
        "neutralization": row.get("neutralization", "SUBINDUSTRY"),
        "decay":         int(row.get("decay", 0)),
        "truncation":    float(row.get("truncation", 0.08)),
        "pasteurization": row.get("pasteurization", "ON"),
        "unit_handling": row.get("unit_handling", "VERIFY"),
        "nan_handling":  row.get("nan_handling", "OFF"),
        "submitted_by":  submitted_by,
    }).execute()
    exp_id = exp_resp.data[0]["id"]

    # Insert Brain result
    def _safe(val, field):
        v = row.get(field)
        if v is None or str(v) in ("", "nan", "N/A", "None"):
            return None
        try:
            return float(v)
        except (ValueError, TypeError):
            return None

    sb.table("worldquant_results").insert({
        "experiment_id":  exp_id,
        "brain_alpha_id": row.get("brain_alpha_id"),
        "sharpe":         _safe(row, "sharpe"),
        "fitness":        _safe(row, "fitness"),
        "turnover_pct":   _safe(row, "turnover_pct"),
        "returns_pct":    _safe(row, "returns_pct"),
        "drawdown_pct":   _safe(row, "drawdown_pct"),
        "sharpe_os":      _safe(row, "sharpe_os"),
        "fitness_os":     _safe(row, "fitness_os"),
        "passed":         row.get("passed"),
        "fail_reason":    row.get("fail_reason"),
        "sharpe_std":     _safe(row, "sharpe_std"),
        "sharpe_min":     _safe(row, "sharpe_min"),
        "sharpe_max":     _safe(row, "sharpe_max"),
    }).execute()

    # Insert yearly stats
    for col in [c for c in row if c.startswith("sharpe_20")]:
        year = int(col.split("_")[1])
        val  = _safe(row, col)
        if val is None:
            continue
        sb.table("yearly_stats").upsert({
            "experiment_id": exp_id,
            "year":          year,
            "sharpe":        val,
            "fitness":       _safe(row, f"fitness_{year}"),
            "turnover_pct":  _safe(row, f"turnover_{year}_pct"),
            "returns_pct":   _safe(row, f"returns_{year}_pct"),
        }, on_conflict="experiment_id,year").execute()

    return exp_id


def insert_analysis(brain_alpha_id: str, analysis: dict) -> str | None:
    """Save Claude's structured analysis for a given alpha to Supabase.

    analysis dict keys:
        observations, inferences, failure_types, recommended_actions, confidence

    Usage:
        from db import insert_analysis
        insert_analysis("Xg8Q5aza", {
            "observations": ["Sharpe=1.85", "Fitness=0.93 < 1.0 limit"],
            "inferences": ["Turnover 54% penalizes fitness", "decay tuning needed"],
            "failure_types": ["LOW_FITNESS"],
            "recommended_actions": ["Try decay=15,20,25"],
            "confidence": 0.78,
        })
    """
    if not SUPABASE_ENABLED:
        return None

    sb = _get_client()

    # Skip if already analyzed
    existing = sb.table("analyses") \
        .select("id") \
        .eq("brain_alpha_id", brain_alpha_id) \
        .limit(1).execute()
    if existing.data:
        print(f"  [skip] {brain_alpha_id} already analyzed")
        return existing.data[0]["id"]

    # Look up experiment_id via brain_alpha_id
    res = sb.table("worldquant_results") \
        .select("experiment_id") \
        .eq("brain_alpha_id", brain_alpha_id) \
        .limit(1).execute()

    exp_id = res.data[0]["experiment_id"] if res.data else None

    row = sb.table("analyses").insert({
        "experiment_id":     exp_id,
        "brain_alpha_id":    brain_alpha_id,
        "observations":      analysis.get("observations", []),
        "inferences":        analysis.get("inferences", []),
        "failure_types":     analysis.get("failure_types", []),
        "recommended_actions": analysis.get("recommended_actions", []),
        "confidence":        analysis.get("confidence"),
    }).execute()

    return row.data[0]["id"] if row.data else None


def bulk_insert_csv(csv_path: str, submitted_by: str = "unknown"):
    """Insert all rows from alpha_results.csv into Supabase (one-time migration)."""
    import pandas as pd
    df = pd.read_csv(csv_path)
    ok, failed = 0, 0
    for _, row in df.iterrows():
        try:
            insert_result(row.to_dict(), submitted_by)
            ok += 1
            print(f"  [ok] #{int(row['id'])} {row.get('brain_alpha_id', '')}")
        except Exception as e:
            failed += 1
            print(f"  [!] #{int(row['id'])} error: {e}")
    print(f"\nDone - inserted: {ok} / failed: {failed}")


if __name__ == "__main__":
    # One-time CSV migration
    import sys
    csv_path = sys.argv[1] if len(sys.argv) > 1 else "docs/alpha_results.csv"
    by = sys.argv[2] if len(sys.argv) > 2 else "unknown"
    bulk_insert_csv(csv_path, submitted_by=by)
