---
name: persona-fgi
description: Nemotron-Personas 26컬럼 무손실 합성 패널 4-8명을 한 테이블에 모아 구조화된 표적 집단 면접(Focus Group Interview)을 실행하는 스킬. 대화 없는 경량 설문(persona-lightsim)과 대규모 SNS 전파 시뮬레이션 사이의 공백을 메우며, 사전 블라인드 입장 기록 → 4라운드 중립 진행(최근 경험·쟁점 분기·대안 비교·거부선) → 사후 개별 디브리핑을 통해 진정한 논거 변화와 단순 집단 동조를 분리 측정한다. "FGI 돌려줘", "그룹 인터뷰", "표적 집단 면접", "패널 토론 시뮬", "페르소나 토론" 요청 시 사용한다.
---

# 표적 집단 면접 스킬 (persona-fgi)

**실행 모드: 구조화 모더레이터 + 4-8인 패널** — 패킷 구성·사전/사후 입장 추적·동조/수렴 감사는 결정론 스크립트(`.claude/skills/persona-lightsim/scripts/interview_harness.py`)가 강제한다.

## FGI를 쓰는 정확한 위치 (Research Ladder)

- **배치 설문(`persona-lightsim`)**: 100명+ 분포·서브그룹 차이 확인 (대화 없음).
- **1:1 심층 인터뷰(`persona-idi`)**: 개인의 깊은 맥락·숨은 불안·꼬리 질문 탐색 (타인 영향 0).
- **표적 집단 면접(`persona-fgi`)**: **서로 다른 처지의 4-8명이 부딪힐 때만 터지는 갈등 축(fault lines), 반박, 상호 보완, 최소 합의 조건**을 저비용(1세션 수 회 호출)으로 포착한다.

## FGI 핵심 설계 원칙 (과잉 동조 함정 차단)

LLM 다중 화자 시뮬레이션의 최대 함정은 "몇 턴만 지나면 전원이 화기애애하게 합의해 버리는 과잉 동조(sycophancy collapse)"다. 본 스킬은 이를 구조적으로 차단한다:
1. **Round 0 — 사전 블라인드 입장(Pre-FGI Blind Stance)**: 토론 전에 각 패널이 다른 패널의 발언을 전혀 보지 않은 상태에서 자신의 초기 입장(`yes|maybe|no`)과 핵심 우려 1문장을 먼저 고정한다.
2. **이질적 패널 구성 (4-8명)**: `prepare-fgi`가 할당 세그먼트·연령·성별·지역을 고르게 분산시켜 편향된 동질 집단을 방지한다(특정 동질 집단 FGI가 목적인 경우에만 `--idxs`로 수동 지정).
3. **모더레이터의 소수 의견 보호 (`persona-fgi-moderator`)**: 다수 의견으로 쏠리는 순간 "방금 말씀과 전혀 다른 상황을 겪고 계신 P4님 입장에서는 어떤가요?"처럼 반론 공간을 강제로 연다.
4. **Round 4 — 사후 개별 디브리핑(Post-FGI Debrief)**: 각 패널이 최종 입장(`final_stance`), 변화 유형(`none|softened|hardened|reversed`), 변화 원인(`genuine_new_info|group_conformity|none`)을 기록한다. 전원(100%) 변화하거나 단순 동조가 과반이면 6-게이트 감사가 자동 경보를 띄운다.

## 실행 절차

### 1단: 26컬럼 무손실 표본에서 FGI 세션 패킷 생성
```bash
SCRIPTS=.claude/skills/persona-lightsim/scripts
python3 "$SCRIPTS/interview_harness.py" prepare-fgi \
  --personas <study_dir>/personas/<study>.jsonl \
  --guide <study_dir>/guide.json \
  --size 6 --session-id FGI-01 --topic "<토론 주제>" \
  --out <study_dir>/fgi/sessions
```
산출물: `fgi/sessions/FGI-01.json` (전체 프로필 + 5라운드 프로토콜 + 출력 스키마), `fgi/sessions/FGI-01.md`.

### 2단: 5라운드 진행 (Round 0 → Round 1-3 토론 → Round 4 디브리핑)
호스트 세션(`persona-fgi-moderator`, `model: inherit`)으로 진행하거나, 로컬 LLM(LM Studio/`llama-server`/Ollama)으로 `python3 "$SCRIPTS/interview_harness.py" run-fgi --session <study_dir>/fgi/sessions/FGI-01.json --out <study_dir>/fgi/transcripts`를 실행할 수 있다.
1. **Round 0 (블라인드 사전 입장)**: 각 패널 프로필을 기준으로 서로의 의견을 모르는 상태에서 `pre_stances`를 기록한다.
2. **Round 1 (최근 경험 공유)**: 해법 언급 없이 각 좌석(`P1..P6`)이 자신의 직업·지역·가족·생활 맥락에 뿌리내린 최근 경험을 1인칭으로 말한다.
3. **Round 2 (쟁점 분기·반박)**: 진행자가 상반된 경험 2건을 짚어 주며 서로의 반응(`reacts_to: "P2"`)과 갈등 지점을 끌어낸다.
4. **Round 3 (대안 2-3종 비교·스트레스 테스트)**: 대안 2-3개를 병렬 제시해 각자의 거부선(dealbreaker)과 최소 수용 조건을 논쟁한다.
5. **Round 4 (사후 개별 디브리핑)**: 각 좌석의 최종 입장과 변화 원인을 `post_stances`에 기록하고, 집단 토론에서만 드러난 `emergent_fault_lines`와 `consensus_conditions`를 정리해 `fgi/transcripts/FGI-01.json`으로 저장한다.

### 3단: 6-게이트 감사 + 로컬 SQLite 팩 + 인터랙티브 보드
```bash
python3 "$SCRIPTS/interview_harness.py" audit \
  --study-dir <study_dir> --personas <study_dir>/personas/<study>.jsonl
python3 "$SCRIPTS/build_opencrab_pack.py" build \
  --brief-id <슬러그> --study-dir <study_dir> --pack <study_dir>/persona_pack.sqlite3
python3 "$SCRIPTS/build_opencrab_pack.py" query --pack <study_dir>/persona_pack.sqlite3 --q fgi_shifts
python3 "$SCRIPTS/interview_harness.py" render-board \
  --study-dir <study_dir> --personas <study_dir>/personas/<study>.jsonl
```

## 에러 핸들링 및 품질 게이트

| 상황 | 처리 |
|---|---|
| 좌석 `persona_idx` 또는 `persona_uuid` 불일치 | Gate 1 FAIL — 원문 표본 UUID로 교정 후 재감사 |
| 전원(100%) 입장 변화 또는 단순 동조 >50% | Gate 5 동조 경보 — 모더레이터 반론 질문 보강 후 라운드 재실행 또는 경고 명시 |
| 패널 간 어휘 Jaccard ≥0.35 (말투·문구 수렴) | Gate 4 모델 수렴 경고 — 각 패널의 직업·연령·지역 구어체 차별화 보강 및 실제 검증 항목 등재 |
| 4명 미만 표본으로 FGI 요청 | 4명 미만은 FGI가 아니라 `persona-idi`로 전환 권고 |
