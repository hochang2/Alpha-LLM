"""
피처 v8 추가 — features_v7 → features_v8

추가 내용:
1. Parkinson 변동성 (5d, 30d): high-low 기반 realized vol
     r_parkinson_5  = sqrt(mean(log(H/L)^2/(4*ln2),  5d))
     r_parkinson_30 = sqrt(mean(log(H/L)^2/(4*ln2), 30d))
2. VRP 대리 신호: r_vrp_proxy = parkinson_5 / parkinson_30
     단기 vol이 장기 vol 대비 높을수록 ↑ (VRP 상승 신호)
3. target_10d: decay=10 EWM forward return (cross-sectional z-score)
     Brain decay=10 승인 신호(N11/N14/N15)와 aligned

Brain 매핑 (gp.py FEATURE_TO_BRAIN):
   parkinson_5  → ts_std_dev(log(high/low),5)   (log-range vol)
   parkinson_30 → ts_std_dev(log(high/low),30)
   vrp_proxy    → ts_std_dev(log(high/low),5)/ts_std_dev(log(high/low),30)

실행: py features/v8_add.py
출력: data/features_v8.parquet
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import logging
import numpy as np
import pandas as pd

from config import DATA_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

V7_FILE   = DATA_DIR / "features_v7.parquet"
PRICE_FILE = DATA_DIR / "prices.parquet"
V8_FILE   = DATA_DIR / "features_v8.parquet"
META_FILE  = DATA_DIR / "sector_meta.parquet"

LOG4LN2 = 4.0 * np.log(2.0)   # Parkinson normalization constant


def compute_parkinson(prices: pd.DataFrame) -> pd.DataFrame:
    """Parkinson 5d/30d realized vol + VRP proxy — vectorized via shift."""
    prices = prices.sort_values(["ticker", "date"]).copy()
    prices["hl_sq"] = np.log(
        prices["high"] / prices["low"].clip(lower=1e-8)
    ) ** 2 / LOG4LN2

    def _park_stats(grp):
        hl = grp["hl_sq"]
        p5  = np.sqrt(hl.rolling(5,  min_periods=3).mean())
        p30 = np.sqrt(hl.rolling(30, min_periods=15).mean())
        vrp = p5 / p30.clip(lower=1e-8)
        return pd.DataFrame({
            "r_parkinson_5":  p5.values,
            "r_parkinson_30": p30.values,
            "r_vrp_proxy":    vrp.values,
        }, index=grp.index)

    result = prices.groupby("ticker", group_keys=False).apply(_park_stats)
    prices = pd.concat([prices[["date", "ticker"]], result], axis=1)
    return prices


def compute_target_10d(prices: pd.DataFrame) -> pd.DataFrame:
    """Decay=10 EWM weighted forward return — vectorized."""
    N = 30
    weights = np.exp(-np.arange(1, N + 1) / 10.0)
    weights /= weights.sum()

    prices = prices.sort_values(["ticker", "date"]).copy()

    # weighted sum of shifted future returns
    fwd = pd.Series(0.0, index=prices.index)
    w_sum = pd.Series(0.0, index=prices.index)
    for lag in range(1, N + 1):
        shifted = prices.groupby("ticker")["returns"].shift(-lag)
        valid = shifted.notna()
        fwd   += shifted.fillna(0.0) * weights[lag - 1]
        w_sum += valid.astype(float) * weights[lag - 1]

    # normalize by actual available weight (handles end-of-series)
    min_w = weights[:5].sum()   # 최소 5일치 weight
    fwd_raw = np.where(w_sum >= min_w, fwd / w_sum, np.nan)
    prices["fwd_10d_raw"] = fwd_raw

    # cross-sectional neutralization (z-score)
    prices["target_10d"] = prices.groupby("date")["fwd_10d_raw"].transform(
        lambda x: (x - x.mean()) / (x.std(ddof=0) + 1e-8)
        if x.notna().sum() > 20 else np.nan
    )
    return prices[["date", "ticker", "target_10d"]]


def main():
    log.info(f"v7 로드: {V7_FILE}")
    df = pd.read_parquet(V7_FILE)
    log.info(f"  행: {len(df):,}  열: {len(df.columns)}")
    df["date"] = pd.to_datetime(df["date"])

    log.info(f"가격 로드: {PRICE_FILE}")
    prices = pd.read_parquet(
        PRICE_FILE, columns=["date", "ticker", "high", "low", "returns"]
    )
    prices["date"] = pd.to_datetime(prices["date"])

    # ── Parkinson vol ────────────────────────────────────────────────────
    log.info("Parkinson vol 계산 (5d/30d) ...")
    park = compute_parkinson(prices)

    # cross-rank normalize (0~1) so GP treats them as uniform features
    for col in ["r_parkinson_5", "r_parkinson_30", "r_vrp_proxy"]:
        park[col] = park.groupby("date")[col].rank(pct=True)
    log.info(f"  Parkinson: NaN rate = {park['r_parkinson_30'].isna().mean():.1%}")

    # ── target_10d ───────────────────────────────────────────────────────
    log.info("target_10d 계산 (decay=10 EWM forward return) ...")
    tgt10 = compute_target_10d(prices)
    log.info(f"  target_10d: NaN rate = {tgt10['target_10d'].isna().mean():.1%}")

    # ── merge ────────────────────────────────────────────────────────────
    df = df.merge(park, on=["date", "ticker"], how="left")
    df = df.merge(tgt10, on=["date", "ticker"], how="left")

    # ── gr_* 버전 ─────────────────────────────────────────────────────────
    if "subindustry" not in df.columns and META_FILE.exists():
        meta = pd.read_parquet(META_FILE, columns=["ticker", "subindustry"])
        df = df.merge(meta, on="ticker", how="left")

    if "subindustry" in df.columns:
        for col in ["r_parkinson_5", "r_parkinson_30", "r_vrp_proxy"]:
            gr_col = "gr_" + col[2:]   # r_parkinson_5 → gr_parkinson_5
            df[gr_col] = df.groupby(["date", "subindustry"])[col].rank(pct=True)
            log.info(f"  {gr_col}: NaN={df[gr_col].isna().mean():.1%}")

    log.info(f"최종 열: {len(df.columns)}")
    log.info("  새 피처: r_parkinson_5, r_parkinson_30, r_vrp_proxy + gr_*")
    log.info("  새 타겟: target_10d")

    df.to_parquet(V8_FILE, index=False)
    log.info(f"저장 완료: {V8_FILE}")


if __name__ == "__main__":
    main()
