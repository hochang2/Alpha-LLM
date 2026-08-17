"""
phase0_probe.py — Phase 0 validation run: 7 MATRIX fields (straight pass-through
of the field-name-as-expression path) + 6 VECTOR fields each run under both
vec_avg() and vec_sum() (to decide the VECTOR baseline policy from evidence,
not assumption) + 1 GROUP field classification-skip check (no API call).

Run:
    python phase0_probe.py
"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from run_baseline import run_jobs
import fields as fields_mod

MATRIX_FIELDS = [
    "adv20",
    "fn_accrued_liab_a",
    "actual_cashflow_per_share_value_quarterly",
    "call_breakeven_10",
    "rp_css_assets",
    "scl12_buzz",
    "analyst_revision_rank_derivative",
]

# (field_id, semantic type) — spans all 5 VECTOR datasets
VECTOR_FIELDS = [
    ("anl4_ady_down", "count"),
    ("anl4_detailltv4v104_preest", "per-broker estimate value"),
    ("fnd6_newqeventv110_wcapq", "per-event financial value"),
    ("nws18_ber", "sentiment score"),
    ("scl12_alltype_buzzvec", "buzz/volume"),
    ("nws12_prez_volstddev", "normalized stat"),
]
VECTOR_OPS = ["vec_avg", "vec_sum"]

GROUP_FIELD = "country"


def build_phase0_jobs():
    jobs = []
    for fid in MATRIX_FIELDS:
        jobs.append({"run_key": fid, "field_id": fid, "expression": fid})
    for fid, _semantic in VECTOR_FIELDS:
        for op in VECTOR_OPS:
            run_key = f"{fid}__{op}"
            jobs.append({"run_key": run_key, "field_id": fid,
                         "expression": f"{op}({fid})"})
    return jobs


def check_group_skip():
    df = fields_mod.load_and_classify().set_index("id")
    row = df.loc[GROUP_FIELD]
    print(f"GROUP skip check: {GROUP_FIELD} | type={row['type']} | "
          f"in_scope={row['in_scope']} | skip_reason={row['skip_reason']}")
    assert row["in_scope"] == False, "GROUP field should NOT be in scope"
    assert fields_mod.jobs_for_field(GROUP_FIELD, row["type"]) == []
    print("  -> correctly excluded from simulation, no API call made.\n")


if __name__ == "__main__":
    check_group_skip()
    jobs = build_phase0_jobs()
    print(f"Phase 0: {len(jobs)} submissions "
          f"({len(MATRIX_FIELDS)} MATRIX + {len(VECTOR_FIELDS)}x{len(VECTOR_OPS)} VECTOR-op)\n")
    run_jobs(jobs, config_id="baseline_v1", batch_id="phase0")
