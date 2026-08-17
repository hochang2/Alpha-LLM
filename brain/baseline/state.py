"""
state.py — Local resume-capable status tracking for field baseline collection.

Two flat CSVs (not a DB — see CLAUDE.md: don't touch the shared Supabase schema):
  data/metadata/field_baseline_state.csv    one row per run_key (field_id, or
                                             field_id__op for the VECTOR-op probe)
  data/metadata/field_baseline_batches.csv  one row per batch run

A run_key with status SUCCESS is skipped on the next invocation — that's the
resume mechanism. FAILED rows are retried; PENDING/RUNNING rows found stale
(process died mid-batch) are treated as retryable, same as FAILED.
"""
from pathlib import Path
from datetime import datetime, timezone
import pandas as pd

from lock import file_lock

_DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "metadata"
FIELD_STATE_CSV = _DATA_DIR / "field_baseline_state.csv"
BATCH_STATE_CSV = _DATA_DIR / "field_baseline_batches.csv"


def configure(run_tag: str = None):
    """Point state files at a per-run-tag variant, e.g. for a second terminal /
    account running its own batch range in parallel without touching the
    canonical files. Call once, before any other state.py call, from main().
    merge_baseline.py folds tagged files back into the canonical ones later.
    """
    global FIELD_STATE_CSV, BATCH_STATE_CSV
    suffix = f"__{run_tag}" if run_tag else ""
    FIELD_STATE_CSV = _DATA_DIR / f"field_baseline_state{suffix}.csv"
    BATCH_STATE_CSV = _DATA_DIR / f"field_baseline_batches{suffix}.csv"

FIELD_STATE_COLS = [
    "run_key", "field_id", "field_type", "preprocessing_policy", "status",
    "batch_id", "config_id", "expression",
    "retry_count", "error_message", "last_attempt_at",
]
BATCH_STATE_COLS = [
    "batch_id", "start_index", "end_index", "total_fields",
    "success_count", "failed_count", "pending_count",
    "started_at", "finished_at", "status",
]

STATUSES = ("PENDING", "RUNNING", "SUCCESS", "FAILED", "OUT_OF_SCOPE")


def _now():
    return datetime.now(timezone.utc).isoformat()


def load_field_state() -> pd.DataFrame:
    if FIELD_STATE_CSV.exists():
        return pd.read_csv(FIELD_STATE_CSV)
    return pd.DataFrame(columns=FIELD_STATE_COLS)


def save_field_state(df: pd.DataFrame):
    _DATA_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(FIELD_STATE_CSV, index=False, encoding="utf-8-sig")


def upsert_field_status(run_key, **fields):
    """Insert or update one run_key's row. fields may include any of FIELD_STATE_COLS."""
    with file_lock(FIELD_STATE_CSV):
        df = load_field_state()
        fields["run_key"] = run_key
        fields.setdefault("last_attempt_at", _now())

        existing = df.index[df["run_key"] == run_key]
        if len(existing):
            idx = existing[0]
            prev_retry = df.at[idx, "retry_count"] if "retry_count" in df.columns else 0
            if fields.get("status") in ("FAILED", "RUNNING") and "retry_count" not in fields:
                fields["retry_count"] = (prev_retry if pd.notna(prev_retry) else 0) + 1
            for k, v in fields.items():
                if k in df.columns and df[k].dtype != object:
                    df[k] = df[k].astype(object)
                df.at[idx, k] = v
        else:
            fields.setdefault("retry_count", 0)
            row = {c: fields.get(c) for c in FIELD_STATE_COLS}
            df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)

        save_field_state(df)


def get_status(run_key) -> str | None:
    df = load_field_state()
    match = df.loc[df["run_key"] == run_key, "status"]
    return match.iloc[0] if len(match) else None


def is_done(run_key) -> bool:
    return get_status(run_key) == "SUCCESS"


def load_batch_state() -> pd.DataFrame:
    if BATCH_STATE_CSV.exists():
        return pd.read_csv(BATCH_STATE_CSV)
    return pd.DataFrame(columns=BATCH_STATE_COLS)


def save_batch_state(df: pd.DataFrame):
    _DATA_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(BATCH_STATE_CSV, index=False, encoding="utf-8-sig")


def upsert_batch(batch_id, **fields):
    with file_lock(BATCH_STATE_CSV):
        df = load_batch_state()
        fields["batch_id"] = batch_id
        existing = df.index[df["batch_id"] == batch_id]
        if len(existing):
            idx = existing[0]
            for k, v in fields.items():
                if k in df.columns and df[k].dtype != object:
                    df[k] = df[k].astype(object)
                df.at[idx, k] = v
        else:
            row = {c: fields.get(c) for c in BATCH_STATE_COLS}
            df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
        save_batch_state(df)
