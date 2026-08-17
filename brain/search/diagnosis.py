"""
diagnosis.py — Field Diagnosis (Step 5).

Pulls together everything already known about each shortlisted field —
Phase-0 baseline simulation (brain/baseline/), yearly stability, and actual
usage history in submitted alphas (docs/alpha_map_fields.csv /
alpha_map_rework.csv) — into one diagnostic row per field.

This runs strictly AFTER Step 4 reranking has fixed the shortlist. Nothing
here removes a field or feeds back into retrieval/reranking — it's read-only
context for Step 7 (usage hypothesis generation) and for the humans/Claude
reading the pipeline output. A field with a weak baseline or 0 historical
PASS is diagnosed, not discarded.

structural_warnings is built ONLY from fail_reason tokens that actually
appear in field_baseline.parquet for that field_id — never invented.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config


def _load_baseline() -> pd.DataFrame:
    if not config.FIELD_BASELINE_PARQUET.exists():
        return pd.DataFrame()
    return pd.read_parquet(config.FIELD_BASELINE_PARQUET)


def _load_baseline_yearly() -> pd.DataFrame:
    if not config.FIELD_BASELINE_YEARLY_PARQUET.exists():
        return pd.DataFrame()
    return pd.read_parquet(config.FIELD_BASELINE_YEARLY_PARQUET)


def _load_alpha_map_fields() -> pd.DataFrame:
    if not config.ALPHA_MAP_FIELDS_CSV.exists():
        return pd.DataFrame(columns=["field_id", "n_experiments", "n_pass", "best_sharpe", "best_fitness"])
    return pd.read_csv(config.ALPHA_MAP_FIELDS_CSV)


def _load_rework_ids() -> set:
    if not config.ALPHA_MAP_REWORK_CSV.exists():
        return set()
    return set(pd.read_csv(config.ALPHA_MAP_REWORK_CSV)["field_id"])


def _pick_best_baseline_row(rows: pd.DataFrame) -> pd.Series:
    """A field may have 1 baseline row (MATRIX) or 2 (VECTOR: vec_avg/vec_sum
    preprocessing_policy). Pick the PASS row if any, else the highest fitness."""
    passed = rows[rows["passed"] == "PASS"]
    pool = passed if not passed.empty else rows
    return pool.loc[pool["fitness"].idxmax()]


def _structural_warnings(rows: pd.DataFrame) -> list[str]:
    tokens = set()
    for val in rows["fail_reason"].dropna():
        for tok in str(val).split(","):
            tok = tok.strip()
            if tok and tok != "-":
                tokens.add(tok)
    return sorted(tokens)


def _yearly_stats(yearly: pd.DataFrame, run_key: str) -> dict:
    yr = yearly[yearly["run_key"] == run_key]
    if yr.empty:
        return dict(yearly_mean_sharpe=None, yearly_std_sharpe=None,
                     positive_year_ratio=None, sign_consistency=None, n_baseline_years=0)
    sharpes = yr["sharpe"].dropna()
    if sharpes.empty:
        return dict(yearly_mean_sharpe=None, yearly_std_sharpe=None,
                     positive_year_ratio=None, sign_consistency=None, n_baseline_years=0)
    mean = sharpes.mean()
    dominant_sign = np.sign(mean) if mean != 0 else 1
    sign_consistency = float((np.sign(sharpes).replace(0, dominant_sign) == dominant_sign).mean())
    return dict(
        yearly_mean_sharpe=float(mean),
        yearly_std_sharpe=float(sharpes.std()) if len(sharpes) > 1 else 0.0,
        positive_year_ratio=float((sharpes > 0).mean()),
        sign_consistency=sign_consistency,
        n_baseline_years=int(len(sharpes)),
    )


def diagnose_fields(field_ids: list[str]) -> pd.DataFrame:
    baseline = _load_baseline()
    yearly = _load_baseline_yearly()
    amap = _load_alpha_map_fields().set_index("field_id")
    rework_ids = _load_rework_ids()

    rows = []
    for fid in field_ids:
        out = {"field_id": fid, "has_baseline": False}
        field_rows = baseline[baseline["field_id"] == fid] if not baseline.empty else pd.DataFrame()

        if not field_rows.empty:
            best = _pick_best_baseline_row(field_rows)
            out.update({
                "has_baseline": True,
                "baseline_preprocessing_policy": best.get("preprocessing_policy"),
                "baseline_sharpe": float(best["sharpe"]) if pd.notna(best["sharpe"]) else None,
                "baseline_fitness": float(best["fitness"]) if pd.notna(best["fitness"]) else None,
                "baseline_turnover_pct": float(best["turnover_pct"]) if pd.notna(best["turnover_pct"]) else None,
                "baseline_passed": best.get("passed"),
                "structural_warnings": _structural_warnings(field_rows),
            })
            out.update(_yearly_stats(yearly, best.get("run_key")))
        else:
            out.update({
                "baseline_preprocessing_policy": None, "baseline_sharpe": None, "baseline_fitness": None,
                "baseline_turnover_pct": None, "baseline_passed": None, "structural_warnings": [],
                "yearly_mean_sharpe": None, "yearly_std_sharpe": None,
                "positive_year_ratio": None, "sign_consistency": None, "n_baseline_years": 0,
            })

        if fid in amap.index:
            m = amap.loc[fid]
            out["n_experiments"] = int(m.get("n_experiments", 0) or 0)
            out["n_pass"] = int(m.get("n_pass", 0) or 0)
            out["submitted_best_sharpe"] = float(m["best_sharpe"]) if pd.notna(m.get("best_sharpe")) else None
            out["submitted_best_fitness"] = float(m["best_fitness"]) if pd.notna(m.get("best_fitness")) else None
        else:
            out["n_experiments"] = 0
            out["n_pass"] = 0
            out["submitted_best_sharpe"] = None
            out["submitted_best_fitness"] = None

        out["rework_flag"] = fid in rework_ids
        rows.append(out)

    return pd.DataFrame(rows)


if __name__ == "__main__":
    from field_corpus import load_corpus
    corpus = load_corpus()
    sample_ids = corpus["field_id"].sample(5, random_state=0).tolist()
    diag = diagnose_fields(sample_ids)
    print(diag.to_string())
