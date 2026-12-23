"""
CLI entry point for vibe_framework.

Run modes (minimal, stdlib-only):

    python -m vibe_framework serve [--root .cursor] [--port 8765]
        Start the Dashboard HTTP server (blocks).

    python -m vibe_framework serve-graph [--root .cursor] [--port 8766]
        Start a graph visualization HTTP server: `/` (D3 force-directed UI),
        `/api/graph` (nodes/edges JSON). Blocks.

    python -m vibe_framework ask "your request" [--root .cursor] [--max-tokens 4000]
        Run the Workflow pipeline once and print a JSON summary + context text.

    python -m vibe_framework warm [--root .cursor]
        Force a full index + memory persist, print stats.

    python -m vibe_framework stats [--root .cursor]
        Print current Workflow stats (assets, memory, cache).

    python -m vibe_framework scan [--root .cursor]
        Just scan .cursor/ and print INDEX totals (no files written).

    python -m vibe_framework index [--root .cursor]
        Scan + persist INDEX.json + INDEX.md. Returns paths + counts.

    python -m vibe_framework clear-cache [--root .cursor] [--force] [--dry-run]
        Wipe memory file + INDEX cache. Default dry-run; pass --force to act.

    python -m vibe_framework graph [--root .cursor]
        Build skill dependency graph and print nodes/edges JSON to stdout.

TDAM Commands (requires rich library):

    python -m vibe_framework tdam status
        Show TDAM connection status and configuration.

    python -m vibe_framework tdam capture --session SESSION --message "Hello"
        Capture conversation messages.

    python -m vibe_framework tdam recall --query "preferences"
        Recall memories by query.

    python -m vibe_framework tdam compact --session SESSION --ratio 0.7
        Compact context into Mermaid canvas.

    python -m vibe_framework tdam persona --read
        Read user persona.

    python -m vibe_framework tdam persona --interactive
        Interactive persona editor.

No third-party deps — argparse + stdlib http.server only.
Designed for `python -m vibe_framework` and the `vibe-framework`
console_scripts entry.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

# Windows terminals default to cp1252; skill/context text contains arrows (→)
# and box-drawing chars. Reconfigure to UTF-8 before printing anything.
try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except (AttributeError, OSError):
    pass

from . import __version__
from .project_usage import project_dir, project_usage


def _common_flags() -> argparse.ArgumentParser:
    """Return a parent parser with the flags shared across all subcommands."""
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("--root", default=".cursor", help="Path to the framework workspace directory (default: ./.cursor)")
    p.add_argument(
        "--memory-path",
        default=None,
        help="Override the project cache file (memory.json or session_memory.json)",
    )
    p.add_argument(
        "--max-tokens",
        type=int,
        default=4000,
        help="Token budget for Workflow ask() (default: 4000)",
    )
    return p


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vibe-framework",
        description="Vibe Enterprise Framework CLI",
        parents=[_common_flags()],
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"vibe-framework {__version__}",
    )

    sub = parser.add_subparsers(dest="cmd", required=True)
    from .projects_cli import add_commands

    add_commands(sub)

    serve = sub.add_parser(
        "serve",
        help="Start the Dashboard HTTP server (blocking)",
        parents=[_common_flags()],
    )
    serve.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    serve.add_argument("--port", type=int, default=8765, help="Bind port (default: 8765)")
    serve.add_argument("--auth-token", default=None, help="If set, require ?token=... on /api/*")

    ask = sub.add_parser(
        "ask",
        help="Run the Workflow once for a request string",
        parents=[_common_flags()],
    )
    ask.add_argument("request", help="Natural-language request to route through the framework")
    ask.add_argument("--with-brain", action="store_true",
                     help="Include relevant notes from this registered project's second brain")

    sub.add_parser("warm", help="Force a full index + memory persist, print stats", parents=[_common_flags()])
    sub.add_parser("stats", help="Print current Workflow stats", parents=[_common_flags()])
    sub.add_parser("scan", help="Scan the framework workspace and print INDEX totals", parents=[_common_flags()])

    # index: scan + persist
    sub.add_parser(
        "index",
        help="Scan the framework workspace and write INDEX.json + INDEX.md to the root",
        parents=[_common_flags()],
    )

    # clear-cache: wipe memory + INDEX cache
    clear = sub.add_parser(
        "clear-cache",
        help="Wipe memory file + INDEX cache. Default is dry-run; use --force to delete.",
        parents=[_common_flags()],
    )
    clear.add_argument(
        "--force",
        action="store_true",
        help="Actually delete. Without this flag, only list what would be deleted.",
    )

    # graph: build dependency graph and print JSON
    sub.add_parser(
        "graph",
        help="Print skill dependency graph (nodes/edges) as JSON",
        parents=[_common_flags()],
    )

    # serve-graph: HTTP server with D3 viz page
    graph_serve = sub.add_parser(
        "serve-graph",
        help="Start a graph visualization HTTP server (D3 force-directed)",
        parents=[_common_flags()],
    )
    graph_serve.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    graph_serve.add_argument("--port", type=int, default=8766, help="Bind port (default: 8766)")

    # tdam: TDAM (TencentDB Agent Memory) CLI — status, capture, recall, compact, persona
    sub.add_parser(
        "tdam",
        help="TencentDB Agent Memory CLI (Rich-powered). Run `python -m vibe_framework tdam --help`.",
    )

    # dump-graph: Build and output project code graph
    dump_graph = sub.add_parser(
        "dump-graph",
        help="Dump project code graph to stdout as JSON",
        parents=[_common_flags()],
    )
    dump_graph.add_argument("--output", "-o", help="Output file path (default: stdout)")

    sub.add_parser("cursor-event", help="Consume a Cursor project hook from stdin",
                   parents=[_common_flags()])

    # session-stats: Show session memory statistics
    sub.add_parser(
        "session-stats",
        help="Show session memory statistics",
        parents=[_common_flags()],
    )

    # session-clear: Clear session memory
    session_clear = sub.add_parser(
        "session-clear",
        help="Clear session memory cache",
        parents=[_common_flags()],
    )
    session_clear.add_argument(
        "--force",
        action="store_true",
        help="Skip confirmation prompt",
    )

    # context: Generate context for a specific file
    ctx = sub.add_parser(
        "context",
        help="Generate context for a file or directory",
        parents=[_common_flags()],
    )
    ctx.add_argument("path", nargs="?", help="File or directory path")

    # serve-api: Start the framework integration API server
    serve_api = sub.add_parser(
        "serve-api",
        help="Start framework integration API server",
        parents=[_common_flags()],
    )
    serve_api.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    serve_api.add_argument("--port", type=int, default=8767, help="Bind port (default: 8767)")

    # vibe: Multi-tool vibe coding sync and inspection
    from .vibe_sync import VibeTool

    vibe = sub.add_parser(
        "vibe",
        help="Multi-tool vibe coding engine (detect, sync, status for Cursor, Windsurf, Claude Code, Antigravity, etc.)",
        parents=[_common_flags()],
    )
    vibe.add_argument("action", nargs="?", default="status", choices=["detect", "sync", "status", "install-plugins", "plugins"], help="Action to execute")
    vibe.add_argument(
        "--tool",
        default=None,
        help=f"Target tool ({', '.join(tool.value for tool in VibeTool)}, or all)",
    )
    vibe.add_argument("--dry-run", action="store_true", help="Simulate sync without writing files")
    vibe.add_argument("--force", action="store_true", help="Overwrite existing configuration files")
    vibe.add_argument("--global", action="store_true", dest="global_install", help="Install plugins globally to user home instead of workspace")
    vibe.add_argument("--plugins-dir", default=None, help="Custom source plugins directory")
    vibe.add_argument("--json", action="store_true", dest="as_json", help="Output raw JSON")
    vibe.add_argument("--workspace", default=None, help="Target workspace path (default: cwd)")

    # redis: Redis Observability and memory management
    r_parser = sub.add_parser(
        "redis",
        help="Redis Observability (metrics, hit ratio, slowlog triage, memory doctor)",
        parents=[_common_flags()],
    )
    r_parser.add_argument("action", nargs="?", default="status", choices=["status", "metrics", "slowlog", "doctor"], help="Redis diagnostic action")
    r_parser.add_argument("--url", default=None, help="Redis connection URL (default: env REDIS_URL or redis://localhost:6379/0)")
    r_parser.add_argument("--limit", type=int, default=10, help="Slowlog entry limit (default: 10)")
    r_parser.add_argument("--json", action="store_true", dest="as_json", help="Output raw JSON")

    # prefect: Prefect workflow orchestration
    pf_parser = sub.add_parser(
        "prefect",
        help="Prefect automated workflow orchestration (indexing, vibe sync, health checks)",
        parents=[_common_flags()],
    )
    pf_parser.add_argument("action", nargs="?", default="list", choices=["run", "list"], help="Prefect action")
    pf_parser.add_argument("--flow", default="all", choices=["index", "sync", "health", "all"], help="Target flow to run")
    pf_parser.add_argument("--workspace", default=None, help="Target workspace path")
    pf_parser.add_argument("--url", default=None, help="Redis connection URL for health checks")

    # ecc: Everything Claude Code / Enhanced Coding Copilot integration
    ecc_parser = sub.add_parser(
        "ecc",
        help="ECC integration (manage, port, inspect 70+ agents, 300+ skills, safety hooks)",
        parents=[_common_flags()],
    )
    ecc_parser.add_argument(
        "action",
        nargs="?",
        default="status",
        choices=["status", "list", "import", "harness"],
        help="ECC action: status, list, import, harness",
    )
    ecc_parser.add_argument(
        "--target",
        default="all",
        choices=["all", "agents", "skills", "hooks"],
        help="Target component category for list or import",
    )
    ecc_parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing files during import",
    )
    ecc_parser.add_argument(
        "--harness-name",
        default="cursor",
        help="Target harness for installation (e.g. cursor, claude, codex)",
    )
    ecc_parser.add_argument(
        "--profile",
        default="core",
        choices=["minimal", "core", "full"],
        help="Profile for harness installation",
    )

    # spec: Spec Kit / Spec-Driven Development CLI
    spec_parser = sub.add_parser(
        "spec",
        help="Spec Kit / Spec-Driven Development (init, list, status, validate, constitution)",
        parents=[_common_flags()],
    )
    spec_parser.add_argument(
        "action",
        nargs="?",
        default="list",
        choices=["init", "list", "status", "validate", "constitution"],
        help="Spec Kit action: init, list, status, validate, constitution (default: list)",
    )
    spec_parser.add_argument(
        "feature",
        nargs="?",
        default=None,
        help="Target feature name (required for init, status, validate)",
    )
    spec_parser.add_argument(
        "--force",
        action="store_true",
        help="Force overwrite existing spec or constitution files",
    )
    spec_parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Output raw JSON",
    )

    return parser


def _serve(args: argparse.Namespace) -> int:
    from .dashboard import Dashboard
    from .workflow import Workflow

    wf = Workflow(root=args.root, memory_path=args.memory_path, max_tokens=args.max_tokens)
    wf._ensure_index()  # Avoid rewriting another process's workflow cache.
    dashboard = Dashboard(
        root=args.root,
        memory_path=args.memory_path,
        workflow=wf,
        auth_token=args.auth_token,
    )
    print(f"Dashboard serving on http://{args.host}:{args.port}", file=sys.stderr)
    dashboard.serve(host=args.host, port=args.port)
    return 0


def _ask(args: argparse.Namespace) -> int:
    from .workflow import Workflow

    knowledge = ""
    if args.with_brain:
        import sqlite3

        from .projects import registry
        from .second_brain import search_notes

        try:
            with registry() as db:
                _, knowledge, _ = search_notes(
                    db, args.root, args.request, max_tokens=min(768, args.max_tokens // 4))
        except (OSError, ValueError, sqlite3.Error) as exc:
            print(f"vibe-framework: {exc}", file=sys.stderr)
            return 2
    wf = Workflow(root=args.root, memory_path=args.memory_path, max_tokens=args.max_tokens)
    result = wf.ask(args.request, knowledge=knowledge)
    payload = {
        "from_cache": result.from_cache,
        "memory_hits": result.memory_hits,
        "memory_misses": result.memory_misses,
        "asset_count": result.asset_count,
        "latency_ms": round(result.latency_ms, 2),
        "context_tokens": result.context.tokens if hasattr(result.context, "tokens") else None,
        "context_text": result.context.text,
        "skills_used": result.context.skills_used,
        "skipped": result.context.skipped,
    }
    if not result.context.text:
        payload["hint"] = "No context loaded. Check --root, installed skills, notes and token budget."
    extras = getattr(result, "phase_ms", None)
    if isinstance(extras, dict):
        payload["phase_ms"] = {k: round(v, 2) for k, v in extras.items()}
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


def _warm(args: argparse.Namespace) -> int:
    from .workflow import Workflow

    wf = Workflow(root=args.root, memory_path=args.memory_path, max_tokens=args.max_tokens)
    stats = wf.warm()
    print(json.dumps(stats, indent=2))
    return 0


def _stats(args: argparse.Namespace) -> int:
    from .workflow import Workflow

    wf = Workflow(root=args.root, memory_path=args.memory_path, max_tokens=args.max_tokens)
    index = wf._ensure_index()
    print(json.dumps({**wf.stats(), "categories": index.result.totals,
                      "usage": project_usage(args.root)}, indent=2))
    return 0


def _scan(args: argparse.Namespace) -> int:
    from .indexer import Indexer

    idx = Indexer(args.root)
    idx.scan()
    totals = idx.result.totals if idx.result else {}
    print(json.dumps({"totals": totals}, indent=2))
    return 0


def _index(args: argparse.Namespace) -> int:
    """Scan + persist INDEX.json + INDEX.md, return paths + counts."""
    from .indexer import Indexer

    idx = Indexer(args.root)
    idx.scan()
    json_path = idx.write_json()
    md_path = idx.write_markdown()
    payload = {
        "root": str(Path(args.root).resolve()),
        "assets": idx.result.totals.get("grand_total", 0),
        "totals": idx.result.totals,
        "files": {
            "index_json": str(json_path),
            "index_md": str(md_path),
        },
    }
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


def _collect_cache_paths(root: Path, memory_path: Path) -> list[Path]:
    """Return the list of cache files the framework writes to disk. Pure function."""
    candidates: list[Path] = []
    memory_file = Path(memory_path)
    if not memory_file.is_absolute():
        memory_file = (Path.cwd() / memory_file).resolve()
    candidates.append(memory_file)

    root_resolved = root if root.is_absolute() else (Path.cwd() / root).resolve()
    for name in ("INDEX.json", "INDEX.md"):
        p = root_resolved / name
        if p not in candidates:
            candidates.append(p)
    return candidates


def _clear_cache(args: argparse.Namespace) -> int:
    """
    List (or with --force, delete) cache files: memory + INDEX artifacts.

    Default is dry-run. --force actually deletes. Exits non-zero if any
    delete fails (so a CI script can detect a half-cleaned cache).
    """
    root = Path(args.root).resolve()
    memory_path = Path(args.memory_path)
    targets = _collect_cache_paths(root, memory_path)

    # ponytail: filter to only what exists, so dry-run is informative
    # rather than listing 4 missing files every time.
    existing = [p for p in targets if p.exists()]
    payload: dict[str, Any] = {
        "would_delete": [str(p) for p in existing],
        "missing": [str(p) for p in targets if p not in existing],
        "force": args.force,
        "dry_run": not args.force,
    }

    if not args.force:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    # Force path: actually delete, report per-file outcome.
    errors: list[str] = []
    deleted: list[str] = []
    for p in existing:
        try:
            p.unlink()
            deleted.append(str(p))
        except OSError as exc:
            errors.append(f"{p}: {exc}")
    payload["deleted"] = deleted
    payload["errors"] = errors
    payload["dry_run"] = False
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if not errors else 1


def _build_graph(root: str) -> dict[str, Any]:
    """
    Build the skill dependency graph.

    Nodes = skills + agents (anything in the registry).
    Edges = explicit `SkillMetadata.dependencies` (solid, primary) +
            co-occurrence from `SkillDiscovery.COMBINATION_RULES` (dashed,
            informational — secondary skills that often run together).

    No text scanning — only structured fields that the framework tracks.
    """
    from .skill_discovery import SkillDiscovery, SkillRegistry

    root_path = Path(root).resolve()
    registry = SkillRegistry()
    skills = registry.get_all()

    nodes: list[dict[str, Any]] = []
    for s in skills:
        # Categorize: agents live under .cursor/agents/, skills under .cursor/skills/.
        is_agent = "agents/" in s.path
        nodes.append({
            "id": s.name,
            "kind": "agent" if is_agent else "skill",
            "version": s.version,
            "tags": s.tags[:8],  # trim for graph readability
            "path": s.path,
        })

    edges: list[dict[str, Any]] = []
    seen_edges: set[tuple[str, str]] = set()
    for s in skills:
        for dep in s.dependencies:
            edge = (s.name, dep)
            if edge not in seen_edges and dep in registry._skills:
                seen_edges.add(edge)
                edges.append({"source": s.name, "target": dep, "kind": "dependency"})

    # Secondary edges from combination rules — informational only.
    for rule in SkillDiscovery.COMBINATION_RULES.values():
        primary = rule.get("primary")
        for secondary in rule.get("secondary", []):
            edge = (primary, secondary)
            if edge not in seen_edges and primary in registry._skills and secondary in registry._skills:
                seen_edges.add(edge)
                edges.append({"source": primary, "target": secondary, "kind": "co_occurrence"})

    return {
        "root": str(root_path),
        "generated_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "node_count": len(nodes),
        "edge_count": len(edges),
        "nodes": nodes,
        "edges": edges,
    }


def _graph(args: argparse.Namespace) -> int:
    """Print the graph JSON to stdout."""
    print(json.dumps(_build_graph(args.root), indent=2, ensure_ascii=False))
    return 0


# HTML page for / on the graph server. D3 force-directed, CDN-hosted,
# single file, no build step. Keeps `serve-graph` dependency-free.
_GRAPH_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>vibe_framework — Skill Graph</title>
<style>
  body{margin:0;font-family:-apple-system,system-ui,sans-serif;background:#0e1117;color:#c9d1d9}
  svg{display:block}
  .node circle{stroke:#fff;stroke-width:1.5px;cursor:pointer}
  .node.skill circle{fill:#58a6ff}
  .node.agent circle{fill:#f78166}
  .node text{fill:#c9d1d9;font-size:11px;pointer-events:none;paint-order:stroke;stroke:#0e1117;stroke-width:3px}
  .link{stroke:#30363d}
  .link.dep{stroke:#58a6ff;stroke-opacity:.6}
  .link.co{stroke:#f78166;stroke-dasharray:4 3;stroke-opacity:.4}
  #legend{position:fixed;top:12px;right:12px;background:#161b22;border:1px solid #30363d;padding:8px 10px;border-radius:6px;font-size:12px;line-height:1.6}
  #legend span.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;vertical-align:middle}
</style>
</head>
<body>
<svg id="graph" width="100%" height="100vh"></svg>
<div id="legend">
  <div><span class="dot" style="background:#58a6ff"></span>skill</div>
  <div><span class="dot" style="background:#f78166"></span>agent</div>
  <div><span class="dot" style="background:#58a6ff;opacity:.6"></span>dependency</div>
  <div><span class="dot" style="background:#f78166;opacity:.4"></span>co-occurrence</div>
</div>
<script src="https://cdn.jsdelivr.net/npm/d3@7"></script>
<script>
fetch("/api/graph").then(r => r.json()).then(g => {
  const svg = d3.select("#graph");
  const w = window.innerWidth, h = window.innerHeight;
  const simulation = d3.forceSimulation(g.nodes)
    .force("link", d3.forceLink(g.edges).id(d => d.id).distance(110))
    .force("charge", d3.forceManyBody().strength(-260))
    .force("center", d3.forceCenter(w / 2, h / 2));
  const link = svg.append("g").selectAll("line")
    .data(g.edges).join("line")
      .attr("class", d => "link " + (d.kind === "dependency" ? "dep" : "co"))
      .attr("stroke-width", 1.4);
  const node = svg.append("g").selectAll("g")
    .data(g.nodes).join("g")
      .attr("class", d => "node " + d.kind)
    .call(d3.drag()
      .on("start", (e,d) => { if (!e.active) simulation.alphaTarget(0.3).restart(); d.fx = d.x; d.fy = d.y; })
      .on("drag", (e,d) => { d.fx = e.x; d.fy = e.y; })
      .on("end", (e,d) => { if (!e.active) simulation.alphaTarget(0); d.fx = null; d.fy = null; }));
  node.append("circle").attr("r", 8);
  node.append("title").text(d => d.id + " (" + d.kind + ", v" + d.version + ")");
  node.append("text").attr("dx", 11).attr("dy", 3).text(d => d.id);
  simulation.on("tick", () => {
    link.attr("x1", d => d.source.x).attr("y1", d => d.source.y)
        .attr("x2", d => d.target.x).attr("y2", d => d.target.y);
    node.attr("transform", d => "translate(" + d.x + "," + d.y + ")");
  });
  window.addEventListener("resize", () => {
    const w2 = window.innerWidth, h2 = window.innerHeight;
    svg.attr("width", w2).attr("height", h2);
    simulation.force("center", d3.forceCenter(w2 / 2, h2 / 2));
    simulation.alpha(0.3).restart();
  });
});
</script>
</body>
</html>
"""


