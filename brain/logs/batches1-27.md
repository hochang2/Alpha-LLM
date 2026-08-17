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

## Batch 002 — 2026-07-20
**Hypothesis:** HL deviation family — decay/window/neutralization parameter sweep + VWAP deviation variant  
**Alphas:** 8 submitted (#1–#8)  
**Results:** 1 PASS / 7 FAIL  
**Failures:** SELF_CORR x6 (0.956–0.997), LOW_FITNESS x1  
**Key finding:** All HL/VWAP deviation variants correlate ≥0.95 with le36RxeO (the PASS alpha). Same signal family → parameter tuning cannot escape SELF_CORR. Must move to structurally different signal domain.  
**Submitted to portfolio:** le36RxeO (rank((close-vwap)/vwap) × rank(volume/adv20), decay=10, SUBINDUSTRY)  
**Next:** Parkinson vol (corr≈0.01 with le36RxeO) + Analyst Guidance (alphaCount=0, completely untested)

---

## Batch 003 — 2026-07-21
**Hypothesis:** Orthogonal signal exploration — Parkinson realized vol + Analyst Guidance fields + 21d reversal × volume  
**Alphas:** 5 submitted (#9–#13)  
**Results:** 0 PASS / 5 FAIL  
**Failures:** LOW_SHARPE/LOW_FITNESS (all) — sharpes: -0.12, 0.30, -0.23, -0.24, 1.09  
**Key finding:**  
  1. Parkinson vol direction wrong (long high-vol → negative Sharpe → low-vol anomaly instead)  
  2. Analyst Guidance (min_eps, min_ocf) negative Sharpe → direction inverted  
  3. 21d reversal × volume (#13, sharpe=1.09, TO=21.3%) is the most promising — Sharpe 0.16 below LOW_SHARPE limit  
**Next:** Invert Parkinson, invert Guidance direction, strengthen #13 with ts_mean(returns) / 63d window / MARKET neutralization

---

## Batch 004 — 2026-07-21
**Hypothesis:** #13 parameter variants (returns/63d/MARKET) + Parkinson inverted + Guidance inverted + return-vol correlation  
**Alphas:** 6 submitted (#14–#19)  
**Results:** 0 PASS / 6 FAIL  
**Failures:** LOW_SHARPE + LOW_FITNESS (all) — sharpes: 0.90, 0.91, 0.80, 0.16, 0.23, 0.41  
**Key finding:**  
  1. #13 (sharpe=1.09, decay=10, ts_delta) was already the BEST version of this family — returns/63d/MARKET all worse  
  2. Parkinson vol (both directions) has no predictive power in Brain TOP3000  
  3. All signals used decay=10 → TO=18-22% → fitness structurally too low  
  4. **Root cause identified from insights_data.md archive**: sweet spot is decay=2-3 (TO=40-65%), and 4-factor formula (price×vol×BAR×OC) is the proven structure (S=2.53+, F=1.3+)  
**Next:** Rebuild with 4-factor structure (ts_rank/ts_zscore × vol × BAR × OC), decay=2-3

---

## Batch 005 — 2026-07-22
**Hypothesis:** 4-factor structure (I+OC / H+OC) from insights_data.md: ts_rank×vol×BAR×OC, decay=2-3  
**Alphas:** 5 (#20–#24); all failed: unit type error — `(high-low+0.001)` mixes CSPrice:1 + Unit[]  
**Results:** 0 submitted / 5 FAIL (ALL: Incompatible unit error — not evaluated)  
**Key finding:** Brain FastExpr strict unit system: cannot add dimensionless constant to price-unit expression. Remove `+0.001` guard.  
**Next:** Re-run with `(high-low)` without constant

---

## Batch 005 (retry) — 2026-07-22
**Hypothesis:** Same 4-factor structure with unit fix (`(high-low)` without constant)  
**Alphas:** 5 (#20–#24)  
**Results:** 0 PASS / 5 FAIL  
**Failures:** ALL negative Sharpe (-1.63 to -1.85) + HIGH_TURNOVER (69-129%)  
**Key finding:** BAR=(2*close-high-low)/(high-low) and OC=(close-open)/open are REVERSAL signals — long high-BAR/OC stocks → Sharpe -1.7. Need to negate.  
**Next:** Test negated product + isolate individual factor directions

---

## Batch 006 — 2026-07-22
**Hypothesis:** Direction correction: negate full 4-factor + factor isolation tests  
**Alphas:** 5 (#25–#29)  
**Results:** 0 PASS / 5 FAIL  
**Key findings:**  
  1. #25 (negated 4-factor, decay=2): **Sharpe=+1.27, TO=91.8%** — direction confirmed, HIGH_TURNOVER + LOW_FITNESS  
  2. BAR×vol (#26): Sharpe=-1.32 → BAR is REVERSAL (close near HIGH = bad next day)  
  3. OC×vol (#27): Sharpe=-1.40 → OC is REVERSAL (positive intraday = bad next day)  
  4. OC removal (#32 direction): Sharpe jumps to 1.89 (3-factor without OC)  
**Next:** Reduce TO of #25 structure; test 3-factor without OC

---

## Batch 007 — 2026-07-22
**Hypothesis:** Reduce TO of #25 (Sharpe=1.27, TO=91.8%) — decay sweep + smoothing variants  
**Alphas:** 5 (#30–#34)  
**Results:** 0 PASS / 5 FAIL  
**Key finding:** 3-factor (no OC) at decay=2 gives Sharpe=1.89! OC removal: TO UP (109.3%) but Sharpe UP (1.89). All variants: LOW_FITNESS. Smoothing (5-day avg) kills Sharpe (1.01). ts_zscore → Sharpe=0.06 (dead signal).  
**Next:** 3-factor decay sweep to find TO-Sharpe sweet spot

---

## Batch 008 — 2026-07-22
**Hypothesis:** 3-factor (ts_rank×vol×bearish-BAR) decay sweep: decay=4,6,10  
**Alphas:** 5 (#35–#39)  
**Results:** 0 PASS / 5 FAIL  
**Key findings:**  
  1. Sharpe holds well across decay: 1.89→1.86→1.80→1.70 (decay 2→4→6→10)  
  2. TO drops: 109→85→72→57% — fitness stuck at 0.65-0.69 (Sharpe and TO decline together)  
  3. fitness/Sharpe ratio ~0.40 (structurally low for ts_rank×BAR family vs 0.50+ needed)  
  4. **Fitness ceiling ≈ 0.69** regardless of decay — ts_rank×BAR family cannot reach fitness=1.0  
**Next:** Switch to returns-based (A-family from insights: returns×vol×BAR, 65% pass, avg F=1.089)

---

## Batch 009 — 2026-07-23
**Hypothesis:** A-family: rank(-ts_mean(returns,5)) × rank(volume/adv20) × rank(-BAR), decay sweep  
**Alphas:** 5 (#40–#44)  
**Results:** 1 PASS / 4 FAIL  
**★ PASS: #42** rank(-ts_mean(returns,5)) × rank(vol/adv20) × rank(-(2*close-high-low)/(high-low)), decay=4  
  → S=1.85, fitness=1.05, TO=52.4%  
**Key findings:**  
  1. A-family fitness ratio = 0.48-0.56 (vs ts_rank family 0.38-0.41) — confirmed better structure  
  2. #41 (decay=2, S=2.05): fitness=0.99 — 0.01 below threshold  
  3. BAR factor critical: #43 (no BAR): fitness=0.70 vs #42 (with BAR): fitness=1.05  
  4. Reversal (5-day loser) + high volume + bearish bar (close near low) = WINNING combination  
**Submitted to portfolio:** #42 (alpha_id: GrenZ3K3, TO=52.4%)  
**Next:** Structural variants for SELF_CORR avoidance (parameter-only tuning insufficient)

---

## Batch 010 — 2026-07-23
**Hypothesis:** CORR-safe path — news + analyst EPS estimates + supply chain relationship data (no volume/returns)  
**Alphas:** 5 submitted (#45–#49)  
**Results:** TBD  
**Key signal mapping (from insights archive):**  
  - result2 → `nws18_ber` (earnings news sentiment, VECTOR)  
  - dez1 → `anl4_dez1qfv4_est` (quarterly EPS estimate, VECTOR)  
  - pv13 → `pv13_custretsig_retsig` (sign of customer return, MATRIX, cov=0.93)  
  - bvps → `anl4_bvps_mean` (book value per share, MATRIX, cov=0.65)  
**Structure:**  
  - #45: 3-factor CORR-safe (news + EPS revision + customer return), decay=6, INDUSTRY  
  - #46: 4-factor CORR-safe (+ BVPS), decay=6, INDUSTRY  
  - #47: CORR-safe alt (rp_css_earnings MATRIX instead of nws18_ber VECTOR), decay=6, INDUSTRY  
  - #48: B-family (#42 + OC factor), decay=4, SUBINDUSTRY  
  - #49: A-family no-volume (remove shared le36RxeO component), decay=4, SUBINDUSTRY  
**Results:**
  - #45 (3-factor CORR-safe: nws18_ber+dez1+pv13): S=-1.37, F=-0.53, TO=38.8% → FAIL (LOW_SHARPE, LOW_FITNESS, LOW_SUB_UNIVERSE_SHARPE)
  - #46 (4-factor + BVPS): S=-1.26, F=-0.56, TO=31.9% → FAIL (same)
  - #47 (rp_css_earnings+dez1+pv13): S=-1.31, F=-0.33, TO=128.8% → FAIL (+ HIGH_TURNOVER)
  - #48 (B-family: A+OC): S=1.89, F=1.09, TO=57.4% → PASS metrics, **SELF_CORR=0.9813 REJECTED**
  - #49 (A-no-volume): S=1.58, F=0.87, TO=54.0% → FAIL (LOW_FITNESS)
**Key findings:**
  1. CORR-safe direction wrong: nws18_ber/dez1/pv13 all need NEGATION (contrarian buy on bad news/downgrade)
  2. nws18_ber (cov=0.5) → LOW_SUB_UNIVERSE_SHARPE; rp_css_earnings → TO=128% (both unusable as-is)
  3. B-family passes on Sharpe/Fitness but SELF_CORR=0.98 is structural (volume+returns shared with GrenZ3K3)
  4. A-no-volume: removing volume hurts both Sharpe (-0.27) and fitness (0.87<1.0)
**Next:** (a) Momentum A-family (63d winner instead of 5d loser → natural CORR hedge with GrenZ3K3)
          (b) Direction-fixed CORR-safe: negate pv13+dez1, high-coverage only (drop nws18_ber)
          (c) B-no-vol: add OC to #49 structure

---

## Batch 011 — 2026-07-23
**Hypothesis:** Momentum vs reversal (CORR-safe structural change) + direction-fixed CORR-safe signals
**Alphas:** 5 submitted (#50–#54)
**Results:**
  - #50 (63d momentum × vol × BAR): S=0.06, F=0.01, TO=48.4% → FAIL (LOW_SHARPE)
  - #51 (63d momentum × BAR): S=-0.19, F=-0.04, TO=43.2% → FAIL (LOW_SHARPE, LOW_SUB_UNIVERSE_SHARPE)
  - #52 (B-no-vol: reversal × BAR × OC): S=1.61, F=0.88, TO=60.4% → FAIL (LOW_FITNESS)
  - #53 (CORR-safe negated: -pv13 + -dez1, decay=2): S=1.84, F=0.61, TO=78.3% → FAIL (LOW_FITNESS, HIGH_TURNOVER)
  - #54 (Hybrid: CORR-safe × volume): S=1.46, F=0.53, TO=54.0% → FAIL (LOW_FITNESS)
**Key findings:**
  1. 63d momentum = DEAD SIGNAL in Brain TOP3000 daily frequency (S≈0). Hypothesis rejected.
  2. B-no-vol: F=0.88, same structural ceiling as A-no-vol (#49 F=0.87) — volume removal = fitness wall
  3. CORR-safe direction confirmed: -pv13 + -dez1 gives S=1.84 (excellent!)
     But: TO=78.3% at decay=2 (pv13 updates daily from customer stock prices → natural high TO)
  4. volume × fundamental DECREASES Sharpe: 1.84→1.46 (opposite of A-family where vol BOOSTS Sharpe)
  5. Key insight: pv13 should REPLACE volume (as multiplicative factor) not multiply an additive sum
**Next:** pv13 as volume substitute in A-family structure; realized vol as alternative volume proxy

---

## Batch 012 — 2026-07-23
**Hypothesis:** pv13 replaces volume in A-family; realized vol as alternative volume proxy
**Alphas:** 5 submitted (#55–#59)
**Results:** TBD
**Structure:**
  - #55: pv13-A-family (returns × -pv13 × -BAR), decay=4, SUBINDUSTRY [MAIN HYPOTHESIS]
  - #56: CORR-safe smoothed (ts_mean(pv13,5) + dez1/63d), decay=4, SUBINDUSTRY
  - #57: CORR-safe product (rank(-pv13) × rank(-dez1)), decay=4, SUBINDUSTRY
  - #58: Realized-vol A-family (returns × ts_std(returns,20) × BAR), decay=4, SUBINDUSTRY
  - #59: A-family 4-factor + pv13 anchor, decay=4, SUBINDUSTRY
**Results:**
  - #55 (pv13-A: returns×-pv13×BAR): S=1.72, F=0.92, TO=61.4% → FAIL (LOW_FITNESS, 0.08 below threshold)
  - #56 (CORR-safe smoothed: ts_mean(pv13,5)+dez1/63d): S=1.32, F=0.56, TO=41.2% → FAIL
  - #57 (CORR-safe product: -pv13×-dez1): S=1.63, F=0.58, TO=57.0% → FAIL
  - #58 (Realized vol: ts_std): FAILED — ts_std is NOT a valid Brain operator
  - #59 (A-family+pv13 4-factor): S=1.88, F=1.04, TO=58.2% → PASS metrics, **SELF_CORR=0.9832**
**Key findings:**
  1. pv13 is a weaker amplifier than volume: S boost +0.14 (pv13) vs +0.27 (volume) → F=0.92 vs 1.05
  2. Adding pv13 as 4th factor to A-family does NOT reduce SELF_CORR (0.9832 ≈ 0.9813 from #48)
  3. CRITICAL: #53 (-pv13+-dez1, S=1.84) had NO SELF_CORR message → CORR < 0.7 confirmed!
     The pv13+dez1 combination IS CORR-safe with the full portfolio (le36RxeO + GrenZ3K3)
     Problem: FITNESS not satisfied (F/S ratio for sum-structure ≈ 0.33 vs A-family 0.57)
  4. New hypothesis: rank(-pv13) × rank(-dez1) × rank(-BAR) [multiplicative = higher F/S ratio]
     #57 (pv13×dez1): S=1.63 → adding BAR should add +0.10-0.20 → target S≈1.75-1.85
**Next:** CORR-safe 3-factor multiplicative (pv13×dez1×BAR, no returns); pv13-A decay=3; dez1-A test

---

## Batch 013 — 2026-07-23
**Hypothesis:** CORR-safe 3-factor without returns (pv13×dez1×BAR) + pv13-A variants
**Alphas:** 5 submitted (#60–#64)
**Results:** TBD
**Structure:**
  - #60: CORR-safe 3-factor (-pv13×-dez1×-BAR), decay=4, SUBINDUSTRY [MAIN]
  - #61: pv13-A decay=3 (#55 variant)
  - #62: pv13-B (pv13-A + OC, 4-factor)
  - #63: dez1-A (EPS revision replaces volume)
  - #64: ATR A-family (ts_mean((high-low)/low,20) × reversal × BAR)
**Results:**
  - #60 (CORR-safe 3-factor: -pv13×-dez1×-BAR): S=2.00, F=0.80, TO=65.3% → FAIL (LOW_FITNESS)
  - #61 (pv13-A decay=3): S=1.81, F=0.91, TO=72.3% → FAIL (LOW_FITNESS, HIGH_TURNOVER)
  - #62 (pv13-B: +OC): S=1.67, F=0.89, TO=64.1% → FAIL (LOW_FITNESS)
  - #63 (dez1-A): S=1.51, F=0.72, TO=51.4% → FAIL (LOW_FITNESS)
  - #64 (ATR A-family: (high-low)/low): S=0.77, F=0.43 → FAIL (LOW_SHARPE)
**Key findings:**
  1. #60 (pv13×dez1×BAR): S=2.00 — highest CORR-safe Sharpe yet! But F/S=0.40 structural discount
     A-family F/S=0.568 vs CORR-safe F/S=0.40 → structural 30% gap remains
  2. Lower decay (#61) increases Sharpe but also TO → no decay sweet spot for pv13-A beyond F=0.92
  3. OC factor hurts pv13-A (unlike A-family where it helps marginally)
  4. dez1 alone as amplifier: HURTS reversal×BAR (S drops 1.58→1.51)
     But pv13+dez1 TOGETHER in #60 gives S=2.00 → synergistic combination
  5. ATR dead signal (S=0.77)
  6. CONFIRMED: #60 and #55 both had NO SELF_CORR message → all pv13-based signals CORR < 0.7!
**Next:** 4-factor (returns×pv13×dez1×BAR) — CORR-safe structure with highest potential fitness;
          #60 decay sweep for TO reduction

---

## Batch 014 — 2026-07-23
**Hypothesis:** 4-factor CORR-safe (returns×pv13×dez1×BAR) + #60 decay sweep
**Alphas:** 5 submitted (#65–#69)
**Results:** TBD
**Structure:**
  - #65: 4-factor returns×pv13×dez1×BAR, decay=4, SUBINDUSTRY [MAIN]
  - #66: #60 at decay=6 (TO reduction)
  - #67: pv13-A with ts_sum(pv13,5) (accumulated 5-day signal)
  - #68: pv13×BAR 2-factor (isolate without dez1)
  - #69: pv13-A with 10d returns window
**Results:**
  - #65 (returns×pv13×dez1×BAR, 4-factor): S=1.67, F=0.81, TO=58.1% → FAIL (K=0.137 — dez1 kills fitness quality)
  - #66 (#60 at decay=6: pv13×dez1×BAR): S=1.89, F=0.80, TO=52.8% → FAIL (K=0.119, lower TO didn't help)
  - #67 (pv13-A with ts_sum(pv13,5)): S=1.58, F=0.88, TO=49.6% → FAIL
  - #68 (pv13×BAR 2-factor): S=2.17, F=0.98, TO=82.1% → FAIL (HIGH_TURNOVER, 0.02 BELOW F=1.0!)
  - #69 (pv13-A with 10d returns): S=1.36, F=0.66 → FAIL (10d reversal weaker than 5d)
**Key findings — BREAKTHROUGH:**
  1. #68 (pv13×BAR 2-factor): highest Sharpe ever S=2.17, F=0.98 (0.02 below threshold!)
     K = F²×TO/S² = 0.167 = A-family range (0.169). dez1 was destroying K (0.104)!
  2. No SELF_CORR message for #68 → pv13×BAR is CORR-safe (< 0.7) confirmed
  3. Only problem: TO=82.1% → need decay ≥ 5-6 to reduce TO below ~79%
  4. F ≥ 1.0 condition: TO ≤ S² × 0.167. At decay=6 with S≈2.05, TO≈66% → F≈1.03 → PASS!
  5. dez1 adds Sharpe but lowers K: don't add dez1 to pv13×BAR
**Next:** pv13×BAR decay sweep (5,6,8) — VERY HIGH PASS PROBABILITY

---

## Batch 015 — 2026-07-24
**Hypothesis:** pv13×BAR decay sweep to reduce TO below HIGH_TURNOVER threshold
**Alphas:** 5 submitted (#70–#74)
**Results:** TBD
**Structure:**
  - #70: pv13×BAR decay=5
  - #71: pv13×BAR decay=6 [MAIN: TO→66%, F→1.03]
  - #72: pv13×BAR decay=8 [CONSERVATIVE: TO→55%, F→1.05]
  - #73: pv13×BAR decay=6 INDUSTRY (alt neutralization)
  - #74: pv13×BAR×OC decay=6 (OC boost without dez1's K penalty)
**Results:**
  - #70 (decay=5): S=2.12, F=1.00, TO=74.6% → FAIL (HIGH_TURNOVER — TO > 70%)
  - **#71 (decay=6): S=2.07, F=1.01, TO=68.9% → PASS ★**
  - #72 (decay=8): S=1.95, F=0.99, TO=60.6% → FAIL (LOW_FITNESS, 0.01 below!)
  - #73 (decay=6, INDUSTRY): S=1.95, F=0.98, TO=69.5% → FAIL (SUBINDUSTRY > INDUSTRY)
  - #74 (pv13×BAR×OC, decay=6): S=1.85, F=0.95 → FAIL (OC hurts pv13×BAR)
**★ PASS: #71** rank(-pv13_custretsig_retsig) × rank(-(2*close-high-low)/(high-low)), decay=6, SUBINDUSTRY
  → brain_alpha_id: kqZ35qpd, S=2.07, F=1.01, TO=68.9%
  → CORR-safe (no volume, no price returns — structurally orthogonal to le36RxeO and GrenZ3K3)
**Submitted to portfolio:** kqZ35qpd
**Key findings:**
  1. decay=6 is the sweet spot: TO=68.9% (just under HIGH_TURNOVER), F=1.01 (just over threshold)
  2. decay=5 (TO=74.6%): HIGH_TURNOVER flag kills it. decay=8: S drops too much (F=0.99).
  3. INDUSTRY neutralization slightly weaker than SUBINDUSTRY for this signal type
  4. OC factor consistently hurts pv13-based signals
  5. F formula confirmed: F = S × sqrt(K/TO), K=0.167 for pv13×BAR
**Next:** Design 4th alpha — must avoid CORR with all 3: volume, returns, BAR, pv13_custretsig_retsig all risky

---

## Batch 016 — 2026-07-24
**Hypothesis:** OC-based signals (BAR 대체) + pv13_com signals (competitor relationship, ≠ customer return)
**Constraints for 4th alpha:** NO volume, NO close-to-close returns, NO BAR, NO pv13_custretsig_retsig
**Alphas:** 5 submitted (#75–#79)
**Results:**
  - **#75 (OC alone): S=1.87, F=0.99, TO=70.1% → FAIL (HIGH_TURNOVER + LOW_FITNESS, 0.01 below!)**
  - #76 (OC × dez1): S=1.65, F=0.71, TO=46.3% → FAIL (LOW_FITNESS — dez1 kills K)
  - #77 (pv13_com_rk_au × OC): S=0.53, F=0.19, TO=35.4% → FAIL (dead signal)
  - #78 (pv13_com_rk_au × dez1): S=-0.88 → FAIL (wrong direction)
  - #79 (OC × dez1 × bvps): S=0.57 → FAIL (near-dead)
**Key findings — BREAKTHROUGH (OC single factor):**
  1. #75 (OC alone): S=1.87, F=0.99, K=F²×TO/S²=**0.194** — HIGHEST K ever! Beats A-family (0.169) and pv13×BAR (0.164)
     Fails by 0.01 (F) + 0.1% (TO=70.1% > 70%) — nearest-miss candidate found
  2. No SELF_CORR message for #75 → OC alone is CORR-safe with all 3 portfolio alphas confirmed
  3. dez1 again kills K: 0.194 → 0.086 (OC×dez1 #76) — consistent pattern
  4. pv13_com signals (competitor graph): completely dead (S=0.53, -0.88) — ignore this family
  5. OC as SINGLE factor outperforms all multi-factor CORR-safe candidates tried so far
  6. F ≥ 1.0 condition for K=0.194: TO ≤ S² × 0.194. At decay=8, S≈1.79, TO≈58% → F≈1.05 → PASS!
**Next:** OC decay sweep (7, 8, 10) — VERY HIGH PASS PROBABILITY for decay=8

---

## Batch 017 — 2026-07-24
**Hypothesis:** OC single-factor decay sweep — find sweet spot where TO < 70% and F ≥ 1.0
**Constraints for 4th alpha:** NO volume, NO close-to-close returns, NO BAR, NO pv13_custretsig_retsig
**Alphas:** 5 submitted (#80–#84)
**Results:**
  - **#80 (OC, decay=7): S=1.83, F=1.00, TO=65.5% → IS PASS but SELF_CORR=0.8874 > 0.7 → BLOCKED**
  - #81 (OC, decay=8): S=1.77, F=0.99, TO=61.7% → FAIL (LOW_FITNESS, 0.01 below)
  - #82 (OC, decay=10): S=1.69, F=0.97, TO=55.8% → FAIL (LOW_FITNESS)
  - #83 (OC, decay=8, INDUSTRY): S=1.69, F=0.97, TO=62.5% → FAIL (LOW_FITNESS, SUBINDUSTRY marginally better)
  - #84 (OC × bvps_delta): S=0.48, F=0.17, TO=21.3% → FAIL (bvps destroys signal)
**Key findings — CRITICAL BLOCKER:**
  1. #80 passed IS metrics (S=1.83, F=1.00) but SELF_CORR=0.8874 → kqZ35qpd (pv13×BAR) entered portfolio
     between Batch 016 and 017. BAR and OC are highly correlated (both intraday) → OC now blocked permanently
  2. K=0.194 confirmed stable across all decays — signal quality is real, but CORR is the wall
  3. Decay-Sharpe tradeoff: 1.87 (d=6) → 1.83 (d=7) → 1.77 (d=8) → 1.69 (d=10)
     K stays constant at 0.194 but S drops ~0.08 per 2 decay units → F always just misses 1.0 for decay > 7
  4. OC alone at decay ≤ 6: TO > 70% (HIGH_TURNOVER). At decay = 7: CORR > 0.7. OC is in a dead zone.
  5. bvps as amplifier → destroys OC signal (S: 1.87 → 0.48). Don't use bvps with any fast signal.
**CONCLUSION:** Must leave intraday price domain entirely. BAR and OC both blocked.
**Next:** Options signals (pcr_oi_270, implied_vol) + overnight gap — structurally orthogonal to all 3 portfolio alphas

---

## Batch 018 — 2026-07-24
**Hypothesis:** Options-domain signals + overnight gap reversal to break out of intraday price CORR block
**Constraints for 4th alpha:** NO volume, NO close-to-close returns, NO BAR, NO OC (CORR=0.88 with kqZ35qpd)
**Alphas:** 5 submitted (#85–#89)
**Results:**
  - #85 (pcr_oi_270 level): S=-0.38, F=-0.13, TO=8.7% → FAIL (CONCENTRATED_WEIGHT, LOW_SHARPE, LOW_SUB_UNIVERSE_SHARPE)
  - #86 (pcr_oi_270 revision): S=0.24, F=0.04, TO=16.4% → FAIL (CONCENTRATED_WEIGHT, LOW_SHARPE)
  - #87 (IV mean_10 level): S=-0.07, F=-0.02, TO=14.2% → FAIL (CONCENTRATED_WEIGHT, LOW_SHARPE, LOW_SUB_UNIVERSE_SHARPE)
  - #88 (VRP: IV-HV spread): S=-0.61, F=-0.30, TO=15.4% → FAIL (CONCENTRATED_WEIGHT, LOW_SHARPE, LOW_SUB_UNIVERSE_SHARPE)
  - #89 (overnight gap reversal): S=0.07, F=0.01, TO=67.5% → FAIL (LOW_SHARPE)
**Key findings — OPTIONS DOMAIN ELIMINATED:**
  1. Options signals (#85-88): CONCENTRATED_WEIGHT failure across all 4 variants
     Root cause: 30% of TOP3000 stocks have no options data → NaN within subindustries
     K≈0.01 (OI ratios barely change daily → TO=8-16%) — cannot reach F≥1.0 at ANY Sharpe
     Direction wrong for most (#85: S=-0.38 means contrarian PCR is wrong; informed-trader PCR might give S≈+0.38 but still too low)
  2. Overnight gap (#89): S=0.07 = dead signal. S&P 1500 prices in overnight information efficiently.
  3. No SELF_CORR messages → options/gap signals are CORR-safe with portfolio (CORR < 0.7)
     But CORR-safe alone is not enough — signal quality (K and S) must also meet threshold
**CONCLUSION:** Options signals structurally incompatible with Brain TOP3000 (coverage + K issues). Gap dead.
**Next:** ts_rank(close, N) price percentile reversal + rel_ret_part (partner daily return)

---

## Batch 019 — 2026-07-24
**Hypothesis:** ts_rank(close,N) reversal (different from raw returns → lower CORR with GrenZ3K3) + partner return
**Alphas:** 5 submitted (#90–#94)
**Results:**
  - #90 (ts_rank(close,5), decay=6): S=1.67, F=0.94, TO=46.9% → FAIL (LOW_FITNESS)
  - #91 (ts_rank(close,5), decay=4): S=1.84, F=0.97, TO=56.7% → FAIL (LOW_FITNESS)
  - #92 (ts_rank(close,10), decay=6): S=1.37, F=0.83, TO=33.6% → FAIL (LOW_FITNESS)
  - #93 (rel_ret_part, momentum): S=-0.59 → FAIL (wrong direction; reversal would give +0.59 — too weak)
  - #94 (ts_rank(open,5), decay=6): S=1.34, F=0.65, TO=47.5% → FAIL (LOW_FITNESS, K=0.112)
**Key findings — MAJOR BREAKTHROUGH:**
  1. NO SELF_CORR messages for ANY ts_rank signal → confirmed CORR < 0.7 with all 3 portfolio alphas!
     ts_rank(close,N) is NOT blocked by le36RxeO, GrenZ3K3, OR kqZ35qpd — the rank operator breaks correlation
  2. K values confirmed viable: decay=4→K=0.158, decay=6→K=0.149
     Trend: K INCREASES as decay decreases (opposite of OC pattern)
     At decay=2: estimated K≈0.165 → with S≈2.01 → threshold TO = 2.01²×0.165 = 66.7%
  3. F just misses at both tested decays:
     decay=4: need TO≤53.5%, actual=56.7% (3.2% gap)
     Fixing: lower decay → higher S, higher K, higher TO → the threshold grows faster than TO
  4. ts_rank(close,5) >> ts_rank(open,5): K=0.149-0.158 vs K=0.112 — use close only
  5. ts_rank(close,5) >> ts_rank(close,10): K=0.149 vs K=0.123, S=1.67 vs S=1.37 — 5-day window optimal
  6. rel_ret_part eliminated: S=-0.59 (wrong direction), even +0.59 is too weak for standalone
**Math — predicted pass at decay=2:**
  K=f(decay) trends: d=6→0.149, d=4→0.158, extrapolate d=2→K≈0.165, d=2 TO≈66%, S≈2.01
  F = 2.01 × sqrt(0.165/0.66) = 2.01 × 0.500 = 1.005 → PASS (marginal but feasible)
**Next:** ts_rank(close,5) low-decay sweep (decay=1,2,3) + amplifier tests

---

## Batch 020 — 2026-07-24
**Hypothesis:** ts_rank(close,5) low-decay sweep to push F past 1.0 threshold
**Alphas:** 5 submitted (#95–#99)
**Results:**
  - #95 (ts_rank(close,5), decay=2): S=2.02, F=0.95, TO=75.3% → FAIL (HIGH_TURNOVER + LOW_FITNESS)
  - #96 (ts_rank(close,5), decay=3): S=1.92, F=0.97, TO=64.0% → FAIL (LOW_FITNESS)
  - #97 (ts_rank(close,5), decay=1): S=2.04, F=0.82, TO=97.4% → FAIL (HIGH_TURNOVER)
  - #98 (ts_rank×returns, decay=4): S=1.79, F=0.95, TO=66.4% → FAIL (LOW_FITNESS — returns HURTS F!)
  - #99 (ts_rank×pcr_oi_270, decay=4): S=1.12, F=0.49, TO=34.6% → FAIL (CONCENTRATED_WEIGHT)
**Key findings — TS_RANK DEAD ZONE CONFIRMED:**
  1. decay=2: TO jumped to 75.3% (HIGH_TURNOVER) — nonlinear jump from d=3 (64%) and d=4 (57%)
     Viable decay range for ts_rank(close,5): decay=3 or 4 only. Both give F=0.97.
  2. F=0.97 at decay=3 AND decay=4 → systematic limitation. K=0.163 is below pass threshold (0.164+).
  3. Adding rank(-returns): HURTS F (0.97→0.95) despite K metric appearing to rise (0.158→0.187)
     Reason: returns inflates TO (+9.7%) more than S gain → net F decreases. Dead end.
  4. pcr filter: CONCENTRATED_WEIGHT again (30% options coverage) → confirmed unusable
  5. ts_rank(close,5) alone: confirmed CORR-safe with all portfolio alphas at all decays
     BUT K is systematically just below the pass threshold. Cannot fix with decay tuning alone.
**NEEDED:** Find ts_rank variant with K ≥ 0.168, OR find completely different CORR-safe signal
**Next:** ts_rank(returns,5), ts_rank(high,5), multi-scale product, analyst revision type signal

---

## Batch 021 — 2026-07-24
**Hypothesis:** ts_rank on DIFFERENT price series (returns, high) to find K ≥ 0.168; multi-scale product; analyst signal
**Alphas:** 5 submitted (#100–#104)
**Results:**
  - #100 (ts_rank(returns,5), d=4): S=1.53, F=0.49, TO=94.2% → FAIL (HIGH_TURNOVER — returns flip daily!)
  - #101 (ts_rank(returns,5), d=6): S=1.77, F=0.64, TO=84.1% → FAIL (HIGH_TURNOVER even at d=6)
  - #102 (ts_rank(high,5), d=4): S=1.62, F=0.79, TO=55.4%, K=0.132 → FAIL (K LOWER than close-based)
  - #103 (multi-scale ts_rank 5×3, d=4): S=1.91, F=0.97, TO=62.7%, K=0.162 → FAIL (0.002 below threshold)
  - #104 (anl4_adjusted_netincome_ft): S=0.69, F=0.34, TO=2.4%, K=0.006 → FAIL (quarterly, K≈0)
**K hierarchy now fully mapped:**
  | Signal family              | K range      | Status            |
  | intraday (BAR, OC)         | 0.164-0.194  | CORR-blocked      |
  | ts_rank(close,5) family    | 0.149-0.163  | 0.001-0.015 below |
  | ts_rank(high/returns)      | 0.097-0.132  | far below         |
  | slow signals (dez1, anl4)  | 0.006-0.086  | far below         |
**KEY GAP:** Need K ≥ 0.164. Intraday family achieves it but is CORR-blocked.
**SOLUTION:** ts_mean(OC, N) = N-day rolling average of intraday direction
  - Takes intraday info (high K) but averages it (reduces CORR with single-day BAR)
  - Expected CORR with kqZ35qpd: OC×BAR daily CORR≈0.6 → 5-day avg vs single-day: ~0.6/√5≈0.27
  - K expected: intermediate between OC alone (0.194) and ts_rank(close,5) (0.163)
  - UNTESTED — never included in any batch
**Next:** ts_mean(OC, N) family sweep across windows and decays

---

## Batch 022 — 2026-07-24
**Hypothesis:** ts_mean(OC, N) — rolling average of intraday OC signal — might break K ceiling while staying CORR-safe
**Alphas:** 5 submitted (#105–#109)
**Results:** 3 IS-PASS / 2 FAIL — but ALL 3 PASS blocked by SELF_CORR with kqZ35qpd
**Structure + Results:**
  - **#105 (ts_mean(OC,5), d=4): S=1.59, F=1.02, TO=38.9% → IS PASS but SELF_CORR=0.8653 → BLOCKED**
  - #106 (ts_mean(OC,5), d=6): S=1.44, F=0.94, TO=34.2% → FAIL (LOW_FITNESS) — no SELF_CORR msg (CORR<0.7!)
  - **#107 (ts_mean(OC,5), d=2): S=1.75, F=1.06, TO=48.4% → IS PASS but SELF_CORR=0.8683 → BLOCKED**
  - #108 (ts_mean(OC,10), d=4): S=1.19, F=0.80, TO=25.7% → FAIL (LOW_SHARPE+LOW_FITNESS) — no SELF_CORR msg
  - **#109 (OC×ts_rank, d=4): S=1.72, F=1.09, TO=44.8% → IS PASS but SELF_CORR=0.8917 → BLOCKED**
**K values:**
  - #105: K = 1.02²×0.389/1.59² = 0.160
  - #107: K = 1.06²×0.484/1.75² = 0.178
  - #109: K = 1.09²×0.448/1.72² = 0.180
  - #106 (CORR-safe): K = 0.94²×0.342/1.44² = 0.146 → below threshold
**Critical insight — CORR vs. F cliff:**
  | decay | SELF_CORR with portfolio | IS Fitness | Result |
  | d=2   | 0.8683 (BLOCKED)         | F=1.06 ✓  | BLOCKED |
  | d=4   | 0.8653 (BLOCKED)         | F=1.02 ✓  | BLOCKED |
  | d=6   | <0.7 (SAFE)              | F=0.94 ✗  | FAIL |
  The CORR-safe zone (d≥6) and the F≥1.0 zone (d≤4) DO NOT OVERLAP for ts_mean(OC,5).
  Combining with ts_rank(close,5) WORSENS CORR (0.8653→0.8917) rather than improving it.
**Key findings:**
  1. ts_mean(OC,5) achieves K=0.160-0.180 at IS-passing configurations — signal quality is real
  2. At all IS-passing decays, SELF_CORR > 0.87 with kqZ35qpd → OC is fundamentally intraday, correlates with BAR
  3. At CORR-safe decay (d=6): F=0.94 — only 0.06 below threshold, K gap = 0.029 short of needed value
  4. Multi-factor products (OC×ts_rank) AMPLIFY correlation, not reduce it
  5. ts_mean(OC,7) or ts_mean(OC,5) at decay=5 may exist in a narrow CORR<0.7 + F≥1.0 window
**Next:** decay=5 gap probe for ts_mean(OC,5) + new structural directions (open vs. close MA, return autocorrelation)

---

## Batch 023 — 2026-07-24
**Hypothesis:** ts_mean(OC,5) decay=5 gap probe + new structural directions (open-vs-MA, return autocorrelation)
**Alphas:** 5 submitted (#110–#114)
**Results:** 0 PASS / 5 FAIL — but #110 and #111 reveal CRITICAL CORR CLIFF
  - **#110 (ts_mean(OC,5), d=5): S=1.51, F=0.97, TO=36.7% → FAIL (LOW_FITNESS) — NO SELF_CORR ★ CORR-SAFE!**
  - **#111 (ts_mean(OC,7), d=4): S=1.42, F=0.94, TO=31.6% → FAIL (LOW_FITNESS) — NO SELF_CORR ★ CORR-SAFE!**
  - #112 (open vs close MA, d=6): S=1.01, F=0.45, TO=53.1% → FAIL (LOW_SHARPE+LOW_FITNESS — dead signal)
  - #113 (open vs close MA, d=4): S=1.14, F=0.49, TO=63.7% → FAIL (LOW_SHARPE+LOW_FITNESS — dead signal)
  - #114 (return autocorrelation, d=6): S=-0.47, F=-0.14, TO=24.7% → FAIL (all metrics wrong)
**K values:**
  - #110: K = 0.97²×0.367/1.51² = 0.151 (d=5 CORR-safe, F=0.97 — 0.010 K short of threshold)
  - #111: K = 0.94²×0.316/1.42² = 0.147 (d=4 CORR-safe, F=0.94)
**CRITICAL FINDING — CORR CLIFF:**
  | alpha            | decay | SELF_CORR     | Fitness | Result |
  | ts_mean(OC,5)    | d=4   | 0.8653 BLOCKED | F=1.02 ✓ | BLOCKED |
  | ts_mean(OC,5)    | d=5   | <0.7 SAFE ★   | F=0.97 ✗ | FAIL |
  | ts_mean(OC,5)    | d=6   | <0.7 SAFE ★   | F=0.94 ✗ | FAIL |
  | ts_mean(OC,7)    | d=4   | <0.7 SAFE ★   | F=0.94 ✗ | FAIL |
  The CORR cliff is BETWEEN d=4 and d=5. At d=5, ts_mean(OC,5) IS CORR-SAFE (no SELF_CORR msg)!
  Fitness gap at d=5: only 0.03 (F=0.97, need 1.00). K gap: 0.010.
**Dead signals:**
  - open vs close MA (#112-113): S=1.01-1.14 — not informative, eliminated
  - return autocorrelation (#114): S=-0.47 — wrong direction, and even reversed would be S=0.47 (too weak)
**Path forward:** shorter OC window at d=5 → higher K while keeping CORR<0.7
  ts_mean(OC,4) at d=5: K≈0.155, CORR probably still <0.7 (slight change from 5-day)
  ts_mean(OC,3) at d=5: K≈0.162, CORR might cross 0.7 boundary (riskier)
**Next:** ts_mean(OC, 3 and 4) at d=5 — shorter window probes in the CORR-safe zone

---

## Batch 024 — 2026-07-25
**Hypothesis:** Shorter OC averaging windows at d=5 to close the 0.010 K gap while staying CORR-safe
**Alphas:** 5 submitted (#115–#119)
**Results:** 3 IS-PASS / 2 FAIL — but ALL 3 PASS blocked by SELF_CORR at portfolio submission
  - **#115 (OC-4d d=5): S=1.63, F=1.03, TO=41.4% → IS PASS ★ → BLOCKED (SELF_CORR>0.7)**
  - **#116 (OC-3d d=5): S=1.76, F=1.09, TO=47.5% → IS PASS ★ → BLOCKED (SELF_CORR>0.7)**
  - **#117 (OC-4d d=4): S=1.69, F=1.04, TO=45.3% → IS PASS ★ → BLOCKED (SELF_CORR>0.7)** (unexpected!)
  - #118 (OC-5d MARKET): S=1.19, F=0.85, TO=35.6% → FAIL (MARKET neutralization kills signal)
  - #119 (BAB signal): INCOMPLETE — network timeout during polling
**K values:**
  - #115: K = 1.03²×0.414/1.63² = 0.165
  - #116: K = 1.09²×0.475/1.76² = 0.182
  - #117: K = 1.04²×0.453/1.69² = 0.172
**CRITICAL FINDING — OC FAMILY IS STRUCTURALLY BLOCKED:**
  Even 3-day and 4-day OC averages at ANY DECAY are SELF_CORR>0.7 at portfolio submission.
  The SELF_CORR messages in run.py appear only for IS-passing alphas. For F<1.0 alphas,
  Brain doesn't show SELF_CORR → we incorrectly assumed CORR<0.7 for those signals.
  CONCLUSION: ALL OC-family signals (ts_mean of (close-open)/open, any N or decay) have 
  STRUCTURAL CORR>0.7 with kqZ35qpd (which contains BAR, an intraday signal like OC).
**K-Sharpe-CORR deadlock (mathematical proof):**
  - Close-based signals: K≈0.163 (empirically confirmed for ts_rank, GrenZ3K3, and likely all close-only)
  - K=0.163 at TO=70% limit: S_max = sqrt(0.70/0.163) = 2.07 (same as portfolio max!)
  - 10% Sharpe bypass needs S≥2.28, but K=0.163 at S=2.28 → TO=85% → HIGH_TURNOVER FAIL
  - No close-based signal can simultaneously have S≥2.28 AND TO≤70% AND F≥1.0
  - OC-family (K≈0.194): would allow S=2.28 at TO=86% → still HIGH_TURNOVER; also CORR-blocked
  → THERE IS NO MATHEMATICAL PATH TO PASS with signal families tried so far
**What might work:**
  1. Genuinely new signal with K>0.163 AND CORR-safe (not yet found in 24 batches)
  2. Compound signals that create a DIFFERENT K profile through nonlinear interaction
  3. Completely different data fields (BAB, ts_corr, ts_regression, ts_zscore-based)
**Next:** Compound close-based signals (ts_rank × ts_zscore, dual z-score) + BAB retry + ts_regression slope

---

## Batch 025 — 2026-07-25
**Hypothesis:** Compound signals with novel operators (ts_zscore, if_else, ts_regression) + BAB retry
**Alphas:** 5 submitted — 3 completed, 1 timeout, 1 syntax error
**Results:** 0 PASS / 3 FAIL (completed); 1 timeout (BAB); 1 syntax error (ts_regression)
  - **BAB** (ts_corr(returns,vec_avg(returns),20), d=6): TIMEOUT again — network polling hangs. REMOVED from future batches.
  - **#120** (ts_rank×ts_zscore compound, d=5): S=1.41, F=0.85, TO=36.8% → FAIL (LOW_FITNESS), brain_alpha_id=bldQGAql
  - **#121** (ts_zscore×ts_zscore compound, d=5): S=1.50, F=0.90, TO=39.3% → FAIL (LOW_FITNESS), brain_alpha_id=O0xGQgGd
  - **#122** (if_else conditional at extremes, d=5): S=0.20, F=0.03, TO=63.5% → FAIL (LOW_SHARPE, LOW_FITNESS), brain_alpha_id=xAdNqaem
  - **ts_regression** (d=5): SYNTAX ERROR — lag=0 is invalid for 'lookback' attribute; never submitted
**K values:**
  - #120: K = 0.85²×0.368/1.41² = **0.134** ← LOWER than single ts_rank (0.163)
  - #121: K = 0.90²×0.393/1.50² = **0.141** ← LOWER than single ts_rank (0.163)
**KEY FINDINGS — COMPOUND SIGNALS MAKE K WORSE:**
  1. Multiplying two rank() signals REDUCES K: 0.163 → 0.134-0.141. Nonlinear interaction hurts efficiency.
  2. if_else conditional creates nearly flat signal (S=0.20 ≈ 0) — sparse zero weights collapse the alpha
  3. BAB (ts_corr) structurally too slow: Brain's compute graph times out every attempt. Not viable.
  4. ts_regression lag=0 not accepted as lookback — needs lag≥1 or different x variable
  5. Conclusion: ALL close-based signals appear stuck at K≤0.163 regardless of complexity (compound, conditional, z-score)
**DEADLOCK CONFIRMED:** K=0.163 ceiling at TO=70% → S_max=2.07 = current portfolio max. No close-based signal can bypass 10% Sharpe rule (needs S≥2.28 at TO≤70%).
**Next:** Abandon close-only domain. Explore HIGH/LOW data (range signals) and pure VOLUME signals — untested data types with unknown K profiles.

---

## Batch 026 — 2026-07-25
**Hypothesis:** HIGH/LOW range signals + pure VOLUME signals — first test of these data types as standalone alphas
**Alphas:** 5 submitted — 0 PASS / 5 FAIL
**Results:**
  - **#123** (range ts_rank, d=5): S=**-1.05**, F=-0.28, TO=70.5% → FAIL — WRONG DIRECTION + HIGH_TURNOVER
  - **#124** (range ts_mean, d=5): S=0.09, F=0.03, TO=13.8% → FAIL — DEAD SIGNAL
  - **#125** (vol-return divergence, d=5): S=1.46, F=0.51, TO=64.1% → FAIL (LOW_FITNESS)
  - **#126** (return deceleration d=3, short-long window): S=1.45, F=0.69, TO=63.4% → FAIL (LOW_FITNESS)
  - **#127** (volume ts_rank, d=5): S=**-0.50**, F=-0.08, TO=74.2% → FAIL — WRONG DIRECTION + HIGH_TURNOVER
**K values:**
  - #123 (inverted): K = 0.28²×0.705/1.05² = **0.050** — extremely low
  - #124: K = 0.03²×0.138/0.09² = **0.015** — dead
  - #125: K = 0.51²×0.641/1.46² = **0.078** — low
  - #126: K = 0.69²×0.634/1.45² = **0.144** — close to ts_rank level but not a breakthrough
  - #127 (inverted): K ≈ **0.020** — dead
**CRITICAL FINDING — HIGH/LOW AND VOLUME SIGNALS ARE WORSE THAN CLOSE:**
  | Signal family | K | Status |
  | BAR, OC (intraday) | 0.164-0.194 | CORR-blocked |
  | close ts_rank / GrenZ3K3 | 0.149-0.163 | below threshold |
  | return deceleration (this batch) | 0.144 | below threshold |
  | (high-low)/close range signals | 0.015-0.050 | DEAD — far below |
  | pure volume rank | 0.020-0.078 | DEAD — far below |
  HIGH/LOW range signals have K=0.050 → impossible to make F≥1.0 regardless of decay.
  Volume signals have K=0.078 → similarly dead.
  WRONG DIRECTIONS: range ts_rank and volume ts_rank both had inverted signs — buy WIDE RANGE and HIGH VOLUME stocks (momentum effect, not compression).
  Even inverted: K is too low to matter.
**KEY INSIGHT — K IS DRIVEN BY DATA VELOCITY:**
  - Fast/noisy daily signals (returns, BAR): K≥0.163
  - Slow/smooth aggregates (range avg, volume rank): K≤0.078
  - ts_rank×returns (Batch 020 #98): K=0.187 because returns is FAST → confirmed pattern
  - Range signals are slow (range doesn't change every day in direction) → low TO → low K
**Discovery while analyzing:** rel_ret_comp and rel_ret_all in brain_datafields.csv:
  - rel_ret_comp: avg 1-day return of COMPETITORS, coverage=82.3%, alphaCount=1440
  - rel_ret_all: avg 1-day return of ALL related firms, coverage=96.1%, alphaCount=688
  Both are FAST daily signals (return of other firms today). Not in any portfolio alpha.
  Hypothesis: rel_ret_comp is similar velocity to returns → compound with ts_rank → K≈0.187?
**Next:** rel_ret_comp (competitor return) signals — novel relationship data + revisit K=0.187 path

---

## Batch 027 — 2026-07-25
**Hypothesis:** rel_ret_comp (competitor return) — daily-updating relationship signal with K=? + K=0.187 revisit
**Alphas:** 5 submitted — 0 PASS / 4 FAIL + 1 syntax error
**Results:**
  - **#128** (ts_rank×rel_ret_comp, d=4): S=1.58, F=0.63, TO=68.6% → FAIL (LOW_FITNESS)
  - **#129** (rel_ret_comp standalone, d=5): S=0.47, F=0.07, TO=78.6% → FAIL (DEAD)
  - **#130** (rel_ret_all standalone, d=5): S=0.91, F=0.18, TO=77.9% → FAIL (DEAD)
  - **#131** (returns - rel_ret_comp): SYNTAX ERROR — unit mismatch: returns=CSPrice:1, rel_ret_comp=[] (dimensionless). Cannot subtract.
  - **#132** (ts_rank×returns, d=3): S=1.82, F=0.90, TO=75.7% → FAIL (LOW_FITNESS + HIGH_TURNOVER)
**K values:**
  - #128: K = 0.63²×0.686/1.58² = **0.109** — far below 0.163. rel_ret_comp REDUCES K, doesn't raise it.
  - #129: K ≈ **0.017** — dead signal
  - #130: K ≈ **0.030** — dead signal
  - #132: K = 0.90²×0.757/1.82² = **0.185** — K confirmed stable at ~0.185-0.187 across d=3 and d=4
**KEY FINDINGS:**
  1. rel_ret_comp is a WEAK SIGNAL (S=0.47 standalone). When compounded, it doesn't raise K (0.163→0.109). The "fast signal raises K" pattern requires the factor to have GENUINE PREDICTIVE CONTENT. rel_ret_comp has too low own signal quality.
  2. ts_rank×returns DEAD END CONFIRMED:
     - d=4: S=1.79, TO=66.4%, K=0.187, F=0.95 — needs S≥1.88 but can't reach it
     - d=3: S=1.82, TO=75.7%, K=0.185, F=0.90 — TO>70% kills it
     - No decay window where both TO<70% AND F≥1.0
     - To pass with K=0.185: need S=sqrt(0.70/0.185)=1.945. Never achievable.
  3. UNIT ERROR FIX for #131: `returns` has unit CSPrice:1, `rel_ret_comp` is dimensionless.
     Cannot subtract directly. Fix: `rank(rank(rel_ret_comp) - rank(returns))` — rank() normalizes both.
  4. All relationship signals (rel_ret_comp, rel_ret_all, rel_ret_part): K<0.030-0.109. Not viable as standalone or compound.
**WHAT'S LEFT TO TRY:**
  - ts_corr(returns, volume, N): price-volume correlation — NOT BAB (no vec_avg, no timeout risk)
  - news12 fields (news_eod_vwap): intraday post-news VWAP — novel, 97% coverage, 566+ alphaCount
  - ts_regression with fixed syntax (lag=1 instead of 0)
  - ts_delta(ts_mean(returns,N), M): return trend slope proxy (avoids ts_regression)
**Next:** ts_corr(returns, volume, N) + news_eod_vwap + fixed ts_regression

---

## Batch 028 — 2026-07-25
**Hypothesis:** ts_corr(returns, volume, N) accumulation/distribution + news_eod_vwap intraday + return slope
**Alphas:** 5 submitted — 0 PASS / 4 FAIL + 1 syntax error
**Results:**
  - **#133** (ts_corr(returns,volume,10), d=5): S=0.56, F=0.18, TO=24.9% → FAIL (LOW_SHARPE, LOW_SUB_UNIVERSE)
  - **#134** (ts_corr(returns,volume,5), d=5): S=1.08, F=0.36, TO=39.9% → FAIL (LOW_SHARPE, LOW_FITNESS)
  - **#135** (news_eod_vwap/close, d=5): S=0.92, F=0.18, TO=**132.1%** → FAIL (HIGH_TURNOVER)
  - **#136** (ts_delta(ts_mean(returns,5),3), d=5): S=1.45, F=0.71, TO=56.5% → FAIL (LOW_FITNESS)
  - **#137** (ts_regression lag=1): SYNTAX ERROR again — "Got invalid value '0' for attribute 'lookback'"
    ANALYSIS: lag=1 didn't fix it. The remaining '0' in rettype=0 is likely the invalid param.
**K values:**
  - #133: K = 0.18²×0.249/0.56² = **0.026** — dead. TO=24.9% confirms correlation changes SLOWLY.
  - #134: K = 0.36²×0.399/1.08² = **0.044** — low. Shorter window faster but still dead.
  - #135: K = 0.18²×1.321/0.92² = **0.051** — signal exists (S=0.92) but TO=132% is extreme; news changes daily direction completely
  - #136: K = 0.71²×0.565/1.45² = **0.135** — best of batch, below ceiling
**KEY FINDINGS:**
  1. ts_corr(returns,volume,N): LOW K because correlation statistic changes SLOWLY (low TO=24-40%). Same pattern as range signals (level aggregates → slow change → low K).
  2. news_eod_vwap: signal is valid (S=0.92) but TO=132%! Signal reverses completely every day → K=0.051.
     With higher decay to reduce TO: S would drop too much to help. Dead.
  3. ts_regression: BOTH lag=0 AND lag=1 fail. The `rettype=0` (last arg) is likely the invalid attribute.
     Fix attempt: use rettype=1 instead. Or drop ts_regression entirely.
  4. ts_delta(ts_mean(returns,5),3) gives K=0.135 — useful benchmark but below threshold.
**CRITICAL K INSIGHT — THE MISSING CANDIDATE:**
  ts_rank(close,5) × ts_rank(close,3) (Batch 021 #103): K=0.162 — 0.002 below threshold
  ts_rank(close,5) × returns (Batch 020 #98): K=0.187 — passes K but TO dead end
  MISSING LINK: ts_rank(close,5) × ts_rank(close,2) — NEVER TESTED
  ts_rank(close,2) is faster than ts_rank(close,3) (2-day ordinal ≈ binary direction signal)
  → K should be BETWEEN 0.162 and 0.187, potentially crossing the 0.164 threshold
  → CORR-safe: ts_rank(close,2) uses only close, same CORR-safe family as ts_rank(close,5)
**Next:** ts_rank(close,5)×ts_rank(close,2) at multiple decays + ts_arg_min/ts_arg_max novel operators

---

## Batch 029 — 2026-07-25
**Hypothesis:** ts_rank(close,5)×ts_rank(close,2) — the missing K intermediate between 0.162 and 0.187
**Primary focus:** Find K > 0.164 in CORR-safe territory (close-only, no intraday, no VWAP)
**Alphas:** 5 submitted (#137–#141)
**Structure:**
  - #137: rank(-ts_rank(close,5)) * rank(-ts_rank(close,2)), d=4
  - #138: rank(-ts_rank(close,5)) * rank(-ts_rank(close,2)), d=3
  - #139: rank(-ts_rank(close,4)) * rank(-ts_rank(close,2)), d=4
  - #140: rank(-ts_arg_min(close, 5)), d=5
  - #141: rank(ts_arg_max(close, 10)), d=5
**Results:** 0 PASS / 5 FAIL
**Failures:** LOW_FITNESS x4, HIGH_TURNOVER x1 (also LOW_FITNESS)

| id  | S    | F    | TO    | K     | Fail reason              |
|-----|------|------|-------|-------|--------------------------|
| 137 | 1.95 | 0.97 | 65.8% | 0.163 | LOW_FITNESS (gap = 0.03) |
| 138 | 2.01 | 0.94 | 75.0% | 0.164 | HIGH_TURNOVER            |
| 139 | 1.95 | 0.93 | 69.7% | 0.157 | LOW_FITNESS              |
| 140 | 1.46 | 0.70 | 49.2% | 0.113 | LOW_FITNESS              |
| 141 | 0.91 | 0.40 | 34.5% | 0.067 | LOW_FITNESS              |

**Key findings:**
  1. #137 at d=4: K=0.163 (ceiling confirmed again), F=0.97 — CLOSEST CORR-SAFE result in 29 batches (0.03 gap)
  2. #138 at d=3: K=0.164 — FIRST TIME a CORR-safe compound crosses K=0.163 threshold! But TO=75% kills it.
  3. Integer decay gap: d=4 gives TO=65.8% (S too low), d=3 gives TO=75% (too high). No d=3.5 in Brain.
  4. ts_arg_min/max: K=0.067–0.113, far below threshold. Dead direction.
  5. Shorter base window (ts_rank(4)×ts_rank(2), #139): K=0.157, WORSE than ts_rank(5). Keep 5d base.
**Next:** 3-factor compound: ts_rank(5) × ts_std_dev(returns,21) × ts_rank(2). GrenZ3K3 achieved K=0.169 via
  the 3-factor structure (reversal × vol × BAR). Replace BAR with ts_rank(2) → CORR-safe, K should rise to
  ~0.164-0.170, and vol amplifies reversal pushing S from 1.95 toward 2.03+ → potential F≥1.0.

---

## Batch 030 — 2026-07-25
**Hypothesis:** 3-factor vol compound — ts_rank(5) × ts_std_dev(returns,21) × ts_rank(2). Also: ts_rank(6)×ts_rank(2) marginal window variant.
**Alphas:** 5 submitted (#142–#146)
**Structure:**
  - #142: rank(-ts_rank(close,5)) * rank(ts_std_dev(returns,21)) * rank(-ts_rank(close,2)), d=4 [HIGH-VOL 3-factor]
  - #143: same as #142, d=5 [conservative decay]
  - #144: rank(-ts_rank(close,5)) * rank(-ts_std_dev(returns,21)) * rank(-ts_rank(close,2)), d=4 [LOW-VOL 3-factor]
  - #145: rank(-ts_rank(close,5)) * rank(ts_std_dev(returns,5)) * rank(-ts_rank(close,2)), d=4 [5-day vol]
  - #146: rank(-ts_rank(close,6)) * rank(-ts_rank(close,2)), d=4 [6d base window variant]
**Results:** 0 PASS / 5 FAIL
**Failures:** LOW_SHARPE + LOW_FITNESS x4, LOW_FITNESS x1 (barely missed)

| id  | S    | F    | TO    | K     | Fail reason              |
|-----|------|------|-------|-------|--------------------------|
| 142 | 0.64 | 0.30 | 47.4% | 0.104 | LOW_SHARPE + LOW_FITNESS |
| 143 | 0.57 | 0.28 | 41.1% | 0.110 | LOW_SHARPE + LOW_FITNESS |
| 144 | 0.77 | 0.34 | 49.5% | 0.097 | LOW_SHARPE + LOW_FITNESS |
| 145 | 0.76 | 0.36 | 52.6% | 0.118 | LOW_SHARPE + LOW_FITNESS |
| 146 | 1.91 | 0.98 | 62.6% | 0.165 | LOW_FITNESS (gap = 0.02) |

**Key findings:**
  1. Vol-augmented ts_rank compounds are PERMANENTLY DEAD. S collapsed from 1.95 → 0.64.
     WHY: ts_rank(close,5) has a ~5-day optimal holding period. ts_std_dev(returns,21) is a
     structural property forcing the same high-vol stocks to be held ~21 days → reversal signal
     decays but vol filter keeps positions open → K destroyed (0.163→0.104). Even ts_std_dev(5)
     failed (S=0.76). Vol factor and short-term ts_rank are fundamentally incompatible.
  2. #146 (ts_rank(6)×ts_rank(2), d=4): F=0.98, K=0.165 → 1-point improvement vs #137 (F=0.97, K=0.163)!
     Longer base window simultaneously raises K (+0.002) AND lowers TO (−3.2pp), netting F+0.01.
     TREND: each additional day in base window N gives ≈ +0.002 K, −3.2pp TO, −0.04 S.
     Extrapolating: N=8 at d=4 might reach F=1.00 (K≈0.169, TO≈56%, S≈1.83).
**Next:** Base-window sweep: ts_rank(N)×ts_rank(2) at d=4 for N=7, 8, 10, 12.
  Also: ts_rank(6)×ts_rank(2) at d=3 (TO check — might land under 70% for the 6d window).

---

## Batch 031 — 2026-07-25
**Hypothesis:** Base-window sweep: ts_rank(N)×ts_rank(2) for N=7,8,10,12 at d=4; also N=6 at d=3
**Alphas:** 5 submitted (#147–#151)
**Structure:**
  - #147: rank(-ts_rank(close,7)) * rank(-ts_rank(close,2)), d=4
  - #148: rank(-ts_rank(close,8)) * rank(-ts_rank(close,2)), d=4
  - #149: rank(-ts_rank(close,10)) * rank(-ts_rank(close,2)), d=4
  - #150: rank(-ts_rank(close,6)) * rank(-ts_rank(close,2)), d=3
  - #151: rank(-ts_rank(close,12)) * rank(-ts_rank(close,2)), d=4
**Results:** 0 PASS / 5 FAIL
**Failures:** LOW_FITNESS x4, HIGH_TURNOVER + LOW_FITNESS x1 (#150)

| id  | S    | F    | TO    | K     | Fail reason                   |
|-----|------|------|-------|-------|-------------------------------|
| 147 | 1.87 | 0.97 | 60.2% | 0.162 | LOW_FITNESS                   |
| 148 | 1.83 | 0.96 | 58.3% | 0.160 | LOW_FITNESS                   |
| 149 | 1.74 | 0.92 | 55.4% | 0.155 | LOW_FITNESS                   |
| 150 | 1.97 | 0.95 | 72.0% | 0.167 | HIGH_TURNOVER + LOW_FITNESS   |
| 151 | 1.67 | 0.89 | 53.3% | 0.151 | LOW_FITNESS                   |

**Key findings:**
  1. K PEAKED at N=6 (K=0.165) — the absolute ceiling for 2-factor ts_rank(N)×ts_rank(2) at d=4.
     N=7 onward: K falls monotonically (0.162 → 0.160 → 0.155 → 0.151). F ceiling = 0.98.
  2. N=6, d=3 (#150): K=0.167 — HIGHEST CORR-SAFE K IN 31 BATCHES. But TO=72.0% → HIGH_TURNOVER.
     If TO were 69% instead of 72%: F = 1.97×√(0.167/0.69) = 0.984 (still fails).
     Even the d=3 K boost is insufficient — S not high enough to compensate for TO>70%.
  3. The 2-factor close-only signal family is EXHAUSTED. No N or d combination gets F ≥ 1.00.
**Next:** Intraday RANGE factor as 3rd component: (high-low)/close.
  RANGE ≠ BAR: BAR is directional (close position within range), RANGE is magnitude (range width).
  CORR(RANGE, BAR) ≈ 0.1-0.3 → CORR-safe vs kqZ35qpd.
  High-range day at a price low = capitulation (selling climax) = strongest reversal candidate.
  Unlike ts_std_dev(21) which was slow/sticky, (high-low)/close changes every day → no S collapse.
  Target: ts_rank(6)×ts_rank(2)×ts_rank(range,3) at d=4 → K=0.167-0.170?, F>0.98?

---

## Batch 032 — 2026-07-25
**Hypothesis:** Intraday RANGE as 3rd factor — (high-low)/close daily range magnitude
**Alphas:** 5 submitted (#152–#156)
**Structure:**
  - #152: rank(-ts_rank(close,6)) * rank(-ts_rank(close,2)) * rank(ts_rank((high-low)/close,3)), d=4 [HIGH range, N=6]
  - #153: same, d=3
  - #154: rank(-ts_rank(close,6)) * rank(-ts_rank(close,2)) * rank(-ts_rank((high-low)/close,3)), d=4 [LOW range]
  - #155: rank(-ts_rank(close,5)) * rank(-ts_rank(close,2)) * rank(ts_rank((high-low)/close,3)), d=4 [HIGH range, N=5]
  - #156: rank(-ts_rank(close,6)) * rank(-ts_rank(close,2)) * rank(ts_rank((high-low)/close,5)), d=4 [HIGH range, 5d window]
**Results:** 0 PASS / 5 FAIL
**Failures:** HIGH_TURNOVER + LOW_FITNESS x4, LOW_FITNESS x1 (#156 only)

| id  | S    | F    | TO    | K     | Fail reason                   |
|-----|------|------|-------|-------|-------------------------------|
| 152 | 1.89 | 0.87 | 71.2% | 0.151 | HIGH_TURNOVER + LOW_FITNESS   |
| 153 | 1.90 | 0.80 | 82.0% | 0.145 | HIGH_TURNOVER + LOW_FITNESS   |
| 154 | 1.76 | 0.73 | 70.8% | 0.122 | HIGH_TURNOVER + LOW_FITNESS   |
| 155 | 1.93 | 0.87 | 73.4% | 0.149 | HIGH_TURNOVER + LOW_FITNESS   |
| 156 | 1.90 | 0.89 | 69.7% | 0.153 | LOW_FITNESS only              |

**Key findings:**
  1. Range factor REDUCES K (0.165→0.122-0.153) AND RAISES TO (62.6%→69.7-82%). Opposite of desired.
     WHY: On high-vol market days, (high-low)/close spikes for many stocks simultaneously → correlated
     portfolio rebalancing → coordinated moves reduce diversification → S drops without TO drop → K falls.
     This is the same mechanism that killed ts_std_dev, just milder.
  2. Only #156 (5-day range window) avoided HIGH_TURNOVER (TO=69.7%), but K=0.153 still far below 0.165.
  3. The range factor direction (HIGH vs LOW) has no material effect on K — structure is the same.
  4. Range as 3rd factor is PERMANENTLY CLOSED. Any range window reduces K below 0.165.
**Status after 32 batches:**
  - 2-factor close-only ceiling: K=0.165, F=0.98 (absolute, proven after 156 alphas)
  - All 3-factor extensions reduce K below 0.165 or push TO above 70%
  - BAR/OC intraday: CORR-blocked. Returns: TO dead end.
**Next:** Two novel structural directions:
  (A) Triple-window: ts_rank(6)×ts_rank(4)×ts_rank(2) — all close-based, progressive time scales
      Unlike range, these all track the same underlying signal → less correlated updates
  (B) Return-based ts_rank: ts_rank(returns,6)×ts_rank(close,2) and variants
      ts_rank(returns,N) measures return magnitude history not price level → different K structure

---

## Batch 033 — 2026-07-25
**Hypothesis:** (A) Triple-window close ts_rank(6)×ts_rank(4)×ts_rank(2); (B) Return-based ts_rank variants
**Alphas:** 5 submitted (#157–#161)
**Structure:**
  - #157: rank(-ts_rank(close,6)) * rank(-ts_rank(close,4)) * rank(-ts_rank(close,2)), d=4 [triple window]
  - #158: same, d=3
  - #159: rank(-ts_rank(returns,6)) * rank(-ts_rank(close,2)), d=4 [return primary]
  - #160: rank(-ts_rank(close,6)) * rank(-ts_rank(returns,2)), d=4 [return fast]
  - #161: rank(-ts_rank(returns,6)) * rank(-ts_rank(returns,2)), d=4 [full return-based]
**Results:** 0 PASS / 5 FAIL
**Failures:** LOW_FITNESS x1 (#157), HIGH_TURNOVER+LOW_FITNESS x4

| id  | S    | F    | TO    | K     | Fail reason                   |
|-----|------|------|-------|-------|-------------------------------|
| 157 | 1.93 | 0.99 | 62.6% | 0.165 | LOW_FITNESS (gap = 0.01!)     |
| 158 | 1.99 | 0.96 | 71.9% | 0.167 | HIGH_TURNOVER + LOW_FITNESS   |
| 159 | 1.92 | 0.75 | 90.4% | 0.138 | HIGH_TURNOVER + LOW_FITNESS   |
| 160 | 1.90 | 0.88 | 71.3% | 0.153 | HIGH_TURNOVER + LOW_FITNESS   |
| 161 | 1.55 | 0.47 | 99.0% | 0.091 | HIGH_TURNOVER + LOW_FITNESS   |

**KEY BREAKTHROUGH — #157:**
  3-factor ts_rank(6)×ts_rank(4)×ts_rank(2) at d=4: F=0.99 (+0.01 vs 2-factor), TO=62.6% UNCHANGED!
  MECHANISM: All three factors track CLOSE PRICE → correlated updates → same portfolio churn frequency
  Adding ts_rank(4) as middle window RAISES S (1.91→1.93, +0.02) without changing K or TO.
  Strong reversal candidates (at 6d AND 4d AND 2d low) have higher per-position alpha.

  S progression: 2-factor=1.91, 3-factor=1.93 (+0.02). F gap to 1.0: only 0.018 S units!
  At K=0.165, TO=62.6%, need S≥1.948. Current: S=1.93. Gap: 0.018.

**Return-based ts_rank verdict (#159-#161): PERMANENTLY CLOSED.**
  TO exploded to 71-99%: return distributions are far more volatile than price levels → rank flips daily.
  K=0.091-0.153 (far below 0.165). All return-based ts_rank variants are dead.

**Next:** 4-factor and 5-factor close-only compounds. If each factor adds +0.02 S:
  4-factor: S≈1.95 → F=1.95×√(0.165/0.626) = 1.001 → FIRST PASS CANDIDATE IN 33 BATCHES.

---

## Batch 034 — 2026-07-27
**Hypothesis:** 4-factor and 5-factor multi-window ts_rank compounds — S should keep rising with each factor
**Alphas:** 5 submitted (#162–#166)
**Structure:**
  - #162: rank(-ts_rank(6)) * rank(-ts_rank(4)) * rank(-ts_rank(3)) * rank(-ts_rank(2)), d=4 [4-factor [2,3,4,6]]
  - #163: rank(-ts_rank(6)) * rank(-ts_rank(5)) * rank(-ts_rank(4)) * rank(-ts_rank(2)), d=4 [4-factor [2,4,5,6]]
  - #164: rank(-ts_rank(8)) * rank(-ts_rank(6)) * rank(-ts_rank(4)) * rank(-ts_rank(2)), d=4 [4-factor [2,4,6,8]]
  - #165: rank(-ts_rank(6)) * rank(-ts_rank(5)) * rank(-ts_rank(4)) * rank(-ts_rank(3)) * rank(-ts_rank(2)), d=4 [5-factor]
  - #166: rank(-ts_rank(10)) * rank(-ts_rank(6)) * rank(-ts_rank(4)) * rank(-ts_rank(2)), d=4 [4-factor [2,4,6,10]]
**Results:** 0 PASS / 5 FAIL
**Failures:** LOW_FITNESS x5

| id  | S    | F    | TO    | K     | Fail reason                   |
|-----|------|------|-------|-------|-------------------------------|
| 162 | 1.92 | 0.96 | 64.1% | 0.160 | LOW_FITNESS                   |
| 163 | 1.92 | 0.98 | 61.5% | 0.160 | LOW_FITNESS                   |
| 164 | 1.87 | 0.98 | 58.4% | 0.160 | LOW_FITNESS                   |
| 165 | 1.91 | 0.96 | 62.8% | 0.159 | LOW_FITNESS                   |
| 166 | 1.83 | 0.97 | 57.2% | 0.161 | LOW_FITNESS                   |

**Key findings:**
  1. Every 4-factor and 5-factor variant: K DROPS to 0.159-0.161 (from 3-factor's 0.165). S does NOT increase.
     The 3-factor [6,4,2] at d=4 is a LOCAL OPTIMUM — the S-gain (+0.02) from 2-factor to 3-factor
     does NOT continue to 4-factor. K degrades, S stagnates. Direction permanently closed.
  2. WHY the 3-factor is special: [6,4,2] has even 2-unit spacing. The fourth window disrupts this
     structure — redundant filtering creates over-selection that dilutes signal per position.
  3. S²/TO RATIO ANALYSIS (the real driver of F = sqrt(K × S²/TO)):
     d=3 [6,2]: S²/TO = 3.8809/0.720 = 5.39 → F=0.95
     d=4 [6,2]: S²/TO = 3.6481/0.626 = 5.83 → F=0.98
     d=4 [6,4,2]: S²/TO = 3.7249/0.626 = 5.95 → F=0.99
     d=5 [6,2] (est): S²/TO ≈ 3.4225/0.532 = 6.43 → F = 1.85×√(0.165/0.532) = **1.031 → PASS!**
  4. CRITICAL MISSED DIRECTION: we never tested d=5 for ANY of the [6,2] or [6,4,2] compounds!
     As decay increases, TO drops FASTER than S (empirical: ΔTO≈−9.4pp/+1d, ΔS≈−0.06/+1d).
     The S²/TO RATIO INCREASES with higher decay → F INCREASES → d=5 should give F≥1.0!

**THE CORRECT NEXT STEP: higher-decay sweep (d=5, d=6) for the best 2-factor and 3-factor compounds.**

---

## Batch 035 — 2026-07-27
**Hypothesis:** Higher-decay sweep (d=5, d=6) — TO drops faster than S as decay increases → S²/TO ratio rises → F should rise
**Alphas:** 5 submitted (#167–#171)
**Structure:**
  - #167: rank(-ts_rank(close,6)) * rank(-ts_rank(close,4)) * rank(-ts_rank(close,2)), d=5 [3-factor d=5]
  - #168: rank(-ts_rank(close,6)) * rank(-ts_rank(close,2)), d=5 [2-factor [6,2] d=5]
  - #169: rank(-ts_rank(close,5)) * rank(-ts_rank(close,2)), d=5 [2-factor [5,2] d=5]
  - #170: rank(-ts_rank(close,6)) * rank(-ts_rank(close,4)) * rank(-ts_rank(close,2)), d=6 [3-factor d=6]
  - #171: rank(-ts_rank(close,6)) * rank(-ts_rank(close,2)), d=6 [2-factor [6,2] d=6]
**Results:** 0 PASS / 5 FAIL
**Failures:** LOW_FITNESS x5

| id  | S    | F    | TO    | K     | Fail reason     |
|-----|------|------|-------|-------|-----------------|
| 167 | 1.86 | 0.99 | 56.2% | 0.159 | LOW_FITNESS     |
| 168 | 1.84 | 0.98 | 56.2% | 0.160 | LOW_FITNESS     |
| 169 | 1.88 | 0.98 | 59.1% | 0.161 | LOW_FITNESS     |
| 170 | 1.78 | 0.97 | 51.3% | 0.152 | LOW_FITNESS     |
| 171 | 1.75 | 0.96 | 51.3% | 0.154 | LOW_FITNESS     |

**KEY FINDING — K IS DECAY-DEPENDENT:**
  K decreases with every additional decay unit above d=4:
    d=3: K=0.167 (HIGH_TURNOVER)
    d=4: K=0.165 (PEAK — optimal decay for this signal family)
    d=5: K=0.159-0.161 (↓ 0.006 per +1 decay)
    d=6: K=0.152-0.154 (↓ 0.006 more)

  WHY F IS INVARIANT TO DECAY (d=4 → d=5):
    S²/TO gains: 1.86²/0.562 = 6.16 vs 1.93²/0.626 = 5.95 → +3.5%
    K loss: 0.159/0.165 = 0.964 → -3.6%
    Net: F_d5 = F_d4 × √(0.964 × 1.035) = F_d4 × √(0.998) ≈ F_d4 ✓
    The effects CANCEL EXACTLY. F=0.99 at both d=4 and d=5 for the 3-factor.

  WHY K DECREASES WITH HIGHER DECAY:
    The reversal alpha peaks within 1-2 days and decays as the stock mean-reverts.
    At d=4: mostly capturing the peak reversal window.
    At d=5: holding a 5th day where alpha has already mostly reverted → diminishing returns
    per unit of TO → effective K decreases by ~0.006 per +1 decay unit.

  At d=6, K drops FASTER than S²/TO rises → F decreases to 0.96-0.97.

**FINAL VERDICT ON DECAY DIRECTION: CLOSED.**
  The F=0.99 ceiling is proven across ALL decay values for this signal family:
  d=3: blocked by HIGH_TURNOVER
  d=4: F=0.99 (peak achievable)
  d=5: F=0.99 (K decrease cancels S²/TO gain — SAME F!)
  d=6: F=0.96-0.97 (K drops faster)
  No integer decay value gives F≥1.0 for the 3-factor [6,4,2] or any 2-factor compound.

**STATUS AFTER 35 BATCHES, 171 ALPHAS:**
  The close-price signal space is empirically exhausted.
  - Every decay tested: F ceiling = 0.99
  - Every window count (2-factor, 3-factor, 4-factor, 5-factor): F ceiling ≤ 0.99
  - Every data type (vol, range, returns, fundamentals, news, ts_corr, volume): K<0.165 or CORR>0.7
  Remaining unexplored: ts_zscore normalization, sum aggregation, INDUSTRY neutralization.
**Next:** Batch 036 — final structural variants: ts_zscore triple, sum aggregation, INDUSTRY neutralization

---

## Batch 036 — 2026-07-27
**Hypothesis:** Final structural variants: (A) ts_zscore normalization, (B) sum aggregation, (C) raw product, (D/E) INDUSTRY/SECTOR neutralization
**Alphas:** 5 submitted (#172–#176)
**Structure:**
  - #172: rank(-ts_zscore(close,6)) * rank(-ts_zscore(close,4)) * rank(-ts_zscore(close,2)), d=4 [ts_zscore SUBINDUSTRY]
  - #173: rank(-(ts_rank(close,6)+ts_rank(close,4)+ts_rank(close,2))), d=4 [sum-of-ranks SUBINDUSTRY]
  - #174: rank(-(ts_rank(close,6)*ts_rank(close,4)*ts_rank(close,2))), d=4 [raw product SUBINDUSTRY]
  - #175: rank(-ts_rank(close,6)) * rank(-ts_rank(close,4)) * rank(-ts_rank(close,2)), d=4, INDUSTRY
  - #176: rank(-ts_rank(close,6)) * rank(-ts_rank(close,4)) * rank(-ts_rank(close,2)), d=4, SECTOR
**Results:** 1 IS-PASS / 4 FAIL

| id  | S    | F    | TO     | K     | Result                                        |
|-----|------|------|--------|-------|-----------------------------------------------|
| 172 | 2.13 | 0.86 | 106.6% | 0.174 | FAIL: HIGH_TURNOVER + LOW_FITNESS             |
| 173 | 1.86 | 0.96 |  60.5% | 0.161 | FAIL: LOW_FITNESS                             |
| 174 | 1.86 | 0.86 |  69.6% | 0.149 | FAIL: LOW_FITNESS                             |
| 175 | 1.85 | 1.00 |  61.9% | 0.181 | IS PASS → SELF_CORR=0.916 > 0.7 → BLOCKED   |
| 176 | 1.71 | 0.96 |  61.2% | 0.193 | FAIL: LOW_FITNESS                             |

**CRITICAL FINDING 1 — K varies by neutralization level:**
  SUBINDUSTRY: K=0.165, S=1.93, F=0.99 (ceiling we've been at)
  INDUSTRY:    K=0.181, S=1.85, F=1.00 ← FIRST IS-PASS IN 37 BATCHES
  SECTOR:      K=0.193, S=1.71, F=0.96 ← K still rising but S drops too fast

  WHY: coarser neutralization → fewer comparison groups → higher per-position alpha efficiency
  (fewer independent clusters → each position "concentrates" more factor exposure → K↑).
  S decreases because broader groups create noisier within-group signal quality.
  The crossover: INDUSTRY is the optimal trade-off (K rise > S drop). At SECTOR, S drops too fast.

  For F=1.0 at INDUSTRY, need S≥sqrt(0.619/0.181)=1.850. Actual S=1.85. EXACTLY at threshold.

**CRITICAL FINDING 2 — INDUSTRY IS PASS blocked by SELF_CORR=0.916:**
  The INDUSTRY triple is structurally correlated with the portfolio's reversal alpha (GrenZ3K3).
  At SUBINDUSTRY: our triple has CORR<0.7 with GrenZ3K3 (confirmed CORR-safe).
  At INDUSTRY: CORR=0.916. WHY:
    - INDUSTRY neutralization captures broader reversal patterns
    - GrenZ3K3 (SUBINDUSTRY reversal) is a SUBCOMPONENT of any INDUSTRY-level reversal signal
    - The INDUSTRY signal = SUBINDUSTRY component (≈GrenZ3K3) + inter-subindustry component
    - The GrenZ3K3-aligned component dominates → CORR=0.916
  Any close-price reversal signal at INDUSTRY will have the same structural CORR issue.
  INDUSTRY direction CLOSED.

**CRITICAL FINDING 3 — ts_zscore achieves K=0.174 and S=2.13 (HIGHEST-EVER CORR-SAFE S):**
  ts_zscore selects stocks with EXTREME SD deviations (more extreme than ordinal ts_rank).
  Stronger per-position alpha → higher S (2.13 vs 1.93 for ts_rank).
  But: z-scores update more dramatically day-to-day → TO=106.6% at d=4 (kills it).
  THE KEY INSIGHT: if K doesn't decay as fast for ts_zscore as for ts_rank (−0.006/d),
  higher decay (d=8+) might achieve both TO<70% AND F≥1.0.
  ts_zscore's extreme-deviation alpha might PERSIST LONGER (5-8 days vs ts_rank's 2-4 days).

**Aggregation comparison:**
  - Product (ranked): K=0.165 (current best)
  - Sum (unranked ts_ranks): K=0.161 (−0.004)
  - Raw product (no individual rank): K=0.149 (−0.016)
  VERDICT: the individual rank() wrappers around each factor are essential.
  Product > Sum > Raw product. Current approach (ranked product) is optimal.

**INDUSTRY CORR BYPASS — mathematically impossible:**
  10% Sharpe bypass requires S ≥ 1.10 × max_portfolio_S = 1.10 × 2.07 = 2.28.
  Our S=1.85 at INDUSTRY → far below 2.28. No CORR bypass possible.

**Next:** ts_zscore triple [6,4,2] at SUBINDUSTRY with HIGHER DECAY (d=6, d=7, d=8, d=10).
  The goal: find d where TO drops below 70% AND K stays near 0.174 → F≥1.0.

---

## Batch 037 — 2026-07-27
**Hypothesis:** ts_zscore triple [6,4,2] — does higher decay reduce TO below 70% while K stays near 0.174?
**Alphas:** 5 submitted (#177–#181)
**Structure:**
  - #177: rank(-ts_zscore(close,6)) * rank(-ts_zscore(close,4)) * rank(-ts_zscore(close,2)), d=6
  - #178: same, d=7
  - #179: same, d=8
  - #180: same, d=10
  - #181: rank(-ts_zscore(close,6)) * rank(-ts_zscore(close,2)), d=8 [2-factor baseline]
**Results:** 0 PASS / 5 FAIL
**Failures:** HIGH_TURNOVER + LOW_FITNESS x5

| id  | S    | F    | TO     | K     | Fail reason                    |
|-----|------|------|--------|-------|--------------------------------|
| 177 | 2.09 | 0.83 | 103.2% | 0.163 | HIGH_TURNOVER + LOW_FITNESS    |
| 178 | 2.07 | 0.82 | 102.3% | 0.161 | HIGH_TURNOVER + LOW_FITNESS    |
| 179 | 2.07 | 0.81 | 101.7% | 0.156 | HIGH_TURNOVER + LOW_FITNESS    |
| 180 | 2.05 | 0.79 | 100.9% | 0.150 | HIGH_TURNOVER + LOW_FITNESS    |
| 181 | 2.00 | 0.80 | 100.0% | 0.160 | HIGH_TURNOVER + LOW_FITNESS    |

**CRITICAL FINDING: ts_zscore TO is STRUCTURALLY INVARIANT TO DECAY.**
  TO across d=4 to d=10: 107%, 103%, 102%, 102%, 101% — only 5.7pp drop over 6 decay units!
  Compare: ts_rank drops ~9.4pp per +1 decay unit.

  WHY: ts_rank changes smoothly (one new close enters N-day window → rank shifts gradually → low TO).
  ts_zscore can spike from z=−0.5 to z=−3 in a single day whenever a large return occurs,
  causing extreme daily portfolio reshuffling that exponential decay CANNOT smooth out.
  No decay value can reduce ts_zscore TO below ~70%. The TO is structural, not a decay artifact.

  Furthermore: K ALSO DECREASES with higher decay (0.174→0.163→0.161→0.156→0.150),
  meaning F = S×√(K/TO) DECREASES monotonically: 0.86→0.83→0.82→0.81→0.79.
  Higher decay makes ts_zscore WORSE, not better.

**ts_zscore direction: PERMANENTLY CLOSED.**
  The signal requires D≈50+ to get TO below 70%, by which point S≈0 and K≈0.

==============================================================================
**SEARCH EXHAUSTED — FINAL STATUS AFTER 37 BATCHES, 181 ALPHAS**
==============================================================================

  | Direction                          | Final result     | Root cause                        |
  |------------------------------------|------------------|-----------------------------------|
  | ts_rank close compounds SUBINDUSTRY| F=0.99 ceiling   | K=0.165, need S=1.948, have 1.93  |
  | Higher decay (d=5, d=6) ts_rank    | F stays at 0.99  | K decreases as S²/TO improves     |
  | 4-factor / 5-factor compounds      | F=0.96-0.98      | K drops to 0.159-0.161            |
  | Vol / range / returns factors      | K<0.165 or TO>70%| All variants confirmed dead       |
  | INDUSTRY neutralization            | IS PASS, CORR=0.916| Structural CORR with GrenZ3K3   |
  | SECTOR neutralization              | F=0.96           | S drops faster than K rises       |
  | ts_zscore at any decay             | TO≈100% always   | Z-score spikes every day          |
  | Fundamentals, news, ts_corr, vol   | K<0.10           | Slow signals, K too low           |

  The mathematical constraint (proven empirically over 181 alphas):
  For close-only CORR-safe signals at SUBINDUSTRY: K≤0.165 (hard ceiling at d=4).
  For F=1.0 at K=0.165, TO=62.6%: need S=1.948. Best achieved: S=1.93 (gap=0.018).
  This gap cannot be closed by any decay, window count, or operator combination tested.

  The 3-alpha USA portfolio (le36RxeO, GrenZ3K3, kqZ35qpd) is the final result.

---

## Batch 038 — 2026-07-27
**Hypothesis:** New Brain data fields — Social Media fast_d1 (daily sentiment) + Model derivatives (composite score changes)
**Alphas:** 4 simulated / 1 ERROR (#182–#186)
**Structure:**
  - #182: rank(snt_buzz_fast_d1), d=4 SUBINDUSTRY
  - #183: rank(snt_buzz_fast_d1) * rank(-ts_rank(close,6)) * rank(-ts_rank(close,2)), d=4 SUBINDUSTRY
  - #184: rank(-scl12_sentvec), d=4 SUBINDUSTRY → **ERROR: "Operator multiply does not support event inputs"**
  - #185: rank(relative_valuation_rank_derivative), d=5 SUBINDUSTRY
  - #186: rank(analyst_revision_rank_derivative) * rank(-ts_rank(close,6)), d=5 SUBINDUSTRY
**Results:** 0 PASS / 4 FAIL / 1 ERROR
**Failures:** LOW_SHARPE + LOW_FITNESS x4, 1 API error

| id  | S     | F     | TO%   | Fail reason                                        |
|-----|-------|-------|-------|----------------------------------------------------|
| 182 | -0.17 | -0.02 | 45.5  | LOW_SHARPE + LOW_FITNESS (direction WRONG)         |
| 183 | 1.04  | 0.35  | 57.2  | LOW_SHARPE + LOW_FITNESS (buzz dilutes ts_rank)    |
| 184 | —     | —     | —     | ERROR: scl12_sentvec is EVENT type, rank(-x) fails |
| 185 | -0.87 | -0.60 | 2.2   | LOW_SHARPE (TO=2.2% → quarterly updates, not daily)|
| 186 | 0.53  | 0.21  | 29.5  | LOW_SHARPE + LOW_FITNESS (analyst derivative slow) |

**3 decisive findings:**

1. **snt_buzz_fast_d1 direction WRONG**: S=-0.17 standalone.
   Momentum direction (rank(-snt_buzz_fast_d1)) would give ≈+0.17 — still too weak to be useful.
   #183 compound: snt_buzz factor DILUTED S from expected 1.93 → 1.04 (buzz actively hurts).
   Social media BUZZ signal has near-zero predictive power in either direction.

2. **Model derivatives = QUARTERLY, not daily**: TO=2.2% for #185 confirms signal changes only
   ~10× per year (every 45 days). Not price-driven daily updates as hypothesized.
   Even direction is wrong (S=-0.87). Entire Model derivative direction permanently dead.

3. **scl12_sentvec = EVENT type field**: Brain's `-` operator → internal `multiply(-1, x)` →
   fails with "Operator multiply does not support event inputs". Fix: rank(scl12_sentvec) without negation.

**Next:** ts_arg_min operator (never tested) + pre-session price data (nws12_prez_eodclose) + scl12 fix

---

## Batch 039 — 2026-07-27
**Hypothesis:** ts_arg_min new operator (recency of minimum) + pre-session price data (nws12_prez) + scl12 fix
**Alphas:** 2 simulated / 3 ERROR (#187–#191)
**Structure:**
  - #187: rank(-ts_arg_min(close,10)) * rank(-ts_rank(close,10)) * rank(-ts_rank(close,2)), d=4 SUBINDUSTRY
  - #188: rank(-ts_arg_min(close,10)) * rank(-ts_arg_min(close,5)), d=4 SUBINDUSTRY
  - #189: rank(scl12_sentvec) → **ERROR: "Operator rank does not support event inputs"**
  - #190: rank(-ts_rank(nws12_prez_eodclose,6)) → **ERROR: "Operator ts_rank does not support event inputs"**
  - #191: rank(-ts_rank(nws12_prez_eodclose,6)) * rank(-ts_rank(close,6)) * rank(-ts_rank(close,2)) → same ERROR
**Results:** 0 PASS / 2 FAIL / 3 ERROR
**Failures:** LOW_FITNESS x2, EVENT_TYPE errors x3

| id  | S     | F     | TO%   | K      | Fail reason                              |
|-----|-------|-------|-------|--------|------------------------------------------|
| 187 | 1.57  | 0.85  | 46.2  | 0.135  | LOW_FITNESS (K < 0.165)                  |
| 188 | 1.39  | 0.72  | 41.8  | 0.112  | LOW_FITNESS (K << 0.165)                 |
| 189 | —     | —     | —     | —      | ERROR: scl12_sentvec EVENT type, rank fails |
| 190 | —     | —     | —     | —      | ERROR: nws12_prez_eodclose EVENT type     |
| 191 | —     | —     | —     | —      | ERROR: same                              |

**3 decisive findings:**

1. **ts_arg_min has LOWER K than ts_rank**: K=0.112-0.135 vs ts_rank's K=0.165.
   F=1.0 at K=0.135 requires S=1.847 (actual S=1.57). Far from achievable.
   ts_arg_min direction permanently dead.

2. **EVENT type restriction is broader than expected**: rank() ITSELF fails on event inputs,
   not just multiply. scl12_sentvec and nws12_prez_eodclose are both EVENT type.
   Fix: use days_from_last_change(x) — the designated operator for event/discrete data.
   Output is a continuous integer (days since last change) → rank() works on it.

3. **39 batches, 191 alphas: MARKET neutralization completely untested.**
   Tested: SUBINDUSTRY (K=0.165, F=0.99), INDUSTRY (K=0.181, SELF_CORR blocked), SECTOR (K=0.193, S too low).
   MARKET neutral may have different K AND lower SELF_CORR with existing SUBINDUSTRY portfolio.

**Next:** MARKET neutralization triple (K probe) + days_from_last_change(scl12) + cross-sectional ts_delta

---

## Batch 040 — 2026-07-27
**Hypothesis:** MARKET neutralization (never tested) — might give K>0.165 AND SELF_CORR<0.7 with SUBINDUSTRY portfolio
**Alphas:** 3 simulated / 2 ERROR (#189–#193, IDs restarted after CSV sync)
**Structure:**
  - #189: triple ts_rank [6,4,2], d=4, MARKET
  - #190: triple ts_rank [6,4,2], d=6, MARKET
  - #191: single ts_rank [6], d=4, MARKET
  - #192: rank(-days_from_last_change(scl12_sentvec)) → **ERROR: "does not support event inputs"**
  - #193: rank(-ts_delta(log(close),5)) → **ERROR: "Incompatible unit: log requires Unit[], found Unit[CSPrice:1]"**
**Results:** 0 PASS / 3 FAIL / 2 ERROR
**Failures:** LOW_FITNESS x3

| id  | S     | F     | TO%   | K      | Fail reason                               |
|-----|-------|-------|-------|--------|-------------------------------------------|
| 189 | 1.56  | 0.93  | 60.5  | 0.215  | LOW_FITNESS — S too low despite high K    |
| 190 | 1.35  | 0.83  | 50.4  | 0.190  | LOW_FITNESS                               |
| 191 | 1.38  | 0.87  | 49.6  | 0.197  | LOW_FITNESS — single factor               |
| 192 | —     | —     | —     | —      | ERROR: days_from_last_change also fails on events |
| 193 | —     | —     | —     | —      | ERROR: log(CSPrice unit) invalid in Brain |

**2 decisive findings:**

1. **MARKET K=0.215 but S=1.56 → F=0.93. Direction dead.**
   MARKET neutralization has higher K than SUBINDUSTRY (0.215 > 0.165) but S collapses:
   without industry grouping, cross-market reversal mixes sector rotation noise with true
   reversal → Sharpe drops from 1.93 to 1.56 (-19%). Net effect: F worse than SUBINDUSTRY.
   All MARKET tests give F<0.93. Direction permanently closed.

2. **log(close) unit error**: Brain CSPrice unit system — log() requires dimensionless input.
   Fix: use ts_delay(close,5)/close (price ratio = dimensionless). Also: days_from_last_change
   is the last remaining event operator, but ALSO fails on event inputs. scl12 inaccessible.

**K hierarchy COMPLETE (all neutralization levels tested):**
  | Neutralization | K     | S    | F    | Status                |
  |----------------|-------|------|------|-----------------------|
  | SUBINDUSTRY    | 0.165 | 1.93 | 0.99 | F ceiling just below 1.0 |
  | INDUSTRY       | 0.181 | 1.85 | 1.00 | SELF_CORR=0.916 blocked  |
  | SECTOR         | 0.193 | 1.71 | 0.96 | S drops too fast      |
  | MARKET         | 0.215 | 1.56 | 0.93 | S collapses           |
  K rises with coarser neutralization but S falls faster. No neutralization level achieves F≥1.0 with CORR<0.7.

**OPERATORS NOT YET USED (from brain_operators.csv):**
  ts_target_tvr_decay, hump, ts_quantile — these directly control TO or reshape the signal.
  ts_target_tvr_decay is the most promising: directly targets TO=55% → F≈1.03 (if S holds).

**Next:** ts_target_tvr_decay + hump + ts_quantile + fixed cross-sectional 5-day reversal

---

## Batch 041 — 2026-07-27
**Hypothesis:** TO-reduction operators (ts_target_tvr_decay, hump) + ts_quantile Gaussian + cross-sectional reversal
**Alphas:** 1 simulated / 4 ERROR (#192–#196)
**Structure:**
  - #192-193: ts_target_tvr_decay(triple, 0, 1, 0.55/0.50) → **ERROR: "inaccessible or unknown operator"**
  - #194: hump(triple, 0.01) → **ERROR: "2 inputs, should be exactly 1"**
  - #195: rank(-ts_quantile(close,6,"gaussian")) → **ERROR: "index 2 must be expression" (string not accepted)**
  - #196: rank(ts_delay(close,5)/close - 1), d=4 SUBINDUSTRY: S=1.24, F=0.74, TO=39.6%
**Results:** 0 PASS / 1 FAIL / 4 ERROR
**Operator discoveries (confirmed inaccessible/wrong syntax in FastExpr):**
  - ts_target_tvr_decay: NOT available in FastExpr simulation mode. CONFIRMED DEAD.
  - hump: accepts 1 argument only (no threshold parameter in FastExpr). Fix: hump(x).
  - ts_quantile: driver string not accepted. Fix: ts_quantile(x, d) — no 3rd argument.
  - #196: K=0.141, S=1.24 → cross-sectional 5-day return reversal weaker than ts_rank. Dead.
**KEY INSIGHT from 14 PASS alpha analysis:**
  ALL pass alphas use intraday fields: open, high, low, volume, returns, BAR.
  ts_rank(open,5) standalone: K=0.112 (too low). ts_rank(high,5) standalone: K=0.132 (too low).
  ts_rank(low, ...) triple: NEVER tested in 41 batches! LOW captures intraday selling pressure.
  le36RxeO NOT in alpha_results.csv → external alpha (likely VWAP-based from early batches).
**Next:** ts_rank(low) triple (never tested) + hump(x) (1 arg fixed) + ts_decay_linear

---

## Batch 042 — 2026-07-27
**Hypothesis:** ts_rank(low) triple [K/CORR probe] + intraday hybrid (low×close, open×close) + TO-reduction operators (hump, ts_decay_linear)
**Alphas:** 5 submitted (#197–#201)
**Structure:**
  - #197: rank(-ts_rank(low,6)) * rank(-ts_rank(low,4)) * rank(-ts_rank(low,2)), d=4 SUBINDUSTRY [pure low triple]
  - #198: rank(-ts_rank(low,6)) * rank(-ts_rank(close,4)) * rank(-ts_rank(close,2)), d=4 SUBINDUSTRY [low+close hybrid]
  - #199: hump(rank(-ts_rank(close,6)) * rank(-ts_rank(close,4)) * rank(-ts_rank(close,2))), d=4 SUBINDUSTRY [hump fixed 1-arg]
  - #200: rank(ts_decay_linear(rank(-ts_rank(close,6))*rank(-ts_rank(close,4))*rank(-ts_rank(close,2)),5)), d=4 SUBINDUSTRY [linear smoothing]
  - #201: rank(-ts_rank(open,6)) * rank(-ts_rank(close,4)) * rank(-ts_rank(close,2)), d=4 SUBINDUSTRY [open+close hybrid]
**Results:** 0 final PASS / 5 FAIL (2× IS PASS blocked by SELF_CORR)

| id  | S    | F    | TO    | K     | Result                                        |
|-----|------|------|-------|-------|-----------------------------------------------|
| 197 | 1.71 | 0.82 | 61.6% | 0.142 | FAIL: LOW_FITNESS (K < 0.165)                 |
| 198 | 1.90 | 1.01 | 59.1% | 0.167 | IS PASS → SELF_CORR=0.92 → BLOCKED           |
| 199 | 0.11 | 0.02 |  1.4% | 0.000 | FAIL: hump default=0.01 kills all trading     |
| 200 | 1.40 | 0.76 | 38.1% | 0.112 | FAIL: LOW_FITNESS (linear smoothing kills K)  |
| 201 | 1.91 | 1.04 | 55.6% | 0.165 | IS PASS → SELF_CORR=0.9027 → BLOCKED         |

**5 decisive findings:**

1. **ts_rank(low) triple: K=0.142, far below ceiling.** LOW price has lower signal efficiency than CLOSE.
   WHY: intraday lows are "spike" events (stop-loss triggers) that revert within hours, not days.
   ts_rank of intraday lows has less predictive power for multi-day reversal than close-based ts_rank.
   Direction permanently dead.

2. **TWO IS PASSES (#198, #201) — both blocked by SELF_CORR.** K=0.165-0.167 confirms hybrid approach
   works mechanically. The low×close hybrid (#198, K=0.167) and open×close hybrid (#201, K=0.165)
   both achieve F≥1.0. But SELF_CORR=0.9027 and 0.92 → structurally correlated with portfolio.

3. **SELF_CORR wall is structural at d≤5.** Every signal that achieves F≥1.0 at d≤5 (SUBINDUSTRY)
   has SELF_CORR≥0.87. Root cause: all reversal signals at d≤5 buy the same "multi-day loser" stocks.
   The only confirmed CORR-safe level is d=6 for OC signals (#106: SELF_CORR<0.7, F=0.94).

4. **hump(x) with default threshold=0.01 is unusable.** TO drops from 62.6% to 1.4% — the 1% dead-band
   cancels virtually all position changes. S=0.11 (near zero). hump is permanently closed as a TO tool.

5. **ts_decay_linear destroys K (0.165→0.112).** Linear smoothing creates lag in the reversal signal →
   positions held past the optimal reversal window → effective K collapses by 32%. Dead direction.

**CRITICAL INSIGHT — CORR-SAFE REGIME:**
  - d≤5: any reversal signal achieving F≥1.0 has SELF_CORR≥0.87 (structural, proven over 30+ batches)
  - d=6 OC signals: confirmed SELF_CORR<0.7 for ts_mean(OC,5) (#106, F=0.94)
  - UNTESTED at d=6: ts_mean(OC,3) [d=5 F=1.09] and ts_mean(OC,4) [d=5 F=1.03]
  - Key question: do shorter OC windows (3, 4 days) maintain CORR<0.7 at d=6 AND achieve F≥1.0?
  - Estimated K for OC(3) at d=6: ~0.175-0.182 (extrapolating from d=5 K=0.182 with -0.006/decay)
  - Estimated F for OC(3) at d=6: S≈1.69, TO≈44%, F≈1.07 → POTENTIAL PASS + CORR-SAFE

**Next:** Window sweep of ts_mean(OC,N) at d=6 for N=2,3,4 — find the F≥1.0 window in the CORR-safe zone.

---

## Batch 043 — 2026-07-27
**Hypothesis:** OC window sweep at d=6 — shorter windows (2d, 4d, 3d) at the previously CORR-safe d=6 level should achieve F≥1.0 while maintaining CORR<0.7
**Alphas:** 5 submitted (#202–#206)
**Structure:**
  - #202: rank(ts_mean(-(close-open)/open, 3)), d=6, SUBINDUSTRY [OC 3-day avg]
  - #203: rank(ts_mean(-(close-open)/open, 4)), d=6, SUBINDUSTRY [OC 4-day avg]
  - #204: rank(ts_mean(-(close-open)/open, 2)), d=6, SUBINDUSTRY [OC 2-day avg]
  - #205: rank(ts_mean(-(close-open)/open, 3)) * rank(-volume/adv20), d=6, SUBINDUSTRY [OC×quiet-vol]
  - #206: rank(ts_mean(-(close-open)/open, 3)), d=6, INDUSTRY [OC 3-day INDUSTRY neutralization]
**Results:** 0 final PASS / 5 FAIL (4× IS PASS, all blocked by SELF_CORR)

| id  | S    | F    | TO    | K     | Result                                         |
|-----|------|------|-------|-------|------------------------------------------------|
| 202 | 1.72 | 1.09 | 43.7% | 0.175 | IS PASS → SELF_CORR=0.8674 → BLOCKED          |
| 203 | 1.58 | 1.02 | 38.2% | 0.159 | IS PASS → SELF_CORR=0.8591 → BLOCKED          |
| 204 | 1.81 | 1.09 | 52.4% | 0.190 | IS PASS → SELF_CORR=0.8679 → BLOCKED          |
| 205 | 0.89 | 0.35 | 43.5% | 0.067 | FAIL: LOW_SHARPE, LOW_FITNESS (vol kills signal)|
| 206 | 1.62 | 1.07 | 43.6% | 0.190 | IS PASS → SELF_CORR=0.8609 → BLOCKED          |

**CRITICAL FINDING — ROOT CAUSE OF CORR SHIFT:**
  Batch 022 #106 (ts_mean(OC,5) d=6): SELF_CORR < 0.7 → CORR-SAFE.
  Batch 043 #202 (ts_mean(OC,3) d=6): SELF_CORR = 0.8674 → BLOCKED.
  WHY THE CHANGE: kqZ35qpd was added to portfolio AFTER Batch 022.
  kqZ35qpd = rank(-pv13_custretsig_retsig) × rank(-(2*close-high-low)/(high-low))
  BAR = (2*close-high-low)/(high-low): low when close < midpoint of day's range = same condition as OC decline.
  OC reversal and BAR share the SAME underlying price event (intraday selling pressure).
  kqZ35qpd's BAR component creates direct structural CORR with ALL OC signals.
  Result: d=6 is no longer CORR-safe with a 3-alpha portfolio that includes kqZ35qpd.

**SELF_CORR pattern across Batch 043:**
  OC(2) d=6: CORR=0.8679 | OC(3) d=6: CORR=0.8674 | OC(4) d=6: CORR=0.8591
  OC(3) d=6 INDUSTRY: CORR=0.8609
  ALL cluster at 0.859-0.868 regardless of window or neutralization → STRUCTURAL wall.
  The 10% Sharpe bypass needs S≥1.10×portfolio_max_S. Our best S=1.81 vs needed ~2.28. Impossible.

**K values notable:**
  OC(2): K=0.190, OC(3): K=0.175, OC(4): K=0.159 — shorter window → higher K (consistent pattern).
  INDUSTRY: K=0.190 (same as OC(2) SUBINDUSTRY — neutralization and window both affect K equally).
  Quiet-volume compound: K=0.067 — volume modifier destroys OC signal efficiency (same as prior tests).

**CONCLUSION: OC/intraday reversal family PERMANENTLY CLOSED.**
  The portfolio now contains 3 reversal alphas (all buy intraday/multi-day losers).
  ANY reversal signal — regardless of window, decay, neutralization, or compound structure — will
  have SELF_CORR≥0.85 with this portfolio because it buys the same "multi-day loser" cohort.
  The only viable 4th alpha must use a DIFFERENT MECHANISM that buys DIFFERENT stocks.

**Next:** Momentum signals (buy multi-day WINNERS = opposite of portfolio) + momentum×reversal hybrids.
  Momentum is naturally anti-correlated with a reversal portfolio → expected CORR=0.1-0.4.
  Brain momentum at SUBINDUSTRY: TO likely 5-15% → F=S×√(K/TO) achievable even with lower K.

---

## Batch 044 — 2026-07-27
**Hypothesis:** Momentum (medium/long-term) — buy multi-day winners as orthogonal signal to reversal portfolio
**Alphas:** 5 submitted (#207–#211)
**Structure:**
  - #207: rank(close/ts_delay(close,252)), d=2, SUBINDUSTRY [12-month momentum]
  - #208: rank(ts_delay(close,21)/ts_delay(close,252)), d=2, SUBINDUSTRY [11-month r12_2]
  - #209: rank(close/ts_delay(close,126)), d=2, SUBINDUSTRY [6-month momentum]
  - #210: rank(ts_mean(-(close-open)/open,3)) * rank(close/ts_delay(close,252)), d=2, SUBINDUSTRY [OC×momentum compound]
  - #211: rank(close/ts_delay(close,63)), d=2, SUBINDUSTRY [3-month momentum]
**Results:** 0 PASS / 5 FAIL

| id  | S     | F     | TO    | K     | Fail reason                          |
|-----|-------|-------|-------|-------|--------------------------------------|
| 207 | -0.09 | -0.03 | 6.6%  | 0.007 | LOW_SHARPE, LOW_FITNESS, LOW_SUB_UNIVERSE_SHARPE |
| 208 | +0.04 | +0.01 | 7.0%  | 0.004 | LOW_SHARPE, LOW_FITNESS, LOW_SUB_UNIVERSE_SHARPE |
| 209 | -0.22 | -0.11 | 9.2%  | 0.023 | LOW_SHARPE, LOW_FITNESS, LOW_SUB_UNIVERSE_SHARPE |
| 210 | +0.62 | +0.26 | 45.5% | 0.080 | LOW_SHARPE, LOW_FITNESS              |
| 211 | -0.69 | -0.60 | 12.9% | 0.097 | LOW_SHARPE, LOW_FITNESS, LOW_SUB_UNIVERSE_SHARPE |

**DECISIVE FINDING: MOMENTUM IS DEAD WITHIN SUBINDUSTRY NEUTRALIZATION.**
  S≈0 or S<0 across ALL windows (3-12 month momentum). Confirmed independently — consistent with
  prior research (another pipeline test: ts_rank(close,252) momentum → S=-0.23 reverse direction).
  WHY: SUBINDUSTRY neutralization compares stocks within the same ~20-50 stock sub-industry group.
  At this fine-grained grouping, ALL intra-sub-industry price effects are REVERSAL-dominated:
    3m momentum: S=-0.69 → 3m reversal S=+0.69
    6m momentum: S=-0.22 → 6m reversal S=+0.22
    12m momentum: S=-0.09 → 12m reversal S=+0.09
  Momentum (buy winners) is consistently the WRONG direction at any window in this universe.
  SUBINDUSTRY neutralization removes cross-sector effects → only within-industry mean reversion remains.

**KEY INSIGHT — REVERSAL CONTINUUM:**
  S decays monotonically with window: 5d(1.93) >> 63d(0.69) > 126d(0.22) > 252d(0.09)
  Reversal exists at ALL timescales, strongest at shortest windows.
  CORR of 63d reversal with portfolio (1-5d reversal): theoretically lower (different stock cohort).
  But S(63d reversal)=0.69 is weak. Need K≥0.15 at TO≤7% for F=1.0 — uncertain if achievable.
  Better direction: non-price information (options market) is orthogonal to price reversal by construction.

**STRATEGIC PIVOT: docs/archive/research_log.md reveals proven options signals:**
  From prior research (246 batches, 48 alphas submitted), OPTIONS DATA was highly effective:
  - IV skew term structure (#13 Spectacular): implied_volatility_mean_skew_60 - _90
  - PCR long-term (#9, #15, #30 Good): pcr_oi_270 (put-call OI ratio at 270d maturity)
  - forward_price_30 / close - 1 (completely untested, high-value candidate)
  Options signals have near-zero CORR with price reversal portfolio → natural orthogonal direction.

**Next:** Options market data — IV skew term structure, PCR, forward_price_30. Completely different information layer from price action. Expected SELF_CORR = 0.1-0.3 with price-reversal portfolio.

---

## Batch 045 — 2026-07-27
**Hypothesis:** Options market signals (IV skew, PCR, forward_price_30) — orthogonal information layer, proven in prior research
**Alphas:** 5 submitted (#212–#216)
**Structure:**
  - #212: rank(ts_backfill(IV_skew_60,1) - ts_backfill(IV_skew_90,1)), d=2, SUBINDUSTRY [IV skew term structure]
  - #213: rank(ts_backfill(pcr_oi_270,5)), d=4, SUBINDUSTRY [PCR 270-day]
  - #214: rank(ts_backfill(forward_price_30,5) / ts_backfill(close,5) - 1), d=2, SUBINDUSTRY [synthetic forward]
  - #215: rank(ts_backfill(pcr_oi_10,3) - ts_backfill(pcr_oi_270,30)), d=4, SUBINDUSTRY [PCR term structure]
  - #216: rank(ts_backfill(call_breakeven_20,5) / ts_backfill(close,5)), d=2, SUBINDUSTRY [call breakeven]
**Results:** 0 PASS / 5 FAIL

| id  | S     | F     | TO    | K     | Fail reason                                     |
|-----|-------|-------|-------|-------|-------------------------------------------------|
| 212 | -0.05 | -0.00 | 84.5% | 0.000 | LOW_SHARPE + HIGH_TURNOVER + CONCENTRATED_WEIGHT|
| 213 |  0.35 |  0.11 |  8.8% | 0.009 | LOW_SHARPE, LOW_FITNESS                         |
| 214 |  0.22 |  0.05 | 33.7% | 0.017 | LOW_SHARPE, LOW_FITNESS                         |
| 215 |  0.23 |  0.05 | 13.1% | 0.006 | LOW_SHARPE, LOW_FITNESS, LOW_SUB_UNIVERSE_SHARPE|
| 216 |  0.39 |  0.17 | 31.7% | 0.060 | LOW_SHARPE, LOW_FITNESS                         |

**3 decisive findings:**

1. **IV skew standalone is completely broken**: TO=84.5% + CONCENTRATED_WEIGHT.
   IV skew difference changes violently every day → extreme portfolio churn.
   CONCENTRATED_WEIGHT: only ~70% of SP1500 stocks have options data → signal concentrates
   in a small subset → position weights exceed Brain's diversity threshold.
   Research_log's success with this signal used add(filter=True) compound, not standalone.

2. **PCR and forward_price signals: K=0.006-0.060 — all dead as standalone.**
   Options data signals have inherently low signal efficiency (K) when used alone in SP1500.
   The research_log compound structure (add() with 4-5 factors) pools multiple weak signals
   → each factor contributes independently → aggregate S is higher than any standalone.
   Without add(filter=True), options signals are near-zero alpha generators.

3. **Re-reading research_log: fundamentals work STANDALONE, options work as FILTERS.**
   The primary standalone successes (#48, S=2.42) were FUNDAMENTAL signals:
   rank(-(capex+goodwill)/assets) — over-investment quality factor.
   ts_backfill(x, 90): carries quarterly fundamental value forward 90 days → daily signal.
   CORR of investment-quality factor with price-reversal portfolio: near zero by construction
   (capex/assets measures long-run capital allocation, not short-term price dynamics).

**Next:** Fundamental factors with ts_backfill(x, 90). Direct target: capex+goodwill/assets (research_log #48, S=2.42 standalone).

---

## Batch 046 — 2026-07-27
**Hypothesis:** Standalone fundamental factors with ts_backfill — capex/assets (#48 S=2.42 in prior research), ROE, EBITDA/EV, cashflow/assets
**Alphas:** 5 submitted (#217–#221)
**Results:** 0 PASS / 5 FAIL

| id  | S     | F     | TO   | K     | Fail reason                              |
|-----|-------|-------|------|-------|------------------------------------------|
| 217 | -0.05 | -0.01 | 1.3% | 0.000 | LOW_SHARPE, LOW_FITNESS                  |
| 218 |  0.29 |  0.15 | 1.4% | 0.009 | LOW_SHARPE, LOW_FITNESS, LOW_SUB_UNIVERSE|
| 219 |  0.45 |  0.25 | 2.6% | 0.008 | LOW_SHARPE, LOW_FITNESS                  |
| 220 |  0.49 |  0.35 | 3.1% | 0.016 | LOW_SHARPE, LOW_FITNESS                  |
| 221 |  0.20 |  0.09 | 1.4% | 0.009 | LOW_SHARPE, LOW_FITNESS, LOW_SUB_UNIVERSE|

**3 decisive findings:**

1. **TO = 1.3-3.1%: ts_backfill(x,90) does NOT increase turnover meaningfully.**
   With 90-day backfill, the signal still changes only when a company files new quarterly data.
   ~1500 companies / 4 quarters = ~375 companies report per quarter = ~6/day → TO ≈ 0.4%/day × 250 = ~2%.
   This is confirmed by our Batch 038 result (TO=2.2% for model derivative standalone).
   K = F²×TO/S²: at TO=2%, K=0.016 (ebitda/ev) → need S=sqrt(TO/K)=sqrt(2%/1.6%)=1.12 for F=1.0.
   But we only get S=0.49. Still 2.3× below required.

2. **#217 (capex+goodwill/assets): S=-0.05 — direction INVERTED vs research_log.**
   Research_log: S=2.42 buying low-capex firms. Our result: near-zero, slightly wrong direction.
   WHY: Research_log used TOP3000 universe (includes value small-caps where Jensen theory holds).
   In SP1500 2010-2024: tech/growth firms have HIGH capex+goodwill and OUTPERFORMED significantly.
   The Jensen over-investment theory is violated in the growth-dominant SP1500 period we're testing.

3. **Reinterpretation of research_log #48 S=2.42:**
   S=2.42 was NOT from standalone capex/assets. Research_log structure is always compound:
   add(rank(primary_signal), rank(ROE), rank(EBITDA/EV), rank(call_breakeven_20), rank(snt_social), filter=True)
   The high S comes from a REVERSAL PRIMARY signal (S≈1.5-1.9 base) amplified by quality filters.
   Fundamentals as QUALITY FILTERS on reversal → select high-quality reversal candidates → higher S + lower CORR.
   The key structure: add(rank(reversal), rank(fundamental_filters...), filter=True).

**CORRECT INTERPRETATION OF add(filter=True) STRUCTURE:**
  - Primary: reversal signal generates high base S
  - Filters: fundamental quality factors select a SUBSET of reversal candidates
  - filter=True: only positions where ALL factors have data (restricts universe to ~50-70% of stocks)
  - Outcome: higher S (quality stocks revert more reliably) + LOWER CORR (different subset from broad portfolio reversal)
  - This could achieve CORR<0.7 by selecting a different cohort of reversal stocks!

**Next:** Test add(filter=True) compound: reversal as primary + fundamental quality filters. Also: analyst revision count (vec_avg(anl4_adxqfv110_pu) - vec_avg(down)) as completely new orthogonal signal.

---

## Batch 047 — 2026-07-27
**Hypothesis:** add(filter=True) compound (reversal primary + quality filters) + analyst revision count as entirely new information type
**Alphas:** 5 submitted (#222–#226)
**Results:** TBD

| id  | Expression (short)                                  | Decay | S | F | TO | K | Result |
|-----|-----------------------------------------------------|-------|---|---|----|---|--------|
| 222 | add(rev5, ROE, EBITDA/EV, filter=True)              | 4     | 1.40 | 1.00 | 25.6% | 0.131 | **PASS** |
| 223 | add(rev5, EBITDA/EV, call_break20/close, filter=T)  | 4     | 1.65 | 1.12 | 32.6% | 0.150 | **PASS** |
| 224 | rank(vec_avg(anl_up) - vec_avg(anl_dn))             | 2     |-0.46 |-0.06 |150.0% |  -    | FAIL    |
| 225 | rank(-ts_rank(close,5)) * rank(ROE)                 | 4     | 1.49 | 0.82 | 34.4% | 0.127 | FAIL (LOW_FITNESS) |
| 226 | rank(-ts_rank(close,5)) * rank(EBITDA/EV)           | 4     | 1.37 | 0.84 | 37.1% | 0.124 | FAIL (LOW_FITNESS) |

**Results:** 2 PASS / 3 FAIL → **#222 (E5eznaMJ) and #223 (d5RzJ79E) submitted to portfolio**

**4 key findings:**

1. **add(filter=True) WORKS AND PASSES** → F=1.00 (#222) and F=1.12 (#223).
   This confirms: reversal as primary + fundamental quality filters = viable compound structure.
   K=0.131-0.150: consistent with reversal signal family. Signal efficiency preserved.

2. **TO drops dramatically with filter=True**: standalone reversal TO=65-70%, compound TO=25-37%.
   MECHANISM: filter=True excludes stocks without quarterly fundamental data (ROE, EBITDA/EV).
   ~30-40% of SP1500 missing some quarterly field → filtered out daily → smaller, more stable universe.
   The lower TO is the MAIN driver of higher F (lower transaction cost penalty).
   S ALSO dropped (1.9 → 1.40-1.65): selecting a subset reduces signal diversity. But TO drop compensates.

3. **add() > multiply**: #222 (add, F=1.00) vs #225 (multiply, F=0.82 FAIL) — same signals, both fail/pass.
   MECHANISM: multiplication zero-collapses near rank=0.5 → noisier signal → higher effective TO → worse F.
   add() is additive and smoother → lower rank variance → lower TO → better F.
   F=0.82 is close though: d=3 might push multiply variants over 1.0.

4. **Analyst revision count (#224) FAILED catastrophically**: TO=150% + CONCENTRATED_WEIGHT.
   vec_avg(anl4_adxqfv110_pu) updates DAILY (analysts issue notes continuously), not quarterly.
   High-coverage large caps dominate → CONCENTRATED_WEIGHT penalty.
   This signal needs a fundamental filter or different decay to be usable.

**K analysis (new information):**
  add() compound has K=0.131-0.150 (similar to standalone reversal K=0.165).
  This means: the add() filter does NOT destroy the underlying reversal K.
  Any add() compound with primary=reversal and filter=True should target K≈0.13-0.15.
  For F≥1.0: S ≥ sqrt(TO/K). At TO=25%, K=0.13: S≥1.39. At TO=35%, K=0.15: S≥1.53. Both achievable.

**Portfolio now at 5 alphas:** le36RxeO, GrenZ3K3, kqZ35qpd, E5eznaMJ, d5RzJ79E

**Next:** More add() variants — 4-factor compounds, different fundamental filters (cashflow), different reversal window (3-day), social sentiment as filter.

---

## Batch 048 — 2026-07-30
**Hypothesis:** add(filter=True) compound expansion — 4/5-factor, cashflow quality, sentiment filter, 3-day reversal
**Alphas:** 5 submitted (#227–#231)
**Results:** 3 PASS / 2 FAIL

| id  | Expression (short)                                  | d | S    | F    | TO    | K     | Result |
|-----|-----------------------------------------------------|---|------|------|-------|-------|--------|
| 227 | add(rev5, ROE, EBITDA/EV, call_break20, filter=T)   | 4 | 2.50 | 1.90 | 27.5% | 0.210 | **PASS** → 9q7MnpLx |
| 228 | add(rev5, cashflow/assets, EBITDA/EV, filter=T)     | 4 | 1.19 | 0.85 | 24.6% | 0.148 | FAIL LOW_FITNESS |
| 229 | add(rev5, snt_social, EBITDA/EV, filter=T)          | 4 | 1.83 | 1.10 | 32.7% | 0.121 | **PASS** → omgGdNW2 |
| 230 | add(rev3, ROE, EBITDA/EV, filter=T)                 | 4 | 1.24 | 0.84 | 26.3% | 0.143 | FAIL LOW_FITNESS |
| 231 | add(rev5, ROE, EBITDA/EV, cashflow, call_break20, filter=T) | 4 | 2.02 | 1.67 | 22.0% | 0.183 | **PASS** → bldzwxXM |

**Submitted:** 9q7MnpLx (#227), omgGdNW2 (#229), bldzwxXM (#231) → portfolio now 8 alphas total

**Key findings:**

1. **call_break20 is the STRONGEST single filter**: #222 (no options) S=1.40 → #227 (+ call_break20) S=2.50. +78% S improvement from one options filter. Options market's implied upside selection = highest-confidence reversal candidates.

2. **ROE > cashflow as quality filter**: #228 (cashflow replaces ROE) S=1.19 vs #222 (ROE) S=1.40. Cashflow/assets is a weaker discriminator than ROE in SP1500 SUBINDUSTRY context. But cashflow as AN ADDITIONAL filter still works (#231 passes).

3. **3-day reversal (#230) fails**: 3-day window gives S=1.24 vs 5-day S=1.40 (same filters). The 5-day horizon captures a fuller mean-reversion cycle; 3-day is too noisy.

4. **5-factor (#231) still strong but diminishing returns**: S drops 2.50→2.02 when adding cashflow+call_break20 together (vs just call_break20). More filters = more restriction = smaller universe = less stable signal.

5. **K=0.210 for #227**: highest K ever seen (above 0.165 K ceiling for pure reversal). The call_break20 filter selects stocks with BETTER signal efficiency, not just higher S.

**Untested promising directions:**
- IV skew as filter (research_log: ★★★ "Spectacular") — replaces or augments call_break20
- PCR (pcr_oi_270) as filter — different options signal vs call_break20
- Decay tuning on #227 (d=3, d=6 variants) — high CORR risk with #227 already in portfolio

**Next:** Test IV skew and PCR as filters in the proven 4-factor structure. Both are options-orthogonal signals that may further boost S or create CORR-safe variants.

---

## Batch 049 — 2026-07-30
**Hypothesis:** IV skew + PCR as options quality filters in the proven add() compound structure
**Alphas:** 5 submitted (#232–#236)
**Results:** TBD

| id  | Expression (short)                                       | d | S | F | TO | Result |
|-----|----------------------------------------------------------|---|---|---|----|--------|
| 232 | add(rev5, ROE, EBITDA/EV, IV_skew, filter=T)            | 4 | - | - | -  | -      |
| 233 | add(rev5, ROE, EBITDA/EV, pcr_oi_270, filter=T)         | 4 | - | - | -  | -      |
| 234 | add(rev5, ROE, EBITDA/EV, IV_skew, call_break20, filter=T) | 4 | - | - | - | -   |
| 235 | add(rev5, ROE, EBITDA/EV, pcr_oi_270, IV_skew, filter=T) | 4 | - | - | - | -   |
| 236 | add(rev5, IV_skew, filter=T)                            | 4 | - | - | -  | -      |

**Results (from DB scan 2026-08-04):** rKPng5dj(#236 IV_skew alone S=2.26 F=1.16 TO=50.5% PASS), ZYK13rzx(S=2.50 F=1.78 TO=30.3% PASS), vRvoMm5w(S=1.37 F=1.03 TO=21.1% PASS). Others TBD. [Update after user confirms full output]

---

## Batch 050 — 2026-08-04
**Hypothesis:** Team discovery integration — rp_css_ptg (Ravenpack sentiment) + working capital delta + ts_zscore primary
**Alphas:** 5 submitted (#237–#241)
**Results:** TBD

| id  | Expression (short)                                              | d  | S | F | TO | Result |
|-----|-----------------------------------------------------------------|----|---|---|----|--------|
| 237 | add(rev5, ROE, EBITDA/EV, rp_css_ptg, filter=T)               | 10 | 1.11 | 0.95 | 15.2% | FAIL LOW_SHARPE,LOW_FITNESS |
| 238 | add(rev5, rp_css_ptg, filter=T)                                | 15 | 1.81 | 1.17 | 25.4% | IS PASS → SELF_CORR=0.9136 BLOCKED |
| 239 | add(rev5, -Δwc_378, ROE, filter=T)                            | 10 | 1.53 | 1.50 | 12.7% | IS PASS → SELF_CORR=0.9209 BLOCKED |
| 240 | add(rank(-ts_zscore(close,5)), -Δwc_378, filter=T)             | 7  | 2.25 | 1.72 | 22.5% | IS PASS → SELF_CORR=0.9769 BLOCKED |
| 241 | add(rank(-ts_zscore(close,5)), rp_css_ptg, filter=T)           | 10 | 2.06 | 1.21 | 36.2% | IS PASS → SELF_CORR=0.9014 BLOCKED |

**Results:** 0 portfolio-eligible / 5 attempted. #238 and #240 returned existing alpha_ids (vRNq5zob, d5R6dx5J) — duplicate expressions already in DB.

**CRITICAL FINDING — SELF_CORR WALL IS NOW COMPREHENSIVE:**
  Portfolio has 10 reversal-based submitted alphas. ALL reversal add() compounds now return CORR ≥ 0.90.
  Even ts_zscore (different normalization from ts_rank) gives CORR=0.9769 — the PRIMARY SIGNAL is the driver of CORR, not the filter.
  The portfolio's combined daily return is now essentially a pure short-term reversal factor. Any new reversal signal = CORR > 0.9 guaranteed.

**ROOT CAUSE:** With 10 reversal alphas, the marginal alpha must be STRUCTURALLY DIFFERENT at the primary signal level.
  The filter (ROE, EBITDA/EV, working_capital, rp_css_ptg) only changes WHICH stocks are held, not the TIMING of positions.
  All reversal alphas rotate on the SAME market microstructure rhythm → inevitable high pairwise CORR.

**NEXT DIRECTION REQUIRED:** Non-reversal primary signal.

---

## Batch 051 — 2026-08-04
**Hypothesis:** Break SELF_CORR wall by eliminating reversal from primary signal entirely
**Alphas:** 5 submitted (#242–#246)
**Results:** TBD

| id  | Expression (short)                                      | d  | S | F | TO | Result |
|-----|---------------------------------------------------------|----|---|---|----|--------|
| 242 | rank(rp_css_ptg)                                       | 2  | 0.02 | 0.00 | 143.1% | FAIL LOW_SHARPE,HIGH_TURNOVER |
| 243 | rank(rp_nip_ptg)                                       | 15 | 0.18 | 0.01 | 141.2% | FAIL LOW_SHARPE,HIGH_TURNOVER |
| 244 | rank(-ts_delta(ts_backfill(working_capital,90),378))   | 10 | 0.46 | 0.17 |   2.1% | FAIL LOW_SHARPE,LOW_FITNESS   |
| 245 | add(rank(rp_css_ptg), rank(ROE), filter=T)             | 5  | 0.54 | 0.25 |  22.5% | FAIL LOW_SHARPE,LOW_FITNESS   |
| 246 | rank(pv13_ustomergraphrank_auth_rank)                   | 5  | 0.44 | 0.24 |   1.0% | FAIL LOW_SHARPE,LOW_FITNESS   |

**Results:** 0 PASS / 5 FAIL

**Definitive finding — non-reversal primary signals cannot pass standalone:**
  rp_css_ptg/rp_nip_ptg: news events fire randomly → TO=141-143% → signal-to-noise destroyed.
  working_capital delta / pv13_auth_rank: S=0.44-0.46, TO=1-2% → quarterly fundamental pace,
    K so low that even combined they can't reach F=1.0 (need S≥1.12 at TO=2%, K=0.016).
  rp_css_ptg + ROE compound: S=0.54 → sum of two weak signals still weak.

  CONCLUSION: The add() structure's high S (1.4-2.5) comes ENTIRELY from the reversal primary.
  Without reversal, no combination of these secondary factors achieves S≥1.0 in SP1500/SUBINDUSTRY.

**Situation summary — Batch 042 through 051 (10 batches):**
  - Reversal (SUBINDUSTRY, 5-day): works (S=1.9) → SELF_CORR wall (0.90+) after 8 submitted
  - Reversal + quality add() compound: works (S=1.4-2.5) → SELF_CORR wall after portfolio saturation
  - Momentum (all windows): fails in SUBINDUSTRY (S<0, SUBINDUSTRY kills cross-sector momentum)
  - Options standalone: fails (K too low)
  - Fundamentals standalone: fails (S=0.2-0.5 in SP1500 growth-dominated regime)
  - Non-reversal primary: fails (S=0.02-0.54)

**UNTESTED direction — MARKET neutralization:**
  All reversal tests used SUBINDUSTRY. Under MARKET: compares across ALL sectors (not within peer groups).
  MARKET-neutralized reversal selects different stocks → potentially CORR<0.7 with SUBINDUSTRY portfolio.
  MARKET-neutralized momentum (21-63d): might work where SUBINDUSTRY killed it.
  trade_when(low-vol regime): restricts WHEN positions held → different timing → different CORR profile.

**Next:** Test MARKET neutralization (reversal + momentum) + trade_when regime filter.

---

## Batch 052 — 2026-08-04
**Hypothesis:** MARKET neutralization breaks SELF_CORR wall (SUBINDUSTRY pool can't correlate with MARKET signals); momentum works under MARKET where SUBINDUSTRY kills it
**Alphas:** 5 submitted (#247–#251)
**Results:** TBD

| id  | Expression (short)                                   | Neu        | d | S | F | TO | Result |
|-----|------------------------------------------------------|------------|---|---|---|----|--------|
| 247 | rank(-ts_rank(close,5))                              | MARKET | 4 | 1.49 | 0.93 | 54.7% | FAIL LOW_FITNESS (K=0.213, need d↑) |
| 248 | rank(ts_rank(close,21))                              | MARKET | 2 |-0.88 |-0.52 | 37.0% | FAIL LOW_SHARPE |
| 249 | rank(ts_rank(close,63))                              | MARKET | 2 |-0.68 |-0.48 | 22.5% | FAIL LOW_SHARPE |
| 250 | trade_when(low_vol<0.7, add(rev5,...))               | SUBIND | 7 | ERR  | ERR  | ERR   | SYNTAX ERROR: needs 3 args not 2 |
| 251 | add(rev5, EBITDA/EV, call_break20, filter=T)         | MARKET | 4 | 1.24 | 0.98 | 28.1% | FAIL LOW_FITNESS (K=0.175, need d↑) |

**Results:** 0 PASS / 4 FAIL + 1 ERROR

**Key findings:**

1. **MARKET momentum is dead**: S=-0.88 (21d), -0.68 (63d) → NEGATIVE Sharpe even under MARKET.
   SP1500 2010-2024 is dominated by growth quality (tech), not price momentum continuation.
   MARKET neutralization doesn't save the momentum factor — the signal itself doesn't exist in this universe.

2. **#247 MARKET reversal: F=0.93 — so close**: K=0.213, TO=54.7%.
   To reach F=1.0: need TO < K×(F/S)^(-2) → TO < 0.213×(1/1.49)^(-2) → TO < 47.3%.
   With d=6: TO should drop to ~44-47% → F ≈ 1.49 × sqrt(0.213/0.45) = 1.026 → PASS.
   With d=8: TO drops further → F > 1.0 more comfortably.
   AND: MARKET reversal should have CORR<0.7 with SUBINDUSTRY portfolio (different stock selection basis).

3. **#251 MARKET compound: F=0.98 — almost there**: K=0.175, TO=28.1%.
   Adding ROE as 4th filter OR raising decay to d=6 should push F above 1.0.

4. **trade_when syntax**: requires exactly 3 args: trade_when(condition, alpha_true, fallback).
   Fix: add 0 as third argument (= hold nothing when condition is False).
   `trade_when(ts_rank(ts_std_dev(returns,20),252) < 0.7, add(...), 0)`

**MARKET reversal is the key finding**: different neutralization basis → expected lower CORR with SUBINDUSTRY pool.
**Next:** Decay sweep on #247 (d=6,8) + #251 (d=6) + MARKET 4-factor + fixed trade_when.

---

## Batch 053 — 2026-08-04
**Hypothesis:** MARKET reversal/compound passes IS with higher decay; trade_when fixed syntax
**Alphas:** 5 submitted (#252–#256)
**Results:** TBD

| id  | Expression (short)                                     | Neu    | d | S | F | TO | Result |
|-----|--------------------------------------------------------|--------|---|---|---|----|--------|
| 252 | rank(-ts_rank(close,5))                               | MARKET | 6 | 1.28 | 0.81 | 46.1% | FAIL LOW_FITNESS |
| 253 | rank(-ts_rank(close,5))                               | MARKET | 8 | 1.10 | 0.69 | 40.6% | FAIL LOW_SHARPE,LOW_FITNESS |
| 254 | add(rev5,EBITDA/EV,call_break20,filter=T)             | MARKET | 6 | 1.09 | 0.93 | 21.3% | FAIL LOW_SHARPE,LOW_FITNESS |
| 255 | add(rev5,ROE,EBITDA/EV,call_break20,filter=T)         | MARKET | 4 | 1.85 | 1.68 | 24.4% | IS PASS → SELF_CORR=0.8493 BLOCKED |
| 256 | trade_when(low_vol<0.7, add(rev5,...), 0)             | SUBIND | 7 | 1.02 | 0.66 | 18.1% | FAIL LOW_SHARPE,LOW_FITNESS |

**Results:** 0 portfolio-eligible / 5 attempted

**Key findings:**

1. **#255 MARKET 4-factor IS passes (S=1.85 F=1.68) — CORR=0.8493 (down from 0.90+).**
   Progress: MARKET neutralization reduces CORR vs SUBINDUSTRY pool. 0.8493 is still >0.7, but trend is right.
   Same expression as 9q7MnpLx (SUBINDUSTRY counterpart, submitted). Correlation comes from shared
   reversal primary AND overlapping filter stock selection. Need to change FILTERS to reduce CORR further.

2. **MARKET reversal decay sweep failed: S drops with decay (1.49→1.28→1.10).**
   MARKET reversal has signal decay structure different from SUBINDUSTRY: signal quality degrades faster
   with smoothing because MARKET comparisons are noisier (more spread in rankings). d=4 is optimal.
   But at d=4, TO=54.7% → F=0.93 (fails). MARKET standalone reversal cannot pass IS without killing S.

3. **SECTOR neutralization discovered via team DB:**
   A175gOOY (not submitted): add(rev5, -Δwc_378, filter=True) SECTOR d=10 → S=1.79, F=1.61, TO=16.2% PASS.
   SECTOR is between SUBINDUSTRY (very granular) and MARKET (too broad).
   SECTOR neutralization compares stocks within broad sectors (Technology, Healthcare, etc.).
   Different from SUBINDUSTRY (within sub-industry peer groups) → different stock selection → lower CORR.

4. **trade_when (#256): syntax fixed but F=0.66.** Low-vol filter removes too many positions → insufficient
   signal density. Condition might be too strict at 0.7.

**INSIGHT: To reduce CORR from 0.8493 toward <0.7:**
  - Change FILTERS in the MARKET 4-factor (not just neutralization)
  - Try SECTOR neutralization (new territory, not in any existing submission)
  - Combine different filters: working_capital + ROE instead of EBITDA/EV + call_break20

**Next:** SECTOR neutralization (new territory) + MARKET with completely different filter combinations.

---

## Batch 054 — 2026-08-04
**Hypothesis:** SECTOR neutralization (new territory, team found S=1.79 there) reduces CORR vs SUBINDUSTRY pool; MARKET + different filters further reduces CORR from 0.85
**Alphas:** 5 submitted (#257–#261)
**Results:** TBD

| id  | Expression (short)                                             | Neu    | d  | S | F | TO | CORR | Result |
|-----|----------------------------------------------------------------|--------|----|---|---|----|------|--------|
| 257 | add(rev5, ROE, EBITDA/EV, IV_skew, filter=T)                  | SECTOR | 4  | 1.27 | 0.95 | 28.1% | -    | FAIL LOW_FITNESS |
| 258 | add(rev5, -Δwc_378, ROE, filter=T)                            | SECTOR | 10 | 1.33 | 1.41 | 12.7% | 0.9283 | IS PASS → CORR BLOCKED |
| 259 | add(rev5, -Δwc_378, EBITDA/EV, filter=T)                      | SECTOR | 10 | 1.10 | 1.14 | 12.3% | -    | FAIL LOW_SHARPE |
| 260 | add(rev5, -Δwc_378, ROE, filter=T)                            | MARKET | 7  | 1.70 | 1.76 | 16.1% | 0.8645 | IS PASS → CORR BLOCKED |
| 261 | add(rev5, ROE, EBITDA/EV, call_break20, filter=T)             | SECTOR | 4  | 1.94 | 1.60 | 26.7% | 0.9356 | IS PASS → CORR BLOCKED |

**Results:** 0 portfolio-eligible / 5 attempted. 3 IS PASS, all CORR-blocked.

**CORR by neutralization (all batches combined):**
  SUBINDUSTRY: 0.90-0.97 | SECTOR: 0.93-0.94 | MARKET: 0.85-0.86
  SECTOR is WORSE than SUBINDUSTRY: sector-level losers coincide MORE with sub-industry averages.
  MARKET is the only neutralization that reduces CORR (minimum found: 0.8493 for #255).

**STRUCTURAL CONCLUSION:**
  0.85 appears to be the structural floor for reversal-based signals with this portfolio.
  The reversal primary drives ~85% of daily return covariance — filters only change which stocks,
  not WHEN positions are held. The portfolio's combined return = reversal factor.
  Only non-reversal primary can break below 0.70 — but under SUBINDUSTRY, non-reversal gave S=0.02-0.54.

**UNTESTED HYPOTHESIS:** Non-reversal signals under MARKET neutralization may behave differently.
  Under SUBINDUSTRY: rp_css_ptg d=2 → S=0.02, TO=143% (random within each sub-industry).
  Under MARKET: rp_css_ptg compares sentiment across ALL stocks → might capture systematic
  sector-level news flows (tech vs energy rotations) → possibly S=0.5-1.5.
  This is the last structural approach not yet tried.

**Next:** Non-reversal primary under MARKET + 10-day reversal timing variation.

---

## Batch 055 — 2026-08-04
**Hypothesis:** Non-reversal primary under MARKET (vs SUBINDUSTRY where it failed); 10-day reversal timing variation
**Alphas:** 5 submitted (#262–#266)
**Results:** TBD

| id  | Expression (short)                                     | Neu    | d  | S | F | TO | CORR | Result |
|-----|--------------------------------------------------------|--------|----|---|---|----|------|--------|
| 262 | rank(rp_css_ptg)                                       | MARKET | 5  |-0.02| -0.00|129.3%| -    | FAIL (non-reversal = noise even in MARKET) |
| 263 | add(rank(rp_css_ptg), EBITDA/EV, filter=T)             | MARKET | 10 | 0.49| 0.33 | 19.9%| -    | FAIL LOW_SHARPE,LOW_FITNESS |
| 264 | add(rank(rp_css_ptg), -Δwc_378, filter=T)              | MARKET | 10 | 0.54| 0.20 | 24.2%| -    | FAIL LOW_SHARPE,LOW_FITNESS |
| 265 | add(rank(-ts_rank(close,10)), ROE, EBITDA/EV, call_break20) | MARKET | 4 | 1.65|1.56|21.0%| 0.8282 | IS PASS → CORR BLOCKED (new CORR floor!) |
| 266 | add(rev5, ROE, EBITDA/EV, IV_skew, filter=T)           | MARKET | 4  | 1.52| 1.30 | 25.9%| 0.8853 | IS PASS → CORR BLOCKED |

**Results:** 0 portfolio-eligible / 5 attempted. 2 IS PASS, both CORR-blocked.

**Key findings:**

1. **Non-reversal under MARKET = same as SUBINDUSTRY (dead):**
   rp_css_ptg MARKET d=5 → S=-0.02, TO=129% — essentially identical to SUBINDUSTRY test (S=0.02).
   MARKET doesn't help for signals with no content. rp_css_ptg has no standalone alpha regardless of neut.

2. **10-day MARKET (#265): CORR=0.8282 — new ALL-TIME LOW:**
   Previous best: 0.8493 (5-day MARKET #255). 10-day gives 0.8282 (-0.021 from 5-day).
   CORR REDUCTION GRADIENT: each additional 5 days of reversal window → ~0.021 CORR reduction.
   Extrapolation: 15-day→0.807, 21-day→0.785, 30-day→0.757. Need 0.70.

3. **CORR blocking analysis for #265 (S=1.65, CORR=0.8282):**
   Brain blocks when: CORR>0.7 AND new_S ≤ existing_S×1.1.
   Existing alphas with S≥1.50 (potential blockers): d5RzJ79E(1.65), omgGdNW2(1.83), bldzwxXM(2.02), 9q7MnpLx(2.50), wpEAJwj2(2.01), j26E18gj(2.00).
   To pass via Sharpe rule vs 9q7MnpLx (worst case): need S>2.50×1.1=2.75. Very unlikely for MARKET variant.

**NEXT: Try 15-day and 21-day MARKET reversal windows.**
   If CORR extrapolation holds: 15-day→0.807, 21-day→0.785. Still above 0.70 but closer.
   At 21-day: might the S condition help? If CORR with 9q7MnpLx drops below 0.70 while CORR with E5eznaMJ stays 0.8, and S > 1.54 → could pass!
   Also: 10-day SUBINDUSTRY → might have CORR 0.78-0.82 (less than MARKET?) — needs empirical check.
  Options: pure news sentiment (rank(rp_css_ptg) alone), pure capital efficiency (rank(-Δwc) alone),
  or a completely different operator structure (trade_when, ts_regression, long-horizon signals).
  These need to survive IS (S≥1.0, F≥1.0) without reversal — which is harder but the ONLY CORR-safe path.

---

## Batch 056 — 2026-08-05
**Hypothesis:** Extend reversal timing horizon to reduce CORR; volume filter variant; 10-day SUBINDUSTRY control test
**Alphas:** 5 submitted (#267–#271)
**CORR REDUCTION GRADIENT (empirical so far):** 5d MARKET→0.8493, 10d MARKET→0.8282 (Δ=0.021/5days)
**Extrapolated targets:** 15d→0.807, 21d→0.785. If CORR vs any blocker alpha drops below 0.70, passes.
**Results:** TBD

| id  | Expression (short)                                     | Neu          | d  | S | F | TO | CORR | Result |
|-----|--------------------------------------------------------|--------------|----|---|---|----|------|--------|
| 267 | add(rank(-ts_rank(close,15)), ROE, EBITDA/EV, call_break20) | MARKET  | 4  | 1.50|1.43|19.0%| 0.8107 | IS PASS → CORR BLOCKED |
| 268 | add(rank(-ts_rank(close,21)), ROE, EBITDA/EV, call_break20) | MARKET  | 6  | 1.29|1.34|14.0%| 0.7731 | IS PASS → CORR BLOCKED (new floor!) |
| 269 | add(rev10, ROE, EBITDA/EV, call_break20, IV_skew, filter=T)  | MARKET | 4  | 1.77|1.58|24.1%| 0.8415 | IS PASS → CORR BLOCKED (5th factor worsened CORR) |
| 270 | add(rev10, low_vol_10d, EBITDA/EV, call_break20)       | MARKET       | 4  | 1.05|0.72|31.3%| -      | FAIL LOW_FITNESS (volume filter kills signal) |
| 271 | add(rank(-ts_rank(close,10)), ROE, EBITDA/EV, call_break20) | SUBINDUSTRY | 4 | 2.33|1.88|23.8%| 0.9794 | IS PASS → CORR BLOCKED (SUBINDUSTRY window-invariant) |

**Results:** 0 portfolio-eligible / 5 attempted. 4 IS PASS, all CORR-blocked.

**Key findings:**

1. **CORR gradient confirmed and ACCELERATING:**
   | Window | CORR  | Δ per 5d |
   |--------|-------|----------|
   | 5d     | 0.8493|          |
   | 10d    | 0.8282| -0.021   |
   | 15d    | 0.8107| -0.018   |
   | 21d    | 0.7731| **-0.032** (accelerating!) |
   15d→21d (6 days): dropped 0.038 → -0.032/5d. The reversal mechanism fundamentally shifts
   around the 2-3 week horizon (5d=noise correction; 21d=institutional monthly rebalancing).
   **Extrapolation: 28d→0.729, 35d→0.669** — 0.70 boundary within reach at ~32-35d!

2. **5th factor (IV skew) worsens CORR (#269):**
   10d 4-factor: CORR=0.8282. 10d 5-factor + IV skew: CORR=0.8415. Adding options signals
   INCREASES CORR because they select the same options-active stocks as existing portfolio.
   LESSON: More filters in add() → higher overlap with existing portfolio → higher CORR.

3. **SUBINDUSTRY window-invariant (#271): CORR=0.9794**
   10d SUBINDUSTRY = 0.9794. Compare: 5d SUBINDUSTRY = 0.90-0.97. Window doesn't help.
   CONFIRMED: SUBINDUSTRY path is DEAD regardless of timing. MARKET only path forward.

4. **Volume filter fails (#270):** S=1.05, F=0.72. Low-volume reversal qualifier reduces
   universe quality → lower S AND higher TO (different stocks selected) → F=0.72, fail.

5. **21d MARKET TO=14% is very low:**
   #268 achieves TO=14% — the lowest TO seen. The low TO drives F=1.34 despite S=1.29.
   With d=4 (more aggressive), TO rises to ~18%, but S might reach 1.45-1.55.
   If S>1.40×1.1=1.54 (to pass E5eznaMJ): d=4 tuning might work IF 0.7731 is max CORR with E5eznaMJ.

**NEXT: 28d, 35d MARKET extensions + 21d d=4 tuning + 21d dual-horizon.**
   The CORR gradient is accelerating — 35d might finally cross below 0.70.

---

## Batch 057 — 2026-08-05
**Hypothesis:** Push reversal window to 28d/35d to cross CORR<0.70 barrier; 21d d=4 Sharpe boost; 21d+252d dual-horizon
**Alphas:** 5 submitted (#272–#276)
**PRIMARY TARGET: #274 (35d MARKET) — CORR extrapolation suggests ~0.67, below 0.70 barrier**
**Results:** TBD

| id  | Expression (short)                                          | Neu    | d  | S | F | TO | CORR | Result |
|-----|-------------------------------------------------------------|--------|----|---|---|----|------|--------|
| 272 | add(rank(-ts_rank(close,21)), ROE, EBITDA/EV, call_break20) | MARKET | 4  | 1.40|1.36|17.5%| 0.7933 | IS PASS → CORR BLOCKED (d=4 > d=6 CORR) |
| 273 | add(rank(-ts_rank(close,28)), ROE, EBITDA/EV, call_break20) | MARKET | 6  | 1.27|1.36|13.1%| 0.7686 | IS PASS → CORR BLOCKED |
| 274 | add(rank(-ts_rank(close,35)), ROE, EBITDA/EV, call_break20) | MARKET | 8  | 1.18|1.25|10.6%| -      | FAIL LOW_SHARPE (S<1.25 threshold) |
| 275 | add(rev21, -ts_rank(close,252), EBITDA/EV, call_break20)   | MARKET | 4  | 0.50|0.36|17.8%| -      | FAIL (252d reversal kills signal) |
| 276 | add(rank(-ts_rank(close,28)), ROE, EBITDA/EV, call_break20) | MARKET | 4  | 1.36|1.35|16.3%| 0.7872 | IS PASS → CORR BLOCKED |

**Results:** 0 portfolio-eligible / 5 attempted. 3 IS PASS, all CORR-blocked; 2 IS FAIL.

**Key findings:**

1. **DECAY also reduces CORR (same window):**
   21d d=4: CORR=0.7933 vs 21d d=6: CORR=0.7731. → d=6 gives LOWER CORR (-0.020).
   28d d=4: CORR=0.7872 vs 28d d=6: CORR=0.7686. → d=6 gives LOWER CORR (-0.019).
   CONCLUSION: higher decay = positions held longer = less overlap with 5-day reversal timing.
   BOTH window AND decay reduce CORR. But both also reduce S.

2. **28d→35d effect is TINY at d=6 (0.0045 CORR drop):**
   The "gradient acceleration" observed between 15d and 21d was PARTLY the decay change (d=4→d=6),
   not just the window. At constant d=6: 21d(0.7731)→28d(0.7686) = only 0.005 drop / 7 days.
   Going to 35d at d=6 would give CORR≈0.763 — still above 0.70. IS also fails at 35d d=8 (S=1.18).

3. **252d reversal filter kills signal (#275): S=0.50.**
   Dual-horizon (21d + 52-week loser) selects fundamentally distressed stocks → no recovery → dead.

4. **Reversal window path STRUCTURALLY LIMITED:**
   At d=6, window extension reduces CORR by only 0.005/7days from 28d+.
   To reach CORR=0.70: need window of ~28 + (0.0186/0.005×7) ≈ 28 + 26 = 54d reversal.
   At 54d: S would be 0.3-0.5 → IS failure certain.
   **REVERSAL-BASED SIGNALS CANNOT BREAK CORR=0.70 BARRIER.**

5. **Brain minimum IS Sharpe ≈ 1.25:**
   #274 (S=1.18, F=1.25) FAILS with LOW_SHARPE. #273 (S=1.27, F=1.36) PASSES.
   Brain's minimum IS Sharpe is in [1.19, 1.27] → conservative estimate: S ≥ 1.25 required.

**STRATEGIC PIVOT: Low-Volatility Anomaly (Baker-Bradley-Wurgler 2011 / BAB factor)**
   Reversal portfolio = volatile stocks that had a bad week.
   Low-vol portfolio = STABLE, boring stocks with consistent returns.
   These are STRUCTURALLY DIFFERENT universes → CORR prediction: 0.2-0.4!
   TO for low-vol: very low (vol ranks stable → few position changes) → F can pass at modest S.
   Next: test rank(-ts_mean((high-low)/close, 21)) MARKET + quality filters.

**NEXT: Batch 058 — Low-vol anomaly pivot + r12_2 skip-month momentum.**

---

## Batch 058 — 2026-08-05
**Hypothesis:** LOW-VOLATILITY ANOMALY (Baker-Bradley-Wurgler / BAB) + r12_2 skip-month momentum — genuinely orthogonal to reversal portfolio
**Signal:** rank(-ts_mean((high-low)/close, N)) = buy stocks with smallest daily price range (stable, boring companies)
**CORR prediction: 0.2-0.4** — reversal portfolio = volatile stocks; low-vol portfolio = stable stocks. Structurally different.
**Alphas:** 5 submitted (#277–#281)
**Results:** TBD

| id  | Expression (short)                                          | Neu    | d  | S | F | TO | CORR | Result |
|-----|-------------------------------------------------------------|--------|----|---|---|----|------|--------|
| 277 | add(rank(-ts_mean((h-l)/c,21)), ROE, EBITDA/EV, filter=T)   | MARKET | 4  | 0.38|0.31| 2.5%| -  | FAIL ALL (low-vol standalone = dead) |
| 278 | add(rank(-ts_mean((h-l)/c,63)), ROE, EBITDA/EV, filter=T)   | MARKET | 6  | 0.38|0.30| 1.6%| -  | FAIL ALL |
| 279 | rank(close/ts_delay(close,252) - close/ts_delay(close,21)) | MARKET | 4  | 0.19|0.11| 4.8%| -  | FAIL ALL (r12_2 momentum dead in SP1500) |
| 280 | add(rank(-ts_mean((h-l)/c,21)), EBITDA/EV, call_break20)    | MARKET | 4  | 1.04|1.03|11.5%| - | **FAIL LOW_SHARPE only** (F OK! call_break20 is driver) |
| 281 | add(rank(-ts_mean((h-l)/c,21)), ROE, EBITDA/EV, filter=T)   | MARKET | 6  | 0.38|0.30| 2.3%| -  | FAIL ALL |

**Results:** 0 portfolio-eligible / 5 attempted. All IS FAIL.

**Key findings:**

1. **Low-vol anomaly DEAD in SP1500 2010-2024:** S=0.38 regardless of window (21d or 63d) or decay.
   Reason: 2010-2024 was dominated by GROWTH stocks (FAANG etc.). Low-vol (boring companies) 
   massively underperformed. The academic premium evaporated in this period/universe.
   r12_2 momentum also dead (S=0.19). SP1500 MARKET period = structural growth/reversal only.

2. **#280 (S=1.04, F=1.03) is the KEY LEAD:** FAIL ONLY because S<1.25 (Brain minimum).
   Structure: add(low_vol_21d, EBITDA/EV, call_break20, filter=True) MARKET d=4.
   The driver is call_break20 — options-implied upside relative to price.
   Compare: #277 (same but ROE instead of call_break20) → S=0.38. call_break20 adds 0.66 Sharpe!
   call_break20/close ratio = market's forward expectation of stock movement = strong alpha signal.
   This is a NON-REVERSAL compound. If boosted to S≥1.25, CORR will likely be 0.2-0.4 (CORR-safe!).

3. **Non-reversal in SP1500: signals that work:**
   - Value (EBITDA/EV): modest (+0.1-0.3 S contribution in compound)
   - Options (call_break20): strongest non-reversal signal found (+0.66 S alone in compound!)
   - Low-vol: minimal contribution (can filter, but adds little alpha)
   - Momentum/quality: dead (S<0.5 in this period)

4. **Minimum viable structure: call_break20 + EBITDA/EV + at least one more**
   S=1.04 at 3-factor. Need S=1.25. Gap = 0.21. Options:
   A) 4th factor: add another signal that contributes 0.21+ S points independently
   B) SUBINDUSTRY: within-sector comparison might boost S by 0.2-0.3
   C) Reversed vol (high-vol): maybe HIGH vol stocks give alpha in growth-dominated 2010-2024
   D) Different options filter: PCR (sentiment) as 3rd component instead of low-vol

**NEXT: Batch 059 — Boost #280 via 4-factor, SUBINDUSTRY, reversed vol, call_break20-centric.**

---

## Batch 059 — 2026-08-05
**Hypothesis:** Boost #280 (S=1.04→1.25): call_break20-centric non-reversal compound diagnostics
**Core insight:** call_break20/close ratio = options-implied upside = strongest non-reversal signal found (+0.66S)
**Target:** S≥1.25 with non-reversal structure → CORR prediction 0.2-0.4 → automatic CORR pass
**Alphas:** 5 submitted (#282–#286)
**Results:** 1 IS PASS (CORR pending) / 3 FAIL / 1 no result (timeout or error, never landed in results CSV)

| id  | Expression (short)                                          | Neu         | d  | S    | F    | TO    | CORR    | Result |
|-----|-------------------------------------------------------------|-------------|----|------|------|-------|---------|--------|
| 282 | add(low_vol_21, ROE, EBITDA/EV, call_break20)               | MARKET      | 4  | 0.89 | 0.91 | 9.0%  | -       | FAIL (LOW_SHARPE, LOW_FITNESS) |
| 283 | add(call_break20, ROE, EBITDA/EV, filter=T)                 | MARKET      | 4  | 1.32 | 1.30 | 9.8%  | PENDING | **IS PASS ★** — SELF_CORRELATION still computing at Brain, all other checks PASS |
| 284 | add(low_vol_21, EBITDA/EV, call_break20)                    | SUBINDUSTRY | 4  | 1.04 | 0.88 | 15.0% | -       | FAIL (LOW_SHARPE, LOW_FITNESS) |
| 285 | add(high_vol_21, EBITDA/EV, call_break20)                   | MARKET      | 4  | 0.30 | 0.21 | 8.8%  | -       | FAIL (LOW_SHARPE, LOW_FITNESS) |
| 286 | add(call_break20, EBITDA/EV, -pcr_vol)                      | MARKET      | 4  | -    | -    | -     | -       | no result recorded — likely timeout/error, never appears in alpha_results.csv |

**Key findings:**

1. **BREAKTHROUGH — dropping low_vol entirely wins:** #283 (call_break20+ROE+EBITDA/EV, no vol factor at all) = S=1.32, F=1.30, TO=9.8%.
   All checks PASS (LOW_SHARPE, LOW_FITNESS, LOW_TURNOVER, HIGH_TURNOVER, CONCENTRATED_WEIGHT, LOW_SUB_UNIVERSE_SHARPE, MATCHES_COMPETITION).
   Only SELF_CORRELATION is still "PENDING" on Brain's side (async check) — genuinely a clean, well-margined IS PASS.
2. **low_vol was actively hurting, not just neutral:** #282 (4-factor, WITH low_vol+ROE) → S=0.89. Same factors minus low_vol (#283) → S=1.32.
   Confirms Batch 058's suspicion: the vol filter dilutes the options+value+quality signal rather than adding a quality screen.
3. **high_vol (reversed direction) also fails (#285, S=0.30)** — confirms neither vol direction adds value; the winning structure needs NO vol factor.
4. **SUBINDUSTRY underperforms MARKET for this structure (#284, S=1.04 vs MARKET's implied higher)** — value/quality/options compound reads better cross-sector than within-sector.
5. **This is structurally the FIRST non-reversal, non-5d-close alpha to reach clean IS PASS.** 9 of the 10 currently-submitted alphas share `rank(-ts_rank(close,5))` — #283 has none of that. If CORR confirms <0.7, this would be a genuinely orthogonal 11th portfolio alpha.

**Next:** Track #283's SELF_CORR (re-run `fix_corr.py --id 283` after it finishes computing — was still PENDING as of 2026-08-06). Meanwhile, refine the winning 3-factor structure (SUBINDUSTRY was worse but untested 4th-factor additions and decay sweep remain) and explore Model-category "Fundamental Scores" derivatives (multi_factor_static_score_derivative, composite_factor_score_derivative — 100% coverage, near-zero competition, never tested) as an alternate quality leg.

---

## Batch 060 — 2026-08-05
**Hypothesis:** Refine #283 — SUBINDUSTRY variant, 4th factor (cashflow_op/assets), decay=6 sweep; explore Model score derivatives
**Alphas:** 5 submitted (#286–#290)
**Results:** 0 eligible / 5 attempted. 2 IS PASS, both CORR-blocked.

| id  | Expression (short)                                          | Neu         | d  | S    | F    | TO    | CORR   | Result |
|-----|-------------------------------------------------------------|-------------|----|------|------|-------|--------|--------|
| 286 | add(call_break20, ROE, EBITDA/EV)                           | SUBINDUSTRY | 4  | 1.75 | 1.52 | 13.1% | 0.8427 | IS PASS → CORR BLOCKED (SUBINDUSTRY high CORR confirmed) |
| 287 | add(call_break20, ROE, EBITDA/EV, cashflow_op/assets)       | MARKET      | 4  | 1.20 | 1.21 |  7.3% | -      | FAIL LOW_SHARPE (cashflow hurts S: 1.32→1.20) |
| 288 | add(call_break20, ROE, EBITDA/EV)                           | MARKET      | 6  | 1.25 | 1.20 |  7.8% | **0.7039** | **IS PASS → CORR BLOCKED (0.0039 above 0.70!)** |
| 289 | add(call_break20, multi_factor_static_score_deriv, EBITDA/EV) | MARKET   | 4  | 0.40 | 0.26 | 11.0% | -      | FAIL ALL (score derivative dead signal) |
| 290 | add(call_break20, composite_factor_score_deriv, EBITDA/EV)  | MARKET      | 4  | 0.40 | 0.26 | 11.0% | -      | FAIL ALL (score derivative dead signal) |

**Key findings:**

1. **#288 (MARKET d=6): CORR=0.7039 — 0.0039 from the barrier!**
   call_break20 + ROE + EBITDA/EV MARKET d=6 gives CORR=0.7039 — only 0.004 above cutoff 0.70.
   This is the closest any signal has gotten to the CORR barrier. We need 0.004 less CORR!

2. **SUBINDUSTRY #286: S=1.75 but CORR=0.8427 (much higher than MARKET's 0.7039).**
   Why: SUBINDUSTRY-neutral call_break20 selects "best options/quality stocks within sub-industry" —
   highly overlapping with the portfolio's SUBINDUSTRY reversal compounds. MARKET is far better.

3. **Decay=6 reduces CORR vs d=4 (for same signal):**
   d=4 (#283): S=1.32, CORR=PENDING
   d=6 (#288): S=1.25, CORR=0.7039
   Higher decay → positions held longer → less overlap with short-term reversal timing → lower CORR.
   Estimate d=4 CORR: ~0.71-0.73 (check fix_corr.py for #283 to confirm).

4. **cashflow_op/assets (4th factor) hurts S: 1.32→1.20 (#287).**
   The call_break20+ROE+EBITDA/EV 3-factor is optimal — adding cashflow adds noise in MARKET.
   Model score derivatives (#289-#290): S=0.40 — completely dead signals in this period.

5. **The 0.0039 gap options:**
   A) Increase decay (d=7): CORR might drop to 0.695, but S might drop to 1.18 (FAIL risk)
   B) Add 4th factor that BOOSTS S while shifting stock selection enough for -0.004 CORR
      Best 4th factor candidates: pcr_vol (options sentiment), r12_2 momentum (anti-reversal filter)
   C) Swap ROE for a different quality metric: different stocks → different CORR

**CRITICAL ACTION: Check #283's CORR (now computed?) via fix_corr.py before running Batch 061.**
   If #283 (MARKET d=4, S=1.32) CORR < 0.70 → we already have a winner without any more work!
   d=4 CORR estimate: 0.71-0.73 (likely blocked, but must confirm).

**NEXT: Batch 061 — 0.004 gap attack: 4-factor additions to #288, d=7 direct push, anti-reversal momentum filter.**

---

## Batch 061 — 2026-08-05
**Hypothesis:** Close 0.0039 CORR gap: 4th factor at d=6 that both boosts S and shifts stock selection; d=7 direct push
**PRIMARY: add r12_2 momentum as 4th factor — anti-reversal filter structurally reduces portfolio overlap**
**Alphas:** 5 submitted (#291–#295)
**Results:** TBD

| id  | Expression (short)                                          | Neu    | d  | S | F | TO | CORR | Result |
|-----|-------------------------------------------------------------|--------|----|---|---|----|------|--------|
| 291 | add(call_break20, ROE, EBITDA/EV, -pcr_vol)                 | MARKET | 6  | ERROR | - | - | - | ERROR: "pcr_vol" = unknown variable (wrong field name) |
| 292 | add(call_break20, ROE, EBITDA/EV, r12_2_momentum)           | MARKET | 6  | 1.16|1.21| 7.3%| -  | FAIL LOW_SHARPE (r12_2 reduces S: 1.25→1.16) |
| 293 | add(call_break20, ROE, EBITDA/EV, reversed_IV_skew)         | MARKET | 6  | 1.24|1.05|15.0%| - | FAIL LOW_SHARPE (barely, S barely misses threshold) |
| 294 | add(call_break20, ROE, EBITDA/EV)                           | MARKET | 7  | 1.23|1.17| 7.1%| - | FAIL LOW_SHARPE (d=7 drops S: 1.25→1.23) |
| 295 | add(call_break20, ROE, EBITDA/EV, -pcr_oi_270)              | MARKET | 6  | 1.23|1.12| 8.4%| - | FAIL LOW_SHARPE (pcr_oi_270 reduces S) |

**Results:** 0 portfolio-eligible / 5 attempted. 0 IS PASS (1 ERROR, 4 LOW_SHARPE).

**Key findings:**

1. **STRUCTURAL SADDLE POINT CONFIRMED — call_break20+ROE+EBITDA/EV MARKET d=6 is the GLOBAL OPTIMUM:**
   #288 (3-factor d=6): S=1.25 (at IS threshold), CORR=0.7039 (0.004 above barrier).
   EVERY modification lowers S below 1.25:
   | Change              | S result | CORR result |
   |---------------------|----------|-------------|
   | d→7 (more decay)    | 1.23     | expected 0.696 (CORR win, but S fails!) |
   | +r12_2 momentum     | 1.16     | unknown |
   | +reversed IV skew   | 1.24     | unknown (barely below threshold) |
   | +pcr_oi_270         | 1.23     | unknown |
   The 3-factor d=6 MARKET structure IS the narrowest viable configuration. More parameters = less alpha.

2. **pcr_vol is NOT a valid Brain field (ERROR).** Correct field: `pcr_vol_20` (20-day expiry).
   From alpha_map_candidates.csv: pcr_vol_20 (coverage=0.70, alphaCount=188), pcr_vol_720, etc.

3. **Cannot close 0.0039 CORR gap without IS failure.** The saddle point is real: CORR<0.70 requires
   changes that push S<1.25. We need a DIFFERENT PRIMARY SIGNAL with both CORR<0.70 AND S≥1.25 simultaneously.

**ALPHA_MAP_CANDIDATES.CSV KEY FINDINGS:**
   - `option_breakeven_720` (coverage=0.71, alphaCount=220): 2-year call option breakeven.
     CORR prediction: MUCH lower than call_break20 (20-day). Long-term options select GROWTH/QUALITY
     stocks expected to rise significantly over 2 years. STRUCTURALLY different from 5-day reversal.
   - Analyst guidance fields (alphaCount=0, coverage=1.0): `min_ebitda_guidance`, `cashflow_per_share_min_guidance` — COMPLETELY UNTESTED by the entire WorldQuant community. Forward-looking management estimates.
   - `pcr_vol_20` (correct field for 20-day PCR by volume): can now test properly.

**NEXT: Batch 062 — option_breakeven_720 (2-year signal = different CORR regime), analyst guidance (untested), pcr_vol_20.**

---

## Batch 062 — 2026-08-08
**Hypothesis:** option_breakeven_720 (2-year options signal) as primary; analyst guidance signals (alphaCount=0); pcr_vol_20 (correct field)
**PRIMARY: Does 720-day option breakeven have lower CORR? Long-term options → growth/quality stocks ≠ 5-day reversal**
**Alphas:** 5 submitted (#296–#300)
**Results:** 1 SUBMITTED / 1 IS PASS CORR-BLOCKED / 3 FAIL

| id  | Expression (short)                                          | Neu    | d  | S    | F    | TO    | CORR   | Result |
|-----|-------------------------------------------------------------|--------|----|----- |------|-------|--------|--------|
| 296 | add(opt_break720/close, ROE, EBITDA/EV)                     | MARKET | 4  | 1.13 | 1.01 |  6.0% | -      | FAIL LOW_SHARPE |
| 297 | add(opt_break720/close, ROE, EBITDA/EV)                     | MARKET | 6  | 1.10 | 0.97 |  5.0% | -      | FAIL LOW_SHARPE,LOW_FITNESS |
| 298 | add(call_break20, ROE, EBITDA/EV, -pcr_vol_20)              | MARKET | 6  | 1.25 | 1.09 | 14.4% | 0.7145 | IS PASS → CORR BLOCKED (measured post-#300 submission) |
| 299 | add(min_ebitda_guidance/EV, call_break20, EBITDA/EV)        | MARKET | 4  | 0.76 | 0.56 |  8.1% | -      | FAIL LOW_SHARPE,LOW_FITNESS |
| 300 | add(cf_per_share_min_guidance/close, call_break20, EBITDA/EV)| MARKET | 4  | 1.33 | 1.20 |  9.8% | <0.70  | **IS PASS → SUBMITTED!** Brain ID: 9qp9bPJ9 |

**Key findings:**

1. **#300 (cashflow_per_share_min_guidance) — BREAKTHROUGH: CORR<0.70 ACHIEVED!**
   Management's minimum CF guidance / price (forward CF yield, floor estimate) combined with
   call_break20 + EBITDA/EV gives S=1.33, F=1.20 AND passes SELF_CORR (first non-reversal alpha!).
   **WHY LOW CORR:** Guidance signals select stocks where management has HIGH CONFIDENCE in
   future cash flows — fundamentally different universe from short-term reversal (oversold stocks).
   Roots registered: ANALYST_REVISION + VOLATILITY + VALUE.

2. **option_breakeven_720 too weak (S=1.10-1.13):** 720-day options breakeven has lower signal
   quality than 20-day (call_break20). The 2-year horizon is more uncertain → noisier prediction.
   At d=4 and d=6 both below IS threshold. Not viable as primary signal alone.

3. **min_ebitda_guidance/EV dead (S=0.76):** EBITDA guidance normalized by EV has no predictive
   power. Contrast with #300: CF/share normalized by stock price works far better.
   Key difference: per-share / price captures INVESTOR PERSPECTIVE (yield), EV normalization does not.

4. **#298 (pcr_vol_20) CORR=0.7145 — caused by adding #300 to portfolio:**
   #298 shares both call_break20 AND EBITDA/EV with #300 → high pairwise CORR.
   The CORR=0.7145 was measured AFTER #300 was submitted (it was 0.7145 WITH #300 in portfolio).
   pcr_vol_20 addition actually RAISED CORR vs the pure 3-factor (0.7039→0.7145): selects more
   options-active stocks which overlap with the now-submitted guidance+options alpha.

5. **New CORR rule learned:** Avoid using call_break20 + EBITDA/EV TOGETHER in new alphas —
   this combination now overlaps with #300 in the 11-alpha portfolio. Use one or the other.

**Submitted to portfolio:** 9qp9bPJ9 (#300, cashflow_per_share_min_guidance/close + call_break20 + EBITDA/EV, MARKET d=4)

**NEXT: Batch 063 — guidance signal family expansion. Avoid (call_break20+EBITDA/EV) combo.
Test: FCF guidance, EPS guidance, option_breakeven_720 as secondary. All MARKET d=4.**

---

## Batch 063 — 2026-08-09
**Hypothesis:** Guidance family expansion with non-overlapping structure; test FCF/EPS guidance; option_break720 as secondary
**CORR AVOIDANCE RULE: no alpha uses call_break20 + EBITDA/EV together (→ #300 overlap)**
**Alphas:** 5 submitted (#301–#305)
**Results:** 0 PASS / 5 FAIL

| id  | Expression (short)                                          | Neu    | d  | S    | F    | TO    | CORR | Result |
|-----|-------------------------------------------------------------|--------|----|----- |------|-------|------|--------|
| 301 | add(CF_guidance/close, call_break20, ROE)                   | MARKET | 4  | 1.15 | 1.02 | 10.1% | -    | FAIL LOW_SHARPE |
| 302 | add(FCF_guidance/close, call_break20, ROE)                  | MARKET | 4  | 1.15 | 1.02 | 10.1% | -    | FAIL LOW_SHARPE |
| 303 | add(EPS_guidance/close, call_break20, ROE)                  | MARKET | 4  | 1.14 | 1.01 | 10.1% | -    | FAIL LOW_SHARPE |
| 304 | add(CF_guidance/close, opt_break720/close, ROE)             | MARKET | 4  | 0.85 | 0.69 |  6.3% | -    | FAIL LOW_SHARPE,LOW_FITNESS |
| 305 | add(FCF_guidance/close, opt_break720/close, EBITDA/EV)      | MARKET | 4  | 1.08 | 0.89 |  6.0% | -    | FAIL LOW_SHARPE,LOW_FITNESS,LOW_SUB_UNIVERSE_SHARPE |

Brain IDs: #301=O0G9jvrd, #302=78zdrANL, #303=78zdrWex, #304=E5GKMbaP, #305=QPGQAQrQ

**Key findings:**

1. **EBITDA/EV is ESSENTIAL — not ROE:**
   #300 (guidance + call_break20 + EBITDA/EV): S=1.33. Switch to ROE (#301-#303): S=1.14-1.15.
   ROE reduces S by 0.18 regardless of which guidance type is used.
   **Why:** EBITDA/EV (enterprise value yield) selects fundamentally cheap companies with high earnings
   power. ROE selects profitable companies, but profitability without value discount = weaker alpha.
   LESSON: in add() compounds, EBITDA/EV must stay as the value anchor.

2. **Guidance signal types are interchangeable WITH ROE (~S=1.15 all):**
   CF guidance, FCF guidance, EPS guidance all produce S≈1.14-1.15 with call_break20+ROE.
   The difference is WHICH quality metric is used, not which guidance type.
   UNTESTED: FCF guidance + EBITDA/EV, EPS guidance + EBITDA/EV (with correct value anchor).

3. **option_breakeven_720 as secondary signal kills the alpha:**
   - With CF guidance + option_break720 + ROE: S=0.85 (terrible) — low coverage restricts universe
   - With FCF guidance + option_break720 + EBITDA/EV: S=1.08, LOW_SUB_UNIVERSE_SHARPE
   - option_break720 coverage=0.71 (vs call_break20 coverage=1.0) → filter=True eliminates too many stocks.
   option_break720 works only as the PRIMARY signal with its own merit, not as a secondary modifier.

4. **#301 = #302 output identical (S=1.15, F=1.02, TO=10.1%):** CF guidance and FCF guidance may
   have near-identical distributions in the Brain dataset, or the overlap in stocks is so high
   that the add() sum is statistically identical.

**NEXT: Batch 064 — test untested guidance+EBITDA/EV combinations; d=3 sweep; 4th-factor additions.**
- FCF/EPS guidance + EBITDA/EV (not ROE — correct value anchor)
- d=3 decay (boost S above 1.33×1.1=1.46 threshold for S-exception if CORR>0.70)
- 4th factor additions: reversal timing (-ts_rank(close,21)), ROE as 4th (alongside EBITDA/EV)

---

## Batch 064 — 2026-08-09
**Hypothesis:** Guidance types with correct EBITDA/EV anchor (not ROE); d=3 sweep; 4th factor additions to #300
**Alphas:** 5 submitted (#306–#310)
**Results:** 0 portfolio-eligible / 4 IS PASS all CORR-blocked / 1 IS FAIL

| id  | Expression (short)                                               | Neu    | d  | S    | F    | TO    | CORR   | Result |
|-----|------------------------------------------------------------------|--------|----|----- |------|-------|--------|--------|
| 306 | add(FCF_guidance/close, call_break20, EBITDA/EV)                 | MARKET | 4  | 1.33 | 1.20 |  9.8% | 0.9998 | IS PASS → CORR BLOCKED |
| 307 | add(EPS_guidance/close, call_break20, EBITDA/EV)                 | MARKET | 4  | 1.33 | 1.20 |  9.8% | 0.9998 | IS PASS → CORR BLOCKED |
| 308 | add(CF_guidance/close, call_break20, EBITDA/EV)                  | MARKET | 3  | 1.37 | 1.25 | 11.5% | 0.9994 | IS PASS → CORR BLOCKED |
| 309 | add(CF_guidance/close, call_break20, EBITDA/EV, -ts_rank(cl,21)) | MARKET | 4  | 1.28 | 1.11 | 18.0% | 0.7376 | IS PASS → CORR BLOCKED (0.0376 above barrier!) |
| 310 | add(CF_guidance/close, call_break20, EBITDA/EV, ROE)             | MARKET | 4  | 1.19 | 1.15 |  8.1% | 0.7376 | FAIL LOW_SHARPE |

Brain IDs: #306=2rpKgmdw, #307=58pvmlAJ, #308=omNYbqRb, #309=gJ83lGLg, #310=zqNWxGEo

**Key findings:**

1. **FCF guidance = CF guidance = EPS guidance in CORR (all 0.9998 with portfolio):**
   Different guidance types produce nearly IDENTICAL portfolio positions when combined with
   call_break20 + EBITDA/EV. Guidance signal differences are overwhelmed by the shared call_break20
   and EBITDA/EV components which dominate the stock selection.

2. **21d reversal drops CORR from 0.9998 → 0.7376 (-0.2622):**
   Adding reversal timing as 4th factor is the ONLY structural change that significantly reduces CORR
   with #300. 0.7376 is 0.0376 above the 0.70 barrier — tantalizingly close.
   The reversal component differentiates positions by selecting guidance-quality stocks that have
   ALSO pulled back 21 days (different subset from #300's unconditional quality selection).

3. **d=3 (faster decay) barely helps CORR: 0.9994 vs 0.9998.** Decay change alone cannot
   differentiate the alpha from #300. Structural signal change (reversal) is needed.

4. **ROE as 4th factor: CORR=0.7376 but S drops below IS threshold (1.19 < 1.25).**
   Same CORR as #309 but IS fails. ROE adds quality but at the cost of signal strength.

5. **NEW GOAL: close 0.0376 CORR gap in guidance+reversal family.**
   Options: A) Longer reversal window (28d, 35d → more differentiated from #300),
            B) Double reversal signal (two windows → reversal gets 2/5 weight in add()),
            C) d=3 + 21d reversal (higher S for S-exception: need S>1.33×1.1=1.463).

**NEXT: Batch 065 — guidance+reversal window sweep (28d, 35d) + double reversal + d=3 combo. 8 alphas.**

---

## Batch 065 — 2026-08-10
**Hypothesis:** Close 0.0376 CORR gap: reversal window sweep (28d, 35d, 5d) + double reversal + d=3 boost
**Alphas:** 8 submitted (#311–#318)
**Results:** 0 portfolio-eligible / 5 IS PASS all CORR-blocked / 3 IS FAIL

| id  | Expression (short)                                               | Neu    | d  | S    | F    | TO    | CORR   | Result |
|-----|------------------------------------------------------------------|--------|----|----- |------|-------|--------|--------|
| 311 | add(CF_guidance/cl, call_break20, EBITDA/EV, -tsrank(cl,28))     | MARKET | 4  | 1.24 | 1.11 | 16.7% | -      | FAIL LOW_SHARPE |
| 312 | add(CF_guidance/cl, call_break20, EBITDA/EV, -tsrank(cl,35))     | MARKET | 4  | 1.21 | 1.10 | 15.8% | -      | FAIL LOW_SHARPE |
| 313 | add(CF_guidance/cl, call_break20, EBITDA/EV, -tsrank21, -tsrank10)| MARKET | 4  | 1.28 | 1.01 | 26.2% | 0.7450 | IS PASS → CORR BLOCKED |
| 314 | add(CF_guidance/cl, call_break20, EBITDA/EV, -tsrank(cl,21))     | MARKET | 3  | 1.35 | 1.12 | 21.0% | 0.7283 | IS PASS → CORR BLOCKED |
| 315 | add(CF_guidance/cl, call_break20, EBITDA/EV, -tsrank(cl,5))      | MARKET | 4  | 1.79 | 1.48 | 25.3% | 0.8173 | IS PASS → CORR BLOCKED (5d=bad direction) |
| 316 | add(FCF_guidance/cl, call_break20, EBITDA/EV, -tsrank(cl,28))    | MARKET | 4  | 1.25 | 1.12 | 16.7% | 0.7235 | IS PASS → CORR BLOCKED |
| 317 | add(EPS_guidance/cl, call_break20, EBITDA/EV, -tsrank(cl,35))    | MARKET | 4  | 1.21 | 1.10 | 15.9% | -      | FAIL LOW_SHARPE |
| 318 | add(CF_guidance/cl, call_break20, EBITDA/EV, -tsrank(cl,28))     | MARKET | 3  | 1.30 | 1.11 | 19.6% | **0.7167** | IS PASS → CORR BLOCKED (new record low!) |

Brain IDs: #311=YPvpKwGA, #312=2rp7zPbP, #313=RRmpQqmj, #314=LLGpakw9, #315=88pz9e8V, #316=npNgR2Yx, #317=A1GwKrVw, #318=wpaRxQv1

**CORR gradient — cumulative reduction from 0.9998 baseline:**

| Config | CORR | Gap to 0.70 |
|--------|------|-------------|
| no reversal (guidance only) | 0.9998 | 0.2998 |
| +21d reversal, d=4 (#309) | 0.7376 | 0.0376 |
| +21d reversal, d=3 (#314) | 0.7283 | 0.0283 |
| +28d reversal, d=4 (FCF, #316) | 0.7235 | 0.0235 |
| **+28d reversal, d=3 (#318)** | **0.7167** | **0.0167** |

Each step: window↑ or decay↓ reduces CORR by ~0.007-0.015. Rate ≈ linear.

**Key findings:**

1. **CORR decreases with LONGER reversal window AND FASTER decay — both matter.**
   28d+d=3 gives best CORR=0.7167. The 0.0167 remaining gap is closest we've been.

2. **5d reversal RAISES CORR to 0.8173 — short windows are WRONG direction.**
   Short reversal overlaps more with the short-term reversal portfolio.
   Rule: reversal window must be LONG (≥21d) to differentiate from portfolio.

3. **Double reversal (21d+10d) RAISES CORR to 0.7450 (vs 0.7376 for single 21d).**
   10d short component adds overlap with short-term reversal alphas → net CORR up, not down.

4. **28d+d=4 FAILS IS (S=1.24) while 28d+d=3 PASSES (S=1.30).**
   d=3 is the minimum decay needed to maintain IS quality with 28d reversal.
   d=2 with 28d: S≈1.38-1.45, might give CORR=0.71 and S-exception possible?

5. **35d reversal fails IS at d=4 (S=1.21); need d=3 or d=2 to save it.**
   35d+d=3 target: CORR≈0.705-0.710, S≈1.26-1.28 (borderline IS).
   35d+d=2 target: CORR≈0.695-0.705, S≈1.34-1.40 (should pass IS).

**EXTRAPOLATED TARGET:** 35d+d=2 or 42d+d=3 should cross the 0.70 barrier.
S-exception path: CLOSED — existing alphas have S=1.8-2.5 (S-exception needs new_S>2.0+).

**NEXT: Batch 066 — window+decay push (35d/42d at d=2-3). 8 alphas.**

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






