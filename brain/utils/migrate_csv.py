"""
migrate_csv.py — One-time migration of alpha_results.csv to the new column schema.

Old schema -> New schema:
  expr          -> expression
  alpha_id      -> brain_alpha_id
  통과           -> passed   (values: "✅"/"❌" -> "PASS"/"FAIL")
  탈락원인       -> fail_reason
  turnover_%    -> turnover_pct
  returns_%     -> returns_pct
  drawdown_%    -> drawdown_pct
  turnover_os%  -> turnover_os_pct
  returns_os%   -> returns_os_pct
  drawdown_os%  -> drawdown_os_pct
  cfg_region    -> region
  cfg_universe  -> universe
  cfg_delay     -> delay
  cfg_decay     -> decay
  cfg_neutralization -> neutralization
  cfg_truncation     -> truncation
  cfg_pasteurization -> pasteurization
  cfg_unitHandling   -> unit_handling
  cfg_nanHandling    -> nan_handling
  turnover_YYYY_%    -> turnover_YYYY_pct
  returns_YYYY_%     -> returns_YYYY_pct

Run once: python brain/utils/migrate_csv.py
Creates a backup before modifying.
"""
import sys
import os
import shutil
import re
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pandas as pd
from config import RESULT_FILE


COLUMN_MAP = {
    "expr":             "expression",
    "alpha_id":         "brain_alpha_id",
    "통과":              "passed",
    "탈락원인":           "fail_reason",
    "turnover_%":       "turnover_pct",
    "returns_%":        "returns_pct",
    "drawdown_%":       "drawdown_pct",
    "turnover_os%":     "turnover_os_pct",
    "returns_os%":      "returns_os_pct",
    "drawdown_os%":     "drawdown_os_pct",
    "cfg_region":       "region",
    "cfg_universe":     "universe",
    "cfg_delay":        "delay",
    "cfg_decay":        "decay",
    "cfg_neutralization": "neutralization",
    "cfg_truncation":   "truncation",
    "cfg_pasteurization": "pasteurization",
    "cfg_unitHandling": "unit_handling",
    "cfg_nanHandling":  "nan_handling",
}

PASSED_MAP = {"✅": "PASS", "❌": "FAIL"}


def migrate():
    if not os.path.exists(RESULT_FILE):
        print(f"File not found: {RESULT_FILE}")
        return

    # Backup
    backup = RESULT_FILE.replace(".csv", "_pre_migrate.csv")
    shutil.copy2(RESULT_FILE, backup)
    print(f"Backup: {backup}")

    df = pd.read_csv(RESULT_FILE, encoding="utf-8-sig")
    print(f"Loaded {len(df)} rows, {len(df.columns)} columns")

    # Rename static columns
    renames = {k: v for k, v in COLUMN_MAP.items() if k in df.columns}
    df = df.rename(columns=renames)
    print(f"Renamed columns: {list(renames.keys())}")

    # Rename dynamic yearly columns: turnover_YYYY_% -> turnover_YYYY_pct
    dynamic_renames = {}
    for col in df.columns:
        new_col = re.sub(r"(turnover|returns)_(\d{4})_%$", r"\1_\2_pct", col)
        if new_col != col:
            dynamic_renames[col] = new_col
    if dynamic_renames:
        df = df.rename(columns=dynamic_renames)
        print(f"Renamed yearly columns: {list(dynamic_renames.keys())}")

    # Convert passed values
    if "passed" in df.columns:
        df["passed"] = df["passed"].map(lambda x: PASSED_MAP.get(str(x), x))
        print("Converted passed column: ✅->PASS, ❌->FAIL")

    df.to_csv(RESULT_FILE, index=False, encoding="utf-8-sig")
    print(f"\n[OK] Migration complete -> {RESULT_FILE}")
    print(f"     Backup kept at: {backup}")
    print(f"     Final columns: {len(df.columns)}")


if __name__ == "__main__":
    migrate()
