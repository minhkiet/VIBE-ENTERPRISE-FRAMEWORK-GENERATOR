"""
End-to-end verification of Vibe Framework Portable Edition in isolated external projects.

Tests run with PYTHONPATH stripped and CWD completely outside the repository so
any accidental dependency on the source checkout fails immediately.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from tools.build_portable import build_portable_bundle


def _isolated_env() -> dict[str, str]:
    env = dict(os.environ)
    for key in (
        "PYTHONPATH",
        "VIBE_PORTABLE_HOME",
        "SECOND_BRAIN_ROOT",
        "WORKSPACE_ROOT",
        "CURSOR_WORKSPACE_ROOT",
    ):
        env.pop(key, None)
    return env


class TestPortableBundle(unittest.TestCase):
    def test_build_and_run_isolated_across_multiple_projects(self):
        repo_root = Path(__file__).resolve().parent.parent

        with tempfile.TemporaryDirectory() as sandbox:
            sandbox_path = Path(sandbox)
            portable_dir = sandbox_path / "vibe-framework-portable"
            report = build_portable_bundle(
                repo_root=repo_root,
                output_dir=portable_dir,
                create_zip=True,
                create_pyz=True,
            )
            self.assertTrue(report["ok"])
            self.assertTrue((portable_dir / "portable.py").is_file())
            self.assertTrue((portable_dir / "vibe-framework.pyz").is_file())
            self.assertTrue((portable_dir / "vibe.bat").is_file())
            self.assertTrue((portable_dir / "vibe.ps1").is_file())
            self.assertTrue((portable_dir / "vibe.sh").is_file())
            self.assertTrue((portable_dir / "manifest.json").is_file())
            self.assertTrue((sandbox_path / "vibe-framework-portable.zip").is_file())

            # Verify archive has zero __pycache__ or .pyc files
            with zipfile.ZipFile(sandbox_path / "vibe-framework-portable.zip") as zf:
                names = zf.namelist()
                self.assertFalse(any("__pycache__" in n or n.endswith(".pyc") for n in names))
                self.assertTrue(any(n.endswith("vibe-framework.pyz") for n in names))
                self.assertTrue(any(n.endswith("mcp/second_brain_server.py") for n in names))

            env = _isolated_env()
            proj_a = sandbox_path / "external_project_alpha"
            proj_b = sandbox_path / "external_project_beta"
            proj_a.mkdir()
            proj_b.mkdir()

            # Pre-seed an existing custom MCP server in Project A to verify non-destructive merge
            (proj_a / ".cursor").mkdir()
            (proj_a / ".cursor" / "mcp.json").write_text(
                json.dumps({"mcpServers": {"custom-user-mcp": {"command": "echo", "args": ["ok"]}}}),
                encoding="utf-8",
            )

            # 1. Run `doctor` via both portable.py and single-file .pyz from external CWD
            doc_py = subprocess.run(
                [sys.executable, str(portable_dir / "portable.py"), "--project", str(proj_a), "doctor"],
                cwd=str(proj_a),
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            doc_data = json.loads(doc_py.stdout)
            self.assertTrue(doc_data["ok"])
            self.assertTrue(doc_data["fts5_available"])
            self.assertTrue(doc_data["mcp_scripts"]["second_brain_server.py"])

            pyz_doc = subprocess.run(
                [sys.executable, str(portable_dir / "vibe-framework.pyz"), "--project", str(proj_a), "doctor"],
                cwd=str(proj_a),
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertTrue(json.loads(pyz_doc.stdout)["ok"])

            # 2. Attach portable bundle to Project A (`init-project --target all --with-hooks`)
            init_proc = subprocess.run(
                [
                    sys.executable,
                    str(portable_dir / "portable.py"),
                    "init-project",
                    str(proj_a),
                    "--target",
                    "all",
                    "--with-hooks",
                ],
                cwd=str(proj_a),
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            init_data = json.loads(init_proc.stdout)
            self.assertTrue(init_data["ok"])
            self.assertTrue((proj_a / ".second_brain" / "data" / "vault").is_dir())
            self.assertTrue((proj_a / ".cursor" / "skills" / "ai_second-brain" / "SKILL.md").is_file())
            self.assertTrue((proj_a / ".cursor" / "rules" / "second-brain-recall.mdc").is_file())
            self.assertTrue((proj_a / ".cursor" / "hooks.json").is_file())
            self.assertTrue((proj_a / ".codex" / "config.toml").is_file())

            # Existing custom MCP server preserved alongside portable second-brain
            cursor_mcp = json.loads((proj_a / ".cursor" / "mcp.json").read_text(encoding="utf-8"))
            self.assertIn("custom-user-mcp", cursor_mcp["mcpServers"])
            self.assertIn("second-brain", cursor_mcp["mcpServers"])
            self.assertIn("vibe-framework", cursor_mcp["mcpServers"])
            self.assertIn("file-ops", cursor_mcp["mcpServers"])
            self.assertEqual(
                cursor_mcp["mcpServers"]["second-brain"]["env"]["SECOND_BRAIN_ROOT"],
                str(proj_a.resolve()),
            )

            # 3. Verify strict multi-project memory isolation (Project A vs Project B)
            subprocess.run(
                [
                    sys.executable,
                    str(portable_dir / "vibe-framework.pyz"),
                    "--project",
                    str(proj_a),
                    "brain",
                    "remember",
                    "--title",
                    "Alpha Secret Architecture",
                    "--content",
                    "Project Alpha uses PostgreSQL 16 on port 5439 with logical replication.",
                    "--tags",
                    "alpha,db",
                ],
                cwd=str(proj_a),
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )

            sug_a = subprocess.run(
                [
                    sys.executable,
                    str(portable_dir / "vibe-framework.pyz"),
                    "--project",
                    str(proj_a),
                    "brain",
                    "suggest",
                    "Project Alpha PostgreSQL port 5439",
                    "--session-id",
                    "s-alpha",
                    "--json",
                ],
                cwd=str(proj_a),
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            sug_a_data = json.loads(sug_a.stdout)
            self.assertTrue(sug_a_data["grounded"])
            self.assertIn("5439", sug_a_data["brief"])

            # Project B must NOT see Project A's knowledge
            sug_b = subprocess.run(
                [
                    sys.executable,
                    str(portable_dir / "vibe-framework.pyz"),
                    "--project",
                    str(proj_b),
                    "brain",
                    "suggest",
                    "Project Alpha PostgreSQL port 5439",
                    "--session-id",
                    "s-beta",
                    "--json",
                ],
                cwd=str(proj_b),
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertFalse(json.loads(sug_b.stdout)["grounded"])

            # 4. Run portable MCP stdio server from isolated folder targeting Project A
            sb_cfg = cursor_mcp["mcpServers"]["second-brain"]
            mcp_env = {**env, **sb_cfg["env"]}
            reqs = [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "second_brain_verify",
                        "arguments": {"claim": "Project Alpha uses PostgreSQL 16 on port 5439"},
                    },
                },
            ]
            mcp_proc = subprocess.run(
                [sb_cfg["command"], *sb_cfg["args"]],
                cwd=sb_cfg["cwd"],
                env=mcp_env,
                input="\n".join(json.dumps(r) for r in reqs) + "\n",
                capture_output=True,
                text=True,
                check=True,
            )
            mcp_lines = [json.loads(line) for line in mcp_proc.stdout.strip().splitlines()]
            self.assertEqual(mcp_lines[0]["result"]["serverInfo"]["name"], "second-brain-mcp")
            self.assertEqual(len(mcp_lines[1]["result"]["tools"]), 12)
            ver_payload = json.loads(mcp_lines[2]["result"]["content"][0]["text"])
            self.assertTrue(ver_payload["verified"])

            # 5. Run portable Node auto-recall hook from isolated folder targeting Project A
            node_hook = portable_dir / "hooks" / "second-brain-recall.js"
            node_env = {**env, "SECOND_BRAIN_ROOT": str(proj_a)}
            node_proc = subprocess.run(
                ["node", str(node_hook), "user-prompt"],
                cwd=str(proj_a),
                env=node_env,
                input=json.dumps(
                    {
                        "prompt": "Project Alpha PostgreSQL 16 port 5439 logical replication",
                        "session_id": "node-s1",
                    }
                ),
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("5439", node_proc.stdout)


if __name__ == "__main__":
    unittest.main()
