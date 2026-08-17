# Alpha-LLM Pipeline 




## 0. 전체 시스템 구조

```
┌────────────────────────────────────────────────────────────────┐
│                       Alpha-LLM Pipeline                       │
│                                                                  │
│  Local Data (prices/fundamentals.parquet, data/processed/*)     │
│      ↓                                                          │
│  EDA / Signal Screening  (ml/eda*.py)                            │
│      ↓                                                          │
│  Lineage + Alpha Map  (lineage.py, alpha_map.py → docs/alpha_map_*.csv) │
│      ↓                                                          │
│  [optional] Field Retrieval Pipeline  (brain/search/, §4-2b)    │
│    hypothesis → retrieve → rerank → diagnose, BEFORE writing alphas │
│      ↓                                                          │
│  Claude → Next Alpha Candidates (HYPOTHESES + ALPHAS)            │
│      ↓                                                          │
│  brain/alphas.py  ←  직접 편집                                   │
│      ↓                                                          │
│  brain/run.py  → WorldQuant Brain 제출                           │
│      ↓                                                          │
│  결과 자동 저장 (로컬 CSV: dedup 체크용 / Supabase: source of truth) │
│      ↓                                                          │
│  Claude 분석 → brain/save_analysis.py → Supabase                 │
│      ↓                                                          │
│  다음 이터레이션                                                  │
└────────────────────────────────────────────────────────────────┘
```

**팀 역할 분담:**

| 팀원 | 담당 Root | 데이터 |
|------|-----------|--------|
| 팀원 1 | MOMENTUM, REVERSAL | prices.parquet |
| 팀원 2 | VALUE, QUALITY | fundamentals.parquet |
| 팀원 3 | VOLUME, LIQUIDITY | prices.parquet (volume) |
| 팀원 4 | VOLATILITY, ANALYST_REVISION | prices.parquet (vol) |

- **결과 분석**: 전체 팀 결과 기반 (공유 DB)
- **알파 생성**: 각자 담당 Root의 계보를 이어서 탐색

---

## 1. 폴더 구조

```
f:/fin/
├── CLAUDE.md                    # Claude Code 지시 파일
├── docs/
│   ├── GUIDE.md                 # ← 이 파일 (전체 가이드)
│   ├── field_retrieval_guide.md # brain/search/ 파이프라인 기술 문서 (영문)
│   ├── field_search_docs_guide.md
│   ├── alpha_results.csv        # 전체 시뮬레이션 이력 (git 제외 — Supabase가 source of truth)
│   ├── brain_datafields.csv     # Brain 데이터 필드 2646개
│   ├── brain_operators.csv      # Brain FastExpr 연산자 82개
│   ├── tag_map.csv              # 태그별 카테고리 우선순위 (search pipeline 힌트)
│   ├── alpha_map_*.csv          # 일일 리서치 다이제스트 (alpha_map.py 자동 생성)
│   ├── IQC_sample_expressions.pdf
│   └── lineage_MOMENTUM.json    # lineage.py 출력 (gitignore)
│
├── brain/                       # 시뮬레이션 & DB
│   ├── alphas.py                # 제출할 알파 목록 (매 배치 편집)
│   ├── knowledge_tags.py        # 가설 태그 통제 어휘 (HYPOTHESES에서 참조)
│   ├── run.py                   # 배치 실행 메인
│   ├── api.py                   # Brain API 래퍼
│   ├── parser.py                # 결과 파서
│   ├── config.py                # 설정값
│   ├── db.py                    # Supabase 커넥터
│   ├── save_analysis.py         # Claude 분석 결과 DB 저장
│   ├── .env                     # 인증정보 (git 제외 — 절대 커밋 금지)
│   ├── requirements.txt
│   ├── search/                  # Hypothesis → Retrieval → Rerank → Diagnosis 파이프라인 (§4-2b)
│   │   ├── hypotheses.py        # CURRENT_HYPOTHESIS (alphas.py와 동일 관례로 매 사이클 덮어씀)
│   │   ├── run_hypothesis.py    # 실행 CLI (py brain/search/run_hypothesis.py)
│   │   └── ...                  # pipeline.py, retrieve.py, rerank.py, diagnosis.py 등
│   ├── baseline/                 # 전체 필드 고정 config 베이스라인 시뮬레이션
│   ├── field_docs/               # 필드 코퍼스 생성 (search pipeline 입력)
│   ├── logs/
│   │   ├── batches.md            # 최신 배치 요약 로그
│   │   └── batches1-27.md, ...   # 과거 배치 아카이브 (파일이 길어지면 구간별로 분리)
│   └── utils/
│       ├── lineage.py           # Root 계보 조회 (→ Claude 입력)
│       ├── alpha_map.py         # 일일 리서치 다이제스트 (docs/alpha_map_*.csv 생성)
│       ├── backfill.py          # 누락 yearly 데이터 재수집
│       ├── inspect_alpha.py     # 특정 알파 디버그
│       └── fix_corr.py          # SELF_CORR 수동 보정
│
├── dashboard/                   # Streamlit 결과/배치/EDA 조회 앱
│
├── ml/                          # 로컬 EDA
│   ├── eda.py                   # 가격 신호 IC/ICIR 분석
│   ├── eda_brain_fields.py      # Brain 데이터 필드 기회 지도
│   ├── eda_vol_signals.py       # 실현 변동성 신호 IC
│   ├── eda_fundamental_signals.py  # 기본적 신호 IC
│   ├── eda_regime_signals.py    # regime별 신호 안정성 분석
│   ├── config.py
│   ├── requirements.txt
│   └── reports/                 # EDA 출력 (git 제외 — 로컬 생성)
│
└── data/                        # 데이터 파일 (git 제외 — Drive 공유)
    ├── prices.parquet           # OHLCV, S&P1500, 2010-2024
    ├── features_price.parquet   # 가격 피처 32개
    ├── features_v8.parquet      # 전체 피처 73개 (2021-2024)
    ├── fundamentals.parquet     # SimFin 분기 데이터
    └── processed/                # field_embeddings.parquet 등 search pipeline 산출물
```

