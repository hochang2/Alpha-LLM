"""
field_corpus.py — Canonical field search index (Step 2).

The actual corpus-generation work already happened in brain/field_docs/
(normalize.py + llm_enrich.py -> data/processed/field_search_docs.parquet,
one row per WorldQuant field_id, MATRIX/VECTOR fields already deduplicated at
the field_id level — see brain/field_docs/normalize.py's docstring). This
module does NOT regenerate that corpus; it only loads it and exposes the
minimal view retrieval/reranking need, plus a light join against
alpha_map_fields.csv so retrieval evidence can note "we've used this field
before" without turning that into a ranking signal (see retrieve.py /
rerank.py — history is surfaced, never used to score).
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config

_CORPUS_CACHE = None


def load_corpus(force_reload: bool = False) -> pd.DataFrame:
    """One row per field_id: field_id, category, dataset, type, coverage,
    alphaCount, description, rendered_text (+ the raw enrichment columns,
    kept for diagnosis/usage-gen context). Raises if the field_docs corpus
    hasn't been generated yet.
    """
    global _CORPUS_CACHE
    if _CORPUS_CACHE is not None and not force_reload:
        return _CORPUS_CACHE

    if not config.FIELD_SEARCH_DOCS_PARQUET.exists():
        raise FileNotFoundError(
            f"{config.FIELD_SEARCH_DOCS_PARQUET} not found. Generate it first: "
            f"python brain/field_docs/generate.py"
        )
    df = pd.read_parquet(config.FIELD_SEARCH_DOCS_PARQUET)

    df = df.rename(columns={
        "source_category": "category",
        "source_dataset": "dataset",
        "source_type": "type",
        "source_coverage": "coverage",
        "source_alphaCount": "alphaCount",
        "source_description": "description",
    })
    df["coverage"] = pd.to_numeric(df["coverage"], errors="coerce").fillna(0.0)
    df["alphaCount"] = pd.to_numeric(df["alphaCount"], errors="coerce").fillna(0.0)

    _CORPUS_CACHE = df.reset_index(drop=True)
    return _CORPUS_CACHE


def corpus_coverage_report() -> dict:
    """How complete is the corpus relative to docs/brain_datafields.csv? Useful
    sanity check to print before a retrieval run — a stale/partial corpus
    silently shrinks recall."""
    all_fields = pd.read_csv(config.DATAFIELDS_CSV)
    corpus = load_corpus()
    total = len(all_fields)
    have = corpus["field_id"].nunique()
    return {"total_fields": total, "corpus_fields": have, "missing": total - have}


if __name__ == "__main__":
    report = corpus_coverage_report()
    print(f"Canonical field corpus: {report['corpus_fields']} / {report['total_fields']} fields "
          f"({report['missing']} missing)")
    df = load_corpus()
    print(df[["field_id", "category", "dataset", "type", "coverage"]].head(5).to_string())
