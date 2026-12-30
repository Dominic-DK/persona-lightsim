---
name: persona-lightsim
description: 결정·가설 기반 경량 페르소나 시뮬레이션 v2 — 할당(Quota) 층화 표본 추출 → 유도 질문 린트 → 배치 판정(25명/호출, UUID 실물 고정) → 서브그룹 분포 교차표·심슨 역설 경보·모델 수렴도 결정론 집계 → 여론 재주입 2차 패스(mean-field) → 세그먼트 대표 카드 증류 → 6-게이트 함정 감사 → 로컬 SQLite 지식 팩 및 오프라인 인터랙티브 보드 생성. "경량 시뮬레이션", "대화 없이 시뮬", "페르소나 반응/수용성 판정", "할당 설문 시뮬", "페르소나 카드 만들어", "지식 팩 적재" 요청 시 사용한다. 1:1 심층 인터뷰는 `persona-idi`, 4-8인 표적 집단 면접은 `persona-fgi`를 사용한다.
---

# 경량 페르소나 시뮬레이션 v2 (persona-lightsim)

**실행 모드: 서브 에이전트** (배치 판정·증류는 독립 팬아웃 — 팀 통신 불필요. 할당 추출·린트·집계·6-게이트 감사·팩 적재·보드 렌더는 결정론 스크립트).

데이터 홈은 레포 루트 `data/nemotron-personas-*`가 기본이며 `NEMOTRON_PERSONAS_BASE`로 각자 내려받은 NVIDIA 원본 경로를 지정할 수 있다. 작업 공간은 현재 프로젝트(CWD) 기준 상대 경로다.

**런타임 정책 (구독제 중립 · 100% 로컬 팩)**:
- 기본 실행은 현재 호스트 에이전트 세션 모델(`model: inherit` — Claude Code · Codex · Antigravity 등)을 그대로 사용한다. 특정 유료 모델 하드코딩이 없다.
- 대량 배치나 오프라인 실행이 필요하면 LM Studio(`http://127.0.0.1:1234/v1`), `llama-server`, Ollama 같은 로컬 LLM으로 `interview_harness.py run-survey`를 직접 실행할 수 있다(`detect-local`로 자동 탐색).
- 지식 팩(`persona_pack.sqlite3` + `_nodes.json`)은 외부 서버·빌링이 없는 **100% 로컬 SQLite 저장소**다.

## v1 → v2 핵심 전환 (Decision-based Synthetic Research)

1. **결정·가설 먼저, 브리프는 그다음**: 제품 설명을 던지고 "살래/말래"부터 묻지 않는다. `decision.json`(내려야 할 결정)과 `hypotheses.json`(사전 봉인 기각선 `falsify_if`)을 먼저 잠그고, `persona-brief-auditor`로 제품 사실과 질문 편향을 함께 감사한다.
2. **무작위 추출에서 할당(Quota) 층화로**: 전체 인구 무작위 표본은 무관심층이 60-70%를 차지해 니치 세그먼트 해상도가 무너진다. `--quota-spec quota.json`으로 이해관계자·연령·직업·주거·텍스트 조건별 할당 표본을 뽑고, 합성 풀이 부족한 이해관계자는 명시적으로 "실제 조사 필요"로 이관한다.
3. **평균이 아니라 서브그룹 분포**: 전체 평균 뒤에 연령·지역·세그먼트 간 큰 분기가 숨는다(`Agreement is not fidelity`). `aggregate_judgments.py` v2는 연령대·성별·권역·할당세그먼트별 교차표와 분포 분기 경보(≥20%p 또는 점수 ≥0.8)를 자동 산출한다.
4. **4대 함정 결정론 게이트**: UUID/idx 실물 대조(ID 날조 0건), 인용 근거 실물 검증, 모델 수렴도(어휘 Jaccard·반복 3-gram), 설문-정성(IDI/FGI) 괴리 탐지, 팩트체크 표를 `interview_harness.py audit`으로 강제 검증한다. 모든 산출물 상단에 **"합성 응답 · 검증 전 가설"** 배너를 유지한다.

## 파이프라인

작업 공간: `_workspace/persona-study-{슬러그}/` (또는 실행별 디렉토리).

