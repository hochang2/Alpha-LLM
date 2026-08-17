"""
validate_baseline.py — Read-only audit of the field baseline collection state.

No Brain API calls, no writes. Run any time (e.g. after a batch, or a pile of
batches) to catch the failure modes we've hit by hand so far:

  1. batch mislabeling   — batch_id implies one field-index range (phaseX_S_E
                            naming) but the run_keys tagged with it actually
                            fall outside [S, E)
  2. duplicate rows       — same (run_key, config_id) appears >1x in the
                            results parquet
  3. orphaned SUCCESS     — state.csv says SUCCESS but no row in the results
                            parquet (or vice versa)
  4. missing yearly data  — a SUCCESS result has zero matching rows in the
                            yearly parquet
  5. stale RUNNING/PENDING — rows stuck mid-flight (killed process, orphaned
                            Brain sim) older than --stale-hours
  6. alias collisions     — different field_ids under the same op producing
                            byte-identical sharpe/fitness/turnover (the
                            "v104 token silently dropped by Brain" pattern)

Usage:
    python validate_baseline.py
    python validate_baseline.py --stale-hours 3
"""
import sys
import os
import re
import argparse
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
import pandas as pd
from datetime import datetime, timezone

import fields as fields_mod
import state as state_mod
import run_baseline as rb_mod

BATCH_NAME_RE = re.compile(r"^phase\w*_(\d+)_(\d+)$")


def _load_all():
    field_df = fields_mod.load_and_classify()
    in_scope = field_df[field_df["in_scope"]].reset_index(drop=True)
    index_of = {fid: i for i, fid in enumerate(in_scope["id"])}

    state_df = state_mod.load_field_state()
    result_df = pd.read_parquet(rb_mod.RESULT_PARQUET) if rb_mod.RESULT_PARQUET.exists() else pd.DataFrame()
    yearly_df = pd.read_parquet(rb_mod.YEARLY_PARQUET) if rb_mod.YEARLY_PARQUET.exists() else pd.DataFrame()
    batches_df = state_mod.load_batch_state()
    return index_of, state_df, result_df, yearly_df, batches_df


def check_batch_labels(index_of, state_df):
    print("\n[1] Batch label sanity")
    problems = 0
    for batch_id, sub in state_df.groupby("batch_id"):
        m = BATCH_NAME_RE.match(str(batch_id))
        if not m:
            continue
        start, end = int(m.group(1)), int(m.group(2))
        idxs = [index_of[fid] for fid in sub["field_id"].unique() if fid in index_of]
        if not idxs:
            continue
        out_of_range = [i for i in idxs if not (start <= i < end)]
        if out_of_range:
            problems += 1
            print(f"  [!] {batch_id}: implies index [{start},{end}) but "
                  f"{len(out_of_range)}/{len(idxs)} member field indices fall outside "
                  f"(e.g. index {out_of_range[0]})")
    if not problems:
        print("  OK - no mislabeled batches detected")
    return problems


def check_duplicates(result_df):
    print("\n[2] Duplicate result rows")
    if result_df.empty:
        print("  (no results yet)")
        return 0
    dupe_mask = result_df.duplicated(subset=["run_key", "config_id"], keep=False)
    n = dupe_mask.sum()
    if n:
        print(f"  [!] {n} duplicate (run_key, config_id) rows:")
        print(result_df.loc[dupe_mask, ["run_key", "config_id", "created_at"]].to_string())
    else:
        print("  OK - no duplicates")
    return n


def check_orphaned_success(state_df, result_df):
    print("\n[3] Orphaned SUCCESS rows (state says done, no result row)")
    success_keys = set(state_df.loc[state_df["status"] == "SUCCESS", "run_key"])
    result_keys = set(result_df["run_key"]) if not result_df.empty else set()
    missing = success_keys - result_keys
    if missing:
        print(f"  [!] {len(missing)} run_keys SUCCESS in state.csv but missing from results parquet:")
        for k in list(missing)[:20]:
            print(f"      {k}")
    else:
        print("  OK - every SUCCESS row has a result")
    return len(missing)


def check_missing_yearly(result_df, yearly_df):
    print("\n[4] Missing yearly data for successful results")
    if result_df.empty:
        print("  (no results yet)")
        return 0
    yearly_keys = set(yearly_df["run_key"]) if not yearly_df.empty else set()
    result_keys = set(result_df["run_key"])
    missing = result_keys - yearly_keys
    if missing:
        print(f"  [!] {len(missing)} run_keys have a result row but zero yearly rows:")
        for k in list(missing)[:20]:
            print(f"      {k}")
    else:
        print("  OK - every result has yearly data")
    return len(missing)


def check_stale(state_df, stale_hours):
    print(f"\n[5] Stale RUNNING/PENDING rows (older than {stale_hours}h)")
    now = datetime.now(timezone.utc)
    stuck = state_df[state_df["status"].isin(["RUNNING", "PENDING"])].copy()
    if stuck.empty:
        print("  OK - none in flight")
        return 0
    stuck["last_attempt_at"] = pd.to_datetime(stuck["last_attempt_at"], utc=True, errors="coerce")
    stuck["age_hours"] = (now - stuck["last_attempt_at"]).dt.total_seconds() / 3600
    old = stuck[stuck["age_hours"] > stale_hours]
    if len(old):
        print(f"  [!] {len(old)} stuck rows:")
        print(old[["run_key", "status", "batch_id", "age_hours"]].round(1).to_string())
    else:
        print(f"  OK - {len(stuck)} in-flight but all under {stale_hours}h")
    return len(old)


def check_alias_collisions(result_df):
    print("\n[6] Possible field alias collisions (identical stats, different field_id)")
    if result_df.empty:
        print("  (no results yet)")
        return 0
    n = 0
    for op, sub in result_df.groupby("preprocessing_policy"):
        if pd.isna(op):
            continue
        dupe = sub[sub.duplicated(subset=["sharpe", "fitness", "turnover_pct"], keep=False)]
        for _, grp in dupe.groupby(["sharpe", "fitness", "turnover_pct"]):
            fids = grp["field_id"].unique()
            if len(fids) > 1:
                n += 1
                print(f"  [!] op={op} sharpe={grp['sharpe'].iloc[0]} fitness={grp['fitness'].iloc[0]} "
                      f"shared by: {list(fids)}")
    if not n:
        print("  OK - no suspicious identical-result clusters")
    return n


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--stale-hours", type=float, default=2.0)
    args = p.parse_args()

    index_of, state_df, result_df, yearly_df, batches_df = _load_all()

    print("=" * 70)
    print(f"Baseline validation - {len(state_df)} state rows, {len(result_df)} results, "
          f"{len(yearly_df)} yearly rows, {len(batches_df)} batches")
    print("=" * 70)

    total_problems = 0
    total_problems += check_batch_labels(index_of, state_df)
    total_problems += check_duplicates(result_df)
    total_problems += check_orphaned_success(state_df, result_df)
    total_problems += check_missing_yearly(result_df, yearly_df)
    total_problems += check_stale(state_df, args.stale_hours)
    total_problems += check_alias_collisions(result_df)

    print("\n" + "=" * 70)
    if total_problems:
        print(f"RESULT: {total_problems} issue group(s) found - review above")
    else:
        print("RESULT: clean")
    print("=" * 70)


if __name__ == "__main__":
    main()
