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
