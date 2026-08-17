---

## Batch 066 — 2026-08-10
**Hypothesis:** Push through 0.70 CORR barrier: reversal window 35d/42d + decay d=2/d=3
**Alphas:** 8 submitted (#319–#326)
**Results:** 0 portfolio-eligible / 6 IS PASS all CORR-blocked / 2 IS FAIL

| id  | Expression (short)                                               | Neu    | d  | S    | F    | TO    | CORR   | Result |
|-----|------------------------------------------------------------------|--------|----|----- |------|-------|--------|--------|
| 319 | add(CF_guidance/cl, call_break20, EBITDA/EV, -tsrank(cl,35))     | MARKET | 3  | 1.27 | 1.10 | 18.5% | 0.7080 | IS PASS → CORR BLOCKED |
| 320 | add(CF_guidance/cl, call_break20, EBITDA/EV, -tsrank(cl,35))     | MARKET | 2  | 1.33 | 1.07 | 22.9% | **0.705** | IS PASS → CORR BLOCKED (closest ever!) |
| 321 | add(CF_guidance/cl, call_break20, EBITDA/EV, -tsrank(cl,28))     | MARKET | 2  | 1.37 | 1.08 | 24.2% | 0.7151 | IS PASS → CORR BLOCKED |
| 322 | add(CF_guidance/cl, call_break20, EBITDA/EV, -tsrank(cl,42))     | MARKET | 3  | 1.23 | 1.08 | 17.8% | -      | FAIL LOW_SHARPE |
| 323 | add(CF_guidance/cl, call_break20, EBITDA/EV, -tsrank(cl,42))     | MARKET | 2  | 1.30 | 1.06 | 22.0% | 0.7094 | IS PASS → CORR BLOCKED |
| 324 | add(FCF_guidance/cl, call_break20, EBITDA/EV, -tsrank(cl,35))    | MARKET | 2  | 1.34 | 1.08 | 22.9% | 0.7062 | IS PASS → CORR BLOCKED |
| 325 | add(EPS_guidance/cl, call_break20, EBITDA/EV, -tsrank(cl,35))    | MARKET | 2  | 1.34 | 1.08 | 23.0% | 0.7065 | IS PASS → CORR BLOCKED |
| 326 | add(CF_guidance/cl, EBITDA/EV, ROE, -tsrank(cl,28))              | MARKET | 3  | 0.93 | 0.95 | 12.0% | -      | FAIL LOW_SHARPE,LOW_FITNESS (no call_break20 → S collapses) |

Brain IDs: #319=kqPZZmEL, #320=O0GxxwYq, #321=xANddwQm, #322=LLGdddba, #323=xANddx5W, #324=MPGLL7o6, #325=blQdd65Z, #326=KPGEEVXg

**COMPLETE CORR GRADIENT (CF guidance + call_break20 + EBITDA/EV + reversal, MARKET):**

| Window | d | CORR  | Gap  |
|--------|---|-------|------|
| 21d    | 4 | 0.7376| 0.0376 |
| 21d    | 3 | 0.7283| 0.0283 |
| 28d    | 4 (FCF) | 0.7235 | 0.0235 |
| 28d    | 3 | 0.7167| 0.0167 |
| 28d    | 2 | 0.7151| 0.0151 |
| 35d    | 3 | 0.7080| 0.0080 |
| 42d    | 2 | 0.7094| 0.0094 (↑ reversal!) |
| FCF 35d| 2 | 0.7062| 0.0062 |
| EPS 35d| 2 | 0.7065| 0.0065 |
| **CF 35d** | **2** | **0.705** | **0.005** |

**Key findings:**

1. **35d = OPTIMAL WINDOW. 42d REVERSES CORR TREND (0.7094 > 0.705).**
   At 42d, the reversal signal starts overlapping with a DIFFERENT portfolio pattern.
   This shows a local minimum at 35d: shorter windows have higher CORR (more reversal pool overlap),
   longer windows have higher CORR (different reason — possibly momentum-like behavior at 42d+).

2. **Changing guidance type (FCF/EPS) barely helps at 35d+d=2: all ~0.705-0.707.**
   The call_break20 + EBITDA/EV shared with #300 dominates CORR. Guidance type is marginal.

3. **Removing call_break20 kills S: #326 (no call_break20) → S=0.93. FAIL.**
   call_break20 is irreplaceable for signal strength. Cannot remove it.

4. **0.005 gap is a structural floor for (guidance+call_break20+EBITDA/EV) base.**
   Further decay (d=2→d=1) would kill F (K=0.148, d=1, TO≈30% → F<1.0).
   Guidance type changes give at most 0.001-0.002 CORR reduction. Not enough.

5. **CONCLUSION: Must change the BASE SIGNAL, not parameters.**
   The 0.005 gap cannot be closed by parameter tuning within the guidance+call+EBITDA/EV family.
   Options: A) replace EBITDA/EV with different value metric + hope S holds
            B) Use a completely different signal family (sentiment, fundamental score)
            C) Change reversal metric from ts_rank(close) to ts_mean(returns) or ts_zscore

**NEXT: Batch 067 — base signal change: (1) replace EBITDA/EV with alternatives, (2) different reversal metric, (3) new signal families (social sentiment, fundamental scores). 8 alphas.**

---

