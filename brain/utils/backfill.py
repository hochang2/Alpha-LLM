"""
backfill.py — Fill missing columns in alpha_results.csv from the Brain API.

1. Rows with brain_alpha_id -> re-fetch OS metrics and yearly data via API
2. Rows without brain_alpha_id -> fill config columns from ALPHAS list

Run: python backfill.py
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pandas as pd
from config import EMAIL, PASSWORD, RESULT_FILE, DEFAULT_SETTINGS
from api    import BrainAPI
from parser import parse_result
from alphas import ALPHAS
from run    import normalize_expr


ALPHA_MAP = {normalize_expr(a["expr"]): a.get("settings", {}) for a in ALPHAS}

CONFIG_FIELDS = (
    "region", "universe", "delay", "decay", "neutralization",
    "truncation", "pasteurization", "unit_handling", "nan_handling",
)

# Map old cfg_ column names to new schema column names
CFG_REMAP = {
    "region": "region",
    "universe": "universe",
    "delay": "delay",
    "decay": "decay",
    "neutralization": "neutralization",
    "truncation": "truncation",
    "pasteurization": "pasteurization",
    "unitHandling": "unit_handling",
    "nanHandling": "nan_handling",
}


def fill_config(df, idx, settings_override=None):
    """Fill config columns from DEFAULT_SETTINGS + override (only empty cells)."""
    merged = {**DEFAULT_SETTINGS, **(settings_override or {})}
    for api_key, col in CFG_REMAP.items():
        if col not in df.columns:
            df[col] = None
        existing = str(df.at[idx, col])
        if existing in ("", "nan", "None"):
            df.at[idx, col] = merged.get(api_key)


def backfill():
    df = pd.read_csv(RESULT_FILE)
    print(f"Loaded {len(df)} rows\n")

    # Support both old and new column names
    expr_col    = "expression" if "expression" in df.columns else "expr"
    alpha_id_col = "brain_alpha_id" if "brain_alpha_id" in df.columns else "alpha_id"

    api = BrainAPI(EMAIL, PASSWORD)
    if not api.login():
        return

    api_updated = 0
    cfg_updated = 0

    for idx, row in df.iterrows():
        alpha_id = str(row.get(alpha_id_col, "")).strip()
        expr_key = normalize_expr(str(row.get(expr_col, "")))

        # Fill config columns
        custom     = ALPHA_MAP.get(expr_key, {})
        col_before = str(df.at[idx, "neutralization"]) if "neutralization" in df.columns else ""
        fill_config(df, idx, custom)
        col_after  = str(df.at[idx, "neutralization"]) if "neutralization" in df.columns else ""
        if col_before in ("", "nan", "None") and col_after not in ("", "nan", "None"):
            cfg_updated += 1
            print(f"  [cfg] #{int(row['id'])} filled (neutralization={col_after})")

        if not alpha_id or alpha_id == "nan":
            continue

        # Skip rows that already have yearly data (yearly data is always available,
        # unlike OS which requires portfolio submission — use it as the completeness check)
        year_cols = [c for c in df.columns if c.startswith("sharpe_20")]
        if year_cols:
            val = df.at[idx, year_cols[0]]
            if pd.notna(val) and str(val) not in ("", "N/A", "nan"):
                continue

        print(f"  [->] #{int(row['id'])} {alpha_id} re-fetching...")
        try:
            data          = api.fetch_alpha(alpha_id)
            recordsets    = api.fetch_recordsets(alpha_id)
            os_recordsets = api.fetch_os_recordsets(alpha_id)

            if data is None:
                print("       no data")
                continue

            new_row = parse_result(
                int(row["id"]), str(row[expr_col]), data, recordsets, os_recordsets
            )

            n_years = len([k for k in new_row if k.startswith("sharpe_20")])
            for col, val in new_row.items():
                if col not in df.columns:
                    df[col] = None
                existing = str(df.at[idx, col]) if col in df.columns else ""
                if existing in ("", "nan", "N/A", "None"):
                    df.at[idx, col] = val

            api_updated += 1
            print(f"       years={n_years} sharpe_os={new_row.get('sharpe_os')} fitness_os={new_row.get('fitness_os')}")

        except Exception as e:
            print(f"       [!] error: {e}")

    df.to_csv(RESULT_FILE, index=False, encoding="utf-8-sig")
    print(f"\nDone - cfg updated: {cfg_updated} / API re-fetched: {api_updated} / saved: {RESULT_FILE}")


if __name__ == "__main__":
    backfill()
