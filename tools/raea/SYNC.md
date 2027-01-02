# RAEA Upstream Sync Metadata

- **Upstream Repository:** [shinyobjectz/raea](https://github.com/shinyobjectz/raea)
- **Upstream Version:** `0.3.3`
- **Pinned Commit:** `a2244b32a5b74e86e64c28160b0e544f65f09539`
- **Synced Date:** `2027-01-02`
- **Upstream License:** `FSL-1.1-ALv2` (Functional Source License 1.1, converts to Apache-2.0 after 2 years)
- **Integration Mode:** Native CLI/MCP integration (binary installed via `https://raea.io/install` or `https://raea.io/install.ps1`) + synced official `skills/raea/` bundle (16 markdown guides).

## Synced Files

All 16 files from `shinyobjectz/raea/skills/raea/` are synced into the 4 canonical framework skill roots under `ai_raea/`:

- `vibe-code-framework/03-skills/ai_raea/`
- `.cursor/skills/ai_raea/`
- `.agents/skills/ai_raea/`
- `.claude/skills/ai_raea/`

Included upstream guides:
`SKILL.md` (frontmatter normalized to `name: ai_raea` + Vibe Framework MCP setup note), `apps.md`, `audio.md`, `cast.md`, `generate.md`, `ideate.md`, `identity.md`, `mcp.md`, `own.md`, `phone.md`, `refused.md`, `report.md`, `research.md`, `undone.md`, `work.md`, `workflow.md`.

## Naming Rationale (`ai_raea`)

1. Matches `tools/normalize_skill_names.py` functional group prefix `ai_` (alongside `ai_video-generation`, `ai_hyperframes`, `ai_remotion-video-creation`, `ai_manim-video`).
2. Avoids colliding with `raea`'s own `raea skill` installer, which manages `.claude/skills/raea/.raea`, `.agents/skills/raea/.raea`, and `.codex/skills/raea/.raea`.

## Refreshing from Upstream

1. Check latest commit & version in `shinyobjectz/raea` (`package.json` and `skills/raea/`).
2. Re-sync `skills/raea/*.md` into all 4 `ai_raea/` roots keeping `name: ai_raea` frontmatter and UTF-8 without BOM.
3. Update `contentSha256` and `version` in `vibe-code-framework/00-governance/records/external-skills.json`.
4. Update `SYNC.md` and run `python -m unittest tests/test_raea_integration.py -v`.
