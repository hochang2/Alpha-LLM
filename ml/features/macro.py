"""
Step 8: 거시 Interaction 피처 추가 (Gu, Kelly, Xiu 2020 핵심)

핵심 아이디어:
  기존 피처만으로는 IC=0.015 수준 (노이즈가 너무 많음).
  거시 변수 z_t 를 추가하면:
    α(i,t) = f(x_i,t)           → 현재 (종목 특성만)
    α(i,t) = f(x_i,t, z_t)     → 개선 (종목 × 거시 상호작용)

  예: "반전 신호는 VIX 높을 때 더 강하게 작동" 같은 패턴을 모델이 자동 포착.

거시 변수 (yfinance로 무료 수집):
  VIX   — 시장 공포지수 (변동성 레짐)
  MKT   — S&P500 20일 수익률 (추세 방향)
  TERM  — 10Y-2Y 금리차 (경기 사이클, FRED에서)
  MOM   — 시장 12-1개월 모멘텀 (팩터 사이클)

상호작용 피처:
  기존 20개 × 거시 4개 = 80개 interaction term 추가
  총 20 + 80 = 100개 피처

실행: python 08_macro_features.py
출력: data/features_macro.parquet
다음: 03_train.py에서 FEATURE_FILE → DATA_DIR/"features_macro.parquet" 로 변경
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))


import logging
import warnings
import numpy as np
import pandas as pd
import yfinance as yf
from pathlib import Path

warnings.filterwarnings("ignore")
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

from config import *

MACRO_FILE    = DATA_DIR / "macro.parquet"
FEATURE_MACRO = DATA_DIR / "features_macro.parquet"


# ── 1. 거시 데이터 수집 ───────────────────────────────────────────────

def download_macro() -> pd.DataFrame:
    if MACRO_FILE.exists():
        log.info(f"거시 캐시 사용: {MACRO_FILE}")
        return pd.read_parquet(MACRO_FILE)

    log.info("거시 데이터 다운로드 (yfinance) ...")

    # VIX
    vix = yf.download("^VIX", start=START_DATE, end=END_DATE,
                      auto_adjust=True, progress=False)["Close"]
    vix.index = pd.to_datetime(vix.index)
    vix.name = "vix"

    # S&P 500 (시장 수익률)
    spx = yf.download("^GSPC", start=START_DATE, end=END_DATE,
                      auto_adjust=True, progress=False)["Close"]
    spx.index = pd.to_datetime(spx.index)

    # 10Y 국채 ETF (IEF) — FRED 대신 yfinance로 대체
    ief = yf.download("IEF", start=START_DATE, end=END_DATE,
                      auto_adjust=True, progress=False)["Close"]
    ief.index = pd.to_datetime(ief.index)

    macro = pd.DataFrame(index=vix.index)
    macro["vix"]      = vix

    # VIX 레벨 → z-score (20일 rolling)
    macro["vix_z"]    = (macro["vix"] - macro["vix"].rolling(60).mean()) / \
                        (macro["vix"].rolling(60).std() + 1e-10)

    # 시장 20일 수익률 (추세)
    macro["mkt_ret20"] = spx.pct_change(20)

    # 시장 1년 모멘텀 (12-1개월)
    macro["mkt_mom"]   = spx.pct_change(252) - spx.pct_change(21)

    # 채권 ETF 20일 수익률 (금리 방향)
    macro["bond_ret20"] = ief.pct_change(20)

    # 시장 20일 변동성 (실현 변동성)
    mkt_daily = spx.pct_change()
    macro["mkt_vol20"] = mkt_daily.rolling(20).std() * np.sqrt(252)

    macro = macro.ffill().dropna()
    macro.index.name = "date"
    macro = macro.reset_index()
    macro["date"] = pd.to_datetime(macro["date"])

    macro.to_parquet(MACRO_FILE, index=False)
    log.info(f"거시 저장: {MACRO_FILE}  ({len(macro)}일, 컬럼: {macro.columns.tolist()})")
    return macro


# ── 2. 거시 × 종목 특성 Interaction ──────────────────────────────────

def add_macro_interactions(feat_df: pd.DataFrame,
                           macro: pd.DataFrame) -> pd.DataFrame:
    """
    feat_df: features.parquet (date, ticker, r_xxx 컬럼)
    macro:   날짜별 거시 변수

    각 r_xxx 피처 × 각 거시 변수 → r_xxx_z_vix, r_xxx_z_mkt_ret20 ...
    """
    log.info("거시 × 피처 상호작용 계산 ...")

    macro_cols = ["vix_z", "mkt_ret20", "mkt_mom", "bond_ret20", "mkt_vol20"]

    # 날짜 기준 병합
    merged = pd.merge(feat_df, macro[["date"] + macro_cols],
                      on="date", how="left")

    # 거시 변수 z-score 정규화 (횡단면이 아닌 시계열)
    for col in macro_cols:
        mu  = merged[col].mean()
        std = merged[col].std() + 1e-10
        merged[f"m_{col}"] = (merged[col] - mu) / std

    feat_cols = [c for c in feat_df.columns if c.startswith("r_")]
    macro_z   = [f"m_{c}" for c in macro_cols]

    log.info(f"  피처 {len(feat_cols)}개 × 거시 {len(macro_z)}개 = {len(feat_cols)*len(macro_z)}개 interaction")

    interaction_cols = {}
    for fc in feat_cols:
        for mz in macro_z:
            key = f"{fc}_X_{mz}"
            interaction_cols[key] = merged[fc] * merged[mz]

    inter_df = pd.DataFrame(interaction_cols, index=merged.index)

    # 원본 피처 + 거시 레벨 피처 + interaction
    macro_level = merged[macro_z].copy()
    macro_level.columns = [f"r_{c}" for c in macro_z]  # r_ prefix 통일

    result = pd.concat([
        merged[["date", "ticker"] + feat_cols + ["target_neutral"]],
        macro_level,
        inter_df,
    ], axis=1)

    log.info(f"  총 피처 수: {result.shape[1] - 3}개 (date/ticker/target 제외)")
    return result


# ── main ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    log.info("피처 로드 ...")
    feat_df = pd.read_parquet(FEATURE_FILE)
    feat_df["date"] = pd.to_datetime(feat_df["date"])

    macro = download_macro()

    result = add_macro_interactions(feat_df, macro)
    result = result.dropna(subset=["target_neutral"])

    result.to_parquet(FEATURE_MACRO, index=False)
    log.info(f"거시 피처 저장: {FEATURE_MACRO}")
    log.info(f"  행: {len(result):,}  전체 피처: {result.shape[1]-3}개")
    log.info("")
    log.info("다음 단계:")
    log.info("  03_train.py 상단에 아래 한 줄 추가:")
    log.info("  FEATURE_FILE = DATA_DIR / 'features_macro.parquet'")
    log.info("  그 후 python 03_train.py 실행")
