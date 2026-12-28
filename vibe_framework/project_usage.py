"""Project-scoped counters, with optional request previews for the dashboard."""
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
_USAGE_EVENTS = (b'"task_started"', b'"token_count"')
_REQUEST_EVENTS = (b'"task_complete"', b'"turn_aborted"', b'"user_message"', b'"user"')
_CONTEXT_PREFIXES = ("# AGENTS.md instructions", "<environment_context",
                     "<codex_internal_context", "<permissions instructions",
                     "<turn_aborted", "<image", "</image")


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


def _request_preview(event_type, payload):
    if event_type == "event_msg" and payload.get("type") == "user_message":
        texts = [payload.get("message")]
    elif (event_type == "response_item" and payload.get("type") == "message"
          and payload.get("role") == "user" and isinstance(payload.get("content"), list)):
        texts = [part.get("text") for part in payload["content"]
                 if isinstance(part, dict) and part.get("type") == "input_text"]
    else:
        return None
    for text in texts:
        if isinstance(text, str) and not text.lstrip().startswith(_CONTEXT_PREFIXES):
            preview = " ".join(text.split())
            if preview:
                return preview if len(preview) <= 140 else preview[:139].rstrip() + "…"
    return None


@lru_cache(maxsize=2048)
def _session_counts(path, mtime_ns, size, include_ranking=False):
    # A growing or replaced log invalidates the cached summary.
    with path.open("rb") as stream:
        stream.readline()
        turns = 0
        latest = None
        daily = {}
        requests = []
        current = None
        high_water = [0] * len(FIELDS)
        event_markers = _USAGE_EVENTS + _REQUEST_EVENTS if include_ranking else _USAGE_EVENTS
        for line in stream:
            if not any(marker in line for marker in event_markers):
                continue
            try:
                event = json.loads(line)
            except (ValueError, UnicodeError):
                continue  # Partial write, retry when file grows.
            if not isinstance(event, dict):
                continue
            payload = event.get("payload")
            if not isinstance(payload, dict):
                continue
            event_type = event.get("type")
            kind = payload.get("type") if event_type == "event_msg" else None
            if kind == "task_started":
                turns += 1
                if include_ranking:
                    stamp = event.get("timestamp")
                    current = {"id": payload.get("turn_id"), "number": turns,
                               "started_at": stamp if _event_day(stamp) else None,
                               "preview": None, "daily": {}}
                    requests.append(current)
                continue
            if kind in ("task_complete", "turn_aborted"):
                if current and (not current["id"] or not payload.get("turn_id")
                                or payload["turn_id"] == current["id"]):
                    current = None
                continue
            if current and kind != "token_count":
                preview = _request_preview(event_type, payload)
                if preview:
                    if current["preview"] is None:
                        current["preview"] = preview
                    elif current["preview"] != preview:
                        current["multiple_messages"] = True
            info = payload.get("info")
            if kind != "token_count" or not isinstance(info, dict):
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
                    if current:
                        turn_day = current["daily"].setdefault(day, [0] * len(FIELDS))
                        current["daily"][day] = [a + b for a, b in zip(turn_day, delta)]
        return turns, latest, daily, requests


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


def projects_usage(roots, *, include_daily=False, ranking_days=None):
    projects, errors = _project_sessions(roots, include_ranking=ranking_days is not None)
    return {project: _summarize(project, sessions, errors, include_daily, ranking_days)
            for project, sessions in projects.items()}


def _project_sessions(roots, *, include_ranking, session_id=None):
    projects = {project_dir(root): {} for root in roots}
    if not projects:
        return projects, 0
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
                if (sessions is not None and (session_id is None or session_id == sid)
                        and (sid not in sessions or stat.st_mtime_ns > sessions[sid][0])):
                    session = _session_counts(*sample, include_ranking=include_ranking)
                    sessions[sid] = (stat.st_mtime_ns, *session)
        except (OSError, ValueError):
            errors += 1

    return projects, errors


def _summarize(project, sessions, errors, include_daily, ranking_days):
    # Codex reports cumulative snapshots. Count only the latest per session.
    samples = [counts for _, _, counts, _, _ in sessions.values() if counts is not None]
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
        for _, _, _, session_daily, _ in sessions.values():
            for day, delta in session_daily.items():
                totals_for_day = daily.setdefault(day, dict.fromkeys(FIELDS, 0))
                for field, count in zip(FIELDS, delta):
                    totals_for_day[field] += count
        summary["daily"] = daily
    if ranking_days is not None:
        summary.update(_rank_sessions(sessions, ranking_days))
    return summary


def _rank_sessions(sessions, days):
    ranked = []
    top_request = None
    for sid, (_, _, _, daily, requests) in sessions.items():
        matching_days = daily.keys() & days
        tokens = sum(daily[day][-1] for day in matching_days)
        if not tokens:
            continue
        largest = None
        for request in requests:
            request_tokens = sum(request["daily"][day][-1] for day in request["daily"].keys() & days)
            if request_tokens and (largest is None or request_tokens > largest["total_tokens"]):
                largest = {key: request[key] for key in ("id", "number", "preview")}
                largest.update(session_id=sid, total_tokens=request_tokens,
                               multiple_messages=request.get("multiple_messages", False))
        if largest and (top_request is None or largest["total_tokens"] > top_request["total_tokens"]):
            top_request = largest
        ranked.append({"id": sid, "total_tokens": tokens,
                       "last_day": max(matching_days), "top_request": largest})
    ranked.sort(key=lambda session: (session["total_tokens"], session["last_day"], session["id"]), reverse=True)
    return {"top_sessions": ranked[:5], "top_request": top_request}


def session_details(root, session_id, days):
    project = project_dir(root)
    projects, _ = _project_sessions([project], include_ranking=True, session_id=session_id)
    session = projects[project].get(session_id)
    if session is None:
        return None

    _, _, _, daily, requests = session
    total = sum(daily[day][-1] for day in daily.keys() & days)
    attributed = 0
    rows = []
    for request in requests:
        records = [values for day, values in request["daily"].items() if day in days]
        if not records and _event_day(request["started_at"]) not in days:
            continue
        counts = dict(zip(FIELDS, map(sum, zip(*records)))) if records else None
        if counts:
            attributed += counts["total_tokens"]
        rows.append({key: value for key, value in request.items() if key != "daily"} | {"tokens": counts})
    return {"id": session_id, "total_tokens": total, "unattributed_tokens": total - attributed,
            "requests": rows}
