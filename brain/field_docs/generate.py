"""
generate.py — Resumable batch pipeline: docs/brain_datafields.csv -> canonical
field search documents (data/processed/field_search_docs.parquet).

One field_id = one document (see normalize.py). A field with state SUCCESS is
skipped unless --force. Individual LLM failures are caught, logged to
data/metadata/field_search_errors.csv, and marked FAILED (retried automatically
next run) — one bad field never aborts the batch.

Usage:
    python generate.py --limit 20                  # small sample, any category
    python generate.py --category Analyst --limit 20
    python generate.py                              # generate all missing fields
    python generate.py --force                      # regenerate everything
    python generate.py --fields close,vwap,adv20      # FAILED fields retry automatically
"""
import sys
import os
import argparse
import threading
from datetime import datetime, timezone
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pandas as pd

from normalize import load_source_fields
from schema import PARQUET_COLUMNS, build_doc_row
from llm_enrich import enrich_field, EnrichmentError, _client
import state as state_mod

DEFAULT_MODEL = "claude-haiku-4-5-20251001"
DEFAULT_CONCURRENT = 8

_DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "processed"
DOCS_PARQUET = _DATA_DIR / "field_search_docs.parquet"

_parquet_lock = threading.Lock()


def _now():
    return datetime.now(timezone.utc).isoformat()


def _append_parquet(row: dict):
    """Read-modify-write with dedup on field_id (keep latest) — same pattern as
    brain/baseline/run_baseline.py's _append_parquet, single-process so an
    in-process lock (not a cross-process file lock) is sufficient here.
    """
    with _parquet_lock:
        new_df = pd.DataFrame([row])[PARQUET_COLUMNS]
        if DOCS_PARQUET.exists():
            old_df = pd.read_parquet(DOCS_PARQUET)
            combined = pd.concat([old_df, new_df], ignore_index=True)
            combined = combined.drop_duplicates(subset=["field_id"], keep="last")
        else:
            combined = new_df
        DOCS_PARQUET.parent.mkdir(parents=True, exist_ok=True)
        combined.to_parquet(DOCS_PARQUET, index=False)


def select_fields(args) -> pd.DataFrame:
    df = load_source_fields()

    if args.fields:
        wanted = [f.strip() for f in args.fields.split(",") if f.strip()]
        missing = [f for f in wanted if f not in set(df["field_id"])]
        if missing:
            print(f"[!] unknown field_id(s), skipping: {missing}")
        df = df[df["field_id"].isin(wanted)]
    elif args.category:
        df = df[df["category"].str.lower() == args.category.lower()]
        if df.empty:
            print(f"[!] no fields found for category={args.category!r}. "
                  f"Known categories: {sorted(load_source_fields()['category'].dropna().unique())}")

    if not args.force:
        # Skip only fields already SUCCESS. FAILED / PENDING / RUNNING (the latter left
        # over from a killed process) are always retried — that's the resume mechanism.
        state_df = state_mod.load_state()
        done_ids = set(state_df.loc[state_df["status"] == "SUCCESS", "field_id"])
        df = df[~df["field_id"].isin(done_ids)]

    if args.limit:
        df = df.head(args.limit)

    return df.reset_index(drop=True)


def run_one(source_row: dict, model: str, client) -> tuple[str, bool, str]:
    """Returns (field_id, success, message)."""
    field_id = source_row["field_id"]
    state_mod.upsert_status(field_id, status="RUNNING", model=model)
    try:
        enrichment, validation_warning = enrich_field(source_row, model=model, client=client)
        row = build_doc_row(source_row, enrichment, model=model, generated_at=_now(),
                             validation_warning=validation_warning)
        _append_parquet(row)
        state_mod.upsert_status(field_id, status="SUCCESS", model=model,
                                 validation_warning=validation_warning, error_message="")
        flag = " [validation_warning]" if validation_warning else ""
        return field_id, True, f"OK{flag}"
    except EnrichmentError as e:
        state_mod.upsert_status(field_id, status="FAILED", model=model, error_message=str(e)[:500])
        state_mod.append_error(field_id, "EnrichmentError", str(e), raw_response=e.raw_response)
        return field_id, False, str(e)
    except Exception as e:
        state_mod.upsert_status(field_id, status="FAILED", model=model, error_message=str(e)[:500])
        state_mod.append_error(field_id, type(e).__name__, str(e))
        return field_id, False, str(e)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, help="generate at most N fields (after filtering)")
    p.add_argument("--force", action="store_true", help="regenerate even fields already SUCCESS")
    p.add_argument("--fields", type=str, help="comma-separated field_ids")
    p.add_argument("--category", type=str,
                    help="filter to one category_name, e.g. Analyst, Fundamental, 'Price Volume'")
    p.add_argument("--model", type=str, default=DEFAULT_MODEL)
    p.add_argument("--concurrent", type=int, default=DEFAULT_CONCURRENT)
    args = p.parse_args()

    jobs_df = select_fields(args)
    total = len(jobs_df)
    if total == 0:
        print("Nothing to do - all selected fields already SUCCESS (use --force to regenerate).")
        return

    print(f"Generating {total} field search document(s) with model={args.model}, "
          f"concurrent={args.concurrent}")

    client = _client()
    success_count = 0
    failed_count = 0

    with ThreadPoolExecutor(max_workers=args.concurrent) as pool:
        futures = {
            pool.submit(run_one, row.to_dict(), args.model, client): row["field_id"]
            for _, row in jobs_df.iterrows()
        }
        for i, fut in enumerate(as_completed(futures), 1):
            field_id, ok, msg = fut.result()
            if ok:
                success_count += 1
                print(f"  [OK]   ({i}/{total}) {field_id} | {msg}")
            else:
                failed_count += 1
                print(f"  [FAIL] ({i}/{total}) {field_id} | {msg}")

    print("=" * 70)
    print(f"Done. Success {success_count}  Failed {failed_count}  "
          f"(failed fields retry automatically next run)")
    print(f"Corpus: {DOCS_PARQUET}")


if __name__ == "__main__":
    main()
