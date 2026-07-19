"""
fix_corr.py — Backfill SELF_CORR data for rows that are missing it.

Targets rows where passed="PASS" and self_corr is empty.
Run: python fix_corr.py
     python fix_corr.py --id 1858 1859 1860   # specific IDs only
"""
import argparse
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pandas as pd
from config import EMAIL, PASSWORD, RESULT_FILE
from api    import BrainAPI


def fix(ids=None):
    df = pd.read_csv(RESULT_FILE)
    df["id"] = pd.to_numeric(df["id"], errors="coerce")

    if ids:
        mask = df["id"].isin(ids)
    else:
        passed_col = "passed"
        mask = (df[passed_col] == "PASS") & (
            df.get("self_corr", pd.Series(dtype=str)).isna() |
            df.get("self_corr", pd.Series(["-"] * len(df))).isin(["-", ""])
        )

    targets = df[mask]
    if targets.empty:
        print("No rows to fix.")
        return

    print(f"Targets: {len(targets)} rows\n")

    api = BrainAPI(EMAIL, PASSWORD)
    if not api.login():
        return

    changed = 0
    for idx, row in targets.iterrows():
        aid      = int(row["id"])
        alpha_id = str(row.get("brain_alpha_id", row.get("alpha_id", ""))).strip()
        if not alpha_id or alpha_id == "nan":
            print(f"  [SKIP] #{aid} — brain_alpha_id missing")
            continue

        try:
            result   = api.check_submission(alpha_id)
            corr_val = result.get("corr")
            corr_ok  = result.get("passed", True)

            df.at[idx, "self_corr"]   = corr_val
            df.at[idx, "corr_passed"] = "PASS" if corr_ok else "FAIL"

            if not corr_ok:
                df.at[idx, "passed"] = "FAIL"
                cur = str(row.get("fail_reason", "-"))
                df.at[idx, "fail_reason"] = (
                    "SELF_CORRELATION" if cur in ("", "-", "nan")
                    else f"{cur}, SELF_CORRELATION"
                )

            status = "PASS" if corr_ok else f"FAIL (CORR={corr_val:.4f})"
            print(f"  #{aid} ({alpha_id}) -> CORR={corr_val} {status}")
            changed += 1

        except Exception as e:
            print(f"  [!] #{aid} error: {e}")

    df.to_csv(RESULT_FILE, index=False, encoding="utf-8-sig")
    print(f"\n[OK] {changed} rows updated -> {RESULT_FILE}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--id", nargs="+", type=int, help="Process specific IDs only")
    args = parser.parse_args()
    fix(ids=args.id)
