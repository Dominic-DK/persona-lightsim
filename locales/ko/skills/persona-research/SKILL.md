---
name: persona-research
description: Nemotron-Personas 데이터셋(각자 다운로드한 NVIDIA 원본 26컬럼 또는 63MB 라이트 팩)으로 결정·가설 기반 사용자 조사 전체(Mode 1 국가 스크리닝/할당 설문 · Mode 2 1:1 심층인터뷰 IDI · Mode 3 4-8인 표적집단면접 FGI)를 지휘하는 통합 리서치 오케스트레이터 v2. "페르소나 분석 돌려줘", "사용자 조사 설계해줘", "N명 뽑아서 유즈케이스", "OO 제품을 각국 사용자에 대입", "시장별 지불 의사", "타깃 세그먼트 정량화", "네모트론으로 가설 검증" 및 후속 요청 시 사용한다.
---

# 통합 페르소나 리서치 오케스트레이터 v2 (persona-research)

- 데이터 홈: 레포 루트 `data/nemotron-personas-*` (`NEMOTRON_PERSONAS_BASE` 환경변수로 각자 받은 NVIDIA 원본 경로 지정 가능)
- 실행기: `data/.venv-personas/bin/python` 또는 `uv run --with pyarrow python3`
- 작업 공간(`_workspace/`)과 최종 산출물(`docs/research/`)은 현재 프로젝트(CWD) 기준 상대 경로다.

## Research Ladder (질문이 모드를 결정한다)

모든 조사는 **"내려야 할 결정 → 사전 봉인 가설(기각선 포함) → 이해관계자 맵"**으로 시작한 뒤, 질문의 성격에 맞는 모드를 선택하거나 순차 연결한다.

| 모드 | 언제 쓰는가 | 스킬 / 도구 |
|---|---|---|
| **Mode 0 (필수 관문)** | 결정·가설(H1..Hn)·기각선·이해관계자 맵(합성 불가 영역 명시)·가이드 비유도 린트 | `interview_harness.py init-study` + `lint-guide` + `persona-brief-auditor` |
| **Mode 1A (국가 전수 스크리닝)** | 다국가 시장 비교, 현지어 키워드 실카운트 + 서브그룹 분포 + 30명 정독 | `persona-country-analysis` + `persona-country-analyst` 팬아웃 |
| **Mode 1B (할당 설문 · 경량 시뮬)** | 조건부 할당(Quota) 패널 대상 닫힌 질문 분포, 서브그룹 분기(55+ vs <55 등), 2-pass 여론 재주입 | `persona-lightsim` + `persona-batch-judge` + `aggregate_judgments.py` v2 |
| **Mode 2 (1:1 심층 인터뷰 IDI)** | 왜 막히는가, 어떤 단어에서 헷갈리는가, 양쪽 이해관계자 교차 검증, 라이브 꼬리 질문 | `persona-idi` + `persona-idi-interviewer` + `persona-respondent` |
| **Mode 3 (4-8인 집단 면접 FGI)** | 서로 다른 집단이 부딪힐 때의 갈등 축·반박·최소 합의 조건, 사전/사후 입장 변화 | `persona-fgi` + `persona-fgi-moderator` |

## 통합 작업 공간 계약

```
_workspace/persona-study-{제품슬러그}/
├── decision.json / hypotheses.json / stakeholders.json / guide.json / fact_check.json
├── brief.md                              # 감사 완료된 사실 브리프
├── personas/{study}.jsonl (+ sample_manifest.json)
├── reports/{country}.md                  # Mode 1A 사용 시
├── judgments/ + aggregate/               # Mode 1B 사용 시
├── idi/packets/ + idi/transcripts/       # Mode 2 사용 시
├── fgi/sessions/ + fgi/transcripts/      # Mode 3 사용 시
├── audit/audit_report.json / .md         # 6-게이트 함정 감사
├── cards.json + persona_pack.sqlite3     # 재사용 로컬 SQLite 지식 팩
└── research_board.html                   # 오프라인 인터랙티브 리서치 보드
```

## Phase 0: 결정·가설·이해관계자 잠금 (건너뛰기 금지)

