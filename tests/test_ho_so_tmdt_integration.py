"""
Tests for huong-dan-tmdt-viet-nam (ho-so-tmdt) integration into Vibe Enterprise Framework Generator.
"""

from pathlib import Path
import unittest

from vibe_framework.cross_agent import ALL_SKILLS as CROSS_AGENT_SKILLS
from vibe_framework.skill_discovery import (
    CrossAgentSkillDiscovery,
    SkillDiscovery,
    SkillRegistry,
)
from vibe_framework.skills.skill_registry import CrossAgentSkillRegistry


class TestHoSoTmdtIntegration(unittest.TestCase):
    """Test suite for Vietnam e-commerce dossier (ho-so-tmdt) integration."""

    def setUp(self):
        self.discovery = SkillDiscovery()
        self.registry = SkillRegistry()
        self.cross_discovery = CrossAgentSkillDiscovery()
        self.cross_registry = CrossAgentSkillRegistry()

    def test_skill_and_tool_files_exist(self):
        """Verify skill files for all agents and standalone web tool exist."""
        for rel_path in (
            ".agents/skills/ho-so-tmdt/SKILL.md",
            ".cursor/skills/ho-so-tmdt/SKILL.md",
            ".claude/skills/ho-so-tmdt/SKILL.md",
            "tools/huong-dan-tmdt-viet-nam/server.mjs",
            "tools/huong-dan-tmdt-viet-nam/README.md",
        ):
            self.assertTrue(Path(rel_path).is_file(), f"Missing {rel_path}")

        skill_text = Path(".agents/skills/ho-so-tmdt/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("name: ho-so-tmdt", skill_text)
        self.assertIn("1.115417", skill_text)
        self.assertIn("248/2026/NĐ-CP", skill_text)
        self.assertIn("Online.gov.vn", skill_text)

    def test_ho_so_tmdt_in_registry_and_loadable(self):
        """Verify ho-so-tmdt metadata is registered and its SKILL.md loads."""
        meta = self.registry.get("ho-so-tmdt")
        self.assertIsNotNone(meta)
        self.assertIn("vietnam", meta.tags)
        self.assertIn("tmdt", meta.tags)
        self.assertEqual(meta.path, ".cursor/skills/ho-so-tmdt/SKILL.md")

        loaded = self.discovery.load_skill_file("ho-so-tmdt")
        self.assertIsNotNone(loaded)
        self.assertIn("Mẫu số 01", loaded)

    def test_ho_so_tmdt_detection(self):
        """Verify ho-so-tmdt skill is detected on relevant Vietnamese prompts."""
        detected = self.discovery.detect_skills(
            "Soạn hồ sơ thương mại điện tử thông báo website trên Online.gov.vn"
        )
        self.assertIn("ho-so-tmdt", [d.skill for d in detected])

        slash_detected = self.discovery.detect_skills("/ho-so-tmdt Mẫu số 01")
        self.assertIn("ho-so-tmdt", [d.skill for d in slash_detected])

    def test_cross_agent_mappings(self):
        """Verify ho-so-tmdt is registered across cursor, codex, and claude-code."""
        for agent in ("cursor", "codex", "claude-code"):
            self.assertIn(
                "ho-so-tmdt",
                self.cross_discovery.AGENT_SKILL_MAPPINGS.get(agent, []),
            )
            compat_names = [s.name for s in self.cross_registry.get_compatible_skills(agent)]
            self.assertIn("ho-so-tmdt", compat_names)

        self.assertIn("ho-so-tmdt", CROSS_AGENT_SKILLS)


if __name__ == "__main__":
    unittest.main()
