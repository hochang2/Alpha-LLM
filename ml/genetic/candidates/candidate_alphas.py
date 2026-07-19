# ─────────────────────────────────────────────────────────────────
# ML 알파 후보 — LightGBM + SHAP 기반 자동 생성
# 생성 기준: 2026-06-21 16:51
# 사용법: 이 파일의 ALPHAS를 quant/test/alphas.py에 붙여넣고 python run.py
# ─────────────────────────────────────────────────────────────────

# SHAP 피처 중요도 상위 10:
#   # 1  rev_63d        |SHAP|=0.0005  ↓ 낮을수록 수익
#   # 2  ebitda_rev     |SHAP|=0.0003  ↑ 높을수록 수익
#   # 3  roa            |SHAP|=0.0003  ↓ 낮을수록 수익
#   # 4  ebitda_a       |SHAP|=0.0002  ↓ 낮을수록 수익
#   # 5  vwap_dev       |SHAP|=0.0002  ↓ 낮을수록 수익
#   # 6  roe            |SHAP|=0.0002  ↓ 낮을수록 수익
#   # 7  ts_rank_5      |SHAP|=0.0001  ↑ 높을수록 수익
#   # 8  fcf_a          |SHAP|=0.0001  ↓ 낮을수록 수익
#   # 9  hl_pos         |SHAP|=0.0001  ↑ 높을수록 수익
#   #10  rev_21d        |SHAP|=0.0001  ↓ 낮을수록 수익

ALPHAS = [

    # ── ML-1: ML #1: rev_63d (SHAP=0.0005, ↓ 낮을수록 수익[부호반전]), decay=2
    {"expr": "add(rank(ts_mean(returns,63)),
        rank(ts_backfill(return_equity,90)),
        rank(ts_backfill(ebitda,90)/ts_backfill(enterprise_value,90)),
        rank(ts_backfill(call_breakeven_20,5)/ts_backfill(close,5)),
        rank(ts_backfill(snt_social_value,5)),
        filter=True)",
     "settings": {'decay': 2, 'neutralization': 'SUBINDUSTRY'}},

    # ── ML-2: ML #1: rev_63d (SHAP=0.0005, ↓ 낮을수록 수익[부호반전]), decay=1
    {"expr": "add(rank(ts_mean(returns,63)),
        rank(ts_backfill(return_equity,90)),
        rank(ts_backfill(ebitda,90)/ts_backfill(enterprise_value,90)),
        rank(ts_backfill(call_breakeven_20,5)/ts_backfill(close,5)),
        rank(ts_backfill(snt_social_value,5)),
        filter=True)",
     "settings": {'decay': 1, 'neutralization': 'SUBINDUSTRY'}},

    # ── ML-3: ML #2: ebitda_rev (SHAP=0.0003, ↑ 높을수록 수익), decay=2
    {"expr": "add(rank(ts_backfill(ebitda,90)/ts_backfill(revenue,90)),
        rank(ts_backfill(return_equity,90)),
        rank(ts_backfill(ebitda,90)/ts_backfill(enterprise_value,90)),
        rank(ts_backfill(call_breakeven_20,5)/ts_backfill(close,5)),
        rank(ts_backfill(snt_social_value,5)),
        filter=True)",
     "settings": {'decay': 2, 'neutralization': 'SUBINDUSTRY'}},

    # ── ML-4: ML #2: ebitda_rev (SHAP=0.0003, ↑ 높을수록 수익), decay=1
    {"expr": "add(rank(ts_backfill(ebitda,90)/ts_backfill(revenue,90)),
        rank(ts_backfill(return_equity,90)),
        rank(ts_backfill(ebitda,90)/ts_backfill(enterprise_value,90)),
        rank(ts_backfill(call_breakeven_20,5)/ts_backfill(close,5)),
        rank(ts_backfill(snt_social_value,5)),
        filter=True)",
     "settings": {'decay': 1, 'neutralization': 'SUBINDUSTRY'}},

    # ── ML-5: ML #3: roa (SHAP=0.0003, ↓ 낮을수록 수익[부호반전]), decay=2
    {"expr": "add(rank(-ts_backfill(operating_income,90)/ts_backfill(assets,90)),
        rank(ts_backfill(return_equity,90)),
        rank(ts_backfill(ebitda,90)/ts_backfill(enterprise_value,90)),
        rank(ts_backfill(call_breakeven_20,5)/ts_backfill(close,5)),
        rank(ts_backfill(snt_social_value,5)),
        filter=True)",
     "settings": {'decay': 2, 'neutralization': 'SUBINDUSTRY'}},

    # ── ML-6: ML #3: roa (SHAP=0.0003, ↓ 낮을수록 수익[부호반전]), decay=1
    {"expr": "add(rank(-ts_backfill(operating_income,90)/ts_backfill(assets,90)),
        rank(ts_backfill(return_equity,90)),
        rank(ts_backfill(ebitda,90)/ts_backfill(enterprise_value,90)),
        rank(ts_backfill(call_breakeven_20,5)/ts_backfill(close,5)),
        rank(ts_backfill(snt_social_value,5)),
        filter=True)",
     "settings": {'decay': 1, 'neutralization': 'SUBINDUSTRY'}},

]