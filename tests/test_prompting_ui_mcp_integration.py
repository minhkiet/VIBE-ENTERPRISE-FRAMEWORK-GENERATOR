"""
Tests for Prompting UI MCP (huybndc/prompting-ui-mcp v0.2.0) integration
into Vibe Enterprise Framework Generator.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.mcp_config_generator import McpConfigGenerator
from vibe_framework.cross_agent import ALL_SKILLS, UNIVERSAL_SKILLS, SkillDefinition
from vibe_framework.skill_discovery import (
    CrossAgentSkillDiscovery,
    SkillDiscovery,
    SkillRegistry,
)


class TestPromptingUiMcpIntegration(unittest.TestCase):
    """Verify vendored files, MCP configs, skill sync, WPF packager, and live stdio MCP."""

    def test_vendored_files_and_catalog_integrity(self):
        tool_dir = REPO_ROOT / "tools" / "prompting-ui-mcp"
        self.assertTrue(tool_dir.is_dir(), "tools/prompting-ui-mcp must exist")
        for rel in (
            "package.json",
            "LICENSE",
            "NOTICE",
            "THIRD_PARTY_NOTICES.md",
            "SYNC.md",
            "setup-prompting-ui.ps1",
            "mcp/package.json",
            "mcp/catalog.mjs",
            "mcp/catalog.json",
            "mcp/studio.mjs",
            "mcp/studio-standalone.mjs",
            "mcp/studio-gate.mjs",
        ):
            self.assertTrue((tool_dir / rel).is_file(), f"Missing {rel}")

        catalog = json.loads((tool_dir / "mcp" / "catalog.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(catalog.get("layouts", [])), 37)
        self.assertGreaterEqual(len(catalog.get("specimens", [])), 161)
        self.assertGreaterEqual(len(catalog.get("kits", [])), 29)
        self.assertGreaterEqual(len(catalog.get("templates", [])), 15)
        self.assertGreaterEqual(len(catalog.get("uiResources", [])), 12)

    def test_mcp_config_generator_adds_prompting_ui_servers(self):
        generator = McpConfigGenerator(str(REPO_ROOT), target="cursor")
        generator.add_prompting_ui()

        servers = generator.config.to_dict()["mcpServers"]
        self.assertIn("prompting-catalog", servers)
        self.assertIn("prompting-studio", servers)

        cat = servers["prompting-catalog"]
        self.assertEqual(cat["command"], "node")
        self.assertTrue(any("catalog.mjs" in a for a in cat["args"]))
        self.assertIn("prompting-ui-mcp", cat["cwd"])

        studio = servers["prompting-studio"]
        self.assertEqual(studio["command"], "node")
        self.assertTrue(any("studio.mjs" in a for a in studio["args"]))
        self.assertIn("prompting-ui-mcp", studio["cwd"])

    def test_codex_target_saves_prompting_ui_to_config_toml(self):
        generator = McpConfigGenerator(str(REPO_ROOT), target="codex")
        generator.add_prompting_ui()

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            path.write_text("[features]\nfast_mode = true\n", encoding="utf-8")
            generator.save(str(path))
            text = path.read_text(encoding="utf-8")

            self.assertIn("[mcp_servers.prompting-catalog]", text)
            self.assertIn("[mcp_servers.prompting-studio]", text)
            self.assertIn("catalog.mjs", text)
            self.assertIn("studio.mjs", text)
            self.assertIn("[features]", text)

    def test_committed_mcp_configs_register_prompting_ui(self):
        mcp_cfg = json.loads((REPO_ROOT / "mcp" / "mcp_config.json").read_text(encoding="utf-8"))
        self.assertIn("prompting-catalog", mcp_cfg["mcpServers"])
        self.assertIn("prompting-studio", mcp_cfg["mcpServers"])

        template_cfg = json.loads(
            (REPO_ROOT / "tools" / "mcp-config-template.json").read_text(encoding="utf-8")
        )
        self.assertIn("prompting-catalog", template_cfg["mcpServers"])
        self.assertIn("prompting-studio", template_cfg["mcpServers"])

        cursor_cfg = json.loads((REPO_ROOT / ".cursor" / "mcp.json").read_text(encoding="utf-8"))
        self.assertIn("prompting-catalog", cursor_cfg["mcpServers"])
        self.assertIn("prompting-studio", cursor_cfg["mcpServers"])

        codex_toml = (REPO_ROOT / ".codex" / "config.toml").read_text(encoding="utf-8")
        self.assertIn("[mcp_servers.prompting-catalog]", codex_toml)
        self.assertIn("[mcp_servers.prompting-studio]", codex_toml)

    def test_skill_synced_across_agents_and_provenance(self):
        roots = [
            REPO_ROOT / "vibe-code-framework" / "03-skills" / "ui_prompting-ui",
            REPO_ROOT / ".cursor" / "skills" / "ui_prompting-ui",
            REPO_ROOT / ".agents" / "skills" / "ui_prompting-ui",
            REPO_ROOT / ".claude" / "skills" / "ui_prompting-ui",
        ]
        contents = []
        for root in roots:
            skill_file = root / "SKILL.md"
            self.assertTrue(skill_file.is_file(), f"Missing {skill_file}")
            raw = skill_file.read_bytes()
            self.assertFalse(raw.startswith(b"\xef\xbb\xbf"), f"BOM found in {skill_file}")
            contents.append(raw.decode("utf-8"))
        self.assertEqual(len(set(contents)), 1, "All mirrored SKILL.md files must match")

        cmd_skill = REPO_ROOT / ".agents" / "skills" / "cmd_prompting-ui" / "SKILL.md"
        self.assertTrue(cmd_skill.is_file(), "Missing cmd_prompting-ui/SKILL.md")

        provenance = json.loads(
            (
                REPO_ROOT / "vibe-code-framework" / "00-governance" / "records" / "external-skills.json"
            ).read_text(encoding="utf-8")
        )
        self.assertTrue(
            any(
                isinstance(r, dict)
                and r.get("resourceId") == "external-skill-prompting-ui"
                and r.get("sourceRepository") == "huybndc/prompting-ui-mcp"
                for r in provenance.get("records", [])
            )
        )

    def test_skill_discovery_and_cross_agent_registration(self):
        registry = SkillRegistry()
        meta = registry.get("prompting-ui")
        self.assertIsNotNone(meta)
        self.assertEqual(meta.path, ".cursor/skills/ui_prompting-ui/SKILL.md")

        discovery = SkillDiscovery()
        detected = discovery.detect_skills(
            "Dùng prompting-catalog ui_search và studio_capture chụp 3 thiết bị"
        )
        self.assertIn("prompting-ui", [d.skill for d in detected])

        cross = CrossAgentSkillDiscovery()
        self.assertIn("prompting-ui", cross.UNIVERSAL_SKILLS)
        for agent in ("cursor", "codex", "claude-code"):
            self.assertIn("prompting-ui", cross.AGENT_SKILL_MAPPINGS[agent])

        self.assertIn("prompting-ui", UNIVERSAL_SKILLS)
        self.assertIn("prompting-ui", ALL_SKILLS)
        self.assertIsInstance(ALL_SKILLS["prompting-ui"], SkillDefinition)

    def test_wpf_installer_and_packager_include_prompting_ui(self):
        models = (REPO_ROOT / "vibe-setup-gui-wpf" / "Models" / "SetupModels.cs").read_text(
            encoding="utf-8"
        )
        self.assertIn('ServerKey = "prompting-catalog"', models)
        self.assertIn('ServerKey = "prompting-studio"', models)

        installer = (REPO_ROOT / "vibe-setup-gui-wpf" / "Services" / "Installer.cs").read_text(
            encoding="utf-8"
        )
        self.assertIn('entry.ServerKey == "prompting-catalog"', installer)
        self.assertIn('entry.ServerKey == "prompting-studio"', installer)

        packager = (REPO_ROOT / "vibe-setup-gui-wpf" / "build-zip.ps1").read_text(encoding="utf-8")
        self.assertIn(r"tools\prompting-ui-mcp", packager)
        self.assertIn(r"tools\prompting-ui-mcp\mcp\catalog.mjs", packager)
        self.assertIn(r"tools\prompting-ui-mcp\mcp\studio.mjs", packager)

    def test_prompting_catalog_stdio_handshake_when_deps_installed(self):
        mcp_dir = REPO_ROOT / "tools" / "prompting-ui-mcp" / "mcp"
        sdk_entry = mcp_dir / "node_modules" / "@modelcontextprotocol" / "sdk" / "dist" / "esm" / "server" / "mcp.js"
        if not sdk_entry.is_file():
            self.skipTest("MCP SDK runtime not installed; run setup-prompting-ui.ps1 first")

        catalog_script = mcp_dir / "catalog.mjs"
        requests = (
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "clientInfo": {"name": "vibe-test", "version": "1.0.0"},
                    },
                }
            )
            + "\n"
            + json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})
            + "\n"
            + json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
            + "\n"
            + json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "ui_search", "arguments": {"query": "sticky header"}},
                }
            )
            + "\n"
        )

        proc = subprocess.run(
            ["node", str(catalog_script)],
            input=requests,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
            cwd=str(REPO_ROOT / "tools" / "prompting-ui-mcp"),
        )
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")

        responses = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
        by_id = {msg["id"]: msg for msg in responses if "id" in msg}

        self.assertIn(1, by_id)
        self.assertEqual(by_id[1]["result"]["serverInfo"]["name"], "prompting-catalog")

        self.assertIn(2, by_id)
        tool_names = {t["name"] for t in by_id[2]["result"]["tools"]}
        self.assertEqual(tool_names, {"ui_search", "ui_recommend", "ui_get", "ui_kit"})

        self.assertIn(3, by_id)
        search_text = by_id[3]["result"]["content"][0]["text"]
        self.assertIn("sticky-header", search_text)


if __name__ == "__main__":
    unittest.main()
