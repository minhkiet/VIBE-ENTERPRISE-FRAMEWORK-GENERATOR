#!/usr/bin/env python
"""
Second Brain MCP Server (Stdio JSON-RPC 2.0)

Vendored entrypoint for Cursor, Antigravity, Claude Code, Codex, Windsurf, Cline, and Roo.
Exposes 10 tools for:
- Token-saving grounded briefs (`second_brain_suggest`)
- Claim & freshness verification (`second_brain_verify`)
- Deduplicated knowledge capture (`second_brain_remember`)
- Semantic + FTS5 BM25 search & grounded RAG (`second_brain_search`, `second_brain_ask`)
- Multi-source capture, idempotent ingest, and stats
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_repo_root = Path(__file__).resolve().parent.parent
if str(_repo_root) not in sys.path:
    sys.path.insert(0, str(_repo_root))

from vibe_framework.second_brain.config import load_config
from vibe_framework.second_brain.mcp_server import run_mcp_stdio_server


def main() -> None:
    parser = argparse.ArgumentParser(description="Second Brain MCP Stdio Server")
    parser.add_argument(
        "--base-dir",
        default=None,
        help="Optional workspace base directory for .second_brain/ vault and SQLite index",
    )
    args = parser.parse_args()
    cfg = load_config(base_dir=args.base_dir)
    run_mcp_stdio_server(cfg)


if __name__ == "__main__":
    main()
