"""
normalize.py — Load docs/brain_datafields.csv into one canonical source-metadata
row per WorldQuant field_id.

docs/brain_datafields.csv is already one row per field id (verified: 2646 rows,
2646 unique ids, single region=USA/universe=TOP3000/delay=1 across the whole
file) — VECTOR fields like `anl4_ads1detailafv110_bk` are themselves the field
identity; vec_avg()/vec_sum() etc. are FastExpr operators applied on top in an
expression, not separate field identities. So no dedup/grouping is needed here,
only column selection + null normalization.

This module produces FACTS ONLY — nothing here is LLM-generated, and nothing
downstream may overwrite these values (see schema.py SourceMetadata / CLAUDE
task rule: source-derived fields are never invented or modified by the LLM).
"""
from pathlib import Path
import pandas as pd

DATAFIELDS_CSV = Path(__file__).resolve().parent.parent.parent / "docs" / "brain_datafields.csv"

SOURCE_COLS = [
    "id", "description", "type", "dataset_name", "category_name",
    "subcategory_name", "region", "delay", "universe", "coverage",
    "dateCoverage", "alphaCount", "userCount",
]


def load_source_fields() -> pd.DataFrame:
    """Return docs/brain_datafields.csv narrowed to canonical source-metadata
    columns, one row per field_id. NaN stays NaN (later converted to None) —
    never fabricated as a placeholder string.
    """
    df = pd.read_csv(DATAFIELDS_CSV)

    dup = df[df.duplicated("id", keep=False)]
    if len(dup):
        raise ValueError(
            f"brain_datafields.csv has {len(dup)} rows sharing a field id — "
            f"normalize.py assumes one row per id. Inspect: {sorted(dup['id'].unique())[:10]}"
        )

    df = df[SOURCE_COLS].rename(columns={
        "id": "field_id",
        "dataset_name": "dataset",
        "category_name": "category",
        "subcategory_name": "subcategory",
        "dateCoverage": "date_coverage",
    })
    return df.sort_values("field_id").reset_index(drop=True)


if __name__ == "__main__":
    d = load_source_fields()
    print(f"Loaded {len(d)} canonical field rows from {DATAFIELDS_CSV}")
    print(d["type"].value_counts())
    print(d.head(3).to_string())
