"""
lexical.py — Lightweight BM25 lexical retrieval over the canonical field
corpus's rendered_text (Step 3B).

Pure-Python/numpy implementation, no new dependency: at ~2,646 documents a
proper BM25 index is a few hundred lines saved vs. adding rank_bm25/whoosh/
elasticsearch for a corpus this small (see CLAUDE.md task spec principle 6 —
avoid infra beyond what ~2,646 documents justify).
"""
import math
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config

_TOKEN_RE = re.compile(r"[a-z0-9]+")

_STOPWORDS = {
    "the", "a", "an", "of", "to", "in", "on", "for", "and", "or", "is", "are",
    "was", "were", "be", "this", "that", "with", "as", "by", "at", "from",
    "it", "its", "not", "no", "none", "unknown",
}


def tokenize(text: str) -> list[str]:
    if not text:
        return []
    return [t for t in _TOKEN_RE.findall(text.lower()) if t not in _STOPWORDS and len(t) > 1]


class BM25Index:
    """Standard Okapi BM25 (k1=1.5, b=0.75)."""

    def __init__(self, field_ids: list[str], docs_tokens: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.field_ids = field_ids
        self.doc_freqs: list[Counter] = [Counter(toks) for toks in docs_tokens]
        self.doc_lens = np.array([len(toks) for toks in docs_tokens], dtype=float)
        self.avgdl = self.doc_lens.mean() if len(self.doc_lens) else 0.0

        df = Counter()
        for toks in docs_tokens:
            df.update(set(toks))
        n = len(docs_tokens)
        # BM25 idf with +1 smoothing so a term appearing in every doc still gets a small positive weight
        self.idf = {term: math.log(1 + (n - c + 0.5) / (c + 0.5)) for term, c in df.items()}

    def search(self, query: str, top_n: int = 40) -> list[tuple[str, float]]:
        q_tokens = tokenize(query)
        if not q_tokens:
            return []
        scores = np.zeros(len(self.field_ids))
        for term in q_tokens:
            idf = self.idf.get(term)
            if idf is None:
                continue
            for i, freqs in enumerate(self.doc_freqs):
                f = freqs.get(term, 0)
                if f == 0:
                    continue
                denom = f + self.k1 * (1 - self.b + self.b * self.doc_lens[i] / (self.avgdl or 1))
                scores[i] += idf * (f * (self.k1 + 1)) / denom
        order = np.argsort(-scores)[:top_n]
        return [(self.field_ids[i], float(scores[i])) for i in order if scores[i] > 0]


_INDEX_CACHE = None


def build_or_load_index(corpus: pd.DataFrame = None) -> BM25Index:
    global _INDEX_CACHE
    if _INDEX_CACHE is not None:
        return _INDEX_CACHE
    if corpus is None:
        from field_corpus import load_corpus
        corpus = load_corpus()
    docs_tokens = [tokenize(t) for t in corpus["rendered_text"].fillna("")]
    _INDEX_CACHE = BM25Index(corpus["field_id"].tolist(), docs_tokens)
    return _INDEX_CACHE


if __name__ == "__main__":
    from field_corpus import load_corpus
    idx = build_or_load_index(load_corpus())
    hits = idx.search("analyst earnings estimate revisions", top_n=10)
    for field_id, score in hits:
        print(f"  {score:8.3f}  {field_id}")
