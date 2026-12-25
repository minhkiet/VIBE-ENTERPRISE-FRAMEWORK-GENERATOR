"""End-to-end tests for Second Brain integration into Vibe Enterprise Framework."""

from __future__ import annotations

import json
import mailbox
import subprocess
import sys
import tempfile
import unittest
from email.message import EmailMessage
from pathlib import Path

from tools.mcp_config_generator import McpConfigGenerator
from vibe_framework.context_builder import ContextBuilder
from vibe_framework.second_brain import (
    NO_CONTEXT_MESSAGE,
    SecondBrainConfig,
    capture_audio,
    capture_email,
    capture_file,
    capture_logseq,
    capture_note,
    capture_notion_export,
    capture_obsidian,
    capture_url,
    index_document,
    ingest_directory,
    query_second_brain,
    remember_if_novel,
    retrieve_context,
    suggest_for_ai,
    synthesize_answer,
    verify_claim,
)
from vibe_framework.second_brain.mcp_server import handle_jsonrpc_message
from vibe_framework.skill_discovery import CrossAgentSkillDiscovery, SkillDiscovery, SkillRegistry
from vibe_framework.skills.skill_registry import CrossAgentSkillRegistry
from vibe_framework.workflow import Workflow


def make_test_config(tmp_path: Path, vault_format: str = "obsidian") -> SecondBrainConfig:
    state_dir = tmp_path / ".second_brain"
    data_dir = state_dir / "data"
    vault_dir = data_dir / "vault"
    data_dir.mkdir(parents=True, exist_ok=True)
    return SecondBrainConfig(
        data_dir=data_dir,
        vault_dir=vault_dir,
        state_dir=state_dir,
        vault_format=vault_format,
        chunk_size=320,
        chunk_overlap=60,
        embed_provider="local",
        embed_model="local-hybrid-hash-v1",
        embed_dim=512,
        vector_backend="sqlite",
        sqlite_db_path=state_dir / "vectors.db",
        qdrant_url=None,
        qdrant_api_key=None,
        qdrant_path=state_dir / "qdrant",
        qdrant_collection="test_chunks",
        llm_provider="extractive",
        llm_model="extractive-local",
        openai_api_key=None,
        openai_base_url="https://api.openai.com/v1",
        ollama_base_url="http://localhost:11434",
        default_top_k=5,
        min_score=0.08,
        hybrid_alpha=0.7,
        suggest_max_tokens=400,
        dedup_threshold=0.88,
        graph_enabled=False,
    )


