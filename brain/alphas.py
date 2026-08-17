# alphas.py — Alpha candidates for current batch
# Edit this file before each run.
# Reference: docs/brain_operators.csv, docs/brain_datafields.csv
#
# Check docs/alpha_results.csv for what has already been tested.

# HYPOTHESES: one entry per distinct theory/mechanism being tested this batch.
# "tags" must come from brain/knowledge_tags.py — add a new tag there first, never
# invent one inline here. Each ALPHAS candidate below references a key via
# "hypothesis" — run.py validates this before submitting to Brain.
HYPOTHESES = {

    "b084_oi_flow_tuning": {
        "tags": ["options_positioning_flow"],
        "batch_label": "Batch 084",
        "knowledge": (
            "brain/search pipeline run on hypothesis 'options_positioning_flow_v1' "
            "(pcr_oi_10 shortlisted 19/20, low baseline turnover 26.5% vs pcr_vol_*'s "
            "150-165%). Diagnosis shows pcr_oi_10 is our most experimented options field: "
            "12 experiments, 4 PASS, best_sharpe=2.20, best_fitness=1.53, using a "
            "ts_backfill-diff ('flow') structure rather than raw level."
        ),
        "observation": (
            "The winning structure is a short-window delta of the ratio (positioning "
            "CHANGE, not level) — consistent with the hypothesis's 'time_property: change "
            "over time rather than level, leading indicator'. Falling P/C ratio = shift "
            "toward calls = bullish, so score = -delta. Untested: (a) whether a slightly "
            "longer diff window pushes fitness past 1.53, (b) whether compounding with a "
            "short reversal component (same convention as prior batches' add(...) alphas) "
            "adds orthogonal information, (c) whether the same delta structure generalizes "
            "to the adjacent pcr_oi_20 window, which has n_experiments=0 despite similarly "
            "low baseline turnover (28.5%)."
        ),
        "justification": (
            "This is the single field in the shortlist with a proven, repeated PASS record. "
            "Tuning its window and testing whether the same mechanism generalizes to a "
            "neighboring tenor is higher-confidence than starting cold on an unproven field."
        ),
    },

    "b084_vol_term_structure": {
        "tags": ["options_positioning_flow"],
        "batch_label": "Batch 084",
        "knowledge": (
            "pcr_vol_150 and pcr_vol_720 both PASSed once each (sharpe=2.04, fitness=1.03) "
            "using the same ts_backfill-diff structure as pcr_oi_10, despite pcr_vol_* "
            "fields having severe raw-level turnover (150-165%, HIGH_TURNOVER on every "
            "single window 10 through 720 in the diagnostics) — the diff/smoothing "
            "transform is what makes them viable at all."
        ),
        "observation": (
            "Both passing windows bracket a mid-to-long maturity range. Untested: a direct "
            "spread between them (pcr_vol_150 - pcr_vol_720) as a term-structure signal — "
            "near-term options traders turning relatively more bullish than long-term "
            "hedgers is a distinct positioning-shift mechanism from either window alone. "
            "Also untested: whether a longer/heavier-smoothed diff on pcr_vol_150 alone "
            "pushes fitness further above the 1.0 pass line (it passed at 1.03, a thin "
            "margin)."
        ),
        "justification": (
            "Both fields already passed individually; a spread between them is a natural "
            "next mechanism (term-structure shift) that neither single-field version tests, "
            "and re-tuning the thinner-margin pass (fitness 1.03) is a low-risk way to check "
            "if it's robust or a fluke."
        ),
    },

    "b084_pricing_signal_explore": {
        "tags": ["options_positioning_flow"],
        "batch_label": "Batch 084",
        "knowledge": (
            "option_breakeven_1080 and forward_price_20 are both untested (n_experiments=0) "
            "but structurally attractive: baseline turnover is 4.8% and 7.0% respectively — "
            "far below the pcr_vol_* family's 150%+ — so unlike those fields, turnover "
            "control isn't the obstacle; raw signal strength is (baseline_sharpe 0.26 and "
            "0.19 alone, both LOW_FITNESS/LOW_SHARPE but no HIGH_TURNOVER warning). Both "
            "scored well in reranking (17/20, 16/20) on direct semantic fit: rising "
            "breakeven/forward price = call-side pressure = bullish, matching the "
            "hypothesis's core direction."
        ),
        "observation": (
            "Neither field has ever been tried, alone or compounded. option_breakeven_1080's "
            "1080-day expiration moves slowly (matches its low turnover), so it likely needs "
            "a longer delta window than the short-dated pcr fields to generate signal. "
            "forward_price_20's 20-day tenor matches the hypothesis's 'short window (days)' "
            "property directly, so a short delta window is the natural first test. Compounding "
            "either with the proven pcr_oi_10 flow signal tests whether they add distinct "
            "information beyond what OI flow already captures; a breakeven+forward compound "
            "on their own tests the 'informed options pricing' sub-mechanism in isolation from "
            "volume/OI-based measures entirely."
        ),
        "justification": (
            "This is the explore half of the batch mix: two fields with high opportunity "
            "(low turnover, decent semantic fit, zero prior experiments) that the refine "
            "candidates above don't touch at all."
        ),
    },

}