def _serve_graph(args: argparse.Namespace) -> int:
    """Start a tiny stdlib HTTP server serving the graph JSON + D3 HTML."""
    graph_data = _build_graph(args.root)
    graph_json = json.dumps(graph_data, ensure_ascii=False)
    html = _GRAPH_HTML.encode("utf-8")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a, **kw):
            pass  # silence

        def _send(self, status, body, mime):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):  # noqa: N802 (stdlib naming)
            if self.path == "/" or self.path.startswith("/?"):
                self._send(200, html, "text/html; charset=utf-8")
                return
            if self.path.startswith("/api/graph"):
                self._send(200, graph_json.encode("utf-8"), "application/json")
                return
            self._send(404, b"Not found", "text/plain")

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(
        f"Graph serving on http://{args.host}:{args.port} "
        f"({graph_data['node_count']} nodes, {graph_data['edge_count']} edges)",
        file=sys.stderr,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def _dump_graph(args: argparse.Namespace) -> int:
    """Dump project code graph as JSON."""
    from .code_graph import CodeGraph

    graph = CodeGraph(root=args.root)
    result = graph.scan()

    output = json.dumps(result.to_dict(), indent=2, ensure_ascii=False)

    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
        print(f"Code graph saved to {args.output}", file=sys.stderr)
    else:
        print(output)
    return 0


def _cursor_event(args):
    from .project_usage import record_cursor_event

    try:
        record_cursor_event(args.root, json.load(sys.stdin))
    except (ValueError, OSError):
        pass  # Malformed hook input should not interrupt the editor.
    print("{}")
    return 0


def _session_stats(args):
    """Show session memory statistics."""
    from dataclasses import asdict
    from .session_memory import SessionMemory

    mem = SessionMemory(cache_path=args.memory_path)
    stats = mem.get_stats()
    print(json.dumps({**asdict(stats), "usage": project_usage(args.root)}, indent=2, ensure_ascii=False))
    return 0


def _session_clear(args: argparse.Namespace) -> int:
    """Clear session memory."""
    from .session_memory import SessionMemory

    if not args.force:
        print("Use --force to confirm clearing session memory")
        return 1

    mem = SessionMemory(cache_path=args.memory_path)
    result = mem.clear_session()
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def _context(args: argparse.Namespace) -> int:
    """Generate context for a file or directory."""
    from .cursor_integration import CursorIntegration

    integration = CursorIntegration(
        root=project_dir(args.root),
        cache_path=args.memory_path,
    )

    if args.path:
        # Generate context for specific path
        context = integration.build_context_prompt(
            current_file=args.path,
            max_tokens=args.max_tokens,
        )
        print(context)
    else:
        # Dump full context
        ctx_path = integration.dump_context()
        print(f"Context dumped to: {ctx_path}", file=sys.stderr)
    return 0


def _serve_api(args: argparse.Namespace) -> int:
    """Start Cursor integration API server."""
    from .cursor_integration import CursorIntegration

    integration = CursorIntegration(
        root=project_dir(args.root),
        cache_path=args.memory_path,
    )

    print(f"Cursor Integration API starting on http://{args.host}:{args.port}", file=sys.stderr)
    print("Endpoints:", file=sys.stderr)
    for endpoint, desc in integration.get_endpoints().items():
        print(f"  {endpoint}: {desc}", file=sys.stderr)
    print("Press Ctrl+C to stop", file=sys.stderr)

    integration.serve(host=args.host, port=args.port)
    return 0


def _vibe(args: argparse.Namespace) -> int:
    """Multi-tool vibe coding sync and inspection handler."""
    from .vibe_sync import VibeSyncEngine, VibeTool, get_vibe_summary

    action = getattr(args, "action", "status")
    workspace = getattr(args, "workspace", None)
    as_json = getattr(args, "as_json", False)

    if action in ("status", "detect"):
        summary = get_vibe_summary(workspace)
        if as_json:
            print(json.dumps(summary, indent=2, ensure_ascii=False, default=str))
            return 0
        print("Vibe Coding Environment Summary:")
        print(f"Workspace: {summary['workspace_root']}")
        print(f"Active Tools Detected ({summary['active_count']}):")
        for t in summary["tools"]:
            status_symbol = "✓" if t["detected"] else "·"
            print(f"  [{status_symbol}] {t['display_name']} ({t['tool']}): {'Detected' if t['detected'] else 'Not active'}")
            if t["reasons"]:
                for r in t["reasons"]:
                    print(f"      - {r}")
        return 0

    if action == "sync":
        engine = VibeSyncEngine(workspace)
        tool_arg = getattr(args, "tool", None)
        if tool_arg is None:
            target_tools = None
        elif tool_arg == "all":
            target_tools = list(VibeTool)
        else:
            try:
                target_tools = [VibeTool(tool_arg)]
            except ValueError:
                print(f"Unknown tool '{tool_arg}'. Valid choices: {[t.value for t in VibeTool]}", file=sys.stderr)
                return 1

        dry_run = getattr(args, "dry_run", False)
        force = getattr(args, "force", False)

        report = engine.sync(tools=target_tools, dry_run=dry_run, force=force)
        if as_json:
            print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False, default=str))
        else:
            print(f"Vibe Sync Report ({'DRY RUN' if dry_run else 'EXECUTED'}):")
            print(f"Workspace: {report.workspace_root}")
            print(f"Synced tools: {[t.value for t in report.synced_tools]}")
            for mod in report.files_modified:
                print(f"  [{mod.action.upper()}] {mod.tool.value}: {mod.file_path.name} ({mod.description})")
        if report.errors:
            if not as_json:
                print("Errors encountered:", file=sys.stderr)
                for err in report.errors:
                    print(f"  ! {err}", file=sys.stderr)
            return 1
        return 0

    if action in ("install-plugins", "plugins"):
        engine = VibeSyncEngine(workspace)
        tool_arg = getattr(args, "tool", None)
        if tool_arg is None:
            target_tools = None
        elif tool_arg == "all":
            target_tools = list(VibeTool)
        else:
            try:
                target_tools = [VibeTool(tool_arg)]
            except ValueError:
                print(f"Unknown tool '{tool_arg}'. Valid choices: {[t.value for t in VibeTool]}", file=sys.stderr)
                return 1

        global_install = getattr(args, "global_install", False)
        force = getattr(args, "force", False)
        plugins_dir = getattr(args, "plugins_dir", None)
        dry_run = getattr(args, "dry_run", False)

        res = engine.install_plugins(
            tools=target_tools,
            source_dir=plugins_dir,
            global_install=global_install,
            force=force,
            dry_run=dry_run,
        )
        if not res.get("success"):
            if as_json:
                print(json.dumps(res, indent=2, default=str))
            else:
                print(f"Error: {res.get('error')}", file=sys.stderr)
            return 1
        if as_json:
            print(json.dumps(res, indent=2, default=str))
        else:
            mode = "DRY RUN" if dry_run else "EXECUTED"
            print(f"Vibe Coding Plugins Installation Summary ({mode}):")
            print(f"  Source: {res['source']}")
            for tool_name, t_res in res["results"].items():
                print(f"\n  [{tool_name.upper()}] - {t_res.get('display_name', tool_name)}")
                if t_res.get("status") == "skipped":
                    print(f"    - Skipped: {t_res.get('reason')}")
                    continue
                print(f"    Target: {t_res['target_directory']}")
                for p in t_res.get("plugins", []):
                    status = p["status"]
                    icon = "✓" if status in ("installed", "would_install", "would_overwrite") else "·"
                    print(f"    {icon} {p['plugin']}: {status}")
        return 0

    return 0


