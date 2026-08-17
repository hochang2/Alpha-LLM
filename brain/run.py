import os
import time
import pandas as pd

from config import EMAIL, PASSWORD, RESULT_FILE, SUBMIT_DELAY, SIM_TIMEOUT, SIM_INTERVAL
from api    import BrainAPI
from parser import parse_result
import alphas
from alphas import ALPHAS
from db     import insert_result, upsert_hypothesis, SUPABASE_ENABLED
from knowledge_tags import KNOWLEDGE_TAGS

# HYPOTHESES is soft-required: alphas.py written without it (e.g. drafted before this
# convention, or in a session that skipped it) should degrade to per-candidate warnings
# in validate_hypotheses(), not a hard ImportError before anything runs.
HYPOTHESES = getattr(alphas, "HYPOTHESES", {})

CONCURRENT = 3


def load_existing():
    if os.path.exists(RESULT_FILE):
        df = pd.read_csv(RESULT_FILE)
        next_id = int(df["id"].max()) + 1 if not df.empty else 1
        return df, next_id
    return pd.DataFrame(), 1


def normalize_expr(expr):
    return " ".join(expr.lower().split())


ALL_SETTINGS_KEYS = (
    "region", "universe", "delay", "decay", "neutralization",
    "truncation", "pasteurization", "unitHandling", "nanHandling",
)


def make_key(expr, settings=None):
    from config import DEFAULT_SETTINGS
    merged = {**DEFAULT_SETTINGS, **(settings or {})}
    parts  = [normalize_expr(expr)]
    for k in ALL_SETTINGS_KEYS:
        v = merged.get(k, "")
        try:
            fv = float(v)
            v  = int(fv) if fv == int(fv) else fv
        except (ValueError, TypeError):
            pass
        parts.append(f"{k}={str(v).lower()}")
    return "|".join(parts)


def _row_key(row):
    cfg = {k: row.get(k) for k in ALL_SETTINGS_KEYS}
    cfg = {k: v for k, v in cfg.items() if pd.notna(v)}
    expr_col = str(row.get("expression", row.get("expr", "")))
    return make_key(expr_col, cfg)


def is_duplicate(expr, existing_df, settings=None):
    if existing_df.empty:
        return False
    expr_col = "expression" if "expression" in existing_df.columns else "expr"
    if expr_col not in existing_df.columns:
        return False
    key = make_key(expr, settings)
    return key in existing_df.apply(_row_key, axis=1).values


def save_row(row, existing_df):
    new_row = pd.DataFrame([row])
    result  = pd.concat([existing_df, new_row], ignore_index=True)
    result.to_csv(RESULT_FILE, index=False, encoding="utf-8-sig")
    return result


def print_summary(row):
    status = row.get("passed", "?")
    reason = row.get("fail_reason", "")
    print(
        f"    Sharpe IS: {str(row.get('sharpe', 'N/A')):>6} | "
        f"OS: {str(row.get('sharpe_os', 'N/A')):>5} | "
        f"Fitness: {str(row.get('fitness', 'N/A')):>5} | "
        f"Turnover: {str(row.get('turnover_pct', 'N/A')):>6}% | "
        f"{status}  {reason}"
    )


def validate_hypotheses():
    """Fail fast (before any Brain submission) on an unknown hypothesis key or tag.
    A missing 'hypothesis' on a candidate is only a warning, not an error, so rollout
    doesn't block on retrofitting every historical batch.
    """
    for i, alpha in enumerate(ALPHAS):
        hyp_key = alpha.get("hypothesis")
        if not hyp_key:
            print(f"[warn] candidate #{i+1} has no 'hypothesis' key — not linked to a hypothesis")
            continue
        if hyp_key not in HYPOTHESES:
            raise ValueError(f"candidate #{i+1} references unknown hypothesis '{hyp_key}' — add it to HYPOTHESES in alphas.py")
        for tag in HYPOTHESES[hyp_key].get("tags", []):
            if tag not in KNOWLEDGE_TAGS:
                raise ValueError(f"hypothesis '{hyp_key}' uses unknown tag '{tag}' — add it to brain/knowledge_tags.py first")


def build_hypothesis_cache(submitted_by: str) -> dict:
    """Upsert each unique hypothesis referenced by this batch once, return key -> hypothesis_id."""
    if not SUPABASE_ENABLED:
        return {}
    used_keys = {a["hypothesis"] for a in ALPHAS if a.get("hypothesis")}
    cache = {}
    for key in used_keys:
        cache[key] = upsert_hypothesis(key, HYPOTHESES[key], created_by=submitted_by)
    return cache


