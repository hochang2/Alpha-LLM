"""
retrieve.py — Candidate Retrieval (Step 3).

Runs every generated query through semantic + lexical retrieval, adds a
category-prior pass, unions everything by field_id, and keeps full retrieval
evidence per field (why it was retrieved) for the LLM reranker and for
logging. Prioritizes recall: nothing here removes a field for having a poor
historical baseline — history isn't even loaded at this stage.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config
import lexical
import embeddings
from field_corpus import load_corpus
from tag_context import preferred_categories


def retrieve_candidates(search_context: dict, tags: list[str], corpus: pd.DataFrame = None) -> pd.DataFrame:
    """Returns one row per candidate field_id with retrieval evidence columns:
    semantic_best_score, lexical_best_score, matched_queries (list),
    category_match (bool), retrieval_sources (list), n_query_matches (int).
    """
    if corpus is None:
        corpus = load_corpus()
    field_meta = corpus.set_index("field_id")

    queries = search_context.get("queries", [])
    if not queries:
        raise ValueError("search_context has no queries")

    semantic_on = embeddings.embeddings_available()
    bm25 = lexical.build_or_load_index(corpus)

    # field_id -> evidence accumulator
    evidence: dict[str, dict] = {}

    def _touch(field_id, source, query, score):
        if field_id not in evidence:
            evidence[field_id] = {
                "semantic_best_score": None, "lexical_best_score": None,
                "matched_queries": set(), "retrieval_sources": set(),
            }
        e = evidence[field_id]
        e["matched_queries"].add(query)
        e["retrieval_sources"].add(source)
        if source == "semantic":
            e["semantic_best_score"] = max(score, e["semantic_best_score"] or float("-inf"))
        elif source == "lexical":
            e["lexical_best_score"] = max(score, e["lexical_best_score"] or float("-inf"))

    for q in queries:
        if semantic_on:
            for field_id, score in embeddings.semantic_search(q, top_n=config.SEMANTIC_TOP_N_PER_QUERY):
                _touch(field_id, "semantic", q, score)
        for field_id, score in bm25.search(q, top_n=config.LEXICAL_TOP_N_PER_QUERY):
            _touch(field_id, "lexical", q, score)

    # Category prior: inject additional fields from the tags' preferred
    # categories that multi-query retrieval didn't already surface. This is a
    # PRIOR (extra recall), never a filter — see tag_context.py docstring.
    cats = preferred_categories(tags)
    if cats:
        cat_pool = corpus[corpus["category"].isin(cats) & (corpus["coverage"] >= config.MIN_COVERAGE_FOR_CATEGORY_PRIOR)]
        cat_pool = cat_pool.sort_values("coverage", ascending=False)
        injected = 0
        for _, row in cat_pool.iterrows():
            if injected >= config.CATEGORY_PRIOR_TOP_N * max(len(cats), 1):
                break
            fid = row["field_id"]
            if fid not in evidence:
                evidence[fid] = {
                    "semantic_best_score": None, "lexical_best_score": None,
                    "matched_queries": set(), "retrieval_sources": {"category_prior"},
                }
                injected += 1
            else:
                evidence[fid]["retrieval_sources"].add("category_prior")

    for fid, e in evidence.items():
        e["category_match"] = fid in field_meta.index and field_meta.loc[fid, "category"] in cats

    rows = []
    for fid, e in evidence.items():
        if fid not in field_meta.index:
            continue  # stale id from an out-of-date index; corpus is the source of truth
        meta = field_meta.loc[fid]
        rows.append({
            "field_id": fid,
            "category": meta["category"],
            "dataset": meta["dataset"],
            "type": meta["type"],
            "coverage": meta["coverage"],
            "alphaCount": meta["alphaCount"],
            "description": meta["description"],
            "semantic_best_score": e["semantic_best_score"],
            "lexical_best_score": e["lexical_best_score"],
            "n_query_matches": len(e["matched_queries"]),
            "matched_queries": sorted(e["matched_queries"]),
            "category_match": e["category_match"],
            "retrieval_sources": sorted(e["retrieval_sources"]),
        })

    df = pd.DataFrame(rows)
    if df.empty:
        return df

    # Recall-preserving trim to the target pool size: broadest-coverage fields
    # first (matched by more distinct queries / more sources), tie-broken by
    # best available score — NOT by historical performance.
    best_score = df[["semantic_best_score", "lexical_best_score"]].max(axis=1).astype(float).fillna(0.0)
    df["_rank_key"] = (
        df["n_query_matches"] * 10
        + df["retrieval_sources"].apply(len)
        + best_score.rank(pct=True)
    )
    df = df.sort_values("_rank_key", ascending=False).drop(columns="_rank_key")
    if len(df) > config.CANDIDATE_POOL_SIZE:
        df = df.head(config.CANDIDATE_POOL_SIZE)
    return df.reset_index(drop=True)


if __name__ == "__main__":
    import json
    ctx = {
        "queries": [
            "analyst earnings estimate revisions",
            "changes in analyst forecasts and consensus earnings",
            "analyst recommendation upgrades and downgrades",
        ],
    }
    cands = retrieve_candidates(ctx, ["analyst_underreaction"])
    print(f"{len(cands)} candidates")
    print(cands[["field_id", "category", "n_query_matches", "retrieval_sources"]].head(15).to_string())