def _redis(args: argparse.Namespace) -> int:
    """Redis observability and diagnostics handler."""
    from .redis_store import RedisObservability

    obs = RedisObservability(redis_url=args.url)
    action = getattr(args, "action", "status")
    as_json = getattr(args, "as_json", False)

    if action == "status":
        connected = obs.ping()
        payload: dict[str, Any] = {
            "url": obs.redis_url,
            "library_installed": obs.is_library_available,
            "server_reachable": connected,
        }
        if not obs.is_library_available:
            payload["note"] = "Run 'uv pip install redis' to enable Redis caching & observability."
        if as_json:
            print(json.dumps(payload, indent=2, ensure_ascii=False, default=str))
        else:
            print("Redis Observability Status:")
            print(f"  URL: {payload['url']}")
            print(f"  Library Installed: {payload['library_installed']}")
            print(f"  Server Reachable: {connected}")
            if "note" in payload:
                print(f"  Note: {payload['note']}")
        return 0 if connected else (0 if not obs.is_library_available else 1)

    if action == "metrics":
        metrics = obs.collect_metrics()
        if as_json:
            print(json.dumps(metrics.to_dict(), indent=2))
        else:
            print("Redis Observability Metrics:")
            print(f"  Connected: {metrics.is_connected}")
            print(f"  Used Memory: {metrics.used_memory_human}")
            print(f"  Connected Clients: {metrics.connected_clients}")
            print(f"  Blocked Clients: {metrics.blocked_clients}")
            print(f"  Throughput: {metrics.instantaneous_ops_per_sec} ops/sec")
            print(f"  Cache Hits: {metrics.keyspace_hits} / Misses: {metrics.keyspace_misses}")
            print(f"  Hit Ratio: {metrics.hit_ratio:.1%}")
            print(f"  Rejected Connections: {metrics.rejected_connections}")
            if metrics.alerts:
                print("  ALERTS:")
                for alert in metrics.alerts:
                    print(f"    ! {alert}")
        return 0

    if action == "slowlog":
        entries = obs.slowlog_get(limit=getattr(args, "limit", 10))
        if as_json:
            print(json.dumps([asdict(e) for e in entries], indent=2, ensure_ascii=False, default=str))
        else:
            print(f"Redis SLOWLOG (Top {len(entries)}):")
            if not entries:
                print("  (No slow commands recorded or Redis offline)")
            for entry in entries:
                print(f"  [{entry.duration_micros}μs] #{entry.entry_id}: {entry.command}")
        return 0

    if action == "doctor":
        report = obs.memory_doctor()
        if as_json:
            print(json.dumps({"report": report}, indent=2, ensure_ascii=False, default=str))
        else:
            print("Redis MEMORY DOCTOR Summary:")
            print(f"  {report}")
        return 0

    return 0


