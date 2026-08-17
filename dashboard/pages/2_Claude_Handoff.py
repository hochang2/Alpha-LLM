"""Claude Handoff — assemble a handoff prompt for a separately open Claude Code session.

This page only assembles a markdown prompt. It never calls the Anthropic API and
never triggers Brain simulations or file edits itself — the assembled prompt is
meant to be pasted into an already-open Claude Code session, which does the
actual analysis / alpha generation / file editing. Brain simulation slots are a
finite shared resource, so a human always stays in the loop.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from common import (
    DOCS_DIR, PROJECT_ROOT, load_results_full, load_roots, load_submitted,
    not_submitted_pass_alphas, timestamp_slug,
)

st.set_page_config(page_title="Claude Handoff", page_icon="\U0001F4CB", layout="centered")
st.title("Claude Handoff")
st.caption("Results Dashboard에서 선택한 결과 + 참고자료 + 자유 텍스트를 하나의 프롬프트로 조립합니다.")

df, source = load_results_full()
submitted_df = load_submitted()
roots_df = load_roots()

# ── 1. Selected results ─────────────────────────────────────────────────

st.subheader("1. 선택된 결과")

handoff_rows = st.session_state.get("handoff_rows", [])
if handoff_rows:
    st.caption(f"Results Dashboard에서 {len(handoff_rows)}개 행이 선택되어 있습니다.")
    st.dataframe(handoff_rows, width="stretch", hide_index=True)
    if st.button("선택 해제"):
        st.session_state["handoff_rows"] = []
        st.rerun()
else:
    st.info("Results Dashboard 테이블에서 행을 선택하면 여기 표시됩니다. 아래에서 직접 골라도 됩니다.")
    if not df.empty:
        table_cols = [c for c in ["brain_alpha_id", "sharpe", "fitness", "turnover_pct", "passed",
                                   "fail_reason", "root"] if c in df.columns]
        fallback_view = df[table_cols].sort_values(
            by="sharpe" if "sharpe" in table_cols else table_cols[0], ascending=False
        ).head(50).reset_index(drop=True)
        sel = st.dataframe(
            fallback_view, width="stretch", hide_index=True,
            on_select="rerun", selection_mode="multi-row", key="handoff_fallback_table",
        )
        rows = sel.selection.rows if sel and sel.selection else []
        if rows:
            handoff_rows = fallback_view.iloc[rows].to_dict("records")
            st.session_state["handoff_rows"] = handoff_rows

# ── 2. Reference checklist ──────────────────────────────────────────────

st.subheader("2. 참고자료")

root_names = sorted(roots_df["name"].tolist()) if not roots_df.empty else []
selected_root = st.selectbox("관련 Root (lineage JSON 포함용)", options=["(선택 안 함)"] + root_names)

lineage_path = None
if selected_root != "(선택 안 함)":
    candidate = DOCS_DIR / f"lineage_{selected_root.upper()}.json"
    if candidate.exists():
        lineage_path = candidate
    else:
        st.caption(
            f"docs/lineage_{selected_root.upper()}.json 없음 — "
            f"먼저 `python brain/utils/lineage.py --root {selected_root.upper()} --save` 실행 필요"
        )

other_pdfs = sorted(p for p in DOCS_DIR.glob("*.pdf") if p.name != "IQC_sample_expressions.pdf")

checks = {}
checks["docs/brain_operators.csv"] = st.checkbox("docs/brain_operators.csv", value=True)
checks["docs/brain_datafields.csv"] = st.checkbox("docs/brain_datafields.csv", value=True)
checks["docs/IQC_sample_expressions.pdf"] = st.checkbox("docs/IQC_sample_expressions.pdf", value=True)
checks["brain/logs/batches.md"] = st.checkbox("brain/logs/batches.md", value=True)

if lineage_path:
    key = f"docs/{lineage_path.name}"
    checks[key] = st.checkbox(key, value=True)

if other_pdfs:
    st.caption("기타 논문 (docs/*.pdf)")
    for p in other_pdfs:
        key = f"docs/{p.name}"
        checks[key] = st.checkbox(key, value=False)

selected_refs = [path for path, checked in checks.items() if checked]

# ── 3. Free text ─────────────────────────────────────────────────────────

st.subheader("3. 요구사항")
free_text = st.text_area(
    "자유 텍스트 (예: '이 논문 참고해줘', '이번엔 turnover 낮은 쪽으로')",
    height=120,
)

# ── 4. Generate ──────────────────────────────────────────────────────────

st.subheader("4. 프롬프트 생성")

if st.button("Generate Prompt", type="primary"):
    unverified = not_submitted_pass_alphas(df)

    lines = []
    lines.append(f"# Claude Handoff — {timestamp_slug()}")
    lines.append("")
    lines.append(
        "> 이 프롬프트는 dashboard 앱이 조립만 한 것입니다. 실제 분석/알파 생성/파일 수정은 "
        "이 텍스트를 별도로 열려 있는 Claude Code 세션에 붙여넣어 진행하세요. "
        "이 앱은 Anthropic API를 호출하지 않으며, Brain 시뮬레이션 슬롯은 유한한 공용 자원이므로 "
        "실행은 항상 사람이 직접 확인 후 진행합니다."
    )
    lines.append("")

    lines.append("## 선택된 결과")
    if handoff_rows:
        for r in handoff_rows:
            lines.append(
                f"- `{r.get('brain_alpha_id', 'N/A')}` "
                f"sharpe={r.get('sharpe')} fitness={r.get('fitness')} "
                f"turnover={r.get('turnover_pct')}% passed={r.get('passed')} "
                f"fail_reason={r.get('fail_reason')} root={r.get('root')}"
            )
    else:
        lines.append("- (선택된 결과 없음)")
    lines.append("")

    lines.append("## 알림")
    lines.append(f"- 제출 완료된 알파: {len(submitted_df)}개")
    lines.append(f"- PASS인데 submitted 미등록 (self_corr 미검증 추정): {len(unverified)}개")
    if len(unverified):
        for _, r in unverified.head(20).iterrows():
            lines.append(f"  - `{r.get('brain_alpha_id')}` sharpe={r.get('sharpe')} root={r.get('root')}")
    lines.append("")

    lines.append("## 참고자료")
    if selected_refs:
        for ref in selected_refs:
            lines.append(f"- {ref}")
    else:
        lines.append("- (선택된 참고자료 없음)")
    lines.append("")

    lines.append("## 요구사항")
    lines.append(free_text.strip() if free_text.strip() else "(입력 없음)")
    lines.append("")

    prompt_md = "\n".join(lines)

    out_path = DOCS_DIR / f"claude_handoff_{timestamp_slug()}.md"
    out_path.write_text(prompt_md, encoding="utf-8")

    st.success(f"저장됨: {out_path.relative_to(PROJECT_ROOT)}")
    st.code(prompt_md, language="markdown")
