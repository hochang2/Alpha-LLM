"""Visualization Code Viewer — browse ml/*.py plotting scripts and their latest output."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from common import ML_DIR, REPORTS_DIR, SCRIPT_INFO

st.set_page_config(page_title="Visualization Code Viewer", page_icon="\U0001F4C8", layout="centered")
st.title("Visualization Code Viewer")

script_name = st.selectbox(
    "스크립트", options=list(SCRIPT_INFO.keys()),
    format_func=lambda s: f"{s} — {SCRIPT_INFO[s]['desc']}",
)

script_path = ML_DIR / script_name
info = SCRIPT_INFO[script_name]

st.caption(info["desc"])

if script_path.exists():
    st.code(script_path.read_text(encoding="utf-8"), language="python", line_numbers=True)
else:
    st.error(f"{script_path} 를 찾을 수 없습니다.")

st.divider()
st.subheader("최근 생성된 결과물")

pngs = sorted(REPORTS_DIR.glob(f"{info['prefix']}*.png"), key=lambda p: p.stat().st_mtime, reverse=True)
if pngs:
    for p in pngs:
        st.image(str(p), caption=p.name, width="stretch")
else:
    st.info(f"ml/reports/{info['prefix']}*.png 가 아직 없습니다. EDA Viewer 페이지에서 스크립트를 먼저 실행하세요.")
