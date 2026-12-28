import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from vibe_framework.__main__ import main
from vibe_framework.dashboard import Dashboard
from vibe_framework.session_memory import SessionMemory


class ProjectUsageTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name)
        self.root = self.project / ".cursor"
        self.root.mkdir()
        self.sessions = self.project / "sessions"
        self.sessions.mkdir()
        env = patch.dict(os.environ, CODEX_HOME=tmp.name)
        env.start()
        self.addCleanup(env.stop)

    def cli(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main([args[0], "--root", str(self.root), *args[1:]]), 0)
        return json.loads(out.getvalue())

    def test_live_project_counters(self):
        def event(n):
            return json.dumps({"type": "event_msg", "payload": {"type": "token_count",
                "info": {"total_token_usage": {"input_tokens": n, "cached_input_tokens": 3,
                "output_tokens": 4, "total_tokens": n + 4}}}}) + "\n"

        for name, cwd in [("here", self.project), ("other", self.project.parent)]:
            path = self.sessions / (name + ".jsonl")
            path.write_text(json.dumps({"type": "session_meta", "payload": {
                "id": name, "cwd": str(cwd)}}) + '\n{"type":"event_msg","payload":{"type":"task_started"}}\n'
                + event(6) + event(9) + event(9) + "bad\n", encoding="utf8")
        dash = Dashboard(root=self.root, memory_path=self.project / ".cache/memory.json")
        usage = dash._stats()["usage"]
        self.assertEqual(usage["total_tokens"], 13)
        self.assertEqual(usage["turns"], 1)
        self.assertEqual(usage["cached_input_tokens"], 3)
        with (self.sessions / "here.jsonl").open("a") as f:
            f.write(event(20))
        self.assertEqual(dash._stats()["usage"]["total_tokens"], 24)
        self.assertEqual(self.cli("stats")["usage"]["total_tokens"], 24)

    def test_cli_session_and_ask(self):
        cache = self.project / ".cache"
        mem = SessionMemory(cache_path=cache / "session_memory.json")
        mem.mark_file_read(str(self.project / "example.py"), 42)
        mem.mark_file_read(str(self.project / "example.py"), 42)
        session = self.cli("session-stats")
        self.assertEqual(session["total_tokens"], 42)
        self.assertEqual(session["cache_hits"], 1)
        skill = self.root / "skills/ui_frontend-taste/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("Use readable typography.", encoding="utf8")
        asks = [self.cli("ask", "redesign landing page") for _ in range(2)]
        self.assertGreater(asks[0]["context_tokens"], 0)
        self.assertTrue(asks[1]["from_cache"])
        asks.append(self.cli("ask", "redesign landing page", "--max-tokens", "5"))
        self.assertFalse(asks[2]["from_cache"])
        usage = self.cli("stats")["usage"]
        self.assertEqual(usage["requests"], 3)
        self.assertEqual(usage["cache_hits"], 1)
        self.assertEqual(usage["context_tokens"], sum(x["context_tokens"] for x in asks))
        self.assertIsNone(usage["total_tokens"])
        self.assertTrue((cache / "memory.json").exists())

    def test_cursor_hook_keeps_only_counters(self):
        for event in [
            {"hook_event_name": "afterAgentResponse", "text": "private test response"},
            {"hook_event_name": "preCompact", "context_tokens": 123},
        ]:
            with patch("sys.stdin", io.StringIO(json.dumps(event))):
                self.assertEqual(self.cli("cursor-event"), {})
        usage = self.cli("stats")["usage"]
        self.assertEqual(usage["cursor_responses"], 1)
        self.assertGreater(usage["cursor_estimated_tokens"], 0)
        self.assertEqual(usage["cursor_context_tokens"], 123)
        self.assertIsNone(usage["total_tokens"])
        for path in (self.project / ".cache").iterdir():
            self.assertNotIn(b"private test response", path.read_bytes())

    def test_project_directory_and_asset_root_match(self):
        self.cli("ask", "test")
        self.assertEqual(self.cli("stats")["usage"]["requests"], 1)
        self.assertEqual(self.cli("stats")["usage"]["requests"], self.cli(
            "stats", "--root", str(self.project))["usage"]["requests"])

    def test_agents_root_reads_its_own_skills(self):
        root = self.project / ".agents"
        skill = root / "skills/ui_frontend-taste/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("Project typography.", encoding="utf8")
        self.assertIn("Project typography.", self.cli(
            "ask", "redesign landing page", "--root", str(root))["context_text"])

    def test_relative_file_is_scoped_to_api_project(self):
        from vibe_framework.cursor_integration import CursorIntegration

        (self.project / "sample.txt").write_text("example", encoding="utf8")
        api = CursorIntegration(root=self.project, cache_path=self.project / ".cache/session_memory.json")
        api.mark_file_read("sample.txt", 5)
        self.assertTrue(api.check_file_freshness("sample.txt"))
        self.assertEqual(api.session_memory.get_recent_files(), [str((self.project / "sample.txt").resolve())])
        self.assertEqual(api.session_memory.get_stats().cache_misses, 1)
