"""
pipeline.py — Orchestrator for the Hypothesis -> Field Retrieval -> Rerank ->
Diagnosis pipeline (Steps 1-7). Stops right before Alpha Generation (Step 8
in the original architecture diagram, out of scope here — the existing
brain/alphas.py + run.py flow takes over from the usage hypotheses this
produces).

    Step 1  query_gen.generate_search_context      hypothesis+tags -> queries
    Step 2  field_corpus.load_corpus                (reuses brain/field_docs/ output)
    Step 3  retrieve.retrieve_candidates             hybrid union, 50-100 candidates
    Step 4  rerank.rerank_candidates                 LLM rubric -> top-K shortlist
    Step 5  diagnosis.diagnose_fields                baseline/yearly/coverage/history
    Step 6  experiment_memory.get_field_experiment_history  past expressions using each field
    Step 7  usage_gen.generate_usage_hypotheses       level/delta/rank/... per field
    (log)   db_log.*                                  local parquet + Supabase, every stage

By default, only Step 4 (rerank) calls an LLM API:
  - Step 1 is skipped when --context-json is supplied — Claude Code writes the
    structured search context (entity/measurement/direction/time_property/
    queries) directly during hypothesis drafting, in the conversation, at no
    extra API cost, instead of query_gen.py calling Anthropic for it.
  - Step 7 is skipped by default (--usage-gen opts back in) — Claude Code
    drafts usage hypotheses from the printed diagnostics/experiment_summary
    directly in conversation instead of usage_gen.py calling Anthropic for it.
This is a deliberate cost/API-dependency decision, not a fallback path — see
docs/field_retrieval_guide.md "Closed research loop".

Run:
    py brain/search/pipeline.py --hypothesis "..." --tags analyst_underreaction \\
        --context-json path/to/context.json --run-by yourname

context.json shape (validated against query_gen.SearchContext):
    {"entity": [...], "measurement": [...], "direction": [...],
     "time_property": [...], "queries": [...]}

Every stage's raw output is also returned in the result dict for inspection
(e.g. in a notebook or REPL), not just logged — "research-auditable" per the
task spec.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config
from tag_context import validate_tags
from query_gen import generate_search_context, SearchContext
from field_corpus import load_corpus
from retrieve import retrieve_candidates
from rerank import rerank_candidates
from diagnosis import diagnose_fields
from experiment_memory import get_field_experiment_history, summarize_field_experiments
from usage_gen import generate_usage_hypotheses
import db_log


def run_pipeline(hypothesis: str, tags: list[str], run_by: str = "unknown",
                  rerank_top_k: int = None, candidate_pool_size: int = None,
                  search_context: dict = None, run_usage_gen: bool = False) -> dict:
    validate_tags(tags)

    config_snapshot = {
        "semantic_top_n_per_query": config.SEMANTIC_TOP_N_PER_QUERY,
        "lexical_top_n_per_query": config.LEXICAL_TOP_N_PER_QUERY,
        "category_prior_top_n": config.CATEGORY_PRIOR_TOP_N,
        "candidate_pool_size": candidate_pool_size or config.CANDIDATE_POOL_SIZE,
        "rerank_top_k": rerank_top_k or config.RERANK_TOP_K,
        "embedding_model": config.EMBEDDING_MODEL,
        "rerank_model": config.RERANK_MODEL,
    }
    run_id = db_log.log_search_run(hypothesis, tags, run_by, config_snapshot)
    print(f"[pipeline] run_id={run_id}")

    if search_context is not None:
        print("[pipeline] Step 1: using supplied search context (query_gen LLM call skipped)...")
        search_context = SearchContext.model_validate(search_context).model_dump()
    else:
        print("[pipeline] Step 1: generating search context...")
        search_context = generate_search_context(hypothesis, tags)
    db_log.log_search_queries(run_id, search_context)
    print(f"  queries: {search_context['queries']}")

    print("[pipeline] Step 2/3: retrieving candidates...")
    corpus = load_corpus()
    if candidate_pool_size:
        config.CANDIDATE_POOL_SIZE = candidate_pool_size
    candidates = retrieve_candidates(search_context, tags, corpus=corpus)
    db_log.log_retrieval_candidates(run_id, candidates)
    print(f"  {len(candidates)} candidates retrieved")

    print("[pipeline] Step 4: reranking...")
    ranked = rerank_candidates(candidates, hypothesis, tags, search_context, top_k=rerank_top_k)
    db_log.log_reranking_results(run_id, ranked)
    shortlist = ranked[ranked["shortlisted"]].reset_index(drop=True)
    print(f"  shortlisted {len(shortlist)} of {len(ranked)}")

    print("[pipeline] Step 5: diagnosing shortlisted fields...")
    diagnostics = diagnose_fields(shortlist["field_id"].tolist())
    db_log.log_field_diagnostics(run_id, diagnostics)

    print("[pipeline] Step 6: pulling experiment memory...")
    history = get_field_experiment_history(shortlist["field_id"].tolist())
    exp_summary = summarize_field_experiments(history, shortlist["field_id"].tolist())

    if run_usage_gen:
        print("[pipeline] Step 7: generating usage hypotheses...")
        usages = generate_usage_hypotheses(shortlist, hypothesis, tags, diagnostics, exp_summary)
        db_log.log_usage_hypotheses(run_id, usages)
        print(f"  {len(usages)} usage hypotheses across {usages['field_id'].nunique() if not usages.empty else 0} fields")
    else:
        print("[pipeline] Step 7: skipped (usage_gen LLM call) — paste the shortlist/diagnostics "
              "below to Claude Code, which drafts usage hypotheses + alpha expressions directly.")
        usages = pd.DataFrame()

    return {
        "run_id": run_id,
        "search_context": search_context,
        "candidates": candidates,
        "ranked": ranked,
        "shortlist": shortlist,
        "diagnostics": diagnostics,
        "experiment_history": history,
        "experiment_summary": exp_summary,
        "usage_hypotheses": usages,
    }


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # LLM text may contain non-cp949 unicode (em dash etc.)

    import argparse
    import json
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--hypothesis", required=True)
    p.add_argument("--tags", required=True, nargs="+", help="one or more knowledge_tags.py tags")
    p.add_argument("--run-by", default="unknown")
    p.add_argument("--top-k", type=int, default=None, help="override RERANK_TOP_K")
    p.add_argument("--pool-size", type=int, default=None, help="override CANDIDATE_POOL_SIZE")
    p.add_argument("--context-json", type=str, default=None,
                    help="path to a Claude-Code-authored search context JSON "
                         "(entity/measurement/direction/time_property/queries) — "
                         "skips the query_gen LLM call when given")
    p.add_argument("--usage-gen", action="store_true",
                    help="opt back into the usage_gen LLM call (Step 7). Default: "
                         "skipped, Claude Code drafts usage hypotheses from the printed "
                         "shortlist/diagnostics instead")
    args = p.parse_args()

    search_context = None
    if args.context_json:
        with open(args.context_json, "r", encoding="utf-8") as f:
            search_context = json.load(f)

    result = run_pipeline(args.hypothesis, args.tags, run_by=args.run_by,
                           rerank_top_k=args.top_k, candidate_pool_size=args.pool_size,
                           search_context=search_context, run_usage_gen=args.usage_gen)

    print("\n=== Shortlist ===")
    cols = ["field_id", "category", "total_score", "reasoning"]
    print(result["shortlist"][[c for c in cols if c in result["shortlist"].columns]].to_string())

    print("\n=== Diagnostics ===")
    print(result["diagnostics"].to_string())

    print("\n=== Usage hypotheses ===")
    print(result["usage_hypotheses"].to_string())
