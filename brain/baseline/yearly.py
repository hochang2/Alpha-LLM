"""
yearly.py — Full per-year extraction from a Brain yearly-stats recordset.

The shared parser.py::_parse_recordsets only keeps sharpe/fitness/turnover/returns
per year (that's all the alpha pipeline has ever needed). The baseline collection
needs the fuller set the API actually returns (drawdown, margin, long/short count,
pnl, bookSize) per CLAUDE.md section 9 — extracted here rather than widening the
shared parser, so the alpha pipeline's schema is untouched.

Unit conventions match parser.py's overall (IS-level) parsing for consistency:
  turnover, returns, drawdown : fraction -> * 100 (pct)
  margin                      : fraction -> * 10000 (bps)
  longCount, shortCount, pnl, bookSize : as-is
"""

YEARLY_FULL_COLS = ["year", "sharpe", "fitness", "turnover_pct", "returns_pct",
                     "drawdown_pct", "margin_bps", "long_count", "short_count",
                     "pnl", "book_size"]


def parse_yearly_full(recordsets):
    """recordsets -> list[dict], one dict per year with YEARLY_FULL_COLS keys."""
    if not recordsets:
        return []

    schema = recordsets.get("schema", {})
    props = [p["name"] for p in schema.get("properties", [])]
    records = recordsets.get("records", [])
    if not props:
        return []

    rows = []
    for rec in records:
        r = dict(zip(props, rec))
        year = r.get("year")
        if not year:
            continue

        def pct(key):
            v = r.get(key)
            return round(v * 100, 2) if v is not None else None

        rows.append({
            "year": int(year),
            "sharpe": round(r["sharpe"], 2) if r.get("sharpe") is not None else None,
            "fitness": round(r["fitness"], 2) if r.get("fitness") is not None else None,
            "turnover_pct": pct("turnover"),
            "returns_pct": pct("returns"),
            "drawdown_pct": pct("drawdown"),
            "margin_bps": round(r["margin"] * 10000, 4) if r.get("margin") is not None else None,
            "long_count": r.get("longCount"),
            "short_count": r.get("shortCount"),
            "pnl": r.get("pnl"),
            "book_size": r.get("bookSize"),
        })
    return rows
