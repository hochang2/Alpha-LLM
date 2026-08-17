"""
qa_sample.py — Manual QA support (task section 13): pull a random sample of
generated field search documents into a review-friendly Markdown file. We are
NOT authoring all ~2,646 documents by hand — this is for spot-checking ~30-50
of them, optionally filtered to one category.

Usage:
    python qa_sample.py --n 40
    python qa_sample.py --n 20 --category Analyst
    python qa_sample.py --n 10 --flagged-only     # only validation_warning=True rows
"""
import argparse
from pathlib import Path
import pandas as pd

_DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "processed"
DOCS_PARQUET = _DATA_DIR / "field_search_docs.parquet"
QA_OUT = Path(__file__).resolve().parent.parent.parent / "data" / "metadata" / "field_search_qa_sample.md"


def _fmt_list(v):
    if v is None:
        return "(none)"
    v = list(v)
    return "; ".join(str(x) for x in v) if v else "(none)"


def render_qa_markdown(df: pd.DataFrame) -> str:
    lines = [f"# Field Search Document QA Sample ({len(df)} fields)\n"]
    for _, r in df.iterrows():
        flag = " ⚠️ validation_warning" if r.get("validation_warning") else ""
        lines.append(f"## {r['field_id']}{flag}\n")
        lines.append(f"- **Category / Dataset:** {r.get('source_category')} / {r.get('source_dataset')}")
        lines.append(f"- **Type:** {r.get('source_type')}")
        lines.append(f"- **Original description:** {r.get('source_description')}")
        lines.append(f"- **LLM summary:** {r.get('enrichment_llm_summary')}")
        lines.append(f"- **Economic concepts:** {_fmt_list(r.get('enrichment_economic_concepts'))}")
        lines.append(f"- **Entities:** {_fmt_list(r.get('enrichment_entities'))}")
        lines.append(f"- **Measurements:** {_fmt_list(r.get('enrichment_measurements'))}")
        lines.append(f"- **Directions:** {_fmt_list(r.get('enrichment_directions'))}")
        lines.append(f"- **Time properties:** {_fmt_list(r.get('enrichment_time_properties'))}")
        lines.append(f"- **Search aliases:** {_fmt_list(r.get('enrichment_search_aliases'))}")
        lines.append("")
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--n", type=int, default=40)
    p.add_argument("--category", type=str, help="filter to one source_category before sampling")
    p.add_argument("--flagged-only", action="store_true", help="only rows with validation_warning=True")
    p.add_argument("--seed", type=int, default=None, help="random seed (omit for a fresh sample each run)")
    p.add_argument("--out", type=str, default=str(QA_OUT))
    args = p.parse_args()

    if not DOCS_PARQUET.exists():
        print(f"[!] {DOCS_PARQUET} does not exist yet - run generate.py first.")
        return

    df = pd.read_parquet(DOCS_PARQUET)
    if args.category:
        df = df[df["source_category"].str.lower() == args.category.lower()]
    if args.flagged_only:
        df = df[df["validation_warning"] == True]  # noqa: E712

    if df.empty:
        print("[!] no rows match the given filters.")
        return

    sample = df.sample(n=min(args.n, len(df)), random_state=args.seed)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_qa_markdown(sample), encoding="utf-8")
    print(f"Wrote {len(sample)} sample(s) (of {len(df)} matching) -> {out_path}")


if __name__ == "__main__":
    main()