ALPHAS = [

    # ── Batch 084: OPTIONS POSITIONING FLOW — OI-flow tuning + vol term structure + pricing explore ──
    #
    # Source: brain/search/run_hypothesis.py run on options_positioning_flow_v1
    # (brain/search/hypotheses.py CURRENT_HYPOTHESIS). Shortlist/diagnostics/experiment-summary
    # tables reviewed 2026-08-17. All fields confirmed MATRIX, USA/TOP3000/delay=1 in
    # docs/brain_datafields.csv.

    # ── hypothesis: b084_oi_flow_tuning ──────────────────────────────────────────────────────────

    # [1] pcr_oi_10 — longer diff window than the proven 3d structure (window tune)
    # Falling P/C OI ratio = shift toward calls = bullish -> score = -delta.
    {"expr": "rank(-ts_delta(ts_backfill(pcr_oi_10, 5), 10))",
     "settings": {"decay": 4, "neutralization": "MARKET"},
     "hypothesis": "b084_oi_flow_tuning"},

    # [2] pcr_oi_10 flow + short reversal — compound with an orthogonal short-horizon component
    {"expr": "add(rank(-ts_delta(ts_backfill(pcr_oi_10, 3), 5)), rank(-ts_zscore(close, 7)), filter=True)",
     "settings": {"decay": 3, "neutralization": "MARKET"},
     "hypothesis": "b084_oi_flow_tuning"},

    # [3] pcr_oi_20 — same proven delta structure as pcr_oi_10, adjacent untested window
    {"expr": "rank(-ts_delta(ts_backfill(pcr_oi_20, 3), 5))",
     "settings": {"decay": 3, "neutralization": "MARKET"},
     "hypothesis": "b084_oi_flow_tuning"},

    # ── hypothesis: b084_vol_term_structure ──────────────────────────────────────────────────────

    # [4] pcr_vol_150 vs pcr_vol_720 — term-structure spread (near-term vs long-dated positioning)
    {"expr": "rank(ts_backfill(pcr_vol_150, 5) - ts_backfill(pcr_vol_720, 5))",
     "settings": {"decay": 5, "neutralization": "MARKET"},
     "hypothesis": "b084_vol_term_structure"},

    # [5] pcr_vol_150 — heavier smoothing / longer diff window (retune the thin 1.03-fitness pass)
    {"expr": "rank(-ts_delta(ts_backfill(pcr_vol_150, 10), 15))",
     "settings": {"decay": 8, "neutralization": "MARKET"},
     "hypothesis": "b084_vol_term_structure"},

    # ── hypothesis: b084_pricing_signal_explore ──────────────────────────────────────────────────

    # [6] option_breakeven_1080 delta + pcr_oi_10 flow — untested pricing signal + proven OI flow
    {"expr": "add(rank(ts_delta(option_breakeven_1080, 20)), rank(-ts_delta(ts_backfill(pcr_oi_10, 3), 5)), filter=True)",
     "settings": {"decay": 5, "neutralization": "MARKET"},
     "hypothesis": "b084_pricing_signal_explore"},

    # [7] forward_price_20 — standalone, untested, short delta window matches its 20d tenor
    {"expr": "rank(ts_delta(forward_price_20, 5))",
     "settings": {"decay": 3, "neutralization": "MARKET"},
     "hypothesis": "b084_pricing_signal_explore"},

    # [8] option_breakeven_1080 + forward_price_20 — pure options-pricing compound, no volume/OI
    {"expr": "add(rank(ts_delta(option_breakeven_1080, 20)), rank(ts_delta(forward_price_20, 5)), filter=True)",
     "settings": {"decay": 4, "neutralization": "MARKET"},
     "hypothesis": "b084_pricing_signal_explore"},

]
