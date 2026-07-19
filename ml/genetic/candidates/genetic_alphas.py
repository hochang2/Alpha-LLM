# ──────────────────────────────────────────────────────────
# Genetic Programming 알파 후보
# 생성: 2026-06-23 19:42
# 상위 10개 (OS IC > 0.01 필터)
# ──────────────────────────────────────────────────────────

ALPHAS = [
    # GP-1: Train IC=0.0180  OS IC=0.0389  depth=2 len=6
    # 원본: add(add(vol_ret, ebitda_rev), sqrt(revenue_gr))
    {"expr": "rank(add(add((ts_mean((volume/adv20)*returns,5)), (ts_backfill(ebitda,90)/ts_backfill(revenue,90))), sqrt((ts_delta(ts_backfill(revenue,90),252)/(ts_backfill(revenue,90)+0.001)))))",
     "settings": {'decay': 2, 'neutralization': 'SUBINDUSTRY'}},

    # GP-2: Train IC=0.0208  OS IC=0.0373  depth=1 len=3
    # 원본: add(delta_ebitda, ebitda_rev)
    {"expr": "rank(add((ts_delta(ts_backfill(ebitda,90),252)), (ts_backfill(ebitda,90)/ts_backfill(revenue,90))))",
     "settings": {'decay': 2, 'neutralization': 'SUBINDUSTRY'}},

    # GP-3: Train IC=0.0184  OS IC=0.0356  depth=2 len=4
    # 원본: log(add(ebitda_rev, rev_5d))
    {"expr": "rank(log(add((ts_backfill(ebitda,90)/ts_backfill(revenue,90)), (ts_mean(returns,5)))))",
     "settings": {'decay': 2, 'neutralization': 'SUBINDUSTRY'}},

    # GP-4: Train IC=0.0188  OS IC=0.0324  depth=2 len=4
    # 원본: sqrt(add(ebitda_rev, gr_delta_ebitda))
    {"expr": "rank(sqrt(add((ts_backfill(ebitda,90)/ts_backfill(revenue,90)), (group_rank(ts_delta(ts_backfill(ebitda,90),252), subindustry)))))",
     "settings": {'decay': 2, 'neutralization': 'SUBINDUSTRY'}},

    # GP-5: Train IC=0.0209  OS IC=0.0288  depth=1 len=3
    # 원본: add(delta_ebitda, gr_fcf_a)
    {"expr": "rank(add((ts_delta(ts_backfill(ebitda,90),252)), (group_rank((ts_backfill(cashflow_op,90)-ts_backfill(capex,90))/ts_backfill(assets,90), subindustry))))",
     "settings": {'decay': 2, 'neutralization': 'SUBINDUSTRY'}},

    # GP-6: Train IC=0.0183  OS IC=0.0286  depth=1 len=3
    # 원본: add(rev_5d, gr_ebitda_a)
    {"expr": "rank(add((ts_mean(returns,5)), (group_rank(ts_backfill(ebitda,90)/ts_backfill(assets,90), subindustry))))",
     "settings": {'decay': 2, 'neutralization': 'SUBINDUSTRY'}},

    # GP-7: Train IC=0.0180  OS IC=0.0271  depth=2 len=4
    # 원본: abs(add(gr_delta_ebitda, fcf_a))
    {"expr": "rank(abs(add((group_rank(ts_delta(ts_backfill(ebitda,90),252), subindustry)), ((ts_backfill(cashflow_op,90)-ts_backfill(capex,90))/ts_backfill(assets,90)))))",
     "settings": {'decay': 2, 'neutralization': 'SUBINDUSTRY'}},

    # GP-8: Train IC=0.0186  OS IC=0.0264  depth=1 len=3
    # 원본: add(roa, gr_delta_ebitda)
    {"expr": "rank(add((ts_backfill(operating_income,90)/ts_backfill(assets,90)), (group_rank(ts_delta(ts_backfill(ebitda,90),252), subindustry))))",
     "settings": {'decay': 2, 'neutralization': 'SUBINDUSTRY'}},

    # GP-9: Train IC=0.0181  OS IC=0.0264  depth=1 len=3
    # 원본: mul(gr_delta_ebitda, roa)
    {"expr": "rank(multiply((group_rank(ts_delta(ts_backfill(ebitda,90),252), subindustry)), (ts_backfill(operating_income,90)/ts_backfill(assets,90))))",
     "settings": {'decay': 2, 'neutralization': 'SUBINDUSTRY'}},

    # GP-10: Train IC=0.0196  OS IC=0.0259  depth=2 len=4
    # 원본: add(ebitda_rev, sqrt(oc_ret))
    {"expr": "rank(add((ts_backfill(ebitda,90)/ts_backfill(revenue,90)), sqrt(((close-open)/open))))",
     "settings": {'decay': 2, 'neutralization': 'SUBINDUSTRY'}},

]