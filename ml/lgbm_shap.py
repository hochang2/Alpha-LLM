"""
LightGBM + SHAP Alpha Discovery
Gu, Kelly, Xiu (2020) "Empirical Asset Pricing via Machine Learning" 방법론 적용

1. features_v8 → target_10d 예측 (decay=10 aligned target)
2. Walk-forward 검증: 2021-22 train → 2023 test, 2022-23 train → 2024 test
3. SHAP feature importance 계산
4. SHAP interaction values → 상위 피처 조합 발견
5. Brain FASTEXPR 표현식 제안 자동 생성

실행: py 14_lgbm_shap.py
출력: reports/lgbm_report.txt, data/shap_interactions.csv
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import logging
import warnings
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

warnings.filterwarnings("ignore")
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

try:
    import lightgbm as lgb
except ImportError:
    raise SystemExit("lightgbm 필요: py -m pip install lightgbm")

try:
    import shap
except ImportError:
    raise SystemExit("shap 필요: py -m pip install shap")

from config import DATA_DIR, REPORTS_DIR, FEATURE_FILE

# FEATURE_TO_BRAIN 매핑 (gp.py에서 복사 — Brain 표현식 제안용)
FEATURE_TO_BRAIN = {
    "rev_5d":        "ts_mean(returns,5)",
    "rev_21d":       "ts_mean(returns,21)",
    "rev_63d":       "ts_mean(returns,63)",
    "ts_rank_5":     "ts_rank(close,5)",
    "ts_rank_10":    "ts_rank(close,10)",
    "ts_rank_21":    "ts_rank(close,21)",
    "vwap_dev":      "(close-vwap)/vwap",
    "hl_pos":        "(2*close-high-low)/ts_mean(high-low,20)",
    "bb_pct":        "(close-ts_mean(close,20))/ts_std_dev(close,20)",
    "oc_ret":        "(close-open)/open",
    "vol_ratio":     "volume/adv20",
    "vol_ret":       "ts_mean((volume/adv20)*returns,5)",
    "arg_min_21":    "ts_arg_min(close,21)",
    "roe":           "ts_backfill(return_equity,90)",
    "roa":           "ts_backfill(operating_income,90)/ts_backfill(assets,90)",
    "ebitda_a":      "ts_backfill(ebitda,90)/ts_backfill(assets,90)",
    "ebitda_rev":    "ts_backfill(ebitda,90)/ts_backfill(revenue,90)",
    "fcf_a":         "(ts_backfill(cashflow_op,90)-ts_backfill(capex,90))/ts_backfill(assets,90)",
    "delta_ebitda":  "ts_delta(ts_backfill(ebitda,90),252)",
    "revenue_gr":    "ts_delta(ts_backfill(revenue,90),252)/(ts_backfill(revenue,90)+0.001)",
    "parkinson_5":   "ts_std_dev(log(high/low),5)",
    "parkinson_30":  "ts_std_dev(log(high/low),30)",
    "vrp_proxy":     "ts_std_dev(log(high/low),5)/ts_std_dev(log(high/low),30)",
}


def feat_to_brain(feat_col: str) -> str:
    """r_xxx 또는 gr_xxx → Brain 표현식 변환."""
    if feat_col.startswith("gr_"):
        base = feat_col[3:]
        expr = FEATURE_TO_BRAIN.get(base, f"[{base}]")
        return f"group_rank({expr}, subindustry)"
    elif feat_col.startswith("r_"):
        base = feat_col[2:]
        return FEATURE_TO_BRAIN.get(base, f"[{base}]")
    return feat_col


# ── 1. 데이터 로드 ────────────────────────────────────────────────────

def load_data():
    log.info(f"피처 로드: {FEATURE_FILE.name}")
    df = pd.read_parquet(FEATURE_FILE)
    df["date"] = pd.to_datetime(df["date"])

    feat_cols = [c for c in df.columns if c.startswith("r_") or c.startswith("gr_")]

    # target: target_10d 우선, 없으면 target_neutral(5d) fallback
    if "target_10d" in df.columns:
        target_col = "target_10d"
        log.info("  타겟: target_10d (decay=10 aligned)")
    else:
        target_col = "target_neutral"
        log.info("  타겟: target_neutral (5d, fallback)")

    log.info(f"  피처: {len(feat_cols)}개  행: {len(df):,}")
    return df, feat_cols, target_col


# ── 2. Walk-Forward 학습/평가 ─────────────────────────────────────────

FOLDS = [
    {"train": ("2021-01-01", "2022-12-31"), "test": ("2023-01-01", "2023-12-31"), "name": "WF1"},
    {"train": ("2021-01-01", "2023-06-30"), "test": ("2023-07-01", "2024-06-30"), "name": "WF2"},
    {"train": ("2021-01-01", "2023-12-31"), "test": ("2024-01-01", "2024-12-31"), "name": "WF3"},
]

LGB_PARAMS = {
    "objective":         "regression",
    "metric":            "rmse",
    "num_leaves":        63,
    "learning_rate":     0.02,
    "n_estimators":      2000,
    "subsample":         0.7,
    "colsample_bytree":  0.6,
    "reg_alpha":         0.1,
    "reg_lambda":        1.0,
    "min_child_samples": 50,
    "n_jobs":            -1,
    "verbose":           -1,
    "seed":              42,
}


def train_fold(df, feat_cols, target_col, fold):
    tr_s, tr_e = fold["train"]
    te_s, te_e = fold["test"]

    mask_tr = (df["date"] >= tr_s) & (df["date"] <= tr_e) & df[target_col].notna()
    mask_te = (df["date"] >= te_s) & (df["date"] <= te_e) & df[target_col].notna()

    X_tr = df.loc[mask_tr, feat_cols].fillna(0.5).values
    y_tr = df.loc[mask_tr, target_col].values
    X_te = df.loc[mask_te, feat_cols].fillna(0.5).values
    y_te = df.loc[mask_te, target_col].values

    log.info(f"  [{fold['name']}] train: {mask_tr.sum():,}  test: {mask_te.sum():,}")

    # 검증용 last 20%
    split = int(len(X_tr) * 0.8)
    X_val, y_val = X_tr[split:], y_tr[split:]
    X_tr2, y_tr2 = X_tr[:split], y_tr[:split]

    model = lgb.LGBMRegressor(**LGB_PARAMS)
    model.fit(
        X_tr2, y_tr2,
        eval_set=[(X_val, y_val)],
        callbacks=[lgb.early_stopping(50, verbose=False), lgb.log_evaluation(200)],
    )

    pred_te = model.predict(X_te)
    ic, _ = spearmanr(pred_te, y_te)
    log.info(f"  [{fold['name']}] OS IC = {ic:.4f}  best_iter={model.best_iteration_}")
    return model, ic, X_te, y_te, df.loc[mask_te]


# ── 3. SHAP 분석 ─────────────────────────────────────────────────────

def run_shap(model, X_sample, feat_cols, top_n=20):
    log.info("SHAP values 계산 중 ...")
    explainer = shap.TreeExplainer(model)
    shap_vals = explainer.shap_values(X_sample)

    # feature importance (mean |SHAP|)
    imp = pd.DataFrame({
        "feature": feat_cols,
        "shap_mean": np.abs(shap_vals).mean(axis=0),
    }).sort_values("shap_mean", ascending=False)

    log.info(f"\n  상위 {top_n}개 피처 (SHAP importance):")
    for _, row in imp.head(top_n).iterrows():
        brain_expr = feat_to_brain(row["feature"])
        log.info(f"    {row['feature']:25s}  {row['shap_mean']:.5f}  → {brain_expr}")

    return shap_vals, imp


def run_shap_interactions(model, X_sample, feat_cols, top_n=15):
    """SHAP interaction values — 상위 피처 쌍 발견."""
    log.info("SHAP interaction values 계산 중 (시간 소요) ...")
    explainer = shap.TreeExplainer(model)

    # 샘플 축소 (interaction은 O(n²) 계산)
    n = min(500, len(X_sample))
    idx = np.random.choice(len(X_sample), n, replace=False)
    X_sub = X_sample[idx]

    interact = explainer.shap_interaction_values(X_sub)  # (n, F, F)
    # 교차 항만 (대각 제외)
    F = len(feat_cols)
    pairs = []
    for i in range(F):
        for j in range(i + 1, F):
            mean_int = np.abs(interact[:, i, j]).mean()
            pairs.append((feat_cols[i], feat_cols[j], mean_int))

    pairs = sorted(pairs, key=lambda x: -x[2])[:top_n]

    log.info(f"\n  상위 {top_n}개 피처 Interaction:")
    rows = []
    for feat_i, feat_j, val in pairs:
        bi = feat_to_brain(feat_i)
        bj = feat_to_brain(feat_j)
        brain_add = f"rank(add({bi},{bj}))"
        brain_mul = f"rank(multiply({bi},{bj}))"
        log.info(f"    {feat_i} × {feat_j}  {val:.5f}")
        log.info(f"      Brain ADD: {brain_add}")
        log.info(f"      Brain MUL: {brain_mul}")
        rows.append({
            "feat_i": feat_i, "feat_j": feat_j,
            "interaction": val,
            "brain_add": brain_add,
            "brain_mul": brain_mul,
        })

    return pd.DataFrame(rows)


# ── 4. IC 월별 안정성 검증 ───────────────────────────────────────────

def monthly_ic(df_te, pred, target_col):
    df_te = df_te.copy()
    df_te["pred"] = pred
    df_te["ym"] = df_te["date"].dt.to_period("M")

    rows = []
    for ym, grp in df_te.groupby("ym"):
        if grp[target_col].notna().sum() < 50:
            continue
        ic, _ = spearmanr(grp["pred"], grp[target_col])
        rows.append({"ym": str(ym), "ic": ic, "n": len(grp)})

    result = pd.DataFrame(rows)
    if not result.empty:
        log.info(f"  월별 IC: 평균={result['ic'].mean():.4f}  std={result['ic'].std():.4f}  "
                 f"양수={( result['ic'] > 0).mean():.0%}")
    return result


# ── main ─────────────────────────────────────────────────────────────

def main():
    df, feat_cols, target_col = load_data()

    all_ic = []
    best_model, best_ic, best_X_te, best_df_te = None, -1, None, None

    for fold in FOLDS:
        model, ic, X_te, y_te, df_te = train_fold(df, feat_cols, target_col, fold)
        all_ic.append(ic)
        if ic > best_ic:
            best_ic, best_model, best_X_te, best_df_te = ic, model, X_te, df_te

    log.info(f"\n=== Walk-Forward 결과 ===")
    for fold, ic in zip(FOLDS, all_ic):
        log.info(f"  {fold['name']}: IC={ic:.4f}")
    log.info(f"  평균 IC: {np.mean(all_ic):.4f}")

    # 월별 IC 안정성 (최고 fold 기준)
    pred_best = best_model.predict(best_X_te)
    log.info("\n  월별 IC 분포 (최고 fold):")
    monthly_ic(best_df_te, pred_best, target_col)

    # SHAP 분석 (최고 fold 기준)
    n_shap = min(2000, len(best_X_te))
    idx = np.random.choice(len(best_X_te), n_shap, replace=False)
    X_shap = best_X_te[idx]

    shap_vals, imp = run_shap(best_model, X_shap, feat_cols)

    # 보고서 저장
    report_path = REPORTS_DIR / "lgbm_report.txt"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("=== LightGBM + SHAP Alpha Discovery ===\n\n")
        f.write(f"Walk-Forward IC:\n")
        for fold, ic in zip(FOLDS, all_ic):
            f.write(f"  {fold['name']}: {ic:.4f}\n")
        f.write(f"  평균: {np.mean(all_ic):.4f}\n\n")
        f.write("SHAP Feature Importance (상위 30):\n")
        for _, row in imp.head(30).iterrows():
            brain = feat_to_brain(row["feature"])
            f.write(f"  {row['feature']:25s}  {row['shap_mean']:.5f}  → {brain}\n")

    imp_path = DATA_DIR / "shap_importance_lgbm.csv"
    imp.to_csv(imp_path, index=False)

    # SHAP interaction
    try:
        interact_df = run_shap_interactions(best_model, X_shap, feat_cols)
        interact_path = DATA_DIR / "shap_interactions.csv"
        interact_df.to_csv(interact_path, index=False)
        log.info(f"\n  interaction 저장: {interact_path}")
    except Exception as e:
        log.warning(f"  interaction 계산 실패 (건너뜀): {e}")

    log.info(f"\n보고서 저장: {report_path}")
    log.info(f"SHAP importance 저장: {imp_path}")
    log.info("\n=== 완료 ===")


if __name__ == "__main__":
    main()
