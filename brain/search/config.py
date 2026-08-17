"""
config.py — Tunable knobs for the Hypothesis -> Field Retrieval -> Rerank ->
Diagnosis pipeline (brain/search/). See docs/field_retrieval_guide.md for the
full pipeline write-up.

Nothing here is a hard exclusion threshold (per the task spec: coverage, PASS
rate, and baseline Sharpe must never remove a field from the candidate pool)
except MIN_COVERAGE_FOR_CATEGORY_PRIOR, which only affects the *category prior*
pass, not semantic/lexical retrieval or reranking.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

_BRAIN_DIR = Path(__file__).resolve().parent.parent
load_dotenv(_BRAIN_DIR / ".env")

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
VOYAGE_API_KEY = os.getenv("VOYAGE_API_KEY")

_ROOT = _BRAIN_DIR.parent
DOCS_DIR = _ROOT / "docs"
DATA_PROCESSED_DIR = _ROOT / "data" / "processed"
RUNS_DIR = DATA_PROCESSED_DIR / "field_retrieval_runs"

DATAFIELDS_CSV = DOCS_DIR / "brain_datafields.csv"
TAG_MAP_CSV = DOCS_DIR / "tag_map.csv"
FIELD_SEARCH_DOCS_PARQUET = DATA_PROCESSED_DIR / "field_search_docs.parquet"
FIELD_BASELINE_PARQUET = DATA_PROCESSED_DIR / "field_baseline.parquet"
FIELD_BASELINE_YEARLY_PARQUET = DATA_PROCESSED_DIR / "field_baseline_yearly.parquet"
FIELD_EMBEDDINGS_PARQUET = DATA_PROCESSED_DIR / "field_embeddings.parquet"
ALPHA_MAP_FIELDS_CSV = DOCS_DIR / "alpha_map_fields.csv"
ALPHA_MAP_REWORK_CSV = DOCS_DIR / "alpha_map_rework.csv"

# Local run logs (cumulative, deduped like field_baseline.parquet) — the
# "deterministic intermediate artifacts" required by the task spec. Supabase
# is the cross-teammate shared copy; these parquet files are the auditable
# local mirror, always written regardless of whether Supabase is configured.
LOG_QUERIES_PARQUET      = DATA_PROCESSED_DIR / "field_retrieval_queries.parquet"
LOG_CANDIDATES_PARQUET   = DATA_PROCESSED_DIR / "field_retrieval_candidates.parquet"
LOG_RERANK_PARQUET       = DATA_PROCESSED_DIR / "field_retrieval_rerank.parquet"
LOG_DIAGNOSTICS_PARQUET  = DATA_PROCESSED_DIR / "field_retrieval_diagnostics.parquet"
LOG_USAGE_PARQUET        = DATA_PROCESSED_DIR / "field_retrieval_usage.parquet"
LOG_RUNS_PARQUET         = DATA_PROCESSED_DIR / "field_retrieval_runs.parquet"

# ── Embedding (Step 3A) ──
# voyage-finance-2 is Voyage AI's finance-domain embedding model — chosen over
# a general-purpose model because the corpus is entirely financial data-field
# descriptions (analyst estimates, fundamentals, price/volume, options). Swap
# to voyage-4-lite if cost/latency matters more than domain fit; re-embedding
# the whole corpus is required after a model change (embeddings from different
# models are not comparable).
EMBEDDING_MODEL = "voyage-finance-2"
EMBEDDING_INPUT_TYPE_DOC = "document"
EMBEDDING_INPUT_TYPE_QUERY = "query"
# rendered_text averages ~800 chars (~230 tokens), max seen ~1900 chars
# (~540 tokens). A payment method is on the Voyage account now (standard
# rate limits, no longer the 3 RPM / 10K TPM no-payment-method cap), so this
# is sized for throughput rather than squeezing under a tight TPM ceiling.
EMBEDDING_BATCH_SIZE = 128
# Request pacing itself lives in embeddings.py's module-level _throttle()
# (shared by every caller — bulk build AND retrieve.py's per-query semantic
# search) so it can't be bypassed by a caller that doesn't know about it.

# ── Retrieval (Step 3) ──
SEMANTIC_TOP_N_PER_QUERY = 40   # semantic hits kept per generated query
LEXICAL_TOP_N_PER_QUERY = 40    # lexical (BM25) hits kept per generated query
CATEGORY_PRIOR_TOP_N = 15       # extra category-matched fields injected per matching category
CANDIDATE_POOL_SIZE = 90        # final union pool size fed into Step 4 (target 50-100)
MIN_COVERAGE_FOR_CATEGORY_PRIOR = 0.0  # no coverage floor by default (spec: don't exclude on coverage)

# ── Reranking (Step 4) ──
RERANK_MODEL = "claude-haiku-4-5-20251001"
RERANK_BATCH_SIZE = 8    # fields per LLM call (keeps prompts small + responses easy to validate)
RERANK_TOP_K = 20         # shortlist size carried into diagnosis/usage generation (configurable 10-30)

# ── Query generation (Step 1) ──
QUERY_GEN_MODEL = "claude-haiku-4-5-20251001"

# ── Usage hypothesis generation (Step 7) ──
USAGE_GEN_MODEL = "claude-haiku-4-5-20251001"
USAGE_GEN_BATCH_SIZE = 5  # fields per LLM call

USAGE_FAMILIES = [
    "level", "delta", "acceleration", "rank", "ts_rank",
    "cross_sectional_relative", "normalized", "ratio",
    "group_relative", "conditional", "regime_aware",
]
