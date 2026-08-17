"""
embeddings.py — Voyage AI embeddings over the canonical field corpus, cached
locally, for semantic retrieval (Step 3A).

Build/refresh the cache (paid batch call over ~2,646 docs — run this yourself,
do not have an agent run the full build):
    python brain/search/embeddings.py --build

Requires VOYAGE_API_KEY in brain/.env (get one at https://dashboard.voyageai.com/).
"""
import collections
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config

_CACHE = None  # (field_ids: list[str], matrix: np.ndarray [n, d])

# Global sliding-window throttle shared by every Voyage call in this process
# (build_embeddings' bulk batches AND retrieve.py's one-call-per-query
# semantic_search), so the limiter lives at the single chokepoint
# (_embed_batch), not in each caller. A payment method is on the account now
# (standard rate limits, not the 3 RPM no-payment-method cap) — 60/min is a
# safe, still-conservative ceiling; the retry backoff in _embed_batch handles
# it gracefully even if the account's real limit is lower than this.
_CALL_TIMESTAMPS: collections.deque = collections.deque()
_MAX_CALLS_PER_MINUTE = 60


def _throttle():
    while True:
        now = time.time()
        while _CALL_TIMESTAMPS and now - _CALL_TIMESTAMPS[0] > 60:
            _CALL_TIMESTAMPS.popleft()
        if len(_CALL_TIMESTAMPS) < _MAX_CALLS_PER_MINUTE:
            _CALL_TIMESTAMPS.append(now)
            return
        wait = 60 - (now - _CALL_TIMESTAMPS[0]) + 1
        time.sleep(max(wait, 1))


def _client():
    if not config.VOYAGE_API_KEY:
        raise RuntimeError("VOYAGE_API_KEY not set in brain/.env — get one at https://dashboard.voyageai.com/")
    import voyageai
    return voyageai.Client(api_key=config.VOYAGE_API_KEY)


def _is_rate_limit_error(e: Exception) -> bool:
    msg = str(e).lower()
    return "rate limit" in msg or "rpm" in msg or "tpm" in msg or "429" in msg


def _embed_batch(client, texts: list[str], input_type: str, model: str, retries: int = 6) -> list[list[float]]:
    """Rate-limit errors get a much longer backoff than other transient errors
    (network blips etc.) — the no-payment-method Voyage tier allows only 3
    requests/minute, so a 1-2-4s backoff never waits long enough and just
    burns through retries. Other transient errors still use short backoff.
    _throttle() also proactively paces every call (not just retries) so a
    burst of small single-query calls (e.g. retrieve.py's one-per-query
    semantic_search) doesn't trip the limit in the first place."""
    last_err = None
    for attempt in range(retries):
        _throttle()
        try:
            result = client.embed(texts, model=model, input_type=input_type)
            return result.embeddings
        except Exception as e:
            last_err = e
            if attempt == retries - 1:
                break
            delay = 25 * (attempt + 1) if _is_rate_limit_error(e) else 2 ** attempt
            print(f"    embed call failed ({e}); retrying in {delay}s...")
            time.sleep(delay)
    raise RuntimeError(f"Voyage embed call failed after {retries} retries: {last_err}")


