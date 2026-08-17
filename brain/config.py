import os
from pathlib import Path
from dotenv import load_dotenv

_BRAIN_DIR = Path(__file__).resolve().parent   # always absolute, regardless of how script is invoked

load_dotenv(_BRAIN_DIR / ".env")

EMAIL    = os.getenv("EMAIL")
PASSWORD = os.getenv("PASSWORD")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

BASE_URL = "https://api.worldquantbrain.com"

DEFAULT_SETTINGS = {
    "instrumentType": "EQUITY",
    "region":         "USA",
    "universe":       "TOP3000",
    "delay":          1,
    "decay":          0,
    "neutralization": "SUBINDUSTRY",
    "truncation":     0.08,
    "unitHandling":   "VERIFY",
    "nanHandling":    "OFF",
    "language":       "FASTEXPR",
    "visualization":  False,
    "pasteurization": "ON",
}

RESULT_FILE = str(_BRAIN_DIR.parent / "docs" / "alpha_results.csv")
SIM_TIMEOUT     = 3600   # max wait per simulation (seconds)
SIM_INTERVAL    = 10     # polling interval (seconds)
SUBMIT_DELAY    = 3      # delay between submissions (rate limit)
REQUEST_TIMEOUT = 120    # single HTTP request timeout (seconds)
REQUEST_RETRIES = 5      # retries on connection error
