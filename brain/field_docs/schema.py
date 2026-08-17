"""
schema.py — Canonical field search document: SourceMetadata (facts, never
LLM-touched) + Enrichment (LLM-generated retrieval aids), and the deterministic
rendered_text() used for embedding/lexical indexing.

CRITICAL SEPARATION (see repo task spec): SourceMetadata fields come only from
normalize.py / docs/brain_datafields.csv. Enrichment fields come only from
llm_enrich.py, are validated by EnrichmentOut below, and must never overwrite
or restate source facts — in particular Enrichment carries no field_id and no
description field, so there is nothing for the LLM to fabricate or contradict.
"""
import re
from pydantic import BaseModel, field_validator, model_validator

SCHEMA_VERSION = "field_search_doc_v1"

# Heuristic guard against the one failure mode validation can catch cheaply:
# investment/profitability inference, which the task spec explicitly forbids
# (a field measuring "revenue" must not imply "higher revenue -> positive return").
_BANNED_PATTERN = re.compile(
    r"\b(alpha signal|profit\w*|outperform\w*|underperform\w*|buy signal|sell signal|"
    r"bullish|bearish|expected return|generates? returns?|strong returns?|"
    r"trading opportunity|investment opportunity)\b",
    re.IGNORECASE,
)


def find_banned_language(*texts: str) -> list[str]:
    hits = []
    for t in texts:
        if not t:
            continue
        hits.extend(m.group(0) for m in _BANNED_PATTERN.finditer(t))
    return hits


def _clean_str_list(v, min_items, max_items_soft, field_name):
    if v is None:
        v = []
    if not isinstance(v, list):
        raise ValueError(f"{field_name} must be a list, got {type(v)}")
    cleaned = [s.strip() for s in v if isinstance(s, str) and s.strip()]
    if len(cleaned) < min_items:
        raise ValueError(f"{field_name} needs at least {min_items} non-empty item(s), got {cleaned}")
    return cleaned


class EnrichmentOut(BaseModel):
    """Validated shape of one LLM enrichment response (task section 12)."""
    llm_summary: str
    economic_concepts: list[str]
    entities: list[str]
    measurements: list[str]
    directions: list[str]
    time_properties: list[str]
    search_aliases: list[str]

    @field_validator("llm_summary")
    @classmethod
    def _summary_nonempty(cls, v):
        v = (v or "").strip()
        if not v:
            raise ValueError("llm_summary must not be empty")
        if len(v) > 400:
            raise ValueError("llm_summary suspiciously long (>400 chars) for 'one short sentence'")
        return v

    @field_validator("economic_concepts")
    @classmethod
    def _concepts(cls, v):
        return _clean_str_list(v, min_items=1, max_items_soft=6, field_name="economic_concepts")

    @field_validator("entities")
    @classmethod
    def _entities(cls, v):
        return _clean_str_list(v, min_items=1, max_items_soft=5, field_name="entities")

    @field_validator("measurements")
    @classmethod
    def _measurements(cls, v):
        return _clean_str_list(v, min_items=1, max_items_soft=6, field_name="measurements")

    @field_validator("directions")
    @classmethod
    def _directions(cls, v):
        # allowed to be empty — "no inherent direction" is a valid, conservative answer
        return _clean_str_list(v, min_items=0, max_items_soft=4, field_name="directions")

    @field_validator("time_properties")
    @classmethod
    def _time_properties(cls, v):
        return _clean_str_list(v, min_items=0, max_items_soft=4, field_name="time_properties")

    @field_validator("search_aliases")
    @classmethod
    def _aliases(cls, v):
        return _clean_str_list(v, min_items=1, max_items_soft=8, field_name="search_aliases")

    @model_validator(mode="after")
    def _no_banned_language(self):
        hits = find_banned_language(
            self.llm_summary,
            *self.economic_concepts, *self.entities, *self.measurements,
            *self.directions, *self.time_properties, *self.search_aliases,
        )
        if hits:
            raise ValueError(f"profitability/investment-inference language detected: {sorted(set(hits))}")
        return self


SOURCE_FIELDS = [
    "field_id", "dataset", "type", "description", "category", "subcategory",
    "region", "delay", "universe", "coverage", "date_coverage", "alphaCount", "userCount",
]

ENRICHMENT_FIELDS = [
    "llm_summary", "economic_concepts", "entities", "measurements",
    "directions", "time_properties", "search_aliases",
]

PARQUET_COLUMNS = (
    ["field_id"]
    + [f"source_{c}" if c != "field_id" else c for c in SOURCE_FIELDS if c != "field_id"]
    + [f"enrichment_{c}" for c in ENRICHMENT_FIELDS]
    + ["rendered_text", "schema_version", "generation_model", "generated_at", "validation_warning"]
)


def _none_if_nan(v):
    try:
        import math
        if isinstance(v, float) and math.isnan(v):
            return None
    except TypeError:
        pass
    return v


def build_doc_row(source_row: dict, enrichment: EnrichmentOut, model: str, generated_at: str,
                   validation_warning: bool = False) -> dict:
    """source_row: one dict from normalize.load_source_fields() (a row.to_dict())."""
    row = {"field_id": source_row["field_id"]}
    for c in SOURCE_FIELDS:
        if c == "field_id":
            continue
        row[f"source_{c}"] = _none_if_nan(source_row.get(c))

    enr = enrichment.model_dump()
    for c in ENRICHMENT_FIELDS:
        row[f"enrichment_{c}"] = enr[c]

    row["rendered_text"] = render_text(source_row, enrichment)
    row["schema_version"] = SCHEMA_VERSION
    row["generation_model"] = model
    row["generated_at"] = generated_at
    row["validation_warning"] = validation_warning
    return row


def render_text(source_row: dict, enrichment: EnrichmentOut) -> str:
    """Deterministic rendered text for embedding/lexical indexing (task section 10)."""
    s = source_row
    e = enrichment

    lines = [
        f"Field: {s['field_id']}",
        f"Dataset: {_or_unknown(s.get('dataset'))}",
        f"Category: {_or_unknown(s.get('category'))}",
        f"Type: {_or_unknown(s.get('type'))}",
        "",
        "Description:",
        str(s.get("description") or "").strip(),
        "",
        "Summary:",
        e.llm_summary,
        "",
        "Economic concepts:",
        "; ".join(e.economic_concepts) if e.economic_concepts else "(none)",
        "",
        "Entities:",
        "; ".join(e.entities) if e.entities else "(none)",
        "",
        "Measurements:",
        "; ".join(e.measurements) if e.measurements else "(none)",
        "",
        "Directions:",
        "; ".join(e.directions) if e.directions else "(none)",
        "",
        "Time properties:",
        "; ".join(e.time_properties) if e.time_properties else "(none)",
        "",
        "Search aliases:",
        "; ".join(e.search_aliases) if e.search_aliases else "(none)",
    ]
    return "\n".join(lines)


def _or_unknown(v):
    v = _none_if_nan(v)
    return v if v not in (None, "") else "(unknown)"
