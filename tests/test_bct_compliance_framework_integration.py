"""
Tests for BCT Compliance (phannho1232/bct-compliance) integration into Vibe Enterprise Framework Generator.
"""

import json
import pathlib
import unittest

from vibe_framework.skill_discovery import (
    CrossAgentSkillDiscovery,
    SkillDiscovery,
    SkillRegistry,
)


class TestBctComplianceFrameworkIntegration(unittest.TestCase):
    """Test suite for bct-compliance framework integration."""

    def setUp(self):
        self.discovery = SkillDiscovery()
        self.registry = SkillRegistry()
        self.cross_discovery = CrossAgentSkillDiscovery()

    def test_bct_compliance_in_registry(self):
        """Verify bct-compliance metadata is registered in SkillRegistry."""
        meta = self.registry.get("bct-compliance")
        self.assertIsNotNone(meta)
        self.assertEqual(meta.version, "1.0.0")
        self.assertIn("vietnam", meta.tags)
        self.assertIn("bct", meta.tags)
        self.assertIn("compliance", meta.tags)
        self.assertEqual(meta.path, ".cursor/skills/bct-compliance/SKILL.md")

    def test_bct_compliance_detection(self):
        """Verify bct-compliance skill is detected on relevant requests."""
        detected = self.discovery.detect_skills(
            "Chuẩn hóa website TMĐT theo Nghị định 248/2026 và nộp hồ sơ online.gov.vn"
        )
        skill_names = [d.skill for d in detected]
        self.assertIn("bct-compliance", skill_names)

        slash_detected = self.discovery.detect_skills("/bct-compliance tạo 8 trang chính sách")
        slash_names = [d.skill for d in slash_detected]
        self.assertIn("bct-compliance", slash_names)

        combined = self.discovery.get_combined_skills(
            "Kiểm tra footer Bộ Công Thương và xuất PDF nộp online.gov.vn"
        )
        self.assertTrue(any(s.skill == "bct-compliance" for s in combined))

    def test_cross_agent_mapping(self):
        """Verify bct-compliance is present in cross-agent mappings."""
        for agent in ("cursor", "codex", "claude-code"):
            agent_skills = self.cross_discovery.AGENT_SKILL_MAPPINGS.get(agent, [])
            self.assertIn("bct-compliance", agent_skills)

    def test_skill_files_synced_across_agents(self):
        """Verify SKILL.md, references, resources, and scripts exist in all synced locations."""
        roots = [
            pathlib.Path("vibe-code-framework/03-skills/bct-compliance"),
            pathlib.Path(".cursor/skills/bct-compliance"),
            pathlib.Path(".agents/skills/bct-compliance"),
            pathlib.Path(".claude/skills/bct-compliance"),
        ]
        expected_files = [
            "SKILL.md",
            "references/compliance-matrix.md",
            "references/deploy-verify-pitfalls.md",
            "references/footer-checklist.md",
            "references/portal-online-gov-vn.md",
            "resources/bct-config.example.json",
            "resources/chinh-sach-bao-mat.md",
            "resources/chinh-sach-doi-tra.md",
            "resources/chinh-sach-gia.md",
            "resources/chinh-sach-van-chuyen.md",
            "resources/dieu-khoan-giao-dich.md",
            "resources/dieu-kien-cung-cap-dich-vu.md",
            "resources/footer-bct.tsx",
            "resources/giai-quyet-khieu-nai.md",
            "resources/ho-tro-truc-tuyen.md",
            "resources/noi-dung-dien-form.md",
            "resources/phuong-thuc-thanh-toan.md",
            "scripts/export-pdfs.cjs",
            "scripts/verify-footer.cjs",
        ]
        for root in roots:
            for rel in expected_files:
                self.assertTrue((root / rel).exists(), f"Missing {root / rel}")

    def test_command_files_and_provenance(self):
        """Verify dedicated slash command files and external-skills provenance exist."""
        self.assertTrue(pathlib.Path(".cursor/commands/bct-compliance.md").exists())
        self.assertTrue(pathlib.Path(".cursor/commands/bct-compliance/command.md").exists())
        self.assertTrue(pathlib.Path(".agents/skills/source-command-bct-compliance/SKILL.md").exists())
        self.assertTrue(
            pathlib.Path(".agents/skills/source-command-bct-compliance-command/SKILL.md").exists()
        )

        provenance_path = pathlib.Path("vibe-code-framework/00-governance/records/external-skills.json")
        data = json.loads(provenance_path.read_text(encoding="utf-8"))
        records = data.get("records", [])
        self.assertTrue(
            any(
                isinstance(item, dict)
                and item.get("resourceId") == "external-skill-bct-compliance"
                and item.get("sourceRepository") == "phannho1232/bct-compliance"
                for item in records
            )
        )


if __name__ == "__main__":
    unittest.main()
