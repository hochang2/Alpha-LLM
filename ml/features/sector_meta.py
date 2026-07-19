"""
12_sector_meta.py — ticker → GICS sector/subindustry 매핑 생성

Wikipedia S&P 500/400/600 테이블에서 GICS Sub-Industry 수집.
출력: data/sector_meta.parquet  (ticker, sector, subindustry)

실행: python 12_sector_meta.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))


import requests
import pandas as pd
from config import DATA_DIR

URLS = [
    ("SP500", "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"),
    ("SP400", "https://en.wikipedia.org/wiki/List_of_S%26P_400_companies"),
    ("SP600", "https://en.wikipedia.org/wiki/List_of_S%26P_600_companies"),
]
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; research-bot/1.0)"}


def _find_col(columns, candidates):
    for c in columns:
        for kw in candidates:
            if kw.lower() in str(c).lower():
                return c
    return None


def fetch(label: str, url: str) -> pd.DataFrame | None:
    try:
        html = requests.get(url, headers=HEADERS, timeout=30).text
        tables = pd.read_html(html)
    except Exception as e:
        print(f"  [{label}] 요청 실패: {e}")
        return None

    for tbl in tables:
        cols = tbl.columns.tolist()
        ticker_col = _find_col(cols, ["symbol", "ticker"])
        sector_col = _find_col(cols, ["gics sector", "sector"])
        sub_col    = _find_col(cols, ["sub-industry", "subindustry"])

        if ticker_col is None:
            continue

        out = pd.DataFrame()
        out["ticker"]      = tbl[ticker_col].astype(str).str.replace(".", "-", regex=False).str.strip()
        out["sector"]      = tbl[sector_col].astype(str).str.strip() if sector_col else "UNKNOWN"
        out["subindustry"] = tbl[sub_col].astype(str).str.strip()    if sub_col    else out["sector"]

        out = out[out["ticker"].str.len() > 0].dropna(subset=["ticker"])
        print(f"  [{label}] {len(out)}종목 | sector={sector_col} | sub={sub_col}")
        return out

    print(f"  [{label}] 테이블에서 티커 컬럼 못 찾음")
    return None


if __name__ == "__main__":
    parts = []
    for label, url in URLS:
        df = fetch(label, url)
        if df is not None:
            parts.append(df)

    if not parts:
        raise RuntimeError("수집 실패 — 인터넷 연결 또는 Wikipedia 접근 확인")

    meta = (pd.concat(parts, ignore_index=True)
              .drop_duplicates("ticker")
              .reset_index(drop=True))

    print(f"\n총 {len(meta)}종목")
    print(f"sector      고유값: {meta['sector'].nunique()}")
    print(f"subindustry 고유값: {meta['subindustry'].nunique()}")
    print(meta.head(10).to_string(index=False))

    out_path = DATA_DIR / "sector_meta.parquet"
    meta.to_parquet(out_path, index=False)
    print(f"\n저장 완료: {out_path}")
    print("다음: python 11_features_v5.py")
