"""
Integration tests for:
- nextlevelbuilder/ui-ux-pro-max-skill (v2.15.0 + 6 sibling sub-skills)
- kalil0321/reverse-api-engineer (v0.19.0)
- future-agi/omega (v1.14.1, 8 skills)
"""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.normalize_skill_names import classify_skill
from vibe_framework.cross_agent import ALL_SKILLS, UNIVERSAL_SKILLS
from vibe_framework.skill_discovery import (
    CrossAgentSkillDiscovery,
    SkillDiscovery,
    SkillRegistry,
)
from vibe_framework.skills.skill_registry import CrossAgentSkillRegistry

SKILL_ROOTS = [
    REPO_ROOT / ".cursor" / "skills",
    REPO_ROOT / ".agents" / "skills",
    REPO_ROOT / ".claude" / "skills",
    REPO_ROOT / "vibe-code-framework" / "03-skills",
]

UUPM_SKILLS = [
    "ui_ui-ux-pro-max",
    "ui_banner-design",
    "ui_brand",
    "ui_design",
    "ui_uupm-design-system",
    "ui_slides",
    "ui_ui-styling",
]

RAE_SKILLS = [
    "sec_reverse-api-engineer",
]

OMEGA_SKILLS = [
    "ai_omega-core",
    "ai_omega-integration-author",
    "ai_omega-migrate-from-genkit",
    "ai_omega-migrate-from-langchain",
    "ai_omega-migrate-from-langgraph",
    "ai_omega-migrate-from-mastra",
    "ai_omega-migrate-from-openai-agents",
    "ai_omega-migrate-from-vercel-ai-sdk",
]

ALL_SYNCED_SKILLS = UUPM_SKILLS + RAE_SKILLS + OMEGA_SKILLS


