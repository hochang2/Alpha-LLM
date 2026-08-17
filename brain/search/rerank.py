"""
rerank.py — Semantic Re-ranking (Step 4).

Scores each retrieved candidate purely on semantic/economic fit to the
hypothesis, via an LLM rubric: mechanism_relevance, measurement_relevance,
direction_relevance, data_usability (each 0-5). Historical Sharpe/PASS rate
are never shown to the reranker — this stage answers "is this field a
plausible representation of the hypothesis", not "has this field performed
well before" (that's Step 5, diagnosis, which happens strictly after the
shortlist is fixed).

data_usability is about the field's *structural* usability (MATRIX vs VECTOR,
coverage/history length) — not its historical simulation performance.
"""
import sys
import time
from pathlib import Path

import pandas as pd
from pydantic import BaseModel, Field, field_validator

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config
from config import ANTHROPIC_API_KEY
from tag_context import tag_context

TOOL_NAME = "submit_field_scores"

TOOL_SCHEMA = {
    "name": TOOL_NAME,
    "description": "Submit relevance scores for each candidate field in this batch.",
    "input_schema": {
        "type": "object",
        "properties": {
            "scores": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "field_id": {"type": "string"},
                        "mechanism_relevance": {"type": "integer", "minimum": 0, "maximum": 5,
                            "description": "Does this field plausibly capture the economic mechanism in the hypothesis?"},
                        "measurement_relevance": {"type": "integer", "minimum": 0, "maximum": 5,
                            "description": "Does this field measure the specific quantity/property the hypothesis is about?"},
                        "direction_relevance": {"type": "integer", "minimum": 0, "maximum": 5,
                            "description": "Is the field's sign/direction compatible with the hypothesized direction (5 if hypothesis is direction-agnostic and field is usable either way)?"},
                        "data_usability": {"type": "integer", "minimum": 0, "maximum": 5,
                            "description": "Structural usability in a Brain expression: field type (MATRIX easiest, VECTOR needs vec_avg/vec_sum), coverage/history length. NOT historical simulation performance."},
                        "reasoning": {"type": "string", "description": "1-2 sentence justification, referencing the hypothesis and field description."},
                    },
                    "required": ["field_id", "mechanism_relevance", "measurement_relevance",
                                 "direction_relevance", "data_usability", "reasoning"],
                },
            },
        },
        "required": ["scores"],
    },
}

SYSTEM_PROMPT = """You score candidate WorldQuant Brain data fields for semantic/economic fit to an \
alpha-research hypothesis, using a fixed rubric. You are NOT ranking by historical simulation \
performance — none is shown to you, and none should be inferred or assumed.

Rubric (each 0-5, 5 = strongest fit):
- mechanism_relevance: does the field plausibly relate to the economic mechanism in the hypothesis?
- measurement_relevance: does the field measure the specific quantity/property described?
- direction_relevance: is the field's polarity compatible with the hypothesized direction?
- data_usability: structural usability only (field type, coverage/history) — not past performance.

Important: a field can score high even if it looks unusual or under-used — you have no visibility \
into how it has performed before, and should not penalize or reward based on guessing that. Score \
every field in the batch. Call submit_field_scores exactly once per batch."""

USER_TEMPLATE = """Hypothesis:
{hypothesis}

Selected tag(s) and economic-mechanism context:
{tag_block}

Search context (entity/measurement/direction/time_property):
{search_context_block}

Candidate fields to score:
{fields_block}

Score every field above via the submit_field_scores tool."""


class FieldScore(BaseModel):
    field_id: str
    mechanism_relevance: int = Field(ge=0, le=5)
    measurement_relevance: int = Field(ge=0, le=5)
    direction_relevance: int = Field(ge=0, le=5)
    data_usability: int = Field(ge=0, le=5)
    reasoning: str

    @field_validator("reasoning")
    @classmethod
    def _reasoning_nonempty(cls, v):
        v = (v or "").strip()
        if not v:
            raise ValueError("reasoning must not be empty")
        return v


def _client():
    if not ANTHROPIC_API_KEY:
        raise RuntimeError("ANTHROPIC_API_KEY not set in brain/.env")
    from anthropic import Anthropic
    return Anthropic(api_key=ANTHROPIC_API_KEY)


def _search_context_block(search_context: dict) -> str:
    parts = []
    for key in ("entity", "measurement", "direction", "time_property"):
        vals = search_context.get(key) or []
        if vals:
            parts.append(f"- {key}: {', '.join(vals)}")
    return "\n".join(parts) if parts else "(none)"


