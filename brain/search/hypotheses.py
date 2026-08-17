"""
hypotheses.py — The current research hypothesis queued for
brain/search/pipeline.py.

Mirrors brain/alphas.py's convention: this file holds ONE hypothesis and gets
overwritten before each pipeline run, not accumulated. History of which
hypotheses were tried, when, and by whom is already preserved in Supabase
(`search_runs`/`search_queries`, written by db_log.py every run_hypothesis.py
call) — no need to also keep old entries in this file.

Workflow (see docs/field_retrieval_guide.md "Closed research loop"):
  1. Claude Code overwrites CURRENT_HYPOTHESIS with the next hypothesis text,
     tags (must be valid brain/knowledge_tags.py keys), and a hand-drafted
     search context (entity/measurement/direction/time_property/queries) --
     this replaces query_gen.py's LLM call.
  2. Run:
         py brain/search/run_hypothesis.py --run-by yourname
     This is the only step in the loop that calls an LLM API -- rerank.py.
  3. Paste the printed Shortlist / Diagnostics / Experiment-summary tables
     back to Claude Code.
  4. Claude Code drafts usage hypotheses + concrete brain/alphas.py
     candidates from that output directly (usage_gen.py's LLM call is
     skipped by default too -- pass --usage-gen to opt back in).
  5. Claude Code overwrites CURRENT_HYPOTHESIS with the next one -- back to
     step 2.
"""

CURRENT_HYPOTHESIS = {
    "hypothesis": (
        "A recent increase in bullish options positioning -- put/call "
        "volume ratio shifting toward calls and implied breakevens "
        "widening -- reflects informed flow that leads equity prices, "
        "so it predicts near-term positive returns before the "
        "information is fully incorporated into the underlying."
    ),
    "tags": ["options_positioning_flow"],
    "context": {
        "entity": [
            "options market positioning",
            "put/call volume ratio",
            "implied breakeven",
            "informed options flow",
        ],
        "measurement": [
            "change in put/call ratio",
            "shift in implied breakeven",
            "positioning momentum",
            "flow imbalance",
        ],
        "direction": [
            "rising bullish positioning predicts positive returns",
            "rising bearish positioning predicts negative returns",
        ],
        "time_property": [
            "short window (days)",
            "change over time rather than level",
            "leading indicator ahead of price",
        ],
        "queries": [
            "put call volume ratio",
            "implied breakeven straddle",
            "options open interest change",
            "options volume skew shift",
            "informed options flow indicator",
            "options positioning sentiment",
            "call put ratio change",
            "options implied move",
        ],
    },
}
