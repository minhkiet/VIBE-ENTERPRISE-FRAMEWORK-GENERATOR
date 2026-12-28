"""Adapt the shared planning hook to Codex and Cursor's JSON protocols."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


EVENTS = {
    "codex": {
        "SessionStart": "userprompt",
        "UserPromptSubmit": "userprompt",
        "PreToolUse": "pretool",
        "PostToolUse": "posttool",
        "PreCompact": "precompact",
        "Stop": "stop",
    },
    "cursor": {
        "sessionStart": "userprompt",
        "postToolUse": "posttool",
        "stop": "stop",
    },
}


def shell_command(env):
    if os.name != "nt":
        return shutil.which("sh")

    # Use Git for Windows instead of the system WSL launcher.
    git_dir = subprocess.check_output(
        ["git", "--exec-path"], encoding="utf-8", timeout=3
    ).strip()
    shell_dir = Path(git_dir).parents[2] / "usr" / "bin"
    env["PATH"] = str(shell_dir) + os.pathsep + env.get("PATH", "")
    shell = shell_dir / "sh.exe"
    return str(shell) if shell.is_file() else shutil.which("sh.exe")


def hook_response(host, event, action, output, payload):
    if not output:
        return {}
    if action == "stop":
        if not output.startswith("{"):
            return {"systemMessage": output} if host == "codex" else {}
        result = json.loads(output)
        if result.get("decision") != "block" or payload.get("stop_hook_active"):
            return {}
        reason = result["reason"]
        return result if host == "codex" else {"followup_message": reason}
    if action == "precompact":
        return {"systemMessage": output}
    context = output
    if action in {"pretool", "posttool"}:
        context = json.loads(output)["hookSpecificOutput"]["additionalContext"]
    if host == "cursor":
        return {"additional_context": context}
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": context}}


def main(host, event):
    if os.environ.get("PLANNING_DISABLED") == "1":
        return {}
    action = EVENTS[host][event]
    payload = json.loads(sys.stdin.buffer.read() or b"{}")
    if not isinstance(payload, dict):
        return {}
    # The hosts set cwd for hooks. Prefer the explicit Codex cwd or Cursor's
    # single workspace root when supplied in the event.
    roots = payload.get("workspace_roots") or []
    if host == "cursor" and len(roots) > 1 and not payload.get("cwd"):
        return {}
    root = Path(payload.get("cwd") or (roots[0] if roots else Path.cwd())).resolve()
    script = Path(__file__).resolve().with_name("skill-hook.sh")
    workspace = script.parents[3]
    if workspace in root.parents:
        root = workspace
    if host == "cursor":
        payload["session_id"] = payload.get("conversation_id")
        payload["prompt_id"] = payload.get("generation_id")
        if event == "stop" and payload.get("status", "completed") != "completed":
            return {}
    if not any(os.environ.get(key) for key in ("PLAN_ID", "PWF_PLAN_ROOT")):
        if not (root / "task_plan.md").is_file() and not (root / ".planning").is_dir():
            return {}
    env = os.environ.copy()
    env.setdefault("PWF_TRUSTED_PYTHON", sys.executable)
    shell = shell_command(env)
    if not shell:
        return {}
    result = subprocess.run(
        [shell, script.as_posix(), f"--event={action}"],
        input=json.dumps(payload).encode("utf-8"),
        cwd=root,
        env=env,
        capture_output=True,
        timeout=8,
        check=True,
    )
    output = result.stdout.decode("utf-8").strip()
    return hook_response(host, event, action, output, payload)


if __name__ == "__main__":
    try:
        response = main(*sys.argv[1:])
    except (KeyError, OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"[planning-with-files] Hook skipped ({type(error).__name__}).", file=sys.stderr)
        response = {}
    print(json.dumps(response))
