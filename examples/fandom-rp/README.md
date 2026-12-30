# Example Run: `fandom-rp` (v2.1 Cross-Country Launch + Stage 2 Monetization Ladder)

> **Synthetic Responses · Pre-Validation Hypotheses (Agreement is not fidelity)** — Unedited `persona-lightsim` v2.1 run (2026-12-22) on NVIDIA Nemotron-Personas Korea (26 columns) and USA (23 columns).

## Study Overview

- **Decision question:** Should we launch a timeline-based fandom role-playing SNS across Korea and the US for ages 19-40, include the 34-40 adult cohort as a high-ARPU target, and ship with rewarded ads, non-expiring micro-credits, monthly subscription, or a lifetime core pass?
- **Sample (`quota.json`, `--seed 42 --full`):** `n = 100` (Korea 50 + USA 50 across 8 quota segments: `19-26`, `27-33`, `34-40` subculture/fandom cohorts at 14 each per country, plus `19-40` general control cohorts at 8 each).
- **Pipeline stages executed:**
  1. **Mode 0:** `decision.json`, `hypotheses.json` (5 pre-sealed `falsify_if` rules), `guide.json` + `audit/guide_lint.json` (`0` errors), `fact_check.json`, `brief.md`.
  2. **Mode 1B:** 2-pass quota survey (`judgments/pass1_batch1..4.jsonl`, `pass2_batch1..4.jsonl`, `shift_rate = 20%`, 6 subgroup divergence alerts).
  3. **v2.1 Stage 2 Monetization Ladder:** `monetization_config.json` -> `stage2_monetization/` (`n = 33` active/interested cohort, `-45% / base / +40%` price elasticity + 5 monetization models + Exact McNemar `p` + Stage 3 IDI target selection).
  4. **Mode 2 Isolated 1:1 IDI:** `idi/packets/IDI-01..04.{json,md}` and `idi/transcripts/IDI-01..04.json` (Korean and US respondents, `55/55` verbatim quotes grounded).
  5. **Mode 6:** `cards.json` (6 segment cards), **6-Gate Audit (`6/6 PASS`)**, `persona_pack.sqlite3`, `research_board.html`, and `final_report.md`.

## Key Findings

- **Subgroup divergence hidden by global mean:** Overall `yes + maybe` was `33.0%` (`H1 < 50%` falsified), hiding a **37.7%p sex split** in Korea (`59.1%` female vs `21.4%` male) and an age/ARPU split where 34-40 adult fandom adopted less often (`28.6%`) but converted to cash at 2.5-3x higher ticket size once interested.
- **Stage 2 Monetization Ladder caught rewarded-ad backfire:** Default 30-second rewarded ads triggered **30.3% brand-damage churn** (breaching the pre-sealed `< 25%` safety gate in `H5`), whereas lowering the lifetime core pass by `-45%` (`59,000 -> 32,000 KRW`) lifted purchase intent from `12.1%` to `30.3%` (`+35.6%` revenue index) alongside non-expiring `4,900 KRW` story-gem micro-credits (`21.2%`).

## Try It Locally (Zero API Cost)

```bash
# 1) Open the self-contained offline interactive board
open examples/fandom-rp/research_board.html

# 2) Query the local SQLite knowledge pack
PACK=.claude/skills/persona-lightsim/scripts/build_opencrab_pack.py
python3 "$PACK" query --pack examples/fandom-rp/persona_pack.sqlite3 --q study_overview
python3 "$PACK" query --pack examples/fandom-rp/persona_pack.sqlite3 --q hypothesis_signals
python3 "$PACK" query --pack examples/fandom-rp/persona_pack.sqlite3 --q idi_codes

# 3) Re-verify the non-leading interview guide lint
HARNESS=.claude/skills/persona-lightsim/scripts/interview_harness.py
python3 "$HARNESS" lint-guide \
  --guide examples/fandom-rp/guide.json \
  --hypotheses examples/fandom-rp/hypotheses.json

# 4) Reproduce the exact n=100 KR+US quota sample (requires NVIDIA Korea & USA datasets)
SAMPLER=.claude/skills/persona-research/scripts/sample_personas.py
uv run --with pyarrow python3 "$SAMPLER" \
  --quota-spec examples/fandom-rp/quota.json --seed 42 --full --out /tmp/fandom-rp-personas
```
