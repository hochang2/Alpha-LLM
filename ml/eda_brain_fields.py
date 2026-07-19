"""
eda_brain_fields.py — Brain datafields opportunity map.

For each category, shows:
  - Total fields available
  - Coverage (how many tickers have this data)
  - Competition (alphaCount = how many existing alphas use this field)
  - Opportunity score = coverage / (alphaCount + 1)  (high coverage, low competition)

Also maps which Brain fields have local data equivalents in prices.parquet / fundamentals.parquet.

Run: py ml/eda_brain_fields.py
Output: ml/reports/brain_fields_opportunity.csv
        ml/reports/brain_fields_summary.txt
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from config import REPORTS_DIR

FIELDS_FILE = Path(__file__).parent.parent / "docs" / "brain_datafields.csv"
OPS_FILE    = Path(__file__).parent.parent / "docs" / "brain_operators.csv"
REPORTS_DIR.mkdir(exist_ok=True)

# Local data equivalents: Brain field id → local column name
LOCAL_EQUIV = {
    "open":     "open",
    "close":    "close",
    "high":     "high",
    "low":      "low",
    "volume":   "volume",
    "returns":  "returns",
    "adv20":    "adv20",
    "vwap":     "vwap",
    # Realized vol — computable from prices
    "volatility":       "r_parkinson_30 (proxy)",
    "sharadar_volatility": "r_parkinson_30 (proxy)",
    # Fundamentals from SimFin
    "sharadar_revenue": "revenue",
    "sharadar_netinc":  "net_income",
    "sharadar_equity":  "equity",
    "sharadar_assets":  "assets",
    "sharadar_debt":    "debt",
    "sharadar_ebitda":  "ebitda",
}


def load_fields():
    df = pd.read_csv(FIELDS_FILE)
    df["alphaCount"]  = pd.to_numeric(df["alphaCount"],  errors="coerce").fillna(0)
    df["userCount"]   = pd.to_numeric(df["userCount"],   errors="coerce").fillna(0)
    df["coverage"]    = pd.to_numeric(df["coverage"],    errors="coerce").fillna(0)
    df["has_local"]   = df["id"].map(LOCAL_EQUIV).notna()
    # Opportunity: high coverage, low competition
    df["opportunity"] = df["coverage"] / (df["alphaCount"] + 1)
    return df


def category_summary(df):
    grp = df.groupby("category_name").agg(
        fields       = ("id", "count"),
        avg_coverage = ("coverage", "mean"),
        avg_alpha_ct = ("alphaCount", "mean"),
        total_alpha_ct = ("alphaCount", "sum"),
        local_fields = ("has_local", "sum"),
        avg_opportunity = ("opportunity", "mean"),
    ).sort_values("avg_opportunity", ascending=False)
    return grp


def low_competition_fields(df, n=30):
    """Fields with coverage > 0.5 and low alphaCount — highest opportunity."""
    mask = (df["coverage"] > 0.5) & (df["type"] == "MATRIX")
    return (
        df[mask]
        .sort_values("opportunity", ascending=False)
        .head(n)[["id", "description", "category_name", "dataset_name",
                  "coverage", "alphaCount", "userCount", "opportunity", "has_local"]]
    )


def plot_category_bars(grp):
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    cats = grp.index.tolist()
    x    = range(len(cats))

    ax = axes[0]
    ax.barh(cats, grp["avg_coverage"], color="#4C72B0")
    ax.set_xlabel("Avg Coverage (fraction of tickers)")
    ax.set_title("Data Coverage by Category")
    ax.set_xlim(0, 1)

    ax = axes[1]
    ax.barh(cats, grp["avg_alpha_ct"], color="#DD8452")
    ax.set_xlabel("Avg alphaCount (competition level)")
    ax.set_title("Competition by Category")

    plt.tight_layout()
    out = REPORTS_DIR / "brain_fields_category.png"
    plt.savefig(out, dpi=150)
    plt.close()
    print(f"  Saved: {out}")


def operator_summary(ops_file):
    df = pd.read_csv(ops_file)
    grp = df.groupby("category")["name"].apply(list)
    return grp


def main():
    print("Loading brain_datafields.csv ...")
    df  = load_fields()
    ops = operator_summary(OPS_FILE)

    print(f"  Total fields: {len(df)}")
    print(f"  Fields with local equivalent: {df['has_local'].sum()}")

    grp = category_summary(df)
    opp = low_competition_fields(df, n=40)

    # Save outputs
    opp_path = REPORTS_DIR / "brain_fields_opportunity.csv"
    opp.to_csv(opp_path, index=False)
    print(f"  Saved: {opp_path}")

    plot_category_bars(grp)

    # Write text summary
    summary_path = REPORTS_DIR / "brain_fields_summary.txt"
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write("=== Brain Datafields Summary ===\n\n")
        f.write(f"Total fields: {len(df)}\n")
        f.write(f"Fields with local equivalent: {df['has_local'].sum()}\n\n")

        f.write("--- Category Summary (sorted by opportunity) ---\n")
        f.write(grp.to_string())
        f.write("\n\n")

        f.write("--- Top Opportunity Fields (high coverage, low alphaCount) ---\n")
        f.write(opp[["id", "category_name", "coverage", "alphaCount", "opportunity", "has_local"]]
                .to_string(index=False))
        f.write("\n\n")

        f.write("--- Operators by Category ---\n")
        for cat, names in ops.items():
            f.write(f"\n{cat}: {', '.join(names)}\n")

    print(f"  Saved: {summary_path}")

    # Print to console
    print("\n=== Category Summary ===")
    print(grp[["fields", "avg_coverage", "avg_alpha_ct", "local_fields", "avg_opportunity"]].to_string())
    print("\n=== Top 15 Opportunity Fields ===")
    print(opp.head(15)[["id", "category_name", "coverage", "alphaCount", "opportunity"]].to_string(index=False))


if __name__ == "__main__":
    main()
