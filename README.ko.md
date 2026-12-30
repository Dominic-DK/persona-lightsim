# persona-lightsim (v2)

[English](README.md) | **한국어** | [日本語](README.ja.md) | [中文](README.zh.md)

NVIDIA [Nemotron-Personas](https://huggingface.co/nvidia) 데이터셋 위에서 동작하는 **결정·가설 기반 합성 사용자 조사 하네스**입니다. 각자 다운로드한 네모트론 원본 데이터셋(26컬럼 전체)을 그대로 연결하거나, 63MB 라이트 팩으로 1분 만에 시작해 **할당 설문 시뮬레이션, 1:1 격리 심층 인터뷰(IDI), 4-8인 표적 집단 면접(FGI), 6-게이트 함정 감사, 100% 로컬 SQLite 지식 팩, 오프라인 인터랙티브 리서치 보드**까지 한 번에 실행할 수 있습니다.

웹앱도, 시뮬레이션 서버도, 특정 유료 구독 모델 하드코딩도 없습니다. **Claude Code, Codex, Antigravity** 같은 코딩 에이전트 어디서나 바로 쓸 수 있고, **LM Studio · `llama-server` · Ollama** 같은 로컬 무료 LLM으로도 돌릴 수 있습니다.

## v2에서 달라진 점

v1이 무거운 SNS 시뮬레이션 없이 경량 배치 스크리닝을 가능하게 했다면, v2는 합성 리서치의 4대 함정(유도 질문, 평균 착시, UUID 날조·빈칸 채우기, 모델 수렴)을 기계적으로 차단하는 **4-Mode Research Ladder**로 전면 업그레이드되었습니다.

| 항목 | v1 | v2 |
|---|---|---|
| 출발점 | `brief.md` 던지고 "쓸래/살래?" 판정 | **내려야 할 결정 + 사전 봉인 가설(`falsify_if`) + 비유도 가이드 린트** 먼저 잠금 |
| 표본 추출 | 전체 무작위, 15컬럼 트림 | **할당 층화(`--quota-spec`) + `--full` 26컬럼 무손실** + 실물 `uuid` 고정 |
| 정성 조사 | 설문·스크리닝만 지원 | 신규 **`persona-idi`**(1:1 격리 심층 + 라이브 대화) 및 **`persona-fgi`**(4-8인 과잉동조 차단 토론) |
| 집계 분석 | 전체 평균 중심 | **서브그룹 교차표**(`<35`/`35-54`/`55+`, 성별, 권역, 할당) + 심슨 역설 분기 자동 경보 |
| 품질 검증 | 사후 크리틱 리뷰 중심 | **결정론 6-게이트 감사**(UUID·인용·분포·수렴·설문-정성 괴리·팩트체크) + **오프라인 HTML 보드** |
| 런타임·팩 | `model: opus` 고정 | **`model: inherit`**(구독 중립) + **로컬 LLM 런너**(`LM Studio`/`llama-server`/`Ollama`) + **100% 로컬 SQLite 팩**(8종 질의) |

## 빠른 시작: 네모트론 데이터 준비

네모트론 원본(26컬럼 무손실)은 가족 형태, 주거 형태, 여행·음식·취미·직업·문화 배경과 실물 `uuid`까지 모두 들어 있으므로, **각자 필요한 국가의 NVIDIA 원본을 내려받아 연결하는 방식을 권장**합니다.

### 방법 A — 각자 받은 NVIDIA Nemotron-Personas 원본 연결 (권장 · 26컬럼 풀 기능)

```bash
git clone https://github.com/Dominic-DK/persona-lightsim && cd persona-lightsim

# 1) 허깅페이스에서 필요한 국가의 NVIDIA 공식 데이터셋 다운로드
#    (한국: nvidia/Nemotron-Personas-Korea, 그 외 미국·일본·프랑스·인도·브라질·싱가포르·벨기에·베트남·엘살바도르)
hf download nvidia/Nemotron-Personas-Korea --repo-type dataset --local-dir data/nemotron-personas-korea

#    이미 다른 폴더에 받아두셨다면 환경변수로 부모 디렉토리만 지정하면 됩니다:
#    export NEMOTRON_PERSONAS_BASE=/path/to/your-nemotron-datasets
#    (폴더명 대소문자 구분 없음, 루트 직하 parquet 및 HuggingFace data/ 하위 폴더 모두 자동 인식)

# 2) 라이트 팩 다운로드 없이 pyarrow 가상환경만 구성 (uv 사용 시 생략 가능)
python3 scripts/setup_data.py --venv-only

# 3) 스킬·에이전트 문서를 한국어로 전환 (기본값은 영어)
python3 scripts/set_language.py ko
```

### 방법 B — 63MB 10개국 라이트 팩으로 1분 만에 맛보기

수 GB 원본을 받기 전에 먼저 파이프라인을 체험해 보고 싶다면 기존 라이트 팩으로 바로 시작할 수 있습니다.

```bash
git clone https://github.com/Dominic-DK/persona-lightsim && cd persona-lightsim
python3 scripts/setup_data.py            # 63MB 라이트 팩(10개국 x 1만명, 15컬럼) + pyarrow venv 자동 구성
python3 scripts/set_language.py ko       # 스킬 문서 한국어 전환
```

모든 스크립트는 63MB 라이트 팩과 26컬럼 NVIDIA 원본 모두에서 오류 없이 동작합니다(없는 컬럼은 자동 폴백, 단 심층 IDI/FGI와 주거·가족 조건 필터는 26컬럼 원본 권장).

### 코딩 에이전트(Claude Code / Codex / Antigravity)에 바로 시키기

```
https://github.com/Dominic-DK/persona-lightsim 셋업해줘:
1. git clone https://github.com/Dominic-DK/persona-lightsim && cd persona-lightsim
2. 내가 받아둔 NVIDIA Nemotron-Personas 폴더를 NEMOTRON_PERSONAS_BASE로 연결하고
   `python3 scripts/setup_data.py --venv-only` 실행(없으면 `python3 scripts/setup_data.py`로 63MB 라이트 팩 다운로드)
3. `python3 scripts/set_language.py ko` 실행 후 `python3 -m unittest discover -s tests`로 검증하고 결과를 보여줘.
```

## 5개 스킬 사용법 (Research Ladder)

레포를 **Claude Code, Codex, Antigravity**로 열고 질문의 성격에 맞는 스킬을 부르거나, 넓은 분포에서 좁은 심층 인터뷰까지 순서대로 연결해 실행합니다.

```
Mode 0 (필수 관문)  init-study -> decision.json + hypotheses.json(기각선) + lint-guide
        │
        ├── Mode 1A  persona-research / persona-country-analysis   (다국가 시장 스캔, 현지어 실카운트 + 서브그룹 분기)
        ├── Mode 1B  persona-lightsim                              (할당 설문 + 2-pass 여론 재주입 + 분기 경보)
        ├── Mode 2   persona-idi                                   (1:1 격리 심층 인터뷰 + 실시간 라이브 대화)
        └── Mode 3   persona-fgi                                   (4-8인 표적 집단 면접, 블라인드 사전 입장 + 동조 분리)
        │
        ▼
6-게이트 결정론 감사 -> 100% 로컬 SQLite 지식 팩(8종 질의) -> 오프라인 research_board.html
```

### 1. 결정·가설 기반 통합 리서치 (`persona-research`)

```
../my-app 레포를 읽고 제품 브리프를 감사해줘. 우리가 내려야 할 결정은
"한국 출시 과금을 여행당 9,900원 단건으로 갈지, 월 4,900원 구독으로 갈지"야.
persona-research로 결정·가설(기각선 포함) 잠그고 가이드 린트 통과한 뒤,
한국 할당 표본 60명(--full) 뽑아서 설문 돌리고, 의견 갈리는 6명은 1:1 IDI까지
심화해서 6-게이트 감사랑 research_board.html 만들어줘.
```

### 2. 할당 설문 · 경량 2-pass 시뮬레이션 (`persona-lightsim`)

```
이 브리프로 한국 연령대별(<35, 35-54, 55+) 할당 100명 persona-lightsim 돌려줘.
1차 배치 판정 후 서브그룹 분기 경보 확인하고, 중립 여론 재주입 2차 패스,
세그먼트 카드 증류, 로컬 SQLite 팩 빌드, 6-게이트 감사까지 한 번에 실행해줘.
```

100명 기준 패스당 4회 호출(1회=25명)로 끝나며, 중간에 결정론 집계 스크립트가 연령·성별·권역·할당 교차표와 20%p 이상(또는 점수 0.8 이상) 분기 경보를 자동으로 산출합니다.

### 3. 1:1 격리 심층 인터뷰 · 라이브 대화 (`persona-idi`)

```
persona-idi로 26컬럼 한국 페르소나 6명(이용자 3명 + 실무 담당자 3명) 패킷을 뽑아
양쪽 이해관계자 교차 검증(Two-Sides Triangulation)을 돌려줘.
최근 경험 회상으로 시작해 5-7턴 꼬리 질문하고, 마지막에만 대안 3종을 비교한 뒤
원문 인용 정성 코딩과 6-게이트 감사까지 끝내줘.
```

직접 네모트론 페르소나와 **실시간 대화(라이브 IDI)**를 해보고 싶다면 두 가지 방법이 있습니다.
- **코딩 에이전트 세션에서 바로 대화:** *"idi/packets/IDI-01.md 페르소나로 라이브 IDI 시작하자. persona-respondent 규칙대로 1인칭 구어체로 답하고, 내가 종료하면 녹취 JSON으로 저장해줘."*
- **터미널에서 로컬 무료 LLM(LM Studio / llama-server / Ollama)으로 직접 대화:**
```bash
python3 .claude/skills/persona-lightsim/scripts/interview_harness.py live-idi \
  --packet _workspace/persona-study-demo/idi/packets/IDI-01.json \
  --out _workspace/persona-study-demo/idi/transcripts
```

### 4. 4-8인 표적 집단 면접 (`persona-fgi`)

```
persona-fgi로 26컬럼 표본에서 연령·직업·지역이 다른 6명 패널을 구성해줘.
Round 0 블라인드 사전 입장 먼저 고정하고, 소수의견 보호하면서 3라운드 토론한 뒤,
Round 4 사후 디브리핑에서 진정 논거 변화와 단순 집단 동조를 분리해 6-게이트 감사해줘.
```

### 5. 다국가 시장 스캔 (`persona-country-analysis`)

```
감사 완료된 브리프로 한국·일본·미국 각 1,000명씩 persona-country-analysis 돌려줘.
현지어 키워드 실카운트, 연령·지역 서브그룹 교차, 오탐 정직 보고, 30명 이상 정독,
적대적 크리틱 재검까지 포함해줘.
```

## 로컬 무료 LLM으로 오프라인 실행하기 (추가 API 비용 0)

OpenAI 호환 로컬 서버(**LM Studio**, **`llama-server`**, **Ollama**)가 켜져 있으면 설문·IDI·라이브 IDI·FGI를 터미널에서 바로 돌릴 수 있습니다.

```bash
HARNESS=.claude/skills/persona-lightsim/scripts/interview_harness.py
python3 "$HARNESS" detect-local                                                    # 로컬 서버·모델 자동 탐색
python3 "$HARNESS" run-survey --study-dir <dir> --personas <jsonl> --batch-size 5  # 로컬 배치 설문
python3 "$HARNESS" run-idi    --packet <dir>/idi/packets/IDI-01.json --out <dir>/idi/transcripts --turns 5
python3 "$HARNESS" live-idi   --packet <dir>/idi/packets/IDI-01.json --out <dir>/idi/transcripts
python3 "$HARNESS" run-fgi    --session <dir>/fgi/sessions/FGI-01.json --out <dir>/fgi/transcripts
```

## 결정론 CLI 도구 & 6-게이트 감사 (LLM 호출 0회)

표본 추출, 비유도 가이드 린트, 패킷 생성, 서브그룹 집계, 6-게이트 함정 감사, SQLite 지식 팩 적재, 오프라인 HTML 보드 렌더링은 전부 Python 결정론 스크립트로 재현됩니다.

```bash
SAMPLER=.claude/skills/persona-research/scripts/sample_personas.py
HARNESS=.claude/skills/persona-lightsim/scripts/interview_harness.py
AGG=.claude/skills/persona-lightsim/scripts/aggregate_judgments.py
PACK=.claude/skills/persona-lightsim/scripts/build_opencrab_pack.py

# 1) 연구 작업공간 초기화 및 질문 가이드·가설 린트
python3 "$HARNESS" init-study --study-dir _workspace/demo --study-id demo --decision "출시 과금 모델 선택" --owner "PM"
python3 "$HARNESS" lint-guide --guide _workspace/demo/guide.json --hypotheses _workspace/demo/hypotheses.json

# 2) 할당(Quota) 층화 + 26컬럼 무손실 표본 추출
data/.venv-personas/bin/python "$SAMPLER" --quota-spec _workspace/demo/quota.json --seed 42 --full --out _workspace/demo/personas

# 3) 1:1 IDI 격리 패킷 및 4-8인 FGI 세션 생성
python3 "$HARNESS" prepare-idi --personas _workspace/demo/personas/demo.jsonl --guide _workspace/demo/guide.json --n 6 --out _workspace/demo/idi/packets
python3 "$HARNESS" prepare-fgi --personas _workspace/demo/personas/demo.jsonl --guide _workspace/demo/guide.json --size 6 --out _workspace/demo/fgi/sessions

# 4) 서브그룹 분기 경보 + 모델 수렴도 + 가설 신호 결정론 집계
python3 "$AGG" --judgments _workspace/demo/judgments --pass-name pass1 --personas _workspace/demo/personas/demo.jsonl --hypotheses _workspace/demo/hypotheses.json --out _workspace/demo/aggregate

# 5) 6-게이트 함정 감사 및 오프라인 인터랙티브 HTML 보드 생성
python3 "$HARNESS" audit        --study-dir _workspace/demo --personas _workspace/demo/personas/demo.jsonl
python3 "$HARNESS" render-board --study-dir _workspace/demo --personas _workspace/demo/personas/demo.jsonl

# 6) 100% 로컬 SQLite 지식 팩 적재 및 8종 질의
python3 "$PACK" build --brief _workspace/demo/brief.md --brief-id demo --study-dir _workspace/demo --pack _workspace/demo/persona_pack.sqlite3
python3 "$PACK" query --pack _workspace/demo/persona_pack.sqlite3 --q hypothesis_signals
```

내장 SQLite 질의(`--q`): `payment_segments`, `top_objections`, `card_evidence`, `hypothesis_signals`, `idi_codes`, `fgi_shifts`, `fact_checks`, `study_overview`.

## 레포 구성

| 구성요소 | 역할 |
|---|---|
| `.claude/skills/persona-research` | 통합 리서치 오케스트레이터 + `sample_personas.py` v2 (균등/조건/할당/`--full` 26컬럼) |
| `.claude/skills/persona-lightsim` | 할당 설문·2-pass 시뮬 + `interview_harness.py`, `aggregate_judgments.py`, `build_opencrab_pack.py`, `local_llm.py` |
| `.claude/skills/persona-idi` | 1:1 격리 심층 인터뷰, 양쪽 이해관계자 교차 검증, 실시간 라이브 IDI |
| `.claude/skills/persona-fgi` | 4-8인 표적 집단 면접(블라인드 사전 입장, 소수의견 보호, 사후 동조 분리) |
| `.claude/skills/persona-country-analysis` | 국가 단위 현지어 실카운트 스크리닝 + 서브그룹 교차 + 7섹션 리포트 |
| `.claude/agents/persona-*` (8종) | `brief-auditor`, `country-analyst`, `batch-judge`, `distiller`, `idi-interviewer`, `respondent`, `fgi-moderator`, `synthesis-critic` (전부 `model: inherit`) |
| `locales/{en,ko}/` + `scripts/set_language.py` | 영·한 스킬/에이전트 정본 (`python3 scripts/set_language.py en\|ko`) |
| `scripts/setup_data.py` | 선택형 63MB 라이트 팩 다운로더(sha256 검증) + `--venv-only` pyarrow venv 구성 |
| `tests/` | 선언형 에이전트 계약 테스트 + v2 하네스 결정론 E2E 테스트 |

## 실사용 산출물 예시

무편집 v2 / v2.1 결정·가설 기반 Research Ladder 실전 산출물(`decision.json`, 사전 봉인 `hypotheses.json`, 2-Pass 판정·서브그룹 분기 경보, `6/6 PASS` 함정 감사, 즉시 질의 가능한 `persona_pack.sqlite3`, 오프라인 `research_board.html` 포함) 및 Mode 1A 10개국 스캔 예시:

- [`examples/fandom-rp/`](examples/fandom-rp/) — **한·미 B2C 출시 & v2.1 Stage 2 수익화·가격 탄력성 사다리** (한국·미국 `n=100` 할당 표본, `-45%/기준/+40%` 가격 탄력성·5종 수익모델 비교로 보상형 광고 브랜드 훼손 이탈 `30.3%` 포착 + 1:1 IDI 4건)
- [`examples/en-daily-life/`](examples/en-daily-life/) — **영어권 3개국 행동 일지 기반 문제 발굴 & 9개 앱 후보 경합** (미국·싱가포르·인도 `n=200`, 앱 언급 없는 3일 일지 → 순서 편향 제거 9개 후보 브리프 → 사전 봉인 합격선 기준 `0/9` 정직 기각)
- [`examples/hso-v3/`](examples/hso-v3/) — **오픈소스 개발 도구 4-Mode 풀 래더 (설문 + 1:1 IDI + 6인 FGI)** (한·미 개발자·인프라·PM `n=50`, 창업자 가설 3종 전원 기각 `no 92%` 및 6인 5라운드 FGI 동조 분리로 원클릭 `/doctor` 플러그인 피벗 도출)
- [`examples/corp-llm-billing/`](examples/corp-llm-billing/) — **B2B 기업 직급별 다중 이해관계자 과금·도입 연구** (한국 임원/오너·팀장·IT/개발·일반사무 4개 직급 `n=100`, 헤비 에이전트 API 비용·약관 제약 브리핑 후 `52%` 입장 전환 및 하이브리드 분리 전략 도출 + 직급별 IDI 5건)
- [`examples/quest15/`](examples/quest15/) & [`examples/triproll/`](examples/triproll/) — Mode 1A 10개국 × 1,000명 현지어 스크리닝·정독 및 적대 크리틱 판정
- [`examples/sample-personas.md`](examples/sample-personas.md) — 모든 예제의 할당(`quota.json`) 및 시드 기반 표본 결정론 재현 가이드

## 주의·한계 및 출처

- **Agreement is not fidelity:** 합성 페르소나는 통계 기반 인구 구성이지 실제 행동 로그가 아닙니다. 모든 보고서와 HTML 보드는 **"합성 응답 · 검증 전 가설"** 배너를 고정하고, 최종 의사결정 전 실제 사용자 검증 체크리스트를 강제합니다.
- **방법론 출처:** v2의 결정·가설 우선 설계, 할당 층화, 1:1 IDI 및 FGI 프로토콜, 4대 함정 방어 체계는 마켓핏랩(MarketFitLab)의 대한민국 퍼소나 데이터셋 사용자 조사 실전 방법론에서 영감을 받아 결정론 하네스로 구현했습니다.
- **라이선스:** 코드 [MIT](LICENSE). 데이터는 NVIDIA [Nemotron-Personas](https://huggingface.co/nvidia) ([CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)) 및 파생 라이트 팩 [`dominicDK94/nemotron-personas-lite`](https://huggingface.co/datasets/dominicDK94/nemotron-personas-lite).
