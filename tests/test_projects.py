import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from vibe_framework.__main__ import main


class ProjectsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.a = self.base / "one" / "App"
        self.b = self.base / "two" / "App"
        for project in (self.a, self.b):
            project.mkdir(parents=True)
        env = patch.dict(os.environ, VIBE_PROJECTS_DB=str(self.base / "projects.db"),
                         CODEX_HOME=str(self.base))
        env.start()
        self.addCleanup(env.stop)

    def cli(self, *args):
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(list(map(str, args))), 0)
        return json.loads(output.getvalue())

    def test_registry_reports_all_and_tracks_changes(self):
        for path in (self.a, self.b, self.a / "."):
            self.cli("projects", "add", path)
        self.assertEqual(len(self.cli("projects", "list")), 2)
        self.cli("ask", "--root", self.b, "baseline")
        before = self.cli("projects", "status")
        self.assertEqual([p["usage"]["requests"] for p in before], [0, 1])
        (self.a / "new.txt").write_text("changed", encoding="utf-8")
        after = self.cli("projects", "status")
        self.assertNotEqual(before[0]["revision"], after[0]["revision"])
        self.assertEqual(before[1]["revision"], after[1]["revision"])
        self.a.rename(self.a.with_name("moved"))
        self.assertEqual(self.cli("projects", "status")[0]["state"], "missing")

    def test_second_brain_isolated_and_refreshed_on_skill_cache_hit(self):
        notes = self.base / "notes"
        notes.mkdir()
        source = notes / "incident.md"
        source.write_text("# Sự cố\n\nMáy chủ Apollo đã chuyển sang Hà Nội.", encoding="utf-8")
        (notes / ".env").write_text("Apollo hidden value", encoding="utf-8")
        for project in (self.a, self.b):
            self.cli("projects", "add", project)
        self.assertEqual(self.cli("brain", "ingest", self.a, notes)["files"], 1)
        hits = self.cli("brain", "search", self.a, "may chu Apollo")["matches"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(Path(hits[0]["source"]), source)
        self.assertEqual(self.cli("brain", "search", self.b, "Apollo")["matches"], [])
        query = ("ask", "--root", self.a, "--with-brain", "--max-tokens", 160, "Apollo")
        first = self.cli(*query)
        self.assertIn("Hà Nội", first["context_text"])
        source.write_text("Máy chủ Apollo đã chuyển sang Đà Nẵng.", encoding="utf-8")
        self.cli("brain", "ingest", self.a, notes)
        second = self.cli(*query)
        self.assertTrue(second["from_cache"])
        self.assertIn("Đà Nẵng", second["context_text"])
        self.assertNotIn("Hà Nội", second["context_text"])
        self.assertLessEqual(second["context_tokens"], 160)
        self.assertEqual(self.cli("brain", "search", self.a, "Apollo")["matches"][0]["source"], str(source))
        source.unlink()
        self.cli("brain", "ingest", self.a, notes)
        self.assertEqual(self.cli("brain", "search", self.a, "Apollo")["matches"], [])
