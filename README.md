# Vibe Enterprise Framework Generator

> A universal framework for AI coding agents & Vibe Coding tools — built around **Memory First**, **Retrieval First**, **Token Optimization**, **Knowledge Reuse**, and **Anti-AI-Slop Aesthetics**.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Latest Release](https://img.shields.io/badge/release-v1.7.0-blue)](https://github.com/minhkiet/VIBE-ENTERPRISE-FRAMEWORK-GENERATOR/releases)
[![Vibe Code](https://img.shields.io/badge/Vibe_Code-Universal_Support-10b981)](vibe-code-framework/)
[![Templates](https://img.shields.io/badge/Templates-22_Production_Ready-f59e0b)](vibe_framework_web/public/templates/)
[![Themes](https://img.shields.io/badge/Themes-6_Aesthetics-6366f1)](#themes--uiux-system)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)

---

## What is it?

**Vibe Enterprise Framework (CEF)** is a production-grade configuration and tooling suite that turns any AI coding agent — **Cursor**, **Windsurf**, **Claude Code**, **GitHub Copilot**, **Roo Code**, **Cline**, **Google Antigravity**, **Trae**, **Devin / OpenHands**, **Aider**, or **Bolt.new / v0** — into a context-aware, token-efficient, memory-backed senior full-stack engineer.

Instead of starting every coding session from zero and falling into generic "AI slop", the framework:

1. **Routes requests** to the right domain knowledge via a fast `ContextRouter`.
2. **Stores architectural decisions and bug history** in a SQLite-backed memory layer (`~/.cursor/memory/decisions.sqlite`).
3. **Reuses 50+ curated skills and 43 strict rules** (`.mdc`), enforcing surgical code edits and YAGNI discipline.
4. **Integrates ECC Universal v2.2.2** (68 agents, 292 skills, 94 commands) and **REA v7.0.0** (Reverse Engineer Anything).
5. **Provides 22 production-grade landing & SaaS templates** with zero dependencies, rich interactive logic, and human-crafted aesthetics.
6. **Supports 6 distinctive design themes** with an instant theme switcher and a secure CMS Dashboard (`admin` / `admin@123`).

---

## What's in the Box

| Components | Count / Details | Location |
|---|--:|---|
| **Rules** (`.mdc`) | 43 rule files | `.cursor/rules/` |
| **Skills** | 50 specialized skills | `.cursor/skills/` & `.agents/skills/` |
| **Templates** | 22 production-ready web apps | `vibe_framework_web/public/templates/` |
| **Vibe Code Tools** | 10+ popular IDEs & CLIs supported | `vibe-code-framework/07-adapters/` |
| **Themes** | 6 custom visual themes | `vibe_framework_web/src/styles/main.css` |
| **Agent Personas** | 18 specialized roles | `.cursor/AGENTS.md` |
| **ECC Integration** | 68 agents, 292 skills, 94 commands | [ECC v2.2.2](https://github.com/affaan-m/ECC) |
| **REA Integration** | Universal reverse engineering & decompilation | [morluto/rea v7.0.0](https://github.com/morluto/rea) |
| **Prompting UI MCP** | Offline UI catalog (37 layouts, 161 specimens, 29 App Kits) + 3-device visual capture & Impeccable/mobile gate | [huybndc/prompting-ui-mcp v0.2.0](https://github.com/huybndc/prompting-ui-mcp) (`tools/prompting-ui-mcp/`) |
| **RAEA Integration** | GPU videos, ads, motion graphics, 3D films, audio/foley & games in Solid + Three.js (`ai_raea` + `/raea` + `raea mcp`) | [shinyobjectz/raea v0.3.3](https://github.com/shinyobjectz/raea) (`tools/raea/`) |
| **gflow-cli MCP** | Optional Google Flow image/video tools (Nano Banana 2.1, Imagen 4, Veo 3.1) | `python tools/mcp_config_generator.py --add gflow` |
| **VBS Security Scanner** | 21 cross-language vulnerability rules + SCA | `.cursor/skills/sec_reverse-engineer-anything/` |
| **Python Library** | 14 modules + 6 utility suites | `vibe_framework/` |
| **Web Dashboard & CMS** | Vue 3 + Vite 6 + TypeScript + CMS Auth Gate | `vibe_framework_web/` |
| **Windows GUI Installer** | `VibeCodeEnterpriseFramework.exe` (~162 MB), `vibe-setup.zip` (~32 MB) | generated in `vibe-setup-gui-wpf\bin\Release\net8.0-windows\win-x64\publish\` by `dotnet publish` |

---

## Multi-Tool Vibe Code Support Matrix

Framework cung cấp giải pháp **One Source — Universal Adapters**. Chỉ cần duy trì một bộ quy tắc và kỹ năng duy nhất, bạn có thể đồng bộ sang tất cả các công cụ Vibe Coding phổ biến nhất hiện nay:

| Vibe Code Tool | Configuration Path | Sync Script / Adapter | Agent Modes & Hotkeys |
|---|---|---|---|
| **Cursor IDE** | `%USERPROFILE%\.cursor\` or `~/.cursor/` | Native drop-in (`setup.bat`) | Composer (`Ctrl+I`), Chat (`Ctrl+L`), Agent Mode |
| **Windsurf (Codeium)** | `.windsurfrules`, `.windsurf/rules/` | `sync-adapters.ps1 -Tool Windsurf` | Cascade Flow (`Ctrl+L`), Supercomplete |
| **Claude Code** | `CLAUDE.md`, `.claude/skills/`, `.claude/rules/` | `npx ecc-universal@2.2.2 install --target claude` | Terminal pair programmer, headless CI/CD, hooks |
| **OpenAI Codex** | `AGENTS.md`, `.codex/skills/`, `.codex/rules/`, `.codex/agents/` | `sync-adapters.ps1 -Tool Codex` | Terminal/IDE agent, workspace rules, skills |
| **GitHub Copilot** | `.github/copilot-instructions.md`, `.github/prompts/` | `sync-adapters.ps1 -Tool Copilot` | Copilot Edits (`Ctrl+Shift+I`), Workspace agent |
| **Roo Code & Cline** | `.roomodes`, `.clinerules`, `.roomodes.json` | Native mode files in `07-adapters/` | Custom autonomous roles (Architect, Reviewer, Coder) |
| **Google Antigravity** | `~/.gemini/antigravity/` & `.agents/skills/` | `sync-adapters.ps1 -Tool Antigravity` | AGY CLI, Agentic workflows, sidecars, tool loops |
| **Trae (ByteDance)** | `.trae/rules/`, `AGENTS.md` | Copy `AGENTS.md` to workspace root | Claude 3.5 Sonnet / GPT-4o builder mode |
| **Devin / OpenHands** | `AGENTS.md`, `.openhands/instructions.md` | Copy `AGENTS.md` to workspace root | Autonomous issue solver, automated PR creator |
| **Aider** | `.aider.conf.yml`, `.cursor/rules/*.mdc` | `aider --read .cursor/rules/coding-standards.mdc` | Terminal Git pair programming, auto git-commits |
| **Bolt.new / v0.dev** | Export templates from `public/templates/` | Copy component spec & zero-skeleton HTML/JS | Instant web sandbox scaffolding |

### Quick Sync All Adapters

```powershell
# Windows PowerShell (sync toàn bộ adapters cho Cursor, Windsurf, Claude Code, Copilot, Codex, Antigravity)
.\vibe-code-framework\08-scripts\sync-adapters.ps1

# Đồng bộ riêng cho một công cụ cụ thể
.\vibe-code-framework\08-scripts\sync-adapters.ps1 -Tool Windsurf
.\vibe-code-framework\08-scripts\sync-adapters.ps1 -Tool Copilot
```

```bash
# macOS / Linux (Bash)
./vibe-code-framework/08-scripts/sync-adapters.sh --tool all
```

---

## Installation Guide (Hướng Dẫn Cài Đặt)

Bạn có thể lựa chọn 1 trong các phương thức cài đặt thuận tiện dưới đây:

### Cách 1: Windows GUI Installer (Khuyến nghị cho người mới)

Nếu release có `VibeCodeEnterpriseFramework-win-Setup.exe`, chạy tệp này để cài ứng dụng Windows x64 cho tài khoản hiện tại. Ứng dụng đã cài sẽ tự kiểm tra GitHub Releases khi mở, tải gói mới ở nền và áp dụng ở lần mở tiếp theo. Sau khi mở ứng dụng, chọn workspace và bấm **Install** để cài framework vào workspace đó.

Để dùng bản portable hoặc một release cũ:

1. Tải 2 file từ [Latest Release](https://github.com/minhkiet/VIBE-ENTERPRISE-FRAMEWORK-GENERATOR/releases):
   - `VibeCodeEnterpriseFramework.exe` (Self-contained, không yêu cầu cài .NET runtime)
   - `vibe-setup.zip` (Bộ payload framework ~32 MB)
2. Đặt cả 2 file vào cùng một thư mục.
3. Chạy `VibeCodeEnterpriseFramework.exe`, chọn đường dẫn đích (mặc định `%USERPROFILE%\.cursor`).
4. Bấm **Install** và đợi 15 giây. Khởi động lại Vibe tool bạn dùng (Cursor, Windsurf, Claude Code, Codex...).

#### Đóng gói bản phát hành Windows

Chạy trên Windows từ checkout sạch. Dùng cùng phiên bản Velopack với `CursorSetupWpf.csproj`.

```powershell
dotnet tool install --global vpk --version 1.2.161
dotnet publish .\vibe-setup-gui-wpf\CursorSetupWpf.csproj -c Release -o .\output\wpf-publish
.\vibe-setup-gui-wpf\pack-windows.ps1 -PublishDirectory .\output\wpf-publish -OutputDirectory .\output\wpf-release
```

Đính kèm `VibeCodeEnterpriseFramework-win-Setup.exe`, `VibeCodeEnterpriseFramework-<version>-full.nupkg` và `releases.win.json` vào cùng một GitHub Release ổn định với tag `v<version>`. Giữ hai tệp `VibeCodeEnterpriseFramework.exe` và `vibe-setup.zip` từ thư mục publish nếu muốn bản portable tiếp tục nhận bản tải thủ công.

### Cách 2: PowerShell One-Liner (Windows Tự Động 100%)

Mở PowerShell và dán lệnh sau để tự động tải và cài đặt bản mới nhất:

```powershell
irm https://raw.githubusercontent.com/minhkiet/VIBE-ENTERPRISE-FRAMEWORK-GENERATOR/main/install.ps1 | iex
```

Để cập nhật phiên bản mới sau này:
```powershell
& {irm https://raw.githubusercontent.com/minhkiet/VIBE-ENTERPRISE-FRAMEWORK-GENERATOR/main/install.ps1} -Update
```

### Cách 3: macOS / Linux qua Python CLI

```bash
git clone https://github.com/minhkiet/VIBE-ENTERPRISE-FRAMEWORK-GENERATOR.git
cd VIBE-ENTERPRISE-FRAMEWORK-GENERATOR

# Xem trước, sau đó đồng bộ cấu hình cho tất cả vibe tool
python -m vibe_framework vibe sync --tool all --dry-run
python -m vibe_framework vibe sync --tool all
```

### Cách 4: Cài đặt cho Claude Code / Codex qua NPX (ECC Universal)

```bash
# Cài đặt profile core cho Claude Code
npx ecc-universal@2.2.2 install --profile core --target claude

# Hoặc cài đặt qua trình hướng dẫn tương tác đa công cụ
npx ecc-universal@2.2.2 install --guided
```

### Cách 5: Clone & Cài Đặt Thủ Công từ Source

```powershell
git clone https://github.com/minhkiet/VIBE-ENTERPRISE-FRAMEWORK-GENERATOR.git
cd "VIBE-ENTERPRISE-FRAMEWORK-GENERATOR"

# Chạy script cài đặt
.\setup.bat                    # Cài đặt vào %USERPROFILE%\.cursor
.\setup.bat --force            # Ghi đè cài đặt cũ
.\setup.bat --gui-picker       # Bật hộp thoại chọn thư mục
```

### Cách 6: Cài đặt Thư Viện Python `vibe_framework`

```bash
cd "CURSOR ENTERPRISE FRAMEWORK GENERATOR"
pip install -e ".[all]"
```

*(Lưu ý: Không dùng `pip install vibe-framework` trên PyPI vì đó là package cũ của bên thứ 3. Luôn cài đặt từ mã nguồn repo này).*

---

## Usage Guide (Hướng Dẫn Sử Dụng)

### 1. Vibe Coding Lifecycle (agent-skills)

Framework vận hành theo chu trình 5 bước nghiêm ngặt:

```
DEFINE          PLAN           BUILD          VERIFY         SHIP
┌──────┐      ┌──────┐      ┌──────┐      ┌──────┐      ┌──────┐
│ Idea │ ───▶ │ Spec │ ───▶ │ Code │ ───▶ │ Test │ ───▶ │  Go  │
│Refine│      │  PRD │      │ Impl │      │Debug │      │ Live │
└──────┘      └──────┘      └──────┘      └──────┘      └──────┘
  /spec          /plan          /build        /test         /ship
```

### Lập kế hoạch bằng tệp Markdown

Gọi `$planning-with-files` trong Codex hoặc chọn skill `planning-with-files` trong trình hỗ trợ `.agents/skills`. Skill lưu kế hoạch, phát hiện và tiến độ vào `task_plan.md`, `findings.md` và `progress.md` để có thể đọc lại khi tiếp tục công việc ở phiên mới.

Chạy từ thư mục gốc của dự án để khởi tạo bộ tệp cho một tác vụ riêng trên PowerShell. Dùng `PLAN_ID` mà script in ra khi tiếp tục tác vụ.

```powershell
& ./.agents/skills/planning-with-files/scripts/init-session.ps1 -PlanDir
```

Workspace dùng bản v3.29.4 theo giấy phép MIT. [Commit upstream](https://github.com/OthmanAdi/planning-with-files/tree/d2ad4277f0adc69f4b69444e53411e989ee4f997)

- **Codex** tự nạp kế hoạch khi bắt đầu phiên và khi nhận prompt, nhắc cập nhật tiến độ quanh thao tác sửa tệp và trước khi nén ngữ cảnh. Mở phiên mới từ workspace đã tin cậy và duyệt hook mới qua `/hooks` hoặc **Settings → Hooks**. [Cấu hình Codex](.codex/hooks.json)
- **Cursor** tự nạp kế hoạch khi bắt đầu phiên Agent và nhắc cập nhật tiến độ sau thao tác sửa tệp. Mở lại workspace để Cursor nạp cấu hình hook. [Cấu hình Cursor](.cursor/hooks.json)

Hook dùng Python 3 và shell POSIX. Trên Windows, cần `uv` và Git for Windows trong `PATH`. Cursor cũng dùng `uv` trên macOS và Linux. Đặt `PLANNING_DISABLED=1` trước khi mở ứng dụng để tắt hook cho phiên đó. Nếu khởi tạo kế hoạch với chế độ `-Gated`, hook kết thúc phiên có thể yêu cầu tiếp tục khi còn công việc.

### 1.1 Image & Video Workflow (gflow-cli)

Framework hỗ trợ hai lớp tạo ảnh/video qua Google Flow:

- `tools/google_flow_cli.py`: tự sinh prompt, model mặc định `Nano Banana 2.1`,
  tự nhận tỉ lệ theo prompt, tạo project, tải asset về
  `public/assets/generated/google-flow/<project>/` và ghi manifest.
- `gflow-cli` MCP: điều khiển Flow trực tiếp từ vibe tool với
  `gflow_generate_image`, `gflow_generate_video`, `gflow_download_media`,
  `gflow_list_models`, `gflow_auth_status`.

```bash
# Cài đặt một lần
uv tool install gflow-cli
uv tool run --from gflow-cli playwright install chromium
gflow auth login --browser chrome

# Đăng ký MCP cho Cursor/Windsurf/Claude/Codex/Antigravity...
python tools/mcp_config_generator.py --add gflow
# Hoặc chỉ đọc, không hiển thị tool tiêu credits:
python tools/mcp_config_generator.py --add gflow-readonly

# Codex chỉ đọc config.toml, không đọc mcp.json:
python tools/mcp_config_generator.py --target codex --add gflow
```

Sau khi đăng ký, restart vibe tool để MCP server xuất hiện. Generate tools cần `gflow auth login`; chế độ read-only dùng `--target codex --add gflow-readonly`.

### 1.2 UI Pattern Catalog & Visual Studio (`prompting-ui-mcp`)

Framework tích hợp [huybndc/prompting-ui-mcp](https://github.com/huybndc/prompting-ui-mcp) (`v0.2.0`, Apache-2.0) tại `tools/prompting-ui-mcp/` với hai stdio MCP server và một CLI gate:

- `prompting-catalog` (`tools/prompting-ui-mcp/mcp/catalog.mjs`): tra cứu offline 37 layouts, 161 React specimens, 29 App Kits, 15 templates/gu và 12 UI resources bằng tiếng Việt hoặc tiếng Anh (`ui_search`, `ui_recommend`, `ui_get`, `ui_kit`).
- `prompting-studio` (`tools/prompting-ui-mcp/mcp/studio.mjs`): chụp màn hình 3 thiết bị (`iphone`, `ipad`, `desktop`), đo mật độ viewport, chạy luồng Playwright và quét kỹ thuật bằng Impeccable + mobile checks (`studio_capture`, `studio_check`, `studio_review`, `studio_coverage`, `studio_run_flow`, `studio_review_queue`). Chạy standalone không cần Next.js dev server trên Node.js >= 22.15 (khuyến nghị Node 24).
- CLI Gate: `node tools/prompting-ui-mcp/mcp/studio-gate.mjs --url http://127.0.0.1:5173/dashboard --fail-on error`.

```powershell
# Cài nhanh phụ thuộc nhẹ cho prompting-catalog (offline)
.\tools\prompting-ui-mcp\setup-prompting-ui.ps1

# Hoặc cài đầy đủ cho cả prompting-studio + Chromium headless shell
.\tools\prompting-ui-mcp\setup-prompting-ui.ps1 -Full

# Đăng ký cả hai MCP server qua generator
python tools/mcp_config_generator.py --add prompting-ui
python tools/mcp_config_generator.py --target codex --add prompting-ui
```

### 1.3 Render Anything Engine (`raea`)

Framework tích hợp [shinyobjectz/raea](https://github.com/shinyobjectz/raea) (`v0.3.3`, `FSL-1.1-ALv2`) — công cụ dựng video, quảng cáo, motion graphics, phim 3D (kèm Slang ray tracing & Intel OIDN denoiser), âm thanh/foley (Tone.js) và game bằng TypeScript (`Solid` + `Three.js`) chạy trực tiếp trên GPU cục bộ:

- **Skill `ai_raea` (16 tài liệu hướng dẫn đầy đủ)** đồng bộ trên cả 4 root (`.cursor/skills/ai_raea/`, `.agents/skills/ai_raea/`, `.claude/skills/ai_raea/`, `vibe-code-framework/03-skills/ai_raea/`) và lệnh `/raea` (`cmd_raea`).
- **MCP Server `raea mcp`** hỗ trợ 4 tool qua stdio: `where`, `run`, `look`, `show` (công tác duyệt/chia sẻ/đăng bài vẫn do người dùng quyết định).
- **Cài đặt binary gốc & đăng ký MCP**:

```powershell
# Windows (PowerShell): cài raea qua script hỗ trợ hoặc one-liner chính thức
.\tools\raea\setup-raea.ps1 -RegisterMcp -Target all

# Hoặc cài trực tiếp:
irm https://raea.io/install.ps1 | iex

# Đăng ký MCP server qua generator:
python tools/mcp_config_generator.py --add raea
python tools/mcp_config_generator.py --target codex --add raea
```

Xem chi tiết tại [tools/raea/README.md](tools/raea/README.md) và [tools/raea/SYNC.md](tools/raea/SYNC.md).

### 2. Danh Sách Slash Commands Thông Dụng Trong IDE

Khi mở Composer (`Ctrl+I`) hoặc Chat (`Ctrl+L`) trong Cursor / Windsurf / Claude Code, bạn chỉ cần gõ `/` để kích hoạt:

| Slash Command | Persona / Action | Công Dụng Chi Tiết |
|---|---|---|
| `/spec` | Product Architect | Biến ý tưởng 1 dòng thành bản PRD đầy đủ, có tiêu chí nghiệm thu |
| `/plan` | Task Decomposer | Chia nhỏ bài toán thành các subtask độc lập, có checklist kiểm định |
| `/build` | Senior Developer | Sinh mã nguồn hoàn chỉnh, áp dụng `frontend-taste` và `full-output` |
| `/test` | Test Engineer | Viết unit test, integration test, kiểm tra biên độ lỗi và race condition |
| `/review` | Code Reviewer | Đánh giá 5 trục: Tính đúng đắn, Thiết kế, Bảo mật, Hiệu năng, Tiếp cận |
| `/security` | Security Auditor | Kiểm tra lỗ hổng OWASP, rò rỉ secret, CORS, CSRF |
| `/vbs-scan` | VBS Security Scanner | Quét 21 rule bảo mật chuyên sâu với AST taint analysis & SCA CVE |
| `/rea` | Reverse Engineer | Dịch ngược tệp nhị phân PE/ELF/.NET/APK/WASM thành code sạch |
| `/fullstack` | Fullstack Engineer | Xây dựng API ASP.NET Core / NestJS + React / Vue 3 đồng bộ contract |
| `/cms` | CMS Navigator | Quản trị, xem trước và chỉnh sửa 22 template trên CMS Dashboard |

---

## 22 Production-Ready Templates Catalog

Toàn bộ **22 templates** nằm tại thư mục [`vibe_framework_web/public/templates/`](file:///d:/PROJECTS/CURSORS/CURSOR%20ENTERPRISE%20FRAMEWORK%20GENERATOR/vibe_framework_web/public/templates/). Tất cả đều là **zero-dependency static code** (HTML5 + CSS3 + Vanilla JS), mở lên là chạy ngay trong trình duyệt hoặc iframe, không phụ thuộc server nặng nề:

| STT | Slug / Thư mục | Tên Mẫu Template | Ngành Nghề | Tính Năng Nổi Bật Thực Tế | Phong Cách Giao Diện |
|---|---|---|---|---|---|
| **1** | `auto-showroom` | **AutoPrime Motors** | Showroom Ô Tô Đa Hãng | • Lọc kho xe đa hãng (Porsche, Mercedes, BMW, Audi, Lexus, VinFast)<br>• **Công cụ tính giá lăn bánh** tự động áp thuế trước bạ địa phương (10-12%)<br>• **Bảng dự toán trả góp ngân hàng** (20%-80%, lãi suất giảm dần)<br>• Form đặt lịch lái thử tận nhà & cam kết kiểm định 176 hạng mục | Dark Slate Luxury Automotive (`#090d16` & Royal Amber Gold) |
| **2** | `viet-restaurant` | **Vị Xưa Quán** | Ẩm Thực Truyền Thống Việt | • Câu chuyện 38 năm gìn giữ hạt ngọc làng quê trên niêu đất Bát Tràng<br>• Menu 8 món biểu tượng 3 miền (Bắc - Trung - Nam)<br>• **Hệ thống E-Voucher 1 chạm sao chép** (`GIAM15`, `SUMVAY25`)<br>• Hướng dẫn 4 chi nhánh & Form đặt bàn online (phòng VIP, tiệc gia đình) | Heritage Warm Wood & Terracotta (`#180e0a` & Gold) |
| **3** | `insurance` | **Aegis Bảo An** | Bảo Hiểm Toàn Diện 4.0 | • Bộ công cụ **tính phí bảo hiểm tức thì trong 30s**<br>• Quy trình bồi thường trực tuyến e-Claim giải ngân trong 24h<br>• Bản đồ liên kết bảo lãnh viện phí **680+ bệnh viện** toàn quốc<br>• Hướng dẫn 4 bước mua bảo hiểm & đánh giá khách hàng | High-Trust Royal Navy Blue (`#041224` & Radiant Cyan) |
| **4** | `crm` | **SaaS CRM Platform** | CRM Doanh Nghiệp | Quản lý khách hàng tiềm năng, đường ống bán hàng Kanban, phân quyền vai trò | Dark Zinc & Emerald Minimalist |
| **5** | `sale` | **Flash Sale & Black Friday** | Thương Mại Điện Tử | Đồng hồ đếm ngược Flash Deal, thông báo đơn mua theo thời gian thực | High-Energy Crimson & Amber |
| **6** | `bazi` | **Tứ Trụ Mệnh Lý** | Phong Thủy & Bát Tự Á Đông | Bảng tra Can Chi, tính thập thần, luận giải cung mệnh học thuật | Á Đông Huyền Bí & Chu Sa |
| **7** | `numerology` | **Thần Số Học Pythagore** | Khám Phá Bản Thân | Tính con số chủ đạo, 4 đỉnh cao cuộc đời, biểu đồ ngày sinh | Neo Tokyo Cosmic Obsidian & Violet |
| **8** | `realestate` | **Bất Động Sản Nghỉ Dưỡng** | Bất Động Sản Cao Cấp | Bộ lọc phân khúc biệt thự biển, dự toán vay mua nhà, bản đồ tiện ích 360° | Warm Ivory & Emerald Gold |
| **9** | `food-delivery` | **Giao Đồ Ăn Nhanh** | Giao Hàng & F&B | Theo dõi đơn hàng theo thời gian thực, combo bữa trưa văn phòng, mã freeship | Fresh Tangerine & Warm Charcoal |
| **10** | `travel` | **Tour Trải Nghiệm & Du Lịch** | Du Lịch & Lữ Hành | Lịch trình tour theo ngày, chọn ngày khởi hành, đánh giá hướng dẫn viên | Tropical Azure & Sea Green |
| **11** | `beauty-spa` | **Viện Thẩm Mỹ & Spa** | Sức Khỏe & Làm Đẹp | Bảng giá dịch vụ chăm sóc da chuyên sâu, đặt lịch hẹn chuyên gia trị liệu | Rose Champagne & Soft Nude |
| **12** | `fitness` | **Phòng Gym & Huấn Luyện Viên** | Thể Thao & Fitness | Tính chỉ số BMI/TDEE, lịch tập luyện theo tuần, đăng ký gói tập PT 1-kèm-1 | High-Contrast Acid Lime & Charcoal |
| **13** | `edu-tutor` | **Gia Sư & Luyện Thi** | Giáo Dục Trực Tuyến | Tìm gia sư theo môn học, thi thử trực tuyến, lộ trình đỗ đại học điểm cao | Trustworthy Indigo & Golden Badge |
| **14** | `agritech` | **Nông Nghiệp Công Nghệ Cao** | Nông Nghiệp & IoT | Giám sát độ ẩm đất cảm biến IoT, truy xuất nguồn gốc nông sản Blockchain | Eco Leaf Green & Slate |
| **15** | `farm` | **Nông Trại Hữu Cơ** | Nông Nghiệp Sinh Thái | Gói rau sạch định kỳ hàng tuần, quy trình canh tác thuận tự nhiên | Earthy Olive & Terracotta |
| **16** | `orchard` | **Vườn Cây Ăn Quả Sinh Thái** | Trang Trại Sinh Thái | Đặt vé trải nghiệm thu hoạch trái cây tại vườn, đặc sản sấy dẻo OCOP | Sunny Citrus Orange & Mint |
| **17** | `church` | **Giáo Xứ & Mục Vụ** | Cộng Đoàn Tôn Giáo | Giờ lễ các ngày trong tuần, tin mục vụ giáo xứ, đóng góp thiện nguyện | Sacred Gold & Deep Stone Grey |
| **18** | `preschool` | **Mầm Non Song Ngữ** | Mầm Non & Giáo Dục Sớm | Thực đơn dinh dưỡng mỗi ngày, camera trực tuyến lớp học, phương pháp Montessori | Playful Pastel Sky & Sunny Yellow |
| **19** | `aitech` | **AI SaaS Platform** | Công Nghệ & Trí Tuệ Nhân Tạo | Bảng so sánh token LLM, playground thử nghiệm prompt, sandbox API | Deep Space Obsidian & Cyan Pulse |
| **20** | `computech` | **Thiết Bị Công Nghệ** | Phần Cứng & Laptop | Bộ lọc cấu hình gaming PC, build case máy tính tự động kiểm tra tương thích | Stealth Gunmetal & Cyberpunk Amber |
| **21** | `blog` | **Tạp Chí Công Nghệ** | Blog & Truyền Thông | Ước tính thời gian đọc, thanh tiến trình đọc bài, chế độ ban đêm tối ưu mắt | Editorial Typography & Clean Grey |
| **22** | `portfolio` | **Hồ Sơ Năng Lực Sáng Tạo** | Portfolio Cá Nhân | Thư viện dự án dạng lưới bẻ trục, timeline kinh nghiệm, biểu mẫu liên hệ | Monochromatic Minimalist & High Contrast |

---

## Sample Prompts (Mẫu Prompts Vibe Coding Chuẩn Mực)

Để AI sinh code chuẩn xác, không bịa đặt và không để lại skeleton placeholder, hãy sử dụng **Công Thức Prompt 5 Thành Phần (Golden Formula)**:

$$\text{Prompt} = \text{Vai Trò (Role)} + \text{Bối Cảnh & Mục Tiêu (Context)} + \text{Ràng Buộc Nghiêm Ngặt (Constraints)} + \text{Kiểm Định (Dual Gates)} + \text{Đầu Ra Hoàn Chỉnh (Full Output)}$$

### Mẫu 1: Xây Dựng Showroom Ô Tô Đa Hãng
```markdown
Bạn là Kiến trúc sư giải pháp frontend cao cấp theo chuẩn /evondev-ui-ux và /ui_landing-page-pro.
Hãy xây dựng sàn giao dịch ô tô cao cấp AutoPrime Motors:
1. Nền tảng xe đa hãng (Porsche, Mercedes-Benz, BMW, Audi, Lexus, VinFast, Volvo).
2. Tích hợp bộ công cụ tính giá lăn bánh tức thì: Tự động cộng thuế trước bạ địa phương (Hà Nội 12%, TP.HCM 10%, tỉnh khác 10%), phí biển số và bảo hiểm bắt buộc.
3. Bảng dự toán trả góp ngân hàng: Người dùng kéo chọn tỉ lệ trả trước (20%-80%) và số năm vay (1-8 năm), tự động tính số tiền gốc + lãi trả hàng tháng.
4. Cam kết kiểm định 176 hạng mục, đặt lịch lái thử tại nhà (Home Test Drive), hệ thống 5 showroom.
5. Phong cách Dark Slate Luxury Automotive (#090d16 viền vàng kim #f59e0b). Zero placeholder, mã HTML5/CSS/JS thuần độc lập.
```

### Mẫu 2: Xây Dựng Nhà Hàng Ẩm Thực Truyền Thống Việt
```markdown
Đóng vai trò UX Designer & Content Creator theo chuẩn /frontend-taste.
Thiết kế trang web nhà hàng ẩm thực di sản Vị Xưa Quán:
1. Thể hiện câu chuyện 38 năm gìn giữ cơm niêu đất nung Bát Tràng và triết lý ngũ hành ẩm thực 3 miền.
2. Thực đơn 8 món ăn biểu tượng chia theo tabs (Món Bắc, Món Trung, Món Nam, Tráng Miệng & Trà Sen).
3. Trải nghiệm dịch vụ 5 sao: Phòng VIP tiếp khách riêng tư, hòa tấu nhạc dân tộc, bãi đỗ xe ô tô.
4. Hệ thống voucher e-coupon (GIAM15, SUMVAY25) bấm 1 chạm sao chép ngay vào clipboard.
5. Form đặt bàn trực tuyến chọn chi nhánh và ghi chú dị ứng/yêu cầu đặc biệt.
6. Phong cách Gỗ mun gụ ấm áp (#180e0a) kết hợp đỏ đất nung và vàng rơm hoàng cung. Font Playfair Display thanh tao.
```

### Mẫu 3: Quét Lỗ Hổng Bảo Mật & Tự Động Vá (vbsec)
```markdown
Thực hiện quét bảo mật toàn diện dự án theo kỹ năng /vbs-scan-security:
1. Phân tích luồng dữ liệu L1-L4 từ các nguồn untrusted inputs (req.body, query, params) tới các sinks nhạy cảm (SQL query, command execution, SSRF).
2. Kiểm tra các thư viện bên thứ 3 phát hiện CVE tồn đọng qua OSV.dev database (--sca).
3. Xuất file báo cáo chuẩn SARIF và sinh các bản vá lỗi (git diff) tối thiểu, không gây breaking changes logic ứng dụng.
```

### Mẫu 4: Dịch Ngược Nhị Phân & Tái Tạo Mã Nguồn Sạch (REA)
```markdown
Sử dụng công cụ /reverse-engineer-anything để kiểm tra file nhị phân target:
1. Trích xuất symbol table, import/export APIs và control flow graph.
2. Tách biệt hoàn toàn phần logic kinh doanh (Cleanroom Spec), vẽ sơ đồ tuần tự Sequence Diagram.
3. Viết lại module tương đương bằng TypeScript/C# hoàn toàn sạch (cleanroom replacement), có bộ test case xác nhận độ tương thích 1:1.
```

---

## Essential Commands Reference (Bảng Tổng Hợp Lệnh Cần Thiết)

### 1. Lệnh Phát Triển & Web Dashboard

```bash
# Di chuyển vào thư mục web dashboard
cd vibe_framework_web

# Cài đặt thư viện Node
npm install

# Khởi chạy server phát triển (Vite 6)
npm run dev                     # Mở http://localhost:5173

# Sinh lại toàn bộ 22 thumbnail preview PNGs
node scripts/generate-previews.js

# Kiểm tra TypeScript & Đóng gói sản phẩm sản xuất
npm run build                   # Tự động chạy prebuild sinh PNGs + vue-tsc + vite build

# Chạy thử bản production
npm run preview
```

### 2. Lệnh Đồng Bộ Adapters & Vibe Code

```powershell
# Đồng bộ tất cả adapters (.cursor, .claude, .windsurf, .agents, .github)
.\vibe-code-framework\08-scripts\sync-adapters.ps1

# Đồng bộ riêng từng tool
.\vibe-code-framework\08-scripts\sync-adapters.ps1 -Tool Cursor
.\vibe-code-framework\08-scripts\sync-adapters.ps1 -Tool Windsurf
.\vibe-code-framework\08-scripts\sync-adapters.ps1 -Tool Copilot
.\vibe-code-framework\08-scripts\sync-adapters.ps1 -Tool Antigravity

# Kiểm tra tính toàn vẹn của framework
.\vibe-code-framework\08-scripts\validate.ps1
```

### 3. Lệnh Thư Viện Python & Trí Nhớ SQLite

```bash
# Cài đặt thư viện ở chế độ editable
pip install -e ".[all]"

# Khởi chạy Dashboard HTTP local
python -c "from vibe_framework import Dashboard, Workflow; dash = Dashboard(root='.cursor', workflow=Workflow(root='.cursor')); dash.serve(port=8765)"

# Tạo lại chỉ mục INDEX.json và INDEX.md
python -m vibe_framework.indexer .cursor

# Chạy toàn bộ test suites (136+ unit tests)
pytest
```

### 4. Lệnh Reverse Engineering (REA)

```powershell
# Kiểm tra phiên bản REA CLI
node tools/rea/scripts/rea.mjs --version

# Khởi chạy REA MCP Server (stdio)
node tools/rea/scripts/rea.mjs mcp

# Chạy sanity test REA
.\tools\rea\setup-rea.ps1
```

### 5. Lệnh Build Trình Cài Đặt Windows GUI

```powershell
cd vibe-setup-gui-wpf
dotnet publish -c Release -r win-x64 --self-contained -p:PublishSingleFile=true -o ../dist
```

Tab **ECC** trong GUI gọi trực tiếp CLI của framework, dùng `--workspace` cho đường dẫn dự án (legacy commands dùng `--root`):

```powershell
python -m vibe_framework vibe sync --tool <tool> --workspace "<workspace>"
python -m vibe_framework vibe install-plugins --tool <tool> --workspace "<workspace>"
```

Tool id hợp lệ: `cursor`, `windsurf`, `claude-code`, `antigravity`, `cline`, `roo`, `copilot`, `aider`, `codex`. GUI dùng `ArgumentList` nên workspace có dấu cách vẫn chạy đúng. Kiểm chứng sau khi sửa GUI:

Để chạy cài đặt GUI không cần click chuột (dùng cho CI/smoke test), truyền các tham số sau cho exe đã publish:

```powershell
VibeCodeEnterpriseFramework.exe --target "<workspace>" --install --no-dialogs --skip-cursor-check
```

- `--target`: base path; GUI sẽ cài vào `<target>\.cursor` cho Cursor.
- `--install`: tự chạy đúng `InstallCommand` sau khi window loaded và danh mục components đã scan xong.
- `--no-dialogs`: bỏ qua MessageBox xác nhận Cursor đang chạy và MessageBox báo cài đặt xong.
- `--skip-cursor-check`: bỏ qua bước kiểm tra Cursor process (dùng cùng `--no-dialogs` khi chạy automation).

Log chẩn đoán được ghi tại `%LOCALAPPDATA%\CursorSetup\cursor-setup-debug.log` với các dòng `AUTO ...`.

GUI cần Python 3.9+ trên `PATH` hoặc Windows `py` launcher (repo tổng thể yêu cầu 3.10+); trình tìm tự động thử `python`, `python3`, `py -3` và các bản Python 3.9–3.13 cài trong `%LOCALAPPDATA%\Programs\Python`. Bản publish đã kèm `vibe_framework/` và tự tạo `vibe-setup.zip` cạnh exe nên chạy được ngay cả khi chưa cài wheel.

```powershell
dotnet test vibe-setup-gui-wpf/CursorSetupWpf.sln -c Release
python -m unittest discover -s vibe_framework/tests -v
```

---

## Themes & UI/UX System

Để đảm bảo giao diện **"Không thuần AI, nhìn wow"**, toàn bộ hệ thống áp dụng triết lý thiết kế từ:
- **`frontend-taste` & `hallmark`**: Hallmark v2.0.0 với hệ thống floor/reflex/finish gates (loại bỏ gradient tím/hồng vô nghĩa, tránh layout 3 card cân xứng sáo rỗng, không dùng ảnh stock AI chung chung).
- **`evondev-ui-ux`**: Chuẩn khoảng cách 8px scale, nhịp thở typography tương phản cao, chuyển động vi mô tự nhiên `cubic-bezier(0.16, 1, 0.3, 1)`.

### 6 Theme Giao Diện Tích Hợp Sẵn

Người dùng có thể chuyển đổi giao diện tức thì qua nút chọn Theme trên thanh điều hướng (`NavBar.vue`):

1. **Emerald Engine** (`theme-emerald` - Mặc định): Dark Zinc tối tân kết hợp sắc xanh ngọc Acid Emerald, phong cách Linear/Vercel.
2. **Indigo Linear** (`theme-indigo`): Tím đêm điện tử kết hợp ánh sáng Neon Indigo huyền ảo.
3. **Cyber Amber** (`theme-cyberpunk`): Sắc đen Obsidian bóng bẩy điểm xuyết hổ phách hoàng kim và cyan công nghệ cao.
4. **Slate Luxury** (`theme-slate`): Titanium xám nhám cao cấp kết hợp ánh vàng Champagne, chuẩn thiết kế xe hơi & tài chính xa xỉ.
5. **Warm Heritage** (`theme-heritage`): Gỗ mun gụ ấm áp, đất nung đỏ và vàng rơm di sản Á Đông.
6. **Clean Editorial** (`theme-light`): Nền giấy trắng tuyết thanh lịch, độ tương phản cao, tối ưu cho môi trường ánh sáng ban ngày.

---

## CMS Dashboard & Quản Trị Hệ Thống

Hệ thống tích hợp trang quản trị CMS Dashboard chuyên nghiệp tại đường dẫn `/#/cms`:
- **Cổng xác thực an toàn cố định**:
  - **Tài khoản:** `admin`
  - **Mật khẩu:** `admin@123`
- **Các tính năng quản trị chính**:
  - Theo dõi KPI tổng quan (22 gói templates, 137 trang landing pages, 148K+ tương tác, Lighthouse 99.2/100).
  - Tìm kiếm & lọc đa chiều theo ngành nghề, trạng thái hiển thị (Active/Draft) và đánh dấu nổi bật (Featured).
  - Chuyển đổi linh hoạt giữa giao diện **Lưới (Grid)** và **Bảng dữ liệu (Table)**.
  - Xem trước tức thì (Quick View Modal) và mở toàn màn hình (Full Preview).
  - Form thêm mới / chỉnh sửa metadata, tính năng, tags và xuất file ZIP triển khai.

---

## License & Conventions

- **License:** MIT License — Xem chi tiết tại [LICENSE](LICENSE).
- **Versioning:**
  - Repo Releases: `v1.7.0`
  - Framework Payload: `4.2.0`
  - ECC Universal: `2.2.2`
  - REA Engine: `7.0.0`
