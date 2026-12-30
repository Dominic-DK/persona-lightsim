# Examples — Real Research Runs / 실사용 산출물

Complete, unedited synthetic user research runs produced with `persona-lightsim` across consumer apps, open problem discovery, developer tools, and B2B enterprise policy. Every conclusion here is a **Synthetic Response · Pre-Validation Hypothesis (`Agreement is not fidelity`)**, not market validation — see "Notes, limits, and attribution" in the root README.

이 하네스로 실제 수행한 무편집 합성 사용자 조사 산출물 모음입니다. 모든 수치와 인용은 **합성 응답 · 검증 전 가설(`Agreement is not fidelity`)**이며 실제 시장 검증을 대체하지 않습니다.

---

## v2 / v2.1 Decision-Driven Research Ladder Runs (2026-12)

Each v2/v2.1 run locks `decision.json` + pre-sealed `hypotheses.json` (`falsify_if`) + non-leading `guide.json` first, samples full 26-column grounded `uuid` personas via `quota.json`, checks subgroup divergence alerts (Simpson's paradox defense), passes the deterministic **6-Gate Anti-Trap Audit (`6/6 PASS`)**, and ships both a queryable **`persona_pack.sqlite3`** and a self-contained offline **`research_board.html`**.

| Run | Domain & Geographies | Modes & v2.1 Capabilities Showcased | Key Empirical Signal |
|---|---|---|---|
| [`fandom-rp/`](fandom-rp/) | **B2C Consumer App** — Timeline Fandom Role-Playing SNS (`n=100`, Korea 50 + USA 50, 8 quota segments) | Mode 0 + 2-Pass Quota Survey + **v2.1 Stage 2 Monetization Elasticity & 5-Model Ladder (`monetization_ladder.py`)** + 4 Isolated 1:1 IDIs + 6-Gate Audit + SQLite Pack + HTML Board + `final_report.md` | `37.7%p` sex split hidden by `33%` global mean; Stage 2 catches `30.3%` rewarded-ad brand-damage churn (`>=25%` gate) and pivots to `-45%` core pass (`+35.6%` revenue index) + non-expiring micro-credits |
| [`en-daily-life/`](en-daily-life/) | **Pre-Idea Problem Discovery** — English-Speaking Daily Frictions & 9-App Shootout (`n=200`, USA 140 + Singapore 30 + India 30) | **Solution-free 3-day behavioral diaries (`diary/`)** -> 9 clustered iPhone utility candidates -> position-rotated briefs (`brief_b0..b7.md`) -> pre-sealed `selection_rule.json` -> 2-Pass Shootout + 6-Gate Audit + HTML Board | **Honest 0/9 rejection:** top candidate (`promises`) reached `8.5%` `score>=4` (below pre-sealed `30%` bar); `48.5%` kept status-quo habits/native reminders, preventing premature app build |
| [`hso-v3/`](hso-v3/) | **Open-Source DevTool** — Multi-Agent Harness CLI vs `/doctor` Plugin (`n=50`, Korea 40 + USA 10 developers/infra/PMs) | **Full 4-Mode Research Ladder:** Mode 0 + 2-Pass Survey + **4 Isolated 1:1 IDIs (KR + US English)** + **6-Person 5-Round Focus Group (`FGI-01`, blind pre-stances & `0` conformity alerts)** + 6-Gate Audit + SQLite Pack + HTML Board + `report.md` | **Anti-sycophancy pivot:** falsifies all 3 founder hypotheses (`92.0% no`, only `2.0%` want manual ontology CLI vs `26.0%` zero-jargon `/doctor` plugin); FGI isolates Windows single-IDE & jargon barriers |
| [`corp-llm-billing/`](corp-llm-billing/) | **B2B Enterprise Policy** — Corporate LLM Billing & Deployment by Rank (`n=100`, Korea: Exec/Owner, Manager, IT/Dev, Office Staff) | **Multi-stakeholder rank quota stratification** + 2-Pass before/after cost & ToS briefing (`52%` stance shift) + **5 Multi-Rank 1:1 IDIs (`81/81` verbatim quotes grounded)** + 6-Gate Audit + SQLite Pack + HTML Board | Briefing heavy-agent API cost & ToS rules collapses shadow personal seats (`17 -> 3`), shrinks pure API (`7 -> 5`), and polarizes organizations into **Hybrid seat + capped API (`16 -> 25`)** vs defensive hold (`37 -> 43`) |

### Inspecting any v2/v2.1 example right away (zero LLM calls)

```bash
# 1) Open any self-contained offline HTML command board in your browser
open examples/fandom-rp/research_board.html
open examples/hso-v3/research_board.html

# 2) Run any of the 8 built-in queries against the local SQLite knowledge pack
PACK=.claude/skills/persona-lightsim/scripts/build_opencrab_pack.py
python3 "$PACK" query --pack examples/fandom-rp/persona_pack.sqlite3 --q study_overview
python3 "$PACK" query --pack examples/hso-v3/persona_pack.sqlite3 --q fgi_shifts
python3 "$PACK" query --pack examples/corp-llm-billing/persona_pack.sqlite3 --q idi_codes

# 3) Start a live 1:1 conversation with an isolated persona packet (via local LM Studio / Ollama)
HARNESS=.claude/skills/persona-lightsim/scripts/interview_harness.py
python3 "$HARNESS" live-idi --packet examples/hso-v3/idi/packets/IDI-01.json --out /tmp/live-idi
```

---

## Mode 1A Legacy v1 Cross-Country Market Scans (2026-08)

Unedited 10-country × 1,000-persona native-language keyword screening + 30+ close-reading runs (`persona-country-analysis` + adversarial `persona-synthesis-critic`):

| Run | Product under test | Files |
|---|---|---|
| [`quest15/`](quest15/) | Quest15 — location-based 10-15 min micro-quest iOS app (pre-launch POC) | audited product brief · 10 country analyst reports · cross-country synthesis · adversarial critic verdict |
| [`triproll/`](triproll/) | TripRoll — shared travel film-roll -> auto-edited film iOS app (pre-launch) | same structure |

## Reproducing Raw Persona Samples

Raw bulk persona JSONL dumps (`personas/*.jsonl` and `slices/*.jsonl`) are intentionally excluded from git — see [`sample-personas.md`](sample-personas.md) for exact deterministic reproduction commands (`--quota-spec <run>/quota.json --seed <seed> --full` for v2/v2.1 runs, and `--n 1000 --seed 42` for v1 10-country scans).

- **Source:** NVIDIA **Nemotron-Personas** country datasets (synthetic personas)
- **License:** **CC-BY-4.0** (© NVIDIA) — redistribution with attribution
