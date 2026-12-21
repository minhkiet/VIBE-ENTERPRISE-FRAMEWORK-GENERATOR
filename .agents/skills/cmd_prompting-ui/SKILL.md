---
name: cmd_prompting-ui
description: Prompting UI MCP — Search UI layouts/specimens/App Kits offline, capture 3 device sizes, and run automated Impeccable + mobile UI checks via prompting-catalog and prompting-studio.
---

# Command: /prompting-ui

Use this skill when the user invokes `/prompting-ui` or asks to search UI patterns, capture multi-device screenshots, or run automated layout/mobile UI quality gates using Prompting UI MCP (`tools/prompting-ui-mcp`).

## Trigger Keywords

- `/prompting-ui`, `prompting-ui`, `prompting-catalog`, `prompting-studio`
- `ui_search`, `ui_get`, `ui_kit`, `studio_capture`, `studio_check`, `studio-gate`
- Chụp 3 thiết bị, kiểm tra mật độ UI, tìm mẫu UI/specimen/App Kit

## Workflow

1. **Search Catalog (`prompting-catalog`)**: Call `ui_search` (`kind: "layout"` or `"gu"` or specimen query) and `ui_get(id)` / `ui_kit(id)` before writing UI code.
2. **Capture 3 Devices (`prompting-studio`)**: Call `studio_capture` on the running localhost URL (`iphone`, `ipad`, `desktop`).
3. **Run Automated Check**: Call `studio_check(url)` or execute:
   ```bash
   node tools/prompting-ui-mcp/mcp/studio-gate.mjs --url http://127.0.0.1:5173 --fail-on error
   ```
4. **Fix Top 3 Issues & Re-Capture**: Address the top 3 prioritized findings, capture again with the same `app`/`name`/`state`, and log a concise `studio_review`.