```
decision.json / hypotheses.json / stakeholders.json / guide.json / fact_check.json
brief.md                              # 제품·정책 사실 브리프 (감사 완료본)
personas/{study}.jsonl (+ sample_manifest.json)
slices/batch{i}.jsonl                 # 25명 단위 슬라이스 (idx + uuid 포함)
judgments/pass1_batch{i}.jsonl
aggregate/pass1_aggregate.json / pass1_opinion_summary.md
judgments/pass2_batch{i}.jsonl
aggregate/pass2_aggregate.json
cards.json                            # 불변/가변 분리 증류 카드
audit/audit_report.json / audit_report.md
persona_pack.sqlite3 (+ _nodes.json)
research_board.html                   # 오프라인 인터랙티브 리서치 보드
```

### 0단: 결정·가설 잠금 + 가이드 린트
```bash
SCRIPTS=.claude/skills/persona-lightsim/scripts
python3 "$SCRIPTS/interview_harness.py" init-study \
  --study-dir <run dir> --study-id <슬러그> --decision "<내려야 할 결정>" --owner "<결정권자>"
# decision.json, hypotheses.json(사전 봉인 기각선), stakeholders.json, guide.json 작성 후:
python3 "$SCRIPTS/interview_harness.py" lint-guide \
  --guide <run dir>/guide.json --hypotheses <run dir>/hypotheses.json
```
린트가 FAIL(최근 경험 부재, 대안 <2개, 유도 질문, 기각선 누락)이면 1단으로 넘어가지 않고 가이드를 수정한다.

### 1단: 할당(Quota) 또는 균등 표본 추출 + 슬라이스
```bash
SAMPLER=.claude/skills/persona-research/scripts/sample_personas.py
# 할당(Quota) 층화 + 26컬럼 무손실 추출 (권장 — NVIDIA 원본 사용 시)
uv run --with pyarrow python3 "$SAMPLER" \
  --quota-spec <run dir>/quota.json --seed <시드> --full --out <run dir>/personas

# 또는 균등 무작위 추출 (라이트 팩/원본 모두 호환)
uv run --with pyarrow python3 "$SAMPLER" \
  --countries korea --n 100 --seed <시드> --out <run dir>/personas
```
추출된 JSONL에는 `idx`, `uuid`, `persona_name`, `quota_segment`가 기록된다. 이를 25명씩 `slices/batch{i}.jsonl`로 분할한다.

### 2단: 배치 판정 (1-pass, 닫힌 질문 정량 스크리닝)
슬라이스당 `persona-batch-judge` 에이전트 1개를 동시 스폰한다. 판정 스키마:
```json
{
  "idx": 0,
  "uuid": "표본 원문의 uuid 그대로 복사",
  "adoption": "yes|maybe|no",
  "payment": "lifetime|monthly|free_ads|paid|freemium|none",
  "score": 1,
  "preferred_solution": "대안명(선택)",
  "awareness": "사전인지 상태(선택)",
  "reason": "페르소나 원문 요소를 인용한 1문장",
  "objection": "1문장 또는 null",
  "segment": "짧은 라벨"
}
```
규율: `idx`·`uuid` 변경/날조 금지, 브리프 밖 기능 가정 금지, `adoption=no`이면 `payment=none`, 무관심 다수가 현실적(억지 yes 금지), 인원 누락 금지.

### 3단: 결정론 집계 + 서브그룹 분포 + 가설 신호 평가 (LLM 0회)
```bash
python3 "$SCRIPTS/aggregate_judgments.py" \
  --judgments <run dir>/judgments --pass-name pass1 \
  --personas <run dir>/personas/<study>.jsonl \
  --hypotheses <run dir>/hypotheses.json \
  --out <run dir>/aggregate --expected-n <표본수>
```
게이트 조건: **스키마 유효율 100%(`--max-missing-rate 0.0` 기본값)**, **누락 응답 0건**, **`idx`/`uuid` 중복 0건**, **UUID 누락·불일치·날조 0건**. 집계 산출물(`intent_vs_real_conversion`)은 합성 진술 구매·채택 의향과 실제 시장 구매율(`UNMEASURED`)을 별도 슬롯으로 분리 기록한다. `pass1_opinion_summary.md`는 유도 표현 없는 중립 분포 메모로 2차 패스 재주입에 사용한다.

### 4단: 여론 재주입 (2-pass, mean-field)
같은 슬라이스에 `pass1_opinion_summary.md`를 추가해 재판정한다. 2차 스키마는 1차 + `"opinion_shift": "none|softened|hardened"` + `"shift_reason"`. 변화율이 0% 또는 100%면 프롬프트 점검 후 재실행한다.

