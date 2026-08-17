"""
merge_baseline.py — Fold a --run-tag'd result/state file set back into the
canonical field_baseline.parquet / field_baseline_yearly.parquet /
field_baseline_state.csv / field_baseline_batches.csv.

Local file merge only — no Brain API calls, safe to run any time. Dedupe keys
match run_baseline.py's own upsert keys, so this is idempotent (safe to re-run).

Usage:
    python merge_baseline.py --run-tag acct2
    python merge_baseline.py --run-tag acct2 --delete-source   # remove the tagged files after merging
"""
import sys
import os
import argparse

sys.path.insert(0, os.path.dirname(__file__))
import pandas as pd
from run_baseline import RESULT_COLS, YEARLY_COLS, _append_parquet
import run_baseline as rb_mod
import state as state_mod

_DATA_DIR_PROCESSED = rb_mod._DATA_DIR
_DATA_DIR_METADATA = state_mod._DATA_DIR


def _merge_parquet(canonical_path, tagged_path, cols, key_cols):
    if not tagged_path.exists():
        print(f"  [skip] {tagged_path.name} - not found")
        return 0
    df = pd.read_parquet(tagged_path)
    _append_parquet(canonical_path, cols, df.to_dict("records"), key_cols)
    print(f"  [merged] {tagged_path.name} -> {canonical_path.name} ({len(df)} rows)")
    return len(df)


def _merge_csv(canonical_path, tagged_path, key_col):
    if not tagged_path.exists():
        print(f"  [skip] {tagged_path.name} - not found")
        return 0
    tagged_df = pd.read_csv(tagged_path)
    if canonical_path.exists():
        canon_df = pd.read_csv(canonical_path)
        combined = pd.concat([canon_df, tagged_df], ignore_index=True)
        combined = combined.drop_duplicates(subset=[key_col], keep="last")
    else:
        combined = tagged_df
    canonical_path.parent.mkdir(parents=True, exist_ok=True)
    combined.to_csv(canonical_path, index=False, encoding="utf-8-sig")
    print(f"  [merged] {tagged_path.name} -> {canonical_path.name} ({len(tagged_df)} rows)")
    return len(tagged_df)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run-tag", type=str, required=True)
    p.add_argument("--delete-source", action="store_true",
                    help="remove the tagged files after a successful merge")
    args = p.parse_args()
    tag = args.run_tag

    result_tagged = _DATA_DIR_PROCESSED / f"field_baseline__{tag}.parquet"
    yearly_tagged = _DATA_DIR_PROCESSED / f"field_baseline_yearly__{tag}.parquet"
    field_state_tagged = _DATA_DIR_METADATA / f"field_baseline_state__{tag}.csv"
    batch_state_tagged = _DATA_DIR_METADATA / f"field_baseline_batches__{tag}.csv"

    print(f"Merging run-tag '{tag}' into canonical files:")
    n1 = _merge_parquet(rb_mod.RESULT_PARQUET, result_tagged, RESULT_COLS, ["run_key", "config_id"])
    n2 = _merge_parquet(rb_mod.YEARLY_PARQUET, yearly_tagged, YEARLY_COLS, ["run_key", "config_id", "year"])
    n3 = _merge_csv(state_mod.FIELD_STATE_CSV, field_state_tagged, "run_key")
    n4 = _merge_csv(state_mod.BATCH_STATE_CSV, batch_state_tagged, "batch_id")

    if args.delete_source:
        for f in (result_tagged, yearly_tagged, field_state_tagged, batch_state_tagged):
            if f.exists():
                f.unlink()
        print("Tagged source files removed.")

    print(f"\nDone. {n1} result rows, {n2} yearly rows, {n3} field-state rows, "
          f"{n4} batch-state rows merged.")


if __name__ == "__main__":
    main()
