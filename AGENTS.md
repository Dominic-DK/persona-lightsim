# persona-lightsim — Agent Instructions (v2)

This repository is a runtime-agnostic, decision- and hypothesis-driven synthetic user research harness built on NVIDIA Nemotron-Personas datasets.

## Skills & Agent Definitions

All 5 skills and 8 agent definitions live under `.claude/skills/` and `.claude/agents/` (source-of-truth locales in `locales/{en,ko}/`, switched via `python3 scripts/set_language.py en|ko`). All agents specify `model: inherit` and require no hardcoded subscription tier.

| Skill | Path | When to use |
|---|---|---|
| `persona-research` | `.claude/skills/persona-research/SKILL.md` | End-to-end Research Ladder orchestrator (Decision -> Hypotheses -> Survey/Screening -> IDI/FGI -> Audit -> Board) |
| `persona-lightsim` | `.claude/skills/persona-lightsim/SKILL.md` | Quota survey, 2-pass mean-field simulation, subgroup cross-tabs, local SQLite knowledge pack |
| `persona-idi` | `.claude/skills/persona-idi/SKILL.md` | Isolated 1:1 in-depth interviews (5-7 turns), two-sides triangulation, live persona conversation |
| `persona-fgi` | `.claude/skills/persona-fgi/SKILL.md` | Structured 4-8 person focus group with blind pre-stances, minority protection, and shift-driver debrief |
| `persona-country-analysis` | `.claude/skills/persona-country-analysis/SKILL.md` | Single-country native-language real-count screening + subgroup checks + 30+ close reading |

## Deterministic CLI Scripts

- Sampler (uniform, filtered, quota-stratified, `--full` 26-column): `.claude/skills/persona-research/scripts/sample_personas.py`
- Research harness (`init-study`, `lint-guide`, `prepare-idi`, `prepare-fgi`, `audit`, `render-board`, `detect-local`, `run-survey`, `run-idi`, `live-idi`, `run-fgi`): `.claude/skills/persona-lightsim/scripts/interview_harness.py`
- Deterministic aggregator (subgroup divergence + convergence + hypothesis signals): `.claude/skills/persona-lightsim/scripts/aggregate_judgments.py`
- 100% local SQLite knowledge pack builder & query CLI (8 built-in queries): `.claude/skills/persona-lightsim/scripts/build_opencrab_pack.py`
- Local OpenAI-compatible LLM auto-detector (`LM Studio`, `llama-server`, `Ollama`): `.claude/skills/persona-lightsim/scripts/local_llm.py`

## Data Resolution

1. Bring-your-own NVIDIA Nemotron-Personas datasets (26 columns, untrimmed — recommended for IDI/FGI): place under `data/nemotron-personas-<country>/` (flat or HF `data/` subfolder) or export `NEMOTRON_PERSONAS_BASE=/path/to/parent`. Run `python3 scripts/setup_data.py --venv-only` if `pyarrow` is not installed (or use `uv run --with pyarrow python3`).
2. 63MB 10-country lite pack quickstart: run `python3 scripts/setup_data.py`.

## Hard Research Discipline

- Lock `decision.json` and `hypotheses.json` (with `falsify_if`) and pass `lint-guide` before judging or interviewing.
- Preserve exact source `idx` and `uuid` across every judgment, card, IDI transcript, and FGI seat (0 fabricated IDs).
- Label every report and board as **"Synthetic Responses · Pre-Validation Hypotheses (Agreement is not fidelity)"** and close with real-world validation actions.
