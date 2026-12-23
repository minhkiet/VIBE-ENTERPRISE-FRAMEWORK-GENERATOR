"""Command-line management and monitoring for the local project registry."""

import json
import math
import sqlite3
import sys
import time
from datetime import datetime


def _positive(value):
    number = int(value)
    if number <= 0:
        raise ValueError("must be positive")
    return number


def add_commands(sub):
    projects = sub.add_parser("projects", help="Register and monitor local projects")
    actions = projects.add_subparsers(dest="action", required=True)
    actions.add_parser("add", help="Register a project directory").add_argument("project")
    actions.add_parser("list", help="List registered projects")
    actions.add_parser("status", help="Report current workspace state and usage for all projects")
    watch = actions.add_parser("watch", help="Emit project changes until Ctrl+C (JSON lines)")
    watch.add_argument("--interval", type=float, default=30)
    projects.set_defaults(handler=_projects)

    brain = sub.add_parser("brain", help="Import and recall project notes locally")
    actions = brain.add_subparsers(dest="action", required=True)
    ingest = actions.add_parser("ingest", help="Import or refresh a curated Markdown/TXT source")
    ingest.add_argument("project")
    ingest.add_argument("source")
    search = actions.add_parser("search", help="Find passages with source references")
    search.add_argument("project")
    search.add_argument("query")
    search.add_argument("--max-tokens", type=_positive, default=768)
    brain.set_defaults(handler=_brain)


def _projects(args, db):
    from .projects import add_project, list_projects, project_status

    if args.action == "add":
        return add_project(db, args.project)
    if args.action == "list":
        return list_projects(db)
    return project_status(list_projects(db))


def _watch(args):
    from .projects import list_projects, project_status, registry
    from .projects_dashboard import record_observations

    if not math.isfinite(args.interval) or args.interval <= 0:
        raise ValueError("--interval must be positive and finite")
    previous = {}
    try:
        while True:
            with registry() as current_db:
                current = project_status(list_projects(current_db))
                observed_at = time.time()
                record_observations(current_db, current, now=observed_at)
            stamp = datetime.fromtimestamp(observed_at).astimezone().isoformat()
            for project in current:
                if previous.get(project["path"]) != project:
                    print(json.dumps({**project, "observed_at": stamp}, ensure_ascii=True), flush=True)
            previous = {project["path"]: project for project in current}
            time.sleep(args.interval)
    except KeyboardInterrupt:
        return 0


def _brain(args, db):
    from .second_brain import ingest_notes, search_notes

    if args.action == "ingest":
        return ingest_notes(db, args.project, args.source)
    matches, _, tokens = search_notes(db, args.project, args.query, args.max_tokens)
    return {"matches": matches, "context_tokens": tokens}


def run(args):
    from .projects import registry

    try:
        if args.cmd == "projects" and args.action == "watch":
            return _watch(args)
        with registry() as db:
            result = args.handler(args, db)
    except (OSError, ValueError, sqlite3.Error) as exc:
        print(f"vibe-framework: {exc}", file=sys.stderr)
        return 2
    if result is not None:
        print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0
