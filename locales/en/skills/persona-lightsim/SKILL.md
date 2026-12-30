---
name: persona-lightsim
description: Decision- and hypothesis-driven lightweight persona simulation v2 — quota-stratified sampling -> non-leading guide lint -> batch judgment (25/call, grounded UUIDs) -> deterministic subgroup cross-tabs, Simpson's paradox alerts, and model convergence checks -> 2-pass mean-field opinion re-injection -> segment card distillation -> 6-gate anti-trap audit -> 100% local SQLite knowledge pack and offline interactive HTML board. Use for dialogue-free persona reaction simulation, quota surveys, card distillation, or local pack builds. Use `persona-idi` for 1:1 in-depth interviews and `persona-fgi` for 4-8 person focus groups.
---

# Lightweight Persona Simulation v2 (persona-lightsim)

**Execution mode: Independent subagent fan-out** (batch judgment and distillation run without inter-worker chat; quota sampling, guide linting, aggregation, 6-gate auditing, SQLite pack building, and board rendering are deterministic Python scripts).

Data defaults to `data/nemotron-personas-*` at the repository root and can be pointed at your own downloaded NVIDIA Nemotron-Personas datasets via `NEMOTRON_PERSONAS_BASE`. Workspaces are relative to CWD.

**Runtime policy (subscription-neutral · 100% local pack):**
- Runs on your active host coding-agent session model (`model: inherit` — Claude Code, Codex, Antigravity, etc.) with no hardcoded proprietary model tiers.
- For high-volume or offline runs, `interview_harness.py run-survey` runs directly against any OpenAI-compatible local LLM (LM Studio, `llama-server`, Ollama) auto-detected via `detect-local`.
- The knowledge pack (`persona_pack.sqlite3` + `_nodes.json`) is a **100% local SQLite store** with zero external servers or billing calls.

## Key Upgrades in v2 (Decision-based Synthetic Research)

1. **Decision & hypotheses first, brief second:** Never start by pitching a brief and asking "would you buy?". Lock `decision.json` and `hypotheses.json` (with pre-sealed `falsify_if`) first, then audit factual claims and question bias via `persona-brief-auditor`.
2. **Quota stratification over naive random draws:** Unfiltered random samples are often 60-70% indifferent, washing out niche segment signal. Use `--quota-spec quota.json` to sample by stakeholder, age, occupation, housing, or regex criteria, and explicitly route shortfall segments to real-world research.
3. **Subgroup distributions over global averages:** A global average hides sharp splits across age, region, or segment (`Agreement is not fidelity`). `aggregate_judgments.py` v2 computes cross-tabs by age band (`<35`/`35-54`/`55+`), sex, region, and quota segment and fires automatic divergence alerts (`>=20%p` or score delta `>=0.8`).
4. **Deterministic 6-gate anti-trap audit:** `interview_harness.py audit` mechanically checks UUID/idx grounding (0 fabricated IDs), verbatim quote grounding, model convergence (Jaccard / repeated 3-grams), survey-vs-qualitative gaps, and fact-check coverage. Every artifact carries the **"Synthetic Responses · Pre-Validation Hypotheses"** banner.

## Pipeline

Workspace: `_workspace/persona-study-{slug}/`

```
decision.json / hypotheses.json / stakeholders.json / guide.json / fact_check.json
brief.md                              # Audited factual brief
personas/{study}.jsonl (+ sample_manifest.json)
slices/batch{i}.jsonl                 # 25-persona slices (with idx + uuid)
judgments/pass1_batch{i}.jsonl
aggregate/pass1_aggregate.json / pass1_opinion_summary.md
judgments/pass2_batch{i}.jsonl
aggregate/pass2_aggregate.json
cards.json                            # Immutable/mutable split persona cards
audit/audit_report.json / audit_report.md
persona_pack.sqlite3 (+ _nodes.json)
research_board.html                   # Offline interactive research board
```

### Step 0: Lock Decision & Hypotheses + Lint Guide
```bash
SCRIPTS=.claude/skills/persona-lightsim/scripts
python3 "$SCRIPTS/interview_harness.py" init-study \
  --study-dir <run dir> --study-id <slug> --decision "<decision to make>" --owner "<owner>"
# After editing decision.json, hypotheses.json, stakeholders.json, guide.json:
python3 "$SCRIPTS/interview_harness.py" lint-guide \
  --guide <run dir>/guide.json --hypotheses <run dir>/hypotheses.json
```
Do not proceed to Step 1 until `lint-guide` passes (recent experience opener, >=2 alternatives, zero leading phrasing, every hypothesis has `falsify_if`).

### Step 1: Quota or Uniform Sampling + Slicing
```bash
SAMPLER=.claude/skills/persona-research/scripts/sample_personas.py
# Quota-stratified + full 26-column untrimmed (recommended with NVIDIA full data)
uv run --with pyarrow python3 "$SAMPLER" \
  --quota-spec <run dir>/quota.json --seed <seed> --full --out <run dir>/personas

# Uniform random sampling (works on both lite pack and full NVIDIA data)
uv run --with pyarrow python3 "$SAMPLER" \
  --countries korea --n 100 --seed <seed> --out <run dir>/personas
```
Each output line carries `idx`, `uuid`, `persona_name`, and `quota_segment`. Split into 25-row slices (`slices/batch{i}.jsonl`).

