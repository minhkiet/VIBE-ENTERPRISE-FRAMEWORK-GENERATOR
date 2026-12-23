"""Project-scoped counters. Never copy prompts or tool output from agent logs."""
from __future__ import annotations

import json
import logging
import os
import sqlite3
from contextlib import closing
from datetime import datetime
from functools import lru_cache
from pathlib import Path

log = logging.getLogger(__name__)
FIELDS = ("input_tokens", "cached_input_tokens", "output_tokens", "total_tokens")


def project_dir(root):
    path = Path(root).resolve()
    return path.parent if path.name in (".cursor", ".codex", ".claude", ".agents") else path


def _record(root, **metrics):
    path = project_dir(root) / ".cache/vibe_usage.sqlite3"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path, timeout=1)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS metrics (name TEXT PRIMARY KEY, value INTEGER)")
            db.executemany("""INSERT INTO metrics VALUES (?, ?)
                ON CONFLICT(name) DO UPDATE SET value=CASE
                WHEN name='cursor_context_tokens' THEN excluded.value
                ELSE value+excluded.value END""", metrics.items())
    except (OSError, sqlite3.Error) as exc:
        log.warning("Could not record project usage: %s", exc)


def record_request(root, tokens, hit):
    _record(root, requests=1, context_tokens=tokens, cache_hits=hit)


def record_cursor_event(root, event):
    """Store a response estimate or the last pre-compaction snapshot, never text."""
    from .token_optimizer import TokenOptimizer

    if not isinstance(event, dict):
        return
    name = event.get("hook_event_name")
    if name == "afterAgentResponse" and isinstance(event.get("text"), str):
        estimate = TokenOptimizer().estimate_tokens(event["text"])
        _record(root, cursor_responses=1, cursor_estimated_tokens=estimate)
    elif name == "preCompact":
        tokens = event.get("context_tokens")
        if type(tokens) is int and 0 <= tokens < 2**63:
            _record(root, cursor_context_tokens=tokens)


@lru_cache(maxsize=4096)
def _session_meta(path, mtime_ns, size):
    with path.open("rb") as stream:
        meta = json.loads(stream.readline())
        if not isinstance(meta, dict) or meta.get("type") != "session_meta":
            return None
        data = meta.get("payload")
        if not isinstance(data, dict) or not isinstance(data.get("cwd"), str):
            return None
        cwd = Path(data["cwd"])
        if not cwd.is_absolute():
            return None
        sid = data.get("id")
        if not isinstance(sid, str) or not sid:
            return None
        return Path(os.path.realpath(cwd)), sid


@lru_cache(maxsize=2048)
def _session_counts(path, mtime_ns, size):
    # Cache only counters. A growing or replaced log invalidates this entry.
    with path.open("rb") as stream:
        stream.readline()
        turns = 0
        latest = None
        daily = {}
        high_water = [0] * len(FIELDS)
        for line in stream:
            if b'"task_started"' not in line and b'"token_count"' not in line:
                continue
            try:
                event = json.loads(line)
            except (ValueError, UnicodeError):
                continue  # Partial write, retry when file grows.
            if not isinstance(event, dict) or event.get("type") != "event_msg":
                continue
            payload = event.get("payload")
            if not isinstance(payload, dict):
                continue
            if payload.get("type") == "task_started":
                turns += 1
            info = payload.get("info")
            if payload.get("type") != "token_count" or not isinstance(info, dict):
                continue
            counts = info.get("total_token_usage")
            if not isinstance(counts, dict):
                continue
            values = [counts.get(k, 0) for k in FIELDS]
            if "total_tokens" in counts and all(type(v) is int and v >= 0 for v in values):
                latest = values
                delta = [max(0, value - last) for value, last in zip(values, high_water)]
                high_water = [max(value, last) for value, last in zip(values, high_water)]
                day = _event_day(event.get("timestamp")) if any(delta) else None
                if day:
                    daily[day] = [a + b for a, b in zip(daily.get(day, [0] * len(FIELDS)), delta)]
        return turns, latest, daily


def _event_day(timestamp):
    if not isinstance(timestamp, str):
        return None
    try:
        at = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        return at.astimezone().date().isoformat() if at.tzinfo else None
    except (ValueError, OverflowError, OSError):
        return None


def project_usage(root):
    return projects_usage([root])[project_dir(root)]


def projects_usage(roots, *, include_daily=False):
    projects = {project_dir(root): {} for root in roots}
    if not projects:
        return {}
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    errors = 0
    for path in (home / "sessions").rglob("*.jsonl"):
        try:
            stat = path.stat()
            sample = (path, stat.st_mtime_ns, stat.st_size)
            item = _session_meta(*sample)
            if item:
                project, sid = item
                sessions = projects.get(project)
                if sessions is not None and (sid not in sessions or stat.st_mtime_ns > sessions[sid][0]):
                    turns, counts, daily = _session_counts(*sample)
                    sessions[sid] = (stat.st_mtime_ns, turns, counts, daily)
        except (OSError, ValueError):
            errors += 1

    return {project: _summarize(project, sessions, errors, include_daily)
            for project, sessions in projects.items()}


def _summarize(project, sessions, errors, include_daily):
    # Codex reports cumulative snapshots. Count only the latest per session.
    samples = [counts for _, _, counts, _ in sessions.values() if counts is not None]
    totals = dict(zip(FIELDS, map(sum, zip(*samples)))) if samples else dict.fromkeys(FIELDS)
    metrics = dict(requests=0, context_tokens=0, cache_hits=0, cursor_responses=0,
                   cursor_estimated_tokens=0, cursor_context_tokens=None)
    path = project / ".cache/vibe_usage.sqlite3"
    if path.is_file():
        try:
            with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
                for name, value in db.execute("SELECT name, value FROM metrics"):
                    if name in metrics and type(value) is int:
                        metrics[name] = value
        except sqlite3.Error:
            errors += 1
    summary = dict(totals, sessions=len(sessions), measured_sessions=len(samples),
                   turns=sum(s[1] for s in sessions.values()), read_errors=errors, **metrics)
    if include_daily:
        daily = {}
        for _, _, _, session_daily in sessions.values():
            for day, delta in session_daily.items():
                totals_for_day = daily.setdefault(day, dict.fromkeys(FIELDS, 0))
                for field, count in zip(FIELDS, delta):
                    totals_for_day[field] += count
        summary["daily"] = daily
    return summary
