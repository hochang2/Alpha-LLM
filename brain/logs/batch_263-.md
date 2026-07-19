# Brain Batch Results — #263 onwards

> Format: one section per batch. Add new batches at the bottom.

---

## How to fill in a batch entry

```
## Batch NNN (YYYY-MM-DD)
**Hypothesis**: what signal/idea you're testing and why
**Config**: decay=X, neutralization=Y, universe=TOP3000

| Alpha ID | Expression (short)          | IS Sharpe | CORR | Result       |
|----------|-----------------------------|-----------|------|--------------|
| 1896     | iv_skew_60 + eps_rev        | 2.08      | 0.61 | ✅ PASS      |
| 1897     | arg_min_21 + iv_skew        | 1.45      | 0.83 | ❌ SELF_CORR |

**Failure pattern**: [SELF_CORR / LOW_SHARPE / LADDER_FAIL / SYNTAX / REVERSION_WARNING]
**Insight**: what this result tells you
**Next batch direction**: what to try next
```

---

<!-- Add batch entries below this line -->
