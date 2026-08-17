"""
tag_context.py — Load brain/knowledge_tags.py (mechanism descriptions) joined
with docs/tag_map.csv (retrieval hints: categories + keywords) for a set of
tags. Shared by query_gen.py, retrieve.py (category prior) and rerank.py
(context for the LLM judge).

tag_map.csv is a manually maintained PRIOR, not the retrieval engine itself —
see docs/tag_map.csv header / field_retrieval_guide.md. Don't compute final
relevance scores from it; only use it for hints/context.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # brain/search/config.py — must be imported before brain/ is added below,
                # since brain/config.py is also importable as top-level "config"
sys.path.append(str(Path(__file__).resolve().parent.parent))
from knowledge_tags import KNOWLEDGE_TAGS

_TAG_MAP_CACHE = None


def load_tag_map() -> pd.DataFrame:
    global _TAG_MAP_CACHE
    if _TAG_MAP_CACHE is None:
        _TAG_MAP_CACHE = pd.read_csv(config.TAG_MAP_CSV)
    return _TAG_MAP_CACHE


def validate_tags(tags: list[str]) -> None:
    unknown = [t for t in tags if t not in KNOWLEDGE_TAGS]
    if unknown:
        raise ValueError(f"Unknown tag(s) {unknown} — not in brain/knowledge_tags.py. "
                          f"Known tags: {sorted(KNOWLEDGE_TAGS)}")


def tag_context(tags: list[str]) -> list[dict]:
    """One dict per tag: {tag, description, brain_categories, keywords}."""
    validate_tags(tags)
    tag_map = load_tag_map().set_index("tag")
    out = []
    for t in tags:
        row = tag_map.loc[t] if t in tag_map.index else None
        out.append({
            "tag": t,
            "description": KNOWLEDGE_TAGS[t],
            "brain_categories": row["brain_categories"].split("|") if row is not None else [],
            "keywords": row["keywords"].split("|") if row is not None else [],
        })
    return out


def preferred_categories(tags: list[str]) -> set[str]:
    cats = set()
    for t in tag_context(tags):
        cats.update(t["brain_categories"])
    return cats
