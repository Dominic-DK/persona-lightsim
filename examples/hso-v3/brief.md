# 제품 사실 브리프 — Harness Standard Ontology (HSO v3.0)

> 이 브리프는 광고 문구를 배제하고 실제 구현된 기능과 실제 도입 마찰(한계)을 중립적으로 기술한다.

## 1. 무엇을 하는 도구인가
- **이름**: `harness-ontology` (HSO v3.0, MIT 오픈소스, 무료, Python 3.9+ 표준 라이브러리 전용, 외부 패키지 설치·LLM API 호출 없음).
- **문제 의식**: 같은 AI 모델(Claude, GPT, Gemini)이라도 데스크톱 앱(ChatGPT/Claude Desktop), IDE(Cursor/Antigravity), 터미널 CLI(`claude`, `codex`, `agy`), 파생 서브에이전트 중 어디서 돌리느냐에 따라 읽는 규칙 파일(`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`), 스킬, MCP, 샌드박스, 훅이 완전히 달라진다.
- **실제 동작**: 로컬 머신에서 `python3 harness_xray.py`를 실행하면 약 2-3초 만에 다음을 스캔해 오프라인 HTML 아틀라스(`docs/index.html`)를 만든다.
  1. macOS 데스크톱 앱 번들(`Claude.app`, `ChatGPT.app`, `Antigravity.app`)이 내장한 CLI/VM 버전과 터미널 호스트 CLI 버전의 드리프트 비교.
  2. Claude `lens`/세션 JSONL, Codex `state_5.sqlite`, Antigravity 트랜스크립트를 읽어 디스크 선언(`S1`) 대비 실제 노출(`S3`)과 실사용(`S4`) 비율 집계.
  3. 3대 런타임 합집합 기준으로 Claude에서는 호출 0회지만 Codex·Antigravity에서 쓰는 공유 스킬을 오판 삭제에서 보호하고, 3런타임 모두 0회인 스킬에 대해 비파괴 감량 패치(`harness_control.py`, SHA-256 백업·롤백 포함)와 역할별 서브에이전트 CLI 인자를 생성.

## 2. 실제 도입 마찰과 한계 (응답자가 판단할 때 반드시 고려할 사실)
- **설치·실행 장벽**: 현재는 IDE/에이전트 스토어 원클릭 앱이 아니라 GitHub 저장소를 직접 `git clone`하고 터미널에서 `python3` 명령을 쳐야 한다.
- **개념·용어 장벽**: 아틀라스와 문서가 `V1-V5`(실행 그릇), `C1-C7`(코퍼스 축), `S1-S4`(실재성 상태), `P1-P4`(스폰 전달), `O1-O7`(연산자) 같은 5차원 온톨로지 좌표 용어를 사용한다.
- **대상 범위 한계**: ChatGPT나 Claude 웹·데스크톱 앱 하나만 가볍게 쓰거나 사내 승인된 단일 IDE만 쓰는 사용자에게는 로컬에 복수 코딩 CLI 설정·스킬·MCP가 없어 스캔할 대상 자체가 거의 없다.
- **OS 한계**: 앱 번들 바이너리 드리프트 해부는 현재 macOS `.app` 번들 기준이며 Windows/Linux 데스크톱 앱은 미지원이다.

## 3. 비교 대안 3종
- **대안 A (`alt_a_ontology_cli`)**: 현재 HSO v3.0 형태 그대로 5차원 온톨로지 명세 + GitHub 레포 클론 후 Python CLI 실행 + 7대 뷰 웹 아틀라스 분석.
- **대안 B (`alt_b_oneclick_plugin`)**: 온톨로지 용어를 숨기고 지금 쓰는 코딩 도구/IDE 안에서 `/doctor` 슬래시 명령 한 번으로 토큰 낭비와 깨진 설정만 즉시 알려주고 고쳐 주는 경량 내장 플러그인.
- **대안 C (`alt_c_manual_status_quo`)**: 별도 하네스 진단 도구를 쓰지 않고 기존처럼 단일 AI 툴을 쓰거나 문제가 생길 때만 설정 파일을 직접 손으로 정리.
