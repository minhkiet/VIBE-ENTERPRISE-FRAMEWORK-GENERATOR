"""CLI subcommands for `vibe-framework brain ...` (Second Brain)."""

from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional

from .advisor import (
    get_chunk_details,
    remember_if_novel,
    run_memory_hygiene,
    suggest_for_ai,
    supersede_knowledge,
    verify_claim,
)
from .hooks import handle_pre_compact, handle_user_prompt_submit
from .capture import (
    capture_file,
    capture_logseq,
    capture_note,
    capture_notion_api,
    capture_notion_export,
    capture_obsidian,
    capture_url,
)
from .config import load_config
from .embeddings import create_embedding_provider
from .ingest import index_document, ingest_directory
from .mcp_server import run_mcp_stdio_server
from .retrieve import query_second_brain, retrieve_context
from .vector_store import create_vector_store


def _parse_tags(raw: Optional[str]) -> List[str]:
    if not raw:
        return []
    return [t.strip().lstrip("#") for t in raw.split(",") if t.strip()]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vibe-framework brain",
        description="Second Brain CLI — Token-Saving Grounded RAG, Verification & Anti-Repetition",
    )
    parser.add_argument(
        "--base-dir",
        default=None,
        help="Workspace base directory for .second_brain/ state and vault",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # ---- PROACTIVE AI ADVISOR ----
    sug = subparsers.add_parser(
        "suggest",
        help="Build compact token-budgeted grounded brief for AI (with anti-repetition)",
    )
    sug.add_argument("query")
    sug.add_argument("--max-tokens", type=int, default=600)
    sug.add_argument("--top-k", type=int, default=5)
    sug.add_argument("--detail-top-k", type=int, default=2)
    sug.add_argument("--session-id", default=None)
    sug.add_argument("--no-skip-seen", action="store_true")
    sug.add_argument("--ignore-session-memory", action="store_true")
    sug.add_argument("--source-type", default=None)
    sug.add_argument("--source-system", default=None)
    sug.add_argument("--tags", default="")
    sug.add_argument("--json", dest="as_json", action="store_true")

    gc = subparsers.add_parser(
        "get-chunk",
        help="Progressive Disclosure Layer 2: fetch full text & freshness for a chunk_id",
    )
    gc.add_argument("chunk_id")

    ver = subparsers.add_parser(
        "verify",
        help="Verify a claim against grounded Second Brain evidence + freshness check",
    )
    ver.add_argument("claim")
    ver.add_argument("--top-k", type=int, default=5)
    ver.add_argument("--min-confidence", type=float, default=0.22)
    ver.add_argument("--source-type", default=None)
    ver.add_argument("--tags", default="")
    ver.add_argument("--json", dest="as_json", action="store_true")

    rem = subparsers.add_parser(
        "remember",
        help="Store a decision/fact only if novel (exact & semantic deduplication)",
    )
    rem.add_argument("--title", required=True)
    rem.add_argument("--content", required=True)
    rem.add_argument("--tags", default="")
    rem.add_argument("--type", dest="source_type", default="decision")
    rem.add_argument("--system", dest="source_system", default="ai-session")
    rem.add_argument("--dedup-threshold", type=float, default=None)
    rem.add_argument("--auto-supersede", action="store_true")
    rem.add_argument("--supersede", default="", help="Comma-separated old doc_ids to supersede")
    rem.add_argument("--force", action="store_true")

    sup = subparsers.add_parser("supersede", help="Mark an outdated document as superseded by a newer one")
    sup.add_argument("old_doc_id")
    sup.add_argument("new_doc_id")

    hyg = subparsers.add_parser("hygiene", help="Archive stale unused temporary ai-session notes")
    hyg.add_argument("--max-age-days", type=int, default=30)
    hyg.add_argument("--min-hits", type=int, default=0)

    hk = subparsers.add_parser("hook", help="Run JSON stdin/stdout hook handler (user-prompt | pre-compact)")
    hk.add_argument("event", choices=["user-prompt", "pre-compact"])
    hk.add_argument("--min-score", type=float, default=0.38)
    hk.add_argument("--max-tokens", type=int, default=320)

    # ---- STAGE 1: CAPTURE ----
    cap = subparsers.add_parser(
        "capture",
        help="Capture notes, PDFs, links, emails, audio, Obsidian/Logseq/Notion",
    )
    cap_sub = cap.add_subparsers(dest="capture_type", required=True)

    cap_note = cap_sub.add_parser("note", help="Capture a markdown note into central vault")
    cap_note.add_argument("--title", required=True)
    cap_note.add_argument("--content", required=True)
    cap_note.add_argument("--tags", default="")
    cap_note.add_argument("--system", default="vault")
    cap_note.add_argument("--no-index", action="store_true")

    cap_url = cap_sub.add_parser("url", help="Fetch and capture a web page into central vault")
    cap_url.add_argument("url")
    cap_url.add_argument("--title", default=None)
    cap_url.add_argument("--tags", default="")
    cap_url.add_argument("--no-index", action="store_true")

    cap_file = cap_sub.add_parser("file", help="Capture PDF, email, audio, HTML, MD, Notion JSON")
    cap_file.add_argument("path")
    cap_file.add_argument("--tags", default="")
    cap_file.add_argument("--no-index", action="store_true")

    cap_obs = cap_sub.add_parser("obsidian", help="Import an Obsidian vault directory")
    cap_obs.add_argument("vault_path")
    cap_obs.add_argument("--no-index", action="store_true")

    cap_log = cap_sub.add_parser("logseq", help="Import a Logseq graph directory")
    cap_log.add_argument("graph_path")
    cap_log.add_argument("--no-index", action="store_true")

    cap_not = cap_sub.add_parser("notion", help="Import from Notion export or live Notion API")
    cap_not.add_argument("--export", dest="export_path", default=None)
    cap_not.add_argument("--page-id", default=None)
    cap_not.add_argument("--database-id", default=None)
    cap_not.add_argument("--no-index", action="store_true")

    # ---- STAGE 2: INGEST ----
    ing = subparsers.add_parser("ingest", help="Chunk, embed, and sync data/ + vault/ into Vector DB")
    ing.add_argument("--data-dir", default=None)
    ing.add_argument("--force", action="store_true")
    ing.add_argument("--no-prune", action="store_true")
    ing.add_argument("--with-graph", action="store_true")

    # ---- STAGE 3: SEARCH ----
    sea = subparsers.add_parser("search", help="Semantic + Hybrid FTS5 vector search")
    sea.add_argument("query")
    sea.add_argument("--top-k", type=int, default=5)
    sea.add_argument("--source-type", default=None)
    sea.add_argument("--source-system", default=None)
    sea.add_argument("--tags", default="")
    sea.add_argument("--json", dest="as_json", action="store_true")

    # ---- STAGE 4: ASK / RAG ----
    for cmd_name in ("ask", "query"):
        q = subparsers.add_parser(cmd_name, help="Run grounded RAG with inline citations")
        q.add_argument("question")
        q.add_argument("--top-k", type=int, default=5)
        q.add_argument("--depth", type=int, default=2)
        q.add_argument("--source-type", default=None)
        q.add_argument("--source-system", default=None)
        q.add_argument("--tags", default="")
        q.add_argument("--json", dest="as_json", action="store_true")

    # ---- STATS / API / MCP ----
    subparsers.add_parser("stats", help="Show Vector DB, vault, and token savings statistics")
    srv = subparsers.add_parser("serve", help="Run FastAPI HTTP server")
    srv.add_argument("--host", default="127.0.0.1")
    srv.add_argument("--port", type=int, default=8080)
    subparsers.add_parser("mcp", help="Run MCP stdio server for AI assistants")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    parser = build_parser()
    args = parser.parse_args(argv)
    cfg = load_config(base_dir=args.base_dir)

    if args.command == "suggest":
        res = suggest_for_ai(
            query=args.query,
            max_tokens=args.max_tokens,
            top_k=args.top_k,
            detail_top_k=args.detail_top_k,
            session_id=args.session_id,
            skip_seen=not args.no_skip_seen,
            respect_session_memory=not args.ignore_session_memory,
            source_type=args.source_type,
            source_system=args.source_system,
            tags=_parse_tags(args.tags) or None,
            config=cfg,
        )
        if args.as_json:
            print(json.dumps(res.to_dict(), ensure_ascii=False, indent=2))
        else:
            print(res.brief or "No grounded suggestions found in Second Brain.")
            print(
                f"\n[Tokens: {res.budgeted_tokens}/{res.max_tokens}, saved={res.tokens_saved}, "
                f"grounded={res.grounded}, seen_skipped={len(res.already_seen_refs)}, "
                f"index_only={len(res.index_only_refs)}]"
            )
        return 0

    if args.command == "get-chunk":
        print(json.dumps(get_chunk_details(args.chunk_id, config=cfg), ensure_ascii=False, indent=2))
        return 0

    if args.command == "verify":
        res = verify_claim(
            claim=args.claim,
            top_k=args.top_k,
            min_confidence=args.min_confidence,
            source_type=args.source_type,
            tags=_parse_tags(args.tags) or None,
            config=cfg,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.command == "remember":
        supersede_ids = [s.strip() for s in args.supersede.split(",") if s.strip()] if args.supersede else None
        res = remember_if_novel(
            title=args.title,
            content=args.content,
            tags=_parse_tags(args.tags),
            source_type=args.source_type,
            source_system=args.source_system,
            dedup_threshold=args.dedup_threshold,
            auto_supersede=args.auto_supersede,
            supersede_doc_ids=supersede_ids,
            force=args.force,
            config=cfg,
        )
        print(json.dumps(res.to_dict(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "supersede":
        print(
            json.dumps(
                supersede_knowledge(args.old_doc_id, args.new_doc_id, config=cfg),
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if args.command == "hygiene":
        print(
            json.dumps(
                run_memory_hygiene(
                    max_age_days=args.max_age_days,
                    min_hits=args.min_hits,
                    config=cfg,
                ),
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if args.command == "hook":
        raw_stdin = sys.stdin.read().strip()
        try:
            payload = json.loads(raw_stdin) if raw_stdin else {}
        except json.JSONDecodeError:
            payload = {}
        if args.event == "user-prompt":
            out = handle_user_prompt_submit(
                payload,
                config=cfg,
                min_score=args.min_score,
                max_tokens=args.max_tokens,
            )
        else:
            out = handle_pre_compact(payload, config=cfg)
        print(json.dumps(out, ensure_ascii=False))
        return 0

    if args.command == "capture":
        docs = []
        if args.capture_type == "note":
            docs = [
                capture_note(
                    title=args.title,
                    content=args.content,
                    tags=_parse_tags(args.tags),
                    source_system=args.system,
                    config=cfg,
                    save=True,
                )
            ]
        elif args.capture_type == "url":
            docs = [
                capture_url(
                    url=args.url,
                    tags=_parse_tags(args.tags),
                    title_override=args.title,
                    config=cfg,
                    save=True,
                )
            ]
        elif args.capture_type == "file":
            docs = capture_file(args.path, tags=_parse_tags(args.tags), config=cfg, save=True)
        elif args.capture_type == "obsidian":
            docs = capture_obsidian(args.vault_path, config=cfg, save=True)
        elif args.capture_type == "logseq":
            docs = capture_logseq(args.graph_path, config=cfg, save=True)
        elif args.capture_type == "notion":
            if args.export_path:
                docs = capture_notion_export(args.export_path, config=cfg, save=True)
            else:
                docs = capture_notion_api(
                    page_id=args.page_id,
                    database_id=args.database_id,
                    config=cfg,
                    save=True,
                )

        total_chunks = 0
        if not args.no_index:
            for d in docs:
                total_chunks += index_document(d, config=cfg)

        print(
            json.dumps(
                {
                    "captured": len(docs),
                    "indexed_chunks": total_chunks,
                    "vault_paths": [d.vault_path for d in docs],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if args.command == "ingest":
        report = ingest_directory(
            data_dir=args.data_dir,
            config=cfg,
            force=args.force,
            prune_deleted=not args.no_prune,
            with_graph=True if args.with_graph else None,
        )
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "search":
        retrieved = retrieve_context(
            question=args.query,
            top_k=args.top_k,
            source_type=args.source_type,
            source_system=args.source_system,
            tags=_parse_tags(args.tags) or None,
            config=cfg,
        )
        if args.as_json:
            print(
                json.dumps(
                    {
                        "query": retrieved.query,
                        "backend": retrieved.backend,
                        "embed_model": retrieved.embed_model,
                        "hits": [h.to_dict() for h in retrieved.hits],
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
        else:
            print(retrieved.format_context() or "No matching chunks found.")
        return 0

    if args.command in {"ask", "query"}:
        result = query_second_brain(
            question=args.question,
            similarity_top_k=args.top_k,
            path_depth=args.depth,
            source_type=args.source_type,
            source_system=args.source_system,
            tags=_parse_tags(args.tags) or None,
            config=cfg,
        )
        if args.as_json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(result["answer"])
            if result["citations"]:
                print("\nSources:")
                for c in result["citations"]:
                    print(f"  {c}")
        return 0

    if args.command == "stats":
        emb = create_embedding_provider(cfg)
        store = create_vector_store(cfg, vector_size=emb.dimension)
        info = store.stats()
        info["vault_dir"] = str(cfg.vault_dir)
        info["embed_provider"] = cfg.embed_provider
        info["llm_provider"] = cfg.llm_provider
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return 0

    if args.command == "serve":
        import uvicorn
        from .api import create_app

        uvicorn.run(create_app(cfg), host=args.host, port=args.port)
        return 0

    if args.command == "mcp":
        run_mcp_stdio_server(cfg)
        return 0

    return 0
