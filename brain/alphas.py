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

    # ── Batch 003: Orthogonal signals + Analyst Guidance domain ─────────

    # [1] Parkinson vol (corr=+0.01 with le36RxeO — fully orthogonal)
    {"expr": "rank(ts_mean(log(high/low)*log(high/low), 20))",
     "settings": {"decay": 10, "neutralization": "SUBINDUSTRY"}},

    # [2] Parkinson vol × short-term reversal
    {"expr": "rank(ts_mean(log(high/low)*log(high/low), 20)) * rank(-ts_delta(close, 5))",
     "settings": {"decay": 10, "neutralization": "SUBINDUSTRY"}},

    # [3] Analyst Guidance: EPS guidance revision (alphaCount=0, coverage=1.0)
    {"expr": "rank(ts_delta(min_custom_eps_guidance, 63))",
     "settings": {"decay": 10, "neutralization": "SUBINDUSTRY"}},

    # [4] Analyst Guidance: operating cashflow guidance revision
    {"expr": "rank(ts_delta(min_operating_cashflow_guidance, 63))",
     "settings": {"decay": 10, "neutralization": "SUBINDUSTRY"}},

    # [5] 21d reversal × volume (moderate orthogonality, new structure)
    {"expr": "rank(-ts_delta(close, 21)) * rank(volume/adv20)",
     "settings": {"decay": 10, "neutralization": "SUBINDUSTRY"}},

]
