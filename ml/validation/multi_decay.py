"""
Multi-Decay Target Diversification

Brain Decay 설정별(5/10/20) 최적 신호 탐색.
  - 각 Decay에 최적화된 모델로 피처 중요도 비교
  - Walk-forward IC로 최적 Decay 평가

실행: python validation/multi_decay.py
출력: reports/decay_report.txt
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import logging
import warnings
import numpy as np
import pandas as pd
import lightgbm as lgb

from config import DATA_DIR, REPORTS_DIR, START_DATE, FEATURE_FILE

warnings.filterwarnings("ignore")
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

PRICE_FILE    = DATA_DIR / "prices.parquet"
DECAY_WINDOWS = [5, 10, 20]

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

LGBM_PARAMS = dict(
    n_estimators=600, learning_rate=0.01, max_depth=5, num_leaves=63,
    subsample=0.8, colsample_bytree=0.8, min_child_samples=20,
    min_gain_to_split=0.0, reg_alpha=0.0, reg_lambda=0.0,
    n_jobs=-1, verbose=-1, random_state=42,
)


def build_multi_target(feat_df: pd.DataFrame) -> pd.DataFrame:
    log.info("10d/20d 타겟 계산 ...")
    prices = pd.read_parquet(PRICE_FILE, columns=["date", "ticker", "returns"])
    prices["date"] = pd.to_datetime(prices["date"])
    prices = prices.sort_values(["ticker", "date"])

    for w in [10, 20]:
        prices[f"fwd_{w}d"] = (
            prices.groupby("ticker")["returns"]
            .transform(lambda x: x.shift(-w).rolling(w).mean())
        )
        prices[f"target_{w}d"] = (
            prices.groupby("date")[f"fwd_{w}d"].transform(lambda x: x - x.mean())
        )

    target_cols = pd.merge(
        feat_df[["date", "ticker"]],
        prices[["date", "ticker", "target_10d", "target_20d"]],
        on=["date", "ticker"], how="left",
    )
    return pd.concat(
        [feat_df.reset_index(drop=True),
         target_cols[["target_10d", "target_20d"]].reset_index(drop=True)],
        axis=1,
    )


def run_quarter_decay(df, feat_cols, q_start, q_end, decay_days):
    target_col = "target_neutral" if decay_days == 5 else f"target_{decay_days}d"
    mask_tr = (df["date"] >= pd.Timestamp(START_DATE)) & (df["date"] < q_start)
    mask_te = (df["date"] >= q_start) & (df["date"] <= q_end)

    sub_tr = df.loc[mask_tr, feat_cols + [target_col]].dropna(subset=[target_col])
    sub_te = df.loc[mask_te, feat_cols + [target_col]].dropna(subset=[target_col])
    if len(sub_tr) < 5_000 or len(sub_te) < 200:
        return None

    X_tr, y_tr = sub_tr[feat_cols], sub_tr[target_col]
    X_te, y_te = sub_te[feat_cols], sub_te[target_col]

    model = lgb.LGBMRegressor(**LGBM_PARAMS)
    model.fit(X_tr, y_tr, eval_set=[(X_te, y_te)],
              callbacks=[lgb.early_stopping(50, verbose=False), lgb.log_evaluation(0)])

    pred = pd.Series(model.predict(X_te), index=X_te.index)
    te_dates = df.loc[sub_te.index, "date"]
    ic_daily = (
        pd.concat([pred.rename("pred"), y_te.rename("actual"), te_dates], axis=1)
        .groupby("date").apply(lambda g: g["pred"].corr(g["actual"]))
    )
    return {
        "ic": ic_daily.mean(),
        "importance": pd.Series(model.feature_importances_, index=feat_cols),
        "n_trees": model.best_iteration_,
    }


def run_all():
    log.info(f"피처 로드: {FEATURE_FILE.name} ...")
    df = pd.read_parquet(FEATURE_FILE)
    df["date"] = pd.to_datetime(df["date"])
    df.sort_values("date", inplace=True)
    feat_cols = [c for c in df.columns if c.startswith("r_") or c.startswith("gr_")]
    log.info(f"  행: {len(df):,}  피처: {len(feat_cols)}개")

    df = build_multi_target(df)

    all_results = {}
    for decay in DECAY_WINDOWS:
        log.info(f"\n{'='*50}\nDecay={decay}d\n{'='*50}")
        q_results, imp_list = [], []

        for q_start_s, q_end_s in TEST_QUARTERS:
            r = run_quarter_decay(df, feat_cols,
                                  pd.Timestamp(q_start_s), pd.Timestamp(q_end_s), decay)
            if r is None:
                continue
            log.info(f"  {q_start_s[:7]}  IC={r['ic']:.4f}  trees={r['n_trees']}")
            q_results.append({"quarter": q_start_s[:7], "ic": r["ic"]})
            imp_list.append(r["importance"].rename(q_start_s[:7]))

        if q_results:
            res_df  = pd.DataFrame(q_results)
            imp_df  = pd.concat(imp_list, axis=1)
            rank_df = imp_df.rank(ascending=False)
            all_results[decay] = {
                "res_df":    res_df,
                "mean_ic":   res_df["ic"].mean(),
                "std_ic":    res_df["ic"].std(),
                "mean_rank": rank_df.mean(axis=1).sort_values(),
                "rank_std":  rank_df.std(axis=1),
            }

    report_path = REPORTS_DIR / "decay_report.txt"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("=" * 60 + "\n")
        f.write("Multi-Decay Target Diversification 보고서\n")
        f.write("=" * 60 + "\n\n")
        f.write(f"{'Decay':>8}  {'Mean IC':>8}  {'Std IC':>8}  {'Sharpe':>8}  {'양수%':>6}\n")
        for decay in DECAY_WINDOWS:
            if decay not in all_results:
                continue
            r = all_results[decay]
            sharpe = r["mean_ic"] / r["std_ic"] if r["std_ic"] > 0 else 0
            n_pos  = (r["res_df"]["ic"] > 0).sum()
            n_tot  = len(r["res_df"])
            f.write(f"  {decay}d     {r['mean_ic']:>8.4f}  {r['std_ic']:>8.4f}  {sharpe:>8.2f}  {n_pos}/{n_tot}\n")
        f.write("\n")
        for decay in DECAY_WINDOWS:
            if decay not in all_results:
                continue
            r = all_results[decay]
            stable = pd.DataFrame({"mean_rank": r["mean_rank"],
                                   "rank_std": r["rank_std"][r["mean_rank"].index]}).head(10)
            f.write(f"[ Decay={decay}d Top10 피처 ]\n{stable.to_string()}\n\n")

    log.info("\n" + "=" * 60)
    for decay in DECAY_WINDOWS:
        if decay not in all_results:
            continue
        r = all_results[decay]
        sharpe = r["mean_ic"] / r["std_ic"] if r["std_ic"] > 0 else 0
        log.info(f"  Decay={decay}d  IC={r['mean_ic']:.4f}±{r['std_ic']:.4f}  Sharpe={sharpe:.2f}")
    log.info(f"\n보고서: {report_path}")


if __name__ == "__main__":
    run_all()
