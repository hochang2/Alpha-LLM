"""
브라우저 쿠키 문자열 → brain_cookies.json 변환기
──────────────────────────────────────────────────
사용법:
  1. Chrome에서 worldquantbrain.com 로그인 (얼굴인증 완료)
  2. F12 → Network 탭 → 아무 요청 클릭
  3. Headers → Request Headers → "cookie:" 값 전체 복사
  4. 아래 COOKIE_STRING 안에 붙여넣기
  5. python paste_cookies.py 실행
"""
import json, os, requests

# ★ 여기에 붙여넣기 ★
COOKIE_STRING = """
cookieyes-consent=consentid:eTdwaDlRVUlUTWVKVWwzOThibnNtY293bHU3d1A0aU0,consent:yes,action:yes,necessary:yes,functional:yes,analytics:yes,performance:yes,advertisement:yes,other:yes; _fbp=fb.1.1773748311628.282322503574580697; _ga=GA1.1.177415907544448652b7798459; _ga_FXKNEPLB1N=GS2.1.s1781915150$o38$g1$t1781915198$j12$l0$h0; _gcl_au=1.1.327652086.1781914613.544596324.1783228305.1783228305; t=eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJqdGkiOiJDZVE0MVVzODhwVkdmRjJyQkRWRE5sck5WNjRmTFJUTiIsImV4cCI6MTc4MzI0Mjc1OCwiYW1yIjpbInB3ZCIsImZhY2UiLCJjYXB0Y2hhIl19.-Xcq_qJEtJmXcLkpv5Cusk8ugFDnnn3zrS5eFRpoFRg; _rdt_uuid=1774666527406.afa7f5b6-23e7-4d5c-bded-ae572c94efe3; _ga_9RN6WVT1K1=GS2.1.s1783228300$o218$g1$t1783228496$j58$l0$h0
"""
BASE_URL    = "https://api.worldquantbrain.com"
COOKIE_FILE = os.path.join(os.path.dirname(__file__), "brain_cookies.json")

def parse(s):
    cookies = {}
    for part in s.strip().split(";"):
        part = part.strip()
        if not part:
            continue
        if "=" in part:
            name, _, value = part.partition("=")
            cookies[name.strip()] = value.strip()
    return cookies

cookies = parse(COOKIE_STRING)
if not cookies:
    print("[✗] 쿠키가 비어있습니다. COOKIE_STRING을 확인하세요.")
    exit(1)

print(f"  파싱된 쿠키 {len(cookies)}개: {list(cookies.keys())}")

session = requests.Session()
session.cookies.update(cookies)
r = session.get(f"{BASE_URL}/authentication", timeout=10)

if r.status_code == 200:
    with open(COOKIE_FILE, "w") as f:
        json.dump(cookies, f)
    print(f"[✓] 인증 성공! brain_cookies.json 저장 완료")
    print(f"    이제 python run.py 실행하면 됩니다.")
else:
    print(f"[✗] 인증 실패 ({r.status_code})")
    print(f"    → 브라우저에서 다시 로그인 후 재시도")
    print(f"    응답: {r.text[:200]}")
