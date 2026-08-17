"""
usage_gen.py — Usage Hypothesis Generation (Step 7).

For each shortlisted (post-rerank) field, proposes concrete ways to *use* it
in a Brain expression — level / delta / acceleration / rank / ts_rank /
cross_sectional_relative / normalized / ratio / group_relative / conditional /
regime_aware (config.USAGE_FAMILIES) — informed by the hypothesis, the
reranker's own reasoning for that field, and diagnosis.py/experiment_memory.py
context (baseline stability, structural warnings, past expressions that used
it). This is the last LLM step before Step 8 (Alpha Generation, out of scope
for this module) — it produces hypotheses about *how* to encode the field,
not final FastExpr expressions.

A field is not required to get a usage hypothesis per family — the LLM picks
the families that make sense for that field's type/diagnosis (e.g. a field
with 0 coverage history gets no "regime_aware" claim invented for it).
"""
import sys
import time
from pathlib import Path

import pandas as pd
from pydantic import BaseModel, field_validator

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config
from config import ANTHROPIC_API_KEY, USAGE_FAMILIES
from tag_context import tag_context

TOOL_NAME = "submit_usage_hypotheses"

TOOL_SCHEMA = {
    "name": TOOL_NAME,
    "description": "Submit usage hypotheses for each field in this batch.",
    "input_schema": {
        "type": "object",
        "properties": {
            "field_usages": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "field_id": {"type": "string"},
                        "usages": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "family": {"type": "string", "enum": USAGE_FAMILIES},
                                    "expression_sketch": {"type": "string",
                                        "description": "A short FastExpr-style sketch, e.g. ts_delta(field_id, 20) or field_id / ts_std_dev(field_id, 60). Not required to be syntactically final."},
                                    "rationale": {"type": "string",
                                        "description": "1-2 sentences: why this transform of the field represents the hypothesis mechanism."},
                                },
                                "required": ["family", "expression_sketch", "rationale"],
                            },
                            "minItems": 1, "maxItems": 4,
                        },
                    },
                    "required": ["field_id", "usages"],
                },
            },
        },
        "required": ["field_usages"],
    },
}

SYSTEM_PROMPT = """You propose concrete ways to encode a WorldQuant Brain data field into an alpha \
expression that represents a given economic hypothesis. For each field, propose 1-4 usage \
hypotheses, each tagged with a usage family:

level - use the raw/normalized level of the field
delta - change over a time window (e.g. ts_delta)
acceleration - change of the change (second difference)
rank - cross-sectional rank of the field or a transform of it
ts_rank - time-series rank (percentile vs its own history)
cross_sectional_relative - relative to peers (e.g. group mean/median subtracted)
normalized - scaled by its own volatility/std/history (e.g. z-score)
ratio - ratio against another related quantity
group_relative - relative to an industry/sector/group aggregate
conditional - the field's effect is hypothesized to depend on a regime/condition
regime_aware - explicitly interacts with a market/vol/liquidity regime indicator

Ground every usage in the hypothesis and the field's actual description/diagnosis given — do not \
propose a family that doesn't fit the field's type (e.g. don't propose regime_aware for a field with \
no evidence supporting a regime interaction). If a field's diagnosis shows repeated structural \
failures (e.g. HIGH_TURNOVER), prefer usage families likely to address that (e.g. a smoother/ranked \
transform over the raw level) — but this is a suggestion, not a rule; do not silently drop a field's \
usages because its history was weak. Call submit_usage_hypotheses exactly once."""

USER_TEMPLATE = """Hypothesis:
{hypothesis}

Selected tag(s):
{tag_block}

Shortlisted fields (with reranker reasoning + diagnosis context):
{fields_block}

Propose usage hypotheses for every field above via the submit_usage_hypotheses tool."""


class Usage(BaseModel):
    family: str
    expression_sketch: str
    rationale: str

    @field_validator("family")
    @classmethod
    def _known_family(cls, v):
        if v not in USAGE_FAMILIES:
            raise ValueError(f"unknown usage family '{v}', must be one of {USAGE_FAMILIES}")
        return v


class FieldUsages(BaseModel):
    field_id: str
    usages: list[Usage]


def _client():
    if not ANTHROPIC_API_KEY:
        raise RuntimeError("ANTHROPIC_API_KEY not set in brain/.env")
    from anthropic import Anthropic
    return Anthropic(api_key=ANTHROPIC_API_KEY)


def _tag_block(tags: list[str]) -> str:
    lines = [f"- [{t['tag']}] {t['description']}" for t in tag_context(tags)]
    return "\n".join(lines) if lines else "(no tags provided)"


