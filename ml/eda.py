"""
Price-Only Feature EDA — Foundation for Academic Research

Analysis pipeline:
  1. Annual IC Heatmap         : which signals survive 2016/2018 regimes
  2. Signal Decay Analysis     : IC vs forecast horizon (1~30 days)
  3. IC Sharpe (ICIR)          : signal quality ranking vs Brain IS results
  4. Feature Correlation Map   : redundancy structure

Outputs:
  reports/eda_ic_heatmap.png
  reports/eda_signal_decay.png
  reports/eda_icir.png
  reports/eda_feature_corr.png
  reports/eda_summary.txt

Run: py 15_price_eda.py
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import logging
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import seaborn as sns

from config import DATA_DIR, REPORTS_DIR, FEATURE_FILE

REPORTS_DIR.mkdir(exist_ok=True)

# Feature display names
FEAT_LABELS = {
    "r_rev_5d":       "Rev 5d",
    "r_rev_21d":      "Rev 21d",
    "r_rev_63d":      "Rev 63d",
    "r_ts_rank_5":    "TSRank 5d",
    "r_ts_rank_10":   "TSRank 10d",
    "r_ts_rank_21":   "TSRank 21d",
    "r_hl_pos":       "HL Midpoint",
    "r_arg_min_21":   "ArgMin 21d",
    "r_bb_pct":       "Bollinger %B",
    "r_vwap_dev":     "VWAP Dev",
    "r_oc_ret":       "OC Return",
    "r_parkinson_5":  "Parkinson 5d",
    "r_parkinson_30": "Parkinson 30d",
    "r_vrp_proxy":    "VRP Proxy",
    "r_vol_ratio":    "Vol/ADV20",
    "r_vol_ret":      "VolWt Return",
}


# ── Utils ─────────────────────────────────────────────────────────────

def spearman_ic(a: np.ndarray, b: np.ndarray) -> float:
    mask = ~(np.isnan(a) | np.isnan(b))
    if mask.sum() < 30:
        return np.nan
    ic, _ = spearmanr(a[mask], b[mask])
    return float(ic)


def label(feat: str) -> str:
    return FEAT_LABELS.get(feat, feat)


# ── 1. Annual IC Heatmap ─────────────────────────────────────────────

def annual_ic(df: pd.DataFrame, r_cols: list, target: str) -> pd.DataFrame:
    log.info("Computing annual Spearman IC ...")
    df = df.copy()
    df["year"] = df["date"].dt.year
    years = sorted(df["year"].unique())

    records = []
    for feat in r_cols:
        row = {"feature": feat}
        for yr in years:
            mask = df["year"] == yr
            row[yr] = spearman_ic(df.loc[mask, feat].values,
                                  df.loc[mask, target].values)
        records.append(row)

    return pd.DataFrame(records).set_index("feature")


def plot_ic_heatmap(ic_df: pd.DataFrame, save_path: Path):
    ylabels = [label(c) for c in ic_df.index]

    fig, ax = plt.subplots(figsize=(16, 7))
    norm = mcolors.TwoSlopeNorm(vmin=-0.05, vcenter=0, vmax=0.08)
    sns.heatmap(
        ic_df.values, ax=ax,
        xticklabels=ic_df.columns,
        yticklabels=ylabels,
        cmap="RdYlGn", norm=norm,
        linewidths=0.3,
        annot=True, fmt=".2f", annot_kws={"size": 7},
    )
    ax.set_title(
        "Annual Spearman IC (target = 10d decay-weighted return)",
        fontsize=12,
    )
    ax.set_xlabel("Year")
    ax.set_ylabel("Feature")
    plt.tight_layout()
    fig.savefig(save_path, dpi=150)
    plt.close(fig)
    log.info(f"  saved: {save_path.name}")


# ── 2. Signal Decay ───────────────────────────────────────────────────

def signal_decay(df: pd.DataFrame, r_cols: list) -> pd.DataFrame:
    log.info("Computing signal decay (IC vs lag 1~30d) ...")

    prices = pd.read_parquet(
        DATA_DIR / "prices.parquet", columns=["date", "ticker", "returns"]
    )
    prices["date"] = pd.to_datetime(prices["date"])
    prices = prices.sort_values(["ticker", "date"])

    lags = [1, 2, 3, 5, 7, 10, 14, 21, 30]
    records = {feat: {} for feat in r_cols}

    for lag in lags:
        log.info(f"  lag={lag}d ...")
        fwd = prices.groupby("ticker")["returns"].shift(-lag)
        tgt = fwd.groupby(prices["date"]).transform(
            lambda x: (x - x.mean()) / (x.std(ddof=0) + 1e-8)
            if x.notna().sum() > 20 else np.nan
        )
        merged = df[["date", "ticker"] + r_cols].copy()
        merged["_tgt"] = tgt.values[: len(merged)]

        for feat in r_cols:
            records[feat][lag] = spearman_ic(
                merged[feat].values, merged["_tgt"].values
            )

    decay_df = pd.DataFrame(records).T
    decay_df.columns = lags
    return decay_df


def plot_signal_decay(decay_df: pd.DataFrame, save_path: Path):
    groups = {
        "Reversal / Momentum":   ["r_rev_5d", "r_rev_21d", "r_rev_63d",
                                   "r_ts_rank_5", "r_ts_rank_10", "r_ts_rank_21"],
        "Price Microstructure":  ["r_hl_pos", "r_arg_min_21",
                                   "r_parkinson_30", "r_vrp_proxy"],
        "Mean-Reversion / Intraday": ["r_bb_pct", "r_vwap_dev", "r_oc_ret"],
        "Volume-Based":          ["r_vol_ratio", "r_vol_ret", "r_parkinson_5"],
    }

    lags = decay_df.columns.tolist()
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))

    for ax, (gname, feats) in zip(axes.flat, groups.items()):
        for feat in feats:
            if feat not in decay_df.index:
                continue
            vals = decay_df.loc[feat, lags].values
            ax.plot(
                lags, vals,
                marker="o", markersize=4,
                linestyle="-", linewidth=1.5,
                label=label(feat),
            )
        ax.axhline(0, color="gray", linewidth=0.8, linestyle=":")
        ax.set_title(gname, fontsize=10)
        ax.set_xlabel("Forecast Horizon (days)")
        ax.set_ylabel("Spearman IC")
        ax.legend(fontsize=7)
        ax.grid(alpha=0.3)

    fig.suptitle(
        "Signal Decay — Spearman IC vs Forecast Horizon (2010–2024)",
        fontsize=12,
    )
    plt.tight_layout()
    fig.savefig(save_path, dpi=150)
    plt.close(fig)
    log.info(f"  saved: {save_path.name}")


# ── 3. ICIR ──────────────────────────────────────────────────────────

def compute_icir(df: pd.DataFrame, r_cols: list, target: str) -> pd.DataFrame:
    log.info("Computing monthly ICIR ...")
    df = df.copy()
    df["ym"] = df["date"].dt.to_period("M")

    records = []
    for feat in r_cols:
        monthly = []
        for _, grp in df.groupby("ym"):
            monthly.append(spearman_ic(grp[feat].values, grp[target].values))
        arr = np.array([x for x in monthly if not np.isnan(x)])
        records.append({
            "feature":  feat,
            "mean_ic":  arr.mean(),
            "icir":     arr.mean() / (arr.std() + 1e-8),
            "pos_pct":  (arr > 0).mean(),
            "n_months": len(arr),
        })

    return (pd.DataFrame(records)
            .set_index("feature")
            .sort_values("icir", ascending=False))


def plot_icir(icir_df: pd.DataFrame, save_path: Path):
    labels_list = [label(c) for c in icir_df.index]
    colors = ["#3498db"] * len(icir_df)

    fig, axes = plt.subplots(1, 3, figsize=(16, 6))

    axes[0].barh(labels_list, icir_df["icir"], color=colors)
    axes[0].axvline(0, color="black", linewidth=0.8)
    axes[0].set_title("IC Sharpe (ICIR)\n= mean monthly IC / std")
    axes[0].set_xlabel("ICIR")

    axes[1].barh(labels_list, icir_df["mean_ic"] * 100, color=colors)
    axes[1].axvline(0, color="black", linewidth=0.8)
    axes[1].set_title("Mean Monthly IC (%)")
    axes[1].set_xlabel("IC (%)")

    axes[2].barh(labels_list, icir_df["pos_pct"] * 100, color=colors)
    axes[2].axvline(50, color="gray", linewidth=0.8, linestyle="--")
    axes[2].set_title("IC > 0 Rate (%)\n-- = 50% baseline")
    axes[2].set_xlabel("Positive Rate (%)")

    for ax in axes:
        ax.tick_params(axis="y", labelsize=8)
        ax.grid(axis="x", alpha=0.3)

    fig.suptitle(
        "Feature Predictive Power (2010–2024, target = 10d decay-weighted return)",
        fontsize=12,
    )
    plt.tight_layout()
    fig.savefig(save_path, dpi=150)
    plt.close(fig)
    log.info(f"  saved: {save_path.name}")


# ── 4. Feature Correlation ───────────────────────────────────────────

def plot_feature_corr(df: pd.DataFrame, r_cols: list, save_path: Path):
    log.info("Computing cross-sectional feature correlations ...")
    sample_dates = (
        df["date"].drop_duplicates()
        .sample(min(200, df["date"].nunique()), random_state=42)
    )
    sub = df[df["date"].isin(sample_dates)]
    corr = (
        sub.groupby("date")[r_cols]
        .apply(lambda g: g.corr(), include_groups=False)
        .groupby(level=1)
        .mean()
    )
    ylabels = [label(c) for c in corr.index]
    xlabels = [label(c) for c in corr.columns]

    fig, ax = plt.subplots(figsize=(12, 10))
    mask = np.triu(np.ones_like(corr, dtype=bool), k=1)
    sns.heatmap(
        corr, ax=ax, mask=mask,
        cmap="RdBu_r", vmin=-1, vmax=1,
        annot=True, fmt=".2f", annot_kws={"size": 7},
        linewidths=0.3,
        xticklabels=xlabels, yticklabels=ylabels,
    )
    ax.set_title(
        "Average Cross-Sectional Correlation Between Features\n(200-day sample average)",
        fontsize=12,
    )
    plt.tight_layout()
    fig.savefig(save_path, dpi=150)
    plt.close(fig)
    log.info(f"  saved: {save_path.name}")


# ── 5. Regime Stability Grading ───────────────────────────────────────

import matplotlib.patches as mpatches  # needed for regime legend

# Regime periods for conditional IC analysis
REGIME_YEARS = {
    "Low-Vol": [2016, 2017],
    "Correction": [2018, 2022],
    "Crisis": [2020],
    "Normal": [2013, 2014, 2015, 2019, 2021, 2023, 2024],
}


def compute_regime_grade(ic_ann: pd.DataFrame) -> pd.DataFrame:
    """
    Grade each feature A/B/C/F by IC_Sharpe (= IS_LADDER proxy).
    IC_Sharpe = mean(annual IC) / std(annual IC)

    Grades:
      A : IC_Sharpe >= 1.5 and pos_rate >= 80%  (IS_LADDER-ready)
      B : IC_Sharpe >= 1.0 and pos_rate >= 65%  (moderate stability)
      C : IC_Sharpe >= 0.5 and mean IC > 0      (noisy but positive)
      F : otherwise                              (unreliable)
    """
    records = []
    for feat in ic_ann.index:
        vals = ic_ann.loc[feat].dropna()
        if len(vals) < 3:
            continue
        mean_ic   = vals.mean()
        std_ic    = vals.std() + 1e-8
        ic_sharpe = mean_ic / std_ic
        pos_rate  = (vals > 0).mean()

        regime_ics = {}
        for regime, years in REGIME_YEARS.items():
            yr_vals = vals[[y for y in years if y in vals.index]]
            regime_ics[regime] = float(yr_vals.mean()) if len(yr_vals) > 0 else np.nan

        if ic_sharpe >= 1.5 and pos_rate >= 0.80:
            grade = "A"
        elif ic_sharpe >= 1.0 and pos_rate >= 0.65:
            grade = "B"
        elif ic_sharpe >= 0.5 and mean_ic > 0:
            grade = "C"
        else:
            grade = "F"

        records.append({
            "feature":    feat,
            "mean_ic":    mean_ic,
            "std_ic":     std_ic,
            "ic_sharpe":  ic_sharpe,
            "pos_rate":   pos_rate,
            "grade":      grade,
            **{f"regime_{r}": v for r, v in regime_ics.items()},
        })

    return (pd.DataFrame(records)
            .set_index("feature")
            .sort_values("ic_sharpe", ascending=False))


def plot_regime_stability(grade_df: pd.DataFrame, save_path: Path):
    grade_colors = {"A": "#2ecc71", "B": "#f39c12", "C": "#3498db", "F": "#e74c3c"}
    colors = [grade_colors[g] for g in grade_df["grade"]]
    labels_list = [label(f) for f in grade_df.index]

    fig, axes = plt.subplots(1, 2, figsize=(16, 7))

    ax = axes[0]
    ax.barh(labels_list, grade_df["ic_sharpe"], color=colors)
    ax.axvline(0,   color="black",  linewidth=0.8)
    ax.axvline(0.5, color="blue",   linewidth=0.8, linestyle=":", label="Grade C")
    ax.axvline(1.0, color="orange", linewidth=0.8, linestyle="--", label="Grade B")
    ax.axvline(1.5, color="green",  linewidth=0.8, linestyle="-",  label="Grade A")
    handles = [mpatches.Patch(color=c, label=f"Grade {g}") for g, c in grade_colors.items()]
    ax.legend(handles=handles, fontsize=8, loc="lower right")
    ax.set_xlabel("IC_Sharpe  (= IS_LADDER regime-stability proxy)")
    ax.set_title("Feature Regime Stability — IC_Sharpe\n(mean annual IC / std, 2010-2024)")
    ax.grid(axis="x", alpha=0.3)

    ax = axes[1]
    regime_cols = [c for c in grade_df.columns if c.startswith("regime_")]
    if regime_cols:
        regime_data = grade_df[regime_cols].rename(columns=lambda c: c.replace("regime_", ""))
        norm = plt.Normalize(vmin=-0.03, vmax=0.06)
        im = ax.imshow(regime_data.values, cmap="RdYlGn", norm=norm, aspect="auto")
        ax.set_xticks(range(len(regime_data.columns)))
        ax.set_xticklabels(regime_data.columns, fontsize=9)
        ax.set_yticks(range(len(grade_df)))
        ax.set_yticklabels(labels_list, fontsize=8)
        for i in range(len(grade_df)):
            for j in range(len(regime_data.columns)):
                v = regime_data.iloc[i, j]
                if not np.isnan(v):
                    ax.text(j, i, f"{v:.3f}", ha="center", va="center", fontsize=7)
        plt.colorbar(im, ax=ax, shrink=0.8, label="Mean IC")
        ax.set_title("Mean IC by Regime Period\n(Low-Vol=2016-17, Correction=2018+2022, Crisis=2020)")

    fig.suptitle("Regime Stability Grading — IS_LADDER Readiness by Feature", fontsize=12)
    plt.tight_layout()
    fig.savefig(save_path, dpi=150)
    plt.close(fig)
    log.info(f"  saved: {save_path.name}")


# ── Main ─────────────────────────────────────────────────────────────

def main():
    log.info(f"Loading: {FEATURE_FILE.name}")
    df = pd.read_parquet(FEATURE_FILE)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["date", "ticker"])
    log.info(f"  rows: {len(df):,}  period: {df['date'].min().date()} ~ {df['date'].max().date()}")

    r_cols = [c for c in df.columns if c.startswith("r_")]
    target = "target_10d"
    log.info(f"  features: {len(r_cols)} r_* columns")

    # 1. Annual IC
    log.info("\n[1/5] Annual IC Heatmap")
    ic_ann = annual_ic(df, r_cols, target)
    plot_ic_heatmap(ic_ann, REPORTS_DIR / "eda_ic_heatmap.png")
    ic_ann.to_csv(REPORTS_DIR / "eda_ic_annual.csv")

    # 2. Signal Decay
    log.info("\n[2/5] Signal Decay")
    decay = signal_decay(df, r_cols)
    plot_signal_decay(decay, REPORTS_DIR / "eda_signal_decay.png")
    decay.to_csv(REPORTS_DIR / "eda_signal_decay.csv")

    # 3. ICIR
    log.info("\n[3/5] ICIR")
    icir = compute_icir(df, r_cols, target)
    plot_icir(icir, REPORTS_DIR / "eda_icir.png")
    icir.to_csv(REPORTS_DIR / "eda_icir.csv")

    # 4. Feature Correlation
    log.info("\n[4/5] Feature Correlation")
    plot_feature_corr(df, r_cols, REPORTS_DIR / "eda_feature_corr.png")

    # 5. Regime Stability Grading
    log.info("\n[5/5] Regime Stability Grading")
    grade_df = compute_regime_grade(ic_ann)
    plot_regime_stability(grade_df, REPORTS_DIR / "eda_regime_stability.png")
    grade_df.to_csv(REPORTS_DIR / "eda_regime_grade.csv")
    log.info("  Grade distribution: " + str(grade_df["grade"].value_counts().to_dict()))

    # Summary text
    summary = REPORTS_DIR / "eda_summary.txt"
    with open(summary, "w", encoding="utf-8") as f:
        f.write("=" * 60 + "\n")
        f.write("Price-Only Feature EDA Summary\n")
        f.write("=" * 60 + "\n\n")
        f.write(f"Period  : {df['date'].min().date()} ~ {df['date'].max().date()}\n")
        f.write(f"Universe: {df['ticker'].nunique()} stocks\n")
        f.write(f"Rows    : {len(df):,}\n\n")

        f.write("Top 10 Features by ICIR (target_10d):\n")
        for feat, row in icir.head(10).iterrows():
            star = "★ " + BRAIN_PASS.get(feat, "") if feat in BRAIN_PASS else "  "
            f.write(
                f"  {star}{label(feat):22s}  ICIR={row['icir']:+.3f}  "
                f"MeanIC={row['mean_ic']:+.4f}  Pos={row['pos_pct']:.0%}\n"
            )

        f.write("\nRegime Stability Grades (IC_Sharpe):\n")
        for feat, row in grade_df.iterrows():
            brain_tag = f" [{BRAIN_PASS[feat]}]" if feat in BRAIN_PASS else ""
            f.write(
                f"  Grade {row['grade']}  {label(feat):22s}  "
                f"IC_Sharpe={row['ic_sharpe']:+.3f}  PosRate={row['pos_rate']:.0%}"
                f"{brain_tag}\n"
            )

        f.write("\nAnnual IC — Brain-verified signals:\n")
        for feat, tag in BRAIN_PASS.items():
            if feat in ic_ann.index:
                f.write(f"\n  {feat}  ({tag}):\n")
                for yr in sorted(ic_ann.columns):
                    v = ic_ann.loc[feat, yr]
                    weak = "  <- weak" if abs(v) < 0.005 else ""
                    f.write(f"    {yr}: {v:+.4f}{weak}\n")

    log.info(f"\nSummary: {summary}")
    log.info("=== EDA complete ===")


if __name__ == "__main__":
    main()
