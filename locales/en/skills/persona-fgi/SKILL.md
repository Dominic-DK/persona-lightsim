---
name: persona-fgi
description: Structured 4-8 person Focus Group Interview (FGI) skill on untrimmed Nemotron-Personas panels. Bridges dialogue-free surveys (`persona-lightsim`) and heavy multi-agent network simulations through a 5-round anti-sycophancy protocol — blind pre-FGI stance recording -> 3 neutral discussion rounds (recent experience, fault-line pushback, alternative trade-offs) -> individual post-FGI debrief separating genuine argument-driven shifts from group conformity. Use for "run FGI", "focus group", "panel discussion simulation", or "persona debate".
---

# Focus Group Interview Skill (persona-fgi)

**Execution mode: Structured moderator + 4-8 person panel** — panel assembly, pre/post stance tracking, and conformity/convergence auditing are enforced deterministically by `.claude/skills/persona-lightsim/scripts/interview_harness.py`.

## Where FGI Sits on the Research Ladder

- **Batch Survey (`persona-lightsim`):** 100+ respondents, quantitative distributions and subgroup splits (no dialogue).
- **1:1 In-Depth Interview (`persona-idi`):** Deep personal context, private anxieties, laddering follow-ups (zero peer influence).
- **Focus Group (`persona-fgi`):** Low-cost capture of **emergent fault lines, pushback, trade-offs, and minimum consensus conditions** that only appear when 4-8 contrasting personas collide at the same table.

## Core Anti-Sycophancy Architecture

The biggest failure mode of multi-speaker LLM simulations is **sycophancy collapse** — everyone politely agreeing within two turns. This skill prevents it structurally:
1. **Round 0 — Blind Pre-FGI Stance:** Before anyone speaks, each seat records its initial stance (`yes|maybe|no`) and core concern without seeing any other panelist.
2. **Heterogeneous Panel (4-8 seats):** `prepare-fgi` spreads seats across quota segments, age bands, sex, and regions (override with `--idxs` only when intentionally testing a homogeneous group).
3. **Active Minority Protection (`persona-fgi-moderator`):** Whenever momentum tilts toward a majority view, the moderator explicitly invites contrasting seats to challenge it.
4. **Round 4 — Individual Post-FGI Debrief:** Each seat records `final_stance`, shift type (`none|softened|hardened|reversed`), and driver (`genuine_new_info|group_conformity|none`). If 100% of seats shift or conformity exceeds 50%, Gate 5 fires an automatic alert.

## Procedure

### Step 1: Assemble FGI Session Packet from Full Profiles
```bash
SCRIPTS=.claude/skills/persona-lightsim/scripts
python3 "$SCRIPTS/interview_harness.py" prepare-fgi \
  --personas <study_dir>/personas/<study>.jsonl \
  --guide <study_dir>/guide.json \
  --size 6 --session-id FGI-01 --topic "<discussion topic>" \
  --out <study_dir>/fgi/sessions
```
Outputs: `fgi/sessions/FGI-01.json` (full panel profiles + 5-round protocol + output schema) and `fgi/sessions/FGI-01.md`.

### Step 2: Run the 5-Round Protocol (Round 0 -> Rounds 1-3 -> Round 4)
Run in your host session with `persona-fgi-moderator` (`model: inherit`) or locally via LM Studio/`llama-server`/Ollama using `python3 "$SCRIPTS/interview_harness.py" run-fgi --session <study_dir>/fgi/sessions/FGI-01.json --out <study_dir>/fgi/transcripts`:
1. **Round 0 (Blind Pre-Stance):** Record `pre_stances` independently from each seat's profile.
2. **Round 1 (Recent Experience):** Without mentioning solutions, each seat (`P1..P6`) shares a concrete recent experience grounded in their occupation, region, and household context.
3. **Round 2 (Fault Lines & Pushback):** The moderator pairs two contrasting experiences and elicits direct reactions (`reacts_to: "P2"`).
4. **Round 3 (2-3 Alternative Trade-Offs & Stress Test):** Present 2-3 alternatives side-by-side to debate dealbreakers and minimum acceptable conditions.
5. **Round 4 (Post-FGI Individual Debrief):** Record `post_stances` with honest shift drivers, plus `emergent_fault_lines` and `consensus_conditions` in `fgi/transcripts/FGI-01.json`.

### Step 3: 6-Gate Audit + Local SQLite Pack + Interactive Board
```bash
python3 "$SCRIPTS/interview_harness.py" audit \
  --study-dir <study_dir> --personas <study_dir>/personas/<study>.jsonl
python3 "$SCRIPTS/build_opencrab_pack.py" build \
  --brief-id <slug> --study-dir <study_dir> --pack <study_dir>/persona_pack.sqlite3
python3 "$SCRIPTS/build_opencrab_pack.py" query --pack <study_dir>/persona_pack.sqlite3 --q fgi_shifts
python3 "$SCRIPTS/interview_harness.py" render-board \
  --study-dir <study_dir> --personas <study_dir>/personas/<study>.jsonl
```

## Error Handling & Quality Gates

| Condition | Action |
|---|---|
| Seat `persona_idx` or `persona_uuid` mismatch | Gate 1 FAIL — correct UUIDs from sample and re-audit |
| 100% stance shift or `group_conformity > 50%` | Gate 5 conformity alert — strengthen minority-pushback prompts and rerun or flag prominently |
| Inter-panel Jaccard `>= 0.35` (convergent phrasing) | Gate 4 convergence warning — differentiate register by age/occupation/region and flag for real validation |
| Request with `<4` panelists | Recommend switching to `persona-idi` instead of FGI |
