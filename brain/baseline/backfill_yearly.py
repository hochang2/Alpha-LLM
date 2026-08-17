"""
backfill_yearly.py — Refetch yearly-stats for run_keys that already have an
overall SUCCESS result but are missing (or, with --force, have only the older
narrow-column) yearly rows. Uses the already-stored brain_alpha_id — no
resubmission to Brain.

Usage:
    python backfill_yearly.py                # all SUCCESS run_keys missing yearly data
    python backfill_yearly.py --batch-id phase0
    python backfill_yearly.py --batch-id phase0 --force   # re-fetch even if already present
                                                            # (e.g. to upgrade to the fuller
                                                            # drawdown/margin/long/short columns)
"""
import sys
import os
import argparse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pandas as pd
from config import EMAIL, PASSWORD
from api import BrainAPI

sys.path.insert(0, os.path.dirname(__file__))
from run_baseline import (RESULT_PARQUET, YEARLY_PARQUET, YEARLY_COLS,
                           _append_parquet, _fetch_recordsets_with_retry)
from yearly import parse_yearly_full


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--batch-id", type=str)
    p.add_argument("--force", action="store_true",
                   help="re-fetch even for run_keys that already have yearly rows")
    args = p.parse_args()

    results = pd.read_parquet(RESULT_PARQUET)
    if args.batch_id:
        results = results[results["batch_id"] == args.batch_id]

    have_yearly = set()
    if YEARLY_PARQUET.exists() and not args.force:
        have_yearly = set(pd.read_parquet(YEARLY_PARQUET)["run_key"].unique())

    targets = results[
        results["brain_alpha_id"].notna() & ~results["run_key"].isin(have_yearly)
    ]
    print(f"{len(targets)} run_key(s) to (re)fetch yearly data for\n")
    if targets.empty:
        return

    api = BrainAPI(EMAIL, PASSWORD)
    if not api.login():
        return

    for _, row in targets.iterrows():
        run_key = row["run_key"]
        alpha_id = row["brain_alpha_id"]
        recordsets, _os_recordsets = _fetch_recordsets_with_retry(api, alpha_id, tries=3, wait=2)

        yearly_rows = [
            {"run_key": run_key, "field_id": row["field_id"], "config_id": row["config_id"], **y}
            for y in parse_yearly_full(recordsets)
        ]
        if not yearly_rows:
            print(f"  [!] {run_key} ({alpha_id}) - still no yearly data")
            continue

        _append_parquet(YEARLY_PARQUET, YEARLY_COLS, yearly_rows, ["run_key", "config_id", "year"])
        print(f"  [OK] {run_key} - {len(yearly_rows)} yearly rows")


if __name__ == "__main__":
    main()
