# Example Run: `hso-v3` (v2 Full 4-Mode Research Ladder: Survey + 1:1 IDI + 6-Person FGI)

> **Synthetic Responses · Pre-Validation Hypotheses (Agreement is not fidelity)** — Unedited `persona-lightsim` v2 full-ladder run (2026-12-21) on NVIDIA Nemotron-Personas Korea and USA (`n = 50`, full 26-column profiles).

## Study Overview

- **Decision question:** Should an open-source multi-agent harness diagnostic tool (`HSO v3.0`) be promoted to general developers in its current form (5-dimensional ontology terminology + manual `git clone` Python CLI scanner), or repackaged as a zero-jargon one-click `/doctor` plugin while reserving the ontology spec for multi-CLI infrastructure leads?
- **Sample (`quota.json`, `--seed 42 --full`):** `n = 50` across 4 developer/IT segments (`kr_app_dev` 15, `kr_ai_infra_lead` 15, `kr_pm_solo_maker` 10, `us_swe_architect` 10).
- **Full 4-Mode Research Ladder executed:**
  1. **Mode 0:** `decision.json`, `hypotheses.json` (3 pre-sealed `falsify_if` rules), `guide.json`, `fact_check.json`, `brief.md`.
  2. **Mode 1B:** 2-pass quota survey (`judgments/pass1_batch0..1.jsonl`, `pass2_batch0..1.jsonl`, `shift_rate = 32%`).
  3. **Mode 2 Isolated 1:1 IDI:** `idi/packets/IDI-01..04.{json,md}` and `idi/transcripts/IDI-01..04.json` (3 Korean respondents + 1 US English respondent, `56/56` verbatim quotes grounded, `IDI Jaccard = 0.0622`).
  4. **Mode 3 Structured 6-Person Focus Group (`persona-fgi`):** `fgi/sessions/FGI-01.{json,md}` and `fgi/transcripts/FGI-01.json` (Round 0 blind pre-stances -> 3 moderated debate rounds with minority protection -> Round 4 post-FGI debrief separating `genuine_new_info` from `group_conformity`, **`0` conformity alerts**, `FGI Jaccard = 0.0313`).
  5. **Mode 6:** `cards.json`, **6-Gate Audit (`6/6 PASS`, 28 UUID refs verified, 0 errors)**, `persona_pack.sqlite3`, `research_board.html`, and `report.md`.

## Key Findings (Anti-Sycophancy Hypothesis Falsification)

- **All 3 founder hypotheses were falsified (`COUNTER_SIGNAL`):** Pass 2 adoption was `yes = 2.0% (1/50)`, `maybe = 6.0% (3/50)`, `no = 92.0% (46/50)`. Only `2.0%` preferred the ontology-heavy manual CLI (`alt_a_ontology_cli`), versus `72.0%` keeping status quo (`alt_c_manual_status_quo`) and `26.0%` preferring a zero-jargon `/doctor` plugin (`alt_b_oneclick_plugin`).
- **Why IDI + FGI mattered:** Quantitative survey numbers alone showed rejection; the 4 IDIs and 6-person FGI isolated the exact structural blockers (most enterprise/regional devs run a single Windows IDE rather than 3 concurrent macOS coding CLIs, and coordinate labels like `V1-V5`/`C1-C7` caused immediate bounce) while identifying the minimum viable pivot (`brew`/`pipx` + `/doctor` symptom-only UX + Windows/Linux support).

## Try It Locally (Zero API Cost)

```bash
# 1) Open the offline interactive board
open examples/hso-v3/research_board.html

# 2) Query Survey + IDI + FGI + FactChecks from the local SQLite pack
PACK=.claude/skills/persona-lightsim/scripts/build_opencrab_pack.py
python3 "$PACK" query --pack examples/hso-v3/persona_pack.sqlite3 --q study_overview
python3 "$PACK" query --pack examples/hso-v3/persona_pack.sqlite3 --q idi_codes
python3 "$PACK" query --pack examples/hso-v3/persona_pack.sqlite3 --q fgi_shifts

# 3) Interview one of the isolated persona packets live with a local LLM (LM Studio / Ollama)
HARNESS=.claude/skills/persona-lightsim/scripts/interview_harness.py
python3 "$HARNESS" live-idi --packet examples/hso-v3/idi/packets/IDI-01.json --out /tmp/hso-live-idi
```
