# Batch Results Log

Format per entry:
```
## Batch NNN — YYYY-MM-DD
**Hypothesis:** what signal family / idea we're testing
**Alphas:** N submitted
**Results:** N PASS / N FAIL
**Failures:** LOW_FITNESS x3, SELF_CORR x1, ...
**Key finding:** one sentence on what we learned
**Next:** what to try next
```

---

## Batch 001 — 2026-07-19
**Hypothesis:** Pipeline verification — HL midpoint deviation + simple reversal  
**Alphas:** 2 submitted  
**Results:** 0 PASS / 2 FAIL  
**Failures:** LOW_FITNESS (both) — fitness 0.93 and 0.82, limit 1.0  
**Key finding:** IS Sharpe adequate (1.85, 1.55) but turnover 54–62% penalizes fitness. Decay tuning needed.  
**Next:** N14 decay sweep (15, 20, 25) to reduce turnover → improve fitness

---

## Batch 076 — 2026-08-14
**Hypothesis:** Long-term reversal (1yr/6mo) selects different stocks from 7-35d reversal portfolio → CORR<0.70
**Alphas:** 8 (#398–#405)
**Results:** 0 PASS / 8 FAIL (2 LOW_SHARPE, 6 CORR-blocked 0.84–0.99)
**Failures:** CORR 0.8431–0.9874 (reversal window makes no difference), LOW_SHARPE x2
**Key finding:** Long-term reversal does NOT break CORR. Fundamental signals dominate position selection regardless of reversal window. 2yr revenue_growth (#403 CORR=0.9874) and assets_growth (#404 CORR=0.9687) both near-identical to portfolio. Revenue_growth remains the only known CORR-breaker.
**Next:** Derivative quality signals (cashflow_efficiency_rank_derivative, multi_factor_acceleration_score_derivative) + sentiment signals — completely new families to break CORR

---

## Batch 077 — 2026-08-14
**Hypothesis:** revenue_growth + derivative quality scores + new analyst/sentiment signals → CORR(new,#388)<0.70 since only 2/6 signals shared
**Alphas:** 8 (#406–#413)
**Results:** 0 PASS / 8 FAIL (3 IS FAIL, 5 CORR-blocked 0.76–0.88)
**Failures:** CORR 0.8183–0.8770, IS FAIL x3 (sentiment signals: TO=51-65% kills fitness)
**Key finding:** cashflow_op/assets adds +0.10 CORR (0.86 vs 0.76 without it). #409 BREAKTHROUGH: earnings_certainty_rank_derivative + lean 4-factor → CORR=0.7608 (LOWEST EVER). Sentinel signals dead end (TO destroys fitness). EBITDA/EV is the primary S-carrier in the lean compound.
**Next:** EBITDA/EV swap tests: replace EBITDA/EV with cashflow_op/EV to determine if binding alpha uses EBITDA/EV specifically

---

## Batch 078 — 2026-08-14
**Hypothesis:** Removing EBITDA/EV from #409 drops CORR<0.70; put_breakeven_60 with higher decay passes fitness
**Alphas:** 8 (#414–#421)
**Results:** 0 PASS / 8 FAIL (all IS FAIL)
**Failures:** IS FAIL x8 — removing EBITDA/EV collapses S from 1.84 to 0.58–1.55; put_breakeven d=3/5 still LOW_FITNESS
**Key finding:** EBITDA/EV contributes +0.74 S in the #409 compound. earnings_certainty_rank_derivative alone has near-zero IC. Cannot remove EBITDA/EV — must REPLACE it with an equally-strong but orthogonal value signal. put_breakeven_60 at d=3/5: F=0.97/0.94 (just below 1.0 threshold).
**Next:** Replace EBITDA/EV → cashflow_op/EV (different EV-based yield signal). If binding alpha uses EBITDA/EV specifically: CORR drops below 0.70.

---

## Batch 079 — 2026-08-14
**Hypothesis:** cashflow_op/EV replaces EBITDA/EV → breaks CORR with binding alpha (which uses EBITDA/EV)
**Alphas:** 8 (#422–#429)
**Results:** 1 CORR PASS (#422), 5 CORR-blocked, 2 IS FAIL
**Failures:** CORR 0.7684–0.8386 x5; IS FAIL x2 (put_breakeven d=3/5 still LOW_FITNESS)
**Key finding:** #422 PASSES CORR (<0.70)! Formula: rev_growth + earnings_certainty_rank_derivative + cashflow_op/EV + zscore(7d) d=1, S=1.84, F=1.17, brain_id=LLGE8z7M. Swap EBITDA/EV→cashflow_op/EV is the CORR-breaker. WARNING: ebitda/revenue raises CORR to 0.84 even without EBITDA/EV (#426) — binding alpha strongly correlated with EBITDA-margin stocks. Forbidden additions: EBITDA/EV, ebitda/revenue, cashflow_op/revenue, cashflow_op/assets, revenue/assets.
**Next:** Systematic exploration of the cashflow_op/EV family: decay variants (#422 d=3/5), alternative derivatives, put_breakeven_60 without the high-TO earnings_certainty_rank_derivative

---

## Batch 080 — 2026-08-14
**Hypothesis:** 3-factor lean (no derivative), derivative variants, decay/window sweep of #422, put_breakeven_60 without high-TO derivative
**Alphas:** 8 (#430–#437)
**Results:** 2 PASS (#430 S-exception, #422 variant blocks), 1 FAIL IS, 5 CORR-blocked 0.74–0.79
**Failures:** CORR 0.7493–0.785 x5; FAIL LOW_SUB_UNIVERSE_SHARPE x1 (#434 d=5)
**Key finding:** #430 BREAKTHROUGH: 3-factor lean (rev_growth + cashflow_op/EV + zscore(7d) d=1) S=2.11, self_corr=0.88, PASS via S-exception. SUBMITTED (brain_id=2rpW0Lex). Removing earnings_certainty_rank_derivative IMPROVED S by +0.27 (1.84→2.11) — the derivative was diluting signal. Decay/window variants all CORR-blocked (0.74–0.79): #430 and #388 are now in portfolio, raising S-exception threshold to 2.321. #422 (CORR<0.70, S=1.84, LLGE8z7M) now blocked by #430 (need S>2.321 vs CORR=0.85+ with #430).
**Next:** Need CORR<0.70 vs ALL 15 portfolio alphas (including #430) OR S>2.321 for S-exception. New signal families required — current cashflow_op/EV family is saturated.

---

## Batch 081 — 2026-08-14
**Hypothesis:** Momentum timing (sign-flip of reversal) breaks CORR with ALL 15 portfolio alphas; alternative growth/value anchors (net_income, gross_profit, revenue/price) break CORR with #388/#430
**Alphas:** 8 (#438–#445); 3 field errors (#442 net_income, #443 gross_profit, #444 net_income — Brain uses `income`/`cashflow_fin`/`equity`)
**Results:** 0 PASS / 4 FAIL IS / 3 FIELD ERROR / 1 CORR-blocked (CORR=0.9398)
**Failures:** #438–441 ALL momentum variants S=-0.53 to +0.16 (momentum has near-zero IC in this universe); #445 CORR=0.9398 — revenue/price too correlated with cashflow_op/EV (both = "cheap quality stocks")
**Key finding:** MOMENTUM IS PERMANENTLY DEAD. All 4 variants (5d/7d/21d/lean) have S≈0 or negative — reversal timing is irreplaceable. Correct Brain field names: `income` (Net Income), `equity` (Book Value), `cashflow_fin` (Financing CF). #445 (rev_growth + revenue/price + reversal) shows IS PASS S=2.16, F=1.60 but CORR=0.94 — both numerators are `revenue` → selects same companies → correlated with #430.
**Next:** Use correct field names for income/equity signals. Test `income` growth (net income ≠ revenue growth → different company selection). Test `equity`/EV (balance sheet value, orthogonal to portfolio's cashflow signals). Test `cashflow_fin`/EV (capital return yield — completely new).

---

## Batch 082 — 2026-08-14
**Hypothesis:** `income` (net income) growth as alternative CORR-breaker; `equity`/EV (balance sheet value) as orthogonal value anchor; `cashflow_fin`/EV (capital return yield) as new signal
**Alphas:** 8 (#446–#453)
**Results:** 0 PASS / 2 LOW_FITNESS / 6 CORR-blocked (0.9014–0.9725); #449 CORR=0.7363 NEAREST TO 0.70 EVER
**Failures:** #449 CORR=0.7363 — 0.036 above 0.70 cutoff; S=1.65 insufficient for S-exception. cashflow_fin/EV=0.9725 (highest ever — capital return highly correlated with quality portfolio). income_growth+cashflow_op/EV CORR=0.9045 (income growth ≈ revenue growth in stock selection).
**Key finding:** BREAKTHROUGH: #449 (rev_growth + equity/EV + reversal) CORR=0.7363 — closest ever. equity/EV (balance sheet value) is MORE orthogonal to portfolio than cashflow_op/EV (income statement). Confirms: portfolio's binding quality signal uses cashflow, not book value → equity/EV evades it. Need 0.036 more CORR reduction. cashflow_fin/EV is FORBIDDEN (CORR=0.9725). income_growth ≈ revenue_growth in selection (both CORR 0.90+). Lean 3-factor beats 4-factor: adding cashflow_op/EV to #449 raised CORR from 0.73→0.92.
**Next:** Add 4th signal to #449 that drops CORR from 0.7363 → <0.70. Candidates: income/EV (earnings yield), equity_growth (book value growth), equity/assets (leverage ratio). Avoid adding any cashflow signal (all raise CORR). Do NOT add income_growth (same stock selection as rev_growth → no CORR benefit).

---

## Batch 083 — 2026-08-15
**Hypothesis:** 4-factor additions to #449 (income/EV, equity/assets, equity_growth) drop CORR from 0.7363 → <0.70; reversal window variants adjust S for S-exception
**Alphas:** 8 (#454–#461)
**Results:** 0 PASS / 4 FAIL IS/FITNESS / 4 CORR-blocked (0.8383–0.8964)
**Failures:** ALL 4-factor additions RAISED CORR (0.7363→0.858+). 14d reversal kills S (1.37). equity/assets alone LOW_FITNESS (S=1.00).
**Key finding:** #449 is LOCAL MINIMUM for CORR — adding ANY signal (income/EV, equity_growth, equity/assets) raises CORR from 0.7363 to 0.84-0.90+. These signals are all correlated with the binding portfolio alpha. equity/EV is uniquely orthogonal. income/EV is similar to EBITDA/EV (both earnings-based → correlated with quality reversal cluster). S gap for S-exception: need S=1.671 (binding alpha S>1.50), #449 S=1.65 → gap of 0.020.
**Next:** (A) Test completely new signal: `cashflow_dividends`/EV (dividend yield — mature payers ≠ beaten-down quality stocks, not in portfolio). (B) S-boost micro-variants: 5d reversal, 6-month revenue growth, 60d equity backfill — try to push S from 1.65 to 1.671+. (C) 2-factor baseline: equity/EV + reversal alone to measure timing CORR floor.
