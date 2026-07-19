"""
eda_fundamental_signals.py — Fundamental signal IC analysis (local, NOT for Brain submission).

Uses SimFin data (fundamentals.parquet) to compute:
  - ROE, ROA, profit margin, debt ratio (value/quality signals)
  - EPS growth YoY (earnings momentum)
  - SUE proxy: (EPS_t - EPS_{t-4}) / rolling_std  (surprise proxy without consensus)
  - Revenue growth YoY

NOTE: These signals use quarterly update frequency.
Brain simulation with quarterly data consistently fails IS_LADDER (regime instability).
Use this analysis to understand signal behavior, not for direct Brain submission.
For Brain: apply ts_decay_linear / longer windows to smooth out quarterly steps.

Run: py ml/eda_fundamental_signals.py
Output: ml/reports/fund_ic_heatmap.png
        ml/reports/fund_rolling_ic.png
        ml/reports/fund_signal_summary.csv
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from config import PRICE_FILE, FUND_FILE, REPORTS_DIR

REPORTS_DIR.mkdir(exist_ok=True)

FORWARD_HORIZONS = [5, 21, 63]   # days (5d/monthly/quarterly)


# ── Feature computation ────────────────────────────────────────────────────

def compute_fund_features(fund: pd.DataFrame, prices: pd.DataFrame) -> pd.DataFrame:
    """
    Build a daily panel of fundamental features.
    Fundamental data is point-in-time (report_date) — forward-filled to daily.
    """
    fund = fund.copy()
    fund["report_date"] = pd.to_datetime(fund["report_date"])
    fund = fund.sort_values(["ticker", "report_date"])

    rows = []
    all_dates = pd.to_datetime(prices["date"].unique())
    all_dates = pd.DatetimeIndex(sorted(all_dates))

    for ticker, g in fund.groupby("ticker"):
        g = g.set_index("report_date").sort_index()

        # Compute features (quarterly)
        eps      = g["net_income"] / g["shares"].replace(0, np.nan)
        rev      = g["revenue"]
        assets   = g["assets"]
        equity   = g["equity"].replace(0, np.nan)
        net_inc  = g["net_income"]

        roe       = net_inc / equity
        roa       = net_inc / assets.replace(0, np.nan)
        margin    = net_inc / rev.replace(0, np.nan)
        debt_rat  = g["debt"] / assets.replace(0, np.nan)

        eps_yoy   = eps / eps.shift(4).replace(0, np.nan) - 1
        rev_yoy   = rev / rev.shift(4).replace(0, np.nan) - 1

        # SUE proxy: standardized unexpected earnings
        eps_chg   = eps - eps.shift(4)
        eps_std   = eps_chg.rolling(8, min_periods=4).std()
        sue       = eps_chg / eps_std.replace(0, np.nan)

        feat_df = pd.DataFrame({
            "ticker":   ticker,
            "roe":      roe,
            "roa":      roa,
            "margin":   margin,
            "debt_rat": debt_rat,
            "eps_yoy":  eps_yoy,
            "rev_yoy":  rev_yoy,
            "sue":      sue,
        })

        # Forward-fill to daily (point-in-time: data known as of report_date)
        ticker_prices = prices[prices["ticker"] == ticker][["date"]].copy()
        if ticker_prices.empty:
            continue
        ticker_prices["date"] = pd.to_datetime(ticker_prices["date"])
        ticker_prices = ticker_prices.set_index("date").sort_index()

        daily = ticker_prices.copy()
        for col in ["roe", "roa", "margin", "debt_rat", "eps_yoy", "rev_yoy", "sue"]:
            s = feat_df[col].dropna()
            if s.empty:
                daily[col] = np.nan
                continue
            # Forward-fill: known at report_date, stays until next report
            daily[col] = s.reindex(daily.index, method="ffill")

        daily["ticker"] = ticker
        rows.append(daily.reset_index())

    return pd.concat(rows, ignore_index=True)


# ── IC computation ─────────────────────────────────────────────────────────

FEATURES = ["roe", "roa", "margin", "debt_rat", "eps_yoy", "rev_yoy", "sue"]


def daily_ic(df: pd.DataFrame, feature: str, target: str) -> pd.Series:
    ics = []
    for date, g in df.groupby("date"):
        sub = g[[feature, target]].dropna()
        if len(sub) < 20:
            continue
        ic, _ = spearmanr(sub[feature], sub[target])
        ics.append({"date": date, "ic": ic})
    if not ics:
        return pd.Series(dtype=float, name="ic")
    return pd.DataFrame(ics).set_index("date")["ic"]


def rolling_annual_ic(ic_series: pd.Series) -> pd.DataFrame:
    years = ic_series.index.year
    annual = ic_series.groupby(years).agg(["mean", "std", "count"])
    annual.columns = ["ic_mean", "ic_std", "n_days"]
    annual["icir"] = annual["ic_mean"] / annual["ic_std"].replace(0, np.nan)
    return annual


# ── Plots ──────────────────────────────────────────────────────────────────

def plot_ic_heatmap(ic_matrix: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.heatmap(ic_matrix, annot=True, fmt=".3f", center=0,
                cmap="RdYlGn", ax=ax, linewidths=0.5)
    ax.set_title("Fundamental Signals — Mean IC vs Forward Returns\n(Note: quarterly update frequency)")
    plt.tight_layout()
    out = REPORTS_DIR / "fund_ic_heatmap.png"
    plt.savefig(out, dpi=150)
    plt.close()
    print(f"  Saved: {out}")


def plot_rolling_ic(annual_dict: dict):
    fig, ax = plt.subplots(figsize=(12, 5))
    for feat, ann in annual_dict.items():
        ax.plot(ann.index, ann["ic_mean"], marker="o", markersize=3, label=feat, alpha=0.7)
    ax.axhline(0, color="black", linewidth=0.8, linestyle="--")
    ax.set_xlabel("Year")
    ax.set_ylabel("Mean IC")
    ax.set_title("Fundamental Signals — Annual IC (5-day forward return)")
    ax.legend(fontsize=8)
    plt.tight_layout()
    out = REPORTS_DIR / "fund_rolling_ic.png"
    plt.savefig(out, dpi=150)
    plt.close()
    print(f"  Saved: {out}")


# ── Main ───────────────────────────────────────────────────────────────────

def main():
    print("Loading prices.parquet ...")
    prices = pd.read_parquet(PRICE_FILE)
    prices["date"] = pd.to_datetime(prices["date"])

    print("Loading fundamentals.parquet ...")
    fund = pd.read_parquet(FUND_FILE)
    print(f"  Fund: {len(fund):,} rows | {fund['ticker'].nunique()} tickers")

    print("\nBuilding daily fundamental panel (forward-filling) ...")
    df = compute_fund_features(fund, prices)
    print(f"  Panel: {len(df):,} rows")

    # Merge forward returns from prices
    price_sub = prices[["date", "ticker", "close"]].copy()
    price_sub["date"] = pd.to_datetime(price_sub["date"])
    fwd_dict = {}
    for h in FORWARD_HORIZONS:
        price_sub[f"fwd_{h}d"] = price_sub.groupby("ticker")["close"].transform(
            lambda x: x.pct_change(h).shift(-h)
        )
        fwd_dict[f"fwd_{h}d"] = True

    df = df.merge(price_sub[["date", "ticker"] + [f"fwd_{h}d" for h in FORWARD_HORIZONS]],
                  on=["date", "ticker"], how="left")

    ic_rows = []
    annual_by_feat = {}

    for feat in FEATURES:
        print(f"  IC [{feat}] ...", end=" ")
        row = {"feature": feat}
        for h in FORWARD_HORIZONS:
            target    = f"fwd_{h}d"
            ic_series = daily_ic(df, feat, target)
            if ic_series.empty:
                row[f"ic_{h}d"] = 0
                row[f"icir_{h}d"] = 0
                continue
            mean_ic = ic_series.mean()
            icir    = mean_ic / ic_series.std() if ic_series.std() > 0 else 0
            row[f"ic_{h}d"]   = round(mean_ic, 4)
            row[f"icir_{h}d"] = round(icir, 3)

            if h == 5:
                annual_by_feat[feat] = rolling_annual_ic(ic_series)

        ic_rows.append(row)
        print(f"IC_5d={row['ic_5d']:+.4f}  ICIR_5d={row['icir_5d']:+.3f}")

    summary = pd.DataFrame(ic_rows).set_index("feature")
    out_path = REPORTS_DIR / "fund_signal_summary.csv"
    summary.to_csv(out_path)
    print(f"\n  Saved: {out_path}")

    ic_matrix = summary[[f"ic_{h}d" for h in FORWARD_HORIZONS]].copy()
    ic_matrix.columns = [f"{h}d" for h in FORWARD_HORIZONS]
    plot_ic_heatmap(ic_matrix)
    plot_rolling_ic(annual_by_feat)

    print("\n=== Fundamental Signal Summary ===")
    print(summary.to_string())
    print("\nNote: Quarterly update frequency -> Brain IS_LADDER failure expected.")
    print("Use these signals as inspiration for Brain expression design, not direct submission.")


if __name__ == "__main__":
    main()
