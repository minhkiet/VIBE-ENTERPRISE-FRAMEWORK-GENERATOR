# Prompting UI MCP — Upstream Sync

This folder tracks the upstream integration of [huybndc/prompting-ui-mcp](https://github.com/huybndc/prompting-ui-mcp) (`v0.2.0`, commit `d6d37038cd869a8a71f4478029bef369faecb7fb`, Apache-2.0 License).

It provides two local stdio Model Context Protocol (MCP) servers and a standalone CLI quality gate for UI design, pattern retrieval, multi-device visual capture, and automated mobile/layout/density inspection:

1. **`prompting-catalog`** (`mcp/catalog.mjs`) — Offline-capable pattern catalog with 37 layouts, 161 React specimens (`codePath` + `promptSnippet`), 29 App Kits, 15 templates/gu taste contracts, and 12 UI resources (English & Vietnamese search).
2. **`prompting-studio`** (`mcp/studio.mjs`) — Visual capture and review studio for 3 device sizes (`iphone` 402×874, `ipad` 810×1080, `desktop` 1280×720), viewport density metrics, Playwright multi-step flow execution, coverage tracking, and Impeccable + mobile checks (`studio_check`). Runs standalone in-process on Node.js >= 22.15 (Node 24 recommended), or connects to `PROMPTING_URL` when the optional Next.js `/studio` viewer is running.
3. **CLI Gate** (`mcp/studio-gate.mjs`) — Exit-coded (`0` clean / `1` blocking findings or HTTP 4xx/5xx / `2` invalid input/runtime) acceptance check for CI or agent hooks.

---

## Bridge Skills & Commands in Vibe Enterprise Framework

- `vibe-code-framework/03-skills/ui_prompting-ui/SKILL.md`
- `.cursor/skills/ui_prompting-ui/SKILL.md`
- `.agents/skills/ui_prompting-ui/SKILL.md`
- `.claude/skills/ui_prompting-ui/SKILL.md`
- `.agents/skills/cmd_prompting-ui/SKILL.md`

---

## MCP Tools Inventory

### `prompting-catalog` (4 tools)
- `ui_search` — Search layouts, specimens, App Kits, templates (`gu`), and UI resources (supports `explore: true` to surface underused patterns)
- `ui_recommend` — Experimental 2 familiar + 2 fresh pattern recommender scored from 30-day usage/approval logs
- `ui_get` — Fetch density budgets, collapse rules, specimen specs/`codePath`/`promptSnippet`, or 5-line taste contracts (`gu`)
- `ui_kit` — Retrieve full App Kit screen/block definitions and 4-layer brief

### `prompting-studio` (11 tools)
- `studio_list_apps` — List apps in the `/studio` library with screen counts
- `studio_list_screens` — List saved screen captures (newest version or all versions)
- `studio_capture` — Capture localhost URLs across `iphone`, `ipad`, and `desktop` with Playwright steps & viewport density
- `studio_delete` — Delete saved draft or broken screens
- `studio_coverage` — Cross-check flow definitions (`docs/flows/<app>.md`) against captured screens
- `studio_run_flow` — Run multi-branch flows via Playwright and save screenshots
- `studio_upload` — Upload an existing PNG screenshot into `/studio`
- `studio_review` — Attach or update an agent self-review note and 1–5 score
- `studio_get_screen` — Return a saved screen PNG (with optional `scale` downscaling)
- `studio_review_queue` — Read-only UI Lab mockup approval queue and change requests
- `studio_check` — Run Impeccable + mobile checks (44×44 tap targets, >=16px input font, horizontal overflow, overlap, console errors) + viewport density ranking top 3 fixes

---

## Quick Setup & Verification

```powershell
# Lightweight setup (Catalog MCP only: installs @modelcontextprotocol/sdk + zod in mcp/)
.\tools\prompting-ui-mcp\setup-prompting-ui.ps1

# Full setup (Catalog + Studio + Chromium headless shell)
.\tools\prompting-ui-mcp\setup-prompting-ui.ps1 -Full
```

### Register MCP Servers

```bash
python tools/mcp_config_generator.py --add prompting-ui
# Or individually:
python tools/mcp_config_generator.py --add prompting-catalog
python tools/mcp_config_generator.py --add prompting-studio
```

### CLI Gate Example

```bash
node tools/prompting-ui-mcp/mcp/studio-gate.mjs --url http://127.0.0.1:5173/dashboard --fail-on error
```

---

## Upstream Provenance

- **Repository:** `https://github.com/huybndc/prompting-ui-mcp`
- **Pinned Commit:** `d6d37038cd869a8a71f4478029bef369faecb7fb`
- **Version:** `0.2.0`
- **Author:** Quang Huy Dao (Chung-Ang University)
- **License:** Apache-2.0 (`LICENSE`, `NOTICE`, `THIRD_PARTY_NOTICES.md` preserved verbatim)
