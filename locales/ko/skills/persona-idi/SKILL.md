---
name: persona-idi
description: Nemotron-Personas 26컬럼 무손실 합성 프로필을 대상으로 1:1 심층 인터뷰(In-Depth Interview)를 수행하는 스킬. 엄격한 1인 1격리 컨텍스트, 최근 경험부터 묻는 비유도 질문, 대안 3종 비교, 적응형 꼬리 질문 프로빙(5-7턴), 양쪽 이해관계자 교차 검증(Two-Sides Triangulation), 실시간 라이브 인터뷰 모드, 인라인 정성 코딩, UUID 실물·모델 수렴 6-게이트 감사까지 완결한다. "IDI 돌려줘", "심층 인터뷰", "1:1 페르소나 인터뷰", "라이브 인터뷰 해보자", "네모트론 페르소나랑 직접 대화", "양쪽 이해관계자 교차 인터뷰" 요청 시 사용한다.
---

# 1:1 심층 인터뷰 스킬 (persona-idi)

**실행 모드: 격리 서브 에이전트 쌍 또는 라이브 대화** — 각 인터뷰 참여자는 반드시 **독립된 컨텍스트**에서 응답한다(타 참여자 응답 절대 비공개). 패킷 생성·가이드 린트·6-게이트 감사·보드 렌더는 결정론 스크립트(`.claude/skills/persona-lightsim/scripts/interview_harness.py`)가 수행한다.

## 왜 IDI가 필요한가 (Survey/LightSim으로 못 잡는 것)

배치 설문(`persona-lightsim`)은 "얼마나?"(분포)를 보여 주지만, **"언제 처음 깨달았는가, 어떤 단어에서 헷갈렸는가, 마지막 버튼을 왜 안 누르는가"**는 열린 꼬리 질문(Laddering)에서만 나온다. 특히 설문에서 사회적 바람직성 때문에 숨겨진 우려나 모순된 태도를 포착하는 핵심 도구다.

## 4대 인터뷰 철칙 (위반 시 린트·감사 FAIL)

1. **최근 경험의 구체 장면부터**: "이 기능 어떻게 생각하세요?"가 아니라 "가장 최근에 그 일을 겪으셨을 때, 언제·어디서·누구에게 처음 알게 되셨나요?"로 시작한다.
2. **해법·콘셉트는 마지막에, 대안 2-3개와 함께**: 문제를 충분히 들은 뒤 단일 솔루션이 아니라 대안 2-3종을 병렬 제시하고 거부선(dealbreaker)과 수용 조건을 묻는다.
3. **양쪽 이해관계자에 같은 장면 교차 질문 (Two-Sides Triangulation)**: 이용자가 말한 막힘 지점을 공급자·담당자·실무자 페르소나에게도 **중립적으로** 확인한다.
4. **유도 질문 절대 금지**: 상대 집단의 발언을 그대로 보여 주고 "동의하시죠?"라고 묻지 않는다(100% 동조 함정 발생). 반박과 "경험 없음/모르겠다"를 명시적으로 허용한다.

## 실행 절차

### 1단: 결정·가설·가이드 린트
```bash
SCRIPTS=.claude/skills/persona-lightsim/scripts
python3 "$SCRIPTS/interview_harness.py" lint-guide \
  --guide <study_dir>/guide.json --hypotheses <study_dir>/hypotheses.json
```
사전 봉인 가설(`hypotheses.json`)과 비유도 질문 가이드가 린트를 통과해야 인터뷰를 시작한다.

### 2단: 26컬럼 무손실 표본 추출 + 1인 1격리 도시에 생성
IDI는 NVIDIA 원본 데이터셋에서 `--full`로 추출한 표본(26컬럼 전체: 가족·주거·여행·음식·취미·직업·문화배경 무손실)을 사용하는 것을 권장한다. 라이트 팩(15컬럼)에서도 동작하지만 서사 깊이가 줄어든다.
```bash
SAMPLER=.claude/skills/persona-research/scripts/sample_personas.py
uv run --with pyarrow python3 "$SAMPLER" \
  --quota-spec <study_dir>/quota.json --seed 42 --full --out <study_dir>/personas

python3 "$SCRIPTS/interview_harness.py" prepare-idi \
  --personas <study_dir>/personas/<study>.jsonl \
  --guide <study_dir>/guide.json --n 8 --out <study_dir>/idi/packets
```
특정 반례·극단값 표본을 고르려면 `--idxs 3,14,27,51`로 직접 지정한다.

