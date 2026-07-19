# Genetic Programming 알파 후보
# 생성: 2026-07-05 16:19
# 상위 10개 (OS IC > 0.01)

ALPHAS = [
    # GP-1: Train IC=0.0232  OS IC=-0.0403  depth=3 len=5
    # 원본: log(inv(add(ebitda_rev, rev_5d)))
    {"expr": "rank(-log((1/add((ts_backfill(ebitda,90)/ts_backfill(revenue,90)), (ts_mean(returns,5))))))",
     "settings": {'decay': 10, 'neutralization': 'SUBINDUSTRY'}},

    # GP-2: Train IC=0.0224  OS IC=0.0337  depth=2 len=4
    # 원본: add(roa, abs(rev_5d))
    {"expr": "rank(add((ts_backfill(operating_income,90)/ts_backfill(assets,90)), abs((ts_mean(returns,5)))))",
     "settings": {'decay': 10, 'neutralization': 'SUBINDUSTRY'}},

    # GP-3: Train IC=0.0223  OS IC=0.0330  depth=1 len=3
    # 원본: mul(gr_delta_ebitda, ebitda_rev)
    {"expr": "rank(multiply((group_rank(ts_delta(ts_backfill(ebitda,90),252), subindustry)), (ts_backfill(ebitda,90)/ts_backfill(revenue,90))))",
     "settings": {'decay': 10, 'neutralization': 'SUBINDUSTRY'}},

    # GP-4: Train IC=0.0223  OS IC=0.0259  depth=1 len=3
    # 원본: add(gr_ebitda_a, ts_rank_10)
    {"expr": "rank(add((group_rank(ts_backfill(ebitda,90)/ts_backfill(assets,90), subindustry)), (ts_rank(close,10))))",
     "settings": {'decay': 10, 'neutralization': 'SUBINDUSTRY'}},

    # GP-5: Train IC=0.0239  OS IC=0.0252  depth=2 len=6
    # 원본: add(add(rev_63d, delta_ebitda), log(ebitda_a))
    {"expr": "rank(add(add((ts_mean(returns,63)), (ts_delta(ts_backfill(ebitda,90),252))), log((ts_backfill(ebitda,90)/ts_backfill(assets,90)))))",
     "settings": {'decay': 10, 'neutralization': 'SUBINDUSTRY'}},

    # GP-6: Train IC=0.0221  OS IC=0.0222  depth=1 len=3
    # 원본: add(ts_rank_10, gr_fcf_a)
    {"expr": "rank(add((ts_rank(close,10)), (group_rank((ts_backfill(cashflow_op,90)-ts_backfill(capex,90))/ts_backfill(assets,90), subindustry))))",
     "settings": {'decay': 10, 'neutralization': 'SUBINDUSTRY'}},

    # GP-7: Train IC=0.0244  OS IC=0.0192  depth=1 len=3
    # 원본: sub(gr_ebitda_a, bb_pct)
    {"expr": "rank(subtract((group_rank(ts_backfill(ebitda,90)/ts_backfill(assets,90), subindustry)), ((close-ts_mean(close,20))/ts_std_dev(close,20))))",
     "settings": {'decay': 10, 'neutralization': 'SUBINDUSTRY'}},

    # GP-8: Train IC=0.0233  OS IC=0.0176  depth=1 len=3
    # 원본: div(gr_ebitda_a, bb_pct)
    {"expr": "rank(div((group_rank(ts_backfill(ebitda,90)/ts_backfill(assets,90), subindustry)), ((close-ts_mean(close,20))/ts_std_dev(close,20))))",
     "settings": {'decay': 10, 'neutralization': 'SUBINDUSTRY'}},

    # GP-9: Train IC=0.0233  OS IC=-0.0176  depth=1 len=3
    # 원본: div(bb_pct, gr_ebitda_a)
    {"expr": "rank(-div(((close-ts_mean(close,20))/ts_std_dev(close,20)), (group_rank(ts_backfill(ebitda,90)/ts_backfill(assets,90), subindustry))))",
     "settings": {'decay': 10, 'neutralization': 'SUBINDUSTRY'}},

    # GP-10: Train IC=0.0222  OS IC=0.0154  depth=1 len=3
    # 원본: div(roa, bb_pct)
    {"expr": "rank(div((ts_backfill(operating_income,90)/ts_backfill(assets,90)), ((close-ts_mean(close,20))/ts_std_dev(close,20))))",
     "settings": {'decay': 10, 'neutralization': 'SUBINDUSTRY'}},

]