# Field Retrieval Pipeline (`brain/search/`)

Sits **upstream** of the existing `brain/alphas.py` + `run.py` simulation flow.
Its job is to separate two failure modes that otherwise get conflated when an
alpha batch fails:

- **wrong economic hypothesis** — the mechanism itself doesn't hold in this
  data/universe, vs.
- **wrong field selection** — the mechanism might hold, but the fields chosen
  to represent it were a poor pick, or were used the wrong way.

Given a plain-English hypothesis + one or more `knowledge_tags.py` tags, the
pipeline retrieves and diagnoses candidate Brain data fields *before* any
alpha expression is written, so field choice can be validated independently
of simulation results.

## Architecture

```
⓪ Hypothesis Generation           Claude Code, in conversation — reviews lineage/alpha_map output or theory, overwrites hypotheses.py's CURRENT_HYPOTHESIS
① Hypothesis (input: hypotheses.py's CURRENT_HYPOTHESIS, or --hypothesis/--tags/--context-json)
② Search Context Generation      Claude Code writes it into CURRENT_HYPOTHESIS["context"] (query_gen.py LLM call skipped by default)
③ Candidate Retrieval             retrieve.py        hybrid: semantic (Voyage) + lexical (BM25) + category prior, unioned to 50-100
④ Semantic Re-ranking             rerank.py           LLM rubric (mechanism/measurement/direction/data_usability), top 10-30 shortlisted — the ONLY LLM call in the default path
⑤ Field Diagnosis                 diagnosis.py        baseline Sharpe/fitness, yearly stability, our experiment coverage — AFTER shortlist is fixed
⑥ Usage Hypothesis Generation     Claude Code drafts it from the printed shortlist/diagnostics (usage_gen.py LLM call skipped by default; --usage-gen opts back in)
─────────────────────────────────────────────────────────────────────────────────────────
⑦ Alpha Generation                Claude Code drafts brain/alphas.py HYPOTHESES + ALPHAS entries directly, in conversation
⑧ Brain Simulation                (out of scope — brain/run.py, existing flow)
⑨ Knowledge DB Update             (out of scope — brain/logs/batches.md, alpha_roots, etc., existing flow)
```

`pipeline.py` orchestrates ②–⑥ and logs every stage via `db_log.py`. Steps ⓪②⑥⑦ are
performed by Claude Code directly in the research conversation, not by dedicated
LLM-calling scripts — see "Closed research loop" below for why and how.

## Core design principle — history is diagnostic-only

**Historical Sharpe / PASS rate / coverage never gates retrieval or
reranking.** Steps ③④ (candidate retrieval, semantic reranking) score fields
purely on semantic/economic fit to the hypothesis — the LLM in `rerank.py` is
never shown baseline performance. Diagnosis (Step ⑤) runs strictly *after*
the shortlist is fixed, and surfaces performance as context for Step ⑥
(e.g. "this field showed `HIGH_TURNOVER` — consider a smoother transform"),
never as a reason to drop a field. This was explicitly validated in smoke
testing: `fscore_bfl_momentum` (baseline_sharpe = -0.43, `LOW_FITNESS`)
still scored 18/20 in reranking on semantic grounds, and Step ⑥ proposed a
`ts_rank` transform addressing the structural warning instead of skipping
the field.

`docs/tag_map.csv` (category priors per tag) is a manual hint that adds
candidates to the pool; it is never a scoring formula.

## Closed research loop

Decided explicitly to minimize paid API dependency: **rerank.py is the only
stage that calls an LLM by default.** Hypothesis generation, search-query
drafting, and usage-hypothesis drafting are all performed by Claude Code
directly in the research conversation instead of by dedicated scripts —
these don't add metered API cost the way a standalone Anthropic-calling
script would, and the user explicitly rejected building `hypothesis_gen.py`
/ `alpha_gen.py` scripts for this reason.

The loop:

