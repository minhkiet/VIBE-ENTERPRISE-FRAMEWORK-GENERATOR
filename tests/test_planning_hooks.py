import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / ".agents/skills/planning-with-files/scripts/workspace-hook.py"


class TestPlanningHooks(unittest.TestCase):
    def run_hook(self, host, event, **overrides):
        env = {
            key: value for key, value in os.environ.items()
            if not key.startswith("PWF_") and key not in {"PLAN_ID", "PLANNING_DISABLED"}
        }
        env.update(overrides)
        result = subprocess.run(
            [sys.executable, str(HOOK), host, event],
            cwd=self.workspace,
            input=json.dumps({
                "cwd": str(self.workspace),
                "session_id": "test-session",
                "conversation_id": "cursor-session",
                "generation_id": "first-turn",
            }),
            capture_output=True,
            text=True,
            check=True,
            timeout=15,
            env=env,
        )
        return json.loads(result.stdout or "{}")

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="vibe planning ")
        self.addCleanup(temp.cleanup)
        self.workspace = Path(temp.name)

    def test_hooks_inject_the_plan_with_native_output(self):
        plan = self.workspace / "task_plan.md"
        plan.write_text("# Workspace hook smoke test\n", encoding="utf-8")
        codex = self.run_hook("codex", "SessionStart")
        self.assertIn("Workspace hook smoke test", codex["hookSpecificOutput"]["additionalContext"])
        cursor = self.run_hook("cursor", "sessionStart")
        self.assertIn("Workspace hook smoke test", cursor["additional_context"])

    def test_hooks_are_quiet_without_a_plan_or_when_disabled(self):
        self.assertEqual(self.run_hook("cursor", "sessionStart"), {})
        (self.workspace / "task_plan.md").write_text("# Private plan\n", encoding="utf-8")
        self.assertEqual(self.run_hook("codex", "UserPromptSubmit", PLANNING_DISABLED="1"), {})
        self.assertNotIn("Private plan", str(self.run_hook("cursor", "sessionStart", PLAN_ID="missing")))
