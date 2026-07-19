"""
Brain 쿠키 자동 저장 (browser-cookie3 사용)
─────────────────────────────────────────────────
사전 조건:
  1) pip install browser-cookie3
  2) Chrome에서 worldquantbrain.com 로그인 완료 (얼굴 인증)
  3) Chrome 완전히 종료 후 실행 (쿠키 DB 잠금 해제)
─────────────────────────────────────────────────
"""
import json, os, requests

COOKIE_FILE = os.path.join(os.path.dirname(__file__), "brain_cookies.json")
BASE_URL    = "https://api.worldquantbrain.com"

try:
    import browser_cookie3
except ImportError:
    print("[✗] browser-cookie3 미설치 — 아래 명령 실행 후 재시도:")
    print("      pip install browser-cookie3")
    exit(1)

print("Chrome 쿠키에서 worldquantbrain.com 쿠키 읽는 중...")
try:
    cj = browser_cookie3.chrome(domain_name=".worldquantbrain.com")
    cookies = {c.name: c.value for c in cj}
except Exception as e:
    print(f"[✗] 쿠키 읽기 실패: {e}")
    print("    Chrome을 완전히 종료한 뒤 다시 실행해보세요.")
    exit(1)

if not cookies:
    print("[✗] worldquantbrain.com 쿠키 없음 — 브라우저에서 먼저 로그인하세요.")
    exit(1)

print(f"  쿠키 {len(cookies)}개 발견: {list(cookies.keys())}")

session = requests.Session()
session.cookies.update(cookies)
r = session.get(f"{BASE_URL}/authentication")

if r.status_code == 200:
    with open(COOKIE_FILE, "w") as f:
        json.dump(cookies, f)
    print(f"[✓] 인증 확인 완료 — {COOKIE_FILE} 저장됨")
    print("    이제 python run.py 실행하면 됩니다.")
else:
    print(f"[✗] 인증 실패 ({r.status_code}) — 브라우저에서 다시 로그인 후 재시도")
