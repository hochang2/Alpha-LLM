"""
run_baseline.py — Data Field Baseline Collection: run every in-scope Brain data
field through the existing simulation pipeline under one fixed config, so results
are comparable across fields.

Reuses api.py (submit/fetch/wait/login) and parser.py (parse_result) unchanged —
this file only adds field selection, resume-aware job queuing, and local
(non-Supabase) result storage.

Usage:
    python run_baseline.py --start 0 --end 50          # batch by index range (in_scope fields only)
    python run_baseline.py --fields adv20,fn_accrued_liab_a
    python run_baseline.py --start 0 --end 50 --retry-failed
"""
import sys
import os
import argparse
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pandas as pd
from config import EMAIL, PASSWORD, SIM_INTERVAL
from api import BrainAPI
from parser import parse_result

sys.path.insert(0, os.path.dirname(__file__))
from configs import BASELINE_CONFIGS, DEFAULT_CONFIG_ID
from yearly import parse_yearly_full, YEARLY_FULL_COLS
from lock import file_lock
import fields as fields_mod
import state as state_mod

CONCURRENT = 3

_DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "processed"
RESULT_PARQUET = _DATA_DIR / "field_baseline.parquet"
YEARLY_PARQUET = _DATA_DIR / "field_baseline_yearly.parquet"


def configure(run_tag: str = None):
    """Point result parquets at a per-run-tag variant — mirrors state.configure().
    Call once, before building/running jobs, from main().
    """
    global RESULT_PARQUET, YEARLY_PARQUET
    suffix = f"__{run_tag}" if run_tag else ""
    RESULT_PARQUET = _DATA_DIR / f"field_baseline{suffix}.parquet"
    YEARLY_PARQUET = _DATA_DIR / f"field_baseline_yearly{suffix}.parquet"

RESULT_COLS = [
    "run_key", "field_id", "field_type", "preprocessing_policy", "config_id", "batch_id",
    "expression", "brain_alpha_id",
    "sharpe", "fitness", "turnover_pct", "returns_pct", "drawdown_pct", "margin_bps",
    "long_count", "short_count", "passed", "fail_reason", "created_at",
]
YEARLY_COLS = ["run_key", "field_id", "config_id"] + YEARLY_FULL_COLS


def _now():
    return datetime.now(timezone.utc).isoformat()


def _fetch_recordsets_with_retry(api, alpha_id, tries=5, wait=3):
    """Yearly-stats can lag a few seconds behind the simulation's COMPLETE status —
    fetching immediately on completion sometimes races Brain's async computation and
    returns an empty recordset. Retry a few times before giving up.
    """
    recordsets, os_recordsets = None, None
    for attempt in range(tries):
        recordsets = api.fetch_recordsets(alpha_id)
        os_recordsets = api.fetch_os_recordsets(alpha_id)
        if recordsets and recordsets.get("records"):
            return recordsets, os_recordsets
        if attempt < tries - 1:
            time.sleep(wait)
    return recordsets, os_recordsets


# ── Job selection ────────────────────────────────────────────────────────

def build_jobs_from_range(start, end, config_id, retry_failed=False):
    """start/end index into the in-scope FIELD list (not the job list) — one
    MATRIX field expands to 1 job, one VECTOR field expands to 2 (vec_avg, vec_sum).
    """
    df = fields_mod.load_and_classify()
    in_scope = df[df["in_scope"]].reset_index(drop=True)
    window = in_scope.iloc[start:end]

    jobs = []
    for _, row in window.iterrows():
        for job in fields_mod.jobs_for_field(row["id"], row["type"]):
            status = state_mod.get_status(job["run_key"])
            if status == "SUCCESS":
                continue
            if status == "FAILED" and not retry_failed:
                continue
            jobs.append(job)
    return jobs, len(in_scope)


def build_jobs_from_list(field_ids, config_id):
    df = fields_mod.load_and_classify()
    df = df.set_index("id")
    jobs = []
    for fid in field_ids:
        if fid not in df.index:
            print(f"  [!] unknown field_id: {fid}")
            continue
        row = df.loc[fid]
        if not row["in_scope"]:
            print(f"  [skip] {fid} - {row['skip_reason']}")
            continue
        for job in fields_mod.jobs_for_field(fid, row["type"]):
            if state_mod.get_status(job["run_key"]) == "SUCCESS":
                print(f"  [skip] {job['run_key']} - already SUCCESS")
                continue
            jobs.append(job)
    return jobs


# ── Result storage ───────────────────────────────────────────────────────

