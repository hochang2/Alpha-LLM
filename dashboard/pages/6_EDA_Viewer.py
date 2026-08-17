"""EDA Viewer — browse ml/reports/ output grouped by script, with on-demand rerun."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import streamlit as st

from common import ML_DIR, REPORTS_DIR, SCRIPT_INFO, python_executable, run_streaming

st.set_page_config(page_title="EDA Viewer", page_icon="\U0001F9EA", layout="centered")
st.title("EDA Viewer")
st.caption("ml/reports/ 산출물을 스크립트별로 묶어서 보여줍니다. 재실행은 데이터 파일(data/*.parquet)이 필요합니다.")

script_name = st.selectbox(
    "스크립트", options=list(SCRIPT_INFO.keys()),
    format_func=lambda s: f"{s} — {SCRIPT_INFO[s]['desc']}",
)
info = SCRIPT_INFO[script_name]
script_path = ML_DIR / script_name

if "eda_running" not in st.session_state:
    st.session_state["eda_running"] = False

if st.button("재실행", type="primary", disabled=st.session_state["eda_running"]):
    st.session_state["eda_running"] = True
    placeholder = st.empty()
    with st.spinner(f"{script_name} 실행 중..."):
        rc = run_streaming([python_executable(), script_name], cwd=ML_DIR, placeholder=placeholder)
    st.session_state["eda_running"] = False
    if rc == 0:
        st.success("실행 완료")
    else:
        st.error(f"실행 실패 (exit code {rc})")
    st.cache_data.clear()

st.divider()

related = sorted(REPORTS_DIR.glob(f"{info['prefix']}*"), key=lambda p: p.stat().st_mtime, reverse=True)

if not related:
    st.info(f"ml/reports/{info['prefix']}* 산출물이 아직 없습니다.")
else:
    pngs = [p for p in related if p.suffix == ".png"]
    csvs = [p for p in related if p.suffix == ".csv"]
    txts = [p for p in related if p.suffix == ".txt"]

    if pngs:
        st.subheader("차트")
        for p in pngs:
            st.image(str(p), caption=p.name, width="stretch")

    if csvs:
        st.subheader("데이터")
        for p in csvs:
            with st.expander(p.name):
                try:
                    df = pd.read_csv(p)
                    st.dataframe(df, width="stretch", hide_index=True)
                except Exception as e:
                    st.error(f"읽기 실패: {e}")

    if txts:
        st.subheader("요약")
        for p in txts:
            with st.expander(p.name):
                st.text(p.read_text(encoding="utf-8"))