### Step 2: Batch Judgment (Pass 1 — Closed-Question Quantitative Screening)
Spawn one `persona-batch-judge` per slice in parallel. Required JSONL schema per line:
```json
{
  "idx": 0,
  "uuid": "exact uuid copied from sample",
  "adoption": "yes|maybe|no",
  "payment": "lifetime|monthly|free_ads|paid|freemium|none",
  "score": 1,
  "preferred_solution": "alternative label (optional)",
  "awareness": "prior awareness state (optional)",
  "reason": "1 sentence citing concrete attributes from the persona text",
  "objection": "1 sentence or null",
  "segment": "short label"
}
```
Rules: never alter or fabricate `idx`/`uuid`, never invent unstated product features, enforce `adoption == "no" -> payment == "none"`, allow realistic indifference (no forced optimism), and drop zero rows.

### Step 3: Deterministic Aggregation + Subgroup Divergence + Hypothesis Signals (0 LLM Calls)
```bash
python3 "$SCRIPTS/aggregate_judgments.py" \
  --judgments <run dir>/judgments --pass-name pass1 \
  --personas <run dir>/personas/<study>.jsonl \
  --hypotheses <run dir>/hypotheses.json \
  --out <run dir>/aggregate --expected-n <N>
```
Gate thresholds: **100% schema validity (`--max-missing-rate 0.0` default)**, **0 missing responses**, **0 duplicate `idx` or `uuid` rows**, and **0 missing/mismatched/fabricated UUIDs**. Output separates `intent_vs_real_conversion` (`synthetic_stated_intent` vs `observed_real_conversion: UNMEASURED`). `pass1_opinion_summary.md` provides a neutral distribution summary for Pass 2.

### Step 4: Mean-Field Opinion Re-Injection (Pass 2)
Re-judge the same slices with `pass1_opinion_summary.md` attached. Add `"opinion_shift": "none|softened|hardened"` and `"shift_reason"`. If shift rate is 0% or 100%, check the prompt framing and rerun once.

### Step 5: Qualitative Deepening (Recommended: `persona-idi` / `persona-fgi`)
Hand off diverging subgroups (e.g., `55+` vs `<55`) or counter-example personas directly to `persona-idi` (1:1 in-depth interviews) or `persona-fgi` (4-8 person focus groups) to uncover why they responded that way.

### Step 6: Card Distillation + 6-Gate Audit + Local SQLite Pack + Board
```bash
# 1) Distill cards.json via persona-distiller (strict immutable/mutable split + grounded UUIDs)
# 2) Run 6-gate anti-trap audit
python3 "$SCRIPTS/interview_harness.py" audit \
  --study-dir <run dir> --personas <run dir>/personas/<study>.jsonl

# 3) Build & query local SQLite knowledge pack
python3 "$SCRIPTS/build_opencrab_pack.py" build \
  --cards <run dir>/cards.json --brief <run dir>/brief.md \
  --brief-id <slug> --study-dir <run dir> --pack <run dir>/persona_pack.sqlite3
python3 "$SCRIPTS/build_opencrab_pack.py" query --pack <run dir>/persona_pack.sqlite3 --q payment_segments
python3 "$SCRIPTS/build_opencrab_pack.py" query --pack <run dir>/persona_pack.sqlite3 --q hypothesis_signals

# 4) Render offline interactive HTML board
python3 "$SCRIPTS/interview_harness.py" render-board \
  --study-dir <run dir> --personas <run dir>/personas/<study>.jsonl
```

## Error Handling

| Condition | Action |
|---|---|
| Guide lint FAIL | Fix leading language, premature pitch, or missing `falsify_if` and re-lint before judging |
| Any missing/mismatched/fabricated `uuid`, missing response, or duplicate `idx`/`uuid` (`>=1`) | Immediate FAIL — discard batch and rerun with exact 1:1 source `idx` and `uuid` |
| Synthetic WTP / price-test `p`-value reported | Always record synthetic stated intent separately from `observed_real_conversion` (`UNMEASURED` until real market test); never treat synthetic McNemar `p` as real market statistical significance |
| Model convergence warning (`convergence.warning=true`) | Surface prominently in report/board and prioritize for real user interviews |
| Subgroup divergence alert fired | Never quote global mean alone — report split axes and follow up with `persona-idi` |
| Pass 2 shift rate 0% or 100% | Inspect neutral framing of opinion summary, rerun once, and flag if persistent |

## Stage 2 (v2.1): Monetization Elasticity & Model-Fit Ladder (`scripts/monetization_ladder.py`)

After Stage 1 Pass 2 equilibrium identifies active users and free-tier cannibalization, run a paired Stage 2 stress-test across **3 price points** (Low discounted / Base / High premium with quality proof) and **5 monetization models** (`free_rewarded_ad`, `micro_credit`, `subscription`, `lifetime`, `free_only`/`reject`):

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

Outputs include relative synthetic WTP elasticity indices, rewarded-ad viral vs brand-damage churn (`churn_brand_damage`), free-limit paradox rate (`free_limit_paradox`), within-model paired prompt sensitivity (`Exact two-sided McNemar p`, explicitly flagged `is_real_market_significance: false`), a separated `intent_vs_real_conversion` ledger, and `stage3_idi_recommended_idxs` for Stage 3 isolated `persona-idi`.
