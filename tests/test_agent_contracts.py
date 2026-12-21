"""Contract tests for persona-lightsim v2 declarative agents and skills across all locales."""

from __future__ import annotations

import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
EXPECTED_AGENTS = [
    "persona-batch-judge.md",
    "persona-brief-auditor.md",
    "persona-country-analyst.md",
    "persona-distiller.md",
    "persona-fgi-moderator.md",
    "persona-idi-interviewer.md",
    "persona-respondent.md",
    "persona-synthesis-critic.md",
]
EXPECTED_SKILLS = [
    "persona-research",
    "persona-lightsim",
    "persona-idi",
    "persona-fgi",
    "persona-country-analysis",
]
FORBIDDEN_LEAKS = [
    "/Users/dk",
    "MiroFish-Ko",
    "readlate",
    "dealershorts",
    "회사 OpenCrab",
]


class PersonaAgentContractsTest(unittest.TestCase):
    def test_all_8_agents_have_required_frontmatter_depth_and_inherit_model(self) -> None:
        roots = [
            REPO_ROOT / ".claude" / "agents",
            REPO_ROOT / "locales" / "en" / "agents",
            REPO_ROOT / "locales" / "ko" / "agents",
        ]
        for root in roots:
            for name in EXPECTED_AGENTS:
                path = root / name
                with self.subTest(agent=str(path.relative_to(REPO_ROOT))):
                    self.assertTrue(path.exists(), f"missing {path}")
                    text = path.read_text(encoding="utf-8")
                    lines = text.splitlines()
                    self.assertGreaterEqual(len(lines), 45, f"{path} too short ({len(lines)} lines)")
                    self.assertRegex(text, r"(?m)^name:\s+\S+")
                    self.assertRegex(text, r"(?m)^description:\s+.+")
                    self.assertRegex(text, r"(?m)^model:\s+inherit\s*$")
                    self.assertNotRegex(text, r"(?m)^model:\s+opus\s*$")
                    self.assertRegex(text, r"(?m)^tools:\s+\[.+\]")
                    self.assertRegex(text, r"(?i)(schema|스키마|json)")
                    self.assertRegex(text, r"(?i)(never|금지|bounds|경계)")
                    self.assertRegex(text, r"(?i)(verify|검증)")
                    for leak in FORBIDDEN_LEAKS:
                        self.assertNotIn(leak, text, f"internal leak '{leak}' in {path}")

    def test_all_5_skills_present_across_locales_and_leak_free(self) -> None:
        roots = [
            REPO_ROOT / ".claude" / "skills",
            REPO_ROOT / "locales" / "en" / "skills",
            REPO_ROOT / "locales" / "ko" / "skills",
        ]
        for root in roots:
            for skill in EXPECTED_SKILLS:
                path = root / skill / "SKILL.md"
                with self.subTest(skill=str(path.relative_to(REPO_ROOT))):
                    self.assertTrue(path.exists(), f"missing {path}")
                    text = path.read_text(encoding="utf-8")
                    self.assertRegex(text, rf"(?m)^name:\s+{skill}\s*$")
                    self.assertRegex(text, r"(?m)^description:\s+.+")
                    self.assertNotIn("model: opus", text)
                    for leak in FORBIDDEN_LEAKS:
                        self.assertNotIn(leak, text, f"internal leak '{leak}' in {path}")


if __name__ == "__main__":
    unittest.main()
