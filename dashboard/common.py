"""
common.py — Shared helpers for the research dashboard.

Reuses brain/db.py and brain/config.py as-is (no new DB connection, no new
auth, no direct Anthropic API calls anywhere in this app).
"""
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BRAIN_DIR    = PROJECT_ROOT / "brain"
DOCS_DIR     = PROJECT_ROOT / "docs"
ML_DIR       = PROJECT_ROOT / "ml"
REPORTS_DIR  = ML_DIR / "reports"

sys.path.insert(0, str(BRAIN_DIR))
from db import _get_client, SUPABASE_ENABLED          # noqa: E402
from config import RESULT_FILE                          # noqa: E402

CSV_PATH = Path(RESULT_FILE)

# ml/*.py scripts that produce plots — shared by the Visualization Code Viewer
# and EDA Viewer pages. Prefix identifies which ml/reports/ files belong to it.
SCRIPT_INFO = {
    "eda.py": {
        "prefix": "eda_",
        "desc": "Price feature IC, ICIR, regime stability, signal decay",
    },
    "eda_brain_fields.py": {
        "prefix": "brain_fields_",
        "desc": "Brain field opportunity map (competition vs coverage)",
    },
    "eda_vol_signals.py": {
        "prefix": "vol_",
        "desc": "Realized volatility signal IC + rolling annual IC",
    },
    "eda_fundamental_signals.py": {
        "prefix": "fund_",
        "desc": "Fundamental IC (local research only, not for Brain submission)",
    },
}


# ── Data loaders ──────────────────────────────────────────────────────────

@st.cache_data(ttl=60, show_spinner="Loading Supabase results...")
def load_results_full() -> tuple[pd.DataFrame, str]:
    """One row per (alpha, experiment, result). Returns (df, source).

    source is "supabase" on success, "csv" if Supabase is not configured or
    the fetch failed, so callers can tell the user which one they're seeing.
    """
    if SUPABASE_ENABLED:
        try:
            return _load_results_from_supabase(), "supabase"
        except Exception as e:
            st.warning(f"Supabase fetch failed, falling back to CSV: {e}")
    return _load_results_from_csv(), "csv"


def _load_results_from_supabase() -> pd.DataFrame:
    sb = _get_client()

    alphas      = pd.DataFrame(sb.table("alphas").select("id,expression,created_by,created_at").execute().data)
    experiments = pd.DataFrame(sb.table("experiments").select(
        "id,alpha_id,region,universe,delay,decay,neutralization,submitted_by,submitted_at").execute().data)
    results     = pd.DataFrame(sb.table("worldquant_results").select("*").execute().data)
    yearly      = pd.DataFrame(sb.table("yearly_stats").select("experiment_id,year,sharpe").execute().data)
    alpha_roots = pd.DataFrame(sb.table("alpha_roots").select("*").execute().data)
    roots       = pd.DataFrame(sb.table("roots").select("id,name").execute().data)
    submitted   = pd.DataFrame(sb.table("submitted").select("brain_alpha_id,self_corr_value").execute().data)

    if results.empty:
        return pd.DataFrame()

    alphas      = alphas.rename(columns={"id": "alpha_pk"})
    experiments = experiments.rename(columns={"id": "experiment_pk"})

    exp_alpha = experiments.merge(alphas, left_on="alpha_id", right_on="alpha_pk", how="left")
    df = results.merge(exp_alpha, left_on="experiment_id", right_on="experiment_pk", how="left")

    # Root names, comma-joined per alpha
    if not alpha_roots.empty and not roots.empty:
        ar = alpha_roots.merge(roots.rename(columns={"id": "root_id", "name": "root_name"}), on="root_id")
        root_map = ar.groupby("alpha_id")["root_name"].apply(lambda s: ", ".join(sorted(set(s)))).to_dict()
    else:
        root_map = {}
    df["root"] = df["alpha_id"].map(root_map).fillna("")

    # Yearly sharpe pivoted into sharpe_2019..sharpe_2023-style columns
    if not yearly.empty:
        piv = yearly.pivot_table(index="experiment_id", columns="year", values="sharpe", aggfunc="first")
        piv.columns = [f"sharpe_{int(c)}" for c in piv.columns]
        df = df.merge(piv, left_on="experiment_id", right_index=True, how="left")

    submitted_ids = set(submitted["brain_alpha_id"]) if not submitted.empty else set()
    df["submitted"] = df["brain_alpha_id"].isin(submitted_ids)

    if "simulated_at" in df.columns:
        df["date"] = pd.to_datetime(df["simulated_at"], errors="coerce").dt.date
    else:
        df["date"] = None

    return df