def _prefect(args: argparse.Namespace) -> int:
    """Prefect orchestration pipeline handler."""
    from .prefect_flows import HAS_PREFECT, index_and_warm_flow, vibe_sync_flow, health_flow, full_maintenance_pipeline

    action = getattr(args, "action", "list")
    if action == "list":
        print(f"Prefect Automation Engine (Prefect installed: {HAS_PREFECT}):")
        print("  Available Flows:")
        print("    - index: Scan workspace assets, build index, warm memory cache")
        print("    - sync:  Detect active vibe coding tools and synchronize native instructions")
        print("    - health: Audit memory manager and inspect Redis observability metrics")
        print("    - all:   Execute the full end-to-end maintenance pipeline")
        return 0

    if action == "run":
        target_flow = getattr(args, "flow", "all")
        print(f"Running Prefect flow: '{target_flow}'...")
        if target_flow == "index":
            res = index_and_warm_flow(root_path=args.root, memory_path=args.memory_path)
        elif target_flow == "sync":
            res = vibe_sync_flow(workspace_root=getattr(args, "workspace", None))
        elif target_flow == "health":
            res = health_flow(redis_url=getattr(args, "url", None))
        else:
            res = full_maintenance_pipeline(
                root_path=args.root,
                memory_path=args.memory_path,
                workspace_root=getattr(args, "workspace", None),
                redis_url=getattr(args, "url", None),
            )
        print(json.dumps(res, indent=2, default=str))
        return 0

    return 0


