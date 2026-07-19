"""
Genetic Programming — 자동 Alpha 표현식 진화

gplearn으로 Brain FASTEXPR 호환 수식을 자동 탐색.
피처 공간(r_*, gr_*)에서 Spearman IC 최대화 수식 진화 → Brain 번역.

실행:
  python genetic/gp.py                                    # 기본 (5d, non-residual)
  python genetic/gp.py --decay 10 --residual             # Decay=10 CORR-aware
  python genetic/gp.py --decay 10 --residual --pop 5000 --gen 50 --seed 999

출력:
  genetic/candidates/genetic_alphas[_d10_residual].py
  reports/genetic_report[_d10_residual].txt
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import logging
import warnings
import joblib
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

try:
    from gplearn.genetic import SymbolicRegressor
    from gplearn.fitness import make_fitness
    from gplearn.functions import make_function
except ImportError:
    raise SystemExit("gplearn 필요: py -m pip install gplearn")

from config import (DATA_DIR, REPORTS_DIR, CANDIDATES_DIR,
                    START_DATE, TRAIN_END, TEST_START, FEATURE_FILE)


# ── 피처→Brain FASTEXPR 매핑 ─────────────────────────────────────────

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
    "lev":           "ts_backfill(debt,90)/ts_backfill(equity,90)",
    "buyback":       "-ts_delta(ts_backfill(sharesout,90),90)/ts_backfill(sharesout,90)",
    "asset_gr":      "-ts_delta(ts_backfill(assets,90),90)/ts_backfill(assets,90)",
    "inv_int":       "(ts_backfill(capex,90)+ts_backfill(goodwill,90))/ts_backfill(assets,90)",
    "delta_ebitda":  "ts_delta(ts_backfill(ebitda,90),252)",
    "delta_ni_roa":  "ts_delta(ts_backfill(income,90)/ts_backfill(assets,90),252)",
    "revenue_gr":    "ts_delta(ts_backfill(revenue,90),252)/(ts_backfill(revenue,90)+0.001)",
    "net_debt_a":    "(ts_backfill(debt,90)-ts_backfill(cash,90))/ts_backfill(assets,90)",
    "capex_int":     "ts_backfill(capex,90)/(ts_backfill(ebitda,90)+0.0001)",
    "equity_gr":     "ts_delta(ts_backfill(equity,90),252)/ts_backfill(equity,90)",
    "snt":           "ts_backfill(snt_social_value,5)",
    "capex_a":       "ts_backfill(capex,90)/ts_backfill(assets,90)",
    # group_rank(subindustry) — v5+ (CORR 낮춤)
    "gr_delta_ebitda": "group_rank(ts_delta(ts_backfill(ebitda,90),252), subindustry)",
    "gr_delta_ni_roa": "group_rank(ts_delta(ts_backfill(income,90)/ts_backfill(assets,90),252), subindustry)",
    "gr_revenue_gr":   "group_rank(ts_delta(ts_backfill(revenue,90),252), subindustry)",
    "gr_net_debt_a":   "group_rank((ts_backfill(debt,90)-ts_backfill(cash,90))/ts_backfill(assets,90), subindustry)",
    "gr_capex_int":    "group_rank(ts_backfill(capex,90)/ts_backfill(assets,90), subindustry)",
    "gr_equity_gr":    "group_rank(ts_delta(ts_backfill(equity,90),252), subindustry)",
    "gr_arg_min_21":   "group_rank(-ts_arg_min(close,21), subindustry)",
    "gr_roa":          "group_rank(ts_backfill(return_on_assets,90), subindustry)",
    "gr_ebitda_a":     "group_rank(ts_backfill(ebitda,90)/ts_backfill(assets,90), subindustry)",
    "gr_fcf_a":        "group_rank((ts_backfill(cashflow_op,90)-ts_backfill(capex,90))/ts_backfill(assets,90), subindustry)",
    "gr_rev_63d":      "group_rank(ts_mean(returns,63), subindustry)",
    # v7 NEW — 16_gr_expand.py로 추가
    "gr_rev_5d":    "group_rank(ts_mean(returns,5), subindustry)",
    "gr_rev_21d":   "group_rank(ts_mean(returns,21), subindustry)",
    "gr_roe":       "group_rank(ts_backfill(return_equity,90), subindustry)",
    "gr_ebitda_rev":"group_rank(ts_backfill(ebitda,90)/ts_backfill(revenue,90), subindustry)",
    "gr_lev":       "group_rank(ts_backfill(debt,90)/ts_backfill(equity,90), subindustry)",
    "gr_asset_gr":  "group_rank(-ts_delta(ts_backfill(assets,90),90)/ts_backfill(assets,90), subindustry)",
    "gr_buyback":   "group_rank(-ts_delta(ts_backfill(sharesout,90),90)/ts_backfill(sharesout,90), subindustry)",
    "gr_vwap_dev":  "group_rank((close-vwap)/vwap, subindustry)",
    "gr_oc_ret":    "group_rank((close-open)/open, subindustry)",
    "gr_vol_ret":   "group_rank(ts_mean((volume/adv20)*returns,5), subindustry)",
    "gr_vol_ratio": "group_rank(volume/adv20, subindustry)",
    "gr_inv_int":   "group_rank((ts_backfill(capex,90)+ts_backfill(goodwill,90))/ts_backfill(assets,90), subindustry)",
    "gr_bb_pct":    "group_rank((close-ts_mean(close,20))/ts_std_dev(close,20), subindustry)",
    # v8 NEW — Parkinson vol + VRP proxy
    "parkinson_5":  "ts_std_dev(log(high/low),5)",
    "parkinson_30": "ts_std_dev(log(high/low),30)",
    "vrp_proxy":    "ts_std_dev(log(high/low),5)/ts_std_dev(log(high/low),30)",
    "gr_parkinson_5":  "group_rank(ts_std_dev(log(high/low),5), subindustry)",
    "gr_parkinson_30": "group_rank(ts_std_dev(log(high/low),30), subindustry)",
    "gr_vrp_proxy":    "group_rank(ts_std_dev(log(high/low),5)/ts_std_dev(log(high/low),30), subindustry)",
}


# ── 커스텀 함수 ───────────────────────────────────────────────────────

def _ic_metric(y_true, y_pred, w=None):
    from scipy.stats import spearmanr
    if np.std(y_pred) < 1e-10:
        return 1.0
    corr, _ = spearmanr(y_pred, y_true)
    return -abs(corr) if not np.isnan(corr) else 1.0

ic_fitness = make_fitness(function=_ic_metric, greater_is_better=False)

def _safe_div(x1, x2):
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(np.abs(x2) > 1e-10, x1 / x2, 0.0)

safe_div  = make_function(function=_safe_div,              name="div",  arity=2)
safe_sqrt = make_function(function=lambda x: np.sqrt(np.abs(x)), name="sqrt", arity=1)
safe_log  = make_function(function=lambda x: np.log(np.abs(x) + 1e-8), name="log", arity=1)


# ── 1. 데이터 ────────────────────────────────────────────────────────

def load_data(decay_days: int = 5):
    log.info(f"피처 로드: {FEATURE_FILE.name} ...")
    df = pd.read_parquet(FEATURE_FILE)
    df["date"] = pd.to_datetime(df["date"])
    df.sort_values("date", inplace=True)

    feat_cols = [c for c in df.columns if c.startswith("r_") or c.startswith("gr_")]
    X = df[feat_cols]

    if decay_days == 5:
        y = df["target_neutral"]
        log.info("  타겟: target_neutral (5d)")
    else:
        log.info(f"  타겟: {decay_days}d 계산 중 ...")
        prices = pd.read_parquet(DATA_DIR / "prices.parquet", columns=["date", "ticker", "returns"])
        prices["date"] = pd.to_datetime(prices["date"])
        prices = prices.sort_values(["ticker", "date"])
        prices[f"fwd_{decay_days}d"] = (
            prices.groupby("ticker")["returns"]
            .transform(lambda x: x.shift(-decay_days).rolling(decay_days).mean())
        )
        prices[f"target_{decay_days}d"] = (
            prices.groupby("date")[f"fwd_{decay_days}d"]
            .transform(lambda x: x - x.mean())
        )
        tgt = df[["date", "ticker"]].merge(
            prices[["date", "ticker", f"target_{decay_days}d"]], on=["date", "ticker"], how="left"
        )
        y = tgt[f"target_{decay_days}d"]
        y.index = df.index

    mask_train = (df["date"] >= START_DATE) & (df["date"] <= TRAIN_END)
    mask_test  = df["date"] >= TEST_START
    valid = y.notna()
    mask_train &= valid
    mask_test  &= valid

    log.info(f"  학습: {mask_train.sum():,}행  테스트: {mask_test.sum():,}행  피처: {len(feat_cols)}개")

    X_train = X[mask_train].fillna(0.5).values
    X_test  = X[mask_test].fillna(0.5).values
    y_train = y[mask_train].values
    y_test  = y[mask_test].values

    nan_cols = X[mask_train].isna().mean()
    if nan_cols.max() > 0:
        log.info(f"  NaN 채움: {(nan_cols > 0).sum()}개 피처 (최대 {nan_cols.max():.1%})")

    return X_train, y_train, X_test, y_test, feat_cols


def compute_residual_target(X_train, y_train, X_test, y_test, feat_cols):
    """
    비선형 PORT 잔차 타겟.
    2차 항 (X-0.5)^2: abs/sqrt(delta_ebitda) 등 U자형 패턴 제거
    → GP 수렴 탈출: delta_ebitda 변환 대신 진짜 새 신호 탐색.
    """
    from sklearn.linear_model import Ridge

    PORT_FACTORS = [
        # 단기 반전 — 포트폴리오 기존 보유 신호
        "r_rev_63d", "r_rev_21d", "r_rev_5d",
        # 수익성/펀더멘털 — 포트폴리오 기존 보유
        "r_roa", "r_ebitda_a", "r_roe", "r_ebitda_rev",
        "gr_ebitda_a", "gr_fcf_a",
        # GP 수렴 트랩 방지 (delta_ebitda 과도 수렴)
        "r_delta_ebitda", "gr_delta_ebitda",
        # NOTE: r_arg_min_21 제거 — 21일 버전은 포트폴리오 미보유,
        #       N11(IS=1.92)과 동일 신호 → GP가 탐색 가능해야 함
        # NOTE: r_revenue_gr 제거 — 260배치 실패 신호지만 새 피처이므로
        #       포트폴리오 "미보유" → CORR 충돌 없음
    ]
    col_idx  = {c: i for i, c in enumerate(feat_cols)}
    port_idx = [col_idx[c] for c in PORT_FACTORS if c in col_idx]
    port_names = [c for c in PORT_FACTORS if c in col_idx]

    Xp_tr = X_train[:, port_idx]
    Xp_te = X_test[:, port_idx]
    Xp_tr_poly = np.hstack([Xp_tr, (Xp_tr - 0.5) ** 2])
    Xp_te_poly = np.hstack([Xp_te, (Xp_te - 0.5) ** 2])

    ridge = Ridge(alpha=0.01, fit_intercept=False)
    ridge.fit(Xp_tr_poly, y_train)

    y_train_resid = y_train - ridge.predict(Xp_tr_poly)
    y_test_resid  = y_test  - ridge.predict(Xp_te_poly)

    var_exp = 1 - np.var(y_train_resid) / np.var(y_train)
    log.info(f"  잔차 타겟: PORT {len(port_names)}개 + 2차항  설명분산={var_exp:.1%}")
    log.info(f"  → abs/sqrt(delta_ebitda) 패턴 제거 → GP 수렴 탈출")

    return y_train_resid, y_test_resid


# ── 2. GP 실행 ───────────────────────────────────────────────────────

def run_gp(X_train, y_train, feat_cols, n_gen=50, pop_size=5000, seed=42, parsimony=0.0005):
    feature_names = [c.removeprefix("r_") for c in feat_cols]
    log.info(f"Genetic Programming 시작 (pop={pop_size}, gen={n_gen}) ...")
    log.info(f"  피처 {len(feature_names)}개: {feature_names[:5]}...")

    sr = SymbolicRegressor(
        population_size=pop_size, generations=n_gen, tournament_size=20,
        function_set=["add", "sub", "mul", safe_div, "abs", "neg", "inv", safe_sqrt, safe_log],
        metric=ic_fitness,
        parsimony_coefficient=parsimony,
        max_samples=0.9,
        p_crossover=0.7, p_subtree_mutation=0.1,
        p_hoist_mutation=0.05, p_point_mutation=0.1, p_point_replace=0.05,
        init_depth=(2, 5),
        warm_start=False,
        feature_names=feature_names,
        random_state=seed, n_jobs=-1, verbose=1,
    )
    sr.fit(X_train, y_train)
    log.info("GP 완료 ✓")
    return sr


# ── 3. 평가 + 번역 ──────────────────────────────────────────────────

def evaluate_programs(sr, X_test, y_test, feat_cols, top_n=20):
    from scipy.stats import spearmanr
    feature_names = [c.removeprefix("r_") for c in feat_cols]
    log.info(f"상위 {top_n}개 평가 중 ...")

    results = []
    hof = sr._programs[-1]
    sorted_progs = sorted(
        [p for p in hof if p is not None], key=lambda p: p.fitness_
    )[:top_n * 3]

    seen = set()
    for prog in sorted_progs:
        if len(results) >= top_n:
            break
        expr_str = str(prog)
        if expr_str in seen:
            continue
        seen.add(expr_str)

        pred = prog.execute(X_test)
        if np.std(pred) < 1e-10:
            continue
        corr, pval = spearmanr(pred, y_test)
        brain_expr = gp_to_brain(expr_str, feature_names)

        results.append({
            "rank": len(results) + 1, "gp_expr": expr_str, "brain_expr": brain_expr,
            "train_ic": -prog.fitness_, "os_ic": corr, "os_pval": pval,
            "depth": prog.depth_, "length": prog.length_,
        })

    df = pd.DataFrame(results)
    df.sort_values("os_ic", key=abs, ascending=False, inplace=True)
    df["rank"] = range(1, len(df) + 1)
    if len(df) > 0:
        log.info(f"  최고 OS IC: {df['os_ic'].abs().max():.4f}")
    return df


def gp_to_brain(gp_expr: str, feature_names: list) -> str:
    expr = gp_expr
    for fname in sorted(FEATURE_TO_BRAIN.keys(), key=len, reverse=True):
        if fname in expr:
            expr = expr.replace(fname, f"({FEATURE_TO_BRAIN[fname]})")
    op_map = {"mul(": "multiply(", "sub(": "subtract(", "add(": "add(",
               "neg(": "(-1*", "inv(": "(1/", "abs(": "abs(",
               "sqrt(": "sqrt(", "log(": "log("}
    for gp_op, brain_op in op_map.items():
        expr = expr.replace(gp_op, brain_op)
    return f"rank({expr})"


# ── 4. 출력 ──────────────────────────────────────────────────────────

def write_genetic_alphas(results: pd.DataFrame, settings_base: dict, suffix: str = ""):
    out_path = CANDIDATES_DIR / f"genetic_alphas{suffix}.py"
    valid = results[results["os_ic"].abs() > 0.01].head(10)

    lines = [
        "# Genetic Programming 알파 후보",
        f"# 생성: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')}",
        f"# 상위 {len(valid)}개 (OS IC > 0.01)",
        "", "ALPHAS = [",
    ]
    for _, row in valid.iterrows():
        expr = row["brain_expr"]
        if row["os_ic"] < 0 and expr.startswith("rank("):
            expr = "rank(-" + expr[5:]
        lines += [
            f"    # GP-{row['rank']}: Train IC={row['train_ic']:.4f}  OS IC={row['os_ic']:.4f}  "
            f"depth={row['depth']} len={row['length']}",
            f"    # 원본: {row['gp_expr'][:80]}",
            f'    {{"expr": "{expr}",',
            f'     "settings": {settings_base}}},', "",
        ]
    lines.append("]")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    log.info(f"유전 알파 저장: {out_path}")


def write_report(results: pd.DataFrame, sr, suffix: str = ""):
    rep_path = REPORTS_DIR / f"genetic_report{suffix}.txt"
    lines = [
        "=" * 65, "Genetic Programming 알파 탐색 보고서", "=" * 65, "",
        f"총 프로그램 수: {results['rank'].max() if len(results) else 0}",
        f"최고 OS |IC|:   {results['os_ic'].abs().max():.4f}" if len(results) else "결과 없음",
        "", "[ 상위 10개 표현식 ]",
    ]
    for _, row in results.head(10).iterrows():
        lines += [
            f"\n--- GP-{row['rank']} ---",
            f"Train IC: {row['train_ic']:.4f}   OS IC: {row['os_ic']:.4f}   p-val: {row['os_pval']:.4f}",
            f"복잡도: depth={row['depth']} len={row['length']}",
            f"gplearn: {row['gp_expr']}",
            f"Brain:   {row['brain_expr']}",
        ]
    with open(rep_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    log.info(f"보고서 저장: {rep_path}")


# ── main ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--gen",       type=int,   default=50)
    parser.add_argument("--pop",       type=int,   default=5000)
    parser.add_argument("--seed",      type=int,   default=42)
    parser.add_argument("--parsimony", type=float, default=0.0005)
    parser.add_argument("--residual",  action="store_true")
    parser.add_argument("--decay",     type=int,   default=5)
    args = parser.parse_args()

    X_train, y_train, X_test, y_test, feat_cols = load_data(decay_days=args.decay)

    if args.residual:
        log.info("=" * 55)
        log.info("CORR-aware 모드: 비선형 포트폴리오 잔차 타겟")
        log.info("=" * 55)
        y_train_gp, y_test_gp = compute_residual_target(X_train, y_train, X_test, y_test, feat_cols)
    else:
        y_train_gp, y_test_gp = y_train, y_test

    sr = run_gp(X_train, y_train_gp, feat_cols,
                n_gen=args.gen, pop_size=args.pop,
                seed=args.seed, parsimony=args.parsimony)
    joblib.dump(sr, DATA_DIR / "gp_model.pkl")

    results = evaluate_programs(sr, X_test, y_test_gp, feat_cols)

    suffix = f"_d{args.decay}" if args.decay != 5 else ""
    suffix += "_residual" if args.residual else ""
    base_settings = {"decay": args.decay, "neutralization": "SUBINDUSTRY"}

    write_genetic_alphas(results, base_settings, suffix=suffix)
    write_report(results, sr, suffix=suffix)

    mode = "CORR-aware(residual)" if args.residual else "standard"
    log.info("=" * 55)
    log.info(f"GP 완료 ✓  [{mode}, decay={args.decay}d]")
    if len(results) > 0:
        log.info(f"최고 OS IC: {results['os_ic'].abs().max():.4f}")
    log.info(f"알파 파일: genetic/candidates/genetic_alphas{suffix}.py")
