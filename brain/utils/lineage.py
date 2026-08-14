"""
lineage.py — Query root-based alpha lineage from Supabase for Claude input.

Usage:
    python brain/utils/lineage.py --root MOMENTUM
    python brain/utils/lineage.py --root MOMENTUM --save
    python brain/utils/lineage.py --list-roots
"""
import sys
import os
import json
import argparse
from pathlib import Path
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from db import _get_client, SUPABASE_ENABLED

DATAFIELDS_CSV = Path(__file__).resolve().parent.parent.parent / "docs" / "brain_datafields.csv"

ROOT_DOMAIN_KEYWORDS = {
    "MOMENTUM":        ["momentum", "returns", "price", "roc", "trend", "mkt"],
    "REVERSAL":        ["reversal", "mean_rev", "reversion", "bounce"],
    "VALUE":           ["value", "book", "earning", "pe", "pb", "ev", "yield"],
    "QUALITY":         ["quality", "roe", "roa", "margin", "accrual", "profitability"],
    "VOLUME":          ["volume", "turnover", "vwap", "adv", "amihud"],
    "LIQUIDITY":       ["liquidity", "spread", "impact", "float", "mktcap"],
    "VOLATILITY":      ["volatility", "vol", "vix", "atr", "std", "variance", "risk"],
    "ANALYST_REVISION":["analyst", "revision", "estimate", "eps", "sue", "guidance", "forecast"],
    "GROWTH":          ["growth", "rev_yoy", "eps_yoy", "capex", "cagr"],
    "SENTIMENT":       ["sentiment", "short", "put", "call", "option", "news"],
    "OPTIONS":         ["option", "iv", "skew", "put", "call", "delta", "gamma"],
}


def _safe_float(v):
    try:
        return round(float(v), 4) if v is not None else None
    except (ValueError, TypeError):
        return None


