"""
Step 1: 원시 데이터 수집 — S&P 1500 × 2010~2024

유니버스: S&P500 + S&P400 + S&P600 = ~1500종목
기간:     2010-01-01 ~ 2024-12-31 (15년)
예상 행 수: ~5.7M (기존 1.1M 대비 5배)

실행: python 01_collect.py
      python 01_collect.py --fresh   # 캐시 무시하고 전체 재다운로드
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))


import logging
import warnings
import time
import argparse
import numpy as np
import pandas as pd
import yfinance as yf
import simfin as sf

from config import *

warnings.filterwarnings("ignore")
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

BATCH_SIZE = 200   # yfinance 동시 요청 종목 수


# ── 1. 티커 목록 ─────────────────────────────────────────────────────

def _fetch_sp_tickers(url: str, label: str) -> list[str]:
    """Wikipedia에서 S&P 구성종목 티커 수집."""
    import requests
    headers = {"User-Agent": "Mozilla/5.0 (compatible; research-bot/1.0)"}
    try:
        html = requests.get(url, headers=headers, timeout=20).text
        tables = pd.read_html(html)
        # 티커 컬럼 후보
        for tbl in tables:
            for col in ["Symbol", "Ticker", "Ticker symbol"]:
                if col in tbl.columns:
                    tickers = (tbl[col]
                               .dropna()
                               .str.replace(".", "-", regex=False)
                               .tolist())
                    log.info(f"  {label}: {len(tickers)}개")
                    return tickers
    except Exception as e:
        log.warning(f"  {label} 수집 실패: {e}")
    return []


def get_tickers() -> list[str]:
    if UNIVERSE == "CUSTOM":
        return CUSTOM_TICKERS

    sp500 = _fetch_sp_tickers(
        "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies", "S&P500")

    if UNIVERSE == "SP500":
        return sp500

    # S&P 1500
    sp400 = _fetch_sp_tickers(
        "https://en.wikipedia.org/wiki/List_of_S%26P_400_companies", "S&P400")
    sp600 = _fetch_sp_tickers(
        "https://en.wikipedia.org/wiki/List_of_S%26P_600_companies", "S&P600")

    all_tickers = list(dict.fromkeys(sp500 + sp400 + sp600))  # 순서 유지 중복 제거
    log.info(f"S&P1500 총 {len(all_tickers)}개 (중복 제거 후)")
    return all_tickers


# ── 2. 가격/거래량 — 배치 다운로드 ──────────────────────────────────

def download_prices(tickers: list[str], fresh: bool = False) -> pd.DataFrame:
    if PRICE_FILE.exists() and not fresh:
        log.info(f"가격 캐시 사용: {PRICE_FILE}")
        return pd.read_parquet(PRICE_FILE)

    log.info(f"yfinance 다운로드 ({START_DATE}~{END_DATE}, {len(tickers)}종목)")
    log.info(f"  배치 크기: {BATCH_SIZE}  총 배치: {len(tickers)//BATCH_SIZE+1}")

    parts = []
    for i in range(0, len(tickers), BATCH_SIZE):
        batch = tickers[i:i + BATCH_SIZE]
        batch_num = i // BATCH_SIZE + 1
        total_batches = len(tickers) // BATCH_SIZE + 1
        log.info(f"  배치 {batch_num}/{total_batches} ({batch[0]}~{batch[-1]})")

        try:
            raw = yf.download(
                batch,
                start=START_DATE,
                end=END_DATE,
                auto_adjust=True,
                progress=False,
                threads=True,
            )
        except Exception as e:
            log.warning(f"  배치 {batch_num} 실패: {e} — 스킵")
            continue

        for ticker in batch:
            try:
                if len(batch) == 1:
                    sub = raw[["Open", "High", "Low", "Close", "Volume"]].copy()
                else:
                    sub = raw.xs(ticker, axis=1, level=1)[
                        ["Open", "High", "Low", "Close", "Volume"]].copy()
                sub.columns = ["open", "high", "low", "close", "volume"]
                sub = sub.dropna(how="all")
                if len(sub) < 100:   # 데이터 너무 적은 종목 제외
                    continue
                sub["ticker"] = ticker
                parts.append(sub.reset_index().rename(columns={"Date": "date"}))
            except (KeyError, Exception):
                continue

        if batch_num < total_batches:
            time.sleep(1)  # API 부하 방지

    if not parts:
        raise RuntimeError("다운로드된 데이터 없음")

    df = pd.concat(parts, ignore_index=True)
    df["date"] = pd.to_datetime(df["date"])
    df.sort_values(["ticker", "date"], inplace=True)

    # Brain 호환 파생 변수
    df["returns"] = df.groupby("ticker")["close"].pct_change()
    df["adv20"]   = df.groupby("ticker")["volume"].transform(
        lambda x: x.rolling(20, min_periods=5).mean())
    df["vwap"]    = (df["high"] + df["low"] + df["close"]) / 3

    # 이상치 제거: 일별 수익률 ±50% 초과 제거 (데이터 오류)
    df = df[df["returns"].abs() < 0.5]
    df.dropna(subset=["returns"], inplace=True)

    n_tickers = df["ticker"].nunique()
    log.info(f"가격 저장: {PRICE_FILE}  ({len(df):,}행, {n_tickers}종목)")
    df.to_parquet(PRICE_FILE, index=False)
    return df


# ── 3. 펀더멘털 ──────────────────────────────────────────────────────

def _pick(df: pd.DataFrame, candidates: list[str], default=np.nan) -> pd.Series:
    for c in candidates:
        if c in df.columns:
            return df[c]
    log.warning(f"  컬럼 없음: {candidates}")
    return pd.Series(default, index=df.index)


def download_fundamentals(fresh: bool = False) -> pd.DataFrame:
    if FUND_FILE.exists() and not fresh:
        log.info(f"펀더멘털 캐시 사용: {FUND_FILE}")
        return pd.read_parquet(FUND_FILE)

    log.info("SimFin 펀더멘털 다운로드 ...")
    sf.set_api_key(SIMFIN_API_KEY)
    sf.set_data_dir(str(DATA_DIR / "simfin"))

    income   = sf.load_income(variant="quarterly",   market="us").reset_index()
    balance  = sf.load_balance(variant="quarterly",  market="us").reset_index()
    cashflow = sf.load_cashflow(variant="quarterly", market="us").reset_index()

    inc = pd.DataFrame({
        "Ticker":      income["Ticker"],
        "Report Date": income["Report Date"],
        "revenue":     _pick(income, ["Revenue"]),
        "net_income":  _pick(income, ["Net Income", "Net Income (Common)"]),
        "op_income":   _pick(income, ["Operating Income (Loss)", "Operating Income"]),
        "da":          _pick(income, ["Depreciation & Amortization", "Depreciation"]),
    })

    bal = pd.DataFrame({
        "Ticker":      balance["Ticker"],
        "Report Date": balance["Report Date"],
        "assets":      _pick(balance, ["Total Assets"]),
        "equity":      _pick(balance, ["Total Equity", "Stockholders' Equity"]),
        "debt_lt":     _pick(balance, ["Long Term Debt", "Long-Term Debt"]),
        "debt_st":     _pick(balance, ["Short Term Debt", "Short-Term Debt"]),
        "goodwill":    pd.Series(0.0, index=balance.index),
        "cash":        _pick(balance, ["Cash, Cash Equivalents & Short Term Investments",
                                       "Cash & Equivalents"]),
        "shares":      _pick(balance, ["Shares (Basic)", "Shares (Common)", "Shares (Diluted)"]),
    })

    cf = pd.DataFrame({
        "Ticker":      cashflow["Ticker"],
        "Report Date": cashflow["Report Date"],
        "capex":       _pick(cashflow, ["Capital Expenditures", "Capital Expenditure",
                                        "Change in Fixed Assets & Intangibles"]),
    })

    df = inc.merge(bal, on=["Ticker", "Report Date"], how="outer")
    df = df.merge(cf,  on=["Ticker", "Report Date"], how="outer")
    df.rename(columns={"Ticker": "ticker", "Report Date": "report_date"}, inplace=True)

    df["ebitda"] = df["op_income"].fillna(0) + df["da"].fillna(0)
    df["debt"]   = df["debt_lt"].fillna(0) + df["debt_st"].fillna(0)
    df["capex"]  = df["capex"].abs()

    df["report_date"] = pd.to_datetime(df["report_date"])
    df.sort_values(["ticker", "report_date"], inplace=True)
    df.drop(columns=["op_income", "da"], inplace=True)

    df.to_parquet(FUND_FILE, index=False)
    log.info(f"펀더멘털 저장: {FUND_FILE}  ({len(df):,}행, {df['ticker'].nunique()}종목)")
    return df


# ── main ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fresh", action="store_true",
                        help="캐시 무시하고 전체 재다운로드")
    args = parser.parse_args()

    if args.fresh:
        log.info("--fresh 모드: 기존 캐시 삭제")
        for f in [PRICE_FILE, FUND_FILE]:
            if f.exists():
                f.unlink()
                log.info(f"  삭제: {f}")

    tickers = get_tickers()
    prices  = download_prices(tickers, fresh=args.fresh)
    funds   = download_fundamentals(fresh=args.fresh)

    log.info("=" * 55)
    log.info(f"가격:       {prices.shape}  ({prices['ticker'].nunique()}종목)")
    log.info(f"펀더멘털:   {funds.shape}   ({funds['ticker'].nunique()}종목)")
    log.info(f"기간:       {prices['date'].min().date()} ~ {prices['date'].max().date()}")
    log.info("Step 1 완료 ✓  →  python 02_features.py 실행")