1. **Claude Code proposes the next hypothesis** — first checks whether the
   just-run hypothesis still has headroom (thin-margin PASS, untested
   window/compound partner, a structural warning with an obvious fix not yet
   tried): if so, refine that same hypothesis rather than pivoting. Only once
   it's exhausted (`>=3` tries, `0` PASS, per `alpha_map_hypothesis_frontier.csv`
   — see CLAUDE.md's "Batch mix" section) does it pull a genuinely new one, from
   lineage (`brain/utils/lineage.py --root X`), `alpha_map_hypothesis_frontier.csv`
   (actionable, under-tested mechanisms), or domain theory — and overwrites
   `brain/search/hypotheses.py`'s `CURRENT_HYPOTHESIS`: the hypothesis text,
   `tags` (from `brain/knowledge_tags.py`), and a hand-drafted `context`
   (entity/measurement/direction/time_property/queries — the same shape
   `query_gen.py` would produce, replacing its LLM call). One hypothesis at
   a time, overwritten each cycle — same convention as `alphas.py`; history
   of past hypotheses/queries is preserved in Supabase
   (`search_runs`/`search_queries`), not in this file.
2. **User runs**:
   ```bash
   py brain/search/run_hypothesis.py
   ```
   (`--run-by` defaults to `git config user.name`, so no args needed on a
   normal clone.) This wires `CURRENT_HYPOTHESIS["context"]` straight into
   `pipeline.run_pipeline(search_context=...)`, skipping Step ② (query_gen).
   Only Step ④ (rerank) calls an LLM; Step ⑥ (usage_gen) is skipped too
   unless `--usage-gen` is passed. Prints Shortlist / Diagnostics /
   Experiment-summary tables.
3. **User pastes those tables to Claude Code.**
4. **Claude Code drafts usage hypotheses** (level/delta/rank/... per field,
   same intent as `usage_gen.py`) **and concrete `brain/alphas.py`
   candidates** (HYPOTHESES + ALPHAS entries, following the existing
   Batch-NNN format) directly in conversation — this is also where real
   FastExpr correctness gets checked (VECTOR field handling, exact
   `brain_operators.csv` syntax) before anything consumes paid Brain
   simulation quota.
5. **User runs `run.py`**, shares results back; Claude Code analyzes,
   saves what needs saving (DB Save Checklist), and proposes the next
   hypothesis — back to step 1.

`pipeline.py`'s raw CLI (`--hypothesis`/`--tags`/`--context-json`) still
works standalone for ad-hoc runs that don't go through `hypotheses.py` —
see below — and `query_gen.py`/`usage_gen.py` still exist and work if a
future need calls for LLM-generated queries or usage hypotheses again
(`--usage-gen` flag; omitting `--context-json` from `pipeline.py` falls
back to `query_gen.py`).

## Running it

Preferred path — via the `hypotheses.py` queue (see "Closed research loop"
above):

```bash
py brain/search/run_hypothesis.py
```

Raw CLI, for ad-hoc hypotheses not (yet) added to `hypotheses.py`:

```bash
py brain/search/pipeline.py \
  --hypothesis "Analyst upward earnings revisions are incorporated slowly into prices and therefore predict subsequent positive returns." \
  --tags analyst_underreaction \
  --context-json path/to/context.json \
  --run-by yourname \
  --pool-size 90 \
  --top-k 20
```

`--tags` accepts one or more tags from `brain/knowledge_tags.py` (validated
before any LLM call). `--pool-size` overrides `config.CANDIDATE_POOL_SIZE`
(default 90), `--top-k` overrides `config.RERANK_TOP_K` (default 20).
`--context-json` points to a Claude-Code-authored search context JSON
(entity/measurement/direction/time_property/queries) and skips the
query_gen LLM call; omit it to fall back to `query_gen.py`.

Individual stages can also be run/tested standalone — every module in
`brain/search/` has a `__main__` smoke test (e.g. `py brain/search/rerank.py`
runs query_gen → retrieve → rerank on the hardcoded analyst_underreaction
example).

Output: `run_pipeline()` returns a dict with every stage's raw DataFrame
(`search_context`, `candidates`, `ranked`, `shortlist`, `diagnostics`,
`experiment_history`, `experiment_summary`, `usage_hypotheses`) for
inspection in a notebook/REPL, in addition to what gets logged.

## Configuration (`brain/search/config.py`)

