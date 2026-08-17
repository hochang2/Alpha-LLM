"""Results Dashboard — batch results table, filters, charts, alert badges."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import plotly.express as px
import streamlit as st

from common import (
    load_results_full, load_submitted, not_submitted_pass_alphas, scrollable_plotly,
)

st.set_page_config(page_title="Results Dashboard", page_icon="\U0001F4CA", layout="centered")
st.title("Results Dashboard")

df, source = load_results_full()
submitted_df = load_submitted()

if df.empty:
    st.info("결과가 없습니다. 배치를 먼저 실행하세요 (Run Batch 페이지).")
    st.stop()

if "sharpe" in df.columns:
    df["sharpe"] = pd.to_numeric(df["sharpe"], errors="coerce")
if "fitness" in df.columns:
    df["fitness"] = pd.to_numeric(df["fitness"], errors="coerce")
if "turnover_pct" in df.columns:
    df["turnover_pct"] = pd.to_numeric(df["turnover_pct"], errors="coerce")

# ── Alert badges ─────────────────────────────────────────────────────────

badge_col1, badge_col2 = st.columns(2)

with badge_col1:
    n_submitted = len(submitted_df)
    with st.container(border=True):
        st.markdown(f"**\U0001F4E4 제출 완료된 알파: {n_submitted}**")
        if n_submitted:
            with st.expander("목록 보기"):
                cols = [c for c in ["brain_alpha_id", "self_corr_value", "submitted_by", "submitted_at"]
                        if c in submitted_df.columns]
                st.dataframe(submitted_df[cols], width="stretch", hide_index=True)

with badge_col2:
    unverified = not_submitted_pass_alphas(df)
    with st.container(border=True):
        st.markdown(f"**⚠️ PASS인데 submitted 미등록: {len(unverified)}**")
        st.caption("자기상관(self_corr)에 걸려 제출하지 못했을 가능성")
        if len(unverified):
            with st.expander("목록 보기"):
                cols = [c for c in ["brain_alpha_id", "sharpe", "fitness", "turnover_pct", "root"]
                        if c in unverified.columns]
                st.dataframe(unverified[cols], width="stretch", hide_index=True)

st.divider()

# ── Filters ──────────────────────────────────────────────────────────────

st.subheader("필터")

f1, f2 = st.columns(2)

with f1:
    if source == "supabase" and df["date"].notna().any():
        valid_dates = sorted(df["date"].dropna().unique())
        min_d, max_d = valid_dates[0], valid_dates[-1]
        date_range = st.date_input("배치 실행일 범위", value=(min_d, max_d), min_value=min_d, max_value=max_d)
    else:
        date_range = None
        st.caption("날짜 필터 불가 (CSV fallback 모드이거나 simulated_at 없음)")

with f2:
    all_roots = sorted({r.strip() for cell in df["root"].dropna() for r in str(cell).split(",") if r.strip()})
    selected_roots = st.multiselect("Root", options=all_roots, default=[])

passed_options = sorted(df["passed"].dropna().unique().tolist())
selected_passed = st.multiselect("passed", options=passed_options, default=passed_options)

filtered = df.copy()
if date_range and isinstance(date_range, tuple) and len(date_range) == 2:
    start, end = date_range
    filtered = filtered[filtered["date"].isna() | ((filtered["date"] >= start) & (filtered["date"] <= end))]
if selected_roots:
    filtered = filtered[filtered["root"].apply(
        lambda cell: any(r in [x.strip() for x in str(cell).split(",")] for r in selected_roots)
    )]
if selected_passed:
    filtered = filtered[filtered["passed"].isin(selected_passed)]

st.caption(f"{len(filtered)} / {len(df)} 행 표시 중 (source: {source})")

# ── Table ────────────────────────────────────────────────────────────────

st.subheader("결과 테이블")

table_cols = [c for c in ["brain_alpha_id", "sharpe", "fitness", "turnover_pct", "passed",
                           "fail_reason", "root", "decay", "neutralization", "date"]
              if c in filtered.columns]
display_df = filtered[table_cols].sort_values(
    by="sharpe" if "sharpe" in table_cols else table_cols[0], ascending=False
).reset_index(drop=True)

selection = st.dataframe(
    display_df, width="stretch", hide_index=True,
    on_select="rerun", selection_mode="multi-row", key="results_table",
)

selected_rows = selection.selection.rows if selection and selection.selection else []
if selected_rows:
    st.session_state["handoff_rows"] = display_df.iloc[selected_rows].to_dict("records")
    st.success(f"{len(selected_rows)}개 행 선택됨 — Claude Handoff 페이지에서 이어서 사용할 수 있습니다.")

st.download_button(
    "CSV 다운로드", display_df.to_csv(index=False).encode("utf-8"),
    file_name="results_filtered.csv", mime="text/csv",
)

st.divider()

# ── Charts ───────────────────────────────────────────────────────────────

st.subheader("차트")

chart_df = filtered.dropna(subset=["sharpe", "fitness"]) if not filtered.empty else filtered
if not chart_df.empty:
    fig = px.scatter(
        chart_df, x="fitness", y="sharpe", color="passed",
        hover_data=["brain_alpha_id", "root"], title="Sharpe vs Fitness",
    )
    st.plotly_chart(fig, width="stretch")

to_df = filtered.dropna(subset=["sharpe", "turnover_pct"]) if not filtered.empty else filtered
if not to_df.empty:
    fig = px.scatter(
        to_df, x="turnover_pct", y="sharpe", color="passed",
        hover_data=["brain_alpha_id", "root"], title="Turnover vs Sharpe",
    )
    st.plotly_chart(fig, width="stretch")

if source == "supabase" and filtered["date"].notna().any():
    trend = filtered.dropna(subset=["date", "sharpe"]).groupby("date")["sharpe"].agg(["max", "median"]).reset_index()
    trend = trend.sort_values("date")
    if not trend.empty:
        fig = px.line(trend, x="date", y=["max", "median"], title="배치(일자)별 최고/중앙값 Sharpe 추이")
        st.plotly_chart(fig, width="stretch")
else:
    st.caption("배치별 Sharpe 추이: 날짜 정보가 없어 생략됨 (CSV fallback 모드)")

if filtered["root"].astype(bool).any():
    root_rows = []
    for _, row in filtered.iterrows():
        for r in str(row["root"]).split(","):
            r = r.strip()
            if r:
                root_rows.append({"root": r, "passed": row["passed"]})
    root_df = pd.DataFrame(root_rows)
    if not root_df.empty:
        rate = root_df.groupby("root")["passed"].apply(lambda s: (s == "PASS").mean()).reset_index(name="pass_rate")
        fig = px.bar(rate.sort_values("pass_rate", ascending=False), x="root", y="pass_rate", title="Root별 PASS율")
        st.plotly_chart(fig, width="stretch")
else:
    st.caption("Root별 PASS율: root 매핑 정보가 없어 생략됨 (CSV fallback 모드)")

fail_df = filtered[filtered["passed"] != "PASS"]
if "fail_reason" in fail_df.columns and fail_df["fail_reason"].notna().any():
    reason_counts = fail_df["fail_reason"].value_counts().reset_index()
    reason_counts.columns = ["fail_reason", "count"]
    fig = px.bar(reason_counts, x="fail_reason", y="count", title="fail_reason 분포 (선택된 배치 기준)")
    st.plotly_chart(fig, width="stretch")

year_cols = [c for c in filtered.columns if c.startswith("sharpe_20")]
if year_cols and "brain_alpha_id" in filtered.columns:
    heat_src = filtered.dropna(subset=year_cols, how="all").tail(40)
    if not heat_src.empty:
        heat = heat_src.set_index("brain_alpha_id")[sorted(year_cols)]
        heat = heat.apply(pd.to_numeric, errors="coerce")
        fig = px.imshow(
            heat, aspect="auto", color_continuous_scale="RdYlGn",
            labels=dict(x="year", y="brain_alpha_id", color="sharpe"),
            title="연도별 Sharpe 히트맵 (알파 x 연도, 최근 40건)",
        )
        fig.update_layout(height=max(300, 20 * len(heat)))
        scrollable_plotly(fig, min_width=max(700, 90 * len(year_cols)), height=max(320, 20 * len(heat) + 60))
    else:
        st.caption("연도별 Sharpe 히트맵: 표시할 데이터가 없습니다.")
else:
    st.caption("연도별 Sharpe 히트맵: yearly_stats 데이터가 없어 생략됨.")
