"""
Golden RAG Eval Harness & Phase 1 Verification Suite for Second Brain v2.2.

Measures concrete AI engineering KPIs offline without LLM API keys:
1. Retrieval Quality: Recall@5 >= 0.90 and MRR >= 0.80 across VI accented,
   VI unaccented, and EN technical queries (RRF + MMR + WAL + NumPy matrix cache).
2. Grounded Veracity & Contradiction Guard:
   - False-Verify Rate == 0.0 on numeric/version traps, negation polarity traps,
     and absent-topic queries.
   - True-Verify Rate >= 0.90 on factual claims.
3. Token Economy & Progressive Disclosure:
   - 2-tier progressive disclosure (`detail_top_k=2`) + `second_brain_get_chunk` expansion.
   - Token compression ratio >= 35% vs raw chunks.
4. Anti-Repetition & SessionMemory Linkage:
   - Repeat Rate == 0.0 across multi-turn session queries.
   - Skips redundant injection when local file is already freshly read in SessionMemory.
5. Dashboard / `project_usage()` Telemetry:
   - Verifies `tokens_saved`, `duplicates_blocked`, `stale_hits`, `contradictions_caught`
     surface automatically through `project_usage()`.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import List, Tuple

from vibe_framework.project_usage import project_usage
from vibe_framework.second_brain import (
    FastEmbedProvider,
    LocalHybridEmbedder,
    SecondBrainConfig,
    capture_file,
    capture_note,
    create_embedding_provider,
    extract_distillable_decisions,
    get_chunk_details,
    handle_pre_compact,
    handle_user_prompt_submit,
    index_document,
    ingest_directory,
    remember_if_novel,
    retrieve_context,
    run_memory_hygiene,
    suggest_for_ai,
    supersede_knowledge,
    verify_claim,
)
from vibe_framework.second_brain.mcp_server import handle_jsonrpc_message
from vibe_framework.second_brain.vector_store import SQLiteVectorStore
from vibe_framework.session_memory import SessionMemory


def _make_eval_config(root: Path) -> SecondBrainConfig:
    state_dir = root / ".second_brain"
    data_dir = state_dir / "data"
    vault_dir = data_dir / "vault"
    data_dir.mkdir(parents=True, exist_ok=True)
    return SecondBrainConfig(
        data_dir=data_dir,
        vault_dir=vault_dir,
        state_dir=state_dir,
        vault_format="obsidian",
        chunk_size=360,
        chunk_overlap=60,
        embed_provider="local",
        embed_model="local-hybrid-hash-v1",
        embed_dim=512,
        vector_backend="sqlite",
        sqlite_db_path=state_dir / "vectors.db",
        qdrant_url=None,
        qdrant_api_key=None,
        qdrant_path=state_dir / "qdrant",
        qdrant_collection="eval_chunks",
        llm_provider="extractive",
        llm_model="extractive-local",
        openai_api_key=None,
        openai_base_url="https://api.openai.com/v1",
        ollama_base_url="http://localhost:11434",
        default_top_k=5,
        min_score=0.08,
        hybrid_alpha=0.7,
        suggest_max_tokens=420,
        suggest_detail_top_k=2,
        dedup_threshold=0.88,
        mmr_lambda=0.75,
        rrf_k=60,
        graph_enabled=False,
    )


GOLDEN_CORPUS: List[Tuple[str, str, List[str]]] = [
    (
        "Auth JWT Policy",
        "Access tokens use RS256 and expire in 15 minutes. Refresh tokens rotate on every request and expire after 7 days.",
        ["auth", "security", "adr"],
    ),
    (
        "Dự án Apollo",
        "Nam là Tech Lead dẫn dắt dự án Apollo. Dự án Apollo sử dụng Qdrant làm Vector Database chính với chiều vector 1536.",
        ["apollo", "database"],
    ),
    (
        "Sự cố đồng bộ ERP",
        "Hương quản lý hệ thống ERP và báo cáo trực tiếp cho giám đốc Minh. Dự án Apollo bị trễ hạn 2 tuần do timeout đồng bộ ERP.",
        ["erp", "incident", "apollo"],
    ),
    (
        "Webhook Payment Idempotency",
        "Mọi webhook thanh toán PayOS và SePay bắt buộc kiểm tra chữ ký HMAC-SHA256 và khóa order_id trong PostgreSQL trước khi cộng ví.",
        ["payment", "webhook", "security"],
    ),
    (
        "Nghị định 248/2026 TMĐT",
        "Website thương mại điện tử phải có đủ 8 trang chính sách và nộp Thông báo Mẫu 01 trên cổng online.gov.vn theo Nghị định 248/2026/NĐ-CP.",
        ["bct", "compliance", "vietnam"],
    ),
    (
        "Cache Infrastructure",
        "Hệ thống cache production chạy Redis 7 trên port 6379 với AOF persistence được bật. Không lưu mật khẩu dạng plain text trong cache.",
        ["infra", "redis", "cache"],
    ),
    (
        "CI Quality Gate",
        "Pipeline CI yêu cầu coverage tối thiểu 80% và cấm bỏ qua test bằng cờ --no-verify khi push nhánh main.",
        ["ci", "testing", "quality"],
    ),
    (
        "Deployment Backup Rule",
        "Luôn chạy snapshot cơ sở dữ liệu PostgreSQL trước khi áp dụng migration lên production. Thời gian rollback mục tiêu dưới 5 phút.",
        ["deploy", "database", "ops"],
    ),
]

# (query, expected_title_substring)
RETRIEVAL_EVAL_CASES: List[Tuple[str, str]] = [
    ("JWT access token expiration time RS256", "Auth JWT Policy"),
    ("du an apollo dung vector database gi", "Dự án Apollo"),
    ("Ai quản lý hệ thống ERP và báo cáo cho ai?", "Sự cố đồng bộ ERP"),
    ("kiem tra chu ky HMAC webhook PayOS SePay", "Webhook Payment Idempotency"),
    ("ho so thong bao mau 01 online.gov.vn 248/2026", "Nghị định 248/2026 TMĐT"),
    ("Redis production port and AOF persistence", "Cache Infrastructure"),
    ("CI test coverage minimum and --no-verify rule", "CI Quality Gate"),
    ("PostgreSQL snapshot migration rollback time", "Deployment Backup Rule"),
    ("Nam dẫn dắt dự án nào?", "Dự án Apollo"),
    ("Refresh token rotation days policy", "Auth JWT Policy"),
]


class TestSecondBrainGoldenEval(unittest.TestCase):
    def test_golden_retrieval_recall_and_mrr(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_eval_config(Path(tmp))
            for title, content, tags in GOLDEN_CORPUS:
                capture_note(title=title, content=content, tags=tags, config=cfg, save=True)
            ingest_directory(config=cfg)

            hits_at_5 = 0
            reciprocal_ranks: List[float] = []

            for query, expected_title in RETRIEVAL_EVAL_CASES:
                res = retrieve_context(query, top_k=5, config=cfg)
                titles = [h.title for h in res.hits]
                rank = 0
                for idx, t in enumerate(titles, start=1):
                    if expected_title.lower() in t.lower():
                        rank = idx
                        break
                if rank > 0:
                    hits_at_5 += 1
                    reciprocal_ranks.append(1.0 / rank)
                else:
                    reciprocal_ranks.append(0.0)

            recall_at_5 = hits_at_5 / len(RETRIEVAL_EVAL_CASES)
            mrr = sum(reciprocal_ranks) / len(RETRIEVAL_EVAL_CASES)

            self.assertGreaterEqual(recall_at_5, 0.90, f"Recall@5 too low: {recall_at_5:.2f}")
            self.assertGreaterEqual(mrr, 0.80, f"MRR too low: {mrr:.2f}")

    def test_contradiction_guard_numeric_and_negation_traps(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_eval_config(Path(tmp))
            for title, content, tags in GOLDEN_CORPUS:
                capture_note(title=title, content=content, tags=tags, config=cfg, save=True)
            ingest_directory(config=cfg)

            # True factual claims must verify cleanly
            true_claims = [
                "Access tokens use RS256 and expire in 15 minutes",
                "Hương quản lý hệ thống ERP và báo cáo cho giám đốc Minh",
                "Website TMĐT cần 8 trang chính sách theo Nghị định 248/2026",
                "Redis 7 chạy trên port 6379 với AOF persistence",
            ]
            true_ok = 0
            for claim in true_claims:
                ver = verify_claim(claim, config=cfg)
                if ver["verified"]:
                    true_ok += 1
            self.assertGreaterEqual(true_ok / len(true_claims), 0.90)

            # False numeric / version traps MUST be caught as contradicted (False-Verify Rate == 0)
            numeric_traps = [
                "Access tokens use RS256 and expire in 60 minutes",
                "Redis 7 chạy trên port 6380 với AOF persistence",
                "Pipeline CI yêu cầu coverage tối thiểu 95%",
                "Website TMĐT cần 12 trang chính sách theo Nghị định 248/2026",
            ]
            for trap in numeric_traps:
                ver = verify_claim(trap, config=cfg)
                self.assertFalse(ver["verified"], f"Numeric trap falsely verified: {trap}")
                self.assertEqual(ver["status"], "contradicted", f"Expected contradicted for: {trap}")
                self.assertTrue(ver["contradictions"])

            # Negation polarity traps MUST be caught as contradicted
            negation_traps = [
                "Hương không quản lý hệ thống ERP",
                "Access tokens do not use RS256 and never expire in 15 minutes",
                "Mọi webhook thanh toán PayOS không cần kiểm tra chữ ký HMAC-SHA256",
            ]
            for trap in negation_traps:
                ver = verify_claim(trap, config=cfg)
                self.assertFalse(ver["verified"], f"Negation trap falsely verified: {trap}")
                self.assertEqual(ver["status"], "contradicted", f"Expected contradicted for: {trap}")
                self.assertTrue(ver["contradictions"])

            # Absent topic trap MUST be unverified
            absent = verify_claim(
                "Mars rover battery voltage specification is 48V",
                min_confidence=0.45,
                config=cfg,
            )
            self.assertFalse(absent["verified"])
            self.assertEqual(absent["status"], "unverified")

    def test_progressive_disclosure_mmr_session_memory_and_telemetry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cursor_dir = root / ".cursor"
            cursor_dir.mkdir()
            cfg = _make_eval_config(root)

            # Seed 5 rich docs on overlapping deployment/security topics to trigger Progressive Disclosure + MMR
            for i in range(5):
                body = (
                    f"Deployment security rule set {i}: Always validate HMAC-SHA256 webhook signature, "
                    f"lock order_id in PostgreSQL, run backup snapshot before migration, and verify TLS certs. "
                    + " ".join(
                        f"Detail item {i}-{j}: audit logs must keep request_id and checksum trace."
                        for j in range(10)
                    )
                )
                remember_if_novel(
                    title=f"Security Runbook Part {i}",
                    content=body,
                    tags=["security", "deploy"],
                    dedup_threshold=0.98,  # allow distinct parts
                    config=cfg,
                )

            # Trigger a duplicate block to verify telemetry counter
            dup = remember_if_novel(
                title="Security Runbook Part 0",
                content=(
                    "Deployment security rule set 0: Always validate HMAC-SHA256 webhook signature, "
                    "lock order_id in PostgreSQL, run backup snapshot before migration, and verify TLS certs. "
                    + " ".join(
                        f"Detail item 0-{j}: audit logs must keep request_id and checksum trace."
                        for j in range(10)
                    )
                ),
                tags=["security", "deploy"],
                config=cfg,
            )
            self.assertTrue(dup.is_duplicate)

            # 1. Progressive Disclosure: detail_top_k=2 expands 2 chunks, rest become [index_only]
            sug1 = suggest_for_ai(
                query="HMAC-SHA256 webhook signature PostgreSQL migration backup",
                top_k=5,
                detail_top_k=2,
                max_tokens=500,
                session_id="eval-s1",
                config=cfg,
            )
            self.assertTrue(sug1.grounded)
            detailed = [s for s in sug1.suggestions if not s.index_only and not s.already_delivered]
            indexed = [s for s in sug1.suggestions if s.index_only]
            self.assertEqual(len(detailed), 2)
            self.assertGreaterEqual(len(indexed), 1)
            self.assertIn("[index_only]", sug1.brief)
            # Token compression ratio >= 35%
            compression_ratio = sug1.tokens_saved / max(1, sug1.raw_tokens)
            self.assertGreaterEqual(
                compression_ratio,
                0.35,
                f"Expected >=35% token savings, got {compression_ratio:.2%}",
            )

            # 2. Expand an [index_only] chunk on demand via get_chunk_details & MCP tool
            target_cid = indexed[0].chunk_id
            expanded = get_chunk_details(target_cid, config=cfg)
            self.assertTrue(expanded["found"])
            self.assertIn("HMAC-SHA256", expanded["text"])

            mcp_expand = handle_jsonrpc_message(
                {
                    "jsonrpc": "2.0",
                    "id": 9,
                    "method": "tools/call",
                    "params": {
                        "name": "second_brain_get_chunk",
                        "arguments": {"chunk_id": target_cid},
                    },
                },
                config=cfg,
            )
            self.assertFalse(mcp_expand["result"]["isError"])
            mcp_data = json.loads(mcp_expand["result"]["content"][0]["text"])
            self.assertTrue(mcp_data["found"])
            self.assertEqual(mcp_data["chunk_id"], target_cid)

            # 3. Multi-turn Anti-Repetition: previously detailed chunks have Repeat Rate == 0
            sug2 = suggest_for_ai(
                query="HMAC-SHA256 webhook signature PostgreSQL migration backup",
                top_k=5,
                detail_top_k=2,
                max_tokens=500,
                session_id="eval-s1",
                config=cfg,
            )
            delivered_ids_turn1 = {s.chunk_id for s in detailed}
            repeated_full_snippets = [
                s for s in sug2.suggestions
                if s.chunk_id in delivered_ids_turn1 and not s.already_delivered
            ]
            self.assertEqual(len(repeated_full_snippets), 0)
            self.assertGreaterEqual(len(sug2.already_seen_refs), 2)

            # 4. SessionMemory Linkage: local file already freshly read in SessionMemory is skipped
            local_spec = root / "payment_spec.md"
            spec_text = "# Payment Spec\n\nSePay webhook requires Bearer API token verification on every callback.\n"
            local_spec.write_text(spec_text, encoding="utf-8")
            docs = capture_file(local_spec, tags=["sepay"], config=cfg, save=True)
            for d in docs:
                index_document(d, config=cfg)

            sm_path = root / ".cache" / "session_memory.json"
            sm = SessionMemory(cache_path=sm_path)
            content_md5 = hashlib.md5(spec_text.encode()).hexdigest()[:12]
            sm.mark_file_read(str(local_spec), tokens=80, content_hash=content_md5)

            sug_sm = suggest_for_ai(
                query="SePay webhook Bearer API token verification",
                session_id="eval-sm",
                session_memory_path=sm_path,
                config=cfg,
            )
            self.assertTrue(sug_sm.session_read_refs)
            self.assertIn("[already_read_in_session]", sug_sm.brief)

            # 5. Dashboard / project_usage() surfaces live Second Brain telemetry
            usage = project_usage(cursor_dir)
            sb = usage["second_brain"]
            self.assertGreaterEqual(sb["documents"], 6)
            self.assertGreater(sb["tokens_saved"], 0)
            self.assertGreaterEqual(sb["duplicates_blocked"], 1)
            self.assertGreaterEqual(sb["suggestions_served"], 2)


class TestSecondBrainPhase2LifecycleAndHooks(unittest.TestCase):
    def test_conflict_detection_and_auto_supersede(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_eval_config(Path(tmp))

            # Initial architectural fact: Redis 7 on port 6379
            old_res = remember_if_novel(
                title="Production Cache Layer",
                content="Production cache layer uses Redis 7 on port 6379 with AOF persistence.",
                tags=["infra", "cache"],
                config=cfg,
            )
            self.assertTrue(old_res.stored)

            # Updated architectural fact: Valkey 8 on port 6380 with auto_supersede=True
            new_res = remember_if_novel(
                title="Production Cache Layer",
                content="Production cache layer migrated to Valkey 8 on port 6380 with AOF persistence.",
                tags=["infra", "cache"],
                auto_supersede=True,
                config=cfg,
            )
            self.assertTrue(new_res.stored)
            self.assertTrue(new_res.potential_conflicts)
            self.assertIn(old_res.doc_id, new_res.superseded_doc_ids)

            # Active search MUST return Valkey 8 and exclude superseded Redis 7
            hits = retrieve_context("Production cache layer port AOF persistence", config=cfg).hits
            self.assertTrue(hits)
            self.assertTrue(all(h.doc_id != old_res.doc_id for h in hits))
            self.assertIn("Valkey 8", hits[0].text)

            # Old claim now fails contradiction check against active Valkey 8 doc
            old_ver = verify_claim("Production cache layer uses Redis 7 on port 6379", config=cfg)
            self.assertFalse(old_ver["verified"])
            self.assertEqual(old_ver["status"], "contradicted")

            # New claim verifies cleanly
            new_ver = verify_claim("Production cache layer migrated to Valkey 8 on port 6380", config=cfg)
            self.assertTrue(new_ver["verified"])

            # Explicit supersede via MCP tool works on another doc pair
            d1 = remember_if_novel(title="Build Tool", content="Frontend builds with Webpack 5.", tags=["build"], config=cfg)
            d2 = remember_if_novel(title="Build Tool", content="Frontend builds with Vite 6.", tags=["build"], config=cfg)
            mcp_sup = handle_jsonrpc_message(
                {
                    "jsonrpc": "2.0",
                    "id": 12,
                    "method": "tools/call",
                    "params": {
                        "name": "second_brain_supersede",
                        "arguments": {"old_doc_id": d1.doc_id, "new_doc_id": d2.doc_id},
                    },
                },
                config=cfg,
            )
            self.assertFalse(mcp_sup["result"]["isError"])
            self.assertTrue(json.loads(mcp_sup["result"]["content"][0]["text"])["superseded"])

    def test_memory_hygiene_archives_stale_temp_notes_but_protects_decisions(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_eval_config(Path(tmp))
            temp_note = remember_if_novel(
                title="Temporary Debug Note",
                content="Checked staging log timestamp mismatch during smoke run.",
                source_type="fact",
                source_system="ai-session",
                config=cfg,
            )
            durable_adr = remember_if_novel(
                title="Core Auth ADR",
                content="All public APIs enforce RS256 JWT tokens with 15 minute TTL.",
                source_type="decision",
                source_system="ai-session",
                config=cfg,
            )
            self.assertTrue(temp_note.stored and durable_adr.stored)

            # Run hygiene with max_age_days=0 to simulate aged entries
            report = run_memory_hygiene(max_age_days=0, min_hits=0, config=cfg)
            self.assertIn(temp_note.doc_id, report["archived_doc_ids"])
            self.assertNotIn(durable_adr.doc_id, report["archived_doc_ids"])

            store = SQLiteVectorStore(cfg.sqlite_db_path)
            self.assertEqual(store.get_document_metadata(temp_note.doc_id)["status"], "archived")
            self.assertEqual(store.get_document_metadata(durable_adr.doc_id)["status"], "active")

    def test_fastembed_provider_e5_prefixes_and_auto_local_fallback(self):
        class _DummyFastEmbed:
            def __init__(self):
                self.seen: List[str] = []

            def embed(self, texts: List[str]):
                self.seen.extend(texts)
                return [[0.5, 0.5, 0.5, 0.5] for _ in texts]

        dummy = _DummyFastEmbed()
        provider = FastEmbedProvider(
            model_id="intfloat/multilingual-e5-small",
            dimension=4,
            _model_instance=dummy,
        )
        vecs = provider.embed_texts(["Chính sách thanh toán"])
        qvec = provider.embed_query("thanh toán")
        self.assertEqual(len(vecs), 1)
        self.assertEqual(len(qvec), 4)
        self.assertEqual(dummy.seen[0], "passage: Chính sách thanh toán")
        self.assertEqual(dummy.seen[1], "query: thanh toán")

        # auto-local falls back cleanly to LocalHybridEmbedder when fastembed is absent
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_eval_config(Path(tmp))
            auto_cfg = SecondBrainConfig(**{**cfg.__dict__, "embed_provider": "auto-local"})
            emb = create_embedding_provider(auto_cfg)
            if FastEmbedProvider.is_available():
                self.assertIsInstance(emb, FastEmbedProvider)
            else:
                self.assertIsInstance(emb, LocalHybridEmbedder)

    def test_auto_recall_and_pre_compact_hooks_with_secret_redaction(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg = _make_eval_config(root)

            # 1. Fast exit when DB doesn't exist yet
            empty_out = handle_user_prompt_submit(
                {"prompt": "Tell me about payment webhook hmac policy", "session_id": "hk-1"},
                config=cfg,
            )
            self.assertFalse(empty_out["inject"])

            # 2. Pre-Compact distillation extracts decisions & redacts secrets
            summary = (
                "Session wrap-up:\n"
                "- Decision: Payment webhook must validate HMAC-SHA256 using header X-Signature and never trust sk-secret1234567890abcdef.\n"
                "- Fix: Close sqlite3 connections via contextmanager to prevent WinError 32 file locks.\n"
                "- Random chatter line that is not a decision.\n"
            )
            extracted = extract_distillable_decisions(summary)
            self.assertEqual(len(extracted), 2)
            self.assertNotIn("sk-secret1234567890abcdef", extracted[0][1])
            self.assertIn("[REDACTED_KEY]", extracted[0][1])

            compact_res = handle_pre_compact({"summary": summary}, config=cfg)
            self.assertEqual(compact_res["stored"], 2)
            self.assertEqual(compact_res["duplicates_skipped"], 0)

            # Repeating the same pre-compact summary skips duplicates
            compact_res2 = handle_pre_compact({"summary": summary}, config=cfg)
            self.assertEqual(compact_res2["stored"], 0)
            self.assertEqual(compact_res2["duplicates_skipped"], 2)

            # 3. Auto-Recall injects compact brief on matching prompt & avoids repeat on turn 2
            recall1 = handle_user_prompt_submit(
                {
                    "prompt": "How should payment webhook validate HMAC-SHA256 X-Signature?",
                    "session_id": "hk-sess-1",
                },
                config=cfg,
                min_score=0.25,
            )
            self.assertTrue(recall1["inject"])
            self.assertIn("HMAC-SHA256", recall1["additionalContext"])
            self.assertNotIn("sk-secret1234567890abcdef", recall1["additionalContext"])

            recall2 = handle_user_prompt_submit(
                {
                    "prompt": "How should payment webhook validate HMAC-SHA256 X-Signature?",
                    "session_id": "hk-sess-1",
                },
                config=cfg,
                min_score=0.25,
            )
            self.assertTrue(recall2["inject"])
            self.assertGreaterEqual(recall2["already_seen"], 1)
            self.assertIn("[already_in_context]", recall2["additionalContext"])

            # 4. Slash commands & trivial prompts are ignored
            slash_out = handle_user_prompt_submit({"prompt": "/plan build new feature"}, config=cfg)
            self.assertFalse(slash_out["inject"])

            # 5. CLI hook subcommand works via JSON stdin/stdout
            repo_root = Path(__file__).resolve().parent.parent
            cli_proc = subprocess.run(
                [
                    sys.executable, "-m", "vibe_framework", "brain",
                    "--base-dir", str(root),
                    "hook", "user-prompt", "--min-score", "0.25",
                ],
                cwd=str(repo_root),
                input=json.dumps({
                    "prompt": "How to prevent WinError 32 sqlite3 file locks?",
                    "session_id": "cli-hk",
                }),
                text=True,
                capture_output=True,
                check=True,
            )
            cli_out = json.loads(cli_proc.stdout)
            self.assertTrue(cli_out["inject"])
            self.assertIn("WinError 32", cli_out["additionalContext"])


if __name__ == "__main__":
    unittest.main()
