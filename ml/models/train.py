"""
LightGBM 학습 + SHAP 분석

실행: python models/train.py [--residual]
출력:
  data/model.pkl              — 학습된 모델
  data/shap_importance.csv    — 피처별 평균 |SHAP|
  data/shap_values.parquet    — 전체 SHAP 행렬
  reports/shap_summary.png    — SHAP summary plot
  reports/shap_interaction.png — 상위 피처 쌍 interaction
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import logging
import warnings
import joblib
import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
import lightgbm as lgb
import shap

from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import root_mean_squared_error

from config import (DATA_DIR, REPORTS_DIR, START_DATE, TRAIN_END, TEST_START,
                    FORWARD_DAYS, MODEL_FILE, SHAP_IMP, SHAP_FILE, FEATURE_FILE)

matplotlib.use("Agg")
warnings.filterwarnings("ignore")
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

PORT_FACTORS = [
    "r_rev_63d", "r_rev_21d", "r_rev_5d",
    "r_arg_min_21",
    "r_roa", "r_ebitda_a", "r_roe", "r_ebitda_rev",
    "gr_ebitda_a", "gr_fcf_a",
    "r_delta_ebitda", "gr_delta_ebitda",
    "r_revenue_gr",
]


def load_data():
    log.info("피처 행렬 로드 ...")
    df = pd.read_parquet(FEATURE_FILE)
    df["date"] = pd.to_datetime(df["date"])
    df.sort_values("date", inplace=True)

    feat_cols = [c for c in df.columns if c.startswith("r_") or c.startswith("gr_")]
    X = df[feat_cols]
    y = df["target_neutral"]

    mask_train = (df["date"] >= START_DATE) & (df["date"] <= TRAIN_END)
    mask_test  = df["date"] >= TEST_START

    X_train, y_train = X[mask_train], y[mask_train]
    X_test,  y_test  = X[mask_test],  y[mask_test]

    log.info(f"  학습: {mask_train.sum():,}행  테스트: {mask_test.sum():,}행  피처: {len(feat_cols)}개")
    return X_train, y_train, X_test, y_test, df[mask_test]


def compute_residual_target(X_train, y_train, X_test, y_test):
    """
    비선형 PORT 잔차 타겟 — CORR-aware 학습용.
    2차 항 (X-0.5)^2 추가: abs/sqrt 패턴도 Ridge로 제거.
    """
    from sklearn.linear_model import Ridge

    port_cols = [c for c in PORT_FACTORS if c in X_train.columns]
    Xp_tr = X_train[port_cols].fillna(0.5).values
    Xp_te = X_test[port_cols].fillna(0.5).values

    Xp_tr_poly = np.hstack([Xp_tr, (Xp_tr - 0.5) ** 2])
    Xp_te_poly = np.hstack([Xp_te, (Xp_te - 0.5) ** 2])

    ridge = Ridge(alpha=0.01, fit_intercept=False)
    ridge.fit(Xp_tr_poly, y_train)

    y_tr_resid = y_train - ridge.predict(Xp_tr_poly)
    y_te_resid = y_test  - ridge.predict(Xp_te_poly)

    var_exp = 1 - y_tr_resid.var() / y_train.var()
    log.info(f"  잔차 타겟: PORT {len(port_cols)}개 + 2차항  설명분산={var_exp:.1%}")

    return pd.Series(y_tr_resid, index=y_train.index), pd.Series(y_te_resid, index=y_test.index)


def cv_evaluate(X_train: pd.DataFrame, y_train: pd.Series) -> dict:
    log.info("시계열 교차검증 (5-fold) ...")
    tscv = TimeSeriesSplit(n_splits=5, gap=FORWARD_DAYS)

    scores = []
    for fold, (tr_idx, val_idx) in enumerate(tscv.split(X_train), 1):
        model = lgb.LGBMRegressor(
            n_estimators=500, learning_rate=0.02, max_depth=5, num_leaves=63,
            subsample=0.8, colsample_bytree=0.8, min_child_samples=20,
            min_gain_to_split=0.0, reg_alpha=0.0, reg_lambda=0.0,
            n_jobs=-1, random_state=42, verbose=-1,
        )
        model.fit(
            X_train.iloc[tr_idx], y_train.iloc[tr_idx],
            eval_set=[(X_train.iloc[val_idx], y_train.iloc[val_idx])],
            callbacks=[lgb.early_stopping(80, verbose=False), lgb.log_evaluation(0)],
        )
        pred = model.predict(X_train.iloc[val_idx])
        rmse = root_mean_squared_error(y_train.iloc[val_idx], pred)
        ic   = pd.Series(pred).corr(y_train.iloc[val_idx].reset_index(drop=True))
        scores.append({"fold": fold, "rmse": rmse, "ic": ic, "n_trees": model.best_iteration_})
        log.info(f"  Fold {fold}: IC={ic:.4f}  RMSE={rmse:.5f}  trees={model.best_iteration_}")

    cv_ic = np.mean([s["ic"] for s in scores])
    log.info(f"  평균 IC: {cv_ic:.4f}")
    return {"cv_ic": cv_ic, "folds": scores}


def train_final(X_train, y_train, X_test, y_test):
    log.info("최종 모델 학습 ...")
    model = lgb.LGBMRegressor(
        n_estimators=1000, learning_rate=0.01, max_depth=5, num_leaves=63,
        subsample=0.8, colsample_bytree=0.8, min_child_samples=20,
        min_gain_to_split=0.0, reg_alpha=0.0, reg_lambda=0.0,
        n_jobs=-1, verbose=-1, random_state=42,
    )
    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        callbacks=[lgb.early_stopping(100, verbose=False), lgb.log_evaluation(100)],
    )
    pred_os = model.predict(X_test)
    ic_os   = pd.Series(pred_os).corr(y_test.reset_index(drop=True))
    log.info(f"OS IC: {ic_os:.4f}")
    joblib.dump(model, MODEL_FILE)
    log.info(f"모델 저장: {MODEL_FILE}")
    return model


def run_shap(model, X_test, test_meta):
    log.info("SHAP 값 계산 ...")
    sample_size = min(50_000, len(X_test))
    idx = np.random.choice(len(X_test), sample_size, replace=False)
    X_sample = X_test.iloc[idx]

    explainer   = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(X_sample)

    importance = pd.DataFrame({
        "feature":       X_test.columns,
        "mean_abs_shap": np.abs(shap_values).mean(axis=0),
        "mean_shap":     shap_values.mean(axis=0),
    }).sort_values("mean_abs_shap", ascending=False).reset_index(drop=True)
    importance["rank"]      = range(1, len(importance) + 1)
    importance["direction"] = importance["mean_shap"].apply(
        lambda x: "↑ 높을수록 수익" if x > 0 else "↓ 낮을수록 수익"
    )

    importance.to_csv(SHAP_IMP, index=False)
    log.info(f"SHAP 중요도 저장: {SHAP_IMP}")
    log.info("\n" + importance.head(10).to_string(index=False))

    pd.DataFrame(shap_values, columns=X_test.columns).to_parquet(SHAP_FILE, index=False)

    log.info("SHAP summary plot ...")
    plt.figure(figsize=(10, 7))
    shap.summary_plot(shap_values, X_sample, show=False, max_display=15)
    plt.tight_layout()
    plt.savefig(REPORTS_DIR / "shap_summary.png", dpi=150, bbox_inches="tight")
    plt.close()

    log.info("SHAP interaction plot ...")
    top5 = importance.head(5)["feature"].tolist()
    inter = explainer.shap_interaction_values(X_sample[top5])
    inter_mean = np.abs(inter).mean(axis=0)

    import seaborn as sns
    plt.figure(figsize=(7, 6))
    sns.heatmap(
        inter_mean,
        xticklabels=[f.replace("r_", "") for f in top5],
        yticklabels=[f.replace("r_", "") for f in top5],
        annot=True, fmt=".4f", cmap="YlOrRd", linewidths=0.5,
    )
    plt.title("SHAP Interaction — 비대각: 피처 쌍 시너지")
    plt.tight_layout()
    plt.savefig(REPORTS_DIR / "shap_interaction.png", dpi=150, bbox_inches="tight")
    plt.close()
    log.info(f"플롯 저장: {REPORTS_DIR}/shap_*.png")

    return importance


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--residual", action="store_true",
                        help="CORR-aware 잔차 타겟 모드")
    args = parser.parse_args()

    X_train, y_train, X_test, y_test, test_meta = load_data()

    if args.residual:
        log.info("=" * 55)
        log.info("CORR-aware 모드: 포트폴리오 잔차로 학습")
        log.info("=" * 55)
        y_train, y_test_r = compute_residual_target(X_train, y_train, X_test, y_test)
    else:
        y_test_r = y_test

    cv_result  = cv_evaluate(X_train, y_train)
    model      = train_final(X_train, y_train, X_test, y_test_r)
    importance = run_shap(model, X_test, test_meta)

    mode = "CORR-aware(residual)" if args.residual else "standard"
    log.info("=" * 55)
    log.info(f"[{mode}]  교차검증 평균 IC : {cv_result['cv_ic']:.4f}")
    log.info(f"상위 3개 신호: {importance.head(3)['feature'].tolist()}")
    log.info("학습 완료 ✓  →  python genetic/gp.py 로 GP 탐색")
