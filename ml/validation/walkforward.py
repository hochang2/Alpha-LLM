"""
Walk-forward Validation — 8분기 롤링 IC 검증

단일 IS/OS 분리 대신 롤링 분기 재학습으로:
  - 과적합 탐지: 분기별 IC 변동성 확인
  - 피처 안정성: 분기별 SHAP 순위 일관성
  - Brain IC Sharpe proxy 계산

실행:
  python validation/walkforward.py
  python validation/walkforward.py --residual
출력:
  reports/wf_report.txt
  data/wf_results.parquet
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import logging
import warnings
import argparse
import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.linear_model import Ridge

from config import DATA_DIR, REPORTS_DIR, START_DATE, FEATURE_FILE

warnings.filterwarnings("ignore")
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

TEST_QUARTERS = [
    ("2023-01-01", "2023-03-31"),
    ("2023-04-01", "2023-06-30"),
    ("2023-07-01", "2023-09-30"),
    ("2023-10-01", "2023-12-31"),
    ("2024-01-01", "2024-03-31"),
    ("2024-04-01", "2024-06-30"),
    ("2024-07-01", "2024-09-30"),
    ("2024-10-01", "2024-12-31"),
]

PORT_FACTORS = [
    "r_rev_63d", "r_rev_21d", "r_rev_5d",
    "r_arg_min_21",
    "r_roa", "r_ebitda_a", "r_roe", "r_ebitda_rev",
    "gr_ebitda_a", "gr_fcf_a",
    "r_delta_ebitda", "gr_delta_ebitda",
    "r_revenue_gr",
]

LGBM_PARAMS = dict(
    n_estimators=800, learning_rate=0.01, max_depth=5, num_leaves=63,
    subsample=0.8, colsample_bytree=0.8, min_child_samples=20,
    min_gain_to_split=0.0, reg_alpha=0.0, reg_lambda=0.0,
    n_jobs=-1, verbose=-1, random_state=42,
)


def load_data():
    log.info(f"피처 로드: {FEATURE_FILE.name} ...")
    df = pd.read_parquet(FEATURE_FILE)
    df["date"] = pd.to_datetime(df["date"])
    df.sort_values("date", inplace=True)
    feat_cols = [c for c in df.columns if c.startswith("r_") or c.startswith("gr_")]
    log.info(f"  행: {len(df):,}  피처: {len(feat_cols)}개  기간: {df['date'].min().date()}~{df['date'].max().date()}")
    return df, feat_cols


def make_residual(X_tr, y_tr, X_te, y_te):
    """비선형 PORT 잔차 타겟 (선형+2차항 Ridge)."""
    port_cols = [c for c in PORT_FACTORS if c in X_tr.columns]
    Xp_tr = X_tr[port_cols].fillna(0.5).values
    Xp_te = X_te[port_cols].fillna(0.5).values
    Xp_tr_poly = np.hstack([Xp_tr, (Xp_tr - 0.5) ** 2])
    Xp_te_poly = np.hstack([Xp_te, (Xp_te - 0.5) ** 2])
    ridge = Ridge(alpha=0.01, fit_intercept=False)
    ridge.fit(Xp_tr_poly, y_tr)
    return (
        pd.Series(y_tr.values - ridge.predict(Xp_tr_poly), index=y_tr.index),
        pd.Series(y_te.values - ridge.predict(Xp_te_poly), index=y_te.index),
    )


def run_quarter(df, feat_cols, q_start, q_end, use_residual):
    mask_tr = (df["date"] >= pd.Timestamp(START_DATE)) & (df["date"] < q_start)
    mask_te = (df["date"] >= q_start) & (df["date"] <= q_end)

    if mask_tr.sum() < 10_000 or mask_te.sum() < 500:
        log.warning(f"  데이터 부족: train={mask_tr.sum()} test={mask_te.sum()}")
        return None

    X_tr = df.loc[mask_tr, feat_cols]
    y_tr = df.loc[mask_tr, "target_neutral"]
    X_te = df.loc[mask_te, feat_cols]
    y_te = df.loc[mask_te, "target_neutral"]

    y_tr_fit = y_tr
    if use_residual:
        y_tr_fit, _ = make_residual(X_tr, y_tr, X_te, y_te)

    model = lgb.LGBMRegressor(**LGBM_PARAMS)
    model.fit(
        X_tr, y_tr_fit,
        eval_set=[(X_te, y_te)],
        callbacks=[lgb.early_stopping(60, verbose=False), lgb.log_evaluation(0)],
    )

    pred = model.predict(X_te)
    pred_s   = pd.Series(pred, index=X_te.index)
    te_dates = df.loc[mask_te, "date"]
    ic_daily = (
        pd.concat([pred_s.rename("pred"), y_te.rename("actual"), te_dates], axis=1)
        .groupby("date")
        .apply(lambda g: g["pred"].corr(g["actual"]))
    )
    return {
        "q_start": q_start, "q_end": q_end,
        "ic": ic_daily.mean(),
        "n_train": mask_tr.sum(), "n_test": mask_te.sum(),
        "n_trees": model.best_iteration_,
        "importance": pd.Series(model.feature_importances_, index=feat_cols),
        "pred_s": pred_s, "actual_s": y_te,
    }


def run_walkforward(use_residual=False):
    df, feat_cols = load_data()
    mode_tag = "CORR-aware(residual)" if use_residual else "standard"
    log.info(f"Walk-forward 시작 — 모드: {mode_tag}  분기: {len(TEST_QUARTERS)}")

    results, all_preds, importance_list = [], [], []

    for q_start_s, q_end_s in TEST_QUARTERS:
        q_start = pd.Timestamp(q_start_s)
        q_end   = pd.Timestamp(q_end_s)
        log.info(f"\n── {q_start_s} ~ {q_end_s} ──")

        r = run_quarter(df, feat_cols, q_start, q_end, use_residual)
        if r is None:
            continue
        log.info(f"  IC={r['ic']:.4f}  train={r['n_train']:,}  test={r['n_test']:,}  trees={r['n_trees']}")
        results.append({"quarter": q_start_s[:7], "ic": r["ic"],
                        "n_train": r["n_train"], "n_test": r["n_test"], "n_trees": r["n_trees"]})
        all_preds.append(pd.DataFrame({"quarter": q_start_s[:7],
                                       "pred": r["pred_s"], "actual": r["actual_s"]}))
        importance_list.append(r["importance"].rename(q_start_s[:7]))

    if not results:
        log.error("유효한 분기 결과 없음")
        return

    res_df     = pd.DataFrame(results)
    wf_ic_mean = res_df["ic"].mean()
    wf_ic_std  = res_df["ic"].std()
    sharpe_est = wf_ic_mean / wf_ic_std if wf_ic_std > 0 else 0

    imp_df      = pd.concat(importance_list, axis=1)
    rank_df     = imp_df.rank(ascending=False)
    mean_rank   = rank_df.mean(axis=1).sort_values()
    rank_std    = rank_df.std(axis=1)
    stable_features = pd.DataFrame({
        "mean_rank": mean_rank,
        "rank_std":  rank_std[mean_rank.index],
    }).head(15)

    pd.concat(all_preds).to_parquet(DATA_DIR / "wf_results.parquet", index=True)

    report_path = REPORTS_DIR / "wf_report.txt"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("=" * 60 + "\n")
        f.write(f"Walk-forward Validation  모드: {mode_tag}\n")
        f.write("=" * 60 + "\n\n")
        f.write("[ 분기별 IC ]\n")
        f.write(res_df[["quarter", "ic", "n_train", "n_test"]].to_string(index=False))
        f.write(f"\n\nWF IC mean : {wf_ic_mean:.4f}\n")
        f.write(f"WF IC std  : {wf_ic_std:.4f}\n")
        f.write(f"IC Sharpe  : {sharpe_est:.2f}\n")
        f.write(f"양수 분기  : {(res_df['ic'] > 0).sum()}/{len(res_df)}\n\n")
        f.write("[ 안정적 피처 ]\n")
        f.write(stable_features.to_string())

    log.info("\n" + "=" * 60)
    log.info(f"WF IC: {wf_ic_mean:.4f} ± {wf_ic_std:.4f}  Sharpe: {sharpe_est:.2f}")
    log.info(f"보고서: {report_path}")
    return res_df, stable_features


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--residual", action="store_true")
    args = parser.parse_args()
    run_walkforward(use_residual=args.residual)