class TestSecondBrainCoreAndAdvisor(unittest.TestCase):
    def test_stage1_to_4_pipeline_and_anti_hallucination(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cfg = make_test_config(tmp_path)

            # Capture multiple sources
            capture_note(
                title="Dự án Apollo",
                content=(
                    "## Nhân sự\nNam là Tech Lead dẫn dắt dự án Apollo.\n\n"
                    "## Cơ sở dữ liệu\nDự án Apollo dùng Qdrant làm Vector Database chính."
                ),
                tags=["apollo", "database"],
                source_system="obsidian",
                config=cfg,
            )
            capture_note(
                title="Sự cố ERP",
                content=(
                    "Dự án Apollo bị trễ hạn 2 tuần do lỗi đồng bộ dữ liệu từ hệ thống ERP.\n"
                    "Hương quản lý hệ thống ERP và báo cáo trực tiếp cho giám đốc Minh."
                ),
                tags=["apollo", "incident"],
                source_system="notion",
                config=cfg,
            )

            # URL capture (offline override)
            html = "<html><head><title>RAG Guide</title></head><body><p>Cosine similarity ranks dense embeddings.</p></body></html>"
            url_doc = capture_url("https://example.org/rag", html_override=html, config=cfg)
            self.assertEqual(url_doc.source_type, "link")

            # Email (.eml + .mbox)
            eml_path = tmp_path / "mail.eml"
            msg = EmailMessage()
            msg["Subject"] = "ERP Timeout"
            msg["From"] = "huong@company.vn"
            msg["To"] = "nam@company.vn"
            msg.set_content("ERP sync failed due to socket timeout.")
            eml_path.write_bytes(msg.as_bytes())
            self.assertEqual(len(capture_email(eml_path, config=cfg)), 1)

            mbox_path = tmp_path / "archive.mbox"
            mb = mailbox.mbox(str(mbox_path))
            mb.add(msg)
            mb.flush()
            mb.close()
            self.assertEqual(len(capture_email(mbox_path, config=cfg)), 1)

            # Audio sidecar
            audio_path = tmp_path / "standup.m4a"
            audio_path.write_bytes(b"audio")
            (tmp_path / "standup.srt").write_text(
                "1\n00:00:01,000 --> 00:00:04,000\nNhóm chốt dùng SQLite FTS5 để tìm kiếm offline.\n",
                encoding="utf-8",
            )
            audio_doc = capture_audio(audio_path, config=cfg)
            self.assertIn("SQLite FTS5", audio_doc.content)

            # Obsidian, Logseq, Notion exports
            obs_dir = tmp_path / "obs"
            obs_dir.mkdir()
            (obs_dir / "Note.md").write_text("---\ntitle: Obs Note\n---\nLinks [[Graph]]", encoding="utf-8")
            self.assertEqual(len(capture_obsidian(obs_dir, config=cfg)), 1)

            logseq_dir = tmp_path / "logseq"
            (logseq_dir / "pages").mkdir(parents=True)
            (logseq_dir / "pages" / "Plan.md").write_text("title:: Plan\ntags:: focus\n- Ship v2", encoding="utf-8")
            self.assertEqual(len(capture_logseq(logseq_dir, config=cfg)), 1)

            notion_dir = tmp_path / "notion"
            notion_dir.mkdir()
            (notion_dir / "Roadmap a1b2c3d4e5f60718293a4b5c6d7e8f90.md").write_text("# Roadmap\nMCP first", encoding="utf-8")
            self.assertEqual(len(capture_notion_export(notion_dir, config=cfg)), 1)

            # Stage 2: Idempotent ingest
            rep1 = ingest_directory(config=cfg)
            self.assertGreaterEqual(rep1.indexed_docs, 7)
            rep2 = ingest_directory(config=cfg)
            self.assertEqual(rep2.indexed_docs, 0)
            self.assertEqual(rep2.skipped_unchanged, rep1.indexed_docs)

            # Stage 3: Unaccented Vietnamese retrieval
            res = retrieve_context("du an apollo dung vector database nao", config=cfg)
            self.assertTrue(res.hits)
            self.assertIn("Qdrant", res.hits[0].text)

            # Stage 4: Grounded RAG & anti-hallucination guardrail
            rag = query_second_brain("Ai quản lý hệ thống ERP và báo cáo cho ai?", config=cfg)
            self.assertTrue(rag["grounded"])
            self.assertIn("Hương", rag["answer"])
            self.assertIn("[1]", rag["answer"])

            empty_res = retrieve_context("Cong thuc nau pho bo truyen thong Nam Dinh", min_score=0.6, config=cfg)
            ungrounded = synthesize_answer("Cong thuc nau pho bo?", empty_res, config=cfg)
            self.assertFalse(ungrounded.grounded)
            self.assertEqual(ungrounded.answer, NO_CONTEXT_MESSAGE)

    def test_token_saving_and_session_anti_repetition(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = make_test_config(Path(tmp))
            long_body = " ".join(
                f"Sentence {i}: Payment webhook must verify HMAC-SHA256 signature and lock order_id in PostgreSQL."
                for i in range(25)
            )
            res_store = remember_if_novel(
                title="Webhook Security ADR",
                content=long_body,
                tags=["payment", "security", "adr"],
                config=cfg,
            )
            self.assertTrue(res_store.stored)

            # First turn: compact brief saves tokens vs raw chunks
            turn1 = suggest_for_ai(
                query="How should payment webhook verify signature and prevent double credit?",
                max_tokens=180,
                session_id="sess-alpha",
                config=cfg,
            )
            self.assertTrue(turn1.grounded)
            self.assertLessEqual(turn1.budgeted_tokens, 220)
            self.assertGreater(turn1.tokens_saved, 0)
            self.assertEqual(len(turn1.already_seen_refs), 0)

            # Second turn in same session: already-delivered chunks become compact pointers
            turn2 = suggest_for_ai(
                query="How should payment webhook verify signature and prevent double credit?",
                max_tokens=180,
                session_id="sess-alpha",
                config=cfg,
            )
            self.assertTrue(turn2.grounded)
            self.assertGreater(len(turn2.already_seen_refs), 0)
            self.assertIn("[already_in_context]", turn2.brief)
            self.assertLess(turn2.budgeted_tokens, turn1.budgeted_tokens)

    def test_novelty_deduplication_exact_and_semantic(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = make_test_config(Path(tmp))
            first = remember_if_novel(
                title="JWT Expiry Policy",
                content="Access tokens expire in 15 minutes and refresh tokens rotate on every use.",
                tags=["auth"],
                config=cfg,
            )
            self.assertTrue(first.stored)
            self.assertFalse(first.is_duplicate)

            # Exact duplicate rejected
            dup_exact = remember_if_novel(
                title="JWT Expiry Policy",
                content="Access tokens expire in 15 minutes and refresh tokens rotate on every use.",
                tags=["auth"],
                config=cfg,
            )
            self.assertFalse(dup_exact.stored)
            self.assertTrue(dup_exact.is_duplicate)
            self.assertEqual(dup_exact.duplicate_doc_id, first.doc_id)

            # Semantic near-duplicate rejected
            dup_near = remember_if_novel(
                title="JWT Expiry Policy",
                content="Access tokens expire in 15 minutes and refresh tokens rotate on every single use.",
                tags=["auth"],
                dedup_threshold=0.82,
                config=cfg,
            )
            self.assertFalse(dup_near.stored)
            self.assertTrue(dup_near.is_duplicate)

    def test_source_freshness_and_claim_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cfg = make_test_config(tmp_path)

            src_file = tmp_path / "architecture.md"
            src_file.write_text(
                "# Architecture\n\nPrimary cache layer uses Redis 7 with AOF persistence enabled.\n",
                encoding="utf-8",
            )
            docs = capture_file(src_file, tags=["infra"], config=cfg, save=True)
            for doc in docs:
                index_document(doc, config=cfg)

            # Claim verified while source file matches indexed hash
            v_fresh = verify_claim("Primary cache layer uses Redis 7 with AOF persistence", config=cfg)
            self.assertTrue(v_fresh["verified"])
            self.assertEqual(v_fresh["status"], "verified")
            self.assertEqual(v_fresh["stale_warnings"], [])

            # Mutate local source file -> freshness check flags stale warning
            src_file.write_text(
                "# Architecture\n\nPrimary cache layer migrated to Valkey 8.\n",
                encoding="utf-8",
            )
            v_stale = verify_claim("Primary cache layer uses Redis 7 with AOF persistence", config=cfg)
            self.assertFalse(v_stale["verified"])
            self.assertEqual(v_stale["status"], "stale_evidence")
            self.assertTrue(v_stale["stale_warnings"])

            # Unrelated claim rejected
            v_missing = verify_claim("Mars colony oxygen quota is 42 liters", min_confidence=0.45, config=cfg)
            self.assertFalse(v_missing["verified"])
            self.assertEqual(v_missing["status"], "unverified")


class TestFrameworkMcpCliAndSkillIntegration(unittest.TestCase):
    def test_context_builder_and_workflow_integration(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cursor_dir = tmp_path / ".cursor"
            cursor_dir.mkdir()
            cfg = make_test_config(tmp_path)

            remember_if_novel(
                title="Deploy Checklist",
                content="Always run database migration backup before deploying API release.",
                tags=["deploy"],
                config=cfg,
            )

            cb = ContextBuilder(root=cursor_dir, max_tokens=2000)
            cb.set_second_brain(cfg)
            ctx = cb.build_with_second_brain(
                "database migration backup before deploying API release",
                session_id="cb-sess",
                max_brain_tokens=300,
            )
            self.assertIsNotNone(ctx.second_brain_brief)
            self.assertIn("Deploy Checklist", ctx.text)

            wf = Workflow(root=cursor_dir, memory_path=tmp_path / ".cache" / "memory.json")
            wf.builder.set_second_brain(cfg)
            sug = wf.suggest_from_brain("database migration backup", session_id="wf-sess")
            self.assertTrue(sug.grounded)
            ver = wf.verify_fact("database migration backup before deploying API release")
            self.assertTrue(ver["verified"])

    def test_mcp_jsonrpc_protocol_all_10_tools(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = make_test_config(Path(tmp))

            init_msg = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 1, "method": "initialize"}, config=cfg)
            self.assertEqual(init_msg["result"]["serverInfo"]["name"], "second-brain-mcp")

            list_msg = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, config=cfg)
            tool_names = {t["name"] for t in list_msg["result"]["tools"]}
            expected = {
                "second_brain_suggest",
                "second_brain_get_chunk",
                "second_brain_verify",
                "second_brain_remember",
                "second_brain_supersede",
                "second_brain_search",
                "second_brain_ask",
                "second_brain_capture_note",
                "second_brain_capture_url",
                "second_brain_capture_file",
                "second_brain_ingest",
                "second_brain_stats",
            }
            self.assertTrue(expected <= tool_names)

            rem_resp = handle_jsonrpc_message(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "second_brain_remember",
                        "arguments": {
                            "title": "Token Policy",
                            "content": "Call second_brain_suggest before opening large markdown specs.",
                            "tags": ["token"],
                        },
                    },
                },
                config=cfg,
            )
            self.assertFalse(rem_resp["result"]["isError"])
            rem_data = json.loads(rem_resp["result"]["content"][0]["text"])
            self.assertTrue(rem_data["stored"])

            sug_resp = handle_jsonrpc_message(
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {
                        "name": "second_brain_suggest",
                        "arguments": {
                            "query": "second_brain_suggest large markdown specs",
                            "session_id": "mcp-s1",
                            "max_tokens": 300,
                        },
                    },
                },
                config=cfg,
            )
            self.assertFalse(sug_resp["result"]["isError"])
            sug_data = json.loads(sug_resp["result"]["content"][0]["text"])
            self.assertTrue(sug_data["grounded"])
            self.assertIn("Token Policy", sug_data["brief"])

    def test_cli_brain_subcommands(self):
        repo_root = Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory() as tmp:
            rem = subprocess.run(
                [
                    sys.executable, "-m", "vibe_framework", "brain",
                    "--base-dir", tmp,
                    "remember",
                    "--title", "CLI Decision",
                    "--content", "Use SQLite FTS5 for zero-dependency offline hybrid search.",
                    "--tags", "cli,rag",
                ],
                cwd=str(repo_root),
                capture_output=True,
                text=True,
                check=True,
            )
            rem_json = json.loads(rem.stdout)
            self.assertTrue(rem_json["stored"])

            sug = subprocess.run(
                [
                    sys.executable, "-m", "vibe_framework", "brain",
                    "--base-dir", tmp,
                    "suggest", "SQLite FTS5 offline hybrid search",
                    "--session-id", "cli-s1", "--json",
                ],
                cwd=str(repo_root),
                capture_output=True,
                text=True,
                check=True,
            )
            sug_json = json.loads(sug.stdout)
            self.assertTrue(sug_json["grounded"])

    def test_mcp_configs_installer_and_skills_registered(self):
        repo_root = Path(__file__).resolve().parent.parent

        # MCP Generator includes second-brain by default
        gen = McpConfigGenerator(str(repo_root), target="cursor")
        servers = gen.config.to_dict()["mcpServers"]
        self.assertIn("second-brain", servers)
        self.assertTrue(any("second_brain_server.py" in arg for arg in servers["second-brain"]["args"]))

        # Shared configs & packager & installer
        template = json.loads((repo_root / "tools" / "mcp-config-template.json").read_text(encoding="utf-8"))
        self.assertIn("second-brain", template["mcpServers"])

        mcp_cfg = json.loads((repo_root / "mcp" / "mcp_config.json").read_text(encoding="utf-8"))
        self.assertIn("second-brain", mcp_cfg["mcpServers"])

        build_zip = (repo_root / "vibe-setup-gui-wpf" / "build-zip.ps1").read_text(encoding="utf-8")
        self.assertIn("second_brain_server.py", build_zip)

        installer = (repo_root / "vibe-setup-gui-wpf" / "Services" / "Installer.cs").read_text(encoding="utf-8")
        self.assertIn('entry.ServerKey == "second-brain"', installer)

        # Skills synced across agents & registered in registries
        for rel in (
            "vibe-code-framework/03-skills/ai_second-brain/SKILL.md",
            ".cursor/skills/ai_second-brain/SKILL.md",
            ".agents/skills/ai_second-brain/SKILL.md",
            ".claude/skills/ai_second-brain/SKILL.md",
            ".cursor/commands/second-brain.md",
            ".agents/skills/cmd_second-brain/SKILL.md",
            ".cursor/rules/second-brain-recall.mdc",
            "mcp/second_brain_server.py",
        ):
            self.assertTrue((repo_root / rel).exists(), f"Missing {rel}")

        reg = SkillRegistry()
        self.assertIsNotNone(reg.get("second-brain"))
        self.assertIn("second-brain", CrossAgentSkillRegistry.UNIVERSAL_SKILLS)

        disc = SkillDiscovery()
        detected = [d.skill for d in disc.detect_skills("dùng second-brain để tiết kiệm token và tránh lặp lại")]
        self.assertIn("second-brain", detected)

        cross = CrossAgentSkillDiscovery()
        for agent in ("cursor", "codex", "claude-code"):
            self.assertIn("second-brain", cross.AGENT_SKILL_MAPPINGS[agent])


if __name__ == "__main__":
    unittest.main()
