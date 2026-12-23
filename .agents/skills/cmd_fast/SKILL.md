---
name: cmd_fast
description: "Speed up this app by porting its hottest functions to Rust (fast-anything)"
---

# Command: /fast

Use the `fast-anything` skill (`.cursor/skills/fast-anything/SKILL.md`) to speed up this project by profiling and porting only the hottest pure functions to Rust.

The app runs with: `$ARGUMENTS`

If no command was given, find out how the app is run (`README.md`, `__main__.py`, `pyproject.toml`, `package.json`). Only ask if it's truly unclear.

Report the end-to-end speedup, per-call speedup, and how to disable/undo (`fast-anything disable <id>` or `FAST_ANYTHING_DISABLE=1`) at the end.
