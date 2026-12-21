---
name: persona-idi
description: 1:1 In-Depth Interview (IDI) skill on untrimmed 26-column Nemotron-Personas profiles. Enforces strict 1-persona-1-isolated-context execution, non-leading recent-experience openers, 2-3 solution alternative comparisons, adaptive laddering follow-ups (5-7 turns), two-sides stakeholder triangulation, interactive live interview mode, inline qualitative coding, and deterministic 6-gate UUID/convergence auditing. Use for "run IDI", "in-depth interviews", "1:1 persona interview", "live persona interview", or "two-sides stakeholder interview".
---

# 1:1 In-Depth Interview Skill (persona-idi)

**Execution mode: Isolated interviewer/respondent pair or live conversation** — every respondent answers in a **strictly isolated context** (never seeing other respondents' answers or study hypotheses). Packet generation, guide linting, 6-gate auditing, and board rendering are handled deterministically by `.claude/skills/persona-lightsim/scripts/interview_harness.py`.

## Why IDI Matters (What Surveys Cannot Catch)

Batch surveys (`persona-lightsim`) measure "how many?" (distribution), whereas **"when did they first notice, which word confused them, and why did they hesitate at the final button?"** only emerges through open laddering follow-ups. IDI is especially valuable for surfacing anxieties and contradictions hidden by social desirability in closed surveys.

## Four Non-Negotiable Interview Rules (Enforced by Lint & Audit)

1. **Open with a concrete recent experience:** Never start with "What do you think of this feature?". Start with "The last time you dealt with this situation, when, where, and how did it start?"
2. **Present solutions last, alongside 2-3 alternatives:** Only after thoroughly exploring the problem, present 2-3 competing options side-by-side and probe dealbreakers and adoption conditions.
3. **Two-Sides Triangulation:** Ask both sides of an interaction (e.g., end-user and provider/staff) about the exact same friction moment **neutrally**.
4. **Zero leading questions:** Never quote one group's complaint and ask "Do you agree?" (causes 100% sycophancy collapse). Explicitly allow pushback, indifference, and "I don't know / never experienced that."

## Procedure

### Step 1: Lint Decision, Hypotheses, and Interview Guide
```bash
SCRIPTS=.claude/skills/persona-lightsim/scripts
python3 "$SCRIPTS/interview_harness.py" lint-guide \
  --guide <study_dir>/guide.json --hypotheses <study_dir>/hypotheses.json
```
Do not start interviews until `lint-guide` passes.

### Step 2: Sample Full 26-Column Profiles + Generate Isolated Dossiers
For deep interviews, sample with `--full` from NVIDIA's untrimmed 26-column Nemotron-Personas datasets (family, housing, travel, culinary, hobbies, occupation, cultural background). The 15-column lite pack also runs cleanly, though with shallower narrative detail.
```bash
SAMPLER=.claude/skills/persona-research/scripts/sample_personas.py
uv run --with pyarrow python3 "$SAMPLER" \
  --quota-spec <study_dir>/quota.json --seed 42 --full --out <study_dir>/personas

python3 "$SCRIPTS/interview_harness.py" prepare-idi \
  --personas <study_dir>/personas/<study>.jsonl \
  --guide <study_dir>/guide.json --n 8 --out <study_dir>/idi/packets
```
To interview specific counter-examples or outliers, pass `--idxs 3,14,27,51`.

### Step 3: Choose Execution Mode (Automated Multi-Turn IDI vs. Live IDI)

#### Mode A — Automated Multi-Turn IDI (Parallel Isolated Runs, 5-7 Turns)
Run each interviewee in an isolated context:
- **Respondent (`persona-respondent`):** Reads only its own `idi/packets/IDI-XX.json`. Never sees other transcripts or study hypotheses. Does not fill gaps outside the profile ("I don't know / haven't tried that" is encouraged).
- **Interviewer (`persona-idi-interviewer`):** Picks up concrete nouns, emotions, workarounds, and confusion from the respondent's last turn and ladders deeper. Saves `idi/transcripts/IDI-XX.json` with inline qualitative codes (`code`, `opportunity`, `caution`, `gap`) and `stance_summary`.

#### Mode B — Live Interactive IDI (You Ask Follow-Up Questions Directly)
Choose between two live paths:
1. **Host coding-agent session:** Open `idi/packets/IDI-XX.md` (profile + `uuid`), let the user ask turn-by-turn follow-ups answered under `persona-respondent` rules, and save a coded transcript to `idi/transcripts/IDI-LIVE-XX.json` on exit.
2. **Local terminal mode (LM Studio / `llama-server` / Ollama — zero API cost):**
```bash
python3 "$SCRIPTS/interview_harness.py" live-idi \
  --packet <study_dir>/idi/packets/IDI-01.json --out <study_dir>/idi/transcripts
# Automated local multi-turn IDI is also supported:
python3 "$SCRIPTS/interview_harness.py" run-idi \
  --packet <study_dir>/idi/packets/IDI-01.json --out <study_dir>/idi/transcripts --turns 5
```

### Step 4: Two-Sides Synthesis + Customer Journey + 6-Gate Audit + Board
1. Place opposing stakeholder transcripts side-by-side to map **two views of the same moment** and the **6-stage journey** (trigger -> first awareness -> search -> action -> wait/rework -> completion).
2. Verify external factual claims against public sources in `fact_check.json` (`verified | partial | unverifiable | contradicted`).
3. Run the deterministic 6-gate audit and board renderer:
```bash
python3 "$SCRIPTS/interview_harness.py" audit \
  --study-dir <study_dir> --personas <study_dir>/personas/<study>.jsonl
python3 "$SCRIPTS/interview_harness.py" render-board \
  --study-dir <study_dir> --personas <study_dir>/personas/<study>.jsonl
```

## Output Contract & Epistemic Discipline

- Every transcript JSON must match the real sample's `persona_idx` and `persona_uuid` (Gate 1), and every inline `codes[].quote` must be an exact substring of the respondent's utterance (Gate 2).
- If Gate 4 (model convergence) flags inter-participant Jaccard `>= 0.35` or repeated 3-grams, explicitly mark "verify in real interviews whether this is shared user reality or LLM phrasing habit."
- Always open reports with **"Synthetic Responses · Pre-Validation Hypotheses"** and close with a **5-6 item real-world user validation checklist**.