## Batch 067 — 2026-08-10
**Hypothesis:** Break 0.005 CORR floor: replace EBITDA/EV, change reversal metric, try sentiment signals
**Alphas:** 7 completed (1 error) (#327–#334, #327 errored)
**Results:** 0 portfolio-eligible / 2 IS PASS both CORR-blocked / 5 IS FAIL / 1 ERROR

| id  | Expression (short)                                              | Neu    | d  | S    | F    | TO    | CORR   | Result |
|-----|-------------------------------------------------------------|--------|----|----- |------|-------|--------|--------|
| 327 | add(CF_guidance/cl, call_break20, book_value_per_share/cl, -tsrank35) | MARKET | 2 | ERROR | - | - | - | ERROR: invalid field `book_value_per_share` |
| 328 | add(CF_guidance/cl, call_break20, operating_income/EV, -tsrank35) | MARKET | 2 | 1.25 | 0.97 | 22.7% | -      | FAIL LOW_FITNESS (F=0.97, just below!) |
| 329 | add(CF_guidance/cl, call_break20, cashflow_op/assets, -tsrank35) | MARKET | 2 | 1.47 | 1.21 | 23.1% | 0.7340 | IS PASS → CORR BLOCKED (S-exception BOUNDARY!) |
| 330 | add(CF_guidance/cl, call_break20, EBITDA/EV, -ts_mean(ret,35))  | MARKET | 2 | 1.20 | 1.09 | 17.2% | -      | FAIL LOW_SHARPE (return reversal weaker) |
| 331 | add(CF_guidance/cl, call_break20, EBITDA/EV, -tsrank35)         | INDUST | 2 | 1.79 | 1.32 | 25.9% | 0.8223 | IS PASS → CORR BLOCKED (INDUSTRY=worse, 0.822!) |
| 332 | add(snt_buzz, CF_guidance/cl, EBITDA/EV)                        | MARKET | 4 | 0.50 | 0.27 | 22.7% | -      | FAIL: sentiment dead |
| 333 | add(snt_buzz, call_break20, EBITDA/EV)                          | MARKET | 4 | 0.83 | 0.50 | 26.5% | -      | FAIL: sentiment dead |
| 334 | add(CF_guidance/cl, call_break20, EBITDA/EV, -tsrank35) no filter | MARKET | 2 | 1.13 | 0.85 | 27.0% | -     | FAIL: no filter kills quality |

Brain IDs: #328=9qp7VVjd, #329=ZYEK0nz8, #330=N1bRQP1e, #331=kqPZVvmz, #332=d5ZROvWg, #333=1YpzxRqz, #334=ZYEK0JxZ

**KEY FINDING — #329 S-EXCEPTION AT BOUNDARY:**

| Alpha | Value metric | S | CORR |
|-------|-------------|---|------|
| EBITDA/EV (#320) | Earnings EV yield | 1.33 | 0.705 |
| cashflow_op/assets (#329) | Cash ROA | **1.47** | **0.734** |

cashflow_op/assets: higher S (+0.14) but higher CORR (+0.029) vs EBITDA/EV.
S-exception condition: new_S > blocking_S × 1.10 → 1.47 > 1.336 (if #300 actual S=1.336).
Brain rejected → #300's actual stored Sharpe ≈ **1.34-1.35** (displayed as 1.33, rounded down).
Exact threshold: 1.35 × 1.10 = 1.485. Need S ≥ 1.49+ to pass S-exception.

At d=1: S prediction ≈ 1.55. K=0.157 (higher than EBITDA/EV's 0.148). F at d=1:
  F = 1.55 × √(0.157/0.34) = 1.55 × 0.679 = **1.053** → F > 1.0! PASSES.
→ **d=1 with cashflow_op/assets is the best S-exception candidate.**

**Other findings:**
- `book_value_per_share` invalid Brain field name. Use `total_equity / shares` or find correct name.
- INDUSTRY neutralization → CORR=0.822 (worse than MARKET). Wrong direction.
- ts_mean(returns, 35) reversal: S=1.20 (weaker than ts_rank price reversal). Keep ts_rank.
- sentiment (snt_buzz): S=0.50-0.83 — completely dead signals. Do not retry.
- No filter=True: S=1.13 — quality filter is essential.
- cashflow_op/assets is correlated with CF guidance (actual CF correlates with CF guidance forecasts)
  → replacing EBITDA/EV with cashflow_op/assets raises CORR (vs EBITDA/EV which is earnings-based).

**NEXT: Batch 068 — push S-exception with cashflow_op/assets d=1. Also: cashflow_op/EV, PCR replace call_break20. 8 alphas.**

---

## Batch 068 — 2026-08-11
**Hypothesis:** (1) cashflow_op/assets d=1 for S-exception; (2) cashflow_op/EV (EV norm); (3) pcr_vol_20 replace call_break20; (4) 5-factor dilute call_break20; (5) FCF guidance variant
**Alphas:** 8 (#335–#342)
**Results:** 0 portfolio / 5 IS PASS (all CORR-blocked) / 3 IS FAIL

| id  | Expression (short)                                            | Neu    | d  | S    | F    | TO    | CORR   | Result |
|-----|-------------------------------------------------------------|--------|----|----- |------|-------|--------|--------|
| 335 | add(CF_guid/cl, call_break20, cashflow_op/assets, -tsrank35) | MARKET | 1 | 1.50 | 1.05 | 32.7% | 0.7275 | IS PASS → CORR blocked |
| 336 | add(CF_guid/cl, call_break20, cashflow_op/EV, -tsrank35)     | MARKET | 1 | 1.41 | 0.97 | 32.3% | —      | FAIL LOW_FITNESS |
| 337 | add(CF_guid/cl, call_break20, cashflow_op/EV, -tsrank35)     | MARKET | 2 | 1.38 | 1.12 | 22.8% | 0.7172 | IS PASS → CORR blocked |
| 338 | add(CF_guid/cl, call_break20, cashflow_op/assets, -tsrank30) | MARKET | 2 | 1.49 | 1.21 | 23.9% | 0.7357 | IS PASS → CORR blocked |
| 339 | add(CF_guid/cl, call_break20, cashflow_op/assets, EBITDA/EV, -tsrank35) | MARKET | 2 | 1.57 | 1.48 | 18.1% | 0.8679 | IS PASS → CORR blocked |
| 340 | add(CF_guid/cl, pcr_vol_20, EBITDA/EV, -tsrank35)            | MARKET | 2 | 1.15 | 0.72 | 32.9% | —      | FAIL (pcr_vol_20 weak) |
| 341 | add(CF_guid/cl, pcr_vol_20, cashflow_op/assets, -tsrank35)   | MARKET | 2 | 1.01 | 0.65 | 32.3% | —      | FAIL |
| 342 | add(FCF_guid/cl, call_break20, cashflow_op/assets, -tsrank35) | MARKET | 1 | 1.50 | 1.04 | 32.7% | 0.7284 | IS PASS → CORR blocked |

Brain IDs: #335=88pe2NEm, #336=N1bR2KVE, #337=Xgo8Oaeb, #338=88pe2wom, #339=0mpMaZp1, #340=78znr8X1, #341=e733J5VM, #342=d5ZZwYKx

**KEY FINDINGS — BLOCKING ALPHA IDENTIFIED:**

CORR-blocked alphas share CORR≈0.72-0.87 with the portfolio. From S-exception failure pattern:
- #342 (S=1.50, CORR=0.7284) fails: blocking_S > 1.50/1.10 = 1.364
- #339 (S=1.57, CORR=0.8679) fails: blocking_S > 1.57/1.10 = 1.427

→ REV_A (a portfolio reversal alpha) has S ≈ **1.43-1.45**. S-exception threshold = **1.595**.

For #339 (5-factor with EBITDA/EV): CORR=0.8679 is with #300 (shares all 3 of #300's components).
S-exception vs #300: 1.57 > 1.33×1.10=1.463 → PASSES vs #300.
BUT fails vs REV_A: 1.57 < 1.45×1.10=1.595.
→ Brain requires new_S > ALL correlated alphas × 1.10. REV_A is the binding constraint.

**CRUCIAL: 5-factor d=1 TARGET**
- #339 at d=2: S=1.57, K=0.161, TO=18.1%, F=1.48. K = 1.48²×0.181/1.57² = 0.161.
- At d=1: TO≈27%, estimated S≈1.62-1.65.
  F = 1.62×√(0.161/0.27) = 1.62×0.772 = 1.25 → F PASSES.
- If S≥1.60 > 1.595: S-exception vs REV_A FIRES → PASS!

**Other findings:**
- cashflow_op/EV d=1 (#336): FAIL LOW_FITNESS (F=0.97). K=0.153 too low for d=1.
- pcr_vol_20 (#340-341): S=1.01-1.15, completely fails. call_break20 is irreplaceable.
- 5-factor dilution of call_break20 (20%→25%): CORR=0.87 due to EBITDA/EV overlap with #300.
  But the 5-factor approach gives highest S (1.57). At d=1, S-exception might fire.

**K constant summary:**
| Signal | K |
|--------|---|
| EBITDA/EV d=2 (baseline #320) | 0.148 |
| cashflow_op/EV d=2 (#337) | 0.150 |
| cashflow_op/assets d=1 (#335) | 0.160 |
| 5-factor d=2 (#339) | 0.161 ← highest |

→ 5-factor K=0.161 is highest because 5-factor diversification reduces TO more than S.

**NEXT: Batch 069 — 5-factor d=1 (primary S-exception), + reversal window sweep (65d/90d/120d to reduce REV_A CORR). 8 alphas.**

---

## Batch 069 — 2026-08-11
**Hypothesis:** 5-factor d=1 for S-exception (S≈1.62+); reversal window sweep (65d/90d/120d) to escape REV_A CORR
**Alphas:** 8 (#343–#350)
**Results:** 0 portfolio / 6 IS PASS (all CORR-blocked) / 2 IS FAIL

| id  | Expression (short)                                              | Neu    | d  | S    | F    | TO    | CORR   | Result |
|-----|------------------------------------------------------------|--------|----|----- |------|-------|--------|--------|
| 343 | 5-factor EBITDA/EV d=1 (CF_guid+call20+cashflow_op/assets+EBITDA/EV+rev35) | MARKET | 1 | 1.61 | 1.29 | 25.8% | 0.8615 | IS PASS → CORR blocked |
| 344 | 5-factor cashflow_op/EV d=1 (CF_guid+call20+cashflow_op/assets+cashflow_op/EV+rev35) | MARKET | 1 | 1.66 | 1.33 | 25.0% | 0.8577 | IS PASS → CORR blocked |
| 345 | 5-factor cashflow_op/EV d=2 (same structure, slower decay)      | MARKET | 2 | 1.62 | 1.53 | 17.6% | 0.8645 | IS PASS → CORR blocked |
| 346 | CF_guid+call20+EBITDA/EV + 65d rev                              | MARKET | 2 | 1.25 | 1.06 | 20.0% | 0.7457 | IS PASS → CORR blocked (65d WORSE than 35d!) |
| 347 | CF_guid+call20+EBITDA/EV + 90d rev                              | MARKET | 2 | 1.08 | 0.89 | 18.8% | —      | FAIL LOW_SHARPE+LOW_FITNESS |
| 348 | CF_guid+call20+cashflow_op/assets + 65d rev                     | MARKET | 1 | 1.46 | 1.07 | 28.7% | 0.7146 | IS PASS → CORR blocked |
| 349 | CF_guid+call20+cashflow_op/EV + 65d rev                         | MARKET | 2 | 1.30 | 1.11 | 19.9% | 0.732  | IS PASS → CORR blocked (65d WORSE than 35d for EV!) |
| 350 | CF_guid+call20+EBITDA/EV + 120d rev                             | MARKET | 2 | 0.96 | 0.77 | 17.9% | —      | FAIL |

Brain IDs: #343=LLG9P9a1, #344=XgoWjWvl, #345=QPG313Np, #346=zqNYvdL8, #347=RRmVJe2a, #348=58pQZEYJ, #349=0mpRbNx8, #350=QPG31gkG

**KEY FINDINGS — REV_A S PINPOINTED:**

S-exception failure series (all have REV_A CORR≈0.73 which is the binding constraint):
- #338 (S=1.49) fails: REV_A_S > 1.354
- #342 (S=1.50) fails: REV_A_S > 1.364
- #343 (S=1.61) fails: REV_A_S > 1.464
- #344 (S=1.66) fails: REV_A_S > **1.509** ← most restrictive

**REV_A_S ≈ 1.51. S-exception threshold = 1.51 × 1.10 = 1.661.**

#344 has S=1.66 (displayed) = fails by 0.001! The actual S=1.655-1.659 (rounded to 1.66).
Brain requires new_S to exceed EVERY correlated alpha's S×1.10.
- vs #300 (CORR≈0.86, S=1.33): S-exception passes (1.66 > 1.463) ✓
- vs REV_A (CORR≈0.73, S=1.51): S-exception fails (1.66 < 1.661) ✗

**Long reversal window = dead end:**
- 65d: CORR goes UP vs 35d for EBITDA/EV (+0.041), cashflow_op/EV (+0.015).
- 90d: S=1.08, FAIL. 120d: S=0.96, FAIL. Long windows kill signal quality.
- 35d is the global CORR minimum. No window escape possible.

**5-factor S progression:**
- 4-factor cashflow_op/assets d=2: S=1.47 (Batch 067)
- 5-factor d=2 (EBITDA/EV): S=1.57 (+6.8%, Batch 068 #339)
- 5-factor d=1 (cashflow_op/EV): S=1.66 (+5.7%, Batch 069 #344) ← highest
- 6-factor d=1 (expected): S≈1.72-1.78 → TARGET > 1.661

K constants for sizing analysis:
| Alpha | K |
|-------|---|
| 4-factor EBITDA/EV d=2 (#320) | 0.148 |
| 5-factor d=2 (#339) | 0.161 |
| 5-factor d=1 (#344) | 0.160 |

**NEXT: Batch 070 — 6-factor d=1 (PRIMARY: S≈1.72-1.78, must clear 1.661). Also 7-factor, FCF guidance 6-factor. 8 alphas.**

---

## Batch 070 — 2026-08-11
**Hypothesis:** 6-factor d=1 clears S-exception threshold 1.661 (predicted S≈1.72-1.78 = +5-8% from 5-factor)
**Alphas:** 8 submitted (#351–#358), 3 simulation errors, 5 IS PASS all CORR-blocked
**Results:** 0 portfolio-eligible

| id  | Expression (short)                                                     | d | S    | F    | TO    | CORR   | Result |
|-----|------------------------------------------------------------------------|---|------|------|-------|--------|--------|
| 351 | 6-factor d=1: CF_guid+call20+cashflow_op/assets+cashflow_op/EV+EBITDA/EV+rev35 | 1 | — | — | — | — | **SIMULATION ERROR** |
| 352 | 6-factor d=2: same structure, slower decay                             | 2 | 1.50 | 1.56 | 13.5% | 0.8549 | IS PASS → CORR blocked |
| 353 | 7-factor d=1: +operating_income/assets                                 | 1 | 1.36 | 1.31 | 16.4% | 0.8564 | IS PASS → CORR blocked |
| 354 | 6-factor FCF guidance d=1: FCF_guid replace CF_guid                   | 1 | 1.53 | 1.35 | 19.2% | 0.853  | IS PASS → CORR blocked |
| 355 | 5-factor (no cashflow_op/assets) d=1: CF_guid+call20+cashflow_op/EV+EBITDA/EV+rev35 | 1 | — | — | — | — | **SIMULATION ERROR** |
| 356 | 6-factor op_inc/assets d=1: CF_guid+call20+cashflow_op/assets+op_inc/assets+EBITDA/EV+rev35 | 1 | 1.42 | 1.26 | 20.8% | 0.8453 | IS PASS → CORR blocked |
| 357 | 6-factor op_inc/EV d=1: CF_guid+call20+cashflow_op/assets+op_inc/EV+EBITDA/EV+rev35 | 1 | 1.51 | 1.31 | 19.7% | 0.859  | IS PASS → CORR blocked |
| 358 | 7-factor d=2: same 7-factor at slower decay                            | 2 | —    | —    | —     | —      | **SIMULATION ERROR** |

K constants (completed alphas):
| Alpha | K |
|-------|---|
| #352 (6-factor d=2) | 0.146 ← dropped from 5-factor's 0.161! |
| #353 (7-factor d=1) | 0.152 |
| #354 (6-factor FCF d=1) | 0.149 |
| #356 (6-factor op_inc/assets d=1) | 0.164 |
| #357 (6-factor op_inc/EV d=1) | 0.148 |

**CRITICAL FINDING — DILUTION TRAP: EV-NORMALIZED METRICS ANTI-SYNERGIZE**

S progression at d=2: **5-factor cashflow_op/EV (#345): S=1.62 → 6-factor +EBITDA/EV (#352): S=1.50 (-7.4%)**

Why S DROPPED instead of rising:
1. cashflow_op/EV and EBITDA/EV are **both EV-normalized profitability metrics** → high inter-signal correlation (≈0.80+).
2. In add(), adding a correlated 6th signal: each existing signal gets diluted from 20%→17% weight.
3. Net: the correlated 6th factor adds noise, not information → S falls.
4. Compare with the SUCCESSFUL 4→5 factor: cashflow_op/assets (assets-normalized) was ORTHOGONAL to EBITDA/EV (EV-normalized) → S rose (+6.8%).

Rule: within EV-normalized metrics (EBITDA/EV, cashflow_op/EV, operating_income/EV), **adding more than one causes anti-synergy.** They compete rather than complement.

**7-factor (#353): S=1.36 (-18% from 5-factor).** Each additional correlated factor degrades S further.

**3 simulation errors** (#351, #355, #358): transient Brain API failures (valid expressions, Brain-side issue). Not retrying — the d=2 baseline (#352) already proved the 6-factor with EBITDA/EV approach is dead.

**S-exception analysis (all 5 blocked):**
- CORR=0.845-0.860 with #300 (the most correlated shown).
- REV_A still binding at S-exception threshold 1.661.
- #356 (S=1.42, CORR=0.8453): actually FAILS vs #300 too! 1.42 < 1.33×1.10=1.463. Both constraints bind.

**NEXT: Batch 071 — New approach: (A) remove reversal signal to break REV_A CORR<0.70 (Group A primary), (B) revenue-based orthogonal 6th factor, (C) micro-tune #344. 8 alphas.**

---

## Batch 071 — 2026-08-11
**Hypothesis:** (A) Remove reversal → CORR_REV_A<0.70 direct pass; (B) revenue/assets as orthogonal 6th factor; (C) micro-tune #344
**Alphas:** 8 (#358–#365), 1 IS FAIL, 7 IS PASS all CORR-blocked

| id  | Expression (short)                                              | d | S    | F    | TO    | CORR   | Result |
|-----|-----------------------------------------------------------------|---|------|------|-------|--------|--------|
| 358 | 4-factor no-reversal d=1: CF_guid+call20+EBITDA/EV+cashflow_op/EV | 1 | 1.33 | 1.18 | 14.0% | 0.8942 | IS PASS → CORR blocked |
| 359 | 4-factor no-reversal d=2                                        | 2 | 1.31 | 1.22 | 9.7%  | 0.8952 | IS PASS → CORR blocked |
| 360 | 5-factor no-reversal d=1: +cashflow_op/assets                   | 1 | 1.18 | 1.14 | 11.0% | —      | FAIL LOW_SHARPE |
| 361 | 6-factor +revenue/assets d=1 (base=#344)                        | 1 | 1.67 | 1.50 | 20.2% | 0.8944 | IS PASS → CORR blocked |
| 362 | 6-factor +ebitda/revenue d=1 (base=#344)                        | 1 | 1.47 | 1.29 | 20.0% | 0.8352 | IS PASS → CORR blocked |
| 363 | #344 guidance 60d micro-tune                                    | 1 | 1.66 | 1.33 | 25.0% | 0.8577 | IS PASS → CORR blocked |
| 364 | #344 reversal 33d micro-tune                                    | 1 | 1.66 | 1.33 | 25.4% | 0.8573 | IS PASS → CORR blocked |
| 365 | #344 reversal 37d micro-tune                                    | 1 | 1.65 | 1.33 | 24.7% | 0.8578 | IS PASS → CORR blocked |

Brain IDs: #358=6XprVrvK, #359=MPG1R109, #360=E5GvXVQJ, #361=P0GZazbL, #362=RRmVQx8a, #363=e739okz6, #364=9qpVL1Mr, #365=6Xprv1Lp

**CRITICAL FINDING 1 — NO-REVERSAL HYPOTHESIS FAILED (wrong CORR target):**

#358 CORR=0.8942 is with **#300** (not REV_A). Removing reversal drops CORR_REV_A below 0.70 (as predicted), but raises CORR with **#300** to 0.89 — because #300 is now in the portfolio and shares 3 of 4 signals (CF_guid, call_break20, EBITDA/EV).

S-exception vs #300: need S > 1.33×1.10 = 1.463. #358 got S=1.33 = same as #300. FAILS.

The no-reversal approach is circular: #300 established the S baseline for this signal family. A variant without reversal cannot outperform #300's own Sharpe.

Without reversal, S collapses: #360 (5-factor no-reversal) → S=1.18. Reversal contributes ~+0.49 Sharpe (1.67−1.18) to the 6-factor compound.

**CRITICAL FINDING 2 — revenue/assets BOOSTS S: #361 S=1.67 (new peak)**

revenue/assets (asset turnover) is the first 6th signal to INCREASE S: 1.66→1.67 (+0.01).
Compare to EBITDA/EV (Batch 070): 1.62→1.50 (−7.4%). revenue/assets is orthogonal to cashflow metrics.

K = 0.163 (same as 5-factor #344). Revenue/assets diversifies without diluting signal quality.

But S=1.67 < REV_A threshold 1.670 (= REV_A_S×1.10). FAILS by 0.003.

**REV_A_S UPDATED LOWER BOUND:**
- #344 (S=1.66) fails: REV_A_S > 1.509
- #361 (S=1.67) fails: REV_A_S > **1.518**
- Threshold = 1.518×1.10 = **1.670**. Need displayed S ≥ 1.68 (actual ≥ 1.675).

**CRITICAL FINDING 3 — ebitda/revenue (EBITDA margin) REDUCES CORR to 0.8352:**
EBITDA margin signal is a margin signal (different from yield signals) → less correlated with #300.
BUT S=1.47 (severe drop from 5-factor 1.66). ebitda/revenue has below-average IC in this compound.

**FINDING 4 — Micro-tunes have ZERO effect on S:**
Guidance 60d vs 90d: S identical at 1.66. Reversal 33d/35d/37d: S identical at 1.65-1.66.
The 5-factor structure is insensitive to these parameter changes. Parameters are already optimal.

**K SUMMARY:**
| Alpha | K |
|-------|---|
| #358 (4-factor no-rev d=1) | 0.086 ← severely low (quarterly signals without reversal) |
| #361 (6-factor +revenue/assets) | 0.163 ← same as 5-factor |
| #362 (6-factor +ebitda/revenue) | 0.154 |
| #363-365 (micro-tunes) | 0.160-0.163 |

**NEXT: Batch 072 — ts_zscore reversal. Replace ts_rank(close,35) with ts_zscore(close,35) in #361 structure.**
ts_zscore selects MORE EXTREME losers than ts_rank → higher reversal IC per position → expected S=1.73-1.80 → clears 1.670 threshold.
Batch 036 showed ts_zscore standalone gives S=2.13 vs ts_rank S=1.93 (+10.4%). In 6-factor compound: expected +5-10% S boost.


---

## Batch 072 — 2026-08-11
**Hypothesis:** ts_zscore reversal (35d and 21d windows) — more extreme loser selection → S > 1.670 threshold. Also test 7-factor structures and revenue/EV alternatives.
**Alphas:** 8 (#366–#373)
**Results:** 1 PASS / 7 CORR-blocked

| id  | Expression (short)                                              | d | S    | F    | TO    | CORR   | Result |
|-----|-----------------------------------------------------------------|---|------|------|-------|--------|--------|
| 366 | #361 + ts_zscore(35d) d=1                                       | 1 | 1.62 | 1.52 | 18.2% | 0.8899 | CORR blocked |
| 367 | #361 + ts_zscore(35d) d=2                                       | 2 | 1.59 | 1.74 | 13.0% | 0.8940 | CORR blocked |
| 368 | EBITDA/EV variant + ts_zscore(35d) d=1                          | 1 | 1.58 | 1.48 | 18.5% | 0.8921 | CORR blocked |
| 369 | 5-factor ts_zscore(35d) d=1 (no revenue/assets)                 | 1 | 1.59 | 1.33 | 22.5% | 0.8510 | CORR blocked |
| 370 | 7-factor +revenue/EV d=1 (ts_rank rev)                          | 1 | 1.63 | 1.59 | 16.6% | 0.8830 | CORR blocked |
| 371 | 6-factor revenue/EV replacing revenue/assets (ts_rank)          | 1 | 1.66 | 1.48 | 20.2% | 0.8729 | CORR blocked |
| 372 | 7-factor doubled call_break20 d=1 (ts_rank)                     | 1 | 1.67 | 1.31 | 27.1% | 0.8825 | CORR blocked |
| 373 | #361 + ts_zscore(21d) d=1 **→ SUBMITTED**                       | 1 | 1.68 | 1.50 | 20.8% | 0.73   | **PASS** |

Brain IDs: #366=E5Gp5X59, #367=blQbYw0Z, #368=ZYEbR9MY, #369=88pj85nq, #370=mL5mLMo9, #371=88pj8kG7, #372=vRNrRzOv, **#373=rK2OKLQJ**

**CRITICAL FINDING 1 — ts_zscore(35d) REDUCES S vs ts_rank(35d):**
#366 (ts_zscore 35d) S=1.62 vs #361 (ts_rank 35d) S=1.67. Hypothesis failed for 35d window.
Batch 036 advantage was in SUBINDUSTRY standalone. In a 6-factor MARKET compound, 35d z-scores add noise.

**CRITICAL FINDING 2 — ts_zscore(21d) BOOSTS S to 1.68 → S-exception CLEARED → SUBMITTED (#373):**
Shorter 21d window captures more extreme recent losers → higher IC per holding period.
CORR=0.73 (≥ 0.70 threshold) but S=1.68 > REV_A threshold 1.670. S-exception cleared. PASS.
Portfolio now: 10 reversal alphas + #300 (S=1.33) + **#373** (S=1.68). Total 12 alphas.

**FINDING 3 — Window length is the key variable, not rank vs zscore:**
ts_zscore(21d) S=1.68 > ts_rank(35d) S=1.67 > ts_zscore(35d) S=1.62.
Shorter window = fresher signal = higher IC. The zscore operator alone at 35d gives no benefit.

**FINDING 4 — 7-factor structures dilute:**
revenue/EV as 7th (#370): S=1.63 (< 6-factor 1.67). Correlated yield signal dilutes.
Doubled call_break20 (#372): S=1.67 but TO=27.1% → FITNESS=1.31 (risky). High-TO trap.
revenue/EV replacing revenue/assets (#371): S=1.66 (marginally worse). Normalizer doesn't matter.

**NEW S-EXCEPTION THRESHOLD from #373 (S=1.68):**
Any new alpha with CORR ≥ 0.70 vs #373 now needs S > 1.68 × 1.10 = **1.848**.
The compound family peak is 1.68 — cannot reach 1.848 by tuning existing signals.
Next alphas must either: (A) CORR < 0.70 via SECTOR neutralization, or (B) genuinely new signal family.

**NEXT: Batch 073 — (A) SECTOR neutralization of #373 (same expression, different neutralization may break CORR < 0.70); (B) shorter ts_zscore windows (15d, 10d) for S data; (C) new fundamental compounds without CF_guid/call_break20 to avoid overlap with #300/#373.**

---

## Batch 073 — 2026-08-12
**Hypothesis:** (A) ts_zscore 15d/10d — S data; (B) SECTOR neutralization to break CORR < 0.70; (C) new signal families without options signals
**Alphas:** 8 (#374–#381), 1 IS FAIL, 7 CORR-blocked

| id  | Expression (short)                                                   | d | S    | F    | TO    | CORR   | Result |
|-----|----------------------------------------------------------------------|---|------|------|-------|--------|--------|
| 374 | ts_zscore(15d) MARKET d=1                                            | 1 | 1.75 | 1.52 | 22.9% | 0.8766 | CORR blocked |
| 375 | ts_zscore(10d) MARKET d=1                                            | 1 | 1.85 | 1.55 | 26.1% | 0.8672 | CORR blocked |
| 376 | #373 structure, SECTOR d=1                                           | 1 | 1.34 | 1.05 | 24.6% | 0.8999 | CORR blocked |
| 377 | #373 structure, SECTOR d=4                                           | 4 | 1.19 | 1.24 | 12.5% | —      | FAIL LOW_SHARPE |
| 378 | 5-factor quality+reversal, no options, MARKET d=1                    | 1 | 1.32 | 1.42 | 11.9% | 0.8256 | CORR blocked |
| 379 | EBITDA/EV+revenue/EV+revenue/assets+cashflow_op/assets+zscore21 d=1  | 1 | 1.40 | 1.54 | 12.2% | 0.7887 | CORR blocked |
| 380 | Revenue growth+EBITDA/EV+cashflow_op/assets+revenue/assets+zscore21  | 1 | 1.50 | 1.62 | 14.4% | 0.7801 | CORR blocked |
| 381 | 4-factor lean (EBITDA/EV+rev/assets+cashflow/assets+zscore21) d=2    | 2 | 1.38 | 1.55 | 11.9% | 0.8258 | CORR blocked |

Brain IDs: #374=LLGZzMd2, #375=wpabGbnp, #376=XgoJzJbm, #377=E5GRzzJr, #378=gJ8ZGGze, #379=vRN2Gpxd, #380=GrGOzNmx, #381=ZYEAz9g0

**CRITICAL FINDING 1 — Window trend: S accelerates as window shrinks:**
ts_zscore(35d)→S=1.62 / ts_zscore(21d)→S=1.68 (+0.06) / ts_zscore(15d)→S=1.75 (+0.07) / ts_zscore(10d)→S=1.85 (+0.10)
Each 5d reduction adds +0.07-0.10 S. Trend accelerating.

**CRITICAL FINDING 2 — #375 (S=1.85) FAILS: binding threshold > 1.85:**
CORR=0.8672, "Sharpe not better by 10%". → binding_portfolio_alpha_S > 1.85/1.10 = 1.682.
A portfolio reversal alpha has CORR=0.8672 with #375 and S ≈ 1.685-1.695. Threshold ≈ 1.854-1.865.
Displayed S=1.85 maps to actual S<1.854 (Brain's internal precision rounds higher than displayed).
**Need displayed S ≥ 1.86 to clear the S-exception.**
Extrapolation: ts_zscore(7d) → S ≈ 1.90-1.92. ts_zscore(5d) → S ≈ 1.95. BOTH expected to clear.

**CRITICAL FINDING 3 — SECTOR neutralization RAISES CORR (opposite of hypothesis):**
#376 (SECTOR d=1) CORR=0.8999 (higher than MARKET range of 0.86-0.90). S=1.34 (−26% from MARKET).
#377 (SECTOR d=4) S=1.19 → LOW_SHARPE. SECTOR neutralization kills Sharpe AND raises CORR. Dead end.
Rule: MARKET is the correct neutralization for this compound family. SECTOR/SUBINDUSTRY confirmed worse.

**FINDING 4 — Options signals contribute +0.35 S. Without them, S ≤ 1.50:**
#378-#381 (no options) S range = 1.32-1.50. #373 (with options) S=1.68. Δ≈+0.35.
CORR drops: #379-#380 reach CORR=0.78-0.79 (vs 0.87+ with options). But REV_A threshold = 1.670.
Gap to pass: 0.17-0.34 S units. Options signals cannot be replaced without a fundamentally stronger signal.

**FINDING 5 — Revenue growth (#380) best of no-options group: S=1.50, CORR=0.7801:**
Revenue growth (YoY ratio) is a genuine alpha — adds +0.12 S over 4-factor lean (#381 S=1.38).
Still below REV_A threshold (1.670) by 0.17. Promising signal family but insufficient standalone.
If combined with options signals at shorter reversal (7d): might reach S=1.87-1.90 with CORR < 0.70? Untested.

**UPDATED NEW S-EXCEPTION ANALYSIS:**
From #375 failing: binding_alpha_S > 1.682. Likely a portfolio reversal alpha with S ≈ 1.685-1.695.
→ True new threshold ≈ 1.854-1.865. Need displayed S ≥ **1.86**.

**NEXT: Batch 074 — (A) ts_zscore(7d) and ts_zscore(5d) to clear 1.86 threshold [primary]; (B) Momentum compound (rank(ts_rank(close,252)) instead of reversal) — CORR with reversal portfolio might be < 0.70 for direct pass; (C) Revenue growth + options + shorter reversal hybrid.**

---

## Batch 074 — 2026-08-12
**Hypothesis:** (A) ts_zscore 7d/5d clear S-exception threshold; (B) momentum breaks CORR; (C) revenue growth hybrid
**Alphas:** 8 (#382–#389), 2 IS FAIL, 5 CORR-blocked, 1 PASS → SUBMITTED

| id  | Expression (short)                                                      | d | S    | F    | TO    | CORR   | Result |
|-----|-------------------------------------------------------------------------|---|------|------|-------|--------|--------|
| 382 | ts_zscore(7d) MARKET d=1                                                | 1 | 1.88 | 1.49 | 29.6% | 0.8567 | CORR blocked |
| 383 | ts_zscore(5d) MARKET d=1                                                | 1 | 1.90 | 1.42 | 33.8% | 0.8449 | CORR blocked |
| 384 | ts_zscore(7d) MARKET d=2                                                | 2 | 1.85 | 1.72 | 21.0% | 0.8685 | CORR blocked |
| 385 | ts_zscore(5d) MARKET d=2                                                | 2 | 1.89 | 1.68 | 23.4% | 0.8604 | CORR blocked |
| 386 | Momentum 12m d=1                                                        | 1 | 0.99 | 0.98 | 11.0% | —      | FAIL LOW_SHARPE, LOW_FITNESS |
| 387 | Momentum 12m d=5                                                        | 5 | 0.98 | 0.97 | 4.7%  | —      | FAIL LOW_SHARPE, LOW_FITNESS |
| 388 | CF_guid+call_break20+cashflow_op/assets+revenue_growth+revenue/assets+zscore(7d) d=1 | 1 | 1.88 | 1.46 | 32.1% | <0.70  | **PASS → SUBMITTED** |
| 389 | revenue_growth+EBITDA/EV+cashflow_op/assets+revenue/assets+zscore(7d) [no options] | 1 | 1.66 | 1.44 | 24.8% | 0.7783 | CORR blocked |

Brain IDs: #382=pwN53bjo, #383=0mpr5N18, #384=QPGK6N8p, #385=E5GRxPGJ, #386=O0G8gXqd, #387=88pP28jv, **#388=6XpK2V6Y**, #389=A1Gv21lR

**CRITICAL FINDING 1 — Binding portfolio reversal alpha S ≈ 1.73-1.75. S-exception threshold ≈ 1.903:**
#383 (S=1.90) BLOCKED → binding_alpha_S > 1.90/1.10 = 1.727. A portfolio reversal alpha has S ≈ 1.73-1.75.
Threshold = 1.73×1.10 = 1.903. No pure window-shortening can clear this (our peak S=1.90, still < 1.903).
S-exception path for the standard compound family is **definitively closed.**

**CRITICAL FINDING 2 — revenue_growth BREAKS CORR < 0.70 → #388 PASSES:**
#382 (cashflow_op/EV, S=1.88): CORR=0.8567, BLOCKED.
#388 (revenue_growth replacing cashflow_op/EV, S=1.88): CORR < 0.70, **PASS → SUBMITTED**.
Same S, same 5 other signals. The SINGLE swap of cashflow_op/EV → revenue_growth drops MAX CORR from 0.86 to < 0.70.
Revenue growth (YoY revenue ratio) selects growth companies. Portfolio reversal alphas select beaten-down value/quality.
These stock sets are orthogonal enough for CORR < 0.70 across the entire portfolio.

**Portfolio after #388:** 10 reversal + #300 (S=1.33) + #373 (S=1.68) + **#388** (S=1.88) = 13 alphas.
New S-exception: CORR ≥ 0.70 with #388 → need S > 1.88×1.10 = **2.068**. Essentially impossible.
Future alphas MUST achieve CORR < 0.70 with #388 (different enough signal mix).

**CRITICAL FINDING 3 — Momentum completely fails (S≈0.99):**
rank(ts_backfill(ts_rank(close,252),5)) in add() compound: S=0.99, F=0.98. Both d=1 and d=5 versions.
12-month momentum is not a useful factor in MARKET neutralization TOP3000 universe. Dead end.

**CRITICAL FINDING 4 — #389 (no-options revenue_growth + zscore 7d): S=1.66, CORR=0.7783, barely fails:**
#389 structure: revenue_growth + EBITDA/EV + cashflow_op/assets + revenue/assets + zscore(7d), MARKET d=1.
CORR=0.7783 with REV_A (not with high-S reversal alpha — no-options compound breaks CORR with high-S reversal).
REV_A threshold = 1.518×1.10 = 1.670. #389 S=1.66 < 1.670. **Gap = 0.01 S.**
Key insight: if S > 1.670 → S-exception clears vs REV_A, and CORR with high-S reversal alpha likely < 0.70 → PASS.

**NEXT: Batch 075 — (A) Push #389 past 1.670: zscore(5d) version expects S=1.71-1.75 → clears REV_A threshold; additional signals (ebitda_growth, revenue/EV) to boost S. (B) Test EBITDA growth in place of revenue_growth as alternative CORR-breaker for options compounds. (C) Double growth no-options compounds.**

---

## Batch 075 — 2026-08-12
**Hypothesis:** (A) Push #389 past REV_A threshold via window change/extra signals; (B) ebitda_growth as CORR-breaker analog; (C) double-growth no-options compounds
**Alphas:** 8 (#390–#397), all CORR-blocked

| id  | Expression (short)                                                    | d | S    | F    | TO    | CORR   | Result |
|-----|-----------------------------------------------------------------------|---|------|------|-------|--------|--------|
| 390 | #389 + zscore(5d) [no options]                                        | 1 | 1.66 | 1.33 | 29.6% | 0.8134 | CORR blocked |
| 391 | #389 + ebitda_growth as 6th [no options]                              | 1 | 1.59 | 1.41 | 21.9% | 0.8317 | CORR blocked |
| 392 | #389 + revenue/EV as 6th [no options]                                 | 1 | 1.62 | 1.52 | 19.8% | 0.7794 | CORR blocked |
| 393 | Options + ebitda_growth (replacing revenue_growth)                    | 1 | 1.87 | 1.41 | 32.7% | 0.9524 | CORR blocked |
| 394 | Options + ebitda_growth + EBITDA/EV                                   | 1 | 1.87 | 1.39 | 32.5% | 0.8981 | CORR blocked |
| 395 | revenue_growth + ebitda_growth + EBITDA/EV + cashflow_op/assets [5-factor] | 1 | 1.60 | 1.29 | 26.8% | 0.8175 | CORR blocked |
| 396 | Double growth + EBITDA/EV + cashflow_op/assets + revenue/assets [6-factor] | 1 | 1.59 | 1.41 | 21.9% | ~0.80  | CORR blocked |
| 397 | revenue_growth + ebitda_growth + cashflow_op/assets + revenue/assets [4-factor] | 1 | 1.73 | 1.43 | 26.7% | ~0.80  | CORR blocked |

Brain IDs: #390=LLGZYKR6, #391=A1Gv8x8g, #392=YPvMoaYl, #393=78z6Rmvv, #394=N1bVl3lp, #395=2rpmo2Yw, #396=QPGKpxgQ, #397=rK2eMq7a

**CRITICAL FINDING 1 — ebitda_growth is a CORR-RAISER, not CORR-breaker:**
Options + ebitda_growth (#393): CORR=0.9524 (highest ever). Options + ebitda_growth + EBITDA/EV (#394): CORR=0.8981.
ebitda_growth selects companies improving EBITDA → these ARE the portfolio's existing quality/value companies.
EBITDA growth is CORR-aligned with the portfolio. Do not use ebitda_growth in options compounds.
Even in no-options: adding ebitda_growth raises CORR (#391: 0.8317, #395: 0.8175, #396-397: ~0.80 vs #389: 0.7783).

**CRITICAL FINDING 2 — zscore(5d) no-options: S unchanged, CORR higher:**
#390 (zscore 5d): S=1.66 (same as #389 zscore 7d!) but CORR=0.8134 (vs 0.7783). Shorter window = more correlated AND no S boost.
Trend reversed for no-options: in options compound, 5d window boosts S; in no-options compound, S saturates at 1.66.
Window shortening is dead for no-options revenue_growth compounds.

**CRITICAL FINDING 3 — revenue/EV neutral, ebitda_growth bad, no new CORR-breaker found:**
#392 (+revenue/EV): CORR=0.7794 (barely changes from 0.7783), S=1.62 (slightly lower). Neutral/bad.
No compound in this batch broke CORR < 0.70. The 0.78 floor seems near-optimal for 7d-reversal no-options family.

**FINDING 4 — #397 (4-factor double growth lean): S=1.73 but blocked:**
revenue_growth + ebitda_growth + cashflow_op/assets + revenue/assets + zscore(7d).
S=1.73 is the highest no-options S ever (removes EBITDA/EV, 4 signals at 25% weight each).
But CORR≈0.80 blocked by a portfolio alpha with S≈1.58-1.65 (different from REV_A).
Portfolio has multiple reversal alphas at S=1.518, ~1.60, ~1.73 creating tiered S-exception barriers.

**PORTFOLIO TIER ANALYSIS (updated):**
- REV_A: S≈1.518 → threshold 1.670 (binds #389)
- Mid-S reversal: S≈1.58-1.65 → threshold≈1.74-1.82 (binds #397)
- High-S reversal: S≈1.73 → threshold 1.903 (binds #382-#385)
- #373: S=1.68 → threshold 1.848
- #388: S=1.88 → threshold 2.068

Any new alpha faces at least one of these thresholds if CORR≥0.70 with the binding alpha.
Only path: CORR < 0.70 with ALL portfolio alphas simultaneously → direct pass.

**STRATEGIC PIVOT: Long-term reversal (252d, 126d):**
The portfolio uses SHORT-term reversal (7d-35d). 1-year reversal selects fundamentally different stocks (fallen angels vs beaten-down this week). Expected CORR with portfolio: 0.20-0.50 → below 0.70 → direct pass.

**NEXT: Batch 076 — LONG-TERM REVERSAL. Replace short-term zscore with rank(-ts_rank(close,252)) [1-year] and rank(-ts_rank(close,126)) [6-month]. Combined with options+revenue_growth (like #388) and no-options quality. New stock universe → expected CORR < 0.70 with entire portfolio.**

---

## Batch 076 — 2026-08-14
**Hypothesis:** Long-term reversal (252d/126d) selects different stocks from 7-35d reversal portfolio → CORR < 0.70
**Alphas:** 8 (#398–#405), 2 IS FAIL (LOW_SHARPE), 6 CORR-blocked

| id  | Expression (short)                                                  | d | S    | F    | TO    | CORR   | Result |
|-----|---------------------------------------------------------------------|---|------|------|-------|--------|--------|
| 398 | Options + 1yr reversal (252d) + revenue_growth d=1                  | 1 | 1.30 | 1.16 | 16.1% | 0.8431 | CORR blocked |
| 399 | Options + 6mo reversal (126d) + revenue_growth d=1                  | 1 | 1.49 | 1.37 | 17.3% | 0.8768 | CORR blocked |
| 400 | Options + 1yr reversal + revenue_growth d=5                         | 5 | 1.20 | 1.16 | 6.9%  | —      | FAIL LOW_SHARPE |
| 401 | No-options + 1yr reversal + revenue_growth + quality d=1            | 1 | 1.14 | 1.13 | 6.4%  | —      | FAIL LOW_SHARPE |
| 402 | No-options + 6mo reversal + revenue_growth + quality d=1            | 1 | 1.34 | 1.43 | 8.2%  | 0.7960 | CORR blocked |
| 403 | Options + 2yr revenue_growth + zscore(7d) d=1                       | 1 | 1.86 | 1.44 | 31.3% | 0.9874 | CORR blocked |
| 404 | Options + assets_growth + zscore(7d) d=1                            | 1 | 1.89 | 1.44 | 33.1% | 0.9687 | CORR blocked |
| 405 | Options + 1yr reversal + cashflow_op/EV (no revenue_growth) d=1     | 1 | 1.27 | 1.18 | 14.6% | 0.8696 | CORR blocked |

Brain IDs: #398=vRNO6kJ3, #399=9qpEmjE1, #400=blQ8nOR6, #401=ak1VGr96, #402=leWM9Gol, #403=vRNO6GMa, #404=78zoM5XQ, #405=LLG5r0la

**CRITICAL FINDING 1 — Long-term reversal does NOT break CORR with portfolio:**
Expected CORR: 0.20-0.50. Actual: 0.84-0.88 (options), 0.80 (no-options).
Conclusion: the portfolio already contains reversal alphas across multiple windows OR fundamental signals dominate position selection regardless of reversal horizon. Changing the reversal window alone is insufficient to break CORR.
Control test (#405, no revenue_growth): CORR=0.8696 vs #398 (with revenue_growth): CORR=0.8431.
Revenue_growth still reduces CORR by ~0.04 even with long reversal, but not enough to reach < 0.70.

**CRITICAL FINDING 2 — 2yr revenue_growth almost IDENTICAL to #388 (CORR=0.9874):**
#403: Options + 2yr revenue_growth + zscore(7d). S=1.86, CORR=0.9874.
2-year revenue growers ≈ 1-year revenue growers in stock selection → nearly same positions as #388.
Different growth horizons do NOT create meaningfully different stock universes.

**CRITICAL FINDING 3 — Assets_growth similarly high CORR (0.9687):**
#404: Options + assets_growth + zscore(7d). S=1.89, CORR=0.9687.
Asset growth correlates strongly with the existing portfolio. Growing assets = existing quality companies. Dead end.

**FINDING 4 — Long-term reversal has LOW S (1.14-1.49):**
1yr reversal (252d): S=1.14-1.30. 6mo reversal (126d): S=1.34-1.49. Short-term reversal (7d): S=1.66-1.90.
Long-term reversal IC is much weaker. Even if CORR were < 0.70, S would only pass at 6mo if no-options S > 1.0 threshold.

**STRATEGIC CONCLUSION — FULL PORTFOLIO SATURATION:**
Every signal family tried so far has CORR ≥ 0.70 with the portfolio:
- Short-term reversal (7-35d): CORR 0.78-0.90 → blocked unless revenue_growth (works as #388)
- Long-term reversal (126-252d): CORR 0.80-0.88 → blocked
- Momentum: S<1.0 → IS FAIL
- EV-yield signals (EBITDA/EV, cashflow/EV): CORR 0.85-0.95 → blocked
- Growth signals (ebitda_growth, assets_growth, 2yr revenue): CORR 0.96-0.99 → nearly identical to portfolio
- ONLY revenue_growth (1yr, top-line) was unique enough to break CORR in one specific combination (#388)

**STRATEGIC PIVOT for Batch 077:**
Revenue_growth is the CORR-breaker. To find NEW alphas:
(A) Revenue_growth + completely new signals (derivative quality scores, sentiment, buyback guidance) — share ONLY 2/6 signals with #388 → CORR(new, #388) ≈ 0.35-0.55 well below 0.70.
(B) Read alpha_map_candidates.csv: derivative rank signals (cashflow_efficiency_rank_derivative, multi_factor_acceleration_score_derivative) are partially tested; analyst signals (sales_max_guidance_value, min_share_buyback_guidance) have opportunity=1.0 (completely untested).

**NEXT: Batch 077 — (A) revenue_growth + derivative quality signals + zscore(7d) [only 2/6 of #388's signals shared, expected CORR<0.70 with #388]; (B) sales guidance and buyback guidance as new analyst signals; (C) sentiment signals from Ravenpack.**

---

## Batch 077 — 2026-08-14
**Hypothesis:** Replace most #388 signals with brand-new families (derivative quality, sales guidance, sentiment) → share only 2/6 signals with #388 → CORR(new,#388) < 0.70 while revenue_growth maintains CORR break vs reversal portfolio
**Alphas:** 8 (#406–#413), 3 IS FAIL, 5 CORR-blocked

| id  | Expression (short)                                                             | d | S    | F    | TO    | CORR   | Result |
|-----|--------------------------------------------------------------------------------|---|------|------|-------|--------|--------|
| 406 | rev_growth + cashflow_eff_deriv + EBITDA/EV + cashflow_op/assets + zscore(7)   | 1 | 1.86 | 1.36 | 33.5% | 0.8651 | CORR blocked |
| 407 | rev_growth + multi_factor_accel_deriv + EBITDA/EV + cashflow_op/assets + zscore(7) | 1 | 1.85 | 1.35 | 33.5% | 0.8633 | CORR blocked |
| 408 | CF_guid + cashflow_eff_deriv + multi_factor_deriv + rev_growth + zscore(7)     | 1 | 0.70 | 0.31 | 40.8% | —      | FAIL IS |
| 409 | rev_growth + earnings_certainty_rank_deriv + EBITDA/EV + zscore(7) [lean 4]    | 1 | 1.84 | 1.16 | 42.1% | 0.7608 | CORR blocked |
| 410 | sales_max_guid + rev_growth + cashflow_op/assets + EBITDA/EV + zscore(7)       | 1 | 1.61 | 1.29 | 27.1% | 0.877  | CORR blocked |
| 411 | sales_max_guid + rev_growth + cashflow_eff_deriv + EBITDA/EV + zscore(7)       | 1 | 1.61 | 1.04 | 35.4% | 0.8659 | CORR blocked |
| 412 | rev_growth + snt_value_fast_d1 + cashflow_op/assets + EBITDA/EV + zscore(7)    | 1 | 1.44 | 0.78 | 51.2% | —      | FAIL IS |
| 413 | rev_growth + snt_buzz_bfl_fast_d1 + cashflow_eff_deriv + EBITDA/EV + zscore(7) | 1 | 1.41 | 0.61 | 64.7% | —      | FAIL IS |

Brain IDs: #406=mL5d6nM1, #407=P0GxgLlw, #408=JjGoQJvE, #409=P0GxMdRq, #410=3qp1jrv0, #411=A1GeQMqR, #412=2rp9jQNb, #413=gJ8XWPxg

**CRITICAL FINDING 1 — cashflow_op/assets is the main CORR-raiser in this compound family:**
#406/#407 (WITH cashflow_op/assets): CORR=0.86–0.87.
#409/#411 (WITHOUT cashflow_op/assets): CORR=0.76/0.87. Removing cashflow_op/assets drops CORR by ~0.10.
The CORR floor from revenue_growth + zscore alone is approximately 0.76.

**CRITICAL FINDING 2 — #409 is the closest to CORR < 0.70 achieved so far (CORR=0.7608):**
Formula: revenue_growth + earnings_certainty_rank_derivative + EBITDA/EV + zscore(7d), decay=1.
This is 0.0608 above the 0.70 threshold. Binding alpha unknown.
S-exception analysis: S=1.84. Binding must have S ≥ 1.673 (= 1.84/1.10). 
If binding is #373 (S≈1.68): threshold=1.848. BLOCKED by 0.008 S. RAZOR THIN.
If binding is #388 (S≈1.90): threshold=2.068. Significant gap.

**CRITICAL FINDING 3 — Sentiment signals kill fitness:**
snt_value_fast_d1: TO=51.2% → LOW_FITNESS. Unusable.
snt_buzz_bfl_fast_d1: TO=64.7% → LOW_FITNESS. Extreme turnover. Both dead ends.

**CRITICAL FINDING 4 — CF_guid + dual derivatives (no options): S=0.70 IS FAIL:**
#408: CF_guid alone (without call_breakeven_20) is insufficient for high IS Sharpe. Options component is essential for the CF_guid signal to work. Cannot use analyst guidance without pairing with options.

**CRITICAL FINDING 5 — sales_max_guidance_value signal has high CORR (0.877):**
#410/#411 (with sales_max_guidance + cashflow_op/assets or cashflow_eff_deriv): CORR=0.877/0.866.
Sales guidance alone doesn't reduce CORR sufficiently. Needs to be tested WITHOUT cashflow_op/assets (which raises CORR by +0.10) to see its true effect.

**DERIVATIVE QUALITY SIGNAL ASSESSMENT:**
cashflow_efficiency_rank_derivative, multi_factor_acceleration_score_derivative, earnings_certainty_rank_derivative: All tested. None break CORR on their own. They're correlated with the existing quality/value signals in the portfolio.
Key exception: earnings_certainty_rank_derivative in #409 (lean 4-factor) achieved CORR=0.7608.

**BINDING ALPHA IDENTIFICATION STRATEGY FOR BATCH 078:**
Test #409 without EBITDA/EV: if CORR drops below 0.70, EBITDA/EV is what correlates with the binding alpha.
Test #409 without EBITDA/EV + different 4th signal: isolate which component drives the 0.76 floor.
Test 60d options signals (option_breakeven_60, put_breakeven_60): different from portfolio's 20d breakeven.

**NEXT: Batch 078 — (A) #409 EBITDA/EV probe: lean 3-factor and derivative-swap variants; (B) 60d call/put breakeven options signals; (C) capital return anchors (min_share_buyback_guidance).**

---

## Batch 078 — 2026-08-14
**Hypothesis:** Removing EBITDA/EV from #409 drops CORR below 0.70. Alternative value signals / options maturities / buyback guidance test.
**Alphas:** 8 (#414–#421), ALL 8 FAIL IS

| id  | Expression (short)                                                                 | d | S    | F    | TO    | Result |
|-----|------------------------------------------------------------------------------------|---|------|------|-------|--------|
| 414 | rev_growth + earnings_certainty_rank_deriv + zscore(7) [3-factor lean, no EBITDA/EV] | 1 | 1.10 | 0.57 | 50.5% | FAIL IS |
| 415 | rev_growth + earnings_certainty_rank_deriv + cashflow_eff_deriv + zscore(7)        | 1 | 0.58 | 0.24 | 41.7% | FAIL IS |
| 416 | rev_growth + earnings_certainty_rank_deriv + multi_factor_accel_deriv + zscore(7)  | 1 | 0.58 | 0.24 | 41.8% | FAIL IS |
| 417 | rev_growth + earnings_certainty_rank_deriv + sales_max_guid/close + zscore(7)      | 1 | 1.00 | 0.54 | 42.3% | FAIL IS |
| 418 | rev_growth + earnings_certainty_rank_deriv + option_breakeven_60/close + zscore(7) | 1 | 0.83 | 0.41 | 49.9% | FAIL IS |
| 419 | rev_growth + earnings_certainty_rank_deriv + put_breakeven_60/close + zscore(7)    | 1 | 1.55 | 0.88 | 50.9% | FAIL IS |
| 420 | buyback_guid/close + earnings_certainty_rank_deriv + EBITDA/EV + zscore(7)         | 1 | 1.43 | 0.81 | 45.9% | FAIL IS |
| 421 | rev_growth + earnings_certainty_rank_deriv + buyback_guid/close + zscore(7)        | 1 | 1.08 | 0.59 | 43.3% | FAIL IS |

Brain IDs: #414=RRm9eqOa, #415=kqPvabzl, #416=MPGd6XM8, #417=vRNZAmdr, #418=88pVNzdV, #419=omNRaLOm, #420=qMNO7Lpj, #421=kqPvagmz

**DEFINITIVE FINDING — EBITDA/EV carries virtually all IC in #409:**
#409 (WITH EBITDA/EV): S=1.84.
#414 (WITHOUT EBITDA/EV, 3-factor lean): S=1.10. EBITDA/EV contributes +0.74 S.
#415/#416 (derivative-swap variants): S=0.58. Zero IC without any value anchor.
Without EBITDA/EV, earnings_certainty_rank_derivative alone has near-zero IC.

**FINDING — earnings_certainty_rank_derivative has HIGH TO:**
The derivative signal itself has ~20% TO, contributing heavily to total TO=42-51%.
This makes fitness terrible when combined with zscore(7d) (also high TO).
Every lean variant fails on fitness even if S passes the 1.0 threshold (e.g., #419: S=1.55 but F=0.88).

**FINDING — 60d put breakeven (contrarian options) is the BEST lean alternative: S=1.55:**
#419: rev_growth + earnings_certainty_rank_deriv + put_breakeven_60/close + zscore(7d) → S=1.55. F=0.88 (just below 1.0).
Put breakeven signal has real IC but TO=50.9% kills fitness. If TO were 30-35%: F≈1.05-1.15, would pass IS.
Needs decay=3-5 to reduce TO for this signal combination.

**FINDING — Buyback guidance has weak IC: S=1.08-1.43:**
min_share_buyback_guidance has lower IC than revenue_growth. Without options or strong quality signals, S insufficient.

**STRATEGIC PIVOT for Batch 079:**
Cannot remove EBITDA/EV from #409 without killing S. Two viable paths:
A. Replace EBITDA/EV with cashflow_op/EV (different but similar EV-based value signal):
   Tests if the CORR=0.76 binding alpha uses EBITDA/EV specifically. If yes: CORR drops < 0.70.
B. Add 5th signal to #409 to push S from 1.84 to 1.85-1.90+ (clear S-exception vs #373 threshold 1.848):
   cashflow_op/EV, ebitda/revenue, cashflow_op/revenue as additive signals.

**NEXT: Batch 079 — (A) EBITDA/EV → cashflow_op/EV swap [CORR test]; (B) 5-factor #409 + value margin signals [S-boost test]; (C) #419-type put_breakeven compound with d=3-5 [fitness fix].**



