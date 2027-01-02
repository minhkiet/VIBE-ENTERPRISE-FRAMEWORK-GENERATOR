---
name: cmd_raea
description: Render Anything Engine (raea) — Create GPU-rendered videos, ads, motion graphics, 3D films, audio/foley, and games in TypeScript (Solid + Three.js) via CLI or MCP.
---

# Command: /raea

Use the `ai_raea` skill (`.cursor/skills/ai_raea/SKILL.md` and companion guides `audio.md`, `mcp.md`, `workflow.md`) to build, inspect, and render videos, ads, motion graphics, 3D films, sound/foley, or playable games with [Render Anything Engine (`raea`)](https://github.com/shinyobjectz/raea).

## Trigger Keywords

- `/raea`, `raea`, `render anything`, `render-anything`
- `raea render`, `raea serve`, `raea check`, `raea audio`, `raea foley`, `raea sample`, `raea cues`, `raea page`, `raea play`, `raea mcp`
- Tạo video/quảng cáo/motion graphics/3D/game bằng code (Solid + Three.js + GPU)

## Workflow

1. **Check Runtime / Workspace**:
   - Via MCP (`raea mcp`): call `where` to list available spaces/projects, then `run(folder, ["brief"])`.
   - Via CLI: verify `raea` is installed (`raea help`); if missing on Windows run `.\tools\raea\setup-raea.ps1` (or `irm https://raea.io/install.ps1 | iex`), on macOS/Linux run `curl -fsSL https://raea.io/install | sh`.
2. **Author Brief & Scene (`scene.tsx`)**:
   - Start from working templates (`raea help scene | 3d | water | game | cut | score | sound`).
   - Use factors (`useFactors()`, `useFactor("offer")`, `sizes: ["1080x1920", "1080x1080"]`) so one scene renders every campaign variant with automatic piece caching.
   - Add music/sound with `raea/audio` (`scoreMusic`, `sampleBank`), `raea foley`, `raea sample`, and `raea cues`.
3. **Visual Self-Inspection (`look` / `--at`)**:
   - Inspect key frames before full render: `raea render scene.tsx look.png --at 0:01,0:03,0:05` (or MCP `look`).
   - Validate scene and ray-tracing compatibility: `raea check scene.tsx --json`.
4. **Render & Hand Off (`show`)**:
   - Render final output: `raea render scene.tsx out.mp4` (or `--all` for all variants).
   - Surface results for human review via MCP `show` or `raea serve` — never auto-approve, share, post, or delete on the user's behalf.
