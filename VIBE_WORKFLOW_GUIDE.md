# Vibe Enterprise Framework — Quy Trình Tổng Hợp & Hướng Dẫn Sử Dụng

> Tài liệu hướng dẫn 1-chạm giúp sử dụng đồng bộ **Plugins**, **Agents**, **Skills** và **Quality Gates** trên **17 Vibe Code Tools**, đặc biệt tối ưu cho **Google Antigravity** và **OpenAI Codex**.

---

## 1. Khởi Động Nhanh (30 Giây)

```bash
# 1. Kiểm tra các vibe tool đang có trong workspace
python -m vibe_framework vibe status

# 2. Xem trước thay đổi đồng bộ (an toàn, không ghi file)
python -m vibe_framework vibe sync --tool all --dry-run

# 3. Đồng bộ cấu hình cho tất cả vibe tools (hoặc chỉ định antigravity / codex)
python -m vibe_framework vibe sync --tool antigravity
python -m vibe_framework vibe sync --tool codex

# 4. Cài đặt toàn bộ plugins tương thích cho từng tool
python -m vibe_framework vibe install-plugins --tool all
```

Trên Windows PowerShell khi đồng bộ sang một project khác:
```powershell
.\vibe-code-framework\08-scripts\sync-adapters.ps1 -Tool All -TargetPath "D:\Path\To\YourProject"
```

---

## 2. Chạy Chuẩn Trên Antigravity & Codex

### Google Antigravity / Gemini CLI (`AG.1 - AG.7`)
- **File hướng dẫn chính:** `GEMINI.md` (tự động nạp khi mở workspace).
- **Cấu hình JSON:** `.gemini/config.json` (chỉ chứa JSON hợp lệ, không ghi Markdown vào đây).
- **Rules / Skills / Agents / Plugins:**
  - Rules: `.gemini/rules/*.md`
  - Skills: `.agents/skills/<skill>/SKILL.md`
  - Agents: `.agents/agents/*.md` (bao gồm `antigravity-coordinator`, `vibe-orchestrator`)
  - Plugins: `.agents/plugins/*` và `.antigravity-plugin/plugin.json`

### OpenAI Codex (`CX.1 - CX.7`)
- **File hướng dẫn chính:** `AGENTS.md` (source of truth cho toàn repo).
- **Cấu hình MCP & Runtime:** `.codex/config.toml`.
- **Rules / Skills / Agents / Plugins:**
  - Rules: `.codex/rules/*.md`
  - Skills: `.codex/skills/*/SKILL.md` (và `.agents/skills/*/SKILL.md`)
  - Agents: `.codex/agents/*.toml` (dùng định dạng TOML với `name`, `description`, `developer_instructions`)
  - Plugins: `.codex/plugins/*` và `.codex-plugin/plugin.json`

---

## 3. Ma Trận 17 Vibe Code Tools Hỗ Trợ

