# Render Anything Engine (`raea`) Integration

Upstream: [shinyobjectz/raea](https://github.com/shinyobjectz/raea) (v0.3.3, commit `a2244b32`, License: `FSL-1.1-ALv2`)
Website & Docs: [renderanything.ai](https://renderanything.ai) · [renderanything.ai/docs](https://renderanything.ai/docs)

> **Make videos, ads, motion graphics, 3D films, audio/foley, and games in TypeScript (Solid + Three.js), rendered locally on your GPU by your AI agent.**

## Why Native Install (Not Vendored)

`shinyobjectz/raea` distributes platform-native builds (~80 MB including the Slang ray tracer, Intel Open Image Denoise, audio libraries, and Bun/Solid/Three.js runtime) under `FSL-1.1-ALv2` (converts to Apache-2.0 after 2 years; non-competing use allowed). This framework integrates:
- **Canonical Agent Skill (`ai_raea`)**: Full upstream `skills/raea/` bundle (16 guides including `SKILL.md`, `audio.md`, `mcp.md`, `workflow.md`, `ideate.md`, `research.md`, `report.md`, `identity.md`, etc.) synced across `.cursor/skills/`, `.agents/skills/`, `.claude/skills/`, and `vibe-code-framework/03-skills/`.
- **Slash Command (`/raea`)**: `.agents/skills/cmd_raea/SKILL.md` and `.cursor/commands/raea.md`.
- **MCP Server (`raea mcp`)**: Registered in `tools/mcp_config_generator.py` (`--add raea`), `mcp/mcp_config.json`, `.cursor/mcp.json`, `.codex/config.toml`, and `vibe-setup-gui-wpf`.

## Install `raea`

### Windows (PowerShell 10/11)

```powershell
# Quick helper from this repo (installs raea + optionally registers MCP)
.\tools\raea\setup-raea.ps1

# Or official upstream one-liner directly:
irm https://raea.io/install.ps1 | iex
```

### macOS (Apple Silicon) & Linux (x86_64)

```sh
curl -fsSL https://raea.io/install | sh
```

On Linux, install system FFmpeg and audio libraries:

```sh
sudo apt install ffmpeg libasound2t64 libpipewire-0.3-0
```

## Core CLI Commands

```sh
raea help                                           # List all commands
raea help scene | 3d | water | game | cut | score | sound | audio | foley | sample
raea serve                                          # Open local browser workspace
raea render scene.tsx look.png --at 0:01,0:03,0:05  # Inspect multi-moment contact sheet
raea check scene.tsx --json                         # Validate scene & ray-tracing compatibility
raea render scene.tsx out.mp4                       # Hardware-accelerated GPU render
raea render scene.tsx out.mp4 --all                 # Render all factor/size variants with piece caching
raea render scene.tsx traced.png --at 0:00 --in rays=on
raea page scene.tsx site                            # Build interactive web page export
raea play game.tsx                                  # Play interactive game in a window
raea audio score.tsx --out session --stems          # Render Tone.js stems + MIDI
raea foley --note "ceramic cup on wooden counter" --takes 3 --out cups
raea migrate [FOLDER] --json                        # Scan 0.2 React scenes for 0.3 migration
```

## MCP Server (`raea mcp`)

Register `raea` in your AI coding tools via the framework generator:

```sh
python tools/mcp_config_generator.py --add raea
python tools/mcp_config_generator.py --target codex --add raea
python tools/mcp_config_generator.py --target all --add raea
```

Or register directly with Claude Code / Codex CLI:

```sh
claude mcp add raea -- raea mcp
codex mcp add raea -- raea mcp
```

### Exposed MCP Tools (4 tools)

| Tool | Purpose |
|------|---------|
| `where` | List spaces (brands) and projects with their workspace folders |
| `run` | Execute any `raea` subcommand (`brief`, `keep`, `render`, `audio`, `cues`, `foley`, `sample`, `help`, ...) in a project folder |
| `look` | Capture a visual frame of `scene.tsx` or a rendered `out.mp4` at a timestamp (e.g. `0:14.5`) for agent self-inspection |
| `show` | Open a space or project in `raea`'s live browser window for human review |

> **Human-in-the-loop boundary:** Approving, sharing, posting, and deleting videos remain human actions; the agent produces, inspects (`look`/`check`), and surfaces results (`show`).

## License

Upstream `shinyobjectz/raea` is licensed under **FSL-1.1-ALv2** (Functional Source License, Version 1.1, ALv2 Future License). See [shinyobjectz/raea LICENSE](https://github.com/shinyobjectz/raea/blob/main/LICENSE).