def _tag_block(tags: list[str]) -> str:
    lines = []
    for t in tag_context(tags):
        lines.append(f"- [{t['tag']}] {t['description']}")
    return "\n".join(lines) if lines else "(no tags provided)"


def _fields_block(batch: pd.DataFrame) -> str:
    lines = []
    for _, row in batch.iterrows():
        lines.append(
            f"- field_id={row['field_id']} | type={row.get('type', '?')} | "
            f"category={row.get('category', '?')} / {row.get('dataset', '?')} | "
            f"coverage={row.get('coverage', '?')}\n"
            f"  description: {str(row.get('description', ''))[:400]}"
        )
    return "\n".join(lines)


def _call_model(client, messages, model, max_tokens=4096, retries=3):
    last_err = None
    for attempt in range(retries):
        try:
            return client.messages.create(
                model=model, max_tokens=max_tokens, system=SYSTEM_PROMPT,
                tools=[TOOL_SCHEMA], tool_choice={"type": "tool", "name": TOOL_NAME},
                messages=messages,
            )
        except Exception as e:
            last_err = e
            transient = any(s in type(e).__name__ for s in
                             ("RateLimit", "APIConnection", "APITimeout", "InternalServer", "Overloaded"))
            if not transient or attempt == retries - 1:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError(f"Anthropic API call failed after retries: {last_err}")


def _score_batch(client, model, hypothesis, tags, search_context, batch: pd.DataFrame) -> list[FieldScore]:
    user_msg = USER_TEMPLATE.format(
        hypothesis=hypothesis.strip(),
        tag_block=_tag_block(tags),
        search_context_block=_search_context_block(search_context),
        fields_block=_fields_block(batch),
    )
    messages = [{"role": "user", "content": user_msg}]
    expected_ids = set(batch["field_id"])

    for corrective_attempt in range(2):
        response = _call_model(client, messages, model)
        tool_use = next(b for b in response.content if getattr(b, "type", None) == "tool_use")
        try:
            scores = [FieldScore.model_validate(s) for s in tool_use.input.get("scores", [])]
            got_ids = {s.field_id for s in scores}
            missing = expected_ids - got_ids
            if missing:
                raise ValueError(f"missing scores for field_id(s): {sorted(missing)}")
            return scores
        except Exception as e:
            if corrective_attempt == 1:
                raise
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": [{
                "type": "tool_result", "tool_use_id": tool_use.id,
                "content": f"Validation error: {e}. Please resubmit scores for ALL fields listed, "
                           f"exactly matching field_id values.",
                "is_error": True,
            }]})
    raise RuntimeError("unreachable")


def rerank_candidates(candidates: pd.DataFrame, hypothesis: str, tags: list[str],
                       search_context: dict, model: str = None, client=None,
                       top_k: int = None) -> pd.DataFrame:
    """Returns candidates with score columns + total_score, sorted desc, plus
    a 'shortlisted' bool marking the top_k (default config.RERANK_TOP_K)."""
    if candidates.empty:
        return candidates

    client = client or _client()
    model = model or config.RERANK_MODEL
    top_k = top_k or config.RERANK_TOP_K

    all_scores: list[FieldScore] = []
    for start in range(0, len(candidates), config.RERANK_BATCH_SIZE):
        batch = candidates.iloc[start:start + config.RERANK_BATCH_SIZE]
        all_scores.extend(_score_batch(client, model, hypothesis, tags, search_context, batch))

    scores_df = pd.DataFrame([s.model_dump() for s in all_scores])
    merged = candidates.merge(scores_df, on="field_id", how="left")
    score_cols = ["mechanism_relevance", "measurement_relevance", "direction_relevance", "data_usability"]
    merged["total_score"] = merged[score_cols].sum(axis=1)
    merged = merged.sort_values("total_score", ascending=False).reset_index(drop=True)
    merged["shortlisted"] = merged.index < top_k
    return merged


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # LLM reasoning text may contain non-cp949 unicode (em dash etc.)

    from query_gen import generate_search_context
    from retrieve import retrieve_candidates

    hypothesis = ("Analyst upward earnings revisions are incorporated slowly into prices and "
                  "therefore predict subsequent positive returns.")
    tags = ["analyst_underreaction"]
    ctx = generate_search_context(hypothesis, tags)
    cands = retrieve_candidates(ctx, tags)
    print(f"{len(cands)} candidates retrieved, reranking top batch only for smoke test...")
    ranked = rerank_candidates(cands.head(config.RERANK_BATCH_SIZE), hypothesis, tags, ctx)
    cols = ["field_id", "category", "total_score", "mechanism_relevance",
            "measurement_relevance", "direction_relevance", "data_usability", "reasoning"]
    print(ranked[cols].to_string())
