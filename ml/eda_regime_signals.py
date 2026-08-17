"""
eda_regime_signals.py — ML-based macro regime detection + regime-conditional /
risk-scaled signal validation, local pre-check before Brain FastExpr submission.

Macro data comes from FRED (official, no API key needed for the CSV endpoint) —
NOT yfinance. yfinance has no true macro series (CPI/PMI/rates) and is unreliable
for anything beyond equity OHLCV; FRED is the correct source for this.

  VIXCLS  : CBOE Volatility Index (daily)          — fear/vol regime
  T10Y2Y  : 10Y-2Y Treasury yield spread (daily)   — business-cycle proxy
  NFCI    : Chicago Fed Nat'l Financial Conditions Index (weekly, ffilled) — pre-built stress index

Regime detection:
  GaussianMixture (sklearn) on standardized [vix, vix_chg20, term, nfci]
  -> REGIME_K clusters, relabeled by mean VIX ascending (Low-Vol / Normal / Stress).
  This is a data-driven replacement for eda.py's hardcoded REGIME_YEARS.

Two hypotheses tested before anything gets promoted to brain/alphas.py:
  1. regime_conditional_signal   : does a feature's IC differ meaningfully across ML regimes?
  2. risk_based_position_scaling : does dividing a proven feature by realized vol
                                    (r_parkinson_30, already in the feature set) improve IC/ICIR?

Only mechanisms that show a real, non-trivial effect here are worth spending a Brain
simulation on — this script is the local filter, not the final validation.

Run: py ml/eda_regime_signals.py
Output: data/macro_fred.parquet          (cached FRED pull)
        ml/reports/regime_timeline.png
        ml/reports/regime_ic_by_regime.csv
        ml/reports/regime_vol_scaling.csv
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import logging
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from config import DATA_DIR, REPORTS_DIR, FEATURE_FILE, START_DATE, END_DATE

REPORTS_DIR.mkdir(exist_ok=True)

MACRO_FILE = DATA_DIR / "macro_fred.parquet"
FRED_SERIES = {"vix": "VIXCLS", "term": "T10Y2Y", "nfci": "NFCI"}
REGIME_K = 3
TARGET = "target_10d"
RISK_FEATURE = "r_hl_pos"      # Grade A per eda_regime_grade.csv — the feature to test risk-scaling on
RISK_VOL_COL = "r_parkinson_30"  # already-computed realized-vol feature, used as the risk denominator


# ── 1. FRED macro data ──────────────────────────────────────────────────

def download_fred_macro() -> pd.DataFrame:
    if MACRO_FILE.exists():
        logging.info(f"macro cache: {MACRO_FILE}")
        return pd.read_parquet(MACRO_FILE)

    logging.info("Downloading macro series from FRED ...")
    frames = {}
    for key, series_id in FRED_SERIES.items():
        url = (f"https://fred.stlouisfed.org/graph/fredgraph.csv"
               f"?id={series_id}&cosd={START_DATE}&coed={END_DATE}")
        raw = pd.read_csv(url)
        raw.columns = ["date", key]
        raw[key] = pd.to_numeric(raw[key], errors="coerce")
        raw["date"] = pd.to_datetime(raw["date"])
        frames[key] = raw
        logging.info(f"  {series_id}: {len(raw)} obs, {raw['date'].min().date()} ~ {raw['date'].max().date()}")

    calendar = pd.DataFrame({"date": pd.bdate_range(START_DATE, END_DATE)})
    macro = calendar
    for key, raw in frames.items():
        macro = macro.merge(raw, on="date", how="left")

    macro = macro.sort_values("date").ffill()
    macro["vix_z60"] = ((macro["vix"] - macro["vix"].rolling(60).mean())
                         / (macro["vix"].rolling(60).std() + 1e-8))
    macro["vix_chg20"] = macro["vix"].pct_change(20)
    macro = macro.dropna().reset_index(drop=True)

    macro.to_parquet(MACRO_FILE, index=False)
    logging.info(f"macro saved: {MACRO_FILE} ({len(macro)} rows)")
    return macro


# ── 2. ML regime detection ──────────────────────────────────────────────

def fit_regimes(macro: pd.DataFrame, k: int = REGIME_K) -> pd.DataFrame:
    cols = ["vix", "vix_chg20", "term", "nfci"]
    X = StandardScaler().fit_transform(macro[cols].values)

    gmm = GaussianMixture(n_components=k, covariance_type="full", random_state=0, n_init=5)
    cluster = gmm.fit_predict(X)

    cluster_vix = macro.groupby(cluster)["vix"].mean().sort_values()
    order = {old: new for new, old in enumerate(cluster_vix.index)}
    labels_by_k = {3: ["Low-Vol", "Normal", "Stress"],
                   4: ["Low-Vol", "Normal", "Stress", "Crisis"]}
    names = labels_by_k.get(k, [f"Regime{i}" for i in range(k)])

    macro = macro.copy()
    macro["regime_id"] = [order[c] for c in cluster]
    macro["regime"] = macro["regime_id"].map(dict(enumerate(names)))

    logging.info("Regime cluster means (VIX):")
    for i, name in enumerate(names):
        sub = macro[macro["regime_id"] == i]
        logging.info(f"  {name:8s}: n={len(sub):5d}  mean_vix={sub['vix'].mean():.1f}  "
                     f"mean_term={sub['term'].mean():+.2f}  mean_nfci={sub['nfci'].mean():+.2f}")
    return macro


def plot_regime_timeline(macro: pd.DataFrame, save_path: Path):
    colors = {"Low-Vol": "#2ecc71", "Normal": "#3498db", "Stress": "#e74c3c", "Crisis": "#8e44ad"}
    fig, ax = plt.subplots(figsize=(16, 5))
    ax.plot(macro["date"], macro["vix"], color="black", linewidth=0.8, label="VIX")

    for name in macro["regime"].unique():
        mask = macro["regime"] == name
        ax.scatter(macro.loc[mask, "date"], macro.loc[mask, "vix"],
                   s=4, color=colors.get(name, "gray"), label=name)

    ax.set_title(f"ML-Detected Macro Regimes (GaussianMixture, k={REGIME_K}) vs VIX")
    ax.set_ylabel("VIX")
    ax.legend(markerscale=3, fontsize=9)
    ax.grid(alpha=0.3)
    plt.tight_layout()
    fig.savefig(save_path, dpi=150)
    plt.close(fig)
    logging.info(f"  saved: {save_path.name}")


# ── 3. IC helpers ────────────────────────────────────────────────────────

def spearman_ic(a: np.ndarray, b: np.ndarray) -> float:
    mask = ~(np.isnan(a) | np.isnan(b))
    if mask.sum() < 30:
        return np.nan
    ic, _ = spearmanr(a[mask], b[mask])
    return float(ic)


def monthly_icir(df: pd.DataFrame, feat: str, target: str) -> tuple:
    monthly = [spearman_ic(g[feat].values, g[target].values)
               for _, g in df.groupby(df["date"].dt.to_period("M"))]
    arr = np.array([x for x in monthly if not np.isnan(x)])
    return float(arr.mean()), float(arr.mean() / (arr.std() + 1e-8))


# ── 4. Hypothesis 1: regime-conditional IC ──────────────────────────────

def ic_by_regime(df: pd.DataFrame, r_cols: list, target: str) -> pd.DataFrame:
    logging.info("Computing IC per feature per ML regime ...")
    records = []
    for feat in r_cols:
        row = {"feature": feat}
        ics = {}
        for name, g in df.groupby("regime"):
            ic = spearman_ic(g[feat].values, g[target].values)
            row[name] = ic
            ics[name] = ic
        vals = [v for v in ics.values() if not np.isnan(v)]
        row["dispersion"] = (max(vals) - min(vals)) if len(vals) >= 2 else np.nan
        records.append(row)
    return pd.DataFrame(records).set_index("feature").sort_values("dispersion", ascending=False)


# ── 5. Hypothesis 2: risk-based (vol-scaled) signal ─────────────────────

def test_risk_scaling(df: pd.DataFrame, feat: str, vol_col: str, target: str) -> pd.DataFrame:
    logging.info(f"Testing risk-scaling: {feat} / {vol_col} ...")
    scaled = df[feat] / df[vol_col].clip(lower=1e-4)
    lo, hi = scaled.quantile([0.01, 0.99])
    scaled = scaled.clip(lo, hi)

    tmp = df[["date", target]].copy()
    tmp["raw"] = df[feat]
    tmp["scaled"] = scaled

    raw_ic, raw_icir = monthly_icir(tmp.rename(columns={"raw": feat}), feat, target)
    tmp2 = tmp.rename(columns={"scaled": "scaled_signal"})
    scaled_ic, scaled_icir = monthly_icir(tmp2, "scaled_signal", target)

    return pd.DataFrame([
        {"variant": "raw",    "feature": feat,                    "mean_ic": raw_ic,    "icir": raw_icir},
        {"variant": "scaled", "feature": f"{feat}_over_{vol_col}", "mean_ic": scaled_ic, "icir": scaled_icir},
    ])


# ── Main ──────────────────────────────────────────────────────────────

def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")

    logging.info("[1/4] FRED macro data")
    macro = download_fred_macro()

    logging.info("\n[2/4] ML regime detection")
    macro = fit_regimes(macro)
    plot_regime_timeline(macro, REPORTS_DIR / "regime_timeline.png")

    logging.info("\n[3/4] Loading feature panel + merging regimes")
    df = pd.read_parquet(FEATURE_FILE)
    df["date"] = pd.to_datetime(df["date"])
    before = len(df)
    df = df.merge(macro[["date", "regime"]], on="date", how="left").dropna(subset=["regime"])
    logging.info(f"  matched {len(df):,}/{before:,} rows to a regime")

    r_cols = [c for c in df.columns if c.startswith("r_")]

    logging.info("\n[4/4] Hypothesis tests")
    regime_ic = ic_by_regime(df, r_cols, TARGET)
    regime_ic.to_csv(REPORTS_DIR / "regime_ic_by_regime.csv")
    logging.info(f"  saved: regime_ic_by_regime.csv (top dispersion: "
                 f"{regime_ic.index[0]} = {regime_ic['dispersion'].iloc[0]:.4f})")

    vol_scaling = test_risk_scaling(df, RISK_FEATURE, RISK_VOL_COL, TARGET)
    vol_scaling.to_csv(REPORTS_DIR / "regime_vol_scaling.csv", index=False)
    logging.info("  saved: regime_vol_scaling.csv")
    logging.info(vol_scaling.to_string(index=False))

    logging.info("\nDone. Read regime_ic_by_regime.csv (dispersion column) and "
                 "regime_vol_scaling.csv (icir raw vs scaled) before promoting anything "
                 "to brain/alphas.py.")


if __name__ == "__main__":
    main()
