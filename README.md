# persona-lightsim (v2)

**English** | [한국어](README.ko.md) | [日本語](README.ja.md) | [中文](README.zh.md)

A **decision- and hypothesis-driven synthetic user research harness** built on NVIDIA [Nemotron-Personas](https://huggingface.co/nvidia) datasets. Bring your own downloaded Nemotron-Personas datasets (full 26 columns) — or start in 60 seconds with the optional 63MB lite pack — and run **quota surveys, isolated 1:1 in-depth interviews (IDI), 4-8 person focus groups (FGI), 6-gate anti-trap audits, local SQLite knowledge packs, and an offline interactive research board** directly from any coding agent (**Claude Code, Codex, Antigravity**) or local LLM (**LM Studio, llama-server, Ollama**).

No web app, no simulation server, and no hardcoded model subscription lock-in.

## What's new in v2

v1 proved that lightweight batch screening beats heavy multi-agent network sims on cost, but still left classic synthetic research traps open. v2 upgrades the harness into a full **4-Mode Research Ladder**:

| Upgrade | v1 | v2 |
|---|---|---|
| Starting point | Pitch `brief.md` -> "Would you buy?" | Lock **Decision + pre-sealed hypotheses (`falsify_if`) + non-leading guide lint** first |
| Sampling | Uniform random, 15 trimmed columns | **Quota stratification (`--quota-spec`) + `--full` 26-column untrimmed** + grounded `uuid` |
| Qualitative depth | Survey/screening only | New **`persona-idi`** (isolated 1:1 + live interview) and **`persona-fgi`** (4-8 person anti-sycophancy panel) |
| Analysis | Global averages | **Subgroup cross-tabs** (`<35`/`35-54`/`55+`, sex, region, quota) + automatic Simpson's paradox divergence alerts |
| Quality control | Manual critic review | **Deterministic 6-gate audit** (UUID grounding, quote grounding, subgroup splits, model convergence, survey-vs-qual gap, fact-check) + **offline HTML command board** |
| Runtime & pack | `model: opus` hardcoded | **`model: inherit`** (works on Claude Code, Codex, Antigravity) + **local LLM runner** (`LM Studio`/`llama-server`/`Ollama`) + **100% local SQLite pack** (8 queries) |

## Quickstart: Bring Your Own NVIDIA Nemotron-Personas (Recommended)

Because full Nemotron-Personas datasets provide all **26 untrimmed columns** (household, housing type, family, travel, culinary, hobbies, cultural background, occupation, `uuid`), bringing your own download unlocks the full power of quota filtering, IDI, and FGI.

### Option A — Bring your own NVIDIA full datasets (26 columns)

```bash
git clone https://github.com/Dominic-DK/persona-lightsim && cd persona-lightsim

# 1) Download any NVIDIA Nemotron-Personas country dataset(s) from HuggingFace
#    (e.g. Korea, USA, Japan, France, India, Brazil, Singapore, Belgium, Vietnam, El Salvador)
hf download nvidia/Nemotron-Personas-Korea --repo-type dataset --local-dir data/nemotron-personas-korea

#    Already downloaded elsewhere? Point NEMOTRON_PERSONAS_BASE at their parent directory instead:
#    export NEMOTRON_PERSONAS_BASE=/path/to/your-nemotron-datasets
#    (Both flat parquet shards and HuggingFace data/ subfolders are auto-detected, case-insensitively.)

# 2) Create the pyarrow venv without downloading the lite pack (or use `uv run --with pyarrow`)
python3 scripts/setup_data.py --venv-only

# 3) Optional: switch skill/agent docs to Korean (default is English)
python3 scripts/set_language.py ko
```

### Option B — 60-second quickstart with the 63MB 10-country Lite Pack

Want to try all 5 skills immediately before downloading gigabytes of data?

```bash
git clone https://github.com/Dominic-DK/persona-lightsim && cd persona-lightsim
python3 scripts/setup_data.py        # downloads 63MB lite pack (10 countries x 10k rows, 15 cols) + creates pyarrow venv
```

Every script works cleanly on both the 63MB lite pack and full 26-column NVIDIA originals (missing columns fall back gracefully; full 26-column originals are strongly recommended for deep IDI/FGI and housing/family quota filters).

### Or just paste this to your coding agent (Claude Code / Codex / Antigravity)

```
Set up https://github.com/Dominic-DK/persona-lightsim:
1. git clone https://github.com/Dominic-DK/persona-lightsim && cd persona-lightsim
2. Either point NEMOTRON_PERSONAS_BASE at my downloaded NVIDIA Nemotron-Personas folder and run
   `python3 scripts/setup_data.py --venv-only`, OR run `python3 scripts/setup_data.py` for the 63MB lite pack.
3. Run `python3 -m unittest discover -s tests` and a 30-persona smoke test, then show me the result.
```

## How to use the 5 skills (Research Ladder)

Open the repo in **Claude Code**, **Codex**, or **Antigravity** (or invoke the deterministic CLI directly). Pick the skill that matches your question — or chain them from broad distribution down to deep interviews:

```
Mode 0 (Mandatory Gate)  init-study -> decision.json + hypotheses.json (falsify_if) + lint-guide
        │
        ├── Mode 1A  persona-research / persona-country-analysis   (10-country scan, real counts + subgroup splits)
        ├── Mode 1B  persona-lightsim                              (quota survey + 2-pass mean-field + divergence alerts)
        ├── Mode 2   persona-idi                                   (isolated 1:1 deep interviews + live chat mode)
        └── Mode 3   persona-fgi                                   (4-8 person focus group, blind pre-stance + shift debrief)
        │
        ▼
6-Gate Anti-Trap Audit -> Local SQLite Knowledge Pack (8 queries) -> Offline research_board.html
```

### 1. End-to-end decision-driven study (`persona-research`)

```
Read our product repo at ../my-app. Our decision is whether to launch with a
9,900 KRW per-trip fee or a 4,900 KRW/month subscription in Korea.
Use persona-research to lock decision + hypotheses (with falsify_if), lint the guide,
sample a stratified Korean quota panel (n=60, --full), run a quota survey, deepen
6 diverging personas with 1:1 IDIs, run the 6-gate audit, and render research_board.html.
```

### 2. Quota survey & lightweight 2-pass simulation (`persona-lightsim`)

```
Using this brief, run persona-lightsim on 100 Korean personas stratified by age (<35, 35-54, 55+).
Run Pass 1 batch judgments, check subgroup divergence alerts, run Pass 2 mean-field
opinion re-injection, distill reusable segment cards, build the local SQLite pack,
and run the 6-gate audit.
```

100 personas takes 4 independent batch calls per pass (25 per call), with deterministic aggregation, subgroup cross-tabs, and Simpson's paradox divergence detection (`>=20%p` or score delta `>=0.8`) in between.

### 3. Isolated 1:1 in-depth interviews & live chat (`persona-idi`)

```
Use persona-idi to prepare 6 isolated 26-column Korean dossiers (3 users + 3 domain staff)
for two-sides triangulation. Run 5-7 turn laddering interviews starting from their most recent
real experience, compare 3 alternatives only at the end, code quotes verbatim, and audit with 6-gates.
```

Want to interview a Nemotron persona **live yourself**?
- **In your coding agent:** *"Start a live IDI with `idi/packets/IDI-01.md` — stay strictly in character under `persona-respondent` rules and save the coded transcript when I say finish."*
- **In your terminal with a free local LLM (LM Studio / llama-server / Ollama):**
```bash
python3 .claude/skills/persona-lightsim/scripts/interview_harness.py live-idi \
  --packet _workspace/persona-study-demo/idi/packets/IDI-01.json \
  --out _workspace/persona-study-demo/idi/transcripts
```

### 4. Structured 4-8 person focus group (`persona-fgi`)

```
Use persona-fgi to assemble a heterogeneous 6-person panel from the sampled full profiles.
Lock blind pre-FGI stances (Round 0), run 3 neutral debate rounds with minority protection,
record individual post-FGI debriefs separating genuine_new_info from group_conformity,
and run the 6-gate audit.
```

### 5. Multi-country market scan (`persona-country-analysis`)

```
Map our audited product brief onto Korea, Japan, and USA at n=1000 each.
Run parallel blind country analysts with native-language keyword screening,
age/region subgroup cross-tabs, honest false-positive exclusions, 30+ close readings,
and an adversarial synthesis critic review.
```

## Running offline with a local LLM (zero API cost)

Every heavy loop can also run locally against any OpenAI-compatible server (**LM Studio**, **`llama-server`**, **Ollama**):

```bash
HARNESS=.claude/skills/persona-lightsim/scripts/interview_harness.py
python3 "$HARNESS" detect-local                                                    # auto-detect local server & model
python3 "$HARNESS" run-survey --study-dir <dir> --personas <jsonl> --batch-size 5  # local batch survey
python3 "$HARNESS" run-idi    --packet <dir>/idi/packets/IDI-01.json --out <dir>/idi/transcripts --turns 5
python3 "$HARNESS" live-idi   --packet <dir>/idi/packets/IDI-01.json --out <dir>/idi/transcripts
python3 "$HARNESS" run-fgi    --session <dir>/fgi/sessions/FGI-01.json --out <dir>/fgi/transcripts
```

## Deterministic CLI toolkit & 6-gate audit

All verification, sampling, aggregation, SQLite packaging, and board rendering run in pure deterministic Python (zero LLM calls):

```bash
SAMPLER=.claude/skills/persona-research/scripts/sample_personas.py
HARNESS=.claude/skills/persona-lightsim/scripts/interview_harness.py
AGG=.claude/skills/persona-lightsim/scripts/aggregate_judgments.py
PACK=.claude/skills/persona-lightsim/scripts/build_opencrab_pack.py

# 1) Initialize study workspace & lint interview guide + hypotheses
python3 "$HARNESS" init-study --study-dir _workspace/demo --study-id demo --decision "Launch pricing model?" --owner "PM"
python3 "$HARNESS" lint-guide --guide _workspace/demo/guide.json --hypotheses _workspace/demo/hypotheses.json

# 2) Sample with quota stratification & full 26 columns
data/.venv-personas/bin/python "$SAMPLER" --quota-spec _workspace/demo/quota.json --seed 42 --full --out _workspace/demo/personas

# 3) Prepare isolated IDI packets & FGI session
python3 "$HARNESS" prepare-idi --personas _workspace/demo/personas/demo.jsonl --guide _workspace/demo/guide.json --n 6 --out _workspace/demo/idi/packets
python3 "$HARNESS" prepare-fgi --personas _workspace/demo/personas/demo.jsonl --guide _workspace/demo/guide.json --size 6 --out _workspace/demo/fgi/sessions

# 4) Aggregate judgments with subgroup divergence alerts & convergence score
python3 "$AGG" --judgments _workspace/demo/judgments --pass-name pass1 --personas _workspace/demo/personas/demo.jsonl --hypotheses _workspace/demo/hypotheses.json --out _workspace/demo/aggregate

# 5) Run 6-gate anti-trap audit & render offline interactive HTML board
python3 "$HARNESS" audit        --study-dir _workspace/demo --personas _workspace/demo/personas/demo.jsonl
python3 "$HARNESS" render-board --study-dir _workspace/demo --personas _workspace/demo/personas/demo.jsonl

# 6) Build & query 100% local SQLite knowledge pack (8 built-in queries)
python3 "$PACK" build --brief _workspace/demo/brief.md --brief-id demo --study-dir _workspace/demo --pack _workspace/demo/persona_pack.sqlite3
python3 "$PACK" query --pack _workspace/demo/persona_pack.sqlite3 --q hypothesis_signals
```

Built-in SQLite queries (`--q`): `payment_segments`, `top_objections`, `card_evidence`, `hypothesis_signals`, `idi_codes`, `fgi_shifts`, `fact_checks`, `study_overview`.

## What's inside

| Component | Role |
|---|---|
| `.claude/skills/persona-research` | Unified Research Ladder orchestrator + `sample_personas.py` v2 (uniform / filtered / quota / `--full` 26-col) |
| `.claude/skills/persona-lightsim` | Quota survey & 2-pass simulation + `interview_harness.py`, `aggregate_judgments.py`, `build_opencrab_pack.py`, `local_llm.py` |
| `.claude/skills/persona-idi` | 1:1 isolated in-depth interviews, two-sides triangulation, and interactive live IDI |
| `.claude/skills/persona-fgi` | 4-8 person focus group with blind pre-stances, minority protection, and shift-driver debrief |
| `.claude/skills/persona-country-analysis` | Single-country native-language real-count screening + subgroup cross-tabs + 7-section report |
| `.claude/agents/persona-*` (8) | `brief-auditor`, `country-analyst`, `batch-judge`, `distiller`, `idi-interviewer`, `respondent`, `fgi-moderator`, `synthesis-critic` (all `model: inherit`) |
| `locales/{en,ko}/` + `scripts/set_language.py` | Source-of-truth English & Korean skill/agent docs (`python3 scripts/set_language.py en\|ko`) |
| `scripts/setup_data.py` | Optional 63MB lite pack downloader (sha256-verified) + `--venv-only` pyarrow venv creator |
| `tests/` | Declarative agent contract tests + full deterministic v2 harness unit & E2E tests |

## Example outputs

Unedited v2 / v2.1 Decision-Driven Research Ladder runs (each shipping `decision.json`, pre-sealed `hypotheses.json`, 2-pass judgments, subgroup divergence alerts, `6/6 PASS` audit report, queryable `persona_pack.sqlite3`, and offline `research_board.html`), plus Mode 1A 10-country market scans:

- [`examples/fandom-rp/`](examples/fandom-rp/) — **B2C cross-country launch & v2.1 Stage 2 Monetization Ladder** (Korea + USA, `n=100` quota panel, `-45%/base/+40%` price elasticity & 5 revenue models catching `30.3%` rewarded-ad churn + 4 IDIs)
- [`examples/en-daily-life/`](examples/en-daily-life/) — **English 3-country behavioral diary discovery & 9-app shootout** (USA + Singapore + India, `n=200`, solution-free 3-day diaries -> 9 rotated utility app briefs -> honest `0/9` pre-sealed rejection)
- [`examples/hso-v3/`](examples/hso-v3/) — **Full 4-Mode Research Ladder for an open-source devtool** (Korea + USA, `n=50` devs/infra/PMs, 2-pass survey + 4 bilingual IDIs + **6-person 5-round FGI** falsifying all 3 founder hypotheses at `92% no` -> `/doctor` plugin pivot)
- [`examples/corp-llm-billing/`](examples/corp-llm-billing/) — **B2B enterprise multi-stakeholder rank study** (Korea, `n=100` across Exec/Owner, Manager, IT/Dev, Office Staff; `52%` stance shift after heavy-agent API cost & ToS briefing + 5 multi-rank IDIs)
- [`examples/quest15/`](examples/quest15/) & [`examples/triproll/`](examples/triproll/) — Mode 1A 10-country × 1,000-persona native-language scans with adversarial synthesis critic verdicts
- [`examples/sample-personas.md`](examples/sample-personas.md) — exact deterministic reproduction commands for all quota and seed-42 samples

## Notes, limits, and attribution

- **Agreement is not fidelity:** Personas represent statistical population composition, not real behavioral logs. Every report and HTML board is labeled **"Synthetic Responses · Pre-Validation Hypotheses"** and requires a real-world user validation checklist before final decisions.
- **Methodology attribution:** The v2 Decision-based Synthetic Research upgrades (decision-first framing, quota stratification, IDI/FGI laddering, subgroup divergence defense, and 4 synthetic research trap guards) were inspired by practical methodology shared by MarketFitLab on conducting user research with the Nemotron-Personas-Korea dataset.
- **License:** Code is [MIT](LICENSE). Data is [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) from NVIDIA [Nemotron-Personas](https://huggingface.co/nvidia) (and derived lite pack [`dominicDK94/nemotron-personas-lite`](https://huggingface.co/datasets/dominicDK94/nemotron-personas-lite)).