def _load_results_from_csv() -> pd.DataFrame:
    if not CSV_PATH.exists():
        return pd.DataFrame()
    df = pd.read_csv(CSV_PATH)
    df["root"] = ""
    df["submitted"] = False
    df["date"] = None
    return df


@st.cache_data(ttl=60)
def load_submitted() -> pd.DataFrame:
    if not SUPABASE_ENABLED:
        return pd.DataFrame()
    sb = _get_client()
    return pd.DataFrame(sb.table("submitted").select("*").execute().data)


@st.cache_data(ttl=300)
def load_roots() -> pd.DataFrame:
    if not SUPABASE_ENABLED:
        return pd.DataFrame()
    sb = _get_client()
    return pd.DataFrame(sb.table("roots").select("*").execute().data)


@st.cache_data(ttl=60)
def load_analyses() -> pd.DataFrame:
    if not SUPABASE_ENABLED:
        return pd.DataFrame()
    sb = _get_client()
    return pd.DataFrame(sb.table("analyses").select("*").execute().data)


def not_submitted_pass_alphas(df: pd.DataFrame) -> pd.DataFrame:
    """PASS alphas absent from `submitted` — likely blocked by self-correlation."""
    if df.empty:
        return df
    passed = df[df["passed"] == "PASS"]
    return passed[~passed["submitted"]]


# ── UI helpers ────────────────────────────────────────────────────────────

def scrollable_html(html_fragment: str, height: int = 420):
    """Wrap arbitrary HTML (e.g. a plotly figure) in an overflow-x:auto div.

    Needed for wide charts/tables in the narrow VS Code Simple Browser pane.
    Rendered via st.iframe + a data: URI so no separate static file is needed.
    """
    import base64

    wrapped = f"""<!doctype html><html><body style="margin:0;">
    <div style="overflow-x:auto; overflow-y:hidden; border:1px solid rgba(128,128,128,0.25);
                border-radius:6px; padding:4px; box-sizing:border-box;">
        {html_fragment}
    </div>
    </body></html>"""
    b64 = base64.b64encode(wrapped.encode("utf-8")).decode("ascii")
    st.iframe(src=f"data:text/html;base64,{b64}", height=height)


def scrollable_plotly(fig, min_width: int = 900, height: int = 420):
    html_fragment = fig.to_html(include_plotlyjs="cdn", full_html=False,
                                 default_width=f"{min_width}px", default_height=f"{height - 20}px")
    scrollable_html(html_fragment, height=height)


def run_streaming(cmd: list[str], cwd: Path, placeholder) -> int:
    """Run a subprocess, streaming stdout/stderr into a Streamlit placeholder.

    Uses sys.executable so the child process runs with the same interpreter
    (and installed packages) as the Streamlit app itself.
    """
    process = subprocess.Popen(
        cmd, cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, bufsize=1, universal_newlines=True,
    )
    lines: list[str] = []
    for line in iter(process.stdout.readline, ""):
        lines.append(line.rstrip("\n"))
        placeholder.code("\n".join(lines[-800:]), language="text")
    process.stdout.close()
    return process.wait()


def python_executable() -> str:
    return sys.executable


def timestamp_slug() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def short_expr(expr: str, n: int = 70) -> str:
    if not isinstance(expr, str):
        return ""
    return expr if len(expr) <= n else expr[: n - 3] + "..."
