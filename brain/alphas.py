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

    "b079_ebitda_ev_swap": {
        "tags": ["value_yield_premium", "quality_risk_premium"],
        "batch_label": "Batch 079",
        "knowledge": "EBITDA/EV and cashflow_op/EV are both value-yield anchors but "
                      "encode different information: EBITDA excludes depreciation, "
                      "cashflow_op includes working-capital changes.",
        "observation": "#409 (rev_growth + earnings_certainty_rank_deriv + EBITDA/EV + "
                        "zscore(7d)) S=1.84, CORR=0.7608 binding. #414 (no EBITDA/EV) "
                        "S=1.10. Delta=0.74 attributable to EBITDA/EV.",
        "justification": "If the binding portfolio alpha specifically encodes EBITDA/EV "
                          "(not cashflow yield generally), swapping to cashflow_op/EV "
                          "should decorrelate (CORR<0.70) while retaining most of the "
                          "value IC. If CORR stays ~0.76, the binding driver is "
                          "elsewhere (rev_growth/zscore) or is yield-agnostic.",
    },

    "b079_5factor_sboost": {
        "tags": ["value_yield_premium", "profitability_margin_premium"],
        "batch_label": "Batch 079",
        "knowledge": "cashflow_op/EV (yield), ebitda/revenue (margin), and "
                      "cashflow_op/revenue (cashflow margin) are each different from "
                      "EBITDA/EV and from portfolio's existing cashflow_op/assets — "
                      "adding one as a 5th signal should raise S without necessarily "
                      "raising CORR against the binding alpha.",
        "observation": "#409 S=1.84, CORR=0.76. Need S>1.848 to pass S-exception vs "
                        "#373 (threshold=1.848). cashflow_op/assets and revenue/assets "
                        "are confirmed CORR-raising (forbidden).",
        "justification": "A 5th complementary signal (value yield or margin, not "
                          "already in the binding alpha) can push S past the "
                          "S-exception threshold while CORR stays ~0.76 — pass without "
                          "needing to fully decorrelate.",
    },

    "b079_triple_value_density": {
        "tags": ["value_yield_premium", "profitability_margin_premium"],
        "batch_label": "Batch 079",
        "knowledge": "Combining EBITDA/EV + cashflow_op/EV (two yield anchors) with "
                      "ebitda/revenue (margin) maximizes value-signal density in one "
                      "expression, at the cost of turnover from more ranked terms.",
        "observation": "Same #409/#373/#388 baselines as b079_ebitda_ev_swap and "
                        "b079_5factor_sboost — #388 threshold S>2.068 for its own "
                        "S-exception.",
        "justification": "Maximum value density could reach S>2.068 (pass S-exception "
                          "vs #388) but risks LOW_FITNESS from turnover with 6 ranked "
                          "terms — worth testing despite the turnover risk since the "
                          "upside (two independent S-exception passes) is large.",
    },

    "b079_put_breakeven_decay_fix": {
        "tags": ["options_positioning_flow", "post_earnings_drift", "short_term_reversal_microstructure"],
        "batch_label": "Batch 079",
        "knowledge": "put_breakeven_60/close is a contrarian options-positioning signal "
                      "with real IC, but at decay=1 its turnover is too high for "
                      "fitness. Raising decay should trade some Sharpe for a "
                      "turnover reduction that more than compensates in fitness.",
        "observation": "#419 (rev_growth + earnings_certainty_rank_deriv + "
                        "put_breakeven_60/close + zscore(7d), decay=1): S=1.55, "
                        "TO=50.9%, F=0.88 — FAIL LOW_FITNESS despite a real S.",
        "justification": "decay=3 or decay=5 should drop TO enough to push F>1.0 "
                          "while S stays in a still-competitive 1.3-1.5 range. If it "
                          "then passes IS, CORR is revealed — put positioning may be "
                          "genuinely orthogonal to the portfolio's call-leaning bias.",
    },

}

