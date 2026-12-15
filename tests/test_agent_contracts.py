"""Contract tests for persona-lightsim declarative agent definitions."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
AGENT_FILES = [
    REPO_ROOT / ".claude" / "agents" / "persona-distiller.md",
    REPO_ROOT / ".claude" / "agents" / "persona-batch-judge.md",
    REPO_ROOT / "locales" / "en" / "agents" / "persona-distiller.md",
    REPO_ROOT / "locales" / "en" / "agents" / "persona-batch-judge.md",
    REPO_ROOT / "locales" / "ko" / "agents" / "persona-distiller.md",
    REPO_ROOT / "locales" / "ko" / "agents" / "persona-batch-judge.md",
]


class PersonaAgentContractsTest(unittest.TestCase):
    def test_all_agents_have_required_frontmatter_and_depth(self) -> None:
        for path in AGENT_FILES:
            with self.subTest(agent=str(path.relative_to(REPO_ROOT))):
                self.assertTrue(path.exists())
                text = path.read_text(encoding="utf-8")
                lines = text.splitlines()
                self.assertGreaterEqual(len(lines), 45, f"{path.name} too short ({len(lines)} lines)")
                self.assertRegex(text, r"(?m)^name:\s+\S+")
                self.assertRegex(text, r"(?m)^description:\s+.+")
                self.assertRegex(text, r"(?m)^model:\s+\S+")
                self.assertRegex(text, r"(?m)^tools:\s+\[.+\]")
                self.assertRegex(text, r"(?i)(schema|스키마|json)")
                self.assertRegex(text, r"(?i)(never|금지|bounds|경계)")
                self.assertRegex(text, r"(?i)(verify|검증)")


if __name__ == "__main__":
    unittest.main()
