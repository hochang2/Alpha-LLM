from pathlib import Path

ROOT          = Path(__file__).parent        # ml/
DATA_DIR      = ROOT.parent / "data"         # ../data/ (centralized)
REPORTS_DIR   = ROOT / "reports"
CANDIDATES_DIR = ROOT / "genetic" / "candidates"

DATA_DIR.mkdir(exist_ok=True)
REPORTS_DIR.mkdir(exist_ok=True)
CANDIDATES_DIR.mkdir(parents=True, exist_ok=True)

PRICE_FILE   = DATA_DIR / "prices.parquet"
FUND_FILE    = DATA_DIR / "fundamentals.parquet"
# FEATURE_FILE = DATA_DIR / "features_v8.parquet"   # price + fundamental (2021-2024)
FEATURE_FILE = DATA_DIR / "features_price.parquet"  # price-only, 2010-2024
SHAP_FILE    = DATA_DIR / "shap_values.parquet"
SHAP_IMP     = DATA_DIR / "shap_importance.csv"
MODEL_FILE   = DATA_DIR / "model.pkl"

# ── 유니버스 ────────────────────────────────────────────────────────
# S&P 1500 = S&P500 + S&P400 + S&P600 (~1500종목)
# Brain TOP3000과 가장 유사한 proxy
UNIVERSE = "SP1500"   # "SP500" | "SP1500" | "CUSTOM"
CUSTOM_TICKERS: list[str] = []

# ── 기간 ────────────────────────────────────────────────────────────
START_DATE  = "2010-01-01"   # price-only 전환: 2010~2024 15년 (Brain IS 전체 커버)
END_DATE    = "2024-12-31"
TRAIN_END   = "2022-12-31"   # 학습 13년 (2010~2022)
TEST_START  = "2023-01-01"   # OS: 2023~2024 2년

# ── 모델 타겟 ────────────────────────────────────────────────────────
FORWARD_DAYS = 5

# ── SimFin API ───────────────────────────────────────────────────────
SIMFIN_API_KEY = "6e47b266-9f80-4006-9787-f089f5529119"
