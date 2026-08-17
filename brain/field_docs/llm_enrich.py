"""
llm_enrich.py — Call Claude to generate the retrieval-aid enrichment for one
WorldQuant field, and validate the result against schema.EnrichmentOut.

The model is given ONLY: field_id, dataset, category, subcategory, type,
description. It is never asked to restate field_id or description, and its
tool schema has no slot for them — that structurally prevents the two things
the task spec forbids (fabricated field ids, modified descriptions), rather
than relying on a post-hoc check.

Requires ANTHROPIC_API_KEY in brain/.env (see brain/config.py).
"""
import json
import time
from pydantic import ValidationError

from config import ANTHROPIC_API_KEY
from schema import EnrichmentOut, find_banned_language

TOOL_NAME = "submit_field_enrichment"

TOOL_SCHEMA = {
    "name": TOOL_NAME,
    "description": "Submit the retrieval-oriented semantic enrichment for one WorldQuant data field.",
    "input_schema": {
        "type": "object",
        "properties": {
            "llm_summary": {
                "type": "string",
                "description": "One short, plain sentence describing what the field measures economically. No profitability/return claims.",
            },
            "economic_concepts": {
                "type": "array", "items": {"type": "string"},
                "description": "2-6 economically meaningful concepts that could connect this field to a research hypothesis.",
            },
            "entities": {
                "type": "array", "items": {"type": "string"},
                "description": "The object(s)/entity(ies) being measured (e.g. 'analyst earnings estimates', 'trading volume').",
            },
            "measurements": {
                "type": "array", "items": {"type": "string"},
                "description": "The measurable property represented (e.g. level, change, ratio, dispersion, count, surprise).",
            },
            "directions": {
                "type": "array", "items": {"type": "string"},
                "description": "Directionality ONLY if explicitly supported by the description (e.g. upward, downward). Empty list if the field has no inherent direction. Never a bullish/bearish alpha-direction inference.",
            },
            "time_properties": {
                "type": "array", "items": {"type": "string"},
                "description": "Explicit temporal characteristics if supported (e.g. quarterly, trailing period, forward estimate, year-over-year). Empty list if not supported.",
            },
            "search_aliases": {
                "type": "array", "items": {"type": "string"},
                "description": "3-8 alternative phrases a researcher might search for this concept with. Not trivial reorderings of the description.",
            },
        },
        "required": ["llm_summary", "economic_concepts", "entities", "measurements",
                     "directions", "time_properties", "search_aliases"],
    },
}

SYSTEM_PROMPT = """You are enriching a corpus of WorldQuant Brain data-field metadata for semantic \
search retrieval (hypothesis -> field). You are NOT designing alphas and must NOT reason about \
profitability, expected returns, or trading signals.

Rules:
- Use ONLY the field metadata given to you. Never invent facts not supported by the description.
- Be conservative: if the description is ambiguous or purely identifying/categorical (e.g. a broker \
id, a currency code, a raw enum), keep concepts broad and generic rather than inventing an economic \
mechanism. Do not project analyst/earnings/momentum-style mechanisms onto fields that are merely \
identifiers.
- "directions" must reflect directionality stated in the description itself (e.g. the field counts \
"upward" revisions), never a bullish/bearish alpha direction you infer (e.g. do not assume higher \
revenue implies a positive return).
- Never use words like alpha, profit, profitable, outperform, bullish, bearish, buy/sell signal, \
expected return, or similar investment-performance language anywhere in your answer.
- Call the submit_field_enrichment tool exactly once with your answer."""

USER_TEMPLATE = """Field metadata (source of truth — do not alter):

Field ID: {field_id}
Dataset: {dataset}
Category: {category}
Subcategory: {subcategory}
Type: {type}
Description: {description}

Generate the enrichment via the submit_field_enrichment tool."""


class EnrichmentError(Exception):
    def __init__(self, message, raw_response=None):
        super().__init__(message)
        self.raw_response = raw_response


def _client():
    if not ANTHROPIC_API_KEY:
        raise EnrichmentError("ANTHROPIC_API_KEY not set in brain/.env")
    from anthropic import Anthropic
    return Anthropic(api_key=ANTHROPIC_API_KEY)


