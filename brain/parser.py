import statistics


def parse_result(seq_id, expr, data, recordsets=None, os_recordsets=None):
    """Parse a Brain simulation result into a flat dict matching the DB schema.

    Column contract (maps directly to worldquant_results + experiments tables):
      passed      : "PASS" | "FAIL"
      fail_reason : comma-separated failure codes, "-" if none
    """
    if data is None:
        return {
            "id": seq_id,
            "expression": expr,
            "passed": "FAIL",
            "fail_reason": "simulation_error",
        }

    # Cross-validate expression against what Brain actually ran
    api_code = (data.get("regular") or {}).get("code", "").strip()
    if api_code and api_code != expr.strip():
        print(f"\n  [!] EXPRESSION MISMATCH — seq_id={seq_id}")
        print(f"      submitted : {expr!r}")
        print(f"      brain ran : {api_code!r}")

    is_stats = data.get("is") or {}
    os_stats = data.get("os") or {}
    settings = data.get("settings") or {}

    # ── IS metrics ────────────────────────────────────────────────────
    sharpe    = round(is_stats.get("sharpe")   or 0, 2)
    fitness   = round(is_stats.get("fitness")  or 0, 2)
    turnover  = round((is_stats.get("turnover") or 0) * 100, 1)
    returns   = round((is_stats.get("returns")  or 0) * 100, 1)
    drawdown  = round((is_stats.get("drawdown") or 0) * 100, 1)
    margin    = round((is_stats.get("margin")   or 0) * 10000, 4)   # bps
    long_cnt  = is_stats.get("longCount")
    short_cnt = is_stats.get("shortCount")

    # ── OS metrics ───────────────────────────────────────────────────
    def _os(key, pct=False):
        v = os_stats.get(key)
        if v is None:
            return None
        return round(v * 100, 1) if pct else round(v, 2)

    sharpe_os    = _os("sharpe")
    fitness_os   = _os("fitness")
    turnover_os  = _os("turnover", pct=True)
    returns_os   = _os("returns",  pct=True)
    drawdown_os  = _os("drawdown", pct=True)

    # ── Pass / fail ───────────────────────────────────────────────────
    checks    = is_stats.get("checks", [])
    check_map = {c["name"]: c["result"] for c in checks}
    failed    = [name for name, result in check_map.items() if result == "FAIL"]
    passed    = len(failed) == 0

    # ── Sim config ────────────────────────────────────────────────────
    config_cols = {
        "region":       settings.get("region"),
        "universe":     settings.get("universe"),
        "delay":        settings.get("delay"),
        "decay":        settings.get("decay"),
        "neutralization": settings.get("neutralization"),
        "truncation":   settings.get("truncation"),
        "pasteurization": settings.get("pasteurization"),
        "unit_handling": settings.get("unitHandling"),
        "nan_handling":  settings.get("nanHandling"),
    }

    # ── Yearly IS data ────────────────────────────────────────────────
    yearly_cols = _parse_recordsets(recordsets, prefix="") if recordsets else {}

    # ── Yearly OS data ────────────────────────────────────────────────
    os_yearly_cols = _parse_recordsets(os_recordsets, prefix="os_") if os_recordsets else {}

    row = {
        "id":             seq_id,
        "brain_alpha_id": data.get("id"),
        "expression":     expr,
        # IS
        "sharpe":         sharpe,
        "fitness":        fitness,
        "turnover_pct":   turnover,
        "returns_pct":    returns,
        "drawdown_pct":   drawdown,
        "margin_bps":     margin,
        "long_count":     long_cnt,
        "short_count":    short_cnt,
        # OS (None → NaN in CSV when no OS data available)
        "sharpe_os":      sharpe_os,
        "fitness_os":     fitness_os,
        "turnover_os_pct": turnover_os,
        "returns_os_pct":  returns_os,
        "drawdown_os_pct": drawdown_os,
        # Result
        "passed":         "PASS" if passed else "FAIL",
        "fail_reason":    ", ".join(failed) if failed else "-",
        # Config
        **config_cols,
        # Yearly IS
        **yearly_cols,
        # Yearly OS
        **os_yearly_cols,
        # Per-check detail
        **{f"check_{c['name']}": c["result"] for c in checks},
        **{f"check_{c['name']}_value": round(c["value"], 4)
           for c in checks if c.get("value") is not None},
        **{f"check_{c['name']}_limit": c["limit"]
           for c in checks if "limit" in c},
    }

    return row


def _parse_recordsets(recordsets, prefix=""):
    """Extract per-year metrics + sharpe_std/min/max from a recordsets response.

    prefix="" for IS, "os_" for OS.
    """
    cols = {}

    schema  = recordsets.get("schema", {})
    props   = [p["name"] for p in schema.get("properties", [])]
    records = recordsets.get("records", [])

    if not props:
        return cols

    sharpe_by_year = {}

    for rec in records:
        row  = dict(zip(props, rec))
        year = str(row.get("year", ""))
        if not year:
            continue

        s = row.get("sharpe")
        f = row.get("fitness")
        t = row.get("turnover")
        r = row.get("returns")

        if s is not None: cols[f"{prefix}sharpe_{year}"]      = round(s, 2)
        if f is not None: cols[f"{prefix}fitness_{year}"]     = round(f, 2)
        if t is not None: cols[f"{prefix}turnover_{year}_pct"] = round(t * 100, 1)
        if r is not None: cols[f"{prefix}returns_{year}_pct"]  = round(r * 100, 1)

        if s is not None:
            sharpe_by_year[year] = s

    if len(sharpe_by_year) >= 2:
        vals = list(sharpe_by_year.values())
        cols[f"{prefix}sharpe_std"] = round(statistics.stdev(vals), 2)
        cols[f"{prefix}sharpe_min"] = round(min(vals), 2)
        cols[f"{prefix}sharpe_max"] = round(max(vals), 2)

    return cols
