"""
app.py — Research dashboard entry point.

Run with:
    streamlit run dashboard/app.py

Read-only visualization + prompt-assembly tool for the Alpha-LLM pipeline.
No Anthropic API calls, no new DB connections/auth (reuses brain/db.py and
brain/config.py), no automatic Brain simulation triggers.
"""
import streamlit as st

from common import SUPABASE_ENABLED, load_results_full, load_submitted, not_submitted_pass_alphas

st.set_page_config(
    page_title="Alpha Research Dashboard",
    page_icon="\U0001F4CA",
    layout="centered",  # narrow layout — this app is mainly viewed in a ~900-1000px pane
)

st.title("Alpha Research Dashboard")
st.caption("WorldQuant Brain 알파 리서치 파이프라인 — 결과 조회, Claude 핸드오프 프롬프트 조립, 배치 실행, DB/EDA 뷰어")

if not SUPABASE_ENABLED:
    st.warning(
        "Supabase가 설정되어 있지 않습니다 (brain/.env의 SUPABASE_URL / SUPABASE_KEY 확인). "
        "이 경우 결과는 docs/alpha_results.csv에서 읽어옵니다 (root/submitted 정보는 비어있음)."
    )

df, source = load_results_full()
submitted_df = load_submitted()

col1, col2, col3, col4 = st.columns(4)
col1.metric("전체 실험", len(df))
col2.metric("PASS", int((df["passed"] == "PASS").sum()) if not df.empty else 0)
col3.metric("제출 완료", len(submitted_df))
col4.metric("self_corr 미검증 PASS", len(not_submitted_pass_alphas(df)) if not df.empty else 0)

st.caption(f"데이터 소스: {source} — 60초 캐시")

st.divider()
st.markdown(
    """
왼쪽 사이드바에서 페이지를 선택하세요.

- **Results Dashboard** — 배치 결과 테이블, 필터, 차트, 제출/self_corr 알림 배지
- **Claude Handoff** — 결과 선택 → 참고자료 체크 → Claude Code에 붙여넣을 프롬프트 생성
- **Run Batch** — brain/alphas.py 미리보기 + `python run.py` 실행 (스트리밍 로그)
- **DB Explorer** — Supabase 테이블 조회 + 제한된 SELECT 쿼리
- **Visualization Code Viewer** — ml/*.py 플롯 스크립트 소스 + 최근 생성된 png
- **EDA Viewer** — ml/reports/ 산출물 뷰어 + 스크립트 재실행
    """
)