### 3단: 인터뷰 실행 모드 선택 (자동 심층 IDI vs 라이브 IDI)

#### 모드 A — 자동 다중 턴 심층 IDI (배치 병렬, 5-7턴)
인터뷰 대상 1명당 별도 격리 실행으로 진행한다:
- **응답자 (`persona-respondent`)**: 오직 자신의 `idi/packets/IDI-XX.json` 1개만 읽는다. 다른 인터뷰이나 전체 조사 가설을 절대 보지 않는다. 프로필에 없는 사실은 임의로 단정하지 않고 "잘 모르겠다/겪어보지 않았다"고 답할 수 있다.
- **면접관 (`persona-idi-interviewer`)**: 턴마다 응답자의 직전 발화에서 **구체 명사·감정·우회 행동·혼란 지점**을 포착해 꼬리 질문(Laddering)을 던진다. 5-7턴 종료 후 `idi/transcripts/IDI-XX.json`으로 녹취 + 인라인 정성 코드(`code`, `opportunity`, `caution`, `gap`) + `stance_summary`를 저장한다.

#### 모드 B — 라이브 인터랙티브 IDI (사용자가 직접 꼬리 질문)
사용자가 "라이브 IDI 하자" 또는 특정 페르소나와 직접 대화하길 원할 때 두 가지 경로 중 선택한다:
1. **세션 대화 모드 (호스트 코딩 에이전트 세션)**: `idi/packets/IDI-XX.md`의 전체 배경·`uuid`를 띄우고, 사용자가 질문을 입력하면 `persona-respondent` 규칙으로 1턴씩 응답한 뒤 종료 시 `idi/transcripts/IDI-LIVE-XX.json`으로 정성 코딩 저장한다.
2. **로컬 터미널 모드 (LM Studio / `llama-server` / Ollama, 추가 API 비용 0)**:
```bash
python3 "$SCRIPTS/interview_harness.py" live-idi \
  --packet <study_dir>/idi/packets/IDI-01.json --out <study_dir>/idi/transcripts
# 자동 다중 턴 로컬 실행도 가능:
python3 "$SCRIPTS/interview_harness.py" run-idi \
  --packet <study_dir>/idi/packets/IDI-01.json --out <study_dir>/idi/transcripts --turns 5
```

### 4단: 양쪽 교차(Two-Sides) + 고객 여정 + 6-게이트 감사 + 보드
1. 서로 다른 이해관계자(예: 이용자 vs 담당자) 녹취를 나란히 비교해 **같은 장면에 대한 두 시선**과 **고객 여정 6단계(결심→첫 인지→탐색→실행→대기/보완→완료)**를 정리한다.
2. 합성 응답에서 나온 외부 사실 주장은 공개 자료로 대조해 `fact_check.json`에 `확인됨 | 부분 확인 | 확인 불가 | 불일치`로 기록한다.
3. 결정론 6-게이트 감사 및 보드 생성을 실행한다:
```bash
python3 "$SCRIPTS/interview_harness.py" audit \
  --study-dir <study_dir> --personas <study_dir>/personas/<study>.jsonl
python3 "$SCRIPTS/interview_harness.py" render-board \
  --study-dir <study_dir> --personas <study_dir>/personas/<study>.jsonl
```

## 출력 계약 및 인식론 규율

- 모든 IDI 녹취 JSON은 반드시 실물 표본의 `persona_idx`와 `persona_uuid`를 일치시켜야 하며(Gate 1), 모든 인라인 코드의 `quote`는 응답자 발화 원문 부분 문자열이어야 한다(Gate 2).
- Gate 4(모델 수렴도)에서 참여자 간 어휘 Jaccard ≥ 0.35 또는 동일 3-gram 반복 경고가 뜨면 "공통 경험인지 모델 버릇인지 실제 인터뷰로 검증 필요"를 명시한다.
- 모든 보고서 최상단에 **"합성 응답 · 검증 전 가설"**을 고정 표기하고, 말미에 **"실제 사용자 검증 체크리스트(5-6항목)"**를 반드시 첨부한다.
