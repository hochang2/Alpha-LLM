"""
eda_vol_signals.py — Realized volatility signal IC analysis.

Computes vol features from prices.parquet (no external data needed):
  hist_vol_20   : 20-day historical volatility (annualized)
  hist_vol_60   : 60-day historical volatility
  hist_vol_120  : 120-day historical volatility
  parkinson_20  : Parkinson estimator (High-Low range)
  parkinson_60  : 60-day Parkinson
  garman_klass  : Garman-Klass estimator (OHLC)
  vol_of_vol    : volatility of 20-day vol (vol regime instability)
  vol_ratio     : hist_vol_20 / hist_vol_120  (short vs long vol)
  vol_spread    : hist_vol_20 - hist_vol_60   (vol term structure)
  atr_norm      : ATR(14) normalized by close price

IC analysis:
  - Rank IC (Spearman) vs 5d, 10d, 21d forward returns
  - Rolling annual IC (by calendar year) → regime stability
  - ICIR = mean(IC) / std(IC) across rolling quarters

Run: py ml/eda_vol_signals.py
Output: ml/reports/vol_ic_heatmap.png
        ml/reports/vol_rolling_ic.png
        ml/reports/vol_icir.png
        ml/reports/vol_signal_summary.csv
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
from config import PRICE_FILE, REPORTS_DIR

REPORTS_DIR.mkdir(exist_ok=True)

FORWARD_HORIZONS = [5, 10, 21]   # days


# ── Feature computation ────────────────────────────────────────────────────

def compute_vol_features(prices: pd.DataFrame) -> pd.DataFrame:
    """Compute all realized vol features. Returns ticker-date indexed DataFrame."""
    results = []

    for ticker, g in prices.groupby("ticker"):
        g = g.sort_values("date").copy()
        ret   = g["returns"]
        hi    = g["high"]
        lo    = g["low"]
        op    = g["open"]
        cl    = g["close"]

        # Historical vol
        hv20  = ret.rolling(20).std() * np.sqrt(252)
        hv60  = ret.rolling(60).std() * np.sqrt(252)
        hv120 = ret.rolling(120).std() * np.sqrt(252)

        # Parkinson estimator: vol from high-low range
        log_hl = np.log(hi / lo)
        pk20   = np.sqrt((log_hl**2).rolling(20).mean() / (4 * np.log(2))) * np.sqrt(252)
        pk60   = np.sqrt((log_hl**2).rolling(60).mean() / (4 * np.log(2))) * np.sqrt(252)

        # Garman-Klass estimator
        log_hl2 = 0.5 * (np.log(hi / lo)**2)
        log_cc  = (2 * np.log(2) - 1) * (np.log(cl / op)**2)
        gk_raw  = (log_hl2 - log_cc).rolling(20).mean()
        gk20    = np.sqrt(gk_raw.clip(0)) * np.sqrt(252)

        # Vol of vol (instability)
        vov     = hv20.rolling(60).std()

        # Vol ratio & spread (term structure)
        vol_ratio  = hv20 / hv120.replace(0, np.nan)
        vol_spread = hv20 - hv60

        # ATR normalized
        tr  = pd.concat([hi - lo,
                         (hi - cl.shift(1)).abs(),
                         (lo - cl.shift(1)).abs()], axis=1).max(axis=1)
        atr = tr.rolling(14).mean() / cl

        # Forward returns (targets)
        fwd = {}
        for h in FORWARD_HORIZONS:
            fwd[f"fwd_{h}d"] = cl.pct_change(h).shift(-h)

        row = pd.DataFrame({
            "date":        g["date"].values,
            "ticker":      ticker,
            "hist_vol_20":  hv20.values,
            "hist_vol_60":  hv60.values,
            "hist_vol_120": hv120.values,
            "parkinson_20": pk20.values,
            "parkinson_60": pk60.values,
            "garman_klass": gk20.values,
            "vol_of_vol":   vov.values,
            "vol_ratio":    vol_ratio.values,
            "vol_spread":   vol_spread.values,
            "atr_norm":     atr.values,
            **{k: v.values for k, v in fwd.items()},
        })
        results.append(row)

    return pd.concat(results, ignore_index=True)


# ── IC computation ─────────────────────────────────────────────────────────

FEATURES = [
    "hist_vol_20", "hist_vol_60", "hist_vol_120",
    "parkinson_20", "parkinson_60", "garman_klass",
    "vol_of_vol", "vol_ratio", "vol_spread", "atr_norm",
]


def daily_ic(df: pd.DataFrame, feature: str, target: str) -> pd.Series:
    """Compute cross-sectional Spearman rank IC per day."""
    ics = []
    for date, g in df.groupby("date"):
        sub = g[[feature, target]].dropna()
        if len(sub) < 20:
            continue
        ic, _ = spearmanr(sub[feature], sub[target])
        ics.append({"date": date, "ic": ic})
    return pd.DataFrame(ics).set_index("date")["ic"]


def rolling_annual_ic(ic_series: pd.Series) -> pd.DataFrame:
    """Mean IC per calendar year."""
    years = ic_series.index.year
    annual = ic_series.groupby(years).agg(["mean", "std", "count"])
    annual.columns = ["ic_mean", "ic_std", "n_days"]
    annual["icir"] = annual["ic_mean"] / annual["ic_std"].replace(0, np.nan)
    return annual


# ── Plots ──────────────────────────────────────────────────────────────────

def plot_ic_heatmap(ic_matrix: pd.DataFrame):
    """IC heatmap: features × forward horizons."""
    fig, ax = plt.subplots(figsize=(8, 6))
    sns.heatmap(ic_matrix, annot=True, fmt=".3f", center=0,
                cmap="RdYlGn", ax=ax, linewidths=0.5)
    ax.set_title("Realized Vol Signals — Mean IC vs Forward Returns")
    ax.set_xlabel("Forward Horizon")
    ax.set_ylabel("Feature")
    plt.tight_layout()
    out = REPORTS_DIR / "vol_ic_heatmap.png"
    plt.savefig(out, dpi=150)
    plt.close()
    print(f"  Saved: {out}")


def plot_rolling_ic(annual_dict: dict, horizon: str):
    """Rolling annual IC for all features."""
    fig, ax = plt.subplots(figsize=(12, 5))
    for feat, ann in annual_dict.items():
        ax.plot(ann.index, ann["ic_mean"], marker="o", markersize=3, label=feat, alpha=0.7)
    ax.axhline(0, color="black", linewidth=0.8, linestyle="--")
    ax.set_xlabel("Year")
    ax.set_ylabel("Mean IC")
    ax.set_title(f"Annual Rolling IC — {horizon} forward return")
    ax.legend(fontsize=7, ncol=2)
    plt.tight_layout()
    out = REPORTS_DIR / f"vol_rolling_ic_{horizon}.png"
    plt.savefig(out, dpi=150)
    plt.close()
    print(f"  Saved: {out}")


def plot_icir_bar(summary: pd.DataFrame):
    summary_sorted = summary.sort_values("icir_5d", ascending=True)
    fig, ax = plt.subplots(figsize=(8, 5))
    colors = ["#2ecc71" if v > 0 else "#e74c3c" for v in summary_sorted["icir_5d"]]
    ax.barh(summary_sorted.index, summary_sorted["icir_5d"], color=colors)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_xlabel("ICIR (5d)")
    ax.set_title("Realized Vol Features — ICIR Ranking (5-day forward return)")
    plt.tight_layout()
    out = REPORTS_DIR / "vol_icir.png"
    plt.savefig(out, dpi=150)
    plt.close()
    print(f"  Saved: {out}")


# ── Main ───────────────────────────────────────────────────────────────────

def main():
    print("Loading prices.parquet ...")
    prices = pd.read_parquet(PRICE_FILE)
    prices["date"] = pd.to_datetime(prices["date"])
    print(f"  {len(prices):,} rows | {prices['ticker'].nunique()} tickers | "
          f"{prices['date'].min().date()} ~ {prices['date'].max().date()}")

    print("\nComputing vol features ...")
    df = compute_vol_features(prices)
    df["date"] = pd.to_datetime(df["date"])
    df = df.dropna(subset=FEATURES, how="all")
    print(f"  Feature table: {len(df):,} rows")

    # IC matrix (all features × all horizons)
    ic_rows = []
    annual_by_feat_horizon = {}

    for feat in FEATURES:
        print(f"  IC [{feat}] ...", end=" ")
        row = {"feature": feat}
        for h in FORWARD_HORIZONS:
            target = f"fwd_{h}d"
            ic_series = daily_ic(df, feat, target)
            mean_ic   = ic_series.mean()
            icir      = mean_ic / ic_series.std() if ic_series.std() > 0 else 0
            row[f"ic_{h}d"]   = round(mean_ic, 4)
            row[f"icir_{h}d"] = round(icir, 3)

            # Annual rolling for 5d only (main horizon)
            if h == 5:
                annual = rolling_annual_ic(ic_series)
                annual_by_feat_horizon[feat] = annual

        ic_rows.append(row)
        print(f"IC_5d={row['ic_5d']:+.4f}  ICIR={row['icir_5d']:+.3f}")

    summary = pd.DataFrame(ic_rows).set_index("feature")
    summary_path = REPORTS_DIR / "vol_signal_summary.csv"
    summary.to_csv(summary_path)
    print(f"\n  Saved: {summary_path}")

    # IC heatmap
    ic_matrix = summary[[f"ic_{h}d" for h in FORWARD_HORIZONS]].copy()
    ic_matrix.columns = [f"{h}d" for h in FORWARD_HORIZONS]
    plot_ic_heatmap(ic_matrix)

    # Rolling annual IC (5d)
    plot_rolling_ic(annual_by_feat_horizon, "5d")

    # ICIR bar
    plot_icir_bar(summary)

    print("\n=== Vol Signal Summary ===")
    print(summary[[f"ic_{h}d" for h in FORWARD_HORIZONS] +
                  [f"icir_{h}d" for h in FORWARD_HORIZONS]].to_string())

    # Brain expression suggestions for top signals
    print("\n=== Brain Expression Suggestions (top 3 by ICIR 5d) ===")
    top3 = summary.nlargest(3, "icir_5d")
    suggestions = {
        "hist_vol_20":  "rank(-ts_std_dev(returns, 20))",
        "parkinson_20": "rank(-sqrt(ts_mean(power(log(high/low),2), 20)))",
        "garman_klass": "rank(-ts_mean(0.5*power(log(high/low),2) - (2*log(2)-1)*power(log(close/open),2), 20))",
        "vol_of_vol":   "rank(-ts_std_dev(ts_std_dev(returns, 20), 60))",
        "vol_ratio":    "rank(ts_std_dev(returns,20) / ts_std_dev(returns,120))",
        "vol_spread":   "rank(ts_std_dev(returns,20) - ts_std_dev(returns,60))",
        "atr_norm":     "rank(-ts_mean((high-low)/close, 14))",
        "hist_vol_60":  "rank(-ts_std_dev(returns, 60))",
        "hist_vol_120": "rank(-ts_std_dev(returns, 120))",
        "parkinson_60": "rank(-sqrt(ts_mean(power(log(high/low),2), 60)))",
    }
    for feat in top3.index:
        expr = suggestions.get(feat, "N/A")
        print(f"  {feat}: {expr}")
        print(f"    IC_5d={top3.loc[feat,'ic_5d']:+.4f}  ICIR={top3.loc[feat,'icir_5d']:+.3f}")


if __name__ == "__main__":
    main()
