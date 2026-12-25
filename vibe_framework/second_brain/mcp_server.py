from __future__ import annotations

import json
import sys
from typing import Any, Dict, List, Optional

from .advisor import (
    get_chunk_details,
    remember_if_novel,
    run_memory_hygiene,
    suggest_for_ai,
    supersede_knowledge,
    verify_claim,
)
from .capture import capture_file, capture_note, capture_url
from .config import SecondBrainConfig, load_config
from .embeddings import create_embedding_provider
from .ingest import index_document, ingest_directory
from .retrieve import retrieve_context
from .synthesize import synthesize_answer
from .vector_store import create_vector_store

PROTOCOL_VERSION = "2024-11-05"

MCP_TOOLS: List[Dict[str, Any]] = [
    {
        "name": "second_brain_suggest",
        "description": (
            "Proactively suggest a compact, token-budgeted, citation-grounded knowledge brief "
            "for the AI assistant before reading files or starting work. Checks source freshness "
            "and skips chunks already delivered in the same session_id to avoid repetition and save tokens."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Current user prompt, task, or topic"},
                "max_tokens": {"type": "integer", "default": 600, "minimum": 100, "maximum": 4000},
                "top_k": {"type": "integer", "default": 5, "minimum": 1, "maximum": 20},
                "detail_top_k": {
                    "type": "integer",
                    "default": 2,
                    "minimum": 1,
                    "maximum": 10,
                    "description": "Progressive disclosure: number of top hits to expand with snippets (rest return 1-line index pointers)",
                },
                "session_id": {
                    "type": "string",
                    "description": "Optional AI session ID to avoid repeating previously delivered chunks",
                },
                "skip_seen": {"type": "boolean", "default": True},
                "respect_session_memory": {
                    "type": "boolean",
                    "default": True,
                    "description": "Skip chunks from local files already freshly read in SessionMemory",
                },
                "source_type": {"type": "string"},
                "source_system": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["query"],
        },
    },
    {
        "name": "second_brain_get_chunk",
        "description": (
            "Progressive Disclosure Layer 2: expand a single chunk_id returned as [index_only] "
            "by second_brain_suggest into its full grounded text and live source freshness status."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "chunk_id": {"type": "string", "description": "Chunk ID from second_brain_suggest or second_brain_search"},
            },
            "required": ["chunk_id"],
        },
    },
    {
        "name": "second_brain_verify",
        "description": (
            "Verify a claim or fact against grounded Second Brain knowledge with inline citations "
            "and local source freshness detection to prevent hallucination and outdated answers."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "claim": {"type": "string", "description": "Statement or fact to verify"},
                "top_k": {"type": "integer", "default": 5, "minimum": 1, "maximum": 20},
                "min_confidence": {"type": "number", "default": 0.22, "minimum": 0.0, "maximum": 1.0},
                "source_type": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["claim"],
        },
    },
    {
        "name": "second_brain_remember",
        "description": (
            "Save a verified decision, root cause, or fact into Second Brain ONLY if it is novel "
            "(deduplicates exact and near-duplicate entries, flags potential conflicts with older "
            "notes, and optionally supersedes outdated conflicting docs)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "content": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
                "source_type": {"type": "string", "default": "decision"},
                "source_system": {"type": "string", "default": "ai-session"},
                "dedup_threshold": {"type": "number", "default": 0.88},
                "force": {"type": "boolean", "default": False},
                "auto_supersede": {
                    "type": "boolean",
                    "default": False,
                    "description": "Automatically mark conflicting outdated docs as superseded by this new entry",
                },
                "supersede_doc_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Explicit list of outdated doc_ids to mark as superseded",
                },
            },
            "required": ["title", "content"],
        },
    },
    {
        "name": "second_brain_supersede",
        "description": (
            "Explicitly mark an outdated Second Brain document as superseded by a newer document "
            "so stale or contradicted facts no longer appear in active retrieval."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "old_doc_id": {"type": "string", "description": "Outdated document ID to retire"},
                "new_doc_id": {"type": "string", "description": "Replacement document ID"},
            },
            "required": ["old_doc_id", "new_doc_id"],
        },
    },
    {
        "name": "second_brain_search",
        "description": (
            "Semantic + hybrid search across the personal Second Brain (notes, PDFs, links, "
            "emails, audio transcripts, Obsidian, Logseq, Notion). Returns ranked context chunks "
            "with citations so the AI assistant can answer accurately without hallucinating."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Natural language search query"},
                "top_k": {"type": "integer", "default": 5, "minimum": 1, "maximum": 20},
                "source_type": {
                    "type": "string",
                    "description": "Filter by source type: note, pdf, link, email, audio, obsidian, logseq, notion, decision, fact",
                },
                "source_system": {
                    "type": "string",
                    "description": "Filter by source system: vault, obsidian, logseq, notion, web, email, audio, pdf, ai-session",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional list of required tags",
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "second_brain_ask",
        "description": (
            "Full RAG query (Retrieve + Synthesize): searches the Second Brain and synthesizes "
            "a strictly grounded answer with inline citations [1], [2]."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {"type": "string", "description": "Question to answer from personal knowledge"},
                "top_k": {"type": "integer", "default": 5, "minimum": 1, "maximum": 20},
                "source_type": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["question"],
        },
    },
    {
        "name": "second_brain_capture_note",
        "description": "Save a new note/insight into the central Second Brain vault and embed it immediately.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "content": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
                "source_system": {"type": "string", "default": "vault"},
            },
            "required": ["title", "content"],
        },
    },
    {
        "name": "second_brain_capture_url",
        "description": "Fetch a web link, extract clean Markdown into the central vault, and embed it.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["url"],
        },
    },
    {
        "name": "second_brain_capture_file",
        "description": "Capture a local file (PDF, email .eml/.mbox, audio, markdown, HTML, Notion JSON) into the vault and embed it.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["path"],
        },
    },
    {
        "name": "second_brain_ingest",
        "description": "Incrementally scan, chunk, and embed new or updated documents from data/ and vault/.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "data_dir": {"type": "string"},
                "force": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "second_brain_stats",
        "description": "Return indexed document/chunk counts, token savings, vector backend, and embedding model info.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def execute_tool(
    name: str,
    arguments: Dict[str, Any],
    config: Optional[SecondBrainConfig] = None,
) -> Dict[str, Any]:
    cfg = config or load_config()

    if name == "second_brain_suggest":
        result = suggest_for_ai(
            query=str(arguments["query"]),
            max_tokens=arguments.get("max_tokens"),
            top_k=arguments.get("top_k"),
            detail_top_k=arguments.get("detail_top_k"),
            session_id=arguments.get("session_id"),
            skip_seen=bool(arguments.get("skip_seen", True)),
            respect_session_memory=bool(arguments.get("respect_session_memory", True)),
            source_type=arguments.get("source_type"),
            source_system=arguments.get("source_system"),
            tags=arguments.get("tags"),
            config=cfg,
        )
        return result.to_dict()

    if name == "second_brain_get_chunk":
        return get_chunk_details(chunk_id=str(arguments["chunk_id"]), config=cfg)

    if name == "second_brain_verify":
        return verify_claim(
            claim=str(arguments["claim"]),
            top_k=int(arguments.get("top_k", 5)),
            min_confidence=float(arguments.get("min_confidence", 0.22)),
            source_type=arguments.get("source_type"),
            tags=arguments.get("tags"),
            config=cfg,
        )

    if name == "second_brain_remember":
        res = remember_if_novel(
            title=str(arguments["title"]),
            content=str(arguments["content"]),
            tags=arguments.get("tags") or [],
            source_type=str(arguments.get("source_type") or "decision"),
            source_system=str(arguments.get("source_system") or "ai-session"),
            dedup_threshold=arguments.get("dedup_threshold"),
            force=bool(arguments.get("force", False)),
            auto_supersede=bool(arguments.get("auto_supersede", False)),
            supersede_doc_ids=arguments.get("supersede_doc_ids"),
            config=cfg,
        )
        return res.to_dict()

    if name == "second_brain_supersede":
        return supersede_knowledge(
            old_doc_id=str(arguments["old_doc_id"]),
            new_doc_id=str(arguments["new_doc_id"]),
            config=cfg,
        )

    if name == "second_brain_search":
        retrieved = retrieve_context(
            question=str(arguments["query"]),
            top_k=arguments.get("top_k"),
            source_type=arguments.get("source_type"),
            source_system=arguments.get("source_system"),
            tags=arguments.get("tags"),
            config=cfg,
        )
        return {
            "query": retrieved.query,
            "backend": retrieved.backend,
            "hits": [h.to_dict() for h in retrieved.hits],
            "formatted_context": retrieved.format_context(),
        }

    if name == "second_brain_ask":
        question = str(arguments["question"])
        retrieved = retrieve_context(
            question=question,
            top_k=arguments.get("top_k"),
            source_type=arguments.get("source_type"),
            tags=arguments.get("tags"),
            config=cfg,
        )
        rag = synthesize_answer(question=question, retrieved=retrieved, config=cfg)
        return rag.to_dict()

    if name == "second_brain_capture_note":
        doc = capture_note(
            title=str(arguments["title"]),
            content=str(arguments["content"]),
            tags=arguments.get("tags") or [],
            source_system=str(arguments.get("source_system") or "vault"),
            config=cfg,
            save=True,
        )
        chunks = index_document(doc, config=cfg)
        return {
            "doc_id": doc.doc_id,
            "title": doc.title,
            "vault_path": doc.vault_path,
            "indexed_chunks": chunks,
        }

    if name == "second_brain_capture_url":
        doc = capture_url(
            url=str(arguments["url"]),
            tags=arguments.get("tags") or [],
            config=cfg,
            save=True,
        )
        chunks = index_document(doc, config=cfg)
        return {
            "doc_id": doc.doc_id,
            "title": doc.title,
            "vault_path": doc.vault_path,
            "indexed_chunks": chunks,
        }

    if name == "second_brain_capture_file":
        docs = capture_file(
            file_path=str(arguments["path"]),
            tags=arguments.get("tags") or [],
            config=cfg,
            save=True,
        )
        chunks = sum(index_document(d, config=cfg) for d in docs)
        return {
            "captured_docs": len(docs),
            "vault_paths": [d.vault_path for d in docs],
            "indexed_chunks": chunks,
        }

    if name == "second_brain_ingest":
        report = ingest_directory(
            data_dir=arguments.get("data_dir"),
            config=cfg,
            force=bool(arguments.get("force", False)),
        )
        return report.to_dict()

    if name == "second_brain_stats":
        emb = create_embedding_provider(cfg)
        store = create_vector_store(cfg, vector_size=emb.dimension)
        return store.stats()

    raise ValueError(f"Unknown MCP tool: {name}")


def handle_jsonrpc_message(
    message: Dict[str, Any],
    config: Optional[SecondBrainConfig] = None,
) -> Optional[Dict[str, Any]]:
    """Process one JSON-RPC 2.0 MCP request and return a response dict (or None for notifications)."""
    method = message.get("method", "")
    req_id = message.get("id")
    params = message.get("params") or {}

    if method == "notifications/initialized" or req_id is None:
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "second-brain-mcp", "version": "2.3.0"},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS}}

    if method == "tools/call":
        tool_name = str(params.get("name", ""))
        arguments = params.get("arguments") or {}
        try:
            payload = execute_tool(tool_name, arguments, config=config)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(payload, ensure_ascii=False, indent=2),
                        }
                    ],
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Error: {exc}"}],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def run_mcp_stdio_server(config: Optional[SecondBrainConfig] = None) -> None:
    """Run newline-delimited JSON-RPC 2.0 MCP server on stdin/stdout."""
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as exc:
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            sys.stdout.write(json.dumps(err, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            continue

        response = handle_jsonrpc_message(msg, config=config)
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()
