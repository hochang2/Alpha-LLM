"""
knowledge_tags.py — Controlled vocabulary of economic mechanisms for hypothesis tagging.

KNOWLEDGE_TAGS is the single source of truth. Every HYPOTHESES entry in alphas.py must
reference tags from this dict — run.py validates this before submitting to Brain.

Add a new tag here deliberately (not inline in alphas.py), then re-run the seed:
    python brain/knowledge_tags.py --seed
"""
import sys
from pathlib import Path

KNOWLEDGE_TAGS = {
    # Earnings / estimates
    "post_earnings_drift":               "Price underreacts to earnings surprises and continues drifting in the surprise direction for weeks after the announcement.",
    "analyst_underreaction":             "Analysts revise estimates too slowly toward new information, so recent estimate-revision direction still predicts returns.",
    "guidance_revision_drift":           "Management guidance changes are underpriced on release and continue to influence returns as the market catches up.",
    "earnings_surprise_persistence":     "Firms that surprise positively/negatively tend to keep doing so for a few quarters (earnings momentum).",

    # Value / quality / fundamentals
    "value_yield_premium":               "Cheap-on-fundamentals firms (high earnings/cashflow/book yield relative to price or EV) earn a return premium.",
    "quality_risk_premium":              "High-quality firms (stable profitability, low leverage, strong balance sheet) are systematically underpriced relative to risk.",
    "earnings_quality_accrual":          "High-accrual (low cash-backed) earnings tend to reverse; low-accrual earnings are more persistent and underpriced.",
    "profitability_margin_premium":      "Firms with structurally higher operating margins outperform, independent of value/yield signals.",

    # Price / behavioral
    "momentum_crowding":                 "Established price momentum persists but is subject to crowding/crash risk that shows up as regime-dependent decay.",
    "short_term_reversal_microstructure": "Very short-horizon price moves partly reflect liquidity/microstructure noise and mean-revert within days.",
    "disposition_effect":                "Investors hold losers too long and sell winners too early, creating predictable short-term price drift around reference prices.",

    # Volume / liquidity
    "liquidity_premium":                 "Less liquid names earn a return premium to compensate holders for higher trading costs and exit risk.",
    "illiquidity_risk_premium":          "Sudden increases in illiquidity (spread/impact) predict subsequent negative returns as a risk-compensation effect.",
    "volume_information_flow":           "Abnormal volume changes carry information about informed trading ahead of price moves.",

    # Volatility / options / sentiment
    "realized_vol_risk_premium":         "Cross-sectional differences in realized volatility are priced as a risk premium, independent of the market factor.",
    "iv_skew_sentiment":                 "Implied-volatility skew (put vs. call) reflects informed hedging/sentiment and predicts near-term directional returns.",
    "options_positioning_flow":          "Options market positioning (e.g. put/call ratios, breakevens) leads equity price moves as informed flow.",
    "news_sentiment_drift":              "Textual/news sentiment is underreacted to and drifts into price over subsequent days.",
    "supply_chain_propagation":          "Shocks to a firm propagate with a lag to its customers/suppliers via the customer-supply graph.",
}


def seed():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from db import _get_client, SUPABASE_ENABLED
    if not SUPABASE_ENABLED:
        print("[!] SUPABASE_URL / SUPABASE_KEY not set in brain/.env")
        sys.exit(1)

    sb = _get_client()
    rows = [{"tag": tag, "description": desc} for tag, desc in KNOWLEDGE_TAGS.items()]
    sb.table("knowledge_tags").upsert(rows, on_conflict="tag").execute()
    print(f"Seeded {len(rows)} knowledge_tags.")


if __name__ == "__main__":
    if "--seed" in sys.argv:
        seed()
    else:
        print(f"{len(KNOWLEDGE_TAGS)} tags defined. Run with --seed to sync to Supabase.")
        for tag in KNOWLEDGE_TAGS:
            print(f"  - {tag}")
