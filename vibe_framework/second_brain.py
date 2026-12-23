"""Persist curated notes locally and retrieve short passages with source references."""

from __future__ import annotations

import heapq
import os
import re
import unicodedata
from pathlib import Path

from .projects import project_files, require_project
from .token_optimizer import TokenOptimizer

_EXTENSIONS = {".md", ".txt"}
_MAX_BYTES = 256 * 1024
_STOP_WORDS = set("ai cua la va cho da se co o trong mot cac the ve nhu gi nao the a an the and or of for to is it in".split())


def ingest_notes(db, project, source):
    key = require_project(db, project)
    source = Path(source).expanduser().resolve(strict=True)
    if not (source.is_dir() or source.is_file() and source.suffix.lower() in _EXTENSIONS):
        raise ValueError("Choose a curated Markdown/TXT file or notes directory")
    collection = os.path.normcase(str(source))
    files = project_files(source, skip_hidden=True) if source.is_dir() else [source]
    documents = {}
    for path in files:
        if path.suffix.lower() in _EXTENSIONS:
            with path.open("rb") as stream:
                data = stream.read(_MAX_BYTES + 1)
            if len(data) > _MAX_BYTES:
                raise ValueError(f"Note exceeds {_MAX_BYTES // 1024} KiB: {path}")
            documents[str(path)] = data.decode("utf-8-sig")

    # Import an entire collection atomically. Do not replace the old snapshot
    # if any selected note cannot be read or decoded.
    db.execute("BEGIN IMMEDIATE")
    old = {row["source"]: row["text"] for row in db.execute(
        "SELECT source, text FROM notes WHERE project = ? AND collection = ?", (key, collection))}
    modified = [(key, collection, path, content) for path, content in documents.items()
                if old.get(path) != content]
    deleted = old.keys() - documents.keys()
    db.executemany("""INSERT INTO notes VALUES (?, ?, ?, ?)
        ON CONFLICT(project, collection, source) DO UPDATE SET text=excluded.text""", modified)
    db.executemany("DELETE FROM notes WHERE project = ? AND collection = ? AND source = ?",
                   ((key, collection, path) for path in deleted))
    return {"files": len(documents), "updated": len(modified), "removed": len(deleted)}


def _words(text):
    normalized = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
    plain = "".join(char for char in normalized if not unicodedata.combining(char))
    return set(re.findall(r"[^\W_]+", plain))


def _passages(rows, terms):
    seen = set()
    for row in rows:
        source, text = row["source"], row["text"]
        for line, content in enumerate(text.splitlines(), start=1):
            content = content.strip()
            for offset in range(0, len(content), 450):
                excerpt = content[offset:offset + 550]
                score = len(terms & _words(excerpt))
                identity = (source, line, excerpt)
                if score and identity not in seen:
                    seen.add(identity)
                    yield score, source, line, excerpt


def search_notes(db, project, query, max_tokens=768):
    key = require_project(db, project)
    terms = (_words(query) - _STOP_WORDS) or _words(query)
    if not terms or max_tokens <= 0:
        return [], "", 0
    rows = db.execute("SELECT source, text FROM notes WHERE project = ? ORDER BY source, collection", (key,))
    candidates = heapq.nlargest(12, _passages(rows, terms), key=lambda hit: hit[0])
    estimator = TokenOptimizer()
    matches, context, tokens = [], "", 0
    for _, source, line, excerpt in candidates:
        block = f"[{source}:{line}]\n{excerpt}"
        proposed = "\n\n".join(filter(None, (context, block)))
        size = estimator.estimate_tokens(proposed)
        if size <= max_tokens:
            matches.append({"source": source, "line": line, "excerpt": excerpt})
            context, tokens = proposed, size
        if len(matches) == 4:
            break
    return matches, context, tokens
