# Project CLAUDE.md — Alpha-LLM Pipeline on WorldQuant Brain

## Project Overview

WorldQuant Brain is the **validation engine** for alpha research.
Claude Code analyzes simulation results and generates the next alpha candidates,
forming a closed research loop.

**System layers:**
```
Local Data (prices, fundamentals)
  → EDA / Signal Screening (IC, SHAP, regime analysis)
  → Alpha Design (LLM-guided + domain knowledge)
  → Brain Simulation (FastExpr, IS/OS validation)
  → Results DB (Supabase) + Alpha Memory
  → Next iteration
```

---

## Team Structure

4 members, each owning 1–2 **Root** research domains:

| Member | Root(s) | Data available |
|--------|---------|----------------|
| TBD    | Momentum, Reversal | prices.parquet (full) |
| TBD    | Value, Quality | fundamentals.parquet (SimFin) |
| TBD    | Volume, Liquidity | prices.parquet (volume cols) |
| TBD    | Volatility, Analyst Revision | prices.parquet (realized vol) |

Rules:
- Submit alphas that include at least one of your own Roots.
- Compound alphas connect to all related Roots.
- All results go to the **shared DB** — not private CSVs.

---

## Folder Structure

```
f:/fin/
├── CLAUDE.md
├── data/                        # Central data store (NOT in git — large files, share via Drive/OneDrive)
│   ├── prices.parquet           # OHLCV, S&P1500, 2010-2024 (4.9M rows)
│   ├── features_price.parquet   # 32 price-only features, 2010-2024
│   ├── features_v8.parquet      # 73 features (price + fundamental), 2021-2024
│   ├── fundamentals.parquet     # SimFin quarterly data
│   ├── simfin/                  # Raw SimFin CSVs
│   └── processed/               # field_search_docs.parquet, field_embeddings.parquet,
│                                 # field_baseline*.parquet — brain/search/ + brain/baseline/ outputs
│
├── brain/                       # Brain simulation & submission
│   ├── alphas.py                # Current batch candidates (edit before each run)
│   ├── run.py                   # Batch runner: python run.py
│   ├── api.py                   # Brain API wrapper
│   ├── parser.py                # Result parser (DB-schema-aligned)
│   ├── config.py                # Credentials, paths, settings
│   ├── db.py                    # Supabase connector (insert results)
│   ├── knowledge_tags.py        # Controlled vocabulary for HYPOTHESES tags
│   ├── save_analysis.py         # Save Claude's structured batch analysis to Supabase
│   ├── .env                     # EMAIL / PASSWORD / SUPABASE_URL / SUPABASE_KEY / VOYAGE_API_KEY
│   ├── search/                  # Hypothesis → Field Retrieval → Rerank → Diagnosis pipeline
│   │   ├── hypotheses.py        # CURRENT_HYPOTHESIS — edit before each run
│   │   ├── run_hypothesis.py    # py brain/search/run_hypothesis.py — runs CURRENT_HYPOTHESIS
│   │   └── ...                  # pipeline.py, retrieve.py, rerank.py, diagnosis.py, embeddings.py, etc.
│   ├── baseline/                # Fixed-config baseline simulation over all ~2,646 Brain fields
│   ├── field_docs/              # Builds the field corpus (field_search_docs.parquet) for search/
│   └── utils/
│       ├── alpha_map.py         # Daily research digest (see "Alpha Map" below)
│       ├── lineage.py           # Per-Root experiment lineage
│       ├── backfill.py          # Re-fetch missing yearly data from Brain API
│       ├── fix_corr.py          # Backfill SELF_CORR for passing alphas
│       └── inspect_alpha.py     # Debug: pretty-print all API endpoints for an alpha
│
├── dashboard/                   # Streamlit read-only results/batch/EDA viewer (optional)
│                                 # streamlit run dashboard/app.py
│
├── docs/                        # Active reference files only
│   ├── GUIDE.md                 # Full Korean onboarding + daily workflow guide
│   ├── field_retrieval_guide.md # brain/search/ pipeline technical reference (English)
│   ├── field_search_docs_guide.md # brain/field_docs/ corpus-generation reference (English)
│   ├── tag_map.csv              # Manual tag → category retrieval hints for brain/search/
│   ├── alpha_results.csv        # Local mirror of Supabase worldquant_results (NOT pushed)
│   ├── brain_datafields.csv     # All 2646 Brain data fields with metadata
│   ├── brain_operators.csv      # All 82 Brain FastExpr operators
│   ├── alpha_map_*.csv          # Daily research digest outputs (see "Alpha Map" below)
│   ├── IQC_sample_expressions.pdf  # Sample alpha expressions reference
│   └── archive/                 # Old docs (not deleted, just archived)
│
├── ml/                          # Local signal analysis
│   ├── eda.py                   # Price feature IC/ICIR/regime analysis
│   ├── eda_brain_fields.py      # Brain datafields opportunity map
│   ├── eda_vol_signals.py       # Realized volatility signal IC analysis
│   ├── eda_fundamental_signals.py  # Fundamental IC (local research only)
│   ├── eda_regime_signals.py    # Regime-conditional signal analysis
│   ├── config.py                # Data paths, date ranges
│   ├── lgbm_shap.py             # ML feature importance (secondary)
│   └── reports/                 # EDA output files (regenerated by scripts)
│
└── brain/logs/
    ├── batches.md                # Append batch results here after each run (current range)
    └── batches1-27.md, batches28-51.md, ...  # Archived ranges once batches.md grows too long
```

