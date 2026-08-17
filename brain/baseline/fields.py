"""
fields.py — Load docs/brain_datafields.csv and classify each field for baseline
simulation eligibility.

Type routing (baseline_v1 policy, confirmed after the Phase 0 vec_avg vs vec_sum
probe showed a 3-3 split with no reliable per-field-type rule):
  MATRIX             -> 1 job:  expression = field_id
  VECTOR             -> 2 jobs: expression = vec_avg(field_id) AND vec_sum(field_id),
                         kept as separate baseline profiles (preprocessing_policy
                         distinguishes them) rather than picking a single winner.
  GROUP/UNIVERSE/SYMBOL -> not simulated (categorical/identifier, not a numeric
                         signal); metadata-only, skip_reason recorded

Field-level classification (load_and_classify/save_metadata) is one row per
field_id. Job-level expansion (jobs_for_field/build_job_rows) is one row per
simulation job — a VECTOR field contributes 2 job rows, a MATRIX field 1.
"""
from pathlib import Path
import pandas as pd

DATAFIELDS_CSV = Path(__file__).resolve().parent.parent.parent / "docs" / "brain_datafields.csv"
METADATA_PARQUET = Path(__file__).resolve().parent.parent.parent / "data" / "metadata" / "data_fields.parquet"

SIMULATABLE_TYPES = {"MATRIX", "VECTOR"}
SKIP_TYPES = {"GROUP": "categorical field, not a numeric signal",
              "UNIVERSE": "membership/identifier field, not a numeric signal",
              "SYMBOL": "identifier field, not a numeric signal"}

# Confirmed policy: both ops, kept as separate baseline profiles (see module docstring).
VECTOR_OPS = ["vec_avg", "vec_sum"]


def jobs_for_field(field_id: str, field_type: str) -> list[dict]:
    """Expand one field into its simulation job(s).

    Returns a list of dicts with keys: run_key, field_id, field_type,
    preprocessing_policy, expression. MATRIX -> 1 job (preprocessing_policy=None).
    VECTOR -> 2 jobs (preprocessing_policy in VECTOR_OPS). Anything else -> [].
    """
    if field_type == "MATRIX":
        return [{
            "run_key": field_id, "field_id": field_id, "field_type": field_type,
            "preprocessing_policy": None, "expression": field_id,
        }]
    if field_type == "VECTOR":
        return [{
            "run_key": f"{field_id}__{op}", "field_id": field_id, "field_type": field_type,
            "preprocessing_policy": op, "expression": f"{op}({field_id})",
        } for op in VECTOR_OPS]
    return []


def build_job_rows(df: pd.DataFrame = None) -> pd.DataFrame:
    """Expand every in-scope field into its job row(s) — the full simulation
    job universe (1,731 MATRIX + 763*2 VECTOR = 3,257 jobs at current CSV size).
    """
    if df is None:
        df = load_and_classify()
    in_scope = df[df["in_scope"]]
    rows = []
    for _, r in in_scope.iterrows():
        rows.extend(jobs_for_field(r["id"], r["type"]))
    return pd.DataFrame(rows)


def load_and_classify() -> pd.DataFrame:
    """Return docs/brain_datafields.csv with field-level routing columns added:
    in_scope (bool), skip_reason (str|None). Job-level expression construction
    (which differs per VECTOR op) lives in jobs_for_field/build_job_rows, not here.
    """
    df = pd.read_csv(DATAFIELDS_CSV)

    df["in_scope"] = df["type"].isin(SIMULATABLE_TYPES)
    df["skip_reason"] = df["type"].map(SKIP_TYPES)

    return df


def save_metadata(df: pd.DataFrame = None) -> pd.DataFrame:
    """Materialize the classified field list to data/metadata/data_fields.parquet."""
    if df is None:
        df = load_and_classify()
    METADATA_PARQUET.parent.mkdir(parents=True, exist_ok=True)
    cols = ["id", "description", "type", "category_name", "subcategory_name",
            "dataset_name", "region", "delay", "universe", "coverage", "alphaCount",
            "in_scope", "skip_reason"]
    df[cols].to_parquet(METADATA_PARQUET, index=False)
    return df


if __name__ == "__main__":
    d = save_metadata()
    print(f"Classified {len(d)} fields -> {METADATA_PARQUET}")
    print(d["type"].value_counts())
    print(f"in_scope: {d['in_scope'].sum()} / out_of_scope: {(~d['in_scope']).sum()}")

    jobs = build_job_rows(d)
    n_matrix = (jobs["field_type"] == "MATRIX").sum()
    n_vector_jobs = (jobs["field_type"] == "VECTOR").sum()
    n_vector_fields = n_vector_jobs // 2
    print(f"\nJob universe: {len(jobs)} total submissions "
          f"({n_matrix} MATRIX jobs + {n_vector_fields} VECTOR fields x 2 ops = {n_vector_jobs} VECTOR jobs)")
