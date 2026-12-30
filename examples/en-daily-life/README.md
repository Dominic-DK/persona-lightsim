# Example Run: `en-daily-life` (v2 Multi-Country Behavioral Diary Discovery & 9-App Shootout)

> **Synthetic Responses · Pre-Validation Hypotheses (Agreement is not fidelity)** — Unedited `persona-lightsim` v2 discovery run (2026-12-29) on NVIDIA Nemotron-Personas USA, Singapore, and India (`n = 200`, full profiles).

## Study Overview

- **Decision question:** Which recurring everyday friction in English-speaking daily life (if any) clears a pre-sealed adoption bar strong enough to prototype first as a utility iPhone app ($2.99/month or $14.99 one-time, no ads)?
- **Sample (`quota.json`, `--seed 20261229 --full`):** `n = 200` across 11 quota segments in **USA (`n = 140`)**, **Singapore (`n = 30`)**, and **India (`n = 30`)** spanning ages 18-65+, shift workers, trades/drivers, office workers, singles, and married households.
- **Two-stage discovery architecture:**
  1. **Stage 1 — Solution-free 3-day behavioral diaries (`diary_protocol.md`, `diary/batch0..7.jsonl`):** Before mentioning any app idea, all 200 personas recounted 3 chronological days of routine habits, missed tasks, and workarounds.
  2. **Stage 1.5 — Pre-sealed clustering & position-bias control (`selection_rule.json`, `clusters.json`, `candidates.json`, `brief_b0..b7.md`):** Recurring frictions (`>= 10%` of personas across `>= 2` countries and `>= 5` quota segments) were distilled into 9 candidate utility concepts (`promises`, `shift_clash`, `sleep_stop`, `did_i`, `letters_scam`, `payday`, `headcount`, `eat`, `already_have`). Candidate order was rotated across `brief_b0.md` through `brief_b7.md` to prevent list-position bias.
  3. **Stage 2 — 2-pass shootout & 6-Gate Audit (`judge_protocol.md`, `aggregate/pass2_ranking.json`, `audit/audit_report.md`, `research_board.html`):** Evaluated all 9 candidates against "keeping today's way" (`shift_rate = 16%`, **6/6 Gates PASS**).

## Key Findings (Honest Negative Result)

- **All 9 candidates failed the pre-sealed pass gate (`score>=4` share `>= 30%`, top-choice `>= 8%`, `>= 2` countries at `>= 20%`):** Overall `yes` was only `14.0%` (`28/200`, below the `H1 >= 25%` bar), while `48.5%` chose `none` (keeping existing tools/habits).
- **Top relative signal:** `promises` (*"Said-I-would"* one-sentence verbal promise tracker) ranked #1 (`score>=4 = 8.5%`, `yes = 13`, `maybe = 19`, strongest among married 28-49 and 35-54 working adults at `15%`), followed by `sleep_stop` (`3.5%`) and `headcount` (`2.5%`).
- **Why status quo won:** Existing low-friction habits (Apple Reminders, sticky notes at reception desks, NurseGrid/WhatsApp group chats, manual bank apps) already covered most frictions without requiring manual data re-entry.

## Try It Locally (Zero API Cost)

```bash
# 1) Open the offline interactive board
open examples/en-daily-life/research_board.html

# 2) Query the local SQLite knowledge pack
PACK=.claude/skills/persona-lightsim/scripts/build_opencrab_pack.py
python3 "$PACK" query --pack examples/en-daily-life/persona_pack.sqlite3 --q study_overview
python3 "$PACK" query --pack examples/en-daily-life/persona_pack.sqlite3 --q hypothesis_signals

# 3) Reproduce the exact n=200 US+SG+IN quota sample
SAMPLER=.claude/skills/persona-research/scripts/sample_personas.py
uv run --with pyarrow python3 "$SAMPLER" \
  --quota-spec examples/en-daily-life/quota.json --seed 20261229 --full --out /tmp/en-daily-life-personas
```
