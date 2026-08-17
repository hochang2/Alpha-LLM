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
