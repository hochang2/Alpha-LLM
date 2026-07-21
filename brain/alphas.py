# alphas.py — Alpha candidates for current batch
# Edit this file before each run.
# Reference: docs/brain_operators.csv, docs/brain_datafields.csv
#
# Format:
#   {"expr": "<FastExpr expression>",
#    "settings": {"decay": N, "neutralization": "SUBINDUSTRY"|"MARKET"|"SECTOR"}}
#
# Check docs/alpha_results.csv for what has already been tested.

ALPHAS = [

    # ── Batch 002: VWAP deviation + HL deviation tuning ─────────────────

    # [1] xAdwmZ3p (sharpe=1.90, TO=77%) → decay 추가로 PASS 노림
    {"expr": "rank(-ts_mean(close/vwap-1, 3))",
     "settings": {"decay": 10, "neutralization": "SUBINDUSTRY"}},

    {"expr": "rank(-ts_mean(close/vwap-1, 3))",
     "settings": {"decay": 15, "neutralization": "SUBINDUSTRY"}},

    # [2] VWAP deviation + volume filter (le36RxeO 패턴 이식)
    {"expr": "rank(-ts_mean(close/vwap-1, 3)) * rank(volume/adv20)",
     "settings": {"decay": 10, "neutralization": "SUBINDUSTRY"}},

    # [3] HL deviation window 변형 (le36RxeO 기반, window 10/5)
    {"expr": "rank(-(2*close-high-low)/ts_mean(high-low,10)) * rank(volume/adv20)",
     "settings": {"decay": 15, "neutralization": "SUBINDUSTRY"}},

    {"expr": "rank(-(2*close-high-low)/ts_mean(high-low,5)) * rank(volume/adv20)",
     "settings": {"decay": 15, "neutralization": "SUBINDUSTRY"}},

    # [4] pcr_vol 부호 반전 (xAdwm91l 방향 수정)
    {"expr": "rank(ts_mean(pcr_vol_30, 10))",
     "settings": {"decay": 15, "neutralization": "SUBINDUSTRY"}},

]
