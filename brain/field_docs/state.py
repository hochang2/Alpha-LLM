"""
state.py — Resumable field-level status tracking for field search document
generation, mirrors the resume mechanism in brain/baseline/state.py.

A field_id with status SUCCESS is skipped on the next invocation unless
--force is passed — that's the resume mechanism. FAILED rows are retried
next run automatically (transient LLM/network errors are common and cheap
to retry); pass --force to also regenerate SUCCESS rows.

Unlike brain/baseline/state.py, this uses an in-process threading.Lock, not a
cross-process file lock: generate.py runs as a single process with a
ThreadPoolExecutor (API calls are I/O-bound), not multiple terminals/accounts
writing the same file concurrently like the Brain simulation baseline does.
"""
import threading
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

_DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "metadata"
STATE_CSV = _DATA_DIR / "field_search_state.csv"
ERRORS_CSV = _DATA_DIR / "field_search_errors.csv"

STATE_COLS = [
    "field_id", "status", "model", "retry_count", "validation_warning",
    "error_message", "last_attempt_at",
]
ERROR_COLS = ["field_id", "timestamp", "error_type", "error_message", "raw_response"]

STATUSES = ("PENDING", "RUNNING", "SUCCESS", "FAILED")

_lock = threading.Lock()


def _now():
    return datetime.now(timezone.utc).isoformat()


def load_state() -> pd.DataFrame:
    if STATE_CSV.exists():
        return pd.read_csv(STATE_CSV)
    return pd.DataFrame(columns=STATE_COLS)


def save_state(df: pd.DataFrame):
    _DATA_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(STATE_CSV, index=False, encoding="utf-8-sig")


def get_status(field_id) -> str | None:
    df = load_state()
    match = df.loc[df["field_id"] == field_id, "status"]
    return match.iloc[0] if len(match) else None


def is_done(field_id) -> bool:
    return get_status(field_id) == "SUCCESS"


def upsert_status(field_id, **fields):
    with _lock:
        df = load_state()
        fields["field_id"] = field_id
        fields.setdefault("last_attempt_at", _now())

        existing = df.index[df["field_id"] == field_id]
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
            fields.setdefault("validation_warning", False)
            row = {c: fields.get(c) for c in STATE_COLS}
            df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)

        save_state(df)


def append_error(field_id, error_type, error_message, raw_response=None):
    with _lock:
        _DATA_DIR.mkdir(parents=True, exist_ok=True)
        row = pd.DataFrame([{
            "field_id": field_id,
            "timestamp": _now(),
            "error_type": error_type,
            "error_message": str(error_message)[:2000],
            "raw_response": str(raw_response)[:4000] if raw_response is not None else None,
        }])
        if ERRORS_CSV.exists():
            old = pd.read_csv(ERRORS_CSV)
            row = pd.concat([old, row], ignore_index=True)
        row.to_csv(ERRORS_CSV, index=False, encoding="utf-8-sig")