---

## Running Simulations

```bash
cd f:/fin/brain
python run.py
```

### Before each batch
1. `git pull origin main` — get latest code and results
2. Refresh the daily research digest (see below) if it hasn't run today:
   ```bash
   python brain/utils/alpha_map.py
   ```
3. Run lineage query for your Root → understand what's been tried
   ```bash
   python brain/utils/lineage.py --root MOMENTUM
   ```
4. Edit `brain/alphas.py` with new candidates
5. Check `docs/brain_datafields.csv` for available fields

### After each batch (required — do not skip)

| Step | Command / Action | Saves to |
|------|-----------------|----------|
| 1. Results auto-saved | (run.py does this) | CSV + Supabase `worldquant_results` |
| 2. Register Root | See "DB Save Checklist" below | `alpha_roots` |
| 3. Analyze results | Paste results here, ask Claude | — |
| 4. Save analysis | Edit + run `brain/save_analysis.py` | `analyses` |
| 5. If PASS + SELF_CORR OK → submitted to portfolio | See "DB Save Checklist" | `submitted` |
| 6. Log batch | Append to `brain/logs/batches.md` | git |
| 7. Push | `git add brain/alphas.py brain/search/hypotheses.py brain/logs/batches.md && git commit -m "Batch NNN" && git push` | GitHub |

`docs/alpha_results.csv` is a local mirror of Supabase `worldquant_results` (auto-written by
`run.py`, not manually maintained) — Supabase is the source of truth, so it's **not** pushed;
git tracks code (`alphas.py`, `hypotheses.py`) and the narrative log (`batches.md`), not results.

---

## DB Save Checklist

### 1. alpha_roots — 알파 Root 등록 (배치 직후)

시뮬레이션 완료 후 각 알파가 어느 Root에 속하는지 등록:

```python
import sys; sys.path.insert(0, 'brain')
from db import _get_client
sb = _get_client()

# Root IDs
ROOT = {
    'MOMENTUM':        '1cb517e1-6c3e-45dd-b158-e1139b2f73ef',
    'REVERSAL':        '79776c89-87c0-4af4-9c99-7dc2021ef0fb',
    'VALUE':           'e9dcbece-975d-4b8c-8bfa-6890fb6172b4',
    'QUALITY':         '90b0e867-ee54-4c2d-9ffc-8da79ce1227d',
    'VOLUME':          'b9c99f32-bd4a-4852-9149-9ad290b47b95',
    'LIQUIDITY':       'd392f0bd-2210-4dd2-b811-9cb799d1b3cc',
    'VOLATILITY':      'ffdca690-c1c4-4dd6-b914-150f7b00628c',
    'ANALYST_REVISION':'4c3794aa-8ea9-4db6-a30b-4bc822d9f0f3',
}

# alpha_id는 Supabase alphas 테이블에서 확인
sb.table('alpha_roots').upsert(
    {'alpha_id': '<alpha_uuid>', 'root_id': ROOT['MOMENTUM']},
    on_conflict='alpha_id,root_id'
).execute()
```

복합 Root 알파는 여러 번 upsert (REVERSAL + VOLUME 등).

### 2. analyses — Claude 분석 저장 (분석 완료 후)

