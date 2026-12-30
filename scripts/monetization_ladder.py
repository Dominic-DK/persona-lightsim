#!/usr/bin/env python3
"""CLI entrypoint forwarding to `.claude/skills/persona-lightsim/scripts/monetization_ladder.py`."""
from __future__ import annotations

import os
import sys

SKILL_SCRIPTS = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", ".claude", "skills", "persona-lightsim", "scripts")
)
if SKILL_SCRIPTS not in sys.path:
    sys.path.insert(0, SKILL_SCRIPTS)

from monetization_ladder import main  # type: ignore  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
