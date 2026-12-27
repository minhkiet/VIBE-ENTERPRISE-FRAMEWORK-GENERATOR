---
name: cmd_reverse-api-engineer
description: "Reverse API Engineer (rae) - Capture real website network traffic and generate typed, runnable API clients across 10 languages"
---

# source-command-reverse-api-engineer

Use this skill when the user invokes `/reverse-api-engineer` or `/rae` to turn a website's private network endpoints into a typed API client.

## Command Template

# Command: /reverse-api-engineer

Reverse engineer a website's private HTTP API into a typed, runnable client using `reverse-api-engineer` (`kalil0321/reverse-api-engineer`).

## Workflow
1. `reverse-api-engineer --version`
2. `reverse-api-engineer list --search "<site>" --json`
3. `reverse-api-engineer agent -p "<goal>" -u "<start_url>" --dry-run`
4. Run capture with `--json-stream` (or `batch` for multiple URLs)
5. Verify output with `reverse-api-engineer run <run_id> --file <client> --json`
6. Iterate on HAR via `reverse-api-engineer engineer <run_id> -p "<prompt>" --json`

## Chi tiết workflow và hướng dẫn
Xem kỹ năng [sec_reverse-api-engineer](../sec_reverse-api-engineer/SKILL.md).