def _append_parquet(path, cols, new_rows, key_cols):
    if not new_rows:
        return
    new_df = pd.DataFrame(new_rows)
    for c in cols:
        if c not in new_df.columns:
            new_df[c] = None
    new_df = new_df[cols + [c for c in new_df.columns if c not in cols]]

    with file_lock(path):
        if path.exists():
            old_df = pd.read_parquet(path)
            combined = pd.concat([old_df, new_df], ignore_index=True)
            combined = combined.drop_duplicates(subset=key_cols, keep="last")
        else:
            combined = new_df

        path.parent.mkdir(parents=True, exist_ok=True)
        combined.to_parquet(path, index=False)


def save_job_result(job, config_id, batch_id, parsed_row, recordsets=None):
    result_row = {
        "run_key": job["run_key"],
        "field_id": job["field_id"],
        "field_type": job.get("field_type"),
        "preprocessing_policy": job.get("preprocessing_policy"),
        "config_id": config_id,
        "batch_id": batch_id,
        "expression": job["expression"],
        "brain_alpha_id": parsed_row.get("brain_alpha_id"),
        "sharpe": parsed_row.get("sharpe"),
        "fitness": parsed_row.get("fitness"),
        "turnover_pct": parsed_row.get("turnover_pct"),
        "returns_pct": parsed_row.get("returns_pct"),
        "drawdown_pct": parsed_row.get("drawdown_pct"),
        "margin_bps": parsed_row.get("margin_bps"),
        "long_count": parsed_row.get("long_count"),
        "short_count": parsed_row.get("short_count"),
        "passed": parsed_row.get("passed"),
        "fail_reason": parsed_row.get("fail_reason"),
        "created_at": _now(),
    }
    _append_parquet(RESULT_PARQUET, RESULT_COLS, [result_row], ["run_key", "config_id"])

    yearly_rows = [
        {"run_key": job["run_key"], "field_id": job["field_id"], "config_id": config_id, **y}
        for y in parse_yearly_full(recordsets)
    ]
    _append_parquet(YEARLY_PARQUET, YEARLY_COLS, yearly_rows, ["run_key", "config_id", "year"])


# ── Core rolling-window engine (shared by CLI batches and the Phase 0 probe) ──

def run_jobs(jobs, config_id=DEFAULT_CONFIG_ID, batch_id="adhoc", concurrent=CONCURRENT,
             email=None, password=None):
    settings = BASELINE_CONFIGS[config_id]
    total = len(jobs)
    if total == 0:
        print("Nothing to run - all jobs already SUCCESS or empty selection.")
        return

    api = BrainAPI(email or EMAIL, password or PASSWORD)
    if not api.login():
        return
    if not api.check_auth():
        return
    api.wait_for_active()

    started_at = _now()
    state_mod.upsert_batch(batch_id, total_fields=total, started_at=started_at,
                            status="RUNNING", success_count=0, failed_count=0,
                            pending_count=total)

    for job in jobs:
        state_mod.upsert_field_status(job["run_key"], field_id=job["field_id"],
                                       field_type=job.get("field_type"),
                                       preprocessing_policy=job.get("preprocessing_policy"),
                                       status="PENDING", batch_id=batch_id,
                                       config_id=config_id, expression=job["expression"])

    q_idx = 0
    active = {}
    success_count = 0
    failed_count = 0

    def fill_slots():
        nonlocal q_idx, failed_count
        while len(active) < concurrent and q_idx < total:
            job = jobs[q_idx]
            idx = q_idx + 1
            q_idx += 1
            print(f"\n[->] ({idx}/{total}) {job['run_key']} | {job['expression']}")
            state_mod.upsert_field_status(job["run_key"], status="RUNNING")
            t0 = time.time()
            try:
                sim_id = api.submit(job["expression"], settings)
                active[sim_id] = (job, idx, t0)
            except Exception as e:
                print(f"  [!] submit error ({idx}/{total}): {e}")
                state_mod.upsert_field_status(job["run_key"], status="FAILED",
                                               error_message=str(e)[:500])
                failed_count += 1

    fill_slots()

    while active:
        completed = []
        for sim_id in list(active.keys()):
            data = api.fetch(sim_id)
            if data is None:
                continue
            keys = set(data.keys())
            status = data.get("status", "")
            job, idx, t0 = active[sim_id]

            if keys == {"progress"}:
                continue
            elif status == "COMPLETE":
                completed.append((sim_id, job, idx, t0, data.get("alpha"), None))
            elif status in ("ERROR", "FAILED") or "message" in data:
                msg = data.get("message") or data.get("errors") or status
                completed.append((sim_id, job, idx, t0, None, str(msg)))

        for sim_id, job, idx, t0, alpha_id, sim_err in completed:
            del active[sim_id]
            elapsed = round(time.time() - t0, 1)

            if sim_err and not alpha_id:
                print(f"  [!] ({idx}/{total}) {job['run_key']} FAILED: {sim_err}  ({elapsed}s)")
                state_mod.upsert_field_status(job["run_key"], status="FAILED",
                                               error_message=str(sim_err)[:500])
                failed_count += 1
            else:
                try:
                    data_full = api.fetch_alpha(alpha_id) if alpha_id else None
                    recordsets, os_recordsets = (
                        _fetch_recordsets_with_retry(api, alpha_id) if alpha_id else (None, None)
                    )
                    parsed = parse_result(job["run_key"], job["expression"], data_full,
                                           recordsets, os_recordsets)
                    save_job_result(job, config_id, batch_id, parsed, recordsets)
                    state_mod.upsert_field_status(job["run_key"], status="SUCCESS",
                                                   error_message="")
                    success_count += 1
                    print(f"  [OK] ({idx}/{total}) {job['run_key']} SUCCESS | "
                          f"Sharpe: {parsed.get('sharpe')} | Fitness: {parsed.get('fitness')} | "
                          f"{elapsed}s")
                except Exception as e:
                    print(f"  [!] ({idx}/{total}) {job['run_key']} result-processing error: {e}")
                    state_mod.upsert_field_status(job["run_key"], status="FAILED",
                                                   error_message=str(e)[:500])
                    failed_count += 1

            state_mod.upsert_batch(batch_id, success_count=success_count,
                                    failed_count=failed_count,
                                    pending_count=total - success_count - failed_count)
            fill_slots()

        if active:
            time.sleep(SIM_INTERVAL)

    finished_at = _now()
    status = "COMPLETED" if failed_count == 0 else (
        "FAILED" if success_count == 0 else "PARTIAL_FAILED")
    state_mod.upsert_batch(batch_id, finished_at=finished_at, status=status)

    print("=" * 70)
    print(f"Batch {batch_id} {status}")
    print(f"Total {total}  Success {success_count}  Failed {failed_count}")


