"""
Tests for Render Anything Engine (shinyobjectz/raea v0.3.3) integration
into Vibe Enterprise Framework Generator.
"""

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.mcp_config_generator import McpConfigGenerator
from tools.normalize_skill_names import classify_skill
from vibe_framework.cross_agent import ALL_SKILLS, UNIVERSAL_SKILLS, SkillDefinition
from vibe_framework.skill_discovery import (
    CrossAgentSkillDiscovery,
    SkillDiscovery,
    SkillRegistry,
)
from vibe_framework.skills.skill_registry import CrossAgentSkillRegistry

EXPECTED_UPSTREAM_GUIDES = (
    "SKILL.md",
    "apps.md",
    "audio.md",
    "cast.md",
    "generate.md",
    "ideate.md",
    "identity.md",
    "mcp.md",
    "own.md",
    "phone.md",
    "refused.md",
    "report.md",
    "research.md",
    "undone.md",
    "work.md",
    "workflow.md",
)


class TestRaeaIntegration(unittest.TestCase):
    """Verify RAEA docs/scripts, mirrored skills, MCP configs, discovery, and WPF registration."""

    def test_tool_docs_and_setup_script_exist(self):
        tool_dir = REPO_ROOT / "tools" / "raea"
        self.assertTrue(tool_dir.is_dir(), "tools/raea must exist")
        for rel in ("README.md", "SYNC.md", "setup-raea.ps1"):
            path = tool_dir / rel
            self.assertTrue(path.is_file(), f"Missing tools/raea/{rel}")

        sync_text = (tool_dir / "SYNC.md").read_text(encoding="utf-8")
        self.assertIn("shinyobjectz/raea", sync_text)
        self.assertIn("0.3.3", sync_text)
        self.assertIn("a2244b32a5b74e86e64c28160b0e544f65f09539", sync_text)

        setup_text = (tool_dir / "setup-raea.ps1").read_text(encoding="utf-8")
        self.assertIn("https://raea.io/install.ps1", setup_text)
        self.assertIn("mcp_config_generator.py", setup_text)

    def test_skill_bundle_synced_across_all_four_roots_and_provenance(self):
        roots = [
            REPO_ROOT / "vibe-code-framework" / "03-skills" / "ai_raea",
            REPO_ROOT / ".cursor" / "skills" / "ai_raea",
            REPO_ROOT / ".agents" / "skills" / "ai_raea",
            REPO_ROOT / ".claude" / "skills" / "ai_raea",
        ]

        skill_contents = []
        for root in roots:
            self.assertTrue(root.is_dir(), f"Missing {root}")
            for guide in EXPECTED_UPSTREAM_GUIDES:
                fp = root / guide
                self.assertTrue(fp.is_file(), f"Missing {fp}")
                raw = fp.read_bytes()
                self.assertFalse(raw.startswith(b"\xef\xbb\xbf"), f"BOM found in {fp}")

            skill_text = (root / "SKILL.md").read_text(encoding="utf-8")
            self.assertTrue(skill_text.startswith("---\nname: ai_raea\n"))
            self.assertIn("raea render", skill_text)
            self.assertIn("raea foley", skill_text)
            skill_contents.append(skill_text)

        self.assertEqual(len(set(skill_contents)), 1, "All mirrored ai_raea/SKILL.md files must match")

        expected_sha = hashlib.sha256(skill_contents[0].encode("utf-8")).hexdigest()
        provenance = json.loads(
            (
                REPO_ROOT / "vibe-code-framework" / "00-governance" / "records" / "external-skills.json"
            ).read_text(encoding="utf-8")
        )
        matching = [
            r
            for r in provenance.get("records", [])
            if isinstance(r, dict) and r.get("resourceId") == "external-skill-raea"
        ]
        self.assertEqual(len(matching), 1, "Expected exactly one external-skill-raea provenance record")
        record = matching[0]
        self.assertEqual(record.get("sourceRepository"), "shinyobjectz/raea")
        self.assertEqual(record.get("version"), "a2244b32a5b74e86e64c28160b0e544f65f09539")
        self.assertEqual(record.get("contentSha256"), expected_sha)

    def test_commands_and_normalizer_mapping(self):
        cmd_skill = REPO_ROOT / ".agents" / "skills" / "cmd_raea" / "SKILL.md"
        self.assertTrue(cmd_skill.is_file(), "Missing .agents/skills/cmd_raea/SKILL.md")
        cmd_text = cmd_skill.read_text(encoding="utf-8")
        self.assertIn("name: cmd_raea", cmd_text)
        self.assertIn("Render Anything Engine", cmd_text)

        cursor_cmd = REPO_ROOT / ".cursor" / "commands" / "raea.md"
        if cursor_cmd.is_file():
            self.assertIn("raea mcp", cursor_cmd.read_text(encoding="utf-8"))

        self.assertEqual(classify_skill("raea"), "ai_raea")

    def test_skill_discovery_and_cross_agent_registration(self):
        registry = SkillRegistry()
        meta = registry.get("raea")
        self.assertIsNotNone(meta)
        self.assertEqual(meta.version, "0.3.3")
        self.assertEqual(meta.path, ".cursor/skills/ai_raea/SKILL.md")

        discovery = SkillDiscovery()
        loaded = discovery.load_skill_file("raea")
        self.assertIsNotNone(loaded)
        self.assertIn("raea help scene", loaded)

        detected = discovery.detect_skills(
            "Dùng /raea để dựng video quảng cáo 3D bằng Solid và Three.js rồi raea render"
        )
        self.assertIn("raea", [d.skill for d in detected])

        cross = CrossAgentSkillDiscovery()
        self.assertIn("raea", cross.UNIVERSAL_SKILLS)
        for agent in ("cursor", "codex", "claude-code"):
            self.assertIn("raea", cross.AGENT_SKILL_MAPPINGS[agent])

        cross_reg = CrossAgentSkillRegistry()
        self.assertIn("raea", cross_reg.UNIVERSAL_SKILLS)
        for agent in ("cursor", "codex", "claude-code"):
            compat_names = [s.name for s in cross_reg.get_compatible_skills(agent)]
            self.assertIn("raea", compat_names)

        self.assertIn("raea", UNIVERSAL_SKILLS)
        self.assertIn("raea", ALL_SKILLS)
        self.assertIsInstance(ALL_SKILLS["raea"], SkillDefinition)

    def test_mcp_config_generator_adds_raea_cursor_and_codex(self):
        generator = McpConfigGenerator(str(REPO_ROOT), target="cursor")
        generator.add_raea()

        servers = generator.config.to_dict()["mcpServers"]
        self.assertIn("raea", servers)
        raea_cfg = servers["raea"]
        self.assertEqual(raea_cfg["command"], "raea")
        self.assertEqual(raea_cfg["args"], ["mcp"])

        codex_gen = McpConfigGenerator(str(REPO_ROOT), target="codex")
        codex_gen.add_raea()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            path.write_text("[features]\nfast_mode = true\n", encoding="utf-8")
            codex_gen.save(str(path))
            text = path.read_text(encoding="utf-8")
            self.assertIn("[mcp_servers.raea]", text)
            self.assertIn('command = "raea"', text)
            self.assertIn('args = ["mcp"]', text)
            self.assertIn("[features]", text)

    def test_committed_mcp_configs_register_raea(self):
        mcp_cfg = json.loads((REPO_ROOT / "mcp" / "mcp_config.json").read_text(encoding="utf-8"))
        self.assertIn("raea", mcp_cfg["mcpServers"])
        self.assertEqual(mcp_cfg["mcpServers"]["raea"]["command"], "raea")

        cursor_cfg = json.loads((REPO_ROOT / ".cursor" / "mcp.json").read_text(encoding="utf-8"))
        self.assertIn("raea", cursor_cfg["mcpServers"])
        self.assertEqual(cursor_cfg["mcpServers"]["raea"]["command"], "raea")

        codex_toml = (REPO_ROOT / ".codex" / "config.toml").read_text(encoding="utf-8")
        self.assertIn("[mcp_servers.raea]", codex_toml)

    def test_wpf_installer_and_script_generator_include_raea(self):
        models = (REPO_ROOT / "vibe-setup-gui-wpf" / "Models" / "SetupModels.cs").read_text(
            encoding="utf-8"
        )
        self.assertIn('ServerKey = "raea"', models)

        installer = (REPO_ROOT / "vibe-setup-gui-wpf" / "Services" / "Installer.cs").read_text(
            encoding="utf-8"
        )
        self.assertIn('entry.ServerKey == "raea"', installer)
        self.assertIn('"where", "run", "look", "show"', installer)

        scripts = (
            REPO_ROOT / "vibe-setup-gui-wpf" / "Services" / "ScriptGeneratorService.cs"
        ).read_text(encoding="utf-8")
        self.assertIn('Id = "mcp-raea"', scripts)
        self.assertIn("https://raea.io/install.ps1", scripts)


if __name__ == "__main__":
    unittest.main()