1. **내려야 할 결정(Decision)**을 1문장으로 확정한다 ("궁금한 것"이 아니라 "이 결과에 따라 바뀔 결정").
2. **가설 H1..Hn**마다 ① 누구에게, ② 닫힌 질문(얼마나) + 열린 질문(왜/어떻게), ③ **사전 봉인 기각 조건(`falsify_if`)**을 고정한다.
3. **이해관계자 맵(`stakeholders.json`)**에서 합성 조사 가능한 집단과 **합성 풀 부족으로 실제 조사에 넘겨야 할 집단**(예: 외부 플랫폼 정책팀, 감사 담당자, 극소수 특수 직군)을 처음부터 분리한다.
4. `interview_harness.py lint-guide`로 질문지 4대 원칙(최근 경험부터, 해법은 마지막+대안 2-3종, 유도 질문 0건, 기각선 완비)을 통과시킨다.

## Phase 1: 사실 브리프 감사

제품/정책 문서를 기반으로 `brief.md` 초안을 작성하고 `persona-brief-auditor`로 감사한다. 코드·공식 문서 근거가 없는 문장은 제거하거나 `[추정]`으로 표기한다.

## Phase 2: 결정론 표본 추출 (`sample_personas.py` v2)

```bash
SAMPLER=.claude/skills/persona-research/scripts/sample_personas.py
# 결정-가설 조사 (할당 층화 + 26컬럼 무손실, NVIDIA 원본 권장)
uv run --with pyarrow python3 "$SAMPLER" \
  --quota-spec _workspace/persona-study-<id>/quota.json --seed 42 --full \
  --out _workspace/persona-study-<id>/personas

# 다국가 시장 비교 (균등 추출 — 라이트 팩/원본 모두 호환)
uv run --with pyarrow python3 "$SAMPLER" \
  --n 1000 --seed 42 --out _workspace/persona-study-<id>/personas
```
`sample_manifest.json`에서 할당 미달(`shortfall > 0`)이 발생한 세그먼트는 자동으로 "합성 풀 부족 → 실제 조사 보강 필요"로 기록한다.

## Phase 3: 선택 모드 실행 (Survey → IDI / FGI 순차 심화 권장)

- **단일 국가 심층 조사(예: 한국)**: Mode 1B(`persona-lightsim` 할당 설문) → 분포 분기·반례 추출 → Mode 2(`persona-idi` 6-10명 격리 심층 인터뷰 + 양쪽 이해관계자 교차) → 필요 시 Mode 3(`persona-fgi` 1-2세션).
- **다국가 시장 비교**: Mode 1A(`persona-country-analyst` 국가별 병렬 팬아웃) → 핵심 1-2개국에 Mode 2(`persona-idi`)로 유즈케이스 심화.

## Phase 4: 공개 자료 팩트체크 + 6-게이트 감사 + 적대적 크리틱

1. 합성 응답에서 나온 외부 사실 주장은 공개 자료로 대조해 `fact_check.json`에 `확인됨 | 부분 확인 | 확인 불가 | 불일치`로 기록한다.
2. `interview_harness.py audit`으로 6-게이트(UUID 정합성, 인용 근거, 서브그룹 분포, 모델 수렴도, 설문-정성 괴리, 인식론/팩트체크)를 실행한다.
3. `persona-synthesis-critic`이 종합 초안과 6-게이트 결과를 적대적으로 재검한다.

## Phase 5: 결정안 변화(Decision Delta) + 실제 검증 계획 + 보드/팩 출력

최종 보고서(`docs/research/persona-{제품}-{YYYY-MM}.md`)와 `research_board.html`은 반드시 아래 5요소를 포함한다:
1. 최상단 고정 배너: **"합성 응답 · 검증 전 가설 (Agreement is not fidelity)"**
2. **가설별 신호 요약** (`SUPPORT_SIGNAL | CONDITIONAL_SIGNAL | COUNTER_SIGNAL` — 확정 표현 금지)
3. **결정안 변화(Decision Delta)**: 조사 전 결정안 → 조사 후 결정안 후보(검증 전)
4. **합성 조사가 준 것 vs 주지 못한 것**
5. **결정 전에 실제 사용자로 확인할 5-6개 검증 액션**(대상·방법·연결 가설)
