---
name: persona-research
description: Decision- and hypothesis-driven synthetic user research orchestrator v2 on NVIDIA Nemotron-Personas datasets (bring-your-own full 26-column datasets or the 63MB lite pack). Coordinates the full Research Ladder — Mode 1 country screening / quota survey, Mode 2 isolated 1:1 in-depth interviews (IDI), and Mode 3 4-8 person focus groups (FGI) — with deterministic 6-gate anti-trap auditing, local SQLite knowledge packs, and an offline interactive board. Use for persona research design, cross-market analysis, willingness-to-pay reading, segment quantification, or hypothesis testing.
---

# Unified Persona Research Orchestrator v2 (persona-research)

- **Data home:** `data/nemotron-personas-*` at the repository root (override with `NEMOTRON_PERSONAS_BASE` to point at your own downloaded NVIDIA Nemotron-Personas datasets)
- **Python runner:** `data/.venv-personas/bin/python` or `uv run --with pyarrow python3`
- **Workspace & outputs:** `_workspace/` and `docs/research/` are always relative to the current working directory (CWD).

## Research Ladder (The Question Determines the Mode)

Every study starts with **"Decision to make -> Pre-sealed hypotheses (with falsification lines) -> Stakeholder map"**, then selects or chains the modes that fit the question:

| Mode | When to use | Skill / Tools |
|---|---|---|
| **Mode 0 (Mandatory gate)** | Decision question, hypotheses (`H1..Hn`) with `falsify_if`, stakeholder map (explicitly separating real-research-only groups), non-leading guide lint | `interview_harness.py init-study` + `lint-guide` + `persona-brief-auditor` |
| **Mode 1A (Country screening)** | Multi-country market comparison, native-language keyword real counts + subgroup splits + close reading of 30+ personas | `persona-country-analysis` + parallel `persona-country-analyst` fan-out |
| **Mode 1B (Quota survey / LightSim)** | Stratified quota panel closed-question distribution, subgroup divergence alerts (`55+` vs `<55`, etc.), 2-pass mean-field opinion re-injection | `persona-lightsim` + `persona-batch-judge` + `aggregate_judgments.py` v2 |
| **Mode 2 (1:1 In-Depth Interviews — IDI)** | Why users get stuck, confusing terms, two-sides stakeholder triangulation, live follow-up probing | `persona-idi` + `persona-idi-interviewer` + `persona-respondent` |
| **Mode 3 (4-8 Person Focus Group — FGI)** | Emergent fault lines, pushback, trade-offs, minimum consensus conditions, and pre/post stance shifts | `persona-fgi` + `persona-fgi-moderator` |

## Unified Workspace Contract

```
_workspace/persona-study-{product-slug}/
├── decision.json / hypotheses.json / stakeholders.json / guide.json / fact_check.json
├── brief.md                              # Audited factual brief
├── personas/{study}.jsonl (+ sample_manifest.json)
├── reports/{country}.md                  # When Mode 1A is used
├── judgments/ + aggregate/               # When Mode 1B is used
├── idi/packets/ + idi/transcripts/       # When Mode 2 is used
├── fgi/sessions/ + fgi/transcripts/      # When Mode 3 is used
├── audit/audit_report.json / .md         # 6-gate anti-trap audit
├── cards.json + persona_pack.sqlite3     # Reusable local SQLite knowledge pack
└── research_board.html                   # Offline interactive research command board
```

## Phase 0: Lock Decision, Hypotheses, and Stakeholders (Never Skip)

1. Write the **Decision** in one concrete sentence (not "what are we curious about", but "what decision changes based on this result").
2. For each hypothesis `H1..Hn`, lock: (a) target group, (b) closed question ("how many") + open question ("why/how"), and (c) **pre-sealed falsification condition (`falsify_if`)**.
3. In `stakeholders.json`, separate synthetic-eligible segments from **groups that require real-world research** (e.g., external platform policy teams, auditors, ultra-rare niche specialists).
4. Run `interview_harness.py lint-guide` to pass all 4 guide rules: recent concrete experience opener, solution presented last alongside 2-3 alternatives, zero leading phrasing, and explicit `falsify_if` on every hypothesis.

## Phase 1: Factual Brief Audit

Draft `brief.md` from actual product code or policy documents and audit it with `persona-brief-auditor`. Strip unverified claims or tag them `[Assumption]`.

## Phase 2: Deterministic Sampling (`sample_personas.py` v2)

```bash
SAMPLER=.claude/skills/persona-research/scripts/sample_personas.py
# Quota-stratified + full 26-column untrimmed sampling (recommended with NVIDIA originals)
uv run --with pyarrow python3 "$SAMPLER" \
  --quota-spec _workspace/persona-study-<id>/quota.json --seed 42 --full \
  --out _workspace/persona-study-<id>/personas

# Uniform multi-country sampling (works identically on lite pack or full NVIDIA datasets)
uv run --with pyarrow python3 "$SAMPLER" \
  --n 1000 --seed 42 --out _workspace/persona-study-<id>/personas
```
Any quota segment with `shortfall > 0` in `sample_manifest.json` is automatically flagged as "insufficient synthetic pool -> supplement with real-world research".

## Phase 3: Execute Selected Modes (Survey -> IDI / FGI Deepening Recommended)

- **Single-country deep study:** Mode 1B (`persona-lightsim` quota survey) -> inspect subgroup divergences & counter-examples -> Mode 2 (`persona-idi` 6-10 isolated interviews + two-sides triangulation) -> optionally Mode 3 (`persona-fgi` 1-2 sessions).
- **Cross-market scan:** Mode 1A (`persona-country-analyst` parallel blind fan-out per country) -> deepen top 1-2 target markets with Mode 2 (`persona-idi`).

## Phase 4: Public Fact-Check + 6-Gate Audit + Adversarial Critic

1. Verify external factual claims raised by synthetic respondents against public sources in `fact_check.json` (`verified | partial | unverifiable | contradicted`).
2. Run `interview_harness.py audit` to enforce all 6 deterministic gates (UUID grounding, verbatim quote grounding, subgroup divergence, model convergence, survey-vs-qualitative gap, epistemic/fact-check).
3. Have `persona-synthesis-critic` adversarially audit the synthesis draft and 6-gate report before finalizing.

## Phase 5: Decision Delta + Real-World Validation Plan + Board & Pack

The final report (`docs/research/persona-{product}-{YYYY-MM}.md`) and `research_board.html` must always include:
1. Top fixed banner: **"Synthetic Responses · Pre-Validation Hypotheses (Agreement is not fidelity)"**
2. **Per-hypothesis signal summary** (`SUPPORT_SIGNAL | CONDITIONAL_SIGNAL | COUNTER_SIGNAL` — never state as proven fact)
3. **Decision Delta:** pre-study default decision -> post-study candidate decision (pre-validation)
4. **What synthetic research gave us vs. what it cannot tell us**
5. **5-6 concrete real-world user validation actions** before committing to the decision (who, how, linked hypothesis)