def build_embeddings(corpus: pd.DataFrame = None, force: bool = False) -> pd.DataFrame:
    """Embed every field's rendered_text and cache to FIELD_EMBEDDINGS_PARQUET.
    Resumable: skips field_ids already cached unless force=True.
    """
    if corpus is None:
        from field_corpus import load_corpus
        corpus = load_corpus()

    already = set()
    if config.FIELD_EMBEDDINGS_PARQUET.exists() and not force:
        old = pd.read_parquet(config.FIELD_EMBEDDINGS_PARQUET)
        if old.attrs.get("model") == config.EMBEDDING_MODEL or "model" not in old.columns:
            already = set(old["field_id"])
    else:
        old = pd.DataFrame(columns=["field_id", "model", "embedding"])

    todo = corpus[~corpus["field_id"].isin(already)] if already else corpus
    if todo.empty:
        print(f"Nothing to embed — {len(already)} field(s) already cached with model={config.EMBEDDING_MODEL}.")
        return old

    client = _client()
    rows = []
    texts = todo["rendered_text"].fillna("").tolist()
    ids = todo["field_id"].tolist()
    n = len(ids)
    for batch_i, start in enumerate(range(0, n, config.EMBEDDING_BATCH_SIZE)):
        batch_ids = ids[start:start + config.EMBEDDING_BATCH_SIZE]
        batch_texts = texts[start:start + config.EMBEDDING_BATCH_SIZE]
        vecs = _embed_batch(client, batch_texts, config.EMBEDDING_INPUT_TYPE_DOC, config.EMBEDDING_MODEL)
        for fid, vec in zip(batch_ids, vecs):
            rows.append({"field_id": fid, "model": config.EMBEDDING_MODEL, "embedding": list(vec)})
        print(f"  embedded {min(start + config.EMBEDDING_BATCH_SIZE, n)}/{n}")
        # Save progress every 10 batches so an interrupted run (rate-limit
        # exhaustion, ctrl-c, etc.) doesn't lose already-embedded work —
        # the outer script is resumable via the `already` skip-set above.
        if (batch_i + 1) % 10 == 0:
            partial = pd.DataFrame(rows)
            combined_partial = pd.concat([old[old["field_id"].isin(already)], partial], ignore_index=True) if already else partial
            combined_partial.to_parquet(config.FIELD_EMBEDDINGS_PARQUET, index=False)

    new_df = pd.DataFrame(rows)
    combined = pd.concat([old[old["field_id"].isin(already)], new_df], ignore_index=True) if already else new_df
    combined = combined.drop_duplicates(subset=["field_id"], keep="last")
    config.FIELD_EMBEDDINGS_PARQUET.parent.mkdir(parents=True, exist_ok=True)
    combined.to_parquet(config.FIELD_EMBEDDINGS_PARQUET, index=False)
    print(f"Saved {len(combined)} embeddings -> {config.FIELD_EMBEDDINGS_PARQUET}")
    return combined


def _load_cache():
    global _CACHE
    if _CACHE is not None:
        return _CACHE
    if not config.FIELD_EMBEDDINGS_PARQUET.exists():
        return None
    df = pd.read_parquet(config.FIELD_EMBEDDINGS_PARQUET)
    df = df[df["model"] == config.EMBEDDING_MODEL]
    if df.empty:
        return None
    ids = df["field_id"].tolist()
    matrix = np.array(df["embedding"].tolist(), dtype=float)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    matrix = matrix / norms
    _CACHE = (ids, matrix)
    return _CACHE


def embeddings_available() -> bool:
    return _load_cache() is not None


def semantic_search(query: str, top_n: int = 40) -> list[tuple[str, float]]:
    """Cosine similarity search. Returns [] (not an error) if the embedding
    cache doesn't exist yet — retrieve.py falls back to lexical + category
    prior only, so the pipeline stays runnable before the paid embed batch
    has been run."""
    cache = _load_cache()
    if cache is None:
        return []
    ids, matrix = cache
    client = _client()
    q_vec = np.array(_embed_batch(client, [query], config.EMBEDDING_INPUT_TYPE_QUERY, config.EMBEDDING_MODEL)[0])
    q_vec = q_vec / (np.linalg.norm(q_vec) or 1.0)
    scores = matrix @ q_vec
    order = np.argsort(-scores)[:top_n]
    return [(ids[i], float(scores[i])) for i in order]


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--build", action="store_true", help="embed the full corpus (resumable)")
    p.add_argument("--force", action="store_true", help="re-embed everything, even cached field_ids")
    p.add_argument("--query", type=str, help="run a test semantic search against the cache")
    args = p.parse_args()

    if args.build:
        build_embeddings(force=args.force)
    elif args.query:
        for fid, score in semantic_search(args.query, top_n=10):
            print(f"  {score:.4f}  {fid}")
    else:
        p.print_help()
