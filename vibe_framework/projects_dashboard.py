"""Persist workspace observations and assemble daily dashboard data."""

import json
import os
import time
from datetime import date, datetime, timedelta
from pathlib import Path

from .project_usage import project_dir, projects_usage, session_details
from .projects import registry


def record_observations(db, projects, *, now=None):
    """Store one baseline per project, followed by actual workspace changes."""
    observed_at = time.time() if now is None else now
    if not db.in_transaction:
        db.execute("BEGIN IMMEDIATE")
    for project in projects:
        key = os.path.normcase(project["path"])
        state = json.dumps({k: v for k, v in project.items() if k not in {"path", "name", "usage"}},
                           sort_keys=True)
        previous = db.execute(
            "SELECT observed_at, state FROM watch_observations WHERE project = ? ORDER BY id DESC LIMIT 1",
            (key,),
        ).fetchone()
        if previous is None or (observed_at >= previous["observed_at"] and state != previous["state"]):
            db.execute("INSERT INTO watch_observations(project, observed_at, state, is_change) "
                       "VALUES (?, ?, ?, ?)", (key, observed_at, state, previous is not None))


def _observation(row):
    return {**json.loads(row["state"]),
            "at": datetime.fromtimestamp(row["observed_at"]).astimezone().isoformat()}


def _project_dates(days):
    today = date.today()
    return [today - timedelta(days=i) for i in reversed(range(days))]


def project_overview(days):
    local_days = _project_dates(days)
    dates = [day.isoformat() for day in local_days]
    lower = datetime.combine(local_days[0], datetime.min.time()).timestamp()
    upper = datetime.combine(local_days[-1] + timedelta(days=1), datetime.min.time()).timestamp()
    with registry() as db:
        db.execute("BEGIN")  # One consistent view of the registry and its observations.
        projects = {}
        for row in db.execute("""
            SELECT p.key, p.path, w.observed_at, w.state,
                   (SELECT observed_at FROM watch_observations WHERE project = p.key
                    ORDER BY id LIMIT 1) AS first_seen
            FROM projects AS p
            LEFT JOIN watch_observations AS w ON w.id = (
                SELECT id FROM watch_observations WHERE project = p.key ORDER BY id DESC LIMIT 1
            )
            ORDER BY p.key
        """):
            first = row["first_seen"]
            projects[row["key"]] = {
                "path": row["path"], "name": Path(row["path"]).name,
                "latest": _observation(row) if row["state"] else None,
                "observed_since": datetime.fromtimestamp(first).date().isoformat() if first is not None else None,
                "daily": {},
            }
        for row in db.execute("""
            SELECT project, observed_at, state FROM watch_observations
            WHERE observed_at >= ? AND observed_at < ? AND is_change = 1
            ORDER BY observed_at DESC, id DESC
        """, (lower, upper)):
            day = datetime.fromtimestamp(row["observed_at"]).date().isoformat()
            bucket = projects[row["project"]]["daily"].setdefault(day, {"changes": 0, "events": []})
            bucket["changes"] += 1
            if len(bucket["events"]) < 10:
                bucket["events"].append(_observation(row))

    usage = projects_usage((item["path"] for item in projects.values()), include_daily=True,
                           ranking_days=set(dates))
    for item in projects.values():
        counters = usage[project_dir(item["path"])]
        item["top_sessions"] = counters["top_sessions"]
        item["top_request"] = counters["top_request"]
        for day in dates:
            if day in counters["daily"]:
                item["daily"].setdefault(day, {})["tokens"] = counters["daily"][day]
    return {"dates": dates, "projects": list(projects.values()),
            "updated_at": datetime.now().astimezone().isoformat()}


def project_session_detail(project, session, days):
    with registry() as db:
        row = db.execute("SELECT path FROM projects WHERE path = ?", (project,)).fetchone()
    if row is None:
        return None
    dates = [day.isoformat() for day in _project_dates(days)]
    detail = session_details(row["path"], session, set(dates))
    if detail is None:
        return None
    return {**detail, "project": Path(row["path"]).name, "dates": dates}
