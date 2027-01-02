# Vibe Enterprise Framework - Changelog

> **Version:** 4.10.0 | **Date:** 2026-11-25

---

## Unreleased — 2027-01-02

### Render Anything Engine (`shinyobjectz/raea` v0.3.3) Integration

Tích hợp bổ sung [shinyobjectz/raea](https://github.com/shinyobjectz/raea) (`v0.3.3`, commit `a2244b32`, `FSL-1.1-ALv2`) vào framework theo mô hình native CLI + stdio MCP + đồng bộ đầy đủ bộ skill gốc:

| Thành phần | Chi tiết | Vị trí |
|------------|----------|--------|
| **Skill & Guides** | Đồng bộ đầy đủ 16 file từ `skills/raea/` (`SKILL.md`, `audio.md`, `mcp.md`, `workflow.md`, `ideate.md`, `research.md`, `report.md`, `identity.md`, ...) theo prefix `ai_raea` (tránh xung đột với `raea skill`) + ghi provenance `external-skill-raea` | `vibe-code-framework/03-skills/ai_raea/`, `.cursor/skills/ai_raea/`, `.agents/skills/ai_raea/`, `.claude/skills/ai_raea/`, `external-skills.json` |
| **Slash Command** | Lệnh `/raea` (`cmd_raea`) cho tạo video/quảng cáo/motion graphics/3D/game & audio/foley | `.agents/skills/cmd_raea/SKILL.md`, `.cursor/commands/raea.md` |
| **CLI & MCP Setup** | Tài liệu hướng dẫn, metadata sync, script cài đặt Windows và đăng ký `raea mcp` (`where`, `run`, `look`, `show`) | `tools/raea/README.md`, `SYNC.md`, `setup-raea.ps1`, `tools/mcp_config_generator.py`, `tools/vibe_framework_cli.py`, `mcp/mcp_config.json`, `.cursor/mcp.json`, `.codex/config.toml` |
| **Discovery & GUI** | Đăng ký `SkillRegistry`, `CrossAgentSkillDiscovery`, `CrossAgentSkillRegistry`, `cross_agent.py`, `normalize_skill_names.py` và WPF Installer (`SetupModels.cs`, `Installer.cs`, `ScriptGeneratorService.cs`) | `vibe_framework/`, `vibe-setup-gui-wpf/`, `tests/test_raea_integration.py` |

---

## Unreleased — 2026-11-30

### REA Upstream Sync (v7.0.0)

Cập nhật tích hợp [morluto/rea](https://github.com/morluto/rea) từ bản vendored cũ lên `rea-agents-7.0.0` (skill `63`, commit `fc6867c`). Overlay nguồn từ tag chính thức, giữ lại các file custome của framework (`SYNC.md`, `setup-rea.ps1`, build/cache). Bổ sung capability matrix và ghi chú breaking changes của v7: compact/summary-first result delivery, Evidence `evidence_format: 2`, `subject.identity`, error shape `details.failure_kind`/`retry`, và Node tối thiểu `22.23.4`.

Skill `reverse-engineer-anything` v63 được mirror sang `.cursor`, `.agents`, `tools/rea` và `vibe-code-framework`; test tích hợp được cập nhật để khóa metadata `7.0.0`/`63`.

---

## v4.10.0 — 2026-11-25

### Prompting UI MCP Integration (`huybndc/prompting-ui-mcp` v0.2.0)

Tích hợp bổ sung [huybndc/prompting-ui-mcp](https://github.com/huybndc/prompting-ui-mcp) (`v0.2.0`, commit `d6d37038`, Apache-2.0) vào framework:

| Thành phần | Chi tiết | Vị trí |
|------------|----------|--------|
| **Vendor Core** | Catalog (37 layouts, 161 specimens, 29 App Kits, 15 templates/gu, 12 resources) + Studio standalone + CLI gate | `tools/prompting-ui-mcp/`, `SYNC.md`, `setup-prompting-ui.ps1` |
| **MCP Servers** | `prompting-catalog` (4 tools) và `prompting-studio` (11 tools) qua stdio | `mcp/mcp_config.json`, `tools/mcp-config-template.json`, `tools/mcp_config_generator.py`, `.cursor/mcp.json`, `.codex/config.toml` |
| **Skill & Discovery** | Bridge skill `ui_prompting-ui`, command `cmd_prompting-ui`, đăng ký `SkillRegistry` + `CrossAgentSkillDiscovery` + `cross_agent.py` | `vibe-code-framework/03-skills/ui_prompting-ui/`, `.cursor/skills/`, `.agents/skills/`, `.claude/skills/` |
| **Setup GUI & ZIP** | Đăng ký trong `DefaultMcpServers`, `Installer.cs` (bỏ qua an toàn khi thiếu entrypoint), `ScriptGeneratorService.cs`, stage vào `build-zip.ps1` | `vibe-setup-gui-wpf/` |

---

### Setup GUI & Packaging Refresh

Bump installer, packager, localization, and MCP template to 4.10.0. The ZIP metadata now reports the real archive file count after MCP scripts and the `vibe_framework` package are staged, so the published build descriptor always matches the delivered artifact.

### Framework Content Sync

Adds `enterprise-ai-chatbot-integration`, `web-ai-reasoning-integration`, and `project-audit-optimizer` skills across `.agents`, `.cursor`, `.claude`, and `vibe-code-framework`, with registry/SKILL-INDEX updates. MCP template keeps `codegraph` wired to the local framework server for multi-vibe tools.

---

## Unreleased — 2026-11-24

### GPT-AI Integration Skills (additive import)

Bổ sung hai skill từ `web-ai-assistant-full-kit`: `enterprise-ai-chatbot-integration` cho chatbot CRM/HRM/Sales/Support và `web-ai-reasoning-integration` cho suy luận AI có tra cứu Internet, phân tích tệp đính kèm. Nội dung được mirrors sang `.cursor/skills`, `.agents/skills`, `.claude/skills`, đăng ký trong skill registry/SKILL-INDEX và ghi provenance dạng `SOT-EXTERNAL`/`PENDING_REVIEW`. Không ghi đè skill có sẵn; dữ liệu nhạy cảm vẫn phải được ẩn danh trước khi gọi API công cộng.

### gflow-cli MCP Integration

Tích hợp tùy chọn [ffroliva/gflow-cli](https://github.com/ffroliva/gflow-cli) như một MCP server chuẩn stdio, dùng trực tiếp từ Cursor, Windsurf, Claude Code, Codex và Antigravity. Không vendor source của upstream; framework-native pipeline vẫn là `tools/google_flow_cli.py`.

| Thành phần | Chi tiết |
|------------|----------|
| Full MCP | `gflow mcp run` — 27 tools, gồm `gflow_generate_image`, `gflow_generate_video` |
| Read-only MCP | `gflow mcp run --no-spend` — 25 tools, không hiển thị tool tiêu credits |
| Generator | `python tools/mcp_config_generator.py --add gflow` / `--add gflow-readonly` |
| Setup GUI | Catalog + script cài đặt tùy chọn trong `vibe-setup-gui-wpf` |
| Docs/Skill | `README.md` và `image-workflow` skill cho cả `.agents` và `.cursor` |

`gflow auth login --browser chrome` vẫn là bước một lần do người dùng thực hiện; framework không lưu credential cũng không tự tiêu credits.

Sửa lỗi đăng ký: `--target codex` giờ ghi vào `.codex/config.toml` thay vì `.codex/mcp.json` (Codex bỏ qua mcp.json). Repo cũng đã đăng ký sẵn `gflow-cli` trong `.codex/config.toml` và `.cursor/mcp.json`.

---

## 🎉 New Features v4.5.0

### REA (Reverse Engineer Anything) Integration

Tích hợp **REA v6.4.0** ([morluto/rea](https://github.com/morluto/rea)) — công cụ phân tích kỹ thuật đảo ngược hợp nhất thông qua CLI & MCP Server:

| Thành phần | Chi tiết | Vị trí |
|------------|----------|--------|
| **Core Tool** | REA v6.4.0 vendor drop (compiled dist + bridges + scripts) | `tools/rea/` |
| **MCP Server** | Stdio MCP Server cho Cursor, Claude, Codex, Windsurf | `.cursor/mcp.json`, `mcp/mcp_config.json` |
| **Skills** | `reverse-engineer-anything` (với 6 reference guides) | `.cursor/skills/sec_reverse-engineer-anything/`, `.agents/skills/` |
| **Commands** | `/rea`, `/reverse` | `.cursor/commands/rea.md`, `.cursor/commands/reverse.md` |
| **Engines** | Native (Ghidra, Hopper, IDA), Electron/JS ASAR, .NET, APK, WASM, EVM, Go, CDP | `tools/rea/` |

---

## 🎉 New Features v4.4.0

### ECC (Enhanced Code Copilot) Integration

Tích hợp **ECC v2.2.2** - Enhanced Code Copilot với 68 agents, 292 skills, 94 commands:

| Component | Count | Description |
|-----------|-------|-------------|
| **Agents** | 68 | Planning, review, security, architecture specialists |
| **Skills** | 292 | TDD, research, security, docs, frontend, data, ML, ops |
| **Commands** | 94 | Slash command shims for all workflows |
| **Hooks** | Runtime | Session summaries, continuous learning, context controls |
| **AgentShield** | Built-in | Security scanning for prompts, hooks, MCP config |

#### Supported Harnesses

| Harness | Profile | Hooks | Plugin |
|---------|---------|-------|--------|
| Claude Code | minimal/core/full | ✅ | ✅ ecc@ecc |
| Codex | minimal/core | ✅ | ✅ Native |
| Cursor | minimal | ❌ | ❌ |
| Gemini CLI | minimal | ❌ | ❌ |
| Zed | minimal | ❌ | ❌ |
| Kimi Code | minimal | ❌ | ❌ |
| GitHub Copilot | minimal | ❌ | ❌ |
| + 7 others | minimal | ❌ | ❌ |

#### Installation

```bash
# Claude Code / Codex (recommended)
npx ecc-universal@2.2.2 install --profile core --target claude

# Guided multi-harness setup
npx ecc-universal@2.2.2 install --guided

# Cursor (project-local)
./install.sh --profile minimal --target cursor
```

#### New Module

```python
from vibe_framework import (
    ECCIntegration,
    HarnessType,
    InstallProfile
)

ecc = ECCIntegration()
status = ecc.get_status()
print(f"ECC v{status.version} installed: {status.installed}")
```

---

## 📦 Previous Release v4.3.0

> **Date:** 2026-07-22

### MCP server sync, glassmorphic UI, toast notifications

### 1. API Integration Skills

Tích hợp đầy đủ các API phổ biến tại Việt Nam và quốc tế:

| Platform | Skill | Description |
|----------|-------|-------------|
| **Zalo** | `source-command-zalo-command` | Zalo OA API - messaging, profile, menu, Mini App với ZaUI |
| **Telegram** | `source-command-telegram-command` | Telegram Bot API - messages, media, groups, inline queries |
| **Facebook** | `source-command-facebook-command` | Facebook Graph API - Page posts, Messenger, insights |
| **Google** | `source-command-google-command` | Google APIs - Sheets, Gmail, Calendar, Drive, Maps |
| **Shopee** | `source-command-shopee-command` | Shopee Open Platform - products, orders, logistics |

### 2. MCP Servers Mới

Thêm 2 MCP server mới:

| Server | Type | Tools | Description |
|--------|------|-------|-------------|
| **vercel** | URL-based | 5 | Vercel deployment integration & monitoring |
| **browser** | npx | 15 | Browser automation via CDP - navigate, snapshot, click, type, screenshot |

### 3. Standalone CLI Tool

`vibe_framework_cli.py` - CLI tool độc lập có thể chạy bất cứ đâu:

```bash
python tools/vibe_framework_cli.py status
python tools/vibe_framework_cli.py skills list
python tools/vibe_framework_cli.py mcp status
python tools/vibe_framework_cli.py api list
```

### 4. Enhanced Stats

Cập nhật số liệu framework:

| Metric | Before | After |
|--------|--------|-------|
| Skills | 22 | **27** |
| MCP Servers | 4 (TDAM layers) | **5** |
| Total Commands | 37 | **42** |

---

## 📦 Installation

### Quick Install

```powershell
# PowerShell (Windows)
irm https://raw.githubusercontent.com/minhkiet/CURSOR-ENTERPRISE-FRAMEWORK-GENERATOR/main/install.ps1 | iex
```

### Manual Install

1. Clone repository
2. Copy `.cursor/` to `~/.cursor/`
3. Configure MCP servers

### MCP Configuration

```json
{
  "mcpServers": {
    "vibe-framework": {
      "command": "python",
      "args": ["-m", "cursor_framework_mcp.server"],
      "cwd": "${CURSOR_PROJECT}/tools/cursor-framework-mcp"
    },
    "cursor-autopilot": {
      "command": "python",
      "args": ["-m", "cursor_autopilot_mcp.server"],
      "cwd": "${CURSOR_PROJECT}/tools/cursor-autopilot-mcp"
    },
    "cursor-memory": {
      "command": "python",
      "args": ["-m", "cursor_memory_mcp.server"],
      "cwd": "${CURSOR_PROJECT}/tools/cursor-memory-mcp"
    },
    "vercel": {
      "url": "https://mcp.vercel.com"
    },
    "browser": {
      "command": "npx",
      "args": ["-y", "@browsermcp/mcp"]
    }
  }
}
```

---

## 🚀 Quick Start

### Zalo Integration

```python
from tools.api_integrations.zalo_integration import ZaloClient

client = ZaloClient(access_token="YOUR_TOKEN")
client.send_message("user_id", "Xin chào! 👋")
```

### Telegram Bot

```python
from tools.api_integrations.telegram_integration import TelegramBot

bot = TelegramBot(bot_token="BOT_TOKEN")
bot.send_message(chat_id=123456789, text="Hello from bot!")
```

### Google Sheets

```python
from tools.api_integrations.google_integration import GoogleSheetsClient

sheets = GoogleSheetsClient(credentials_path="credentials.json")
sheets.update_values(
    spreadsheet_id="YOUR_ID",
    range="Sheet1!A1",
    values=[["Name", "Value"], ["Item 1", 100]]
)
```

### Shopee Orders

```python
from tools.api_integrations.shopee_integration import ShopeeClient

client = ShopeeClient(
    partner_id=123456,
    partner_key="PARTNER_KEY",
    shop_id=789012
)
orders = client.get_orders(create_time_from=1704067200, create_time_to=1706745600)
```

---

## 📚 Documentation

### Skills

- [Zalo Integration](./.agents/skills/source-command-zalo-command/SKILL.md)
- [Telegram Integration](./.agents/skills/source-command-telegram-command/SKILL.md)
- [Facebook Integration](./.agents/skills/source-command-facebook-command/SKILL.md)
- [Google Integration](./.agents/skills/source-command-google-command/SKILL.md)
- [Shopee Integration](./.agents/skills/source-command-shopee-command/SKILL.md)

### MCP Servers

- [Browser MCP](./.cursor/knowledge/browser-mcp.md)

### Skill Index

- [Full Skill Index](./.cursor/SKILL-INDEX.md)

---

## 🔧 Development

### Running CLI

```bash
# Status
python tools/vibe_framework_cli.py status

# Skills
python tools/vibe_framework_cli.py skills list

# MCP
python tools/vibe_framework_cli.py mcp status

# API Integrations
python tools/vibe_framework_cli.py api list
```

### Browser MCP Setup

```bash
# Install Chrome extension
# 1. Open chrome://extensions
# 2. Enable Developer Mode
# 3. Load unpacked from tools/browser-mcp/extension

# Or use npx
npx -y @browsermcp/mcp
```

---

## 📊 Framework Statistics

| Component | Count |
|-----------|-------|
| Total Files | 720 |
| Rules | 39 |
| Skills | 27 |
| Knowledge Files | 329 |
| Agents | 18 |
| MCP Servers | 5 |
| Slash Commands | 42 |

---

## 🤝 Contributing

1. Fork repository
2. Create feature branch
3. Add skills/API integrations
4. Update documentation
5. Submit PR

---

## 📄 License

MIT License - xem LICENSE file

---

## 🔗 Links

- [GitHub Repository](https://github.com/minhkiet/CURSOR-ENTERPRISE-FRAMEWORK-GENERATOR)
- [Documentation](./.cursor/SKILL-INDEX.md)
- [Skills](./.agents/skills/)
- [Rules](./.cursor/rules/)
- [Agents](./.codex/agents/)
