# Example Run: `corp-llm-billing` (v2 B2B Multi-Stakeholder Rank-Stratified Study)

> **Synthetic Responses · Pre-Validation Hypotheses (Agreement is not fidelity)** — Unedited `persona-lightsim` v2 B2B multi-stakeholder run (2026-12-23) on NVIDIA Nemotron-Personas Korea (`n = 100`, full 26-column profiles).

## Study Overview

- **Decision question:** Across 4 corporate ranks in Korean organizations (Executives/Owners, Department Managers, IT/Developers, and Office Staff), how does enterprise LLM adoption preference (Seat Subscription vs Token API vs Self-Hosted On-Prem vs Hybrid) shift once decision-makers are briefed on heavy-agent API token cost spikes and subscription Terms-of-Service (ToS) sharing/serving restrictions?
- **Sample (`quota.json`, `--seed 20261223 --full`):** `n = 100` stratified evenly across 4 organizational stakeholder tiers (`exec_owner` 25, `dept_manager` 25, `it_dev` 25, `office_staff` 25).
- **Pipeline stages executed:**
  1. **Mode 0:** `decision.json`, `hypotheses.json` (4 pre-sealed `falsify_if` rules), `stakeholders.json`, `guide.json` + `audit/guide_lint.json` (`0` errors), `fact_check.json` (6 external market baselines), `brief.md`.
  2. **Mode 1B:** 2-pass quota survey (`judgments/pass1_batch1..4.jsonl`, `pass2_batch1..4.jsonl`, **`shift_rate = 52%`**, 5 subgroup divergence alerts).
  3. **Mode 2 Multi-Rank 1:1 IDIs:** `idi/packets/IDI-01..05.{json,md}` and `idi/transcripts/IDI-01..05.json` (`81/81` verbatim quotes grounded across executive, manager, and IT respondents, `IDI Jaccard = 0.0855`).
  4. **Mode 6:** `cards.json`, **6-Gate Audit (`6/6 PASS`, 0 UUID or quote errors)**, `persona_pack.sqlite3`, and `research_board.html`.

## Key Findings

- **84% executive awareness gap -> 52% stance shift, but NOT toward pure API:** Before briefing, 84% of executives/owners were unaware of both heavy-agent API cost variance and personal-seat backend/sharing ToS violations. After factual briefing, pure company-wide token API actually *shrank* (`7 -> 5` overall; executives `2 -> 1`, `H1` falsified) due to uncapped variable-budget fear.
- **Polarization into Hybrid Seat + Capped API vs Defensive Hold:** Shadow personal subscriptions collapsed (`17 -> 3`), splitting into **Hybrid separation (`16 -> 25`; team/enterprise fixed seats for daily copilot use + hard-capped API only for automation)**, **Enterprise fixed-seat plans (`23 -> 24`)**, and **Defensive hold/block (`37 -> 43`)**.
- **62.3%p age & 32.0%p rank divergence:** `<35` adoption/interest reached `82.3%` vs `20.0%` among `55+` (`score` gap `3.0` vs `1.6`), and `it_dev` (`72.0%`) diverged by `32.0%p` from `office_staff` (`40.0%`).

## Try It Locally (Zero API Cost)

```bash
# 1) Open the offline interactive board
open examples/corp-llm-billing/research_board.html

# 2) Query multi-rank segments, objections, and 81 coded IDI quotes
PACK=.claude/skills/persona-lightsim/scripts/build_opencrab_pack.py
python3 "$PACK" query --pack examples/corp-llm-billing/persona_pack.sqlite3 --q payment_segments
python3 "$PACK" query --pack examples/corp-llm-billing/persona_pack.sqlite3 --q top_objections
python3 "$PACK" query --pack examples/corp-llm-billing/persona_pack.sqlite3 --q idi_codes
python3 "$PACK" query --pack examples/corp-llm-billing/persona_pack.sqlite3 --q fact_checks
```
