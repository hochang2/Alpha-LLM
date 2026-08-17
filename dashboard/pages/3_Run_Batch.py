"""Run Batch — preview brain/alphas.py (read-only) and run brain/run.py on demand.

This page never writes to alphas.py — it is edited by the Claude Code session,
not by this app. The batch only runs when the operator explicitly clicks the
button; nothing here triggers a simulation automatically.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from common import BRAIN_DIR, python_executable, run_streaming

st.set_page_config(page_title="Run Batch", page_icon="\U0001F3C3", layout="centered")
st.title("Run Batch")

alphas_path = BRAIN_DIR / "alphas.py"

if not alphas_path.exists():
    st.error("brain/alphas.py 를 찾을 수 없습니다.")
    st.stop()

mtime = alphas_path.stat().st_mtime
age_minutes = (time.time() - mtime) / 60

st.subheader("brain/alphas.py 미리보기")
if age_minutes < 120:
    st.success(f"최근 수정됨 ({age_minutes:.0f}분 전)")
else:
    st.caption(f"마지막 수정: {age_minutes / 60:.1f}시간 전")

st.code(alphas_path.read_text(encoding="utf-8"), language="python", line_numbers=True)

st.divider()

st.subheader("배치 실행")
st.caption("`python run.py` 를 brain/ 디렉토리에서 실행합니다. Brain 시뮬레이션 슬롯을 소모하므로 신중히 실행하세요.")

if "batch_running" not in st.session_state:
    st.session_state["batch_running"] = False

run_clicked = st.button("배치 실행", type="primary", disabled=st.session_state["batch_running"])

if run_clicked:
    st.session_state["batch_running"] = True
    placeholder = st.empty()
    with st.spinner("run.py 실행 중..."):
        returncode = run_streaming([python_executable(), "run.py"], cwd=BRAIN_DIR, placeholder=placeholder)
    st.session_state["batch_running"] = False

    if returncode == 0:
        st.success("배치 실행 완료 (exit code 0)")
    else:
        st.error(f"배치 실행 실패 (exit code {returncode})")

    st.cache_data.clear()
    st.page_link("pages/1_Results_Dashboard.py", label="Results Dashboard에서 결과 확인하기", icon="\U0001F4CA")