# ── CLI ───────────────────────────────────────────────────────────────────

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--start", type=int)
    p.add_argument("--end", type=int)
    p.add_argument("--fields", type=str, help="comma-separated field_ids")
    p.add_argument("--config-id", type=str, default=DEFAULT_CONFIG_ID)
    p.add_argument("--batch-id", type=str)
    p.add_argument("--retry-failed", action="store_true")
    p.add_argument("--concurrent", type=int, default=CONCURRENT)
    p.add_argument("--run-tag", type=str,
                    help="suffix result/state files (e.g. --run-tag acct2) so a second "
                         "terminal/account writes separate files instead of the canonical "
                         "ones; merge_baseline.py folds them back in later")
    p.add_argument("--email", type=str, help="override login account (default: brain/.env EMAIL)")
    p.add_argument("--password", type=str, help="override login password (default: brain/.env PASSWORD)")
    args = p.parse_args()

    configure(args.run_tag)
    state_mod.configure(args.run_tag)
    if args.run_tag:
        print(f"[run-tag={args.run_tag}] writing to field_baseline__{args.run_tag}.parquet / "
              f"field_baseline_state__{args.run_tag}.csv (separate from canonical files)")

    if args.fields:
        jobs = build_jobs_from_list(args.fields.split(","), args.config_id)
        batch_id = args.batch_id or f"adhoc_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    elif args.start is not None and args.end is not None:
        jobs, total_in_scope = build_jobs_from_range(args.start, args.end, args.config_id,
                                                       retry_failed=args.retry_failed)
        batch_id = args.batch_id or f"batch_{args.start}_{args.end}"
        print(f"In-scope universe: {total_in_scope} fields | window [{args.start}:{args.end}] "
              f"| queued (after resume-skip): {len(jobs)}")
    else:
        p.error("must pass either --fields or --start/--end")
        return

    n_matrix = sum(1 for j in jobs if j.get("field_type") == "MATRIX")
    vector_jobs = [j for j in jobs if j.get("field_type") == "VECTOR"]
    n_vector_fields = len({j["field_id"] for j in vector_jobs})
    print(f"Queued: {n_matrix} MATRIX jobs + {n_vector_fields} VECTOR fields "
          f"({len(vector_jobs)} VECTOR jobs) = {len(jobs)} total submissions")

    run_jobs(jobs, config_id=args.config_id, batch_id=batch_id, concurrent=args.concurrent,
              email=args.email, password=args.password)


if __name__ == "__main__":
    main()