def run():
    validate_hypotheses()

    api = BrainAPI(EMAIL, PASSWORD)

    if not api.login():
        return
    if not api.check_auth():
        return

    api.wait_for_active()

    existing, next_id = load_existing()
    print(f"\nExisting: {len(existing)} | This batch: {len(ALPHAS)}\n")

    hyp_cache = build_hypothesis_cache("unknown")

    # Deduplicate before submitting
    queue   = []
    skipped = 0
    for alpha in ALPHAS:
        expr     = alpha["expr"]
        settings = alpha.get("settings")
        if is_duplicate(expr, existing, settings):
            print(f"[SKIP] duplicate — {expr[:60]}")
            skipped += 1
            continue
        queue.append((expr, settings, alpha.get("hypothesis")))

    print(f"Submitting: {len(queue)} (skipped {skipped} duplicates)\n")

    # Rolling window: keep CONCURRENT sims running at all times
    # active: sim_id -> (expr, settings, hyp_key, sub_idx, pre_id)
    active    = {}
    q_idx     = 0
    save_id   = next_id
    saved_ids = []

    def fill_slots():
        nonlocal q_idx, save_id
        while len(active) < CONCURRENT and q_idx < len(queue):
            expr, settings, hyp_key = queue[q_idx]
            sub_idx = q_idx + 1
            q_idx += 1
            overrides = ", ".join(f"{k}={v}" for k, v in (settings or {}).items())
            print(f"\n[->] ({sub_idx}/{len(queue)}) #{save_id} | {expr[:80]}  [{overrides}]")
            try:
                sim_id = api.submit(expr, settings)
                print(f"     sim_id: {sim_id}")
                active[sim_id] = (expr, settings, hyp_key, sub_idx, save_id)
                save_id += 1
            except Exception as e:
                print(f"  [!] submit error ({sub_idx}/{len(queue)}) — skipping: {e}")

    fill_slots()

    while active:
        progress_data = {}
        completed     = []

        for sim_id in list(active.keys()):
            data = api.fetch(sim_id)
            if data is None:
                continue
            keys   = set(data.keys())
            status = data.get("status", "")
            expr, settings, hyp_key, sub_idx, pre_id = active[sim_id]

            if keys == {"progress"}:
                progress_data[sim_id] = int(data["progress"] * 100)

            elif status == "COMPLETE":
                alpha_id = data.get("alpha")
                print(f"\r     ({sub_idx}/{len(queue)}) #{pre_id} done -> alpha_id: {alpha_id}          ")
                completed.append((sim_id, expr, hyp_key, sub_idx, pre_id, alpha_id, None))

            elif status in ("ERROR", "FAILED") or "message" in data:
                msg = data.get("message") or data.get("errors") or status
                print(f"\r     ({sub_idx}/{len(queue)}) #{pre_id} failed: {msg}")
                completed.append((sim_id, expr, hyp_key, sub_idx, pre_id, None, str(msg)))

        for sim_id, expr, hyp_key, sub_idx, pre_id, alpha_id, sim_err in completed:
            del active[sim_id]

            if sim_err and not alpha_id:
                print(f"  [!] ({sub_idx}/{len(queue)}): {sim_err}")
            else:
                try:
                    aid           = pre_id
                    data          = api.fetch_alpha(alpha_id)         if alpha_id else None
                    recordsets    = api.fetch_recordsets(alpha_id)    if alpha_id else None
                    os_recordsets = api.fetch_os_recordsets(alpha_id) if alpha_id else None
                    row           = parse_result(aid, expr, data, recordsets, os_recordsets)
                    existing = save_row(row, existing)
                    saved_ids.append(aid)
                    if SUPABASE_ENABLED:
                        try:
                            insert_result(row, hypothesis_id=hyp_cache.get(hyp_key))
                            print(f"    #{aid} saved (CSV + DB)\n")
                        except Exception as db_err:
                            print(f"    #{aid} saved (CSV only — DB error: {db_err})\n")
                    else:
                        print(f"    #{aid} saved (CSV)\n")
                except Exception as e:
                    print(f"  [!] ({sub_idx}/{len(queue)}) result processing error: {e}")

            fill_slots()

        if active:
            parts = [
                f"({active[s][2]}/{len(queue)})#{active[s][3]}:{progress_data.get(s,'?')}%"
                for s in active
            ]
            print(f"\r  running: {' | '.join(parts)}   ", end="", flush=True)
            time.sleep(SIM_INTERVAL)

    # Final summary
    print("=" * 70)
    cols      = ["id", "sharpe", "sharpe_os", "fitness", "turnover_pct", "passed", "fail_reason"]
    available = [c for c in cols if c in existing.columns]
    batch     = existing[existing["id"].isin(saved_ids)].sort_values("id")
    print(batch[available].to_string(index=False))


if __name__ == "__main__":
    run()
