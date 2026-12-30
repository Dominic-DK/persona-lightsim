# Sample Personas — Deterministic Reproduction Guide

Bulk raw persona JSONL dumps (`personas/*.jsonl` and `slices/*.jsonl`) are intentionally excluded from git. Even though Nemotron-Personas records are 100% synthetic, multi-hundred-row profile dumps bloat the repository and are better reproduced deterministically from the official datasets or Hugging Face lite pack.

Every example run preserves its exact `quota.json` and `personas/sample_manifest.json` (including `seed`, `full_profile`, and per-segment counts) so you can regenerate the identical sample locally:

## 1. Reproducing v2 / v2.1 Quota-Stratified Samples (26-Column Recommended)

Point `NEMOTRON_PERSONAS_BASE` at your downloaded NVIDIA [Nemotron-Personas](https://huggingface.co/nvidia) datasets (or place them under `data/nemotron-personas-<country>/`), then run:

```bash
SAMPLER=.claude/skills/persona-research/scripts/sample_personas.py

# fandom-rp (Korea 50 + USA 50 = 100, seed 42)
uv run --with pyarrow python3 "$SAMPLER" \
  --quota-spec examples/fandom-rp/quota.json --seed 42 --full --out /tmp/fandom-rp-personas

# en-daily-life (USA 140 + Singapore 30 + India 30 = 200, seed 20261229)
uv run --with pyarrow python3 "$SAMPLER" \
  --quota-spec examples/en-daily-life/quota.json --seed 20261229 --full --out /tmp/en-daily-life-personas

# hso-v3 (Korea 40 + USA 10 = 50, seed 42)
uv run --with pyarrow python3 "$SAMPLER" \
  --quota-spec examples/hso-v3/quota.json --seed 42 --full --out /tmp/hso-v3-personas

# corp-llm-billing (Korea 100 across 4 corporate ranks, seed 20261223)
uv run --with pyarrow python3 "$SAMPLER" \
  --quota-spec examples/corp-llm-billing/quota.json --seed 20261223 --full --out /tmp/corp-llm-personas
```

## 2. Reproducing v1 10-Country Uniform Samples (`quest15`, `triproll`)

- **Lite pack (10 countries × 10k rows, CC-BY-4.0):** https://huggingface.co/datasets/dominicDK94/nemotron-personas-lite (`python3 scripts/setup_data.py`)
- **Reproduce exact seed-42 n=1,000/country samples:**
  ```bash
  python3 scripts/setup_data.py
  data/.venv-personas/bin/python .claude/skills/persona-research/scripts/sample_personas.py --n 1000 --seed 42
  ```
- **Source & License:** NVIDIA Nemotron-Personas (synthetic, CC-BY-4.0, attribution in root README).
