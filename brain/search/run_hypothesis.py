"""
run_hypothesis.py — Thin CLI wrapper around pipeline.run_pipeline() that runs
CURRENT_HYPOTHESIS from hypotheses.py, instead of retyping
--hypothesis/--tags/--context-json by hand for every run.

    py brain/search/run_hypothesis.py

--run-by defaults to `git config user.name`, so no args are needed on a
normal clone of this repo. Wires hypotheses.CURRENT_HYPOTHESIS["context"] straight into
run_pipeline(search_context=...), so query_gen.py's LLM call is skipped.
usage_gen.py's LLM call is skipped too by default (Claude Code drafts usage
hypotheses from the printed tables below instead) -- pass --usage-gen to opt
back in. rerank.py is the only stage that calls an LLM API in the default
path.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hypotheses import CURRENT_HYPOTHESIS
from pipeline import run_pipeline


def _default_run_by() -> str:
    """git config user.name -> OS username -> "unknown". Lets --run-by be
    omitted entirely on a machine that's already git-configured (every
    teammate's, since they clone/push this repo)."""
    try:
        name = subprocess.run(
            ["git", "config", "user.name"], capture_output=True, text=True, timeout=3,
        ).stdout.strip()
        if name:
            return name
    except Exception:
        pass
    try:
        import getpass
        return getpass.getuser()
    except Exception:
        return "unknown"


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    import argparse
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--run-by", default=_default_run_by(), help="defaults to `git config user.name`")
    p.add_argument("--top-k", type=int, default=None, help="override RERANK_TOP_K")
    p.add_argument("--pool-size", type=int, default=None, help="override CANDIDATE_POOL_SIZE")
    p.add_argument("--usage-gen", action="store_true", help="opt back into usage_gen's LLM call")
    args = p.parse_args()

    entry = CURRENT_HYPOTHESIS

    result = run_pipeline(
        entry["hypothesis"], entry["tags"], run_by=args.run_by,
        rerank_top_k=args.top_k, candidate_pool_size=args.pool_size,
        search_context=entry["context"], run_usage_gen=args.usage_gen,
    )

    print("\n=== Shortlist ===")
    cols = ["field_id", "category", "total_score", "reasoning"]
    print(result["shortlist"][[c for c in cols if c in result["shortlist"].columns]].to_string())

    print("\n=== Diagnostics ===")
    print(result["diagnostics"].to_string())

    print("\n=== Experiment summary ===")
    print(result["experiment_summary"])

    if args.usage_gen:
        print("\n=== Usage hypotheses ===")
        print(result["usage_hypotheses"].to_string())

    print("\nDone. Paste the tables above to Claude Code, which will overwrite "
          "hypotheses.py with the next hypothesis once this one's been used.")