def _user_content(source_row: dict) -> str:
    return USER_TEMPLATE.format(
        field_id=source_row["field_id"],
        dataset=source_row.get("dataset") or "(unknown)",
        category=source_row.get("category") or "(unknown)",
        subcategory=source_row.get("subcategory") or "(unknown)",
        type=source_row.get("type") or "(unknown)",
        description=(source_row.get("description") or "").strip() or "(no description provided)",
    )


def _call_model(client, model, messages, max_tokens=1024):
    last_err = None
    for attempt in range(3):
        try:
            return client.messages.create(
                model=model,
                max_tokens=max_tokens,
                system=SYSTEM_PROMPT,
                tools=[TOOL_SCHEMA],
                tool_choice={"type": "tool", "name": TOOL_NAME},
                messages=messages,
            )
        except Exception as e:
            last_err = e
            transient = any(s in type(e).__name__ for s in
                             ("RateLimit", "APIConnection", "APITimeout", "InternalServer", "Overloaded"))
            if not transient or attempt == 2:
                raise EnrichmentError(f"Anthropic API call failed: {e}") from e
            time.sleep(2 ** attempt)
    raise EnrichmentError(f"Anthropic API call failed after retries: {last_err}")


def _extract_tool_use(response):
    for block in response.content:
        if getattr(block, "type", None) == "tool_use" and block.name == TOOL_NAME:
            return block
    raise EnrichmentError(f"No {TOOL_NAME} tool_use block in response", raw_response=str(response))


def _extract_tool_input(response) -> dict:
    return _extract_tool_use(response).input


def enrich_field(source_row: dict, model: str, client=None) -> tuple[EnrichmentOut, bool]:
    """Returns (EnrichmentOut, validation_warning). Raises EnrichmentError on
    unrecoverable failure (after one corrective retry for validation issues).
    """
    client = client or _client()
    user_content = _user_content(source_row)
    messages = [{"role": "user", "content": user_content}]

    response = _call_model(client, model, messages)
    tool_use = _extract_tool_use(response)
    raw = tool_use.input

    try:
        enrichment = EnrichmentOut.model_validate(raw)
        return enrichment, False
    except ValidationError as e:
        first_err = str(e)

    # One corrective retry: tell the model exactly what was wrong (schema shape
    # or banned-language) and ask again. Keeps resumability from stalling on a
    # single sloppy first draft while still enforcing the conservative-language rule.
    # The correction must be a tool_result block (not a plain user message) since the
    # API requires every tool_use to be immediately followed by its tool_result.
    messages.append({"role": "assistant", "content": response.content})
    messages.append({"role": "user", "content": [{
        "type": "tool_result",
        "tool_use_id": tool_use.id,
        "is_error": True,
        "content": (
            f"Your previous submit_field_enrichment call was invalid: {first_err}\n"
            "Fix it and call the tool again. Remember: no profitability/return language, "
            "directions/time_properties may be empty lists if not supported, all list items "
            "must be non-empty strings."
        ),
    }]})
    response2 = _call_model(client, model, messages)
    raw2 = _extract_tool_input(response2)

    try:
        enrichment = EnrichmentOut.model_validate(raw2)
        return enrichment, False
    except ValidationError as e:
        hits = find_banned_language(json.dumps(raw2))
        if hits:
            # Still flagged after a corrective retry: keep it (don't stall resumability
            # forever on a genuinely ambiguous field) but mark it for QA review.
            try:
                sanitized = {k: v for k, v in raw2.items()}
                enrichment = EnrichmentOut.model_construct(**{
                    "llm_summary": sanitized.get("llm_summary", ""),
                    "economic_concepts": sanitized.get("economic_concepts") or [],
                    "entities": sanitized.get("entities") or [],
                    "measurements": sanitized.get("measurements") or [],
                    "directions": sanitized.get("directions") or [],
                    "time_properties": sanitized.get("time_properties") or [],
                    "search_aliases": sanitized.get("search_aliases") or [],
                })
                return enrichment, True
            except Exception:
                pass
        raise EnrichmentError(f"validation failed after retry: {e}", raw_response=json.dumps(raw2)) from e