def get_lineage(root_name: str, top_n: int = 30) -> dict:
    """Return structured lineage context for Claude."""
    if not SUPABASE_ENABLED:
        raise RuntimeError("Supabase not configured — check brain/.env")

    sb  = _get_client()
    rn  = root_name.upper()

    # 1. Find root id
    root_resp = sb.table("roots").select("id,name,assigned_member").eq("name", rn).limit(1).execute()
    if not root_resp.data:
        available = [r["name"] for r in sb.table("roots").select("name").execute().data]
        raise ValueError(f"Root '{rn}' not found. Available: {available}")
    root = root_resp.data[0]

    # 2. All alpha_ids under this root
    ar_resp = sb.table("alpha_roots").select("alpha_id").eq("root_id", root["id"]).execute()
    alpha_ids = [r["alpha_id"] for r in ar_resp.data]

    alphas_data = []
    pass_alphas = []
    fail_alphas = []
    failure_counts = defaultdict(int)
    change_success = defaultdict(list)
    change_fail    = defaultdict(list)

    for alpha_id in alpha_ids:
        # Alpha expression
        a_resp = sb.table("alphas").select("id,expression,generation_method,created_by,created_at,hypothesis_id") \
            .eq("id", alpha_id).limit(1).execute()
        if not a_resp.data:
            continue
        alpha = a_resp.data[0]

        # Hypothesis this alpha was designed to test (if tagged) — the mechanism/
        # theory behind it, so lineage shows *why*, not just pass/fail history.
        hypothesis = None
        if alpha.get("hypothesis_id"):
            h_resp = sb.table("hypotheses") \
                .select("key,knowledge_text,justification,observation") \
                .eq("id", alpha["hypothesis_id"]).limit(1).execute()
            if h_resp.data:
                h = h_resp.data[0]
                t_resp = sb.table("hypothesis_tags").select("tag").eq("hypothesis_id", alpha["hypothesis_id"]).execute()
                hypothesis = {
                    "key":           h["key"],
                    "tags":          [t["tag"] for t in t_resp.data],
                    "knowledge":     h.get("knowledge_text"),
                    "justification": h.get("justification"),
                }

        # Experiments for this alpha
        exp_resp = sb.table("experiments").select("*").eq("alpha_id", alpha_id).execute()
        for exp in exp_resp.data:
            exp_id = exp["id"]

            # Results
            res_resp = sb.table("worldquant_results").select("*").eq("experiment_id", exp_id).limit(1).execute()
            if not res_resp.data:
                continue
            res = res_resp.data[0]

            # Yearly stats
            yr_resp = sb.table("yearly_stats").select("year,sharpe").eq("experiment_id", exp_id) \
                .order("year").execute()
            yearly = {r["year"]: _safe_float(r["sharpe"]) for r in yr_resp.data}

            # Analysis
            an_resp = sb.table("analyses").select("observations,failure_types,recommended_actions,confidence") \
                .eq("experiment_id", exp_id).limit(1).execute()
            analysis = an_resp.data[0] if an_resp.data else None

            # Parent relationships
            rel_resp = sb.table("alpha_relationships") \
                .select("parent_alpha_id,relationship_type,change_type,change_description,target_failure") \
                .eq("child_alpha_id", alpha_id).execute()
            parents = rel_resp.data

            # Child count
            child_resp = sb.table("alpha_relationships") \
                .select("id").eq("parent_alpha_id", alpha_id).execute()
            child_count = len(child_resp.data)

            entry = {
                "alpha_id":          alpha_id[:8],
                "brain_alpha_id":    res.get("brain_alpha_id"),
                "expression":        alpha["expression"],
                "generation_method": alpha.get("generation_method"),
                "created_by":        alpha.get("created_by"),
                "settings": {
                    "decay":          exp.get("decay"),
                    "neutralization": exp.get("neutralization"),
                    "region":         exp.get("region"),
                    "universe":       exp.get("universe"),
                    "delay":          exp.get("delay"),
                },
                "results": {
                    "sharpe":      _safe_float(res.get("sharpe")),
                    "fitness":     _safe_float(res.get("fitness")),
                    "turnover":    _safe_float(res.get("turnover_pct")),
                    "passed":      res.get("passed"),
                    "fail_reason": res.get("fail_reason"),
                    "sharpe_std":  _safe_float(res.get("sharpe_std")),
                    "sharpe_min":  _safe_float(res.get("sharpe_min")),
                    "sharpe_max":  _safe_float(res.get("sharpe_max")),
                    "yearly":      yearly,
                },
                "parents":     [{"alpha_id": p["parent_alpha_id"][:8], "change_type": p["change_type"],
                                  "change_description": p["change_description"]} for p in parents],
                "child_count": child_count,
                "analysis":    analysis,
                "hypothesis":  hypothesis,
            }
            alphas_data.append(entry)

            passed = res.get("passed") == "PASS"
            if passed:
                pass_alphas.append(entry)
            else:
                fail_alphas.append(entry)
                reason = res.get("fail_reason", "UNKNOWN")
                failure_counts[reason] += 1

            # Track what changes led to pass/fail
            for rel in parents:
                ct = rel.get("change_type", "UNKNOWN")
                if passed:
                    change_success[ct].append(rel.get("change_description", ""))
                else:
                    change_fail[ct].append(rel.get("change_description", ""))

    # 3. Untested Brain datafields for this root domain
    untested_fields = []
    if DATAFIELDS_CSV.exists():
        import pandas as pd
        df_fields = pd.read_csv(DATAFIELDS_CSV)
        keywords = ROOT_DOMAIN_KEYWORDS.get(rn, [])
        if keywords:
            pattern = "|".join(keywords)
            mask = (
                df_fields["fieldname"].str.lower().str.contains(pattern, na=False) |
                df_fields.get("description", pd.Series(dtype=str)).str.lower().str.contains(pattern, na=False)
            ) & (df_fields["alphaCount"] == 0)
            for _, row in df_fields[mask].head(15).iterrows():
                untested_fields.append({
                    "fieldname": row["fieldname"],
                    "category":  row.get("category", ""),
                    "coverage":  _safe_float(row.get("coverage")),
                })

    # 4. Sort: best pass first, then fails sorted by Sharpe desc
    pass_alphas.sort(key=lambda x: x["results"]["sharpe"] or 0, reverse=True)
    fail_alphas.sort(key=lambda x: x["results"]["sharpe"] or 0, reverse=True)
    sorted_alphas = (pass_alphas + fail_alphas)[:top_n]

    return {
        "root": {
            "name":            root["name"],
            "assigned_member": root.get("assigned_member"),
        },
        "summary": {
            "total_submitted":  len(alphas_data),
            "pass_count":       len(pass_alphas),
            "fail_count":       len(fail_alphas),
            "pass_rate":        round(len(pass_alphas) / len(alphas_data), 2) if alphas_data else 0,
            "repeated_failures": dict(sorted(failure_counts.items(), key=lambda x: -x[1])),
        },
        "effective_changes": {k: v for k, v in change_success.items() if v},
        "ineffective_changes": {k: v for k, v in change_fail.items() if v},
        "alphas": sorted_alphas,
        "untested_brain_fields": untested_fields,
        "context_for_claude": (
            f"Root: {rn} | "
            f"{len(pass_alphas)} PASS / {len(fail_alphas)} FAIL out of {len(alphas_data)} submitted. "
            f"Top failures: {', '.join(list(failure_counts.keys())[:3]) or 'none yet'}. "
            f"Use 'alphas' list for lineage and 'untested_brain_fields' for new signal ideas."
        ),
    }


