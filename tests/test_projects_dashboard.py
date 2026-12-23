import json
from datetime import date, datetime, time, timedelta
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

from vibe_framework.dashboard import Dashboard


def test_daily_project_dashboard(tmp_path, monkeypatch):
    from vibe_framework.projects import add_project, registry
    from vibe_framework.projects_dashboard import record_observations

    monkeypatch.setenv("VIBE_PROJECTS_DB", str(tmp_path / "registry.db"))
    monkeypatch.setenv("CODEX_HOME", str(tmp_path))
    projects = [tmp_path / name for name in ("alpha", "beta")]
    yesterday = date.today() - timedelta(days=1)
    old = datetime.combine(yesterday, time(23, 55)).astimezone()
    new = datetime.combine(date.today(), time(0, 5)).astimezone()
    with registry() as db:
        items = []
        for project in projects:
            project.mkdir()
            items.append({**add_project(db, project), "revision": "original",
                          "state": "available", "changed_files": 0, "usage": {}})
    with registry() as db:
        record_observations(db, items, now=old.timestamp())
    with registry() as db:
        record_observations(db, items, now=new.timestamp())
        changed = {**items[0], "revision": "new", "changed_files": 1}
        record_observations(db, [changed], now=new.timestamp())
        record_observations(db, [{**changed, "usage": {"total_tokens": 160}}], now=new.timestamp())

    sessions = tmp_path / "sessions"
    sessions.mkdir()
    first = {"type": "session_meta", "payload": {"cwd": str(projects[0]), "id": "one"}}

    def event(at, count):
        return {"timestamp": at.isoformat(), "type": "event_msg", "payload": {
            "type": "token_count", "info": {"total_token_usage": {
                "input_tokens": count - 5, "cached_input_tokens": count // 2,
                "output_tokens": 5, "total_tokens": count,
            }},
        }}

    events = [first, event(old, 100), event(new, 100), event(new, 160),
              event(new, 150), event(new, 160)]
    (sessions / "alpha.jsonl").write_text("\n".join(map(json.dumps, events)), encoding="utf-8")

    dashboard = Dashboard(root=tmp_path, auth_token="test")
    with ThreadingHTTPServer(("127.0.0.1", 0), dashboard._make_handler()) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{server.server_port}"
            with pytest.raises(HTTPError) as unauthorized:
                urlopen(base + "/api/projects")
            assert unauthorized.value.code == 401
            with pytest.raises(HTTPError) as invalid:
                urlopen(base + "/api/projects?token=test&days=999")
            assert invalid.value.code == 400
            with urlopen(base + "/projects?token=test") as response:
                assert "Token Codex" in response.read().decode("utf-8")
            with urlopen(base + "/api/projects?token=test&days=7") as response:
                data = json.load(response)
        finally:
            server.shutdown()
            thread.join(timeout=5)

    alpha, beta = data["projects"]
    assert [alpha["name"], beta["name"]] == ["alpha", "beta"]
    assert alpha["daily"][str(yesterday)]["tokens"]["total_tokens"] == 100
    today = alpha["daily"][str(date.today())]
    assert today["tokens"]["total_tokens"] == 60
    assert today["tokens"]["cached_input_tokens"] == 30
    assert today["changes"] == 1
    assert today["events"][0]["changed_files"] == 1
    assert alpha["latest"]["revision"] == "new"
    assert beta["daily"] == {}
    assert beta["latest"]["revision"] == "original"
