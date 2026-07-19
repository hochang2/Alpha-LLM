"""
Step 15: Fundamentals NaN Resolution (Direction ④)

문제: features_v5에서 r_ebitda_a, r_roa 등 v2 원본 펀더멘탈 피처 81% NaN
원인:
  (1) 2010-2019: SimFin 데이터 없음 → 100% NaN
  (2) 554 티커: SimFin 무료 tier 미커버 → 40% NaN
  (3) v2 r_* 피처: fillna(0.5) 미적용 (v4와 달리)

해결:
  (A) SimFin 미커버 554 티커 → yfinance로 보완 (분기 재무)
  (B) v2 원본 r_* 피처: NaN → fillna(0.5) 적용
  결과: features_v6.parquet

실행: python 15_fund_extend.py
      (약 10~20분 소요 — yfinance 554 티커 API 호출)
출력: data/yf_funds.parquet   — yfinance 분기 재무
      data/features_v6.parquet — NaN 개선된 피처
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))


import logging
import warnings
import time
import numpy as np
import pandas as pd
import yfinance as yf
from pathlib import Path

from config import DATA_DIR, START_DATE

warnings.filterwarnings("ignore")
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

V5_FILE  = DATA_DIR / "features_v5.parquet"
V6_FILE  = DATA_DIR / "features_v6.parquet"
YF_FILE  = DATA_DIR / "yf_funds.parquet"

# NaN 비율 높은 v2 원본 피처 목록 (fillna(0.5) 적용 대상)
HIGH_NAN_R = [
    "r_roa", "r_ebitda_a", "r_ebitda_rev", "r_roe",
    "r_fcf_a", "r_lev", "r_inv_int",
    "r_buyback", "r_asset_gr",
]

EPS = 1e-10


# ── A. yfinance 분기 재무 수집 ────────────────────────────────────────

def fetch_yf_fundamentals(tickers: list[str], start: str = "2019-01-01") -> pd.DataFrame:
    """
    yfinance quarterly financials/balance sheet/cash flow → 피처 계산.
    SimFin와 동일한 지표: ebitda/assets(ROA proxy), revenue, net_income, equity,
                         debt, cash, capex 등.
    """
    records = []
    total = len(tickers)

    for i, ticker in enumerate(tickers, 1):
        if i % 50 == 0:
            log.info(f"  {i}/{total} 티커 처리 중 ...")
        try:
            t = yf.Ticker(ticker)
            fin    = t.quarterly_financials
            bs     = t.quarterly_balance_sheet
            cf     = t.quarterly_cashflow

            if fin is None or fin.empty:
                continue

            # 날짜 컬럼 (분기별 report date) 추출
            dates = fin.columns.tolist()

            for d in dates:
                try:
                    row = {"ticker": ticker, "report_date": pd.Timestamp(d)}

                    # Income statement
                    if "EBITDA" in fin.index:
                        row["ebitda"] = fin.loc["EBITDA", d]
                    elif "Operating Income" in fin.index:
                        row["ebitda"] = fin.loc["Operating Income", d]

                    if "Total Revenue" in fin.index:
                        row["revenue"] = fin.loc["Total Revenue", d]
                    if "Net Income" in fin.index:
                        row["net_income"] = fin.loc["Net Income", d]
                    if "Operating Income" in fin.index:
                        row["operating_income"] = fin.loc["Operating Income", d]

                    # Balance sheet
                    if bs is not None and not bs.empty and d in bs.columns:
                        for src, dst in [
                            ("Total Assets",              "assets"),
                            ("Stockholders Equity",       "equity"),
                            ("Total Debt",                "debt"),
                            ("Cash And Cash Equivalents", "cash"),
                        ]:
                            if src in bs.index:
                                row[dst] = bs.loc[src, d]

                    # Cash flow
                    if cf is not None and not cf.empty and d in cf.columns:
                        if "Capital Expenditure" in cf.index:
                            row["capex"] = cf.loc["Capital Expenditure", d]

                    records.append(row)
                except Exception:
                    continue

        except Exception:
            continue

    if not records:
        return pd.DataFrame()

    df = pd.DataFrame(records)
    df["report_date"] = pd.to_datetime(df["report_date"])
    df = df[df["report_date"] >= start].sort_values(["ticker", "report_date"])
    return df


def calc_yf_features(yf_df: pd.DataFrame) -> pd.DataFrame:
    """yfinance 재무에서 SimFin 동일 피처 계산 (분기 레포트 단위)."""
    g = yf_df.groupby("ticker")

    # ROA proxy
    if "operating_income" in yf_df.columns and "assets" in yf_df.columns:
        yf_df["roa"] = yf_df["operating_income"] / (yf_df["assets"].abs() + EPS)

    # EBITDA/assets
    if "ebitda" in yf_df.columns and "assets" in yf_df.columns:
        yf_df["ebitda_a"] = yf_df["ebitda"] / (yf_df["assets"].abs() + EPS)

    # EBITDA/revenue (margin)
    if "ebitda" in yf_df.columns and "revenue" in yf_df.columns:
        yf_df["ebitda_rev"] = yf_df["ebitda"] / (yf_df["revenue"].abs() + EPS)

    # ROE
    if "net_income" in yf_df.columns and "equity" in yf_df.columns:
        yf_df["roe"] = yf_df["net_income"] / (yf_df["equity"].abs() + EPS)

    # FCF/assets
    if all(c in yf_df.columns for c in ["capex", "operating_income", "assets"]):
        # approximation: operating_income - capex
        yf_df["fcf_a"] = (yf_df.get("net_income", 0) - yf_df.get("capex", 0).fillna(0)) / (
            yf_df["assets"].abs() + EPS
        )

    # Leverage: debt/assets
    if "debt" in yf_df.columns and "assets" in yf_df.columns:
        yf_df["lev"] = yf_df["debt"] / (yf_df["assets"].abs() + EPS)

    # Buyback proxy: equity change (negative = buyback)
    if "equity" in yf_df.columns:
        yf_df["buyback"] = g["equity"].transform(lambda x: -x.diff(4))

    # Asset growth YoY
    if "assets" in yf_df.columns:
        yf_df["asset_gr"] = g["assets"].transform(lambda x: x.diff(4)) / (
            g["assets"].transform(lambda x: x.shift(4)).abs() + EPS
        )

    feat_cols = [c for c in ["roa", "ebitda_a", "ebitda_rev", "roe", "fcf_a", "lev", "buyback", "asset_gr"]
                 if c in yf_df.columns]
    return yf_df[["ticker", "report_date"] + feat_cols]


def merge_yf_to_daily(feat_df: pd.DataFrame, yf_feat: pd.DataFrame, feat_cols: list[str]) -> pd.DataFrame:
    """
    yfinance 분기 재무를 일별 피처에 point-in-time merge.
    SimFin 커버 티커는 건드리지 않음 (기존 데이터 우선).
    """
    # 대상 티커: SimFin 미커버인 티커
    target_tickers = yf_feat["ticker"].unique()

    mask_target = feat_df["ticker"].isin(target_tickers)
    feat_target = feat_df[mask_target][["ticker", "date"]].sort_values("date").reset_index()

    yf_sorted = yf_feat.rename(columns={"report_date": "date"}).sort_values("date")

    merged = pd.merge_asof(
        feat_target,
        yf_sorted,
        on="date",
        by="ticker",
        direction="backward",
    )

    idx_all = merged["index"].values
    for col in feat_cols:
        if col not in merged.columns:
            continue
        r_col = f"r_{col}"
        if r_col not in feat_df.columns:
            continue
        # NaN인 위치에만 yfinance 값으로 채움 (중간 컬럼명 yf_{col} 사용)
        cur_nan = feat_df.loc[idx_all, r_col].isna().values
        if cur_nan.any():
            raw_vals = merged.loc[cur_nan, col].values
            feat_df.loc[idx_all[cur_nan], f"yf_{col}"] = raw_vals

    return feat_df, target_tickers


def apply_fillna_rank(feat_df: pd.DataFrame) -> pd.DataFrame:
    """
    (B) v2 원본 r_* 피처: NaN → cross-sectional rank + fillna(0.5).
    SimFin + yfinance 원본값으로 re-rank 후 fillna.
    """
    # 고NaN 피처에서 yf_* 컬럼이 생겼으면 기존 NaN에 주입
    yf_raw_cols = [c for c in feat_df.columns if c.startswith("yf_")]
    for raw_col in yf_raw_cols:
        base_name = raw_col[3:]          # "yf_roa" → "roa"
        r_col = f"r_{base_name}"         # "r_roa"
        if r_col not in feat_df.columns:
            feat_df.drop(columns=[raw_col], inplace=True, errors="ignore")
            continue
        # yfinance 원본 → cross-rank → 채움
        not_null_mask = feat_df[raw_col].notna() & feat_df[r_col].isna()
        if not_null_mask.any():
            ranked = feat_df.loc[not_null_mask, raw_col].groupby(
                feat_df.loc[not_null_mask, "date"]
            ).rank(pct=True)
            feat_df.loc[not_null_mask, r_col] = ranked
            log.info(f"  yfinance 주입: {r_col} += {not_null_mask.sum():,}행")
        feat_df.drop(columns=[raw_col], inplace=True, errors="ignore")

    # 여전히 NaN인 고NaN 피처 → fillna(0.5)
    for r_col in HIGH_NAN_R:
        if r_col in feat_df.columns:
            before = feat_df[r_col].isna().mean()
            feat_df[r_col] = feat_df[r_col].fillna(0.5)
            after = feat_df[r_col].isna().mean()
            log.info(f"  {r_col}: NaN {before:.1%} → {after:.1%}")

    return feat_df


# ── main ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    log.info("features_v5 로드 ...")
    feat = pd.read_parquet(V5_FILE)
    feat["date"] = pd.to_datetime(feat["date"])
    log.info(f"  {feat.shape}")

    # 미커버 티커 파악
    mask_2021 = feat["date"] >= "2021-01-01"
    ticker_nan = feat[mask_2021].groupby("ticker")["r_ebitda_a"].apply(lambda x: x.isna().mean())
    no_data_tickers = ticker_nan[ticker_nan == 1.0].index.tolist()
    log.info(f"SimFin 미커버 티커: {len(no_data_tickers)}개")

    # ── A. yfinance 보완 ─────────────────────────────────────────────
    if YF_FILE.exists():
        log.info(f"yfinance 캐시 로드: {YF_FILE}")
        yf_df = pd.read_parquet(YF_FILE)
    else:
        log.info(f"yfinance 수집 시작 ({len(no_data_tickers)}개 티커) ...")
        log.info("  ※ API 제한으로 약 10~20분 소요")
        yf_df = fetch_yf_fundamentals(no_data_tickers, start="2019-01-01")
        if not yf_df.empty:
            yf_df.to_parquet(YF_FILE, index=False)
            log.info(f"  yfinance 저장: {YF_FILE}  ({len(yf_df):,} rows, {yf_df['ticker'].nunique()} 티커)")
        else:
            log.warning("  yfinance 데이터 없음 — B 단계만 진행")

    # ── yfinance 피처 계산 및 merge ───────────────────────────────────
    if not yf_df.empty:
        yf_feat = calc_yf_features(yf_df)
        feat_cols_yf = [c for c in yf_feat.columns if c not in ["ticker", "report_date"]]
        log.info(f"yfinance 피처: {feat_cols_yf}")

        feat, covered = merge_yf_to_daily(feat, yf_feat, feat_cols_yf)
        log.info(f"yfinance merge 완료: {len(covered)}개 티커")

    # ── B. fillna(0.5) 적용 ──────────────────────────────────────────
    log.info("v2 원본 r_* 피처 fillna(0.5) 적용 ...")
    feat = apply_fillna_rank(feat)

    # ── 저장 ──────────────────────────────────────────────────────────
    feat.to_parquet(V6_FILE, index=False)
    log.info(f"\n=== V6 저장 완료 ===")
    log.info(f"파일: {V6_FILE}  ({len(feat):,} rows)")

    feat_cols_check = [c for c in feat.columns if c.startswith("r_") or c.startswith("gr_")]
    nan_check = feat[mask_2021][feat_cols_check].isna().mean().sort_values(ascending=False).head(10)
    log.info(f"\n2021 이후 NaN 상위 10개:")
    log.info(nan_check.to_string())
    log.info("\nDirection ④ Fundamentals NaN Resolution 완료 ✓")
    log.info("다음: config.py에서 FEATURE_FILE = DATA_DIR / 'features_v6.parquet' 으로 변경 후")
    log.info("      python 03_train.py 또는 python 05_genetic.py 실행")
