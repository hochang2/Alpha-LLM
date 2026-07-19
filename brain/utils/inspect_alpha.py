"""
inspect_alpha.py — Pretty-print every endpoint available for a given alpha_id.

Usage:
    python brain/utils/inspect_alpha.py Xg8Q5aza
"""
import sys
import json
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import EMAIL, PASSWORD
from api import BrainAPI

ENDPOINTS = [
    ("alpha",            "/alphas/{id}"),
    ("yearly-stats",     "/alphas/{id}/recordsets/yearly-stats"),
    ("os-yearly-stats",  "/alphas/{id}/recordsets/os-yearly-stats"),
    ("pnl",              "/alphas/{id}/recordsets/pnl"),
    ("check",            "/alphas/{id}/check"),
]


def inspect(alpha_id):
    api = BrainAPI(EMAIL, PASSWORD)
    if not api.login():
        return

    print(f"\n{'='*60}")
    print(f"  Alpha ID: {alpha_id}")
    print(f"{'='*60}\n")

    for label, path in ENDPOINTS:
        url = f"https://api.worldquantbrain.com{path.format(id=alpha_id)}"
        print(f"\n--- [{label}] {url} ---")
        try:
            r = api.session.get(url, timeout=30)
            print(f"  Status: {r.status_code}")
            if r.text:
                data = r.json()
                print(json.dumps(data, indent=2, ensure_ascii=False)[:3000])
                if len(r.text) > 3000:
                    print(f"  ... (truncated, total {len(r.text)} chars)")
            else:
                print("  (empty response)")
        except Exception as e:
            print(f"  Error: {e}")


if __name__ == "__main__":
    aid = sys.argv[1] if len(sys.argv) > 1 else "Xg8Q5aza"
    inspect(aid)
