import json
from datetime import date, datetime, time, timedelta
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.error import HTTPError
from urllib.parse import urlencode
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

    def message(kind, **payload):
        return {"timestamp": new.isoformat(), "type": "event_msg", "payload": {"type": kind, **payload}}

    def user(text):
        return {"type": "response_item", "payload": {"type": "message", "role": "user",
                "content": [{"type": "input_text", "text": text}]}}

    events = [first, {**message("task_started", turn_id="turn-a"), "timestamp": old.isoformat()},
              user("# AGENTS.md instructions for alpha\nIgnore this context envelope"),
              user("Kiểm tra Excel\nYêu cầu ưu tiên"), event(old, 100),
              event(new, 100), message("task_complete", turn_id="turn-a"),
              message("task_started", turn_id="turn-b"), user("<codex_internal_context>injected</codex_internal_context>"),
              message("user_message", message="Chạy lại test"), user("Chạy lại test"),
              event(new, 135), event(new, 160), event(new, 150), event(new, 160),
              message("task_complete", turn_id="turn-b", last_agent_message="Do not show agent output"),
              message("task_started", turn_id="turn-c"), user("Yêu cầu thiếu số liệu"),
              message("turn_aborted", turn_id="turn-c")]
    (sessions / "alpha.jsonl").write_text("\n".join(map(json.dumps, events)), encoding="utf-8")
    another = [{**first, "payload": {**first["payload"], "id": "two"}}, event(new, 70)]
    (sessions / "second-alpha.jsonl").write_text("\n".join(map(json.dumps, another)), encoding="utf-8")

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
            with urlopen(base + "/api/projects?token=test&days=1") as response:
                today_only = json.load(response)
            session_url = base + "/api/projects/session?"
            params = {"project": str(projects[0]), "session": "one", "days": 7}
            with pytest.raises(HTTPError) as protected_detail:
                urlopen(session_url + urlencode(params))
            assert protected_detail.value.code == 401
            params["token"] = "test"
            with pytest.raises(HTTPError) as wrong_project:
                urlopen(session_url + urlencode({**params, "project": str(projects[1])}))
            assert wrong_project.value.code == 404
            with urlopen(session_url + urlencode(params)) as response:
                detail = json.load(response)
            with urlopen(session_url + urlencode({**params, "days": 1})) as response:
                detail_today = json.load(response)
            with urlopen(session_url + urlencode({**params, "session": "two"})) as response:
                detail_unassigned = json.load(response)
        finally:
            server.shutdown()
            thread.join(timeout=5)

    alpha, beta = data["projects"]
    assert [alpha["name"], beta["name"]] == ["alpha", "beta"]
    assert alpha["daily"][str(yesterday)]["tokens"]["total_tokens"] == 100
    today = alpha["daily"][str(date.today())]
    assert today["tokens"]["total_tokens"] == 130
    assert today["tokens"]["cached_input_tokens"] == 65
    assert today["changes"] == 1
    assert today["events"][0]["changed_files"] == 1
    assert alpha["latest"]["revision"] == "new"
    assert beta["daily"] == {}
    assert beta["latest"]["revision"] == "original"
    assert beta["top_sessions"] == []
    assert beta["top_request"] is None
    assert [(row["id"], row["total_tokens"]) for row in alpha["top_sessions"]] == [("one", 160), ("two", 70)]
    assert alpha["top_sessions"][1]["top_request"] is None
    assert alpha["top_request"]["preview"] == "Kiểm tra Excel Yêu cầu ưu tiên"
    assert alpha["top_request"]["total_tokens"] == 100
    assert alpha["top_request"]["id"] == "turn-a"
    assert alpha["top_request"]["session_id"] == "one"
    today_rank = today_only["projects"][0]
    assert [row["id"] for row in today_rank["top_sessions"]] == ["two", "one"]
    assert today_rank["top_request"]["preview"] == "Chạy lại test"
    assert today_rank["top_request"]["total_tokens"] == 60
    assert "Do not show agent output" not in json.dumps(data)
    assert "requests" not in alpha["top_sessions"][0]
    assert detail["total_tokens"] == 160
    assert detail["unattributed_tokens"] == 0
    rows = detail["requests"]
    assert [row["number"] for row in rows] == [1, 2, 3]
    assert rows[0]["preview"] == "Kiểm tra Excel Yêu cầu ưu tiên"
    assert rows[0]["tokens"]["total_tokens"] == 100
    assert rows[1]["tokens"] == {"input_tokens": 60, "cached_input_tokens": 30,
                                  "output_tokens": 0, "total_tokens": 60}
    assert rows[2]["tokens"] is None
    assert [row["number"] for row in detail_today["requests"]] == [2, 3]
    assert detail_unassigned["requests"] == []
    assert detail_unassigned["unattributed_tokens"] == 70
    assert "Do not show agent output" not in json.dumps(detail)
