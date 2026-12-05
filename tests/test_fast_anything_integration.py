"""
Tests for EL4CTEO/fast-anything integration into Vibe Enterprise Framework Generator.
"""

from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.mcp_config_generator import McpConfigGenerator
from vibe_framework.cross_agent import ALL_SKILLS as CROSS_AGENT_SKILLS
from vibe_framework.cross_agent import UNIVERSAL_SKILLS as CROSS_UNIVERSAL_SKILLS
from vibe_framework.skill_discovery import (
    CrossAgentSkillDiscovery,
    SkillDiscovery,
    SkillRegistry,
)
from vibe_framework.skills.skill_registry import CrossAgentSkillRegistry


class TestFastAnythingIntegration(unittest.TestCase):
    """Test suite for EL4CTEO/fast-anything integration."""

    def setUp(self):
        self.discovery = SkillDiscovery()
        self.registry = SkillRegistry()
        self.cross_discovery = CrossAgentSkillDiscovery()
        self.cross_registry = CrossAgentSkillRegistry()

    def test_skill_command_and_doc_files_exist(self):
        """Verify skill files for all agents, /fast command, and tool README exist."""
        for rel_path in (
            ".agents/skills/fast-anything/SKILL.md",
            ".cursor/skills/fast-anything/SKILL.md",
            ".claude/skills/fast-anything/SKILL.md",
            ".cursor/commands/fast/command.md",
            "tools/fast-anything/README.md",
        ):
            self.assertTrue((REPO_ROOT / rel_path).is_file(), f"Missing {rel_path}")

        skill_text = (REPO_ROOT / ".agents/skills/fast-anything/SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("name: fast-anything", skill_text)
        self.assertIn("fast_scan", skill_text)
        self.assertIn("FAST_ANYTHING_DISABLE=1", skill_text)

    def test_fast_anything_in_registry_and_loadable(self):
        """Verify fast-anything metadata is registered and its SKILL.md loads."""
        meta = self.registry.get("fast-anything")
        self.assertIsNotNone(meta)
        self.assertIn("rust", meta.tags)
        self.assertIn("profiling", meta.tags)
        self.assertEqual(meta.path, ".cursor/skills/fast-anything/SKILL.md")

        loaded = self.discovery.load_skill_file("fast-anything")
        self.assertIsNotNone(loaded)
        self.assertIn("fast-anything verify", loaded)

    def test_fast_anything_detection(self):
        """Verify fast-anything skill is detected on relevant prompts."""
        detected = self.discovery.detect_skills(
            "Please rewrite the slow part in Rust and profile hot path"
        )
        self.assertIn("fast-anything", [d.skill for d in detected])

        slash_detected = self.discovery.detect_skills("/fast-anything python app.py")
        self.assertIn("fast-anything", [d.skill for d in slash_detected])

    def test_cross_agent_mappings(self):
        """Verify fast-anything is registered across cursor, codex, and claude-code."""
        self.assertIn("fast-anything", CROSS_UNIVERSAL_SKILLS)
        self.assertIn("fast-anything", CROSS_AGENT_SKILLS)
        self.assertIn("fast-anything", self.cross_discovery.UNIVERSAL_SKILLS)
        self.assertIn("fast-anything", self.cross_registry.UNIVERSAL_SKILLS)

        for agent in ("cursor", "codex", "claude-code"):
            self.assertIn(
                "fast-anything",
                self.cross_discovery.AGENT_SKILL_MAPPINGS.get(agent, []),
            )
            compat_names = [s.name for s in self.cross_registry.get_compatible_skills(agent)]
            self.assertIn("fast-anything", compat_names)

    def test_mcp_config_generator_adds_fast_anything(self):
        """Verify McpConfigGenerator registers the fast-anything MCP server."""
        gen = McpConfigGenerator(str(REPO_ROOT), target="cursor")
        gen.add_fast_anything()
        self.assertIn("fast-anything", gen.config.mcpServers)
        srv = gen.config.mcpServers["fast-anything"]
        self.assertEqual(srv["args"][-1], "mcp")


if __name__ == "__main__":
    unittest.main()