class TestUupmRaeOmegaIntegration(unittest.TestCase):
    """Verify full cross-root sync, metadata, scripts, commands, and provenance."""

    def setUp(self):
        self.registry = SkillRegistry()
        self.discovery = SkillDiscovery()
        self.cross_discovery = CrossAgentSkillDiscovery()

    def test_all_16_skills_synced_across_four_roots_with_valid_frontmatter(self):
        """Every synced skill exists in all 4 roots, has no BOM, no cache/binary cruft, and matching frontmatter name."""
        for skill_dir_name in ALL_SYNCED_SKILLS:
            for root in SKILL_ROOTS:
                skill_dir = root / skill_dir_name
                skill_md = skill_dir / "SKILL.md"
                self.assertTrue(skill_md.is_file(), f"Missing {skill_md}")

                raw_bytes = skill_md.read_bytes()
                self.assertFalse(
                    raw_bytes.startswith(b"\xef\xbb\xbf"),
                    f"UTF-8 BOM found in {skill_md}",
                )
                text = raw_bytes.decode("utf-8").replace("\r\n", "\n")
                self.assertTrue(text.startswith("---\n"), f"Missing YAML frontmatter in {skill_md}")
                match = re.search(r"(?m)^name:\s*(.+?)\s*$", text.split("\n---", 1)[0])
                self.assertIsNotNone(match, f"Missing name: field in {skill_md}")
                self.assertEqual(match.group(1), skill_dir_name, f"Frontmatter name mismatch in {skill_md}")

                for f in skill_dir.rglob("*"):
                    if f.is_file():
                        self.assertNotIn("__pycache__", f.parts, f"Unexpected __pycache__ in {f}")
                        self.assertNotEqual(f.suffix.lower(), ".pyc", f"Unexpected .pyc in {f}")
                        self.assertNotEqual(f.suffix.lower(), ".ttf", f"Unexpected font binary in {f}")
                        self.assertNotEqual(f.name, ".coverage", f"Unexpected .coverage in {f}")

    def test_uupm_v215_catalog_and_validation(self):
        """Verify ui_ui-ux-pro-max updated to v2.15.0 data (80 styles, 194 palettes, 141 UX, 23 stacks + pyside6-qss)."""
        uupm_dir = REPO_ROOT / ".cursor" / "skills" / "ui_ui-ux-pro-max"
        summary = json.loads((uupm_dir / "data" / "catalog-summary.json").read_text(encoding="utf-8"))
        counts = summary["counts"]
        self.assertGreaterEqual(counts["styles"]["searchable"], 80)
        self.assertGreaterEqual(counts["products"], 194)
        self.assertGreaterEqual(counts["palettes"], 194)
        self.assertGreaterEqual(counts["uxGuidelines"], 141)
        self.assertGreaterEqual(counts["stacks"], 23)
        self.assertTrue((uupm_dir / "data" / "stacks" / "pyside6-qss.csv").is_file())
        self.assertTrue((uupm_dir / "references" / "pro-rules.md").is_file())
        self.assertTrue((uupm_dir / "references" / "quick-reference.md").is_file())

        res = subprocess.run(
            [sys.executable, "-B", str(uupm_dir / "scripts" / "validate_data.py")],
            capture_output=True,
            text=True,
            cwd=str(REPO_ROOT),
        )
        self.assertEqual(res.returncode, 0, f"validate_data.py failed: {res.stderr}\n{res.stdout}")
        self.assertIn("23 stack files", res.stdout)

    def test_uupm_does_not_overwrite_ecc_design_system(self):
        """Verify ECC's existing .agents/skills/ui_design-system remains intact."""
        ecc_ds = REPO_ROOT / ".agents" / "skills" / "ui_design-system" / "SKILL.md"
        self.assertTrue(ecc_ds.is_file())
        self.assertIn("origin: ECC", ecc_ds.read_text(encoding="utf-8"))

    def test_rae_references_exist(self):
        """Verify reverse-api-engineer references synced across all 4 roots."""
        for root in SKILL_ROOTS:
            base = root / "sec_reverse-api-engineer" / "references"
            for fname in ("sessions.md", "setup.md", "troubleshooting.md"):
                self.assertTrue((base / fname).is_file(), f"Missing {base / fname}")

    def test_omega_references_and_internal_links(self):
        """Verify omega-core references (including agent-rules.md) and prefixed relative links in sibling skills."""
        for root in SKILL_ROOTS:
            core_refs = root / "ai_omega-core" / "references"
            for fname in (
                "options-core.md",
                "options-memory.md",
                "providers.md",
                "sdk-exports.md",
                "agent-rules.md",
            ):
                self.assertTrue((core_refs / fname).is_file(), f"Missing {core_refs / fname}")

            for sibling in OMEGA_SKILLS[1:]:
                text = (root / sibling / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn("../ai_omega-core/SKILL.md", text, f"Broken relative link in {root / sibling}")
                self.assertNotIn("../omega-core/SKILL.md", text)

    def test_commands_and_normalizer(self):
        """Verify slash commands and normalize_skill_names classification."""
        self.assertTrue((REPO_ROOT / ".cursor" / "commands" / "reverse-api-engineer.md").is_file())
        self.assertTrue((REPO_ROOT / ".agents" / "skills" / "cmd_reverse-api-engineer" / "SKILL.md").is_file())
        self.assertTrue((REPO_ROOT / ".cursor" / "commands" / "omega.md").is_file())
        self.assertTrue((REPO_ROOT / ".agents" / "skills" / "cmd_omega" / "SKILL.md").is_file())

        self.assertEqual(classify_skill("ui-ux-pro-max"), "ui_ui-ux-pro-max")
        self.assertEqual(classify_skill("uupm-design-system"), "ui_uupm-design-system")
        self.assertEqual(classify_skill("reverse-api-engineer"), "sec_reverse-api-engineer")
        self.assertEqual(classify_skill("omega-core"), "ai_omega-core")
        self.assertEqual(classify_skill("omega-migrate-from-langgraph"), "ai_omega-migrate-from-langgraph")

    def test_framework_registries_and_detection(self):
        """Verify SkillRegistry, SkillDiscovery, CrossAgentSkillDiscovery, CrossAgentSkillRegistry, and cross_agent."""
        for skill_name, expected_path in (
            ("ui-ux-pro-max", ".cursor/skills/ui_ui-ux-pro-max/SKILL.md"),
            ("reverse-api-engineer", ".cursor/skills/sec_reverse-api-engineer/SKILL.md"),
            ("omega-core", ".cursor/skills/ai_omega-core/SKILL.md"),
        ):
            meta = self.registry.get(skill_name)
            self.assertIsNotNone(meta, f"{skill_name} missing from SkillRegistry")
            self.assertEqual(meta.path, expected_path)
            self.assertIn(skill_name, UNIVERSAL_SKILLS)
            self.assertIn(skill_name, ALL_SKILLS)
            self.assertIn(skill_name, CrossAgentSkillRegistry.UNIVERSAL_SKILLS)
            self.assertIn(skill_name, self.cross_discovery.UNIVERSAL_SKILLS)

        self.assertIn(
            "ui-ux-pro-max",
            [d.skill for d in self.discovery.detect_skills("Use ui-ux-pro-max design system generator for pyside6")],
        )
        self.assertIn(
            "reverse-api-engineer",
            [d.skill for d in self.discovery.detect_skills("/reverse-api-engineer capture api and har to client")],
        )
        self.assertIn(
            "omega-core",
            [d.skill for d in self.discovery.detect_skills("/omega build multi-agent workflow with @future-agi/omega-sdk")],
        )

    def test_provenance_records(self):
        """Verify external-skills.json includes provenance for all 3 repositories."""
        prov_path = REPO_ROOT / "vibe-code-framework" / "00-governance" / "records" / "external-skills.json"
        records = json.loads(prov_path.read_text(encoding="utf-8")).get("records", [])
        by_id = {r["resourceId"]: r for r in records if isinstance(r, dict) and "resourceId" in r}

        expected_repos = {
            "external-skill-ui-ux-pro-max": "nextlevelbuilder/ui-ux-pro-max-skill",
            "external-skill-banner-design": "nextlevelbuilder/ui-ux-pro-max-skill",
            "external-skill-brand": "nextlevelbuilder/ui-ux-pro-max-skill",
            "external-skill-design": "nextlevelbuilder/ui-ux-pro-max-skill",
            "external-skill-uupm-design-system": "nextlevelbuilder/ui-ux-pro-max-skill",
            "external-skill-slides": "nextlevelbuilder/ui-ux-pro-max-skill",
            "external-skill-ui-styling": "nextlevelbuilder/ui-ux-pro-max-skill",
            "external-skill-reverse-api-engineer": "kalil0321/reverse-api-engineer",
            "external-skill-omega-core": "future-agi/omega",
            "external-skill-omega-integration-author": "future-agi/omega",
            "external-skill-omega-migrate-from-genkit": "future-agi/omega",
            "external-skill-omega-migrate-from-langchain": "future-agi/omega",
            "external-skill-omega-migrate-from-langgraph": "future-agi/omega",
            "external-skill-omega-migrate-from-mastra": "future-agi/omega",
            "external-skill-omega-migrate-from-openai-agents": "future-agi/omega",
            "external-skill-omega-migrate-from-vercel-ai-sdk": "future-agi/omega",
        }
        for rid, repo in expected_repos.items():
            self.assertIn(rid, by_id, f"Missing provenance record {rid}")
            self.assertEqual(by_id[rid]["sourceRepository"], repo)
            self.assertEqual(len(by_id[rid]["contentSha256"]), 64)


if __name__ == "__main__":
    unittest.main()
