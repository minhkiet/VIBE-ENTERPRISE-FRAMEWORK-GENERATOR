"""Local registry and read-only status for explicitly registered projects."""

from __future__ import annotations

import hashlib
import os
import sqlite3
import stat
import subprocess
from contextlib import contextmanager
from pathlib import Path

from .project_usage import project_dir, projects_usage

_SKIP_DIRS = {".cache", ".git", ".venv", "node_modules", "__pycache__", "bin",
              "obj", "dist", "build", "vendor", "venv"}


def project_files(root: Path, *, skip_hidden: bool = False):
    """Walk regular files without traversing symlinks or Windows junctions."""
    def raise_error(exc):
        raise exc

    def usable(path):
        try:
            info = path.lstat()
        except FileNotFoundError:
            return False
        return not (stat.S_ISLNK(info.st_mode) or
                    getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)

    for directory, dirs, files in os.walk(root, onerror=raise_error):
        parent = Path(directory)
        dirs[:] = sorted(name for name in dirs if name not in _SKIP_DIRS
                         and not (skip_hidden and name.startswith("."))
                         and usable(parent / name))
        for name in sorted(files):
            path = parent / name
            if not (skip_hidden and name.startswith(".")) and usable(path) and path.is_file():
                yield path


def project_key(path) -> str:
    return os.path.normcase(str(project_dir(Path(path).expanduser())))


@contextmanager
def registry():
    default = Path.home() / ".vibe-framework/projects.sqlite3"
    path = Path(os.environ.get("VIBE_PROJECTS_DB") or default).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        with db:
            db.executescript("""
                PRAGMA foreign_keys = ON;
                CREATE TABLE IF NOT EXISTS projects (
                    key TEXT PRIMARY KEY, path TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS notes (
                    project TEXT NOT NULL REFERENCES projects(key),
                    collection TEXT NOT NULL, source TEXT NOT NULL, text TEXT NOT NULL,
                    PRIMARY KEY (project, collection, source)
                );
                CREATE TABLE IF NOT EXISTS watch_observations (
                    id INTEGER PRIMARY KEY, project TEXT NOT NULL REFERENCES projects(key),
                    observed_at REAL NOT NULL, state TEXT NOT NULL, is_change INTEGER NOT NULL
                );
                CREATE INDEX IF NOT EXISTS watch_by_project ON watch_observations(project, id DESC);
                CREATE INDEX IF NOT EXISTS watch_by_date ON watch_observations(observed_at);
            """)
            yield db
    finally:
        db.close()


def add_project(db, path):
    path = project_dir(Path(path).expanduser())
    if not path.is_dir():
        raise ValueError(f"Project directory not found: {path}")
    db.execute("INSERT OR IGNORE INTO projects VALUES (?, ?)", (project_key(path), str(path)))
    return {"path": str(path), "name": path.name}


def require_project(db, path):
    key = project_key(path)
    if db.execute("SELECT 1 FROM projects WHERE key = ?", (key,)).fetchone() is None:
        raise ValueError(f"Register the project first with projects add: {path}")
    return key


def list_projects(db):
    return [{"path": row["path"], "name": Path(row["path"]).name}
            for row in db.execute("SELECT path FROM projects ORDER BY key")]


def _update_revision(digest, root, relative):
    try:
        info = (root / relative).lstat()
        digest.update(f"{relative}\0{info.st_size}:{info.st_mtime_ns}\0".encode(
            "utf-8", errors="surrogateescape"))
    except (FileNotFoundError, NotADirectoryError):
        pass  # A Git deletion, or a file removed during this poll.


def _workspace_status(root: Path):
    if not root.is_dir():
        return {"state": "missing"}
    digest = hashlib.sha256()
    if (root / ".git").exists():
        git = subprocess.run(
            ["git", "--no-optional-locks", "-C", str(root), "status", "--porcelain=v2",
             "--branch", "--no-renames", "--untracked-files=all", "-z"],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20,
        )
        digest.update(git.stdout)
        branch = head = None
        changed = 0
        changed_paths = []
        for record in git.stdout.decode("utf-8", errors="surrogateescape").split("\0"):
            if record.startswith("# branch.head "):
                branch = record.removeprefix("# branch.head ")
            elif record.startswith("# branch.oid "):
                head = record.removeprefix("# branch.oid ")
            elif record.startswith(("1 ", "u ", "? ")):
                changed += 1
                fields = 8 if record[0] == "1" else 10 if record[0] == "u" else 1
                relative = record.split(" ", fields)[-1]
                if len(changed_paths) < 20:
                    changed_paths.append(relative)
                _update_revision(digest, root, relative)
        return {"state": "available", "kind": "git", "branch": branch, "head": head,
                "changed_files": changed, "changed_paths": changed_paths, "revision": digest.hexdigest()}

    count = 0
    for path in project_files(root):
        _update_revision(digest, root, str(path.relative_to(root)))
        count += 1
    return {"state": "available", "kind": "directory", "tracked_files": count,
            "revision": digest.hexdigest()}


def project_status(projects):
    usage = projects_usage(project["path"] for project in projects)
    results = []
    for project in projects:
        root = Path(project["path"])
        try:
            status = _workspace_status(root)
        except (OSError, subprocess.SubprocessError) as exc:
            error = exc.stderr if isinstance(exc, subprocess.CalledProcessError) else None
            status = {"state": "error", "error": error.decode(errors="replace").strip() if error else str(exc)}
        results.append({**project, **status, "usage": usage[project_dir(root)]})
    return results
