# 피처명 → Brain FASTEXPR 번역 사전
# 02_features.py 와 04_translate.py 에서 공동 참조

FEATURE_TO_EXPR: dict[str, str] = {
    # 가격 반전 신호
    "rev_5d":      "rank(-ts_mean(returns,5))",
    "rev_21d":     "rank(-ts_mean(returns,21))",
    "rev_63d":     "rank(-ts_mean(returns,63))",
    # 장중/단기 가격 압력
    "oc_ret":      "rank(-(close-open)/open)",
    "vwap_dev":    "rank(-(close-vwap)/vwap)",
    "hl_pos":      "rank(-(2*close-high-low)/ts_mean(high-low,20))",
    # 거래량
    "vol_ratio":   "rank(volume/adv20)",
    "vol_ret":     "rank(-ts_mean((volume/adv20)*returns,5))",
    # ts_rank 계열
    "ts_rank_5":   "rank(-ts_rank(close,5))",
    "ts_rank_10":  "rank(-ts_rank(close,10))",
    # 볼린저 밴드 %B: 과매수 = 반전 → 부호 반전
    "bb_pct":      "rank(-(close-ts_mean(close,20))/ts_std_dev(close,20))",
    # RSI(14): Brain 직접 구현 불가 → SHAP 참고용만 (번역 제외)
    # "rsi_14": 번역 없음
    # 펀더멘털 품질
    "roe":         "rank(ts_backfill(return_equity,90))",
    "ebitda_a":    "rank(ts_backfill(ebitda,90)/ts_backfill(assets,90))",
    "ebitda_rev":  "rank(ts_backfill(ebitda,90)/ts_backfill(revenue,90))",
    "roa":         "rank(ts_backfill(operating_income,90)/ts_backfill(assets,90))",
    "fcf_a":       "rank((ts_backfill(cashflow_op,90)-ts_backfill(capex,90))/ts_backfill(assets,90))",
    # 투자 팩터
    "inv_int":     "rank(-(ts_backfill(capex,90)+ts_backfill(goodwill,90))/ts_backfill(assets,90))",
    # 자산 성장 역방향
    "asset_gr":    "rank(-ts_delta(ts_backfill(assets,90),90)/ts_backfill(assets,90))",
    # 저레버리지
    "lev":         "rank(-ts_backfill(debt,90)/ts_backfill(equity,90))",
    # 주식 환매
    "buyback":     "rank(-ts_delta(ts_backfill(sharesout,90),90)/ts_backfill(sharesout,90))",
}