| Tool ID (`--tool`) | Tên công cụ | File cấu hình chính | Thư mục Rules | Thư mục Skills | Gate |
|---|---|---|---|---|---|
| `antigravity` | Google Antigravity / Gemini CLI | `GEMINI.md` | `.gemini/rules` | `.agents/skills` | `AG` |
| `codex` | OpenAI Codex | `AGENTS.md` | `.codex/rules` | `.codex/skills` | `CX` |
| `cursor` | Cursor IDE | `.cursorrules` | `.cursor/rules` | `.cursor/skills` | `K` |
| `claude-code` | Claude Code | `CLAUDE.md` | `.claude/rules` | `.claude/skills` | `C` |
| `windsurf` | Windsurf / Cascade | `.windsurfrules` | `.windsurf/rules` | `.windsurf/skills` | `W` |
| `trae` | Trae (ByteDance) | `.trae/rules/project-rules.md` | `.trae/rules` | `.trae/skills` | `TR` |
| `opencode` | OpenCode | `.opencode/instructions.md` | `.opencode/rules` | `.opencode/skills` | `OC` |
| `continue` | Continue.dev | `.continuerules` | `.continue/rules` | `.continue/skills` | `CN` |
| `zed` | Zed AI | `.rules` | `.zed/rules` | - | `ZD` |
| `kiro` | Kiro / Amazon Q | `.kiro/steering/vibe-enterprise.md` | `.kiro/steering` | `.kiro/skills` | `KR` |
| `openhands` | OpenHands / Devin | `.openhands/instructions.md` | `.openhands/microagents` | `.openhands/skills` | `OH` |
| `augment` | Augment Code | `.augment-guidelines` | `.augment/rules` | `.augment/skills` | `AU` |
| `junie` | JetBrains Junie | `.junie/guidelines.md` | `.junie/rules` | `.junie/skills` | `JN` |
| `cline` | Cline | `.clinerules` | `.cline/rules` | `.cline/skills` | `CL` |
| `roo` | Roo Code | `.roorules` | `.roo/rules` | `.roo/skills` | `R` |
| `copilot` | GitHub Copilot | `.github/copilot-instructions.md` | `.github/rules` | - | `CP` |
| `aider` | Aider | `.aider.conventions.md` | - | - | `AI` |

---

## 4. Hệ Thống Plugins (13 Plugins)

### Nhóm Universal Plugins (Cài được cho Antigravity, Codex, Claude Code và mọi tool)
1. `vibe-sync` — Đồng bộ đa công cụ và kiểm tra cấu hình (`vibe status`, `vibe sync`).
2. `agent-orchestrator` — Điều phối quy trình `/spec -> /plan -> /build -> /test -> /review -> /ship`.
3. `enterprise-spec-kit` — Quy trình Spec-Driven Development 7 bước.
4. `performance-guard` — Kiểm soát Core Web Vitals, token budget và truy vấn DB.
5. `quality-engineering` — Bắt buộc TDD (Red-Green-Refactor) và độ phủ test.
6. `security-compliance` — Chống lộ secret, kiểm tra OWASP Top 10 và chữ ký webhook.

### Nhóm VS Code / IDE Extension Plugins (Cursor, Windsurf, Cline, Roo, Trae, Continue, Kiro, Augment)
7. `quick-actions` — Phím tắt lệnh CLI (`warm`, `stats`, `scan`, `index`, `graph`).
8. `status-line` — Thanh trạng thái cache, rules, skills và token.
9. `automation` — Tự động index khi lưu file, git hooks, TDD gate.
10. `context-monitor` — Phân tích token budget và session memory.
11. `spec-kit` — Trợ lý tạo `spec.md`, `plan.md`, `tasks.md`.
12. `hackingtool` — Bộ công cụ pentest / OSINT (183+ tools).
13. `superpowers` — Tích hợp 15 kỹ năng Superpowers v7.0.2.

---

## 5. Quy Trình Làm Việc Chuẩn (End-to-End Lifecycle)

```
/spec (Định nghĩa) ──▶ /plan (Chia task) ──▶ /build (TDD Code) ──▶ /test (Chạy test) ──▶ /review (Audit) ──▶ /ship (Deliver)
```

1. **Pre-Flight (`/spec` & `/plan`):**
   - Dùng agent `planner` hoặc `vibe-orchestrator` để chốt scope và viết task list nhỏ (2-5 phút/task).
2. **Implementation (`/build`):**
   - Dùng `antigravity-coordinator` (khi chạy trên Antigravity) hoặc `codex-runner` (khi chạy trên Codex).
   - Viết test fail trước (RED) -> viết code tối thiểu để pass (GREEN) -> refactor (REFACTOR).
3. **Verification & Review (`/test` & `/review`):**
   - Giao cho `code-reviewer`, `test-engineer`, `security-auditor` rà soát độc lập.
   - Chạy kiểm chứng thực tế:
     ```bash
     python -m unittest discover -s vibe_framework/tests -v
     ```
4. **Ship (`/ship`):**
   - Chỉ báo hoàn thành khi toàn bộ test pass và đã đọc lại diff thực tế.
