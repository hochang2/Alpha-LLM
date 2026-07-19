"""
save_analysis.py — Save Claude's batch analysis to Supabase.

After analyzing batch results in conversation, paste the JSON here and run.

Usage:
    python brain/save_analysis.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from db import insert_analysis, SUPABASE_ENABLED

# ── 분석 결과를 여기에 붙여넣기 ──────────────────────────────────────────
# brain_alpha_id: Brain 알파 ID (alpha_results.csv 참조)
# analysis: Claude가 출력한 구조화 분석 JSON

BATCH_ANALYSES = [

    # 예시 — 실제 분석 후 채워넣기
    # {
    #     "brain_alpha_id": "Xg8Q5aza",
    #     "analysis": {
    #         "observations": [
    #             "Sharpe IS=1.85, Fitness=0.93 — FAIL LOW_FITNESS (limit=1.0)",
    #             "Turnover 54% penalizes fitness score",
    #             "2022 Sharpe=0.67: rate-hike regime sensitivity",
    #         ],
    #         "inferences": [
    #             "Small fitness gap (0.07) — decay tuning likely sufficient",
    #             "Signal is regime-sensitive but core direction is sound",
    #         ],
    #         "failure_types": ["LOW_FITNESS"],
    #         "recommended_actions": [
    #             "Try decay=15, 20, 25 to reduce turnover",
    #             "Try neutralization=MARKET for broader cross-section",
    #         ],
    #         "confidence": 0.78,
    #     }
    # },

]

# ── 실행 ──────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if not SUPABASE_ENABLED:
        print("[!] SUPABASE_URL / SUPABASE_KEY not set in brain/.env")
        sys.exit(1)

    if not BATCH_ANALYSES:
        print("BATCH_ANALYSES is empty — fill in the analysis results above.")
        sys.exit(0)

    ok = 0
    for entry in BATCH_ANALYSES:
        aid      = entry["brain_alpha_id"]
        analysis = entry["analysis"]
        try:
            row_id = insert_analysis(aid, analysis)
            print(f"  [ok] {aid} -> analyses.id={str(row_id)[:8]}...")
            ok += 1
        except Exception as e:
            print(f"  [!] {aid} error: {e}")

    print(f"\nDone - saved {ok}/{len(BATCH_ANALYSES)} analyses")