---

## 2. 최초 1회 세팅 (세팅 담당자만)

### 2-1. Supabase DB 테이블 생성

[supabase.com](https://supabase.com) → 프로젝트 → **SQL Editor** → 아래 SQL 전체 실행:

```sql
-- 알파 식 저장
CREATE TABLE IF NOT EXISTS alphas (
    id               UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    expression       TEXT NOT NULL,
    expression_hash  TEXT UNIQUE,
    generation_method TEXT DEFAULT 'HUMAN',
    created_by       TEXT,
    created_at       TIMESTAMPTZ DEFAULT NOW()
);

-- 시뮬레이션 설정
CREATE TABLE IF NOT EXISTS experiments (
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
    submitted_at   TIMESTAMPTZ DEFAULT NOW(),
    status         TEXT DEFAULT 'SUBMITTED'
);

-- Brain 시뮬레이션 결과
CREATE TABLE IF NOT EXISTS worldquant_results (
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

-- 연도별 IS Sharpe
CREATE TABLE IF NOT EXISTS yearly_stats (
    experiment_id UUID REFERENCES experiments(id),
    year          INT,
    sharpe        FLOAT,
    fitness       FLOAT,
    turnover_pct  FLOAT,
    returns_pct   FLOAT,
    PRIMARY KEY (experiment_id, year)
);

-- 연구 Root 정의
CREATE TABLE IF NOT EXISTS roots (
    id              UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    name            TEXT UNIQUE NOT NULL,
    assigned_member TEXT
);

INSERT INTO roots (name) VALUES
    ('MOMENTUM'), ('REVERSAL'), ('VALUE'), ('QUALITY'),
    ('VOLUME'), ('LIQUIDITY'), ('VOLATILITY'), ('ANALYST_REVISION'),
    ('GROWTH'), ('SENTIMENT'), ('OPTIONS')
ON CONFLICT (name) DO NOTHING;

-- 알파 ↔ Root 다대다
CREATE TABLE IF NOT EXISTS alpha_roots (
    alpha_id UUID REFERENCES alphas(id),
    root_id  UUID REFERENCES roots(id),
    PRIMARY KEY (alpha_id, root_id)
);

-- 알파 부모-자식 계보
CREATE TABLE IF NOT EXISTS alpha_relationships (
    id               UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    parent_alpha_id  UUID REFERENCES alphas(id),
    child_alpha_id   UUID REFERENCES alphas(id),
    relationship_type TEXT,
    change_type       TEXT,
    change_description TEXT,
    target_metric     TEXT,
    target_failure    TEXT,
    created_by        TEXT,
    created_at        TIMESTAMPTZ DEFAULT NOW()
);

-- Claude 분석 결과
CREATE TABLE IF NOT EXISTS analyses (
    id                  UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    experiment_id       UUID REFERENCES experiments(id),
    brain_alpha_id      TEXT,
    observations        JSONB,
    inferences          JSONB,
    failure_types       JSONB,
    recommended_actions JSONB,
    confidence          FLOAT,
    analyzed_at         TIMESTAMPTZ DEFAULT NOW()
);

-- RLS 해제 (service_role 키로만 접근하므로 불필요)
ALTER TABLE alphas             DISABLE ROW LEVEL SECURITY;
ALTER TABLE experiments        DISABLE ROW LEVEL SECURITY;
ALTER TABLE worldquant_results DISABLE ROW LEVEL SECURITY;
ALTER TABLE yearly_stats       DISABLE ROW LEVEL SECURITY;
ALTER TABLE roots              DISABLE ROW LEVEL SECURITY;
ALTER TABLE alpha_roots        DISABLE ROW LEVEL SECURITY;
ALTER TABLE alpha_relationships DISABLE ROW LEVEL SECURITY;
ALTER TABLE analyses           DISABLE ROW LEVEL SECURITY;
```

### 2-1b. 가설(Hypothesis) 태깅 테이블 (추가 세팅, 1회)

시뮬레이션 이전에 "왜 이 알파를 시도하는가"를 통제된 태그로 먼저 기록하기 위한 테이블.
`brain/knowledge_tags.py`의 `KNOWLEDGE_TAGS`가 태그의 단일 소스(source of truth)이며,
아래 SQL은 그 값을 DB에 미러링해서 조인 가능하게 만드는 역할만 한다. SQL Editor에서 전체 실행:

```sql
-- 경제적 메커니즘 통제 어휘 (brain/knowledge_tags.py와 동기화)
CREATE TABLE IF NOT EXISTS knowledge_tags (
    tag         TEXT PRIMARY KEY,
    description TEXT NOT NULL
);

-- 시뮬레이션 이전에 기록하는 가설 (analyses의 사후 분석과 대칭)
CREATE TABLE IF NOT EXISTS hypotheses (
    id             UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    key            TEXT UNIQUE NOT NULL,
    batch_label    TEXT,
    observation    TEXT,
    knowledge_text TEXT,
    justification  TEXT,
    specification  TEXT,
    created_by     TEXT,
    created_at     TIMESTAMPTZ DEFAULT NOW()
);

-- 가설 ↔ 태그 다대다
CREATE TABLE IF NOT EXISTS hypothesis_tags (
    hypothesis_id UUID REFERENCES hypotheses(id) ON DELETE CASCADE,
    tag           TEXT REFERENCES knowledge_tags(tag),
    PRIMARY KEY (hypothesis_id, tag)
);

-- 알파 → 가설 연결
ALTER TABLE alphas ADD COLUMN IF NOT EXISTS hypothesis_id UUID REFERENCES hypotheses(id);

ALTER TABLE knowledge_tags  DISABLE ROW LEVEL SECURITY;
ALTER TABLE hypotheses      DISABLE ROW LEVEL SECURITY;
ALTER TABLE hypothesis_tags DISABLE ROW LEVEL SECURITY;
```

테이블 생성 후, 태그 어휘를 DB에 심기 위해 한 번 실행:

```bash
cd f:/fin/brain
python knowledge_tags.py --seed
```

### 2-1c. Hypothesis → Field Retrieval 파이프라인 테이블 (`brain/search/`, 추가 세팅, 1회)

가설 → 검색 쿼리 생성 → 필드 후보 검색 → LLM 재순위 → 진단 → 사용법 가설 생성까지의
단계별 결과를 팀 전체가 공유해서 볼 수 있도록 저장하는 테이블. 로컬 parquet 로그
(`data/processed/field_retrieval_*.parquet`)와 동일한 내용을 미러링한다 — parquet는
개인 머신에서의 감사(auditable) 기록, 여기 Supabase 테이블은 팀 공유용.
`brain/search/db_log.py`가 두 곳 모두에 쓴다. SQL Editor에서 전체 실행:

```sql
-- 파이프라인 1회 실행 단위 (하나의 hypothesis + tags 조합)
CREATE TABLE IF NOT EXISTS search_runs (
    id           UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    hypothesis   TEXT NOT NULL,
    tags         JSONB,
    run_by       TEXT,
    config       JSONB,
    created_at   TIMESTAMPTZ DEFAULT NOW()
);

-- Step 1: 생성된 검색 컨텍스트 (entity/measurement/direction/time_property/queries)
CREATE TABLE IF NOT EXISTS search_queries (
    id             UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    run_id         UUID REFERENCES search_runs(id) ON DELETE CASCADE,
    entity         JSONB,
    measurement    JSONB,
    direction      JSONB,
    time_property  JSONB,
    queries        JSONB,
    created_at     TIMESTAMPTZ DEFAULT NOW()
);

-- Step 3: 후보 필드 + 검색된 근거 (왜 검색됐는지 — semantic/lexical/category_prior)
CREATE TABLE IF NOT EXISTS retrieval_candidates (
    id                    UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    run_id                UUID REFERENCES search_runs(id) ON DELETE CASCADE,
    field_id              TEXT NOT NULL,
    category              TEXT,
    dataset               TEXT,
    field_type            TEXT,
    coverage              FLOAT,
    semantic_best_score   FLOAT,
    lexical_best_score    FLOAT,
    n_query_matches       INT,
    matched_queries       JSONB,
    category_match        BOOLEAN,
    retrieval_sources     JSONB,
    created_at            TIMESTAMPTZ DEFAULT NOW()
);

-- Step 4: LLM 재순위 점수 (mechanism/measurement/direction/data_usability, 0-5 each)
CREATE TABLE IF NOT EXISTS reranking_results (
    id                     UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    run_id                 UUID REFERENCES search_runs(id) ON DELETE CASCADE,
    field_id               TEXT NOT NULL,
    mechanism_relevance    INT,
    measurement_relevance  INT,
    direction_relevance    INT,
    data_usability         INT,
    total_score            INT,
    reasoning              TEXT,
    shortlisted            BOOLEAN,
    created_at             TIMESTAMPTZ DEFAULT NOW()
);

-- Step 5: 필드 진단 (baseline 결과 + 연도별 안정성 + 과거 실험 이력 — 참고용, 필터링 근거 아님)
CREATE TABLE IF NOT EXISTS field_diagnostics (
    id                          UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    run_id                      UUID REFERENCES search_runs(id) ON DELETE CASCADE,
    field_id                    TEXT NOT NULL,
    has_baseline                BOOLEAN,
    baseline_preprocessing_policy TEXT,
    baseline_sharpe             FLOAT,
    baseline_fitness            FLOAT,
    baseline_turnover_pct       FLOAT,
    baseline_passed             TEXT,
    yearly_mean_sharpe          FLOAT,
    yearly_std_sharpe           FLOAT,
    positive_year_ratio         FLOAT,
    sign_consistency            FLOAT,
    n_baseline_years            INT,
    n_experiments                INT,
    n_pass                      INT,
    submitted_best_sharpe       FLOAT,
    submitted_best_fitness      FLOAT,
    rework_flag                 BOOLEAN,
    structural_warnings         JSONB,
    created_at                  TIMESTAMPTZ DEFAULT NOW()
);

-- Step 7: 필드별 사용법 가설 (level/delta/acceleration/rank/... 등 USAGE_FAMILIES)
CREATE TABLE IF NOT EXISTS usage_hypotheses (
    id                  UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    run_id              UUID REFERENCES search_runs(id) ON DELETE CASCADE,
    field_id            TEXT NOT NULL,
    family              TEXT,
    expression_sketch   TEXT,
    rationale           TEXT,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

ALTER TABLE search_runs          DISABLE ROW LEVEL SECURITY;
ALTER TABLE search_queries       DISABLE ROW LEVEL SECURITY;
ALTER TABLE retrieval_candidates DISABLE ROW LEVEL SECURITY;
ALTER TABLE reranking_results    DISABLE ROW LEVEL SECURITY;
ALTER TABLE field_diagnostics    DISABLE ROW LEVEL SECURITY;
ALTER TABLE usage_hypotheses     DISABLE ROW LEVEL SECURITY;
```

이 마이그레이션을 실행하기 전에도 파이프라인은 동작한다 — `brain/search/db_log.py`는
테이블이 없으면 (Supabase insert가 실패하면) 경고만 출력하고 로컬 parquet 로그만 남긴다.
단, 팀 공유를 위해서는 세팅 담당자가 위 SQL을 한 번 실행해야 한다.

### 2-2. Supabase API 키 확인

Supabase → Settings → API:
- **Project URL**: `https://xxxxxxxxxxxx.supabase.co`
- **service_role key** (Secret 탭): `sb_secret_...` 또는 `eyJ...`
  - ⚠️ publishable key가 아닌 **service_role (secret) key** 사용

### 2-3. GitHub 저장소

이미 세팅 완료: `https://github.com/hochang2/Alpha-LLM.git`

---

## 3. 팀원 온보딩 (신규 팀원 설정)

### 3-1. Python 환경 설치

```bash
pip install requests pandas python-dotenv matplotlib seaborn pyarrow supabase
# ML EDA까지 필요하면:
pip install lightgbm shap scikit-learn yfinance simfin tqdm joblib
```

또는:

```bash
pip install -r brain/requirements.txt
pip install -r ml/requirements.txt
```

### 3-2. GitHub 클론 및 계정 연결

```bash
git clone https://github.com/hochang2/Alpha-LLM.git
cd Alpha-LLM
```

클론 직후 본인 GitHub 계정을 등록한다 (커밋이 본인 이름으로 기록됨):

```bash
git config user.name "본인_GitHub_아이디"
git config user.email "GitHub에_등록한_이메일"
```

확인:
```bash
git config user.name   # 출력 확인
git config user.email
```

> `--global` 없이 실행하면 이 레포에서만 적용됨. 다른 프로젝트에 영향 없음.

이미 클론한 경우 최신 코드 받기:

```bash
git pull origin main
```

### 3-3. `.env` 파일 생성

**`brain/.env`** 파일을 직접 만든다 (git에 없음 — 세팅 담당자에게 키 받기):

```
EMAIL=본인_WorldQuant_Brain_이메일
PASSWORD=본인_WorldQuant_Brain_비밀번호
SUPABASE_URL=https://nbsgapkqjarksnjghcmj.supabase.co
SUPABASE_KEY=<팀_공용_service_role_key>
```

> SUPABASE_URL과 SUPABASE_KEY는 팀 내부 채널로 공유. 절대 GitHub에 올리지 않는다.

### 3-4. 데이터 파일 배치

parquet 파일은 git에 없다. 팀 공유 드라이브(Google Drive / OneDrive)에서 받아서 `f:/fin/data/` 에 배치:

```
data/prices.parquet           (~200MB)
data/features_price.parquet
data/features_v8.parquet
data/fundamentals.parquet
```

### 3-5. 동작 확인

```bash
# Brain 연결 확인 (alphas.py가 비어있으면 아무것도 안 함 = 정상)
cd f:/fin/brain
python run.py

# Supabase 연결 확인
python -c "from db import _get_client; sb=_get_client(); print('OK', sb.table('roots').select('name').execute().data[:3])"

# EDA 확인 (ml/reports/ 폴더에 결과 생성되면 OK)
cd f:/fin
python ml/eda_brain_fields.py
```

---

## 4. 일상 워크플로 (배치마다 반복)

### 4-1. 코드 최신화

```bash
git pull origin main
```

### 4-2. 내 Root의 계보 조회

```bash
python brain/utils/lineage.py --root MOMENTUM
```

출력 예시:
```
==================================================
  Root: MOMENTUM  |  Assigned: 팀원1
  Submitted: 5  |  PASS: 2  |  FAIL: 3
  Repeated failures: {'LOW_FITNESS': 2, 'HIGH_TURNOVER': 1}
==================================================

  [PASS                    ] Sharpe= 1.51  Fitness= 1.12  TO=32.1%
    Brain ID: Abc123XY
    Expr: rank(-ts_delta(close,20)/ts_std_dev(close,20))
    ...
```

JSON으로 저장해서 Claude에게 붙여넣기:

```bash
python brain/utils/lineage.py --root MOMENTUM --save
# → docs/lineage_MOMENTUM.json 생성
```

### 4-2b. Field Retrieval 파이프라인 (알파 설계 전 사전 검증) — `brain/search/`

알파 하나를 직접 짜기 전에, "이 가설을 표현하기에 가장 적합한 Brain 필드가 뭔지"를
먼저 검증하는 단계. 알파가 FAIL했을 때 "가설 자체가 틀렸다"와 "필드 선택이
잘못됐다"를 구분하지 못하면 같은 실수를 반복하게 되는데, 이 파이프라인이 그 둘을
분리해준다. 필수 단계는 아니고, 처음 다뤄보는 필드/카테고리로 새 가설을 시작할 때
특히 유용하다.

```
가설 (brain/search/hypotheses.py의 CURRENT_HYPOTHESIS)
  ↓  ── Claude Code가 검색 컨텍스트를 직접 작성 (LLM 호출 없음)
후보 필드 검색 (retrieve.py) — Voyage 임베딩 + BM25 + 카테고리 사전지식
  ↓
재순위화 (rerank.py) — ★ 기본 흐름에서 유일하게 LLM을 호출하는 단계 ★
  ↓
필드 진단 (diagnosis.py) — baseline Sharpe/Fitness, 우리 팀 실험 이력
  (숏리스트가 정해진 *이후*에만 참고 — 사전 필터링에는 절대 안 씀)
  ↓  ── Claude Code가 사용법 가설(레벨/델타/rank 등)을 대화 중 직접 작성
brain/alphas.py 후보 작성 (Claude Code)
  ↓
평소대로 시뮬레이션 (4-5 참고)
```

**API 비용 최소화 설계**: 위 흐름에서 `rerank.py` 단계만 실제로 Anthropic API를
호출한다. 가설 생성, 검색 쿼리 작성, 사용법 가설 작성은 전부 Claude Code가 지금
이 대화창에서 직접 만들어서 파일에 써준다 — 별도의 LLM 호출 스크립트를 새로
만들지 않는다. 자세한 이유는 `docs/field_retrieval_guide.md`의
"Closed research loop" 섹션 참고 (영문, 기술 상세).

**실행 순서:**

1. Claude Code가 `brain/search/hypotheses.py`의 `CURRENT_HYPOTHESIS`를 다음
   가설로 덮어씀 (가설 문장 + `brain/knowledge_tags.py` 태그 + 검색 쿼리까지
   전부 포함). `alphas.py`와 같은 규칙: 누적하지 않고 매번 덮어씀 — 과거 이력은
   Supabase(`search_runs`/`search_queries`)에 남는다.
2. 실행:
   ```bash
   py brain/search/run_hypothesis.py
   ```
   `--run-by`는 `git config user.name`에서 자동으로 가져오므로 인자 없이
   실행하면 된다.
3. 출력된 Shortlist / Diagnostics / Experiment-summary 표를 그대로 복사해서
   Claude에게 붙여넣기.
4. Claude Code가 그 표를 보고 필드별 사용법 가설과 `brain/alphas.py`의
   `HYPOTHESES` + `ALPHAS` 후보를 직접 작성 (여기서 실제 FastExpr 문법도
   함께 검증).
5. 4-5 이후 순서(시뮬레이션 → 결과 공유 → 분석 → DB 저장)는 평소와 동일.
   결과를 다시 Claude에게 공유하면, 다음 가설을 제안하고 1번으로 돌아간다.

**사전 준비 (한 번만, 세팅 담당자가 팀에 공유):**

| 파일 | 만드는 방법 | 비고 |
|------|------------|------|
| `data/processed/field_search_docs.parquet` | `python brain/field_docs/generate.py` | Claude LLM 호출로 필드 설명을 보강 — 유료. 만든 사람이 팀원에게 Drive/OneDrive로 공유 |
| `data/processed/field_embeddings.parquet` | `py brain/search/embeddings.py --build` | Voyage 임베딩 — 유료(`VOYAGE_API_KEY` 필요). 마찬가지로 공유해서 재생성 비용 아끼기 |
| `data/processed/field_baseline*.parquet` | `brain/baseline/run_baseline.py` 등 | 전체 ~2,646개 필드를 고정 설정으로 미리 시뮬레이션한 baseline (진단 단계에서 사용) |

임베딩 캐시가 없어도 파이프라인은 죽지 않고 lexical(BM25) + 카테고리 사전지식만으로
동작한다 (성능은 떨어짐). Supabase 테이블 세팅은 2-1c 참고 — 이미 완료되어 팀
공유 DB에 기록 중이다.

### 4-3. Claude에게 다음 알파 생성 요청

대화창에 `docs/lineage_MOMENTUM.json` 내용 붙여넣고:

```
위 Momentum 계보를 보고 다음 후보 알파 5개 제안해줘.
현재까지 HIGH_TURNOVER가 반복 실패 중이고 decay 조정이 효과 있었어.
brain_datafields.csv의 untested_brain_fields도 참고해서 새 신호도 시도해봐.
```

### 4-4. 알파 편집

`brain/alphas.py` 에 Claude 제안 또는 직접 설계한 알파 입력. 배치마다 `ALPHAS` 위에
`HYPOTHESES` 딕셔너리를 함께 채운다 — 이 배치에서 테스트하는 서로 다른 메커니즘 하나당
entry 하나, `tags`는 반드시 `brain/knowledge_tags.py`에 있는 통제 어휘에서 가져오고
(새 태그가 필요하면 그 파일에 먼저 추가), 각 `ALPHAS` 후보는 `"hypothesis"` 키로
해당 entry를 참조한다. `run.py`가 제출 전에 모든 키/태그를 검증한다 (`hypothesis` 키
자체는 없어도 경고만 뜨고 막히진 않지만, 근거 없는 후보는 나중에 왜 시도했는지 추적이 안 된다):

```python
HYPOTHESES = {
    "b003_momentum_decay_sweep": {
        "tags": ["momentum_continuation"],
        "batch_label": "Batch 003",
        "knowledge": "...",       # lineage/alpha_map에서 확인한 사실
        "observation": "...",     # 이번 배치가 뭘 새로 테스트하는지
        "justification": "...",   # 왜 이 접근이 우선순위 높은지
    },
}

ALPHAS = [
    {
        "expr": "rank(-ts_delta(close, 20) / ts_std_dev(close, 20))",
        "settings": {"decay": 15, "neutralization": "SUBINDUSTRY"},
        "hypothesis": "b003_momentum_decay_sweep",
    },
    {
        "expr": "rank(-ts_corr(close, volume, 20))",
        "settings": {"decay": 10, "neutralization": "INDUSTRY"},
        "hypothesis": "b003_momentum_decay_sweep",
    },
]
```

배치는 항상 **refine**(이미 PASS했거나 유망한 신호의 파라미터/구조 튜닝)과
**explore**(안 써본 필드/메커니즘)를 함께 섞어 구성한다 — `docs/alpha_map_candidates.csv`
(안 써본 고기회 필드), `docs/alpha_map_hypothesis_frontier.csv`(현재 유효한 미소진
가설)를 먼저 확인. 새 가설을 먼저 pipeline으로 필드 검증하고 싶으면 §4-2b 참고.

기존에 테스트한 적 있는 식은 run.py가 자동으로 skip한다 (`docs/alpha_results.csv`
기준 — 로컬 파일, git에는 없음).

### 4-5. 시뮬레이션 실행

```bash
cd f:/fin/brain
python run.py
```

실행 중 출력:
```
[->] (1/3) #3 | rank(-ts_delta(close,20)...)  [decay=15]
     sim_id: sim-xxxx
  running: (1/3)#3:45% | (2/3)#4:20%
     (1/3) #3 done -> alpha_id: AbcXyz12
    Sharpe IS:   1.51 | OS:   N/A | Fitness:  1.12 | Turnover:  32.1% | PASS
    #3 saved (CSV + DB)
```

결과 자동 저장:
- `docs/alpha_results.csv` — 로컬 CSV (git 제외 — Supabase가 source of truth)
- Supabase DB — 공유 실시간 DB, 팀 전체가 보는 진본

### 4-6. 결과 확인

**로컬 CSV:**
```
f:/fin/docs/alpha_results.csv
```
열면 다음 컬럼 확인:
```
id | brain_alpha_id | expression | sharpe | fitness | turnover_pct | passed | fail_reason
   | sharpe_2019 | ... | sharpe_2023 | sharpe_std | sharpe_min | sharpe_max
```

**Supabase 대시보드:**
- [supabase.com](https://supabase.com) → 프로젝트 → Table Editor → `worldquant_results`
- 전체 팀 결과 실시간 확인 가능

**Python 조회:**
```python
# f:/fin 에서 실행
import sys; sys.path.insert(0, 'brain')
from db import _get_client
sb = _get_client()

# PASS 알파만, Sharpe 내림차순
result = sb.table("worldquant_results") \
    .select("brain_alpha_id, sharpe, fitness, turnover_pct, passed, fail_reason") \
    .eq("passed", "PASS") \
    .order("sharpe", desc=True) \
    .execute()

import pandas as pd
print(pd.DataFrame(result.data))
```

### 4-7. 결과 분석 (Claude)

결과를 대화창에 붙여넣고 분석 요청:

```
이번 배치 결과야. 전체 팀 관점에서 패턴 분석해줘.
[alpha_results.csv 내용 붙여넣기]
```

Claude가 다음 형식으로 분석 출력:

```json
{
  "observations": ["Sharpe IS=1.51, FITNESS PASS", "2022 Sharpe=0.67 (rate-hike sensitivity)"],
  "inferences": ["decay=15 효과적으로 TO 감소", "Momentum 신호 regime 의존성 있음"],
  "failure_types": ["LOW_FITNESS", "HIGH_TURNOVER"],
  "recommended_actions": ["window 확장 시도 (5→20)", "volume 결합 복합 알파"],
  "confidence": 0.78
}
```

### 4-8. 분석 결과 DB 저장

`brain/save_analysis.py` 열고 분석 JSON 붙여넣기:

```python
BATCH_ANALYSES = [
    {
        "brain_alpha_id": "AbcXyz12",
        "analysis": {
            "observations": [...],
            "inferences": [...],
            "failure_types": ["LOW_FITNESS"],
            "recommended_actions": [...],
            "confidence": 0.78,
        }
    },
]
```

```bash
python brain/save_analysis.py
```

같은 `brain_alpha_id`를 두 번 저장하면 자동 skip (중복 방지).

### 4-9. 배치 로그 기록

`brain/logs/batches.md` 에 추가:

```markdown
## Batch 002 — 2026-07-20
**Hypothesis:** Momentum decay sweep (15, 20, 25)
**Alphas:** 6 submitted
**Results:** 3 PASS / 3 FAIL
**Failures:** LOW_FITNESS x2, SELF_CORR x1
**Key finding:** decay=15 기준 TO 54%→32%, Fitness 1.12로 통과
**Next:** window 확장 + volume 결합 시도
```

### 4-10. 커밋 & Push

`docs/alpha_results.csv`는 push하지 않는다 — Supabase가 source of truth이고, 이
CSV는 `run.py`가 로컬 dedup 체크용으로만 쓰는 파일이다. git에는 코드(`alphas.py`,
가설 파이프라인을 썼다면 `brain/search/hypotheses.py`)와 배치 로그만 올린다:

```bash
git add brain/alphas.py brain/search/hypotheses.py brain/logs/batches.md
git commit -m "Batch 002: Momentum decay sweep - 3 PASS / 3 FAIL"
git push origin main
```

---

## 5. EDA 스크립트 가이드

결과 파일은 모두 `ml/reports/` 에 저장 (git 제외, 각자 로컬 실행).

| 스크립트 | 목적 | 실행 시점 |
|----------|------|-----------|
| `ml/eda_brain_fields.py` | Brain 데이터 필드 기회 지도 (alphaCount=0 신호 발굴) | 새 알파 패밀리 설계 전 |
| `ml/eda.py` | 가격 신호 IC/ICIR/레짐 분석 | 월 1회 또는 가격 신호 추가 시 |
| `ml/eda_vol_signals.py` | 실현 변동성 신호 IC + 연도별 롤링 IC | Volatility 배치 전 |
| `ml/eda_fundamental_signals.py` | 기본적 신호 IC (Brain 직접 제출 불가, 로컬 연구용) | Value/Quality 배치 전 |

```bash
# 실행 예시 (f:/fin 에서)
python ml/eda_brain_fields.py       # 약 1분
python ml/eda.py                    # 약 5분
python ml/eda_vol_signals.py        # 약 20-30분
python ml/eda_fundamental_signals.py  # 약 10분
```

EDA 결과 활용:
- `ml/reports/brain_fields_opportunity.csv` → alphaCount=0, coverage=1.0 신호 → 새 아이디어
- `ml/reports/vol_signal_summary.csv` → ICIR 상위 신호 → Brain 식 설계
- `ml/reports/ic_by_horizon.csv` → 보유 기간별 IC → delay/decay 설정 기준

---

## 6. 알파 부모-자식 관계 등록

기존 알파를 수정해 새 알파를 만들었다면 관계를 DB에 저장한다:

```python
# 대화에서 직접 실행하거나 스크립트에 추가
import sys; sys.path.insert(0, 'brain')
from db import _get_client

sb = _get_client()
sb.table("alpha_relationships").insert({
    "parent_alpha_id": "UUID-of-parent",    # DB의 alphas.id
    "child_alpha_id":  "UUID-of-child",
    "relationship_type": "DERIVED",
    "change_type":     "DECAY_CHANGE",
    "change_description": "decay 0 → 15 (HIGH_TURNOVER 해결 목적)",
    "target_failure":  "HIGH_TURNOVER",
    "created_by":      "팀원1",
}).execute()
```

`relationship_type` 종류:
```
DERIVED           기존 알파에서 파라미터/연산자 변경
COMBINED          두 알파의 신호 결합
PARAMETER_CHANGED decay/neutralization 등 설정만 변경
FAILURE_FIX       특정 실패 원인 해결을 위한 변형
LLM_MUTATION      Claude가 제안한 변형
```

---

## 7. 결과 저장 위치 요약

| 데이터 | 위치 | 비고 |
|--------|------|------|
| 시뮬레이션 결과 (전체) | `docs/alpha_results.csv` | git 제외 — Supabase가 source of truth, 로컬 dedup 체크용 |
| 배치 요약 로그 | `brain/logs/batches.md` | git에 포함 |
| Supabase DB | [supabase.com](https://supabase.com) → Table Editor | 공유, 실시간, 진본 |
| EDA 그래프/CSV | `ml/reports/*.png`, `*.csv` | git 제외, 로컬만 |
| Lineage JSON (Claude 입력) | `docs/lineage_ROOT.json` | git 제외, 로컬 임시 파일 |
| 연도별 Sharpe | `docs/alpha_results.csv` (sharpe_20XX 컬럼) | 백필 필요 시 backfill.py |

---

## 8. Git 워크플로

```bash
# 최신 코드 받기
git pull origin main

# 변경 후 push (알파 + 로그만 push — 결과 CSV는 push하지 않음)
git add brain/alphas.py
git add brain/logs/batches.md
git commit -m "Batch 003: Reversal window sweep - 2 PASS"
git push origin main

# 코드 변경사항이 있을 때 (새 스크립트, 버그 수정 등)
git add brain/*.py brain/utils/*.py ml/*.py
git commit -m "Add volatility feature to EDA"
git push origin main
```

**절대 push하지 않는 것:**
```
brain/.env            → SUPABASE_KEY, Brain 비밀번호 포함
docs/alpha_results.csv → Supabase가 source of truth, 로컬 dedup 체크용 CSV일 뿐
data/*.parquet        → 수백 MB, Drive 공유
ml/reports/           → 로컬 생성 파일
docs/lineage_*.json   → 임시 Claude 입력 파일
```

---

## 9. 자주 쓰는 명령어

```bash
# --- 시뮬레이션 ---
cd f:/fin/brain
python run.py                              # 배치 실행

# --- Lineage ---
python brain/utils/lineage.py --list-roots              # Root 목록
python brain/utils/lineage.py --root MOMENTUM           # 계보 출력
python brain/utils/lineage.py --root MOMENTUM --save    # JSON 저장

# --- 유틸리티 ---
python brain/utils/backfill.py                          # 누락 yearly 데이터 보충
python brain/utils/inspect_alpha.py <brain_alpha_id>    # 특정 알파 디버그

# --- 분석 저장 ---
python brain/save_analysis.py                           # Claude 분석 → DB 저장

# --- EDA ---
python ml/eda_brain_fields.py
python ml/eda.py
python ml/eda_vol_signals.py
python ml/eda_fundamental_signals.py

# --- Git ---
git pull origin main
git push origin main
git log --oneline
git status
```

---

## 10. Brain 제출 규칙

| 규칙 | 기준 | 조치 |
|------|------|------|
| SELF_CORR | < 0.7 (Brain 자동 체크) | 식 구조 변경, 다른 신호 조합 |
| FITNESS | ≥ 1.0 필요 | Sharpe 높이거나 Turnover 낮추기 |
| HIGH_TURNOVER | > 70% FAIL | `decay` 값 높이기 (10→15→20) |
| IS_LADDER | Fundamental 분기 업데이트 신호 | Brain 직접 제출 불가, 로컬 연구만 |
| 중복 방지 | `alpha_results.csv` 자동 체크 (로컬 파일, git 제외) | run.py가 skip 출력 |

**decay 가이드:**
```
decay=0   : 신호 그대로 (Turnover 높음)
decay=10  : 적절한 스무딩
decay=15  : HIGH_TURNOVER 해결에 효과적 (Batch 001 경험)
decay=20+ : 과도하면 Sharpe 하락 가능
```

---

## 11. 트러블슈팅

**run.py 실행 시 아무것도 안 함:**
→ `brain/alphas.py`의 `ALPHAS` 리스트가 비어있거나 이미 제출한 식

**Supabase INSERT 실패 (403):**
→ `.env`의 `SUPABASE_KEY`가 publishable key인지 확인. **service_role (secret) key** 사용

**yearly data 없음 (sharpe_2019 등 비어있음):**
→ `python brain/utils/backfill.py` 실행

**Brain 로그인 실패:**
→ `.env`의 EMAIL/PASSWORD 확인. Brain 웹사이트에서 직접 로그인해서 계정 상태 확인

**EDA 스크립트 에러 (FileNotFoundError):**
→ `data/prices.parquet` 등 데이터 파일이 없음. Drive에서 받아서 `f:/fin/data/`에 배치

**lineage.py: Root not found:**
→ `python brain/utils/lineage.py --list-roots` 로 사용 가능한 이름 확인
→ Root 이름은 대문자: `MOMENTUM`, `ANALYST_REVISION` 등

---

## 12. Supabase 직접 조회 예시

```python
# f:/fin 에서 실행
import sys, os
sys.path.insert(0, 'brain')
from db import _get_client
import pandas as pd

sb = _get_client()

# 전체 PASS 알파 (Sharpe 내림차순)
df = pd.DataFrame(
    sb.table("worldquant_results")
      .select("brain_alpha_id, sharpe, fitness, turnover_pct, passed, fail_reason")
      .eq("passed", "PASS")
      .order("sharpe", desc=True)
      .execute().data
)
print(df)

# 실패 유형별 카운트
df_fail = pd.DataFrame(
    sb.table("worldquant_results")
      .select("fail_reason")
      .eq("passed", "FAIL")
      .execute().data
)
print(df_fail["fail_reason"].value_counts())

# 내 Root의 알파 목록
root_id = sb.table("roots").select("id").eq("name", "MOMENTUM").execute().data[0]["id"]
alpha_ids = [r["alpha_id"] for r in
             sb.table("alpha_roots").select("alpha_id").eq("root_id", root_id).execute().data]
print(f"Momentum root alphas: {len(alpha_ids)}")
```
