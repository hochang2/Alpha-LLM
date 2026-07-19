"""
gr_* 피처 확장 — features_v6 → features_v7

r_* 피처 중 gr_* 대응이 없는 것에 group_rank(subindustry) 추가.
섹터-중립 신호를 GP가 탐색할 수 있도록 확장.

실행: python features/gr_expand.py
출력: data/features_v7.parquet
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import logging
import pandas as pd
import numpy as np

from config import DATA_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

V6_FILE  = DATA_DIR / "features_v6.parquet"
META_FILE = DATA_DIR / "sector_meta.parquet"
V7_FILE  = DATA_DIR / "features_v7.parquet"


def main():
    log.info(f"v6 로드: {V6_FILE}")
    df = pd.read_parquet(V6_FILE)
    log.info(f"  행: {len(df):,}  열: {len(df.columns)}")

    # sector_meta에서 subindustry 병합 (없으면 df에서 직접 사용)
    if "subindustry" not in df.columns and META_FILE.exists():
        log.info("sector_meta 병합 ...")
        meta = pd.read_parquet(META_FILE, columns=["ticker", "subindustry"])
        df = df.merge(meta, on="ticker", how="left")

    if "subindustry" not in df.columns:
        log.error("subindustry 컬럼 없음 → 중단")
        return

    # 이미 있는 gr_* 피처의 베이스 추출
    existing_gr_bases = {c[3:] for c in df.columns if c.startswith("gr_")}
    r_cols = sorted([c for c in df.columns if c.startswith("r_")])
    to_add = [(c, c[2:]) for c in r_cols if c[2:] not in existing_gr_bases]

    log.info(f"기존 gr_* 피처: {len(existing_gr_bases)}개")
    log.info(f"추가할 gr_* 피처: {len(to_add)}개")
    for r_col, base in to_add:
        log.info(f"  r_{base} → gr_{base}")

    if not to_add:
        log.info("추가할 피처 없음 — v6 = v7")
        df.to_parquet(V7_FILE, index=False)
        return

    new_cols = {}
    for r_col, base in to_add:
        gr_col = f"gr_{base}"
        new_cols[gr_col] = (
            df.groupby(["date", "subindustry"])[r_col]
            .rank(pct=True)
        )
        log.info(f"  생성: {gr_col}  NaN={new_cols[gr_col].isna().mean():.1%}")

    df = pd.concat([df, pd.DataFrame(new_cols, index=df.index)], axis=1)

    total_gr = [c for c in df.columns if c.startswith("gr_")]
    log.info(f"\n최종 gr_* 피처 수: {len(total_gr)}")
    log.info(f"최종 열 수: {len(df.columns)}")

    df.to_parquet(V7_FILE, index=False)
    log.info(f"저장 완료: {V7_FILE}")


if __name__ == "__main__":
    main()