def print_lineage(root_name: str):
    data = get_lineage(root_name)
    s    = data["summary"]
    print(f"\n{'='*60}")
    print(f"  Root: {data['root']['name']}  |  Assigned: {data['root']['assigned_member'] or 'TBD'}")
    print(f"  Submitted: {s['total_submitted']}  |  PASS: {s['pass_count']}  |  FAIL: {s['fail_count']}")
    print(f"  Repeated failures: {s['repeated_failures']}")
    print(f"{'='*60}\n")

    for a in data["alphas"]:
        r = a["results"]
        status = "PASS" if r["passed"] == "PASS" else f"FAIL({r['fail_reason']})"
        print(f"  [{status:25s}] Sharpe={r['sharpe']:5}  Fitness={r['fitness']:5}  TO={r['turnover']:5}%")
        print(f"    Brain ID: {a['brain_alpha_id'] or 'N/A'}  |  method: {a['generation_method']}")
        print(f"    Expr: {a['expression'][:80]}{'...' if len(a['expression'])>80 else ''}")
        if a["hypothesis"]:
            h = a["hypothesis"]
            print(f"    Hypothesis [{h['key']}] tags={h['tags']}: {h['justification']}")
        if a["parents"]:
            for p in a["parents"]:
                print(f"    Parent [{p['alpha_id']}] -> {p['change_type']}: {p['change_description']}")
        if a["analysis"] and a["analysis"].get("recommended_actions"):
            print(f"    Next: {a['analysis']['recommended_actions'][0]}")
        print()

    if data["untested_brain_fields"]:
        print(f"  Untested Brain fields for {root_name}:")
        for f in data["untested_brain_fields"]:
            print(f"    - {f['fieldname']}  (coverage={f['coverage']}, category={f['category']})")
    print()


def list_roots():
    if not SUPABASE_ENABLED:
        print("[!] Supabase not configured")
        return
    sb   = _get_client()
    rows = sb.table("roots").select("name,assigned_member").execute().data
    print("\nAvailable roots:")
    for r in rows:
        member = r.get("assigned_member") or "TBD"
        print(f"  {r['name']:25s}  assigned: {member}")
    print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Query alpha lineage by root")
    parser.add_argument("--root",        type=str, help="Root name (e.g. MOMENTUM)")
    parser.add_argument("--save",        action="store_true", help="Save JSON to scratchpad")
    parser.add_argument("--list-roots",  action="store_true", help="List all roots")
    parser.add_argument("--top",         type=int, default=30, help="Max alphas to include")
    args = parser.parse_args()

    if args.list_roots:
        list_roots()
        sys.exit(0)

    if not args.root:
        parser.print_help()
        sys.exit(1)

    print_lineage(args.root)

    if args.save:
        data      = get_lineage(args.root, top_n=args.top)
        out_path  = Path(__file__).resolve().parent.parent.parent / "docs" / f"lineage_{args.root.upper()}.json"
        out_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Saved to {out_path}")
        print("Paste this JSON into the conversation with Claude to generate next alphas.")
