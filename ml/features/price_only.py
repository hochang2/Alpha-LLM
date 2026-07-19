"""
Price-Only Feature Set — features_price.parquet

목적:
  fundamentals(SimFin) 데이터가 2020~만 존재 → 2010~2024 전체 학습 불가.
  대신 OHLCV만으로 가능한 price microstructure 피처로 전환.
  Brain IS 통과 신호(N14 IS=2.45, N11 IS=1.92, N15 IS=1.79)가 모두 price 기반이므로
  이 공간에 집중하는 것이 이론적으로도 올바름.

피처 목록 (15개 r_* + gr_* 버전):
  반전/모멘텀:  r_rev_5d, r_rev_21d, r_rev_63d
  가격 랭크:   r_ts_rank_5, r_ts_rank_10, r_ts_rank_21
  미시구조:    r_hl_pos (N14), r_arg_min_21 (N11), r_bb_pct, r_vwap_dev, r_oc_ret
  변동성:      r_parkinson_5, r_parkinson_30, r_vrp_proxy (N15 대리)
  거래량:      r_vol_ratio, r_vol_ret
  → 합계 16개 r_* + 16개 gr_* = 32개 피처

데이터 기간: 2010-01-01 ~ 2024-12-31 (15년, Brain IS 완전 커버)

실행: py features/price_only.py
출력: data/features_price.parquet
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

PRICE_FILE  = DATA_DIR / "prices.parquet"
META_FILE   = DATA_DIR / "sector_meta.parquet"
OUT_FILE    = DATA_DIR / "features_price.parquet"

LOG4LN2 = 4.0 * np.log(2.0)

FORWARD_DAYS = 10        # decay=10 target
FWD_WINDOW   = 30        # EWM weighted over 30 days


def build_features(prices: pd.DataFrame) -> pd.DataFrame:
    """OHLCV → price microstructure features per ticker."""
    prices = prices.sort_values(["ticker", "date"]).copy()

    def _per_ticker(grp):
        grp = grp.copy()
        ret   = grp["returns"]
        close = grp["close"]
        high  = grp["high"]
        low   = grp["low"]
        vol   = grp["volume"]
        adv20 = grp["adv20"]
        vwap  = grp["vwap"]
        op    = grp["open"]

        # ── 반전/모멘텀 ──────────────────────────────────────────────
        grp["r_rev_5d"]   = ret.rolling(5,  min_periods=3).mean()
        grp["r_rev_21d"]  = ret.rolling(21, min_periods=10).mean()
        grp["r_rev_63d"]  = ret.rolling(63, min_periods=30).mean()

        # ── 가격 랭크 ─────────────────────────────────────────────────
        grp["r_ts_rank_5"]  = close.rolling(5).rank(pct=True)
        grp["r_ts_rank_10"] = close.rolling(10).rank(pct=True)
        grp["r_ts_rank_21"] = close.rolling(21).rank(pct=True)

        # ── 미시구조 ──────────────────────────────────────────────────
        hl_mean = (high - low).rolling(20, min_periods=10).mean()
        grp["r_hl_pos"] = -(2 * close - high - low) / hl_mean.clip(lower=1e-8)   # N14

        grp["r_arg_min_21"] = close.rolling(21).apply(
            lambda w: (len(w) - 1 - np.argmin(w)) / len(w), raw=True             # N11
        )

        sma20  = close.rolling(20, min_periods=10).mean()
        std20  = close.rolling(20, min_periods=10).std()
        grp["r_bb_pct"]   = (close - sma20) / std20.clip(lower=1e-8)

        grp["r_vwap_dev"] = (close - vwap) / vwap.clip(lower=1e-8)
        grp["r_oc_ret"]   = (close - op) / op.clip(lower=1e-8)

        # ── 변동성 (Parkinson) ────────────────────────────────────────
        hl_sq = np.log(high / low.clip(lower=1e-8)) ** 2 / LOG4LN2
        grp["r_parkinson_5"]  = np.sqrt(hl_sq.rolling(5,  min_periods=3).mean())
        grp["r_parkinson_30"] = np.sqrt(hl_sq.rolling(30, min_periods=15).mean())
        grp["r_vrp_proxy"]    = (
            grp["r_parkinson_5"] / grp["r_parkinson_30"].clip(lower=1e-8)
        )

        # ── 거래량 ───────────────────────────────────────────────────
        grp["r_vol_ratio"] = vol / adv20.clip(lower=1e-8)
        grp["r_vol_ret"]   = (vol / adv20.clip(lower=1e-8) * ret).rolling(5, min_periods=3).mean()

        return grp

    r_cols = [
        "r_rev_5d", "r_rev_21d", "r_rev_63d",
        "r_ts_rank_5", "r_ts_rank_10", "r_ts_rank_21",
        "r_hl_pos", "r_arg_min_21", "r_bb_pct", "r_vwap_dev", "r_oc_ret",
        "r_parkinson_5", "r_parkinson_30", "r_vrp_proxy",
        "r_vol_ratio", "r_vol_ret",
    ]

    log.info("  피처 계산 중 (ticker별) ...")
    prices = prices.groupby("ticker", group_keys=False).apply(_per_ticker)
    log.info(f"  r_* 피처: {len(r_cols)}개")

    # ── cross-sectional rank normalize (0~1) ─────────────────────────
    for col in r_cols:
        prices[col] = prices.groupby("date")[col].rank(pct=True)

    return prices[["date", "ticker"] + r_cols]


def add_target(prices: pd.DataFrame, feat: pd.DataFrame) -> pd.DataFrame:
    """Decay=10 EWM forward return → target_10d."""
    N = FWD_WINDOW
    weights = np.exp(-np.arange(1, N + 1) / FORWARD_DAYS)
    weights /= weights.sum()
    min_w = weights[:5].sum()

    log.info("  target_10d 계산 중 ...")
    prices = prices.sort_values(["ticker", "date"]).copy()

    fwd   = pd.Series(0.0, index=prices.index)
    w_sum = pd.Series(0.0, index=prices.index)
    for lag in range(1, N + 1):
        shifted = prices.groupby("ticker")["returns"].shift(-lag)
        valid = shifted.notna()
        fwd   += shifted.fillna(0.0) * weights[lag - 1]
        w_sum += valid.astype(float) * weights[lag - 1]

    raw = np.where(w_sum >= min_w, fwd / w_sum, np.nan)
    prices["fwd_raw"] = raw
    prices["target_10d"] = prices.groupby("date")["fwd_raw"].transform(
        lambda x: (x - x.mean()) / (x.std(ddof=0) + 1e-8)
        if x.notna().sum() > 20 else np.nan
    )

    feat = feat.merge(prices[["date", "ticker", "target_10d"]], on=["date", "ticker"], how="left")
    log.info(f"  target_10d NaN: {feat['target_10d'].isna().mean():.1%}")
    return feat


def add_sector_ranks(feat: pd.DataFrame) -> pd.DataFrame:
    """gr_* = group_rank(subindustry) for each r_* feature."""
    if "subindustry" not in feat.columns and META_FILE.exists():
        meta = pd.read_parquet(META_FILE, columns=["ticker", "subindustry"])
        feat = feat.merge(meta, on="ticker", how="left")

    if "subindustry" not in feat.columns:
        log.warning("  subindustry 없음 → gr_* 생략")
        return feat

    r_cols = [c for c in feat.columns if c.startswith("r_")]
    log.info(f"  gr_* 피처 추가 ({len(r_cols)}개) ...")
    new_cols = {}
    for col in r_cols:
        gr = "gr_" + col[2:]
        new_cols[gr] = feat.groupby(["date", "subindustry"])[col].rank(pct=True)

    feat = pd.concat([feat, pd.DataFrame(new_cols, index=feat.index)], axis=1)
    log.info(f"  총 피처: {len([c for c in feat.columns if c.startswith(('r_','gr_'))])}개")
    return feat


def main():
    log.info(f"가격 데이터 로드: {PRICE_FILE}")
    prices = pd.read_parquet(PRICE_FILE)
    prices["date"] = pd.to_datetime(prices["date"])
    log.info(f"  기간: {prices['date'].min().date()} ~ {prices['date'].max().date()}")
    log.info(f"  종목: {prices['ticker'].nunique()}개  행: {len(prices):,}")

    feat = build_features(prices)

    feat = add_target(prices, feat)
    feat = add_sector_ranks(feat)

    # target_neutral (5d 단순 평균, 기존 호환성)
    feat["target"] = prices.groupby("ticker")["returns"].shift(-5).values[:len(feat)]
    feat["target_neutral"] = feat.groupby("date")["target"].transform(
        lambda x: (x - x.mean()) / (x.std(ddof=0) + 1e-8) if x.notna().sum() > 20 else np.nan
    )

    log.info(f"\n최종 열: {len(feat.columns)}")
    log.info(f"  기간: {feat['date'].min().date()} ~ {feat['date'].max().date()}")
    feat.to_parquet(OUT_FILE, index=False)
    log.info(f"저장 완료: {OUT_FILE}")


if __name__ == "__main__":
    main()
