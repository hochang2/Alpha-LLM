"""DB Explorer — browse tables and run limited, read-only SELECT queries.

Reuses brain/db.py's Supabase client (no new connection/auth). All writes are
blocked. Because the underlying client is PostgREST (not a raw SQL connection),
free-text queries here are translated from a small SELECT subset into PostgREST
calls — no JOIN, OR, subqueries, or aggregate functions. Use the table browser
above it for anything beyond simple single-table filters.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import streamlit as st

from common import SUPABASE_ENABLED, _get_client

st.set_page_config(page_title="DB Explorer", page_icon="\U0001F50D", layout="centered")
st.title("DB Explorer")

if not SUPABASE_ENABLED:
    st.warning("Supabase가 설정되어 있지 않습니다 (brain/.env 확인).")
    st.stop()

TABLES = ["alphas", "experiments", "worldquant_results", "yearly_stats",
          "alpha_roots", "analyses", "submitted", "roots"]

st.subheader("테이블 브라우저")

col1, col2 = st.columns([2, 1])
with col1:
    table = st.selectbox("테이블", options=TABLES)
with col2:
    limit = st.number_input("최대 행 수", min_value=10, max_value=5000, value=500, step=10)

if st.button("조회", key="browse"):
    sb = _get_client()
    resp = sb.table(table).select("*").limit(int(limit)).execute()
    browse_df = pd.DataFrame(resp.data)
    st.session_state["db_explorer_browse_df"] = browse_df

browse_df = st.session_state.get("db_explorer_browse_df")
if browse_df is not None:
    st.dataframe(browse_df, width="stretch", hide_index=True)
    st.download_button(
        "CSV 다운로드", browse_df.to_csv(index=False).encode("utf-8"),
        file_name=f"{table}.csv", mime="text/csv", key="browse_download",
    )

st.divider()

st.subheader("SELECT 쿼리")
st.caption(
    "지원 문법: `SELECT col1,col2|* FROM table [WHERE col op val [AND ...]] "
    "[ORDER BY col [ASC|DESC]] [LIMIT n]`. 연산자: = != > >= < <=. AND만 지원 "
    "(OR/JOIN/서브쿼리/집계함수 미지원). INSERT/UPDATE/DELETE/DDL은 차단됩니다."
)

query = st.text_area(
    "쿼리 입력", height=100,
    placeholder="SELECT brain_alpha_id,sharpe,fitness FROM worldquant_results WHERE passed=PASS ORDER BY sharpe DESC LIMIT 50",
)

FORBIDDEN_RE = re.compile(r"\b(insert|update|delete|drop|alter|create|truncate|grant|revoke|exec|execute|call)\b", re.I)
OP_MAP = {"!=": "neq", ">=": "gte", "<=": "lte", "=": "eq", ">": "gt", "<": "lt"}


def validate_select(q: str) -> str | None:
    q2 = q.strip()
    if not q2:
        return "쿼리를 입력하세요."
    if q2.endswith(";"):
        q2 = q2[:-1].strip()
    if ";" in q2:
        return "여러 statement는 허용되지 않습니다 (세미콜론 금지)."
    if "--" in q2 or "/*" in q2:
        return "주석 구문은 허용되지 않습니다."
    if not re.match(r"(?is)^select\b", q2):
        return "SELECT 문만 허용됩니다."
    if FORBIDDEN_RE.search(q2):
        return "쓰기/DDL 키워드는 허용되지 않습니다."
    return None


def parse_and_run(q: str):
    q2 = q.strip().rstrip(";").strip()
    m = re.match(
        r"(?is)^select\s+(?P<cols>.+?)\s+from\s+(?P<table>[a-zA-Z_][a-zA-Z0-9_]*)"
        r"(?:\s+where\s+(?P<where>.+?))?"
        r"(?:\s+order\s+by\s+(?P<order>[a-zA-Z_][a-zA-Z0-9_]*)(?:\s+(?P<orderdir>asc|desc))?)?"
        r"(?:\s+limit\s+(?P<limit>\d+))?\s*$",
        q2,
    )
    if not m:
        raise ValueError("지원되지 않는 문법입니다. SELECT cols FROM table [WHERE ...] [ORDER BY ...] [LIMIT n] 형태만 지원됩니다.")

    tbl = m.group("table")
    if tbl not in TABLES:
        raise ValueError(f"알 수 없는 테이블: {tbl} (허용: {', '.join(TABLES)})")

    cols = m.group("cols").strip()
    if cols != "*":
        col_list = [c.strip() for c in cols.split(",")]
        if not all(re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", c) for c in col_list):
            raise ValueError("컬럼명이 올바르지 않습니다.")

    sb = _get_client()
    qb = sb.table(tbl).select(cols)

    where = m.group("where")
    if where:
        conditions = re.split(r"(?i)\s+and\s+", where)
        for cond in conditions:
            cm = re.match(r"^\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*(!=|>=|<=|=|>|<)\s*(.+?)\s*$", cond)
            if not cm:
                raise ValueError(f"WHERE 조건을 해석할 수 없습니다: {cond}")
            col, op, val = cm.groups()
            val = val.strip()
            if (val.startswith("'") and val.endswith("'")) or (val.startswith('"') and val.endswith('"')):
                val = val[1:-1]
            else:
                try:
                    val = int(val)
                except ValueError:
                    try:
                        val = float(val)
                    except ValueError:
                        pass  # bare word e.g. PASS/FAIL, keep as string
            qb = getattr(qb, OP_MAP[op])(col, val)

    order_col = m.group("order")
    if order_col:
        qb = qb.order(order_col, desc=(m.group("orderdir") or "").lower() == "desc")

    q_limit = int(m.group("limit")) if m.group("limit") else 500
    qb = qb.limit(q_limit)

    resp = qb.execute()
    return pd.DataFrame(resp.data)


if st.button("실행", type="primary", key="run_query"):
    err = validate_select(query)
    if err:
        st.error(err)
    else:
        try:
            result_df = parse_and_run(query)
            st.session_state["db_explorer_query_df"] = result_df
        except Exception as e:
            st.error(f"쿼리 오류: {e}")

query_df = st.session_state.get("db_explorer_query_df")
if query_df is not None:
    st.caption(f"{len(query_df)}행 반환")
    st.dataframe(query_df, width="stretch", hide_index=True)
    st.download_button(
        "CSV 다운로드", query_df.to_csv(index=False).encode("utf-8"),
        file_name="query_result.csv", mime="text/csv", key="query_download",
    )
