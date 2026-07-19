"""
Step 17: Optuna Walk-forward 하이퍼파라미터 최적화

Walk-forward 8분기에서 각 fold마다 Optuna로 LightGBM HP를 동적 최적화.
현재 고정 HP (lr=0.01, depth=5, leaves=63) → 분기별 최적 HP.

핵심 아이디어:
  - 분기마다 시장 특성이 다름 (예: 2022 금리쇼크 vs 2024 AI 붐)
  - 고정 HP는 평균적으로 무난하지만 각 분기에서는 최적 아님
  - Optuna로 각 fold 직전 구간을 validation으로 HP 탐색
  - 최적 HP로 재학습 후 테스트 fold IC 측정

기준선: 13_walkforward.py IC Sharpe = 2.29 (5d target)
       14_multi_decay.py Decay=10  IC Sharpe = 2.64

실행: python 17_optuna_wf.py [--trials 30] [--residual]
설치: pip install optuna
출력: optuna_wf_report.txt, data/optimal_hp.json
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))


import json
import logging
import warnings
import argparse
import numpy as np
import pandas as pd
import lightgbm as lgb
from pathlib import Path
from scipy.stats import spearmanr
from sklearn.linear_model import Ridge

warnings.filterwarnings("ignore")
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

try:
    import optuna
    optuna.logging.set_verbosity(optuna.logging.WARNING)
except ImportError:
    raise SystemExit("optuna 필요: py -m pip install optuna")

from config import DATA_DIR, START_DATE

# v7 우선, 없으면 v6 fallback
FEATURE_FILE = DATA_DIR / "features_v7.parquet"
if not FEATURE_FILE.exists():
    FEATURE_FILE = DATA_DIR / "features_v6.parquet"
    log.warning(f"features_v7 없음 → features_v6 사용 (먼저 python 16_gr_expand.py 실행 권장)")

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


# ── 데이터 로드 ─────────────────────────────────────────────────────────

def load_data():
    log.info(f"피처 로드: {FEATURE_FILE.name} ...")
    df = pd.read_parquet(FEATURE_FILE)
    df["date"] = pd.to_datetime(df["date"])
    df.sort_values("date", inplace=True)
    feat_cols = [c for c in df.columns if c.startswith("r_") or c.startswith("gr_")]
    log.info(f"  행: {len(df):,}  피처: {len(feat_cols)}개  기간: {df['date'].min().date()}~{df['date'].max().date()}")
    return df, feat_cols


# ── 비선형 잔차 타겟 ────────────────────────────────────────────────────

def make_residual(X_tr: pd.DataFrame, y_tr: pd.Series,
                  X_te: pd.DataFrame, y_te: pd.Series) -> tuple:
    """
    PORT_FACTORS + 2차 항(비선형 abs 패턴)으로 forward return 회귀 후 잔차 반환.

    2차 항 (X - 0.5)^2 추가 이유:
      rank 피처 r_* ∈ [0,1]이므로 (X - 0.5)^2는 극값(0 또는 1)에서 최대.
      이는 abs(delta_ebitda) 같은 U자형 패턴을 Ridge로 제거 가능하게 함.
      → GP가 abs/sqrt(delta_ebitda) 변환 대신 진짜 새 신호 탐색.
    """
    port_cols = [c for c in PORT_FACTORS if c in X_tr.columns]
    Xp_tr = X_tr[port_cols].fillna(0.5).values
    Xp_te = X_te[port_cols].fillna(0.5).values

    # 선형 + 2차 항 결합
    Xp_tr_poly = np.hstack([Xp_tr, (Xp_tr - 0.5) ** 2])
    Xp_te_poly = np.hstack([Xp_te, (Xp_te - 0.5) ** 2])

    ridge = Ridge(alpha=0.01, fit_intercept=False)
    ridge.fit(Xp_tr_poly, y_tr.values)

    resid_tr = y_tr.values - ridge.predict(Xp_tr_poly)
    resid_te = y_te.values - ridge.predict(Xp_te_poly)

    var_exp = 1 - np.var(resid_tr) / np.var(y_tr.values)
    log.info(f"    잔차 타겟: PORT {len(port_cols)}개 + 2차항  설명분산={var_exp:.1%}")

    return (
        pd.Series(resid_tr, index=y_tr.index),
        pd.Series(resid_te, index=y_te.index),
    )


# ── Optuna 목적 함수 ────────────────────────────────────────────────────

def _rank_ic(pred: np.ndarray, actual: np.ndarray) -> float:
    if len(pred) < 10 or np.std(pred) < 1e-10:
        return 0.0
    corr, _ = spearmanr(pred, actual)
    return float(corr) if not np.isnan(corr) else 0.0


def optuna_objective(trial, X_tr, y_tr, X_val, y_val, feat_cols):
    """검증 fold Spearman IC를 최대화하는 Optuna 목적 함수."""
    params = {
        "learning_rate":     trial.suggest_float("lr",      0.005, 0.08, log=True),
        "max_depth":         trial.suggest_int(  "depth",   3, 7),
        "num_leaves":        trial.suggest_int(  "leaves",  15, 127),
        "n_estimators":      trial.suggest_int(  "n_est",   300, 1500),
        "subsample":         trial.suggest_float("ss",      0.5, 1.0),
        "colsample_bytree":  trial.suggest_float("cs",      0.5, 1.0),
        "min_child_samples": trial.suggest_int(  "mcs",     10, 50),
        "reg_alpha":         trial.suggest_float("alpha",   0.0, 0.1),
        "reg_lambda":        trial.suggest_float("lambda_", 0.0, 0.1),
        "n_jobs": -1, "verbose": -1, "random_state": 42,
    }
    model = lgb.LGBMRegressor(**params)
    model.fit(
        X_tr[feat_cols].fillna(0.5), y_tr,
        eval_set=[(X_val[feat_cols].fillna(0.5), y_val)],
        callbacks=[lgb.early_stopping(40, verbose=False), lgb.log_evaluation(0)],
    )
    pred = model.predict(X_val[feat_cols].fillna(0.5))
    return _rank_ic(pred, y_val.values)


# ── 단일 분기 처리 ──────────────────────────────────────────────────────

def run_quarter(df: pd.DataFrame, feat_cols: list, q_start: str, q_end: str,
                n_trials: int, use_residual: bool) -> dict | None:
    mask_tr = (df["date"] >= pd.Timestamp(START_DATE)) & (df["date"] < pd.Timestamp(q_start))
    mask_te = (df["date"] >= pd.Timestamp(q_start))   & (df["date"] <= pd.Timestamp(q_end))

    if mask_tr.sum() < 10_000 or mask_te.sum() < 500:
        log.warning(f"  데이터 부족 — 건너뜀 (train={mask_tr.sum()}, test={mask_te.sum()})")
        return None

    X_tr = df.loc[mask_tr, feat_cols]
    y_tr = df.loc[mask_tr, "target_neutral"]
    X_te = df.loc[mask_te, feat_cols]
    y_te = df.loc[mask_te, "target_neutral"]

    y_tr_fit = y_tr
    if use_residual:
        y_tr_fit, _ = make_residual(X_tr, y_tr, X_te, y_te)

    # ── Optuna: 학습 데이터 마지막 15%를 HP 탐색 검증용으로 사용 ──────
    split = int(len(X_tr) * 0.85)
    X_opt_tr  = X_tr.iloc[:split]
    y_opt_tr  = y_tr_fit.iloc[:split]
    X_opt_val = X_tr.iloc[split:]
    y_opt_val = y_tr.iloc[split:]  # 원본 y로 검증 (잔차 아님)

    study = optuna.create_study(
        direction="maximize",
        sampler=optuna.samplers.TPESampler(seed=42, n_startup_trials=10),
    )
    study.optimize(
        lambda t: optuna_objective(t, X_opt_tr, y_opt_tr, X_opt_val, y_opt_val, feat_cols),
        n_trials=n_trials,
        show_progress_bar=False,
    )

    best_hp    = study.best_params
    best_val_ic = study.best_value
    log.info(f"  최적 HP: lr={best_hp['lr']:.4f} depth={best_hp['depth']} "
             f"leaves={best_hp['leaves']} n_est={best_hp['n_est']}  "
             f"검증IC={best_val_ic:.4f}")

    # ── 최적 HP로 전체 학습 후 테스트 fold 평가 ──────────────────────
    final_params = {
        "learning_rate":     best_hp["lr"],
        "max_depth":         best_hp["depth"],
        "num_leaves":        best_hp["leaves"],
        "n_estimators":      best_hp["n_est"],
        "subsample":         best_hp["ss"],
        "colsample_bytree":  best_hp["cs"],
        "min_child_samples": best_hp["mcs"],
        "reg_alpha":         best_hp["alpha"],
        "reg_lambda":        best_hp["lambda_"],
        "n_jobs": -1, "verbose": -1, "random_state": 42,
    }
    model = lgb.LGBMRegressor(**final_params)
    model.fit(
        X_tr[feat_cols].fillna(0.5), y_tr_fit,
        eval_set=[(X_te[feat_cols].fillna(0.5), y_te)],
        callbacks=[lgb.early_stopping(80, verbose=False), lgb.log_evaluation(0)],
    )

    pred = model.predict(X_te[feat_cols].fillna(0.5))

    te_dates = df.loc[mask_te, "date"]
    eval_df  = pd.DataFrame({"pred": pred, "actual": y_te.values, "date": te_dates.values})
    ic_daily = eval_df.groupby("date").apply(
        lambda g: _rank_ic(g["pred"].values, g["actual"].values)
    )
    mean_ic = ic_daily.mean()

    # 피처 중요도
    imp = pd.Series(model.feature_importances_, index=feat_cols)

    log.info(f"  테스트 IC={mean_ic:.4f}")

    return {
        "quarter":     q_start[:7],
        "ic":          mean_ic,
        "best_hp":     best_hp,
        "best_val_ic": best_val_ic,
        "n_trials":    n_trials,
        "n_train":     int(mask_tr.sum()),
        "n_test":      int(mask_te.sum()),
        "importance":  imp,
    }


# ── 메인 ────────────────────────────────────────────────────────────────

def run(n_trials: int = 30, use_residual: bool = False):
    df, feat_cols = load_data()
    mode = "CORR-aware(residual)" if use_residual else "standard"
    log.info(f"Optuna Walk-forward 시작 — 모드: {mode}  trials/fold: {n_trials}")

    results      = []
    all_hp       = {}
    importance_list = []

    for q_start, q_end in TEST_QUARTERS:
        log.info(f"\n── {q_start} ~ {q_end} ──")
        r = run_quarter(df, feat_cols, q_start, q_end, n_trials, use_residual)
        if r is None:
            continue
        results.append(r)
        all_hp[r["quarter"]] = r["best_hp"]
        importance_list.append(r["importance"].rename(r["quarter"]))

    if not results:
        log.error("유효한 분기 결과 없음")
        return

    ics     = [r["ic"] for r in results]
    ic_mean = np.mean(ics)
    ic_std  = np.std(ics)
    sharpe  = ic_mean / ic_std if ic_std > 0 else 0.0
    n_pos   = sum(ic > 0 for ic in ics)

    # 피처 안정성
    imp_df    = pd.concat(importance_list, axis=1)
    rank_df   = imp_df.rank(ascending=False)
    mean_rank = rank_df.mean(axis=1).sort_values()
    rank_std  = rank_df.std(axis=1)
    stable = pd.DataFrame({"mean_rank": mean_rank, "rank_std": rank_std[mean_rank.index]}).head(15)

    # HP 저장
    hp_path = DATA_DIR / "optimal_hp.json"
    with open(hp_path, "w") as f:
        json.dump(all_hp, f, indent=2)

    # 리포트
    rep_path = Path(__file__).parent / "optuna_wf_report.txt"
    with open(rep_path, "w", encoding="utf-8") as f:
        f.write("=" * 65 + "\n")
        f.write("Optuna Walk-forward 최적화 보고서\n")
        f.write(f"피처 파일: {FEATURE_FILE.name}  모드: {mode}  trials/fold: {n_trials}\n")
        f.write("=" * 65 + "\n\n")

        f.write("[ 분기별 결과 ]\n")
        header = f"{'Quarter':<10} {'Test IC':>9} {'Val IC':>8} {'lr':>8} {'depth':>6} {'leaves':>7} {'n_est':>6}\n"
        f.write(header)
        f.write("-" * 60 + "\n")
        for r in results:
            hp = r["best_hp"]
            f.write(
                f"{r['quarter']:<10} {r['ic']:9.4f} {r['best_val_ic']:8.4f} "
                f"{hp['lr']:8.4f} {hp['depth']:6d} {hp['leaves']:7d} {hp['n_est']:6d}\n"
            )

        f.write(f"\n기준선 (고정 HP, features_v6):\n")
        f.write(f"  13_walkforward.py WF IC Sharpe = 2.29  (5d target)\n")
        f.write(f"  14_multi_decay.py Decay=10  IC Sharpe = 2.64\n\n")
        f.write(f"Optuna 결과:\n")
        f.write(f"  WF IC mean : {ic_mean:.4f}\n")
        f.write(f"  WF IC std  : {ic_std:.4f}\n")
        f.write(f"  IC Sharpe  : {sharpe:.2f}\n")
        f.write(f"  양수 분기  : {n_pos}/{len(results)}\n\n")

        f.write("[ 안정적 피처 상위 15 ]\n")
        f.write(stable.to_string())
        f.write("\n\n")

        f.write("[ 분기별 최적 HP ]\n")
        f.write(json.dumps(all_hp, indent=2))

    log.info("\n" + "=" * 65)
    log.info(f"WF IC mean : {ic_mean:.4f}  std: {ic_std:.4f}")
    log.info(f"IC Sharpe  : {sharpe:.2f}  (기준: 2.29→2.64)")
    log.info(f"양수 분기  : {n_pos}/{len(results)}")
    log.info(f"\n상위 5 안정 피처:\n{stable.head(5).to_string()}")
    log.info(f"\n보고서: {rep_path}")
    log.info(f"최적 HP: {hp_path}")
    log.info("Direction ③ Optuna Walk-forward 완료 ✓")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials",   type=int,  default=30,
                        help="Optuna trials per fold (기본 30, 빠른 테스트: 10)")
    parser.add_argument("--residual", action="store_true",
                        help="CORR-aware 잔차 타겟 모드 (기존 포트와 독립적 신호 탐색)")
    args = parser.parse_args()
    run(n_trials=args.trials, use_residual=args.residual)
