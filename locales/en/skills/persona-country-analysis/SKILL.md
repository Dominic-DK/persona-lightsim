---
name: persona-country-analysis
description: Unit methodology v2 for analyzing a single country's Nemotron-Personas sample (~1,000 JSONL rows) via quantitative screening + subgroup distribution checks + qualitative close reading into a structured 7-section report. Required whenever `persona-country-analyst` is assigned a country. Use for per-country persona analysis, use-case discovery, and segment quantification.
---

# Per-Country Persona Analysis Methodology v2

Combines the proven **real counts -> close reading -> structured output** 3-step pipeline with synthetic research anti-trap discipline (**subgroup divergence checks + grounded UUID citations + epistemic labeling**).

## Step 1: Quantitative Screening + Subgroup Cross-Tabs

Write a screening script using Python 3 standard library only (`json`, `re`, `collections`).

- **Text fields:** Concatenate all available narrative fields (`persona`, `professional_persona`, `family_persona`, `arts_persona`, `sports_persona`, `travel_persona`, `culinary_persona`, `cultural_background`, `hobbies_and_interests_list`, `skills_and_expertise_list`, `career_goals_and_ambitions`). Demographics: `sex`, `age`, `education_level`, `occupation`, `province`, `district`, `family_type`, `housing_type`.
- **Keyword dictionary rules:**
  - Author keywords directly in natural local/native idioms (never literal English translations).
  - Tie every segment directly to a product capability, pricing model, or decision hypothesis in the brief.
  - Count at the persona level (multiple hits inside one persona count once).
- **Mandatory subgroup distribution check (anti-average trap):** Never report overall percentages alone. Cross-tabulate at minimum by age band (`<35`, `35-54`, `55+`), sex, and metro vs. non-metro. Promote any `>=20%p` gap as a core finding.
- **False-positive audit:** Visually inspect hits on small or ambiguous keywords and report excluded false positives transparently.

## Step 2: Qualitative Close Reading (Grounded UUIDs)

Read **30+ raw persona profiles** across target segments and age bands. Every scenario citation must pair the real `idx`, first 8 chars of `uuid`, occupation, and age (zero fabricated IDs; zero invented attributes outside the profile). Record 3-5 representative and counter-example `idx` candidates for `persona-idi` handoff.

## Step 3: Structured 7-Section Report (Max 140 Lines)

Pin `> Synthetic Responses · Pre-Validation Hypotheses (directional — validate with real experiments/interviews)` at the very top, followed by these exact 7 sections:

1. **Sample Demographic Snapshot** — 3-4 sentences on age, education, occupation, and regional mix
2. **Target Segment Quantification + Subgroup Splits** — Table: Segment | % (n) | Age/Region Delta | Key Native Patterns & Real Counts, plus honest false-positive exclusions
3. **5-7 Representative Use-Case Scenarios** — Grounded citation (`idx`/`uuid[:8]`, occupation, age) + trigger + flow + frequency + willingness to pay + churn risk (include at least 1 counter-example / anti-persona)
4. **Market Strengths** — 3-5 items
5. **Weaknesses, Blockers, and What Synthetic Data Cannot Tell Us** — 3-5 items
6. **Willingness-to-Pay Reading (Including Subgroup Gaps)** — Pricing model comparison with evidence
7. **1-2 Killer Insights + 3-5 `persona-idi` Deep-Dive Candidate `idx` Values**

## Hard Rules

- **Never invent numbers:** Every `%` and `n` must come directly from Step 1 stdout. Tag external market knowledge as `[Inference]`.
- **The brief is the entire factual truth:** Never assume unstated features.
- **Synthetic limits:** Personas represent statistical population composition, not behavioral logs. Frame every conclusion as a pre-validation hypothesis.
