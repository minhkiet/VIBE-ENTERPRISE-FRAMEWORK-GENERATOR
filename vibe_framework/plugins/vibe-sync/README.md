# Vibe Sync Plugin

Universal multi-tool synchronization and environment diagnostics for Vibe Enterprise Framework.

## Supported Tools
- **Google Antigravity / Gemini CLI**: `GEMINI.md`, `.gemini/config.json`, `.gemini/rules/`, `.agents/skills/`, `.agents/agents/`, `.agents/plugins/`
- **OpenAI Codex**: `AGENTS.md`, `.codex/config.toml`, `.codex/rules/`, `.codex/skills/`, `.codex/agents/*.toml`, `.codex/plugins/`
- **Cursor / Windsurf / Claude Code / Cline / Roo / Copilot / Aider**
- **Trae / OpenCode / Continue.dev / Zed AI / Kiro / OpenHands / Augment / Junie**

## Quick Commands
```bash
python -m vibe_framework vibe status
python -m vibe_framework vibe sync --tool antigravity
python -m vibe_framework vibe sync --tool codex
python -m vibe_framework vibe install-plugins --tool all
```
