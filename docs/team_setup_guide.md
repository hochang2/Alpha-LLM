# Team Setup Guide — GitHub + Supabase DB

> 팀원 온보딩 가이드. 초기 세팅 담당자(1명)가 먼저 Phase 1을 완료한 뒤
> 나머지 팀원들은 Phase 4부터 진행.

---

## Phase 1: GitHub (초기 세팅 담당자만)

### 1-1. 레포 생성 및 초기 push

```bash
cd f:/fin
git init
git remote add origin https://github.com/YOUR_ORG/alpha-llm.git
```

### 1-2. .gitignore 생성

```gitignore
# Credentials
brain/.env

# Large data files (share via Drive/OneDrive instead)
data/*.parquet
data/simfin/
data/*.csv

# Generated outputs (each member runs EDA locally)
ml/reports/
docs/reports/

# Python
__pycache__/
*.pyc
.venv/
*.egg-info/

# Temp
*_backup.*
*.log
```

### 1-3. 초기 commit

```bash
git add CLAUDE.md
git add brain/*.py brain/utils/*.py brain/config.py brain/logs/
git add docs/brain_datafields.csv docs/brain_operators.csv
git add docs/IQC_sample_expressions.pdf docs/alpha_results.csv
git add ml/*.py ml/config.py
git commit -m "Initial Alpha-LLM pipeline"
git push -u origin main
```

**절대 commit 하지 않는 것:**
- `brain/.env` (Brain 계정 정보, Supabase 키)
- `data/*.parquet` (파일 크기 수백 MB)

---

## Phase 2: Supabase DB 세팅 (초기 세팅 담당자만)

### 2-1. 프로젝트 생성