`brain/save_analysis.py` 열고 `BATCH_ANALYSES` 채운 뒤 실행:

```bash
python brain/save_analysis.py
```

### 3. submitted — 포트폴리오 실제 제출 기록 (제출 완료 시)

PASS 알파 중 SELF_CORR < 0.7 통과하여 실제 Brain 포트폴리오에 올린 경우에만:

```python
sb.table('submitted').insert({
    'brain_alpha_id': 'le36RxeO',
    'experiment_id':  '<experiment_uuid>',
    'self_corr_value': 0.45,
    'submitted_by':   '팀원이름',
}).execute()
```

---

## Supabase Tables

| 테이블 | 저장 시점 | 내용 |
|--------|-----------|------|
| `alphas` | run.py 자동 | 알파 식 (expression) |
| `experiments` | run.py 자동 | 시뮬레이션 설정 (decay, neutralization 등) |
| `worldquant_results` | run.py 자동 | IS Sharpe, Fitness, Turnover, PASS/FAIL |
| `yearly_stats` | run.py 자동 | 연도별 Sharpe (2019–2023) |
| `alpha_roots` | **수동** (배치 직후) | 알파 → Root 매핑 |
| `analyses` | **수동** (분석 후) | Claude 구조화 분석 JSON |
| `submitted` | **수동** (포트폴리오 제출 시) | 실제 제출 기록 + SELF_CORR 값 |

---

## Field Retrieval Pipeline (pre-alpha-design)

Before hand-picking fields for a new hypothesis, `brain/search/` runs a
Hypothesis → Field Retrieval → Re-ranking → Diagnosis pipeline that separates
"wrong economic hypothesis" from "wrong field selection" — full technical
write-up in [`docs/field_retrieval_guide.md`](docs/field_retrieval_guide.md)
(English); Korean walkthrough in `docs/GUIDE.md` section "4-2b".

```bash
py brain/search/run_hypothesis.py
```

Claude Code overwrites `brain/search/hypotheses.py`'s `CURRENT_HYPOTHESIS`
(hypothesis text, `knowledge_tags.py` tags, hand-drafted search context)
before each run — that's the only file to edit. `--run-by` defaults to
`git config user.name`, so no args are needed. Only `rerank.py` calls an LLM
by default — search-query drafting and usage-hypothesis drafting are done by
Claude Code directly in conversation instead, to minimize paid API dependency
(see `docs/field_retrieval_guide.md` "Closed research loop").

Key principle: retrieval and reranking never use historical Sharpe/PASS rate
to include/exclude a field — that context is surfaced only after the
shortlist is fixed (diagnosis step), so a field with a weak baseline can
still be picked and given a fresh usage hypothesis (e.g. a smoother
transform) rather than silently dropped. Semantic retrieval needs the
`data/processed/field_embeddings.parquet` cache (`py brain/search/embeddings.py
--build`, requires `VOYAGE_API_KEY`); without it, retrieval degrades
gracefully to lexical + category-prior only. Dual-logs to local parquet
(`data/processed/field_retrieval_*.parquet`) and Supabase (`search_runs` etc.,
migration in `docs/GUIDE.md` section 2-1c — applied).

---

## Lineage Workflow

새 알파 설계 전에 내 Root의 계보 확인:

```bash
# 터미널 출력
python brain/utils/lineage.py --root MOMENTUM

# Claude 입력용 JSON 저장
python brain/utils/lineage.py --root MOMENTUM --save
# → docs/lineage_MOMENTUM.json
```

JSON을 대화창에 붙여넣고 Claude에게 다음 알파 생성 요청.

---

## Alpha Map — Daily Research Digest

`brain/utils/alpha_map.py` cross-references `docs/brain_datafields.csv` (all Brain
fields WorldQuant-wide) against our own Supabase history to show what we've
actually tested vs what's available, and where the untapped opportunity is.

```bash
python brain/utils/alpha_map.py          # digest only — refresh the CSVs (fast, no plotting)
python brain/utils/alpha_map.py --plot   # also regenerate ml/reports/*.png charts
```

**Default behavior is digest-only.** The CSVs below regenerate every run and are
meant to be **read by Claude proactively** — at the start of each day's research
session, before designing new `alphas.py` candidates — not just when a chart is
requested. The PNG charts (`ml/reports/alpha_map.png`, `alpha_submitted_tree.png`)
are for on-demand human visual review only and are **opt-in via `--plot`** — do not
regenerate them unless the user asks to see the visualization.