| Knob | Default | Notes |
|------|---------|-------|
| `EMBEDDING_MODEL` | `voyage-finance-2` | Finance-domain Voyage model. Re-embedding required if changed. |
| `SEMANTIC_TOP_N_PER_QUERY` / `LEXICAL_TOP_N_PER_QUERY` | 40 / 40 | Hits kept per generated query, before union/dedup. |
| `CATEGORY_PRIOR_TOP_N` | 15 | Extra fields injected per tag-matched category. |
| `CANDIDATE_POOL_SIZE` | 90 | Final pool size into reranking (target range 50-100). |
| `MIN_COVERAGE_FOR_CATEGORY_PRIOR` | 0.0 | Only affects the category-prior pass — never a hard filter elsewhere. |
| `RERANK_MODEL` / `RERANK_TOP_K` | `claude-haiku-4-5-20251001` / 20 | Shortlist size carried into diagnosis/usage-gen (10-30 typical). |
| `QUERY_GEN_MODEL`, `USAGE_GEN_MODEL` | `claude-haiku-4-5-20251001` | Only used if `--context-json`/`hypotheses.py` context is omitted, or `--usage-gen` is passed — both stages are skipped by default (see "Closed research loop"). `RERANK_MODEL` is the only one that always runs. |
| `USAGE_FAMILIES` | level, delta, acceleration, rank, ts_rank, cross_sectional_relative, normalized, ratio, group_relative, conditional, regime_aware | Controlled vocabulary for Step ⑥ suggestions. |

## Data dependencies

- **Field corpus**: `data/processed/field_search_docs.parquet`, built by
  `brain/field_docs/` (not part of this pipeline — generate it first if
  missing: `python brain/field_docs/generate.py`).
- **Embeddings**: `data/processed/field_embeddings.parquet`, built by
  `py brain/search/embeddings.py --build`. Requires `VOYAGE_API_KEY` in
  `brain/.env` (sign up at https://dashboard.voyageai.com/); a paid Voyage
  plan is on the account (60 req/min throttle in `embeddings.py`'s
  `_throttle()`). If the cache is ever missing/stale, `retrieve.py`
  degrades gracefully to lexical (BM25) + category-prior only rather than
  erroring.
- **Baseline diagnostics**: `data/processed/field_baseline.parquet` /
  `field_baseline_yearly.parquet` (from `brain/baseline/`, see
  `project_field_baseline_collection` memory).
- **Experiment history**: reuses `brain/utils/alpha_map.py`'s
  `fetch_our_history()` / `extract_fields()` against Supabase — same
  expression-tokenization logic as `docs/alpha_map_fields.csv`, not a
  separate reimplementation.

## Logging — dual write (Step, `db_log.py`)

Every stage writes to **both**:

1. **Local parquet** (always, cumulative, dedup-on-append) under
   `data/processed/`: `field_retrieval_runs.parquet`,
   `field_retrieval_queries.parquet`, `field_retrieval_candidates.parquet`,
   `field_retrieval_rerank.parquet`, `field_retrieval_diagnostics.parquet`,
   `field_retrieval_usage.parquet`. This is the research-auditable local
   record and never fails silently — it's written before the Supabase
   attempt.
2. **Supabase** (`search_runs`, `search_queries`, `retrieval_candidates`,
   `reranking_results`, `field_diagnostics`, `usage_hypotheses`) — the
   team-shared copy (migration in `docs/GUIDE.md` section "2-1c" applied).
   If a table is ever missing (e.g. a fresh Supabase project), `db_log.py`
   logs a "table not found" warning per stage and continues — local
   parquet never blocks on it.

A single `run_id` (uuid4, client-generated) ties rows together across both
local parquet and Supabase, so they stay joinable even if one side's insert
fails independently.

## Known limitations / V1 non-goals (deliberate)

- No learned ranking model, no Recall@K optimization — retrieval is
  hybrid-heuristic by design.
- No auto-discard on baseline/PASS/coverage, no single-field
  auto-selection — a human (or Step ⑦ alpha generation) makes the final
  call from the shortlist + usage hypotheses.
- Not built for scale beyond ~2,646 Brain fields — no vector DB, no
  approximate nearest-neighbor index; a plain numpy cosine-similarity
  matrix is sufficient at this corpus size.
- Semantic retrieval requires the embedding cache (see "Data dependencies").
  `embeddings.py --build` is resumable (skips already-cached field_ids) and
  paid, so run it yourself — don't delegate the full build to an agent.