1. [supabase.com](https://supabase.com) 접속 → New project
2. 이름: `alpha-llm`, 비밀번호 설정, 리전: Northeast Asia (도쿄 추천)
3. 생성 후 Settings → API 에서 복사:
   - **Project URL**: `https://xxxxxxxxxxxx.supabase.co`
   - **service_role key**: `eyJ...` (팀 내부용, 절대 공개 금지)

### 2-2. 테이블 생성 (SQL Editor에 붙여넣기)

```sql
-- Alpha expressions
CREATE TABLE alphas (
    id               UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    expression       TEXT NOT NULL,
    expression_hash  TEXT UNIQUE,
    family           TEXT,
    generation_method TEXT DEFAULT 'HUMAN',
    created_by       TEXT,
    created_at       TIMESTAMPTZ DEFAULT NOW()
);

-- Simulation configs
CREATE TABLE experiments (
    id             UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    alpha_id       UUID REFERENCES alphas(id),
    region         TEXT DEFAULT 'USA',
    universe       TEXT DEFAULT 'TOP3000',
    delay          INT  DEFAULT 1,
    neutralization TEXT DEFAULT 'SUBINDUSTRY',
    decay          INT  DEFAULT 0,
    truncation     FLOAT DEFAULT 0.08,
    pasteurization TEXT DEFAULT 'ON',
    unit_handling  TEXT DEFAULT 'VERIFY',
    nan_handling   TEXT DEFAULT 'OFF',
    submitted_by   TEXT,
    submitted_at   TIMESTAMPTZ DEFAULT NOW()
);

-- Brain simulation results
CREATE TABLE worldquant_results (
    experiment_id   UUID REFERENCES experiments(id) PRIMARY KEY,
    brain_alpha_id  TEXT,
    sharpe          FLOAT,
    fitness         FLOAT,
    turnover_pct    FLOAT,
    returns_pct     FLOAT,
    drawdown_pct    FLOAT,
    sharpe_os       FLOAT,
    fitness_os      FLOAT,
    passed          TEXT,
    fail_reason     TEXT,
    sharpe_std      FLOAT,
    sharpe_min      FLOAT,
    sharpe_max      FLOAT,
    simulated_at    TIMESTAMPTZ DEFAULT NOW()
);

-- Yearly IS breakdown (one row per alpha per year)
CREATE TABLE yearly_stats (
    experiment_id UUID REFERENCES experiments(id),
    year          INT,
    sharpe        FLOAT,
    fitness       FLOAT,
    turnover_pct  FLOAT,
    returns_pct   FLOAT,
    PRIMARY KEY (experiment_id, year)
);

-- Research roots (team domains)
CREATE TABLE roots (
    id   UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    assigned_member TEXT
);

INSERT INTO roots (name) VALUES
    ('MOMENTUM'), ('REVERSAL'), ('VALUE'), ('QUALITY'),
    ('VOLUME'), ('LIQUIDITY'), ('VOLATILITY'), ('ANALYST_REVISION');

-- Alpha <-> Root mapping
CREATE TABLE alpha_roots (
    alpha_id UUID REFERENCES alphas(id),
    root_id  UUID REFERENCES roots(id),
    PRIMARY KEY (alpha_id, root_id)
);
```

### 2-3. brain/.env에 DB 정보 추가

```
EMAIL=your_brain_email@gmail.com
PASSWORD=your_brain_password
SUPABASE_URL=https://xxxxxxxxxxxx.supabase.co
SUPABASE_KEY=eyJ...service_role_key...
```

**이 파일은 절대 git에 push하지 않음. .gitignore에 포함되어 있음.**

---

## Phase 3: brain/db.py 생성 (초기 세팅 담당자만)

```bash
pip install supabase
```

`brain/db.py` 파일 생성:

```python
# brain/db.py — Supabase insert helpers
import os, hashlib
from supabase import create_client
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

_client = None

def _get_client():
    global _client
    if _client is None:
        url = os.getenv("SUPABASE_URL")
        key = os.getenv("SUPABASE_KEY")
        if not url or not key:
            raise RuntimeError("SUPABASE_URL / SUPABASE_KEY not set in .env")
        _client = create_client(url, key)
    return _client


def insert_result(row: dict, submitted_by: str = "unknown"):
    """Insert one alpha result (CSV row) into Supabase."""
    sb = _get_client()
    expr = str(row.get("expression", ""))
    expr_hash = hashlib.md5(expr.strip().lower().encode()).hexdigest()

    # Upsert alpha
    alpha_resp = sb.table("alphas").upsert({
        "expression":      expr,
        "expression_hash": expr_hash,
        "generation_method": "HUMAN",
    }, on_conflict="expression_hash").execute()
    alpha_id = alpha_resp.data[0]["id"]

    # Insert experiment
    exp_resp = sb.table("experiments").insert({
        "alpha_id":      alpha_id,
        "region":        row.get("region", "USA"),
        "universe":      row.get("universe", "TOP3000"),
        "delay":         row.get("delay", 1),
        "neutralization": row.get("neutralization", "SUBINDUSTRY"),
        "decay":         row.get("decay", 0),
        "truncation":    row.get("truncation", 0.08),
        "submitted_by":  submitted_by,
    }).execute()
    exp_id = exp_resp.data[0]["id"]

    # Insert result
    sb.table("worldquant_results").insert({
        "experiment_id":  exp_id,
        "brain_alpha_id": row.get("brain_alpha_id"),
        "sharpe":         row.get("sharpe"),
        "fitness":        row.get("fitness"),
        "turnover_pct":   row.get("turnover_pct"),
        "returns_pct":    row.get("returns_pct"),
        "drawdown_pct":   row.get("drawdown_pct"),
        "sharpe_os":      row.get("sharpe_os") if str(row.get("sharpe_os")) not in ("N/A", "nan", "") else None,
        "fitness_os":     row.get("fitness_os") if str(row.get("fitness_os")) not in ("N/A", "nan", "") else None,
        "passed":         row.get("passed"),
        "fail_reason":    row.get("fail_reason"),
        "sharpe_std":     row.get("sharpe_std"),
        "sharpe_min":     row.get("sharpe_min"),
        "sharpe_max":     row.get("sharpe_max"),
    }).execute()

    # Insert yearly stats
    year_cols = [c for c in row if c.startswith("sharpe_20")]
    for col in year_cols:
        year = int(col.split("_")[1])
        sb.table("yearly_stats").upsert({
            "experiment_id": exp_id,
            "year":          year,
            "sharpe":        row.get(f"sharpe_{year}"),
            "fitness":       row.get(f"fitness_{year}"),
            "turnover_pct":  row.get(f"turnover_{year}_pct"),
            "returns_pct":   row.get(f"returns_{year}_pct"),
        }, on_conflict="experiment_id,year").execute()

    return exp_id
```

---

## Phase 4: 팀원 온보딩 (모든 팀원)

### 4-1. 레포 클론

```bash
git clone https://github.com/YOUR_ORG/alpha-llm.git
cd alpha-llm
```

### 4-2. Python 환경 설정

```bash
pip install pandas numpy scipy matplotlib seaborn supabase python-dotenv pyarrow requests
```

### 4-3. .env 파일 생성

```bash
# brain/.env 파일 생성 (git에 없으므로 직접 만들어야 함)
# 세팅 담당자에게 SUPABASE_URL, SUPABASE_KEY 받아서 입력
```

```
EMAIL=본인_brain_이메일@gmail.com
PASSWORD=본인_brain_비밀번호
SUPABASE_URL=https://xxxxxxxxxxxx.supabase.co
SUPABASE_KEY=eyJ...팀_공용_service_role_key...
```

### 4-4. 데이터 파일 동기화

parquet 파일은 git에 없음. 팀 공유 폴더(Google Drive / OneDrive)에서 받아서
`f:/fin/data/` 에 배치:

```
data/prices.parquet
data/features_price.parquet
data/features_v8.parquet
data/fundamentals.parquet
```

### 4-5. 동작 확인

```bash
# 파이프라인 확인
cd brain
python run.py   # alphas.py가 비어있으면 아무것도 안 함 (정상)

# EDA 확인
cd ..
python ml/eda_brain_fields.py   # ml/reports/ 에 결과 생성되면 OK
```

---

## Phase 5: 일상 워크플로

### 배치 실행 (각 팀원)

```bash
# 1. 최신 코드 받기
git pull origin main

# 2. alpha 후보 작성
# brain/alphas.py 편집

# 3. 시뮬레이션 실행
cd brain
python run.py
# → docs/alpha_results.csv 에 자동 저장

# 4. 결과 확인
# docs/alpha_results.csv 열어서 결과 확인
# Claude에게 결과 붙여넣고 분석 요청

# 5. 결과 기록 + 코드 push
# brain/logs/batches.md 에 배치 결과 요약 추가
git add docs/alpha_results.csv brain/alphas.py brain/logs/batches.md
git commit -m "Batch NNN: [signal family] - N PASS / N FAIL"
git push origin main
```

### DB 조회 (Supabase 대시보드 or Python)

```python
# 결과 조회 예시
from supabase import create_client
import os
from dotenv import load_dotenv
load_dotenv("brain/.env")

sb = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

# 전체 PASS 알파 조회
result = sb.table("worldquant_results") \
    .select("*, experiments(expression, decay, neutralization)") \
    .eq("passed", "PASS") \
    .order("sharpe", desc=True) \
    .execute()

import pandas as pd
df = pd.DataFrame(result.data)
print(df[["brain_alpha_id", "sharpe", "fitness", "passed"]].head(20))
```

또는 Supabase 대시보드 → Table Editor 에서 직접 조회 가능.

### EDA 재실행

```bash
# Brain field 기회 지도 — 배치 설계 전 실행
python ml/eda_brain_fields.py

# 가격 신호 IC 분석 — 월 1회 or 새 신호 추가 시
python ml/eda.py

# 실현 변동성 신호 분석 — vol 도메인 배치 전
python ml/eda_vol_signals.py   # 약 20-30분 소요

# 기본적 신호 분석 — fundamental 도메인 배치 전
python ml/eda_fundamental_signals.py
```

결과는 `ml/reports/` 에 저장. git에는 포함하지 않음 (각자 로컬 실행).

---

## 데이터 공유 구조

```
Git (코드만):
  brain/*.py, ml/*.py, CLAUDE.md, docs/alpha_results.csv
  docs/brain_datafields.csv, brain/logs/batches.md

공유 드라이브 (데이터 파일):
  data/prices.parquet          (~200MB)
  data/features_price.parquet  (~200MB)
  data/features_v8.parquet     (~100MB)
  data/fundamentals.parquet    (~10MB)

Supabase (공유 DB):
  alphas, experiments, worldquant_results, yearly_stats, roots
  → 팀원 누구나 실시간 조회 가능
```

**알파 결과 공유 흐름:**
```
각자 run.py 실행
  → docs/alpha_results.csv (로컬 CSV)
  → Supabase DB (공유, 실시간)  ← 추후 run.py에 자동 insert 연동
  → git push (배치 후 수동 commit)
```

---

## 자주 쓰는 명령어 요약

| 작업 | 명령어 |
|------|--------|
| 시뮬레이션 실행 | `cd brain && python run.py` |
| Yearly 데이터 보충 | `python brain/utils/backfill.py` |
| 특정 알파 디버그 | `python brain/utils/inspect_alpha.py <alpha_id>` |
| Brain 필드 분석 | `python ml/eda_brain_fields.py` |
| 가격 신호 IC 분석 | `python ml/eda.py` |
| 변동성 신호 분석 | `python ml/eda_vol_signals.py` |
| 기본적 신호 분석 | `python ml/eda_fundamental_signals.py` |
| 최신 코드 받기 | `git pull origin main` |
| 결과 push | `git add docs/alpha_results.csv brain/logs/batches.md && git commit -m "..." && git push` |
