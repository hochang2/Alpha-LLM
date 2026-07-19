"""
SHAP 결과 → Brain FASTEXPR 번역

실행: python genetic/translate.py
출력:
  genetic/candidates/candidate_alphas.py  — Brain alphas.py 형식 후보 6개
  reports/translation_report.txt          — 번역 근거 + SHAP 상세
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import logging
import textwrap
import pandas as pd
import numpy as np

from config import SHAP_IMP, CANDIDATES_DIR, REPORTS_DIR
from mappings import FEATURE_TO_EXPR

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

QUALITY_SIGNALS = [
    "rank(ts_backfill(return_equity,90))",
    "rank(ts_backfill(ebitda,90)/ts_backfill(enterprise_value,90))",
    "rank(ts_backfill(call_breakeven_20,5)/ts_backfill(close,5))",
    "rank(ts_backfill(snt_social_value,5))",
]

BASE_SETTINGS = {"decay": 2, "neutralization": "SUBINDUSTRY"}
D1_SETTINGS   = {"decay": 1, "neutralization": "SUBINDUSTRY"}


def load_shap_results() -> pd.DataFrame:
    imp = pd.read_csv(SHAP_IMP)
    imp["feature_clean"] = imp["feature"].str.replace("r_", "", regex=False)
    imp["expr"] = imp["feature_clean"].map({k: v for k, v in FEATURE_TO_EXPR.items()})
    imp.dropna(subset=["expr"], inplace=True)
    return imp


def adjust_direction(expr: str, direction: str) -> str:
    if "↑" in direction:
        return expr
    if expr.startswith("rank(-"):
        return "rank(" + expr[6:]
    elif expr.startswith("rank(") and not expr.startswith("rank(-"):
        return "rank(-" + expr[5:]
    return expr


def build_alpha(primary_expr, quality, settings, comment):
    all_terms = [primary_expr] + quality + ["filter=True"]
    expr = "add(" + ",\n        ".join(all_terms) + ")"
    return {"comment": comment, "expr": expr, "settings": settings}


def generate_candidates(imp: pd.DataFrame) -> list[dict]:
    candidates = []
    for i, row in imp.head(3).iterrows():
        fname = row["feature_clean"]
        expr  = adjust_direction(row["expr"], row["direction"])
        shap  = row["mean_abs_shap"]
        flipped = expr != row["expr"]
        note = f"{'[부호반전]' if flipped else ''}"

        candidates.append(build_alpha(expr, QUALITY_SIGNALS, BASE_SETTINGS,
                                      f"ML #{i+1}: {fname} (SHAP={shap:.4f}){note}, decay=2"))
        candidates.append(build_alpha(expr, QUALITY_SIGNALS, D1_SETTINGS,
                                      f"ML #{i+1}: {fname} (SHAP={shap:.4f}){note}, decay=1"))
    return candidates[:6]


def write_alpha_file(candidates, imp):
    out_path = CANDIDATES_DIR / "candidate_alphas.py"
    lines = [
        "# ML 알파 후보 — LightGBM + SHAP 기반 자동 생성",
        f"# 생성: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')}",
        "", "ALPHAS = [", "",
    ]
    for i, cand in enumerate(candidates, 1):
        lines.append(f"    # ML-{i}: {cand['comment']}")
        lines.append(f'    {{"expr": "{cand["expr"]}",')
        lines.append(f'     "settings": {cand["settings"]}}},')
        lines.append("")
    lines.append("]")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    log.info(f"후보 알파 저장: {out_path}")


def write_report(candidates, imp):
    rep_path = REPORTS_DIR / "translation_report.txt"
    lines = ["=" * 60, "SHAP → Brain FASTEXPR 번역 보고서", "=" * 60, "",
             "[ SHAP 피처 중요도 ]", imp.to_string(index=False), "", "[ 생성 알파 ]"]
    for i, cand in enumerate(candidates, 1):
        lines += [f"\n--- ML-{i}: {cand['comment']} ---",
                  textwrap.fill(cand["expr"], width=72, subsequent_indent="    "),
                  f"설정: {cand['settings']}"]
    with open(rep_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    log.info(f"보고서 저장: {rep_path}")


if __name__ == "__main__":
    imp        = load_shap_results()
    candidates = generate_candidates(imp)
    write_alpha_file(candidates, imp)
    write_report(candidates, imp)
    log.info("번역 완료 ✓")