def _ecc(args: argparse.Namespace) -> int:
    from .ecc_integration import ECCIntegration, HarnessType, InstallProfile

    ecc = ECCIntegration()
    action = args.action

    if action == "status":
        status = ecc.get_status()
        summary = ecc.get_component_summary()
        out = {
            "installed": status.installed,
            "version": status.version,
            "repository_path": status.repository_path,
            "available_components": summary,
            "git_available": status.git_available,
            "node_available": status.npm_available,
        }
        print(json.dumps(out, indent=2))
        return 0

    elif action == "list":
        comps = ecc.discover_components()
        target = args.target
        if target == "all":
            summary = {k: len(v) for k, v in comps.items()}
            print(json.dumps(summary, indent=2))
        else:
            items = comps.get(target, [])
            out = [{"name": c.name, "description": c.description, "path": c.path} for c in items]
            print(json.dumps(out, indent=2))
        return 0

    elif action == "import":
        target = args.target
        if target == "all":
            res = ecc.port_all(overwrite=args.overwrite)
        elif target == "agents":
            res = ecc.port_agents(overwrite=args.overwrite)
        elif target == "skills":
            res = ecc.port_skills(overwrite=args.overwrite)
        elif target == "hooks":
            res = ecc.port_hooks(overwrite=args.overwrite)
        else:
            res = {"error": f"Unknown target: {target}"}
        print(json.dumps(res, indent=2, default=str))
        return 0

    elif action == "harness":
        try:
            h_type = HarnessType(args.harness_name.lower())
            p_type = InstallProfile(args.profile.lower())
            res = ecc.install_harness(h_type, profile=p_type)
            print(json.dumps(res, indent=2, default=str))
        except Exception as e:
            print(json.dumps({"error": str(e)}, indent=2))
            return 1
        return 0

    return 0