def _field_block(row: pd.Series, diag_row: pd.Series = None, exp_row: pd.Series = None) -> str:
    lines = [
        f"- field_id={row['field_id']} | type={row.get('type', '?')} | "
        f"category={row.get('category', '?')} / {row.get('dataset', '?')}",
        f"  description: {str(row.get('description', ''))[:400]}",
    ]
    if "reasoning" in row and pd.notna(row.get("reasoning")):
        lines.append(f"  reranker reasoning: {row['reasoning']}")
    if diag_row is not None:
        lines.append(
            f"  diagnosis: baseline_sharpe={diag_row.get('baseline_sharpe')}, "
            f"baseline_passed={diag_row.get('baseline_passed')}, "
            f"yearly_mean_sharpe={diag_row.get('yearly_mean_sharpe')}, "
            f"sign_consistency={diag_row.get('sign_consistency')}, "
            f"structural_warnings={diag_row.get('structural_warnings')}, "
            f"rework_flag={diag_row.get('rework_flag')}"
        )
    if exp_row is not None:
        lines.append(
            f"  experiment memory: n_experiments={exp_row.get('n_experiments')}, "
            f"n_pass={exp_row.get('n_pass')}, best_sharpe={exp_row.get('best_sharpe')}"
        )
    return "\n".join(lines)


def _fields_block(batch: pd.DataFrame, diagnostics: pd.DataFrame, experiments: pd.DataFrame) -> str:
    diag_idx = diagnostics.set_index("field_id") if diagnostics is not None and not diagnostics.empty else None
    exp_idx = experiments.set_index("field_id") if experiments is not None and not experiments.empty else None
    blocks = []
    for _, row in batch.iterrows():
        diag_row = diag_idx.loc[row["field_id"]] if diag_idx is not None and row["field_id"] in diag_idx.index else None
        exp_row = exp_idx.loc[row["field_id"]] if exp_idx is not None and row["field_id"] in exp_idx.index else None
        blocks.append(_field_block(row, diag_row, exp_row))
    return "\n".join(blocks)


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


def _generate_batch(client, model, hypothesis, tags, batch, diagnostics, experiments) -> list[FieldUsages]:
    user_msg = USER_TEMPLATE.format(
        hypothesis=hypothesis.strip(), tag_block=_tag_block(tags),
        fields_block=_fields_block(batch, diagnostics, experiments),
    )
    messages = [{"role": "user", "content": user_msg}]
    expected_ids = set(batch["field_id"])

    for corrective_attempt in range(2):
        response = _call_model(client, messages, model)
        tool_use = next(b for b in response.content if getattr(b, "type", None) == "tool_use")
        try:
            parsed = [FieldUsages.model_validate(f) for f in tool_use.input.get("field_usages", [])]
            got_ids = {f.field_id for f in parsed}
            missing = expected_ids - got_ids
            if missing:
                raise ValueError(f"missing usage hypotheses for field_id(s): {sorted(missing)}")
            return parsed
        except Exception as e:
            if corrective_attempt == 1:
                raise
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": [{
                "type": "tool_result", "tool_use_id": tool_use.id,
                "content": f"Validation error: {e}. Please resubmit for ALL fields listed.",
                "is_error": True,
            }]})
    raise RuntimeError("unreachable")


def generate_usage_hypotheses(shortlist: pd.DataFrame, hypothesis: str, tags: list[str],
                               diagnostics: pd.DataFrame = None, experiments: pd.DataFrame = None,
                               model: str = None, client=None) -> pd.DataFrame:
    """Returns a long-format DataFrame: field_id, family, expression_sketch, rationale."""
    if shortlist.empty:
        return pd.DataFrame(columns=["field_id", "family", "expression_sketch", "rationale"])

    client = client or _client()
    model = model or config.USAGE_GEN_MODEL

    all_usages: list[FieldUsages] = []
    for start in range(0, len(shortlist), config.USAGE_GEN_BATCH_SIZE):
        batch = shortlist.iloc[start:start + config.USAGE_GEN_BATCH_SIZE]
        all_usages.extend(_generate_batch(client, model, hypothesis, tags, batch, diagnostics, experiments))

    rows = []
    for fu in all_usages:
        for u in fu.usages:
            rows.append({"field_id": fu.field_id, "family": u.family,
                         "expression_sketch": u.expression_sketch, "rationale": u.rationale})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # LLM text may contain non-cp949 unicode (em dash etc.)

    from query_gen import generate_search_context
    from retrieve import retrieve_candidates
    from rerank import rerank_candidates
    from diagnosis import diagnose_fields
    from experiment_memory import get_field_experiment_history, summarize_field_experiments

    hypothesis = ("Analyst upward earnings revisions are incorporated slowly into prices and "
                  "therefore predict subsequent positive returns.")
    tags = ["analyst_underreaction"]
    ctx = generate_search_context(hypothesis, tags)
    cands = retrieve_candidates(ctx, tags)
    ranked = rerank_candidates(cands.head(config.RERANK_BATCH_SIZE), hypothesis, tags, ctx)
    shortlist = ranked[ranked["shortlisted"]].head(3)
    diag = diagnose_fields(shortlist["field_id"].tolist())
    hist = get_field_experiment_history(shortlist["field_id"].tolist())
    exp_summary = summarize_field_experiments(hist, shortlist["field_id"].tolist())
    usages = generate_usage_hypotheses(shortlist, hypothesis, tags, diag, exp_summary)
    print(usages.to_string())