ALPHAS = [

    # ── Batch 079: EBITDA/EV SWAP + S-BOOST ADDITIONS + PUT BREAKEVEN FIX ─────────────────────────────────
    #
    # BATCH 078 DEFINITIVE FINDING: EBITDA/EV carries +0.74 S in #409. Cannot remove it.
    #   #409 (with EBITDA/EV): S=1.84. #414 (no EBITDA/EV, lean 3-factor): S=1.10. Δ=0.74.
    #   earnings_certainty_rank_derivative alone has near-zero IC. It contributes low CORR (CORR=0.76 vs 0.86).
    #   TO issue: earnings_certainty_rank_deriv + zscore(7d) = 42-51% TO. High TO kills fitness.
    #   ONLY #419 (put_breakeven_60 + rev_growth + earnings_certainty_rank_deriv + zscore(7d)) showed promise:
    #     S=1.55, TO=50.9%, F=0.88. Needs higher decay to reduce TO and get F>1.0.
    #
    # SITUATION ANALYSIS:
    #   #409: S=1.84, CORR=0.7608. Binding alpha unknown. Need S>1.848 OR CORR<0.70.
    #   Path A: Replace EBITDA/EV → cashflow_op/EV. If binding uses EBITDA/EV: CORR drops. If not: stays at 0.76.
    #   Path B: Add 5th signal to #409 → S>1.848. Pass S-exception vs #373 (threshold=1.848).
    #   Path C: Fix #419 (put_breakeven_60 + rev_growth + earnings_certainty_rank_deriv) with higher decay.
    #   Path D: Add ebitda/revenue (EBITDA margin profitability) or cashflow_op/revenue (CF margin) as 5th signal.
    #
    # #409 formula for reference: rev_growth + earnings_certainty_rank_deriv + EBITDA/EV + zscore(7d) d=1
    # Target: CORR<0.70 (direct pass) OR S>1.848 with CORR=0.76 (S-exception vs #373 threshold)

    # ── GROUP A: EBITDA/EV swap tests — direct CORR test ─────────────────────────────────────────────────
    #
    # cashflow_op/EV: operating cashflow / enterprise value. Different from EBITDA/EV:
    #   EBITDA excludes depreciation; cashflow_op includes working capital changes.
    #   If binding portfolio alpha uses EBITDA/EV specifically (not cashflow_op/EV):
    #   swapping → CORR(new, binding) drops < 0.70. PASS!
    #   If binding uses both (or neither): CORR stays at 0.76.

    # [1] SWAP: cashflow_op/EV INSTEAD OF EBITDA/EV [primary CORR test]
    # revenue_growth + earnings_certainty_rank_deriv + cashflow_op/EV + zscore(7d), d=1
    # If CORR < 0.70: binding alpha uses EBITDA/EV, not cashflow_op/EV → direct PASS.
    # If CORR ≈ 0.76: binding uses neither, or the CORR comes from revenue_growth + zscore alone.
    # S estimate: 1.60-1.80 (cashflow_op/EV has similar IC to EBITDA/EV in quality compounds).
    # TO: similar to #409 (~42%). Fitness: similar (1.0-1.2).
    {"expr": "add(rank(ts_backfill(revenue, 90) / ts_delay(ts_backfill(revenue, 90), 252)), rank(ts_backfill(earnings_certainty_rank_derivative, 5)), rank(ts_backfill(cashflow_op, 90) / ts_backfill(enterprise_value, 90)), rank(-ts_zscore(close, 7)), filter=True)",
     "settings": {"decay": 1, "neutralization": "MARKET"}, "hypothesis": "b079_ebitda_ev_swap"},

    # ── GROUP B: 5-factor S-boost additions (keep EBITDA/EV, add more) ────────────────────────────────────
    #
    # #409 S=1.84. Need S>1.848 to pass S-exception vs #373 (threshold=1.848).
    # Adding a 5th signal with positive IC could push S to 1.85-1.95.
    # Critical: the 5th signal must NOT be in any binding portfolio alpha (or raise CORR further).
    # Safe 5th signals: EV-based alternatives (cashflow_op/EV), margin signals (ebitda/revenue),
    #   cashflow margin (cashflow_op/revenue). These are different from portfolio's cashflow_op/assets.
    # cashflow_op/assets = FORBIDDEN (confirmed to raise CORR to 0.86).
    # revenue/assets = FORBIDDEN (in #388, raises CORR with #388).

    # [2] #409 + cashflow_op/EV as 5th signal [best S-boost candidate]
    # revenue_growth + earnings_certainty_rank_deriv + EBITDA/EV + cashflow_op/EV + zscore(7d), d=1
    # EV-based double value anchor: EBITDA yield + cashflow yield. Two complementary value signals.
    # EBITDA measures earnings before adjustments; cashflow_op measures actual cash generation.
    # Companies high on BOTH = very cheap on fundamentals AND cash-generative.
    # S estimate: 1.88-1.95 (EBITDA/EV + cashflow_op/EV are complementary, not redundant).
    # CORR: if cashflow_op/EV is in binding alpha → CORR rises above 0.76. If not → stays at 0.76.
    # KEY TEST: if S > 1.848 AND CORR = 0.76 → pass S-exception vs #373. SUBMIT.
    {"expr": "add(rank(ts_backfill(revenue, 90) / ts_delay(ts_backfill(revenue, 90), 252)), rank(ts_backfill(earnings_certainty_rank_derivative, 5)), rank(ts_backfill(ebitda, 90) / ts_backfill(enterprise_value, 90)), rank(ts_backfill(cashflow_op, 90) / ts_backfill(enterprise_value, 90)), rank(-ts_zscore(close, 7)), filter=True)",
     "settings": {"decay": 1, "neutralization": "MARKET"}, "hypothesis": "b079_5factor_sboost"},

    # [3] #409 + ebitda/revenue (EBITDA margin) as 5th signal
    # revenue_growth + earnings_certainty_rank_deriv + EBITDA/EV + ebitda/revenue + zscore(7d), d=1
    # ebitda/revenue = EBITDA MARGIN (profitability, not value). Different from EBITDA/EV (yield).
    # High margin companies: efficient operators, pricing power, sticky revenue.
    # Portfolio uses EBITDA/EV (value) but likely NOT ebitda/revenue (margin) — different information.
    # CORR: ebitda/revenue is different from ebitda/EV → should not raise CORR much.
    # S estimate: +0.05-0.12 over #409. Could reach 1.89-1.96.
    {"expr": "add(rank(ts_backfill(revenue, 90) / ts_delay(ts_backfill(revenue, 90), 252)), rank(ts_backfill(earnings_certainty_rank_derivative, 5)), rank(ts_backfill(ebitda, 90) / ts_backfill(enterprise_value, 90)), rank(ts_backfill(ebitda, 90) / ts_backfill(revenue, 90)), rank(-ts_zscore(close, 7)), filter=True)",
     "settings": {"decay": 1, "neutralization": "MARKET"}, "hypothesis": "b079_5factor_sboost"},

    # [4] #409 + cashflow_op/revenue (cashflow margin) as 5th signal
    # revenue_growth + earnings_certainty_rank_deriv + EBITDA/EV + cashflow_op/revenue + zscore(7d), d=1
    # cashflow_op/revenue = operating cashflow margin. How much cash every dollar of revenue generates.
    # Different from cashflow_op/assets (asset efficiency) and cashflow_op/EV (yield-based).
    # Companies with high cashflow_op/revenue convert revenue efficiently → strong operating business.
    # CORR: portfolio uses cashflow_op/ASSETS (not /revenue) → should not raise CORR significantly.
    # S estimate: similar to [3]. +0.05-0.10 over #409.
    {"expr": "add(rank(ts_backfill(revenue, 90) / ts_delay(ts_backfill(revenue, 90), 252)), rank(ts_backfill(earnings_certainty_rank_derivative, 5)), rank(ts_backfill(ebitda, 90) / ts_backfill(enterprise_value, 90)), rank(ts_backfill(cashflow_op, 90) / ts_backfill(revenue, 90)), rank(-ts_zscore(close, 7)), filter=True)",
     "settings": {"decay": 1, "neutralization": "MARKET"}, "hypothesis": "b079_5factor_sboost"},

    # ── GROUP C: Cashflow_op/EV fully replacing EBITDA/EV + margins ───────────────────────────────────────

    # [5] cashflow_op/EV + ebitda/revenue [SWAP + MARGIN, no EBITDA/EV]
    # revenue_growth + earnings_certainty_rank_deriv + cashflow_op/EV + ebitda/revenue + zscore(7d), d=1
    # No EBITDA/EV: if EBITDA/EV is CORR-driver → CORR drops.
    # cashflow_op/EV as value anchor + ebitda/revenue as profitability anchor.
    # Tests if these two signals together can replace EBITDA/EV's IC (maintain S) AND reduce CORR.
    # S estimate: 1.65-1.85 (two moderate-IC signals replacing one strong-IC signal).
    # CORR: if EBITDA/EV was the binding CORR driver → CORR drops significantly. Best case: < 0.70 PASS.
    {"expr": "add(rank(ts_backfill(revenue, 90) / ts_delay(ts_backfill(revenue, 90), 252)), rank(ts_backfill(earnings_certainty_rank_derivative, 5)), rank(ts_backfill(cashflow_op, 90) / ts_backfill(enterprise_value, 90)), rank(ts_backfill(ebitda, 90) / ts_backfill(revenue, 90)), rank(-ts_zscore(close, 7)), filter=True)",
     "settings": {"decay": 1, "neutralization": "MARKET"}, "hypothesis": "b079_triple_value_density"},

    # [6] #409 with BOTH cashflow_op/EV and ebitda/revenue [6-factor maximum value density]
    # revenue_growth + earnings_certainty_rank_deriv + EBITDA/EV + cashflow_op/EV + ebitda/revenue + zscore(7d)
    # Triple value anchors. High TO expected (6 signals including high-TO derivative).
    # If TO=45-55%: FITNESS FAIL. But S might reach 1.95-2.05 IF it's not killed by TO.
    # Worth testing: if S>2.068 AND CORR≈0.76 → pass S-exception vs #388 (threshold=2.068). SUBMIT.
    # Very aggressive test — might fail fitness, but maximum alpha density.
    {"expr": "add(rank(ts_backfill(revenue, 90) / ts_delay(ts_backfill(revenue, 90), 252)), rank(ts_backfill(earnings_certainty_rank_derivative, 5)), rank(ts_backfill(ebitda, 90) / ts_backfill(enterprise_value, 90)), rank(ts_backfill(cashflow_op, 90) / ts_backfill(enterprise_value, 90)), rank(ts_backfill(ebitda, 90) / ts_backfill(revenue, 90)), rank(-ts_zscore(close, 7)), filter=True)",
     "settings": {"decay": 1, "neutralization": "MARKET"}, "hypothesis": "b079_triple_value_density"},

    # ── GROUP D: Fix #419 (put_breakeven_60) with higher decay ────────────────────────────────────────────
    #
    # #419: rev_growth + earnings_certainty_rank_deriv + put_breakeven_60/close + zscore(7d), d=1
    # S=1.55, TO=50.9%, F=0.88. The put signal (contrarian options) has real IC but TO is too high.
    # Fix: use decay=3 or decay=5 to reduce TO. Lower TO → same S → fitness > 1.0.
    # If F>1.0 → passes IS. Then CORR is revealed. Could be < 0.70 (put vs call divergence).

    # [7] #419 structure with decay=3 [fitness fix]
    # rev_growth + earnings_certainty_rank_deriv + put_breakeven_60/close + zscore(7d), d=3
    # d=3: TO drops from 50.9% to ~28-35%. S drops slightly from 1.55 to maybe 1.40-1.50.
    # F estimate at d=3: 1.40 × 0.70 = 0.98. Maybe borderline. Let's try d=3 first.
    {"expr": "add(rank(ts_backfill(revenue, 90) / ts_delay(ts_backfill(revenue, 90), 252)), rank(ts_backfill(earnings_certainty_rank_derivative, 5)), rank(ts_backfill(put_breakeven_60, 5) / ts_backfill(close, 5)), rank(-ts_zscore(close, 7)), filter=True)",
     "settings": {"decay": 3, "neutralization": "MARKET"}, "hypothesis": "b079_put_breakeven_decay_fix"},

    # [8] #419 structure with decay=5 [more aggressive TO reduction]
    # rev_growth + earnings_certainty_rank_deriv + put_breakeven_60/close + zscore(7d), d=5
    # d=5: TO drops to ~18-25%. S ≈ 1.30-1.45.
    # F estimate at d=5: 1.35 × 0.80 = 1.08. Should pass IS. Reveals CORR.
    # If put_breakeven_60 is genuinely orthogonal to portfolio (contrarian to portfolio's call-bullish): CORR<0.70.
    {"expr": "add(rank(ts_backfill(revenue, 90) / ts_delay(ts_backfill(revenue, 90), 252)), rank(ts_backfill(earnings_certainty_rank_derivative, 5)), rank(ts_backfill(put_breakeven_60, 5) / ts_backfill(close, 5)), rank(-ts_zscore(close, 7)), filter=True)",
     "settings": {"decay": 5, "neutralization": "MARKET"}, "hypothesis": "b079_put_breakeven_decay_fix"},

]