### 5단: 정성 심화 연계 (권장: `persona-idi` / `persona-fgi`)
서브그룹 분기 경보가 뜬 집단(예: 55+ vs <55)이나 반례 페르소나는 곧바로 `persona-idi`(1:1 심층 인터뷰) 또는 `persona-fgi`(4-8인 집단 면접)로 넘겨 "왜 그렇게 답했는가"를 파고든다.

### 6단: 증류 + 6-게이트 함정 감사 + 로컬 SQLite 팩 + 리서치 보드
```bash
# 1) persona-distiller로 cards.json 생성 (불변 인구·서사 / 가변 판정 분리, uuid 포함)
# 2) 6-게이트 감사 실행
python3 "$SCRIPTS/interview_harness.py" audit \
  --study-dir <run dir> --personas <run dir>/personas/<study>.jsonl

# 3) 로컬 SQLite 지식 팩 적재 + 검증 질의
python3 "$SCRIPTS/build_opencrab_pack.py" build \
  --cards <run dir>/cards.json --brief <run dir>/brief.md \
  --brief-id <슬러그> --study-dir <run dir> --pack <run dir>/persona_pack.sqlite3
python3 "$SCRIPTS/build_opencrab_pack.py" query --pack <run dir>/persona_pack.sqlite3 --q payment_segments
python3 "$SCRIPTS/build_opencrab_pack.py" query --pack <run dir>/persona_pack.sqlite3 --q hypothesis_signals

# 4) 오프라인 인터랙티브 리서치 보드 생성
python3 "$SCRIPTS/interview_harness.py" render-board \
  --study-dir <run dir> --personas <run dir>/personas/<study>.jsonl
```

## 에러 핸들링

| 상황 | 처리 |
|---|---|
| 가이드 린트 FAIL | 유도 표현/선제시/기각선 누락 수정 후 재린트 (통과 전 표본 판정 금지) |
| UUID 누락·불일치·날조, 응답 누락, `idx`/`uuid` 중복 ≥1건 | 즉시 FAIL — 해당 배치 폐기 후 원문 `idx`/`uuid` 1:1 전수 일치로 재스폰 |
| 합성 구매 의향·가격 실험 `p`-값 기록 시 | 합성 진술 의향과 실제 구매율(`observed_real_conversion: UNMEASURED`)을 반드시 분리 기록하며, 합성 McNemar `p`를 실제 시장 통계 유의성으로 해석 금지 |
| 모델 수렴 경고 (`convergence.warning=true`) | 리포트·보드에 명시 경고 + 실제 사용자 인터뷰 검증 항목에 최우선 등재 |
| 분포 분기 경보 발생 | 전체 평균 단독 인용 금지 — 분기 축별 수치 병기 및 `persona-idi` 심층 확인 |
| 2차 변화율 0% 또는 100% | 중립 재주입 문구 점검 후 1회 재실행, 반복 시 경고 명시 |

## Stage 2 (v2.1): 가격 탄력성 & 수익모델 분기 사다리 (`scripts/monetization_ladder.py`)

Stage 1(Pass 2 균형)에서 활성·관심층과 무료 잠식 신호를 확인한 뒤, **3단계 가격 탄력성**(인하안 / 기준안 / 품질 입증 인상안)과 **5종 수익모델**(`free_rewarded_ad`, `micro_credit`, `subscription`, `lifetime`, `free_only`/`reject`)을 쌍대 비교한다:

```bash
python3 "$SCRIPTS/monetization_ladder.py" prepare \
  --personas <run dir>/personas/<study>.jsonl \
  --baseline-judgments <run dir>/judgments --baseline-pass pass2 \
  --config <run dir>/monetization_config.json --scope active_only \
  --out <run dir>/stage2_monetization

python3 "$SCRIPTS/monetization_ladder.py" aggregate \
  --personas <run dir>/personas/<study>.jsonl \
  --baseline-judgments <run dir>/judgments --baseline-pass pass2 \
  --ladder-judgments <run dir>/stage2_monetization/judgments \
  --spec <run dir>/stage2_monetization/ladder_spec.json \
  --out <run dir>/stage2_monetization/aggregate
```

집계 결과는 가격별 합성 의향 상대 지수, 보상형 광고 바이럴 대 브랜드 훼손 이탈률(`churn_brand_damage`), 무료 한도 역설 비율(`free_limit_paradox`), 동일 모델 내 합성 프롬프트 쌍대 민감도(`Exact McNemar p`, `is_real_market_significance: false` 고정), 합성 구매 의향 대 실제 구매율 분리 원장(`intent_vs_real_conversion`), 그리고 Stage 3 `persona-idi` 우선 대상(`stage3_idi_recommended_idxs`)을 산출한다.