| File | Use for |
|------|---------|
| `docs/alpha_map_category.csv` | Category-level coverage, pass rate, avg opportunity — where are we under-exploring? |
| `docs/alpha_map_fields.csv` | Every field we've used: n_experiments, n_pass, best_sharpe/fitness |
| `docs/alpha_map_dataset.csv` | One level below category (e.g. Fundamental → Fundamental Data vs Footnotes) |
| `docs/alpha_map_candidates.csv` | Unused, high-opportunity MATRIX fields per category — pull directly from here for new batch ideas |
| `docs/alpha_map_rework.csv` | Fields tried ≥3x with 0 PASS — don't reuse as-is, change the approach |
| `docs/alpha_map_submitted.csv` | Full expression + categories for every alpha actually in the portfolio — check before proposing a compound combo that's already been done |

Refresh once per day (first person to start research that day runs it; it's cheap).
When analyzing batch results or proposing next candidates, Claude should check
whether these CSVs are stale (>1 day old) and, if so, suggest re-running the
digest before relying on them.

### Batch mix: refine past signals + explore new ones

Every batch of candidates should combine two modes, not lean 100% on one:

- **Refine** — take a signal that already PASSed or showed promise (check lineage
  output + `alpha_map_fields.csv` / `alpha_map_submitted.csv`) and try to improve
  it: parameter tuning (decay/neutralization/window), operator variants, or
  combining it with a complementary field.
- **Explore** — try a field/category we haven't touched at all, pulled from
  `alpha_map_candidates.csv` (untested, high-opportunity), or a genuinely new
  expression structure.

Don't submit a batch that's entirely one or the other — always propose both kinds
of candidates together so the batch improves proven signals while still
searching for new ones.

**No fixed candidate count.** `run.py` submits through a rolling window
(`CONCURRENT = 3`) — there's no per-simulation cost or hard cap, so batch size
isn't a resource constraint, only a review-effort one. Don't default to ~5
out of habit; scale the batch to how many genuinely distinct, justified
variants exist this cycle (parameter values, operator swaps, compound
partners for refine; untested fields/mechanisms for explore) — propose more
when there's more worth testing.

**Refine vs. pivot, decided per hypothesis after results come back.** When a
batch's results return and it's time to propose the next hypothesis, don't
default to "always a new one" or "always keep tuning the last one" — check
each just-run hypothesis for genuine headroom first:
- **Headroom exists** (a thin-margin PASS, an untested window/compound
  partner, a structural warning like `HIGH_TURNOVER` with an obvious smoothing
  fix not yet tried) → refine the *same* hypothesis further next batch rather
  than abandoning it.
- **No headroom** (repeated FAILs with no plausible untested variant left, or
  it's crossed the exhausted threshold — `>=3` tries, `0` PASS, per
  `alpha_map_hypothesis_frontier.csv`) → retire it and pull a genuinely new
  one from `alpha_map_hypothesis_frontier.csv` (actionable, under-tested
  mechanisms) or lineage, rather than forcing more variants on a dead mechanism.

### Hypothesis tagging — record *why*, before simulation, in a controlled vocabulary

Free-text rationale in `alphas.py` comments gets overwritten every batch and is never
queryable (same failure mode `brain/logs/batches.md` hit once it grew too long). Every
batch's candidates should instead declare their economic rationale structurally:

- Add a `HYPOTHESES` entry above `ALPHAS` in `brain/alphas.py` for each distinct
  mechanism being tested this batch (one GROUP of expression variants = one
  hypothesis), with `tags`, `knowledge`, `observation`, `justification`.
- `tags` must come from `brain/knowledge_tags.py` — this is a controlled, finite
  vocabulary of economic mechanisms (PEAD, value_yield_premium, liquidity_premium,
  etc.). Don't invent a tag inline; add it to that file first, then re-seed
  (`python brain/knowledge_tags.py --seed`).
- Reference the hypothesis key from each `ALPHAS` candidate via `"hypothesis": "<key>"`.
  `run.py` validates every key/tag before submitting anything to Brain.

Before designing new candidates, read (in addition to `alpha_map_candidates.csv` /
`alpha_map_rework.csv`):

| File | Use for |
|------|---------|
| `docs/alpha_map_hypothesis_tags.csv` | Bounded, one row per tag — does this economic mechanism actually pass in this dataset, aggregated across all hypotheses (including exhausted ones) |
| `docs/alpha_map_hypothesis_frontier.csv` | Currently-actionable hypotheses only (promising/exploring/unexplored) — exhausted ones (>=3 tries, 0 PASS) drop out of this file into the tag aggregate above, so it stays small as batches accumulate |

Both regenerate with the normal `python brain/utils/alpha_map.py` digest run — no
extra command to remember. Full per-hypothesis history (including exhausted ones) is a
deliberate drill-down via `python brain/utils/lineage.py --root X`, not something to
read proactively — the point is to prioritize the next batch by which *mechanism* is
plausible and under-tested, not just which *field* hasn't been tried yet.

---

## EDA Scripts

Run these to understand signal quality before Brain submission:

| Script | Purpose | Run when |
|--------|---------|----------|
| `py ml/eda_brain_fields.py` | Brain field opportunity map (competition vs coverage) | Before designing new alpha family |
| `py ml/eda.py` | Price feature IC, ICIR, regime stability, signal decay | Monthly or when adding price signals |
| `py ml/eda_vol_signals.py` | Realized vol signal IC + rolling annual IC | Before vol-domain batch |
| `py ml/eda_fundamental_signals.py` | Fundamental IC (local only, not for Brain submission) | Before fundamental research |

**Outputs:** `ml/reports/` — plots (.png) and summaries (.csv, .txt)

---

## Alpha Column Schema (CSV → DB)

`docs/alpha_results.csv` columns:

| Column | Type | Notes |
|--------|------|-------|
| `id` | int | local sequence |
| `brain_alpha_id` | str | Brain alpha ID |
| `expression` | str | FastExpr expression |
| `sharpe` | float | IS Sharpe ratio |
| `fitness` | float | IS Fitness (must ≥ 1.0 to pass) |
| `turnover_pct` | float | IS turnover % |
| `passed` | PASS/FAIL | overall result |
| `fail_reason` | str | e.g., LOW_FITNESS, HIGH_TURNOVER |
| `region/universe/delay/decay/neutralization` | str/int | simulation config |
| `sharpe_YYYY` | float | yearly IS Sharpe (2019–2023) |
| `sharpe_std/min/max` | float | yearly Sharpe spread |

---

## Brain Submission Rules

- SELF_CORR < 0.7 required (checked automatically by Brain).
- Fundamental signals with quarterly update → IS_LADDER failure. Avoid direct submission.
- HIGH_TURNOVER: turnover > 70% fails. Use decay to reduce.
- LOW_FITNESS: fitness < 1.0. Raise Sharpe or reduce turnover.
- Always record batch results in `brain/logs/batches.md`.

---

## Structured Result Analysis (Claude's role)

When a batch completes, share results and ask Claude to analyze:

```json
{
  "observations": ["..."],
  "inferences": ["..."],
  "failure_types": ["LOW_FITNESS", "HIGH_TURNOVER"],
  "recommended_actions": ["..."],
  "confidence": 0.75
}
```

Claude reads: current `docs/alpha_results.csv` + EDA reports + batch context.

---

## Key References

| File | Content |
|------|---------|
| `docs/GUIDE.md` | Full Korean onboarding + daily workflow walkthrough |
| `docs/field_retrieval_guide.md` | `brain/search/` pipeline technical reference (English) |
| `docs/field_search_docs_guide.md` | `brain/field_docs/` corpus-generation reference (English) |
| `docs/tag_map.csv` | Category priors per hypothesis tag, used by `brain/search/retrieve.py` |
| `docs/brain_datafields.csv` | All Brain fields: category, coverage, alphaCount |
| `docs/brain_operators.csv` | All FastExpr operators |
| `docs/IQC_sample_expressions.pdf` | Sample alpha expressions |
| `docs/alpha_results.csv` | All simulation results |
| `brain/logs/batches.md` | Batch-by-batch notes |
| `docs/archive/brain_guide.md` | Brain platform reference |
| `docs/archive/failure_analysis.md` | Failure taxonomy |

---

## Code Standards

- All code, comments, plot labels, log messages in **English**.
- No Korean in any `.py` file, plot title, axis label, or legend.
- `passed` column values: `"PASS"` / `"FAIL"` (not emoji).
- Config columns use snake_case: `unit_handling`, `nan_handling`.
- One script per analysis stage.