def _spec(args: argparse.Namespace) -> int:
    from .spec_kit import SpecKitManager

    root = Path(args.root)
    mgr = SpecKitManager(root.parent if root.name == ".cursor" else root)
    action = args.action

    if action == "constitution":
        path = mgr.init_constitution(force=args.force)
        if args.as_json:
            print(json.dumps({"constitution": str(path), "created": True}, indent=2))
        else:
            print(f"Project constitution initialized at: {path}")
        return 0

    if action == "init":
        if not args.feature:
            print("Error: feature name required for 'spec init <feature-name>'", file=sys.stderr)
            return 1
        try:
            files = mgr.init_feature(args.feature, force=args.force)
            if args.as_json:
                res = {k: str(v) for k, v in files.items()}
                print(json.dumps({"feature": args.feature, "files": res}, indent=2))
            else:
                print(f"Feature '{args.feature}' scaffolded successfully:")
                for k, v in files.items():
                    print(f"  - {k.capitalize()}: {v}")
        except FileExistsError as e:
            print(f"Error: {e}. Pass --force to overwrite.", file=sys.stderr)
            return 1
        return 0

    if action == "list":
        features = mgr.list_features()
        if args.as_json:
            print(json.dumps({"features": features, "count": len(features)}, indent=2))
        else:
            if not features:
                print("No feature specs found in .specify/specs/.")
                print("Create one using: python -m vibe_framework spec init <feature-name>")
            else:
                print(f"Registered Feature Specs ({len(features)}):")
                for f in features:
                    st = mgr.get_feature_status(f)
                    print(f"  • {f:<24} [{st['progress_percent']}% - {st['completed_tasks']}/{st['total_tasks']} tasks]")
        return 0

    if action == "status":
        if not args.feature:
            print("Error: feature name required for 'spec status <feature-name>'", file=sys.stderr)
            return 1
        st = mgr.get_feature_status(args.feature)
        if args.as_json:
            print(json.dumps(st, indent=2))
        else:
            print(f"Status for Feature '{args.feature}':")
            print(f"  Directory:     {st['directory']}")
            print(f"  Spec file:     {'✓' if st['has_spec'] else '✗'}")
            print(f"  Plan file:     {'✓' if st['has_plan'] else '✗'}")
            print(f"  Tasks file:    {'✓' if st['has_tasks'] else '✗'}")
            print(f"  Checklist:     {'✓' if st['has_checklist'] else '✗'}")
            print(f"  Progress:      {st['completed_tasks']}/{st['total_tasks']} tasks ({st['progress_percent']}%)")
            print(f"  Complete:      {'Yes' if st['is_complete'] else 'In Progress'}")
        return 0

    if action == "validate":
        if not args.feature:
            print("Error: feature name required for 'spec validate <feature-name>'", file=sys.stderr)
            return 1
        val = mgr.validate_feature(args.feature)
        if args.as_json:
            print(json.dumps(val, indent=2))
        else:
            status_text = "PASS" if val["valid"] else "FAIL"
            print(f"Validation for '{args.feature}': {status_text}")
            if val["errors"]:
                print("Errors:")
                for err in val["errors"]:
                    print(f"  ✗ {err}")
            if val["warnings"]:
                print("Warnings:")
                for w in val["warnings"]:
                    print(f"  ⚠ {w}")
            if val["valid"] and not val["warnings"]:
                print("  ✓ All CEF Quality Gates satisfied!")
        return 0 if val["valid"] else 1

    return 0


