# persona-lightsim (v2)

Decision- and hypothesis-driven synthetic user research harness on NVIDIA Nemotron-Personas datasets (bring-your-own full 26-column datasets or the 63MB 10-country lite pack).

**Triggers (5 skills):**
- Unified research design, cross-market scan, or end-to-end Research Ladder → `persona-research`
- Quota-stratified survey, dialogue-free 2-pass reaction simulation, subgroup divergence checks, local SQLite pack → `persona-lightsim`
- Isolated 1:1 in-depth interviews, two-sides stakeholder triangulation, or live persona conversation → `persona-idi`
- Structured 4-8 person focus group with blind pre-stances and conformity separation → `persona-fgi`
- Single-country quantitative screening + close reading unit methodology → `persona-country-analysis`

**Data:** Defaults to `data/nemotron-personas-*` at the repo root (supports both flat parquet shards and HuggingFace `data/` subfolder layouts, case-insensitively).
- **Bring-your-own NVIDIA originals (26 columns, recommended for IDI/FGI):** Download from HuggingFace into `data/nemotron-personas-<country>/` or set `NEMOTRON_PERSONAS_BASE=/path/to/parent`, then run `python3 scripts/setup_data.py --venv-only` (or run scripts via `uv run --with pyarrow python3`).
- **63MB lite pack quickstart:** Run `python3 scripts/setup_data.py` to download the 10-country lite pack and create `data/.venv-personas`.

**Runtime:** All 8 agents use `model: inherit` (subscription-neutral across Claude Code, Codex, Antigravity, etc.). Optional local LLM execution (`LM Studio`, `llama-server`, `Ollama`) is supported via `.claude/skills/persona-lightsim/scripts/interview_harness.py` (`detect-local`, `run-survey`, `run-idi`, `live-idi`, `run-fgi`).

**Language:** Active skill/agent docs under `.claude/` ship in English by default; `python3 scripts/set_language.py ko` switches to Korean. Always edit sources under `locales/{en,ko}/` and rerun `set_language.py`.

**한국어:** 통합 조사 설계·다국가 분석은 `persona-research`, 할당 설문·2-pass 시뮬·로컬 SQLite 팩은 `persona-lightsim`, 1:1 심층·라이브 인터뷰는 `persona-idi`, 4-8인 집단 면접은 `persona-fgi` 스킬을 사용하라. 각자 받은 NVIDIA 원본은 `NEMOTRON_PERSONAS_BASE`로 지정하거나 `data/nemotron-personas-<국가>/`에 두고, 라이트 팩 빠른 체험은 `python3 scripts/setup_data.py`를 실행한다. 스킬 한국어 전환: `python3 scripts/set_language.py ko`.
