"""
db_log.py — Dual logging for the field retrieval pipeline (Step 8).

Every pipeline stage writes to BOTH:
  1. a local cumulative parquet file (dedup-on-append, same convention as
     brain/baseline/field_baseline.parquet) — always written, the
     research-auditable local record.
  2. Supabase (search_runs/search_queries/retrieval_candidates/
     reranking_results/field_diagnostics/usage_hypotheses) — the team-shared
     copy. If the migration in docs/GUIDE.md section 2-1c hasn't been run yet
     (tables don't exist) or SUPABASE_URL/KEY aren't configured, Supabase
     calls are skipped with a warning — they never block the local log.

A single run_id (uuid4, generated here — not left to Postgres DEFAULT) ties
every row across both local parquet files and Supabase tables together, so
the two stay joinable even if one side's insert intermittently fails.
"""
import math
import sys
import uuid
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # brain/search/config.py — must be imported before brain/ is added below,
                # since brain/config.py is also importable as top-level "config"
sys.path.append(str(Path(__file__).resolve().parent.parent))

try:
    from db import SUPABASE_ENABLED, _get_client
except ImportError:
    SUPABASE_ENABLED = False
    _get_client = None


def new_run_id() -> str:
    return str(uuid.uuid4())


def _append_local(df: pd.DataFrame, path: Path, subset: list[str]):
    if df.empty:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        old = pd.read_parquet(path)
        combined = pd.concat([old, df], ignore_index=True)
    else:
        combined = df
    combined = combined.drop_duplicates(subset=subset, keep="last")
    combined.to_parquet(path, index=False)


def _json_safe(v):
    """Postgres/PostgREST rejects NaN (not valid JSON) — pandas aggregates
    (std of a single value, etc.) routinely produce it. Recursively convert
    NaN/NaT -> None and numpy scalar types -> native Python types."""
    if v is None or isinstance(v, (list, dict, str, bool)):
        return v
    if isinstance(v, np.bool_):
        return bool(v)
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, (np.floating, float)):
        fv = float(v)
        return None if math.isnan(fv) else fv
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass
    return v


def _sanitize(records: list[dict]) -> list[dict]:
    return [{k: _json_safe(v) for k, v in r.items()} for r in records]


def _safe_supabase(fn_name: str, fn):
    if not SUPABASE_ENABLED:
        return
    try:
        fn()
    except Exception as e:
        warnings.warn(
            f"[db_log] Supabase insert for {fn_name} skipped/failed ({e}). "
            f"Local parquet log still written. Has the migration in "
            f"docs/GUIDE.md section 2-1c been run?"
        )


def log_search_run(hypothesis: str, tags: list[str], run_by: str, config_snapshot: dict, run_id: str = None) -> str:
    run_id = run_id or new_run_id()
    row = pd.DataFrame([{
        "run_id": run_id, "hypothesis": hypothesis, "tags": list(tags),
        "run_by": run_by, "config": config_snapshot,
        "created_at": pd.Timestamp.utcnow(),
    }])
    _append_local(row, config.LOG_RUNS_PARQUET, subset=["run_id"])

    def _ins():
        sb = _get_client()
        sb.table("search_runs").insert({
            "id": run_id, "hypothesis": hypothesis, "tags": list(tags),
            "run_by": run_by, "config": config_snapshot,
        }).execute()
    _safe_supabase("search_runs", _ins)
    return run_id


def log_search_queries(run_id: str, search_context: dict):
    row = pd.DataFrame([{"run_id": run_id, **search_context, "created_at": pd.Timestamp.utcnow()}])
    _append_local(row, config.LOG_QUERIES_PARQUET, subset=["run_id"])

    def _ins():
        sb = _get_client()
        sb.table("search_queries").insert({"run_id": run_id, **search_context}).execute()
    _safe_supabase("search_queries", _ins)


def log_retrieval_candidates(run_id: str, candidates: pd.DataFrame):
    if candidates.empty:
        return
    df = candidates.copy()
    df.insert(0, "run_id", run_id)
    df["created_at"] = pd.Timestamp.utcnow()
    _append_local(df, config.LOG_CANDIDATES_PARQUET, subset=["run_id", "field_id"])

    def _ins():
        sb = _get_client()
        payload = _sanitize([{
            "run_id": run_id, "field_id": r["field_id"], "category": r.get("category"),
            "dataset": r.get("dataset"), "field_type": r.get("type"), "coverage": r.get("coverage"),
            "semantic_best_score": r.get("semantic_best_score"), "lexical_best_score": r.get("lexical_best_score"),
            "n_query_matches": int(r.get("n_query_matches", 0)), "matched_queries": list(r.get("matched_queries", [])),
            "category_match": bool(r.get("category_match", False)), "retrieval_sources": list(r.get("retrieval_sources", [])),
        } for r in df.to_dict("records")])
        sb.table("retrieval_candidates").insert(payload).execute()
    _safe_supabase("retrieval_candidates", _ins)


def log_reranking_results(run_id: str, ranked: pd.DataFrame):
    if ranked.empty:
        return
    cols = ["field_id", "mechanism_relevance", "measurement_relevance",
            "direction_relevance", "data_usability", "total_score", "reasoning", "shortlisted"]
    df = ranked[[c for c in cols if c in ranked.columns]].copy()
    df.insert(0, "run_id", run_id)
    df["created_at"] = pd.Timestamp.utcnow()
    _append_local(df, config.LOG_RERANK_PARQUET, subset=["run_id", "field_id"])

    def _ins():
        sb = _get_client()
        payload = _sanitize([{k: v for k, v in r.items() if k != "created_at"} for r in df.to_dict("records")])
        sb.table("reranking_results").insert(payload).execute()
    _safe_supabase("reranking_results", _ins)


def log_field_diagnostics(run_id: str, diagnostics: pd.DataFrame):
    if diagnostics.empty:
        return
    df = diagnostics.copy()
    df.insert(0, "run_id", run_id)
    df["created_at"] = pd.Timestamp.utcnow()
    _append_local(df, config.LOG_DIAGNOSTICS_PARQUET, subset=["run_id", "field_id"])

    def _ins():
        sb = _get_client()
        payload = _sanitize([{k: v for k, v in r.items() if k != "created_at"} for r in df.to_dict("records")])
        sb.table("field_diagnostics").insert(payload).execute()
    _safe_supabase("field_diagnostics", _ins)


def log_usage_hypotheses(run_id: str, usage: pd.DataFrame):
    if usage.empty:
        return
    df = usage.copy()
    df.insert(0, "run_id", run_id)
    df["created_at"] = pd.Timestamp.utcnow()
    _append_local(df, config.LOG_USAGE_PARQUET, subset=["run_id", "field_id", "family"])

    def _ins():
        sb = _get_client()
        payload = _sanitize([{k: v for k, v in r.items() if k != "created_at"} for r in df.to_dict("records")])
        sb.table("usage_hypotheses").insert(payload).execute()
    _safe_supabase("usage_hypotheses", _ins)