def main(argv: list[str] | None = None) -> int:
    # When invoked as `python -m vibe_framework tdam <subcmd> ...`,
    # the TDAM CLI parses its own subcommand via sys.argv.
    if argv is None:
        argv = sys.argv[1:]
    if argv and argv[0] == "tdam":
        from .tdam_cli import main as tdam_main
        return tdam_main()

    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.cmd in {"projects", "brain"}:
        from .projects_cli import run

        return run(args)

    if args.cmd in {"stats", "ask", "serve", "warm"}:
        root = Path(args.root)
        if root.name == ".cursor" and not root.exists() and root.parent.is_dir():
            root = root.parent.resolve()
        for name in (".cursor", ".agents", ".codex", ".claude"):
            if (root / name).is_dir():
                root = root / name
                break
        args.root = str(root)
    if hasattr(args, "memory_path") and args.memory_path is None:
        session = args.cmd in {"session-stats", "session-clear", "context", "serve-api"}
        filename = "session_memory.json" if session else "memory.json"
        args.memory_path = str(project_dir(args.root) / ".cache" / filename)

    dispatch = {
        "serve": _serve,
        "serve-graph": _serve_graph,
        "ask": _ask,
        "warm": _warm,
        "stats": _stats,
        "scan": _scan,
        "index": _index,
        "clear-cache": _clear_cache,
        "graph": _graph,
        "dump-graph": _dump_graph,
        "cursor-event": _cursor_event,
        "session-stats": _session_stats,
        "session-clear": _session_clear,
        "context": _context,
        "serve-api": _serve_api,
        "vibe": _vibe,
        "redis": _redis,
        "prefect": _prefect,
        "ecc": _ecc,
        "spec": _spec,
    }

    return dispatch[args.cmd](args)


def warm() -> int:
    """Console-script entry point for `vibe-warm`."""
    return main(["warm"])


def serve() -> int:
    """Console-script entry point for `vibe-dashboard`."""
    return main(["serve", *sys.argv[1:]])


if __name__ == "__main__":
    raise SystemExit(main())
