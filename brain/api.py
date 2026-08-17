import re
import requests
import time
import json
import os
from config import BASE_URL, DEFAULT_SETTINGS, SIM_TIMEOUT, SIM_INTERVAL, REQUEST_TIMEOUT, REQUEST_RETRIES
from config import EMAIL as _DEFAULT_EMAIL

# Legacy default filename — kept exactly as-is for the account in brain/.env
# (config.EMAIL) so existing saved cookies / save_cookie.py / paste_cookies.py
# keep working unchanged. Any *other* account (e.g. a teammate's login passed
# explicitly to BrainAPI(email, password) for parallel baseline collection)
# gets its own file, since sharing one cookie file across different accounts
# means whichever process logs in last silently overwrites the other's session
# — not an error, just quietly wrong results / wrong account being used.
COOKIE_FILE = os.path.join(os.path.dirname(__file__), "brain_cookies.json")


def _cookie_file_for(email):
    if not email or email == _DEFAULT_EMAIL:
        return COOKIE_FILE
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", email)
    return os.path.join(os.path.dirname(__file__), f"brain_cookies_{safe}.json")


class BrainAPI:
    def __init__(self, email, password):
        self.session     = requests.Session()
        self.email       = email
        self.password    = password
        self.cookie_file = _cookie_file_for(email)

    # ── Cookie management ──────────────────────────────────────────────

    def _load_cookies(self):
        if not os.path.exists(self.cookie_file):
            return False
        try:
            with open(self.cookie_file) as f:
                cookies = json.load(f)
            self.session.cookies.update(cookies)
            r = self.session.get(f"{BASE_URL}/authentication")
            if r.status_code == 200:
                print("[OK] Authenticated via saved cookies")
                return True
            print("  [!] Saved cookies expired — re-login needed")
        except Exception as e:
            print(f"  [!] Cookie load failed: {e}")
        return False

    def _save_cookies(self):
        # Use list to handle duplicate cookie names (e.g. multiple 't' cookies)
        cookies = {c.name: c.value for c in self.session.cookies}
        with open(self.cookie_file, "w") as f:
            json.dump(cookies, f)

    # ── Login: try saved cookies first, then password ──────────────────

    def login(self):
        if self._load_cookies():
            return True

        r = self.session.post(
            f"{BASE_URL}/authentication",
            auth=(self.email, self.password),
        )
        if r.status_code in (200, 201):
            print("[OK] Login successful")
            self._save_cookies()
            return True

        if r.status_code == 401:
            data = {}
            try:
                data = r.json()
            except Exception:
                pass
            if data.get("inquiry"):
                print("  [!] Brain face verification required — follow these steps:")
                print()
                print("  1) Log in at worldquantbrain.com in your browser (complete face auth)")
                print("  2) F12 -> Application -> Cookies -> https://www.worldquantbrain.com")
                print("  3) Save the cookie values to brain_cookies.json")
                print("     or run: python save_cookie.py")
                print()
                return False

        print(f"[FAIL] Login failed: {r.status_code} {r.text}")
        return False

    # ── Auth check ────────────────────────────────────────────────────

    def check_auth(self):
        r = self.session.get(f"{BASE_URL}/authentication")
        if r.status_code == 200:
            print("[OK] Auth confirmed")
            return True
        print(f"[FAIL] Auth check failed: {r.status_code} {r.text}")
        return False

    # ── Auto re-login on 401 ──────────────────────────────────────────

    def _relogin_if_needed(self, r):
        if r.status_code == 401:
            print("  [!] Session expired — re-logging in...")
            return self.login()
        return False

    # ── Submit simulation ─────────────────────────────────────────────

    def submit(self, expr, settings=None, max_retries=10, retry_wait=30):
        cfg = {**DEFAULT_SETTINGS, **(settings or {})}
        payload = {
            "type":     "REGULAR",
            "settings": cfg,
            "regular":  expr,
        }

        for attempt in range(1, max_retries + 1):
            try:
                r = self.session.post(f"{BASE_URL}/simulations", json=payload,
                                      timeout=REQUEST_TIMEOUT)
            except (requests.Timeout, requests.ConnectionError) as e:
                if attempt == max_retries:
                    raise
                print(f"  [!] Connection error — retrying in {retry_wait}s ({attempt}/{max_retries}): {e}")
                time.sleep(retry_wait)
                continue

            if r.status_code == 429:
                print(f"     Concurrency limit — waiting {retry_wait}s ({attempt}/{max_retries})")
                time.sleep(retry_wait)
                continue

            if self._relogin_if_needed(r):
                continue

            if not r.ok:
                print(f"  [!] Error detail: {r.text}")
            r.raise_for_status()

            location = r.headers.get("Location", "")
            if location:
                return location.rstrip("/").split("/")[-1]

            if r.text:
                data   = r.json()
                sim_id = data.get("id") or data.get("simulationId")
                if sim_id:
                    return sim_id

            raise ValueError(f"simulation ID not found. Location: {location}")

        raise RuntimeError(f"Max retries ({max_retries}) exceeded")

    # ── Fetch simulation status ────────────────────────────────────────

    def fetch(self, sim_id):
        for attempt in range(1, REQUEST_RETRIES + 1):
            try:
                r = self.session.get(
                    f"{BASE_URL}/simulations/{sim_id}",
                    timeout=REQUEST_TIMEOUT,
                )
                if self._relogin_if_needed(r):
                    time.sleep(3)
                    continue
                r.raise_for_status()
                return r.json()
            except (requests.Timeout, requests.ConnectionError) as e:
                if attempt == REQUEST_RETRIES:
                    raise
                print(f"\r  [!] Connection error ({attempt}/{REQUEST_RETRIES}) retrying... {e}", end="")
                time.sleep(10)

    # ── Wait for completion → (alpha_id, error_msg) ───────────────────

    def wait(self, sim_id, timeout=SIM_TIMEOUT, interval=SIM_INTERVAL):
        deadline = time.time() + timeout

        while time.time() < deadline:
            data = self.fetch(sim_id)
            if data is None:
                time.sleep(interval)
                continue
            keys   = set(data.keys())
            status = data.get("status", "")

            if keys == {"progress"}:
                pct    = int(data["progress"] * 100)
                filled = int(pct / 5)
                bar    = "█" * filled + "░" * (20 - filled)
                print(f"\r     [{bar}] {pct:>3}%", end="", flush=True)
                time.sleep(interval)
                continue

            if status == "COMPLETE":
                alpha_id = data.get("alpha")
                print(f"\r     [{'█' * 20}] 100% -> alpha_id: {alpha_id}")
                return alpha_id, None

            if status in ("ERROR", "FAILED") or "message" in data:
                msg = data.get("message") or data.get("errors") or status
                print(f"\r  [!] Failed: {msg}")
                return None, str(msg)

            time.sleep(interval)

        msg = f"timeout ({timeout}s)"
        print(f"  [!] {msg}")
        return None, msg

    # ── List active simulations ───────────────────────────────────────

    def fetch_active_simulations(self):
        try:
            r = self.session.get(f"{BASE_URL}/simulations", timeout=REQUEST_TIMEOUT)
            if not r.ok or not r.text:
                return []
            data = r.json()
            sims = data if isinstance(data, list) else data.get("simulations", [])
            return [s["id"] for s in sims
                    if s.get("status") in ("STARTED", "PENDING", "RUNNING", None)]
        except Exception:
            return []

    # ── Wait for any lingering simulations before starting new batch ──

    def wait_for_active(self):
        active = self.fetch_active_simulations()
        if not active:
            return
        print(f"  [!] {len(active)} lingering simulation(s) detected — waiting...")
        for sim_id in active:
            self.wait(sim_id)
        print("  [OK] All lingering simulations complete\n")

    # ── Fetch full alpha record ────────────────────────────────────────

    def fetch_alpha(self, alpha_id):
        r = self.session.get(f"{BASE_URL}/alphas/{alpha_id}")
        r.raise_for_status()
        return r.json() if r.text else None

    # ── Fetch recordset (generic) ─────────────────────────────────────

    def _fetch_recordset(self, alpha_id, name):
        r = self.session.get(
            f"{BASE_URL}/alphas/{alpha_id}/recordsets/{name}",
            timeout=REQUEST_TIMEOUT,
        )
        if not r.ok or not r.text:
            return None
        return r.json()

    # ── IS yearly stats ───────────────────────────────────────────────

    def fetch_recordsets(self, alpha_id):
        return self._fetch_recordset(alpha_id, "yearly-stats")

    # ── OS yearly stats ───────────────────────────────────────────────

    def fetch_os_recordsets(self, alpha_id):
        return self._fetch_recordset(alpha_id, "os-yearly-stats")

    # ── PnL time series ───────────────────────────────────────────────

    def fetch_pnl(self, alpha_id):
        r = self.session.get(f"{BASE_URL}/alphas/{alpha_id}/recordsets/pnl")
        if not r.ok or not r.text:
            return None
        return r.json()

    # ── SELF_CORR check (does not submit to portfolio) ────────────────

    def check_submission(self, alpha_id):
        """GET /alphas/{alpha_id}/check — returns SELF_CORR without submitting.

        Returns: {"corr": float|None, "passed": bool, "checks": list}
        """
        r = self.session.get(
            f"{BASE_URL}/alphas/{alpha_id}/check",
            headers={
                "Accept":  "application/json;version=2.0",
                "Origin":  "https://platform.worldquantbrain.com",
                "Referer": "https://platform.worldquantbrain.com/",
            },
            timeout=REQUEST_TIMEOUT,
        )
        if not r.ok:
            print(f"  [!] check failed: {r.status_code} {r.text[:200]}")
            return {"corr": None, "passed": False, "checks": []}

        data   = r.json() if r.text else {}
        checks = data.get("checks", [])

        corr_value = None
        passed     = True

        for check in checks:
            name   = check.get("name", "")
            result = check.get("result", "")
            value  = check.get("value")
            if "CORRELATION" in name.upper():
                corr_value = value
            if result == "FAIL":
                passed = False

        if corr_value is None:
            for key, val in data.items():
                if "corr" in key.lower() and isinstance(val, (int, float)):
                    corr_value = val
                    break

        if corr_value is None:
            print(f"  [!] CORR parse failed — status={r.status_code}, raw={r.text[:500]}")

        return {
            "corr":   round(corr_value, 4) if corr_value is not None else None,
            "passed": passed,
            "checks": checks,
        }
