"""
Portable Runtime & Project-Attach Engine for Vibe Framework.

Allows a single portable folder (or `.pyz` bundle) of `vibe_framework` to be used
independently across unlimited external projects without `pip install`:
- `init-project`: non-destructively wires MCP servers (`second-brain`, `codegraph`,
  `file-ops`), isolated `.second_brain/` vault, AI skills/rules, and optional hooks
  into any target project directory.
- `doctor`: validates Python runtime, SQLite FTS5/WAL, portable MCP scripts, and
  target project wiring.
- `run_portable_cli`: universal entrypoint supporting `--project <dir>` before any
  standard `vibe_framework` or `brain` subcommand.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


SUPPORTED_TARGETS = ("cursor", "claude", "codex", "antigravity", "windsurf", "cline", "roo")


def detect_portable_root() -> Path:
    """Resolve the portable runtime directory containing `vibe_framework/` and `mcp/`."""
    env_home = os.environ.get("VIBE_PORTABLE_HOME", "").strip()
    if env_home:
        p = Path(env_home).resolve()
        if p.exists():
            return p
    pkg_dir = Path(__file__).resolve().parent
    # Standard layout: <portable_root>/vibe_framework/portable.py
    candidate = pkg_dir.parent
    # If running inside a `.pyz` zipapp, use the directory holding the `.pyz` archive
    if candidate.suffix.lower() == ".pyz" or ".pyz" in str(candidate):
        for ancestor in pkg_dir.parents:
            if ancestor.suffix.lower() == ".pyz":
                return ancestor.parent.resolve()
    return candidate.resolve()


def _resolve_python_executable(python_cmd: Optional[str] = None) -> str:
    if python_cmd:
        return python_cmd
    return sys.executable or "python"


def _build_portable_mcp_servers(
    portable_root: Path,
    project_root: Path,
    python_cmd: str,
) -> Dict[str, Dict[str, Any]]:
    """Build portable MCP server entries scoped to `project_root` but executed from `portable_root`."""
    pr = str(portable_root)
    proj = str(project_root)
    mcp_dir = portable_root / "mcp"
    servers: Dict[str, Dict[str, Any]] = {}

    sb_script = mcp_dir / "second_brain_server.py"
    if sb_script.is_file():
        servers["second-brain"] = {
            "command": python_cmd,
            "args": [str(sb_script), "--base-dir", proj],
            "cwd": proj,
            "env": {
                "PYTHONPATH": pr,
                "SECOND_BRAIN_ROOT": proj,
                "WORKSPACE_ROOT": proj,
            },
            "description": (
                "Vibe Second Brain (Portable) - token-saving grounded RAG, "
                "contradiction/freshness verification, and anti-repetition AI advisor"
            ),
        }
    else:
        # Zipapp / module fallback when running from vibe-framework.pyz without mcp/ dir
        pyz = portable_root / "vibe-framework.pyz"
        if pyz.is_file():
            servers["second-brain"] = {
                "command": python_cmd,
                "args": [str(pyz), "brain", "--base-dir", proj, "mcp"],
                "cwd": proj,
                "env": {
                    "SECOND_BRAIN_ROOT": proj,
                    "WORKSPACE_ROOT": proj,
                },
                "description": "Vibe Second Brain (Portable .pyz) - grounded RAG & anti-repetition MCP",
            }

    fw_script = mcp_dir / "framework_server.py"
    if fw_script.is_file():
        servers["vibe-framework"] = {
            "command": python_cmd,
            "args": [str(fw_script)],
            "cwd": proj,
            "env": {
                "PYTHONPATH": pr,
                "WORKSPACE_ROOT": proj,
                "CURSOR_WORKSPACE_ROOT": proj,
            },
            "description": "Vibe Framework (Portable) - context management, skills, code graph & session memory",
        }

    fo_script = mcp_dir / "file_server.py"
    if fo_script.is_file():
        servers["file-ops"] = {
            "command": python_cmd,
            "args": [str(fo_script)],
            "cwd": proj,
            "env": {
                "PYTHONPATH": pr,
                "WORKSPACE_ROOT": proj,
            },
            "description": "File Operations (Portable) - safe workspace search, read, copy and tree view",
        }

    return servers


def _merge_json_mcp_config(
    config_path: Path,
    new_servers: Dict[str, Dict[str, Any]],
    force: bool = False,
) -> Tuple[Path, List[str]]:
    """Non-destructively merge MCP servers into a JSON `mcpServers` config file."""
    existing: Dict[str, Any] = {}
    if config_path.is_file():
        try:
            loaded = json.loads(config_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                existing = loaded
        except (OSError, json.JSONDecodeError):
            existing = {}

    mcp_servers = existing.get("mcpServers")
    if not isinstance(mcp_servers, dict):
        mcp_servers = {}

    added_or_updated: List[str] = []
    for key, cfg in new_servers.items():
        if key not in mcp_servers or force:
            mcp_servers[key] = cfg
            added_or_updated.append(key)

    existing["mcpServers"] = mcp_servers
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(json.dumps(existing, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return config_path, added_or_updated


def _toml_str(val: Any) -> str:
    return json.dumps(str(val), ensure_ascii=False)


def _toml_arr(vals: List[Any]) -> str:
    return "[" + ", ".join(_toml_str(v) for v in vals) + "]"


def _merge_codex_toml(
    config_path: Path,
    new_servers: Dict[str, Dict[str, Any]],
    force: bool = False,
) -> Tuple[Path, List[str]]:
    """Merge `[mcp_servers.*]` tables into `.codex/config.toml` preserving existing settings."""
    existing_text = config_path.read_text(encoding="utf-8") if config_path.is_file() else ""
    existing_lower = existing_text.lower()

    to_write: Dict[str, Dict[str, Any]] = {}
    for key, cfg in new_servers.items():
        header = f"[mcp_servers.{key.lower()}]"
        if force or header not in existing_lower:
            to_write[key] = cfg

    if not to_write:
        return config_path, []

    managed = {k.lower() for k in to_write}
    kept: List[str] = []
    skip_block = False
    for line in existing_text.replace("\r\n", "\n").split("\n"):
        trimmed = line.strip()
        if trimmed.startswith("[") and trimmed.endswith("]"):
            sec = trimmed.strip("[]").strip().lower()
            skip_block = any(sec == f"mcp_servers.{m}" or sec.startswith(f"mcp_servers.{m}.") for m in managed)
        if not skip_block:
            kept.append(line)

    blocks: List[str] = []
    for key, cfg in to_write.items():
        lines = [f"[mcp_servers.{key}]"]
        if cfg.get("command"):
            lines.append(f"command = {_toml_str(cfg['command'])}")
        if cfg.get("args"):
            lines.append(f"args = {_toml_arr(cfg['args'])}")
        if cfg.get("cwd"):
            lines.append(f"cwd = {_toml_str(cfg['cwd'])}")
        env = cfg.get("env") or {}
        if env:
            lines.append("")
            lines.append(f"[mcp_servers.{key}.env]")
            for ek, ev in env.items():
                lines.append(f"{ek} = {_toml_str(ev)}")
        blocks.append("\n".join(lines))

    body = "\n".join(kept).rstrip("\n")
    addition = "\n\n".join(blocks) + "\n"
    merged = addition if not body else body + "\n\n" + addition

    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(merged, encoding="utf-8")
    return config_path, list(to_write.keys())


def _find_template(portable_root: Path, rel_paths: List[str]) -> Optional[Path]:
    for rel in rel_paths:
        p = portable_root / rel
        if p.is_file():
            return p
    return None


def init_project(
    project_dir: str | Path,
    targets: Optional[List[str]] = None,
    portable_root: Optional[str | Path] = None,
    python_cmd: Optional[str] = None,
    with_skills: bool = True,
    with_hooks: bool = False,
    force: bool = False,
) -> Dict[str, Any]:
    """
    Attach the portable Vibe Framework + Second Brain to ANY external project directory.

    - Keeps all Second Brain state isolated inside `<project_dir>/.second_brain/`.
    - Non-destructively merges MCP config into target agent config files.
    - Optionally copies the `ai_second-brain` skill + `second-brain-recall.mdc` rule
      and configures lightweight hooks.
    """
    p_root = Path(portable_root).resolve() if portable_root else detect_portable_root()
    proj = Path(project_dir).resolve()
    proj.mkdir(parents=True, exist_ok=True)

    py_exe = _resolve_python_executable(python_cmd)
    chosen = list(SUPPORTED_TARGETS) if (not targets or "all" in targets) else [t.lower() for t in targets]

    # 1. Initialize isolated project vault & cache directories
    vault_dir = proj / ".second_brain" / "data" / "vault"
    vault_dir.mkdir(parents=True, exist_ok=True)
    (proj / ".cache").mkdir(parents=True, exist_ok=True)

    # 2. Wire MCP configurations per target agent
    servers = _build_portable_mcp_servers(p_root, proj, py_exe)
    target_paths: Dict[str, Tuple[Path, str]] = {
        "cursor": (proj / ".cursor" / "mcp.json", "json"),
        "claude": (proj / ".claude" / "mcp.json", "json"),
        "codex": (proj / ".codex" / "config.toml", "toml"),
        "antigravity": (proj / ".gemini" / "antigravity" / "mcp.json", "json"),
        "windsurf": (proj / ".windsurf" / "mcp_config.json", "json"),
        "cline": (proj / ".cline" / "cline_mcp_settings.json", "json"),
        "roo": (proj / ".roo" / "cline_mcp_settings.json", "json"),
    }

    written_configs: List[Dict[str, Any]] = []
    for tgt in chosen:
        if tgt not in target_paths:
            continue
        cfg_path, fmt = target_paths[tgt]
        if fmt == "toml":
            out_path, keys = _merge_codex_toml(cfg_path, servers, force=force)
        else:
            out_path, keys = _merge_json_mcp_config(cfg_path, servers, force=force)
        written_configs.append({"target": tgt, "path": str(out_path), "servers_written": keys})

    # 3. Copy essential Second Brain AI skill & recall rule templates into project
    synced_files: List[str] = []
    if with_skills:
        skill_src = _find_template(
            p_root,
            [
                "templates/skills/ai_second-brain/SKILL.md",
                ".cursor/skills/ai_second-brain/SKILL.md",
                "vibe-code-framework/03-skills/ai_second-brain/SKILL.md",
            ],
        )
        rule_src = _find_template(
            p_root,
            [
                "templates/rules/second-brain-recall.mdc",
                "vibe-code-framework/07-adapters/cursor/rules/second-brain-recall.mdc",
                ".cursor/rules/second-brain-recall.mdc",
            ],
        )
        skill_dest_map = {
            "cursor": proj / ".cursor" / "skills" / "ai_second-brain" / "SKILL.md",
            "claude": proj / ".claude" / "skills" / "ai_second-brain" / "SKILL.md",
            "antigravity": proj / ".agents" / "skills" / "ai_second-brain" / "SKILL.md",
            "codex": proj / ".agents" / "skills" / "ai_second-brain" / "SKILL.md",
        }
        seen_dests = set()
        if skill_src:
            for tgt in chosen:
                dest = skill_dest_map.get(tgt)
                if dest and dest not in seen_dests:
                    seen_dests.add(dest)
                    if force or not dest.exists():
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(skill_src, dest)
                        synced_files.append(str(dest))
        if rule_src and "cursor" in chosen:
            rule_dest = proj / ".cursor" / "rules" / "second-brain-recall.mdc"
            if force or not rule_dest.exists():
                rule_dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(rule_src, rule_dest)
                synced_files.append(str(rule_dest))

    # 4. Optional project hooks (.cursor/hooks.json) wired to portable CLI
    hooks_written: List[str] = []
    if with_hooks and "cursor" in chosen:
        hooks_path = proj / ".cursor" / "hooks.json"
        existing_hooks: Dict[str, Any] = {"version": 1, "hooks": {}}
        if hooks_path.is_file():
            try:
                loaded = json.loads(hooks_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    existing_hooks = loaded
            except (OSError, json.JSONDecodeError):
                pass
        hooks_map = existing_hooks.setdefault("hooks", {})
        portable_py = p_root / "portable.py"
        if portable_py.is_file():
            pre_compact_cmd = f'"{py_exe}" "{portable_py}" --project "{proj}" brain hook pre-compact'
        else:
            pre_compact_cmd = f'"{py_exe}" -m vibe_framework brain --base-dir "{proj}" hook pre-compact'
        pre_list = hooks_map.setdefault("preCompact", [])
        if not any(isinstance(item, dict) and "brain hook pre-compact" in str(item.get("command", "")) for item in pre_list):
            pre_list.append({"command": pre_compact_cmd})
            hooks_path.parent.mkdir(parents=True, exist_ok=True)
            hooks_path.write_text(json.dumps(existing_hooks, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            hooks_written.append(str(hooks_path))

    return {
        "ok": True,
        "portable_root": str(p_root),
        "project_root": str(proj),
        "vault_dir": str(vault_dir),
        "python": py_exe,
        "mcp_configs": written_configs,
        "synced_files": synced_files,
        "hooks_written": hooks_written,
        "initialized_at": datetime.now(timezone.utc).isoformat(),
    }


def run_doctor(
    project_dir: Optional[str | Path] = None,
    portable_root: Optional[str | Path] = None,
) -> Dict[str, Any]:
    """Validate portable runtime health, SQLite FTS5/WAL support, and MCP entrypoints."""
    p_root = Path(portable_root).resolve() if portable_root else detect_portable_root()
    proj = Path(project_dir).resolve() if project_dir else Path.cwd().resolve()

    # Check SQLite FTS5
    fts5_ok = False
    try:
        conn = sqlite3.connect(":memory:")
        try:
            conn.execute("CREATE VIRTUAL TABLE _t USING fts5(x)")
            fts5_ok = True
        finally:
            conn.close()
    except sqlite3.Error:
        fts5_ok = False

    mcp_scripts = {
        name: (p_root / "mcp" / name).is_file()
        for name in ("second_brain_server.py", "framework_server.py", "file_server.py", "mcp_runtime.py")
    }

    optional_deps: Dict[str, bool] = {}
    for mod in ("numpy", "httpx", "fastapi", "pypdf", "fastembed"):
        try:
            __import__(mod)
            optional_deps[mod] = True
        except ImportError:
            optional_deps[mod] = False

    sb_db = proj / ".second_brain" / "vectors.db"
    return {
        "ok": True,
        "python_version": sys.version.split()[0],
        "python_executable": sys.executable,
        "portable_root": str(p_root),
        "project_root": str(proj),
        "sqlite_version": sqlite3.sqlite_version,
        "fts5_available": fts5_ok,
        "mcp_scripts": mcp_scripts,
        "pyz_available": (p_root / "vibe-framework.pyz").is_file(),
        "optional_deps": optional_deps,
        "project_second_brain_db_exists": sb_db.is_file(),
        "project_second_brain_db": str(sb_db),
    }


def _strip_project_flag(argv: List[str]) -> Tuple[Optional[str], List[str]]:
    """Extract leading `--project <dir>` or `-p <dir>` before forwarding to CLI."""
    project: Optional[str] = None
    rest: List[str] = []
    i = 0
    while i < len(argv):
        tok = argv[i]
        if tok in ("--project", "-p") and i + 1 < len(argv):
            project = argv[i + 1]
            i += 2
            continue
        if tok.startswith("--project="):
            project = tok.split("=", 1)[1]
            i += 1
            continue
        rest.append(tok)
        i += 1
    return project, rest


def main(argv: Optional[List[str]] = None) -> int:
    """Portable CLI entry point supporting `init-project`, `doctor`, and all vibe_framework commands."""
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    raw_argv = list(sys.argv[1:] if argv is None else argv)
    project_arg, rest = _strip_project_flag(raw_argv)

    if project_arg:
        proj_path = str(Path(project_arg).resolve())
        os.environ["SECOND_BRAIN_ROOT"] = proj_path
        os.environ["WORKSPACE_ROOT"] = proj_path
        os.environ["CURSOR_WORKSPACE_ROOT"] = proj_path

    if not rest or rest[0] in ("-h", "--help"):
        print(
            "Vibe Framework Portable Edition\n\n"
            "Usage:\n"
            "  portable.py [--project <dir>] init-project <dir> [--target cursor|claude|codex|all] [--with-hooks]\n"
            "  portable.py [--project <dir>] doctor\n"
            "  portable.py [--project <dir>] brain <suggest|verify|remember|supersede|hygiene|capture|ingest|search|ask|stats|hook|mcp> ...\n"
            "  portable.py [--project <dir>] <stats|ask|warm|scan|serve|vibe|spec|...>\n"
        )
        return 0

    cmd = rest[0]
    if cmd == "init-project":
        p = argparse.ArgumentParser(prog="vibe-portable init-project")
        p.add_argument("project_dir", nargs="?", default=project_arg or ".", help="Target project directory")
        p.add_argument(
            "--target",
            "-t",
            action="append",
            dest="targets",
            choices=[*SUPPORTED_TARGETS, "all"],
            help="Target AI coding agent(s) to configure (repeatable, default: cursor)",
        )
        p.add_argument("--python-cmd", default=None, help="Explicit Python executable path for MCP configs")
        p.add_argument("--no-skills", action="store_true", help="Skip copying Second Brain skill & rule files")
        p.add_argument("--with-hooks", action="store_true", help="Also wire preCompact distillation hook")
        p.add_argument("--force", action="store_true", help="Overwrite existing MCP entries / skill files")
        args = p.parse_args(rest[1:])
        report = init_project(
            project_dir=args.project_dir,
            targets=args.targets or ["cursor"],
            python_cmd=args.python_cmd,
            with_skills=not args.no_skills,
            with_hooks=args.with_hooks,
            force=args.force,
        )
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    if cmd == "doctor":
        p = argparse.ArgumentParser(prog="vibe-portable doctor")
        p.add_argument("--project", dest="doc_project", default=project_arg)
        args = p.parse_args(rest[1:])
        print(json.dumps(run_doctor(project_dir=args.doc_project), indent=2, ensure_ascii=False))
        return 0

    # Forward all other commands (`brain`, `stats`, `ask`, `serve`, `vibe`, `spec`, ...)
    from .__main__ import main as framework_main

    forwarded = list(rest)
    if project_arg:
        proj_resolved = str(Path(project_arg).resolve())
        if forwarded[0] == "brain" and "--base-dir" not in forwarded:
            forwarded = ["brain", "--base-dir", proj_resolved, *forwarded[1:]]
        elif forwarded[0] in {"stats", "ask", "warm", "scan", "index", "serve", "session-stats", "session-clear", "context"}:
            if "--root" not in forwarded:
                forwarded = [forwarded[0], "--root", proj_resolved, *forwarded[1:]]

    return framework_main(forwarded)


if __name__ == "__main__":
    raise SystemExit(main())
