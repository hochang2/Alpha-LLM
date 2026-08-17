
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

