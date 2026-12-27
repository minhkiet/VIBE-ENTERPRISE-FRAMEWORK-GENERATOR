# Vibe Framework — Portable Edition (Zero-Install, Multi-Project)

Phiên bản độc lập (**Portable**) của `vibe_framework` + **Second Brain v2.3** (4-stage Grounded RAG, Token Optimizer, Contradiction Guard, Auto-Recall Hooks, MCP Servers, Dashboard).
**Không cần `pip install`** — chỉ cần Python 3.10+ (pure stdlib) và có thể copy thư mục này sang bất kỳ máy tính hoặc dự án nào.

## Cấu trúc bản Portable
- `portable.py` / `vibe.bat` / `vibe.ps1` / `vibe.sh`: Launcher CLI đa nền tảng (hỗ trợ cờ `--project <thư_mục_dự_án>`).
- `vibe-framework.pyz`: Bản chạy **1 file duy nhất** (`python vibe-framework.pyz ...`).
- `vibe_framework/`: Thư viện lõi đầy đủ (Second Brain v2.3, TokenOptimizer, SessionMemory, ContextBuilder, CodeGraph, Dashboard, SpecKit, VibeSync).
- `mcp/`: 3 MCP stdio server độc lập (`second_brain_server.py` 12 tools, `framework_server.py`, `file_server.py`).
- `hooks/second-brain-recall.js`: Node hook wrapper tự động gợi ý ngữ cảnh (Auto-Recall / Pre-Compact).
- `templates/`: Mẫu `ai_second-brain/SKILL.md` và rule `second-brain-recall.mdc` để gắn vào dự án ngoài.

## Sử dụng nhanh cho BẤT KỲ dự án nào

### 1. Kiểm tra môi trường
```bash
# Windows
vibe.bat doctor
# PowerShell / macOS / Linux / 1-file .pyz
python portable.py doctor
python vibe-framework.pyz doctor
```

### 2. Gắn bản Portable vào một dự án bất kỳ (1 lệnh duy nhất)
```bash
# Gắn vào dự án cho Cursor (hoặc --target all cho Cursor, Claude, Codex, Antigravity, Windsurf, Cline, Roo)
vibe.bat init-project "D:\Projects\MyApp" --target cursor --target claude --with-hooks
```
Lệnh này sẽ:
- Tự tạo kho tri thức cô lập `<MyApp>/.second_brain/data/vault/` (mỗi dự án 1 bộ não riêng, không lẫn dữ liệu).
- Gộp cấu hình MCP (`second-brain`, `vibe-framework`, `file-ops`) không phá hỏng các MCP sẵn có của dự án.
- Chép skill `ai_second-brain` và rule `second-brain-recall.mdc` vào dự án.

### 3. Dùng trực tiếp Second Brain cho từng dự án
```bash
# Lưu quyết định / nguyên nhân lỗi (tự khử trùng lặp & tự supersede bản cũ mâu thuẫn)
vibe.bat --project "D:\Projects\MyApp" brain remember --title "Auth ADR" --content "JWT RS256 TTL 15 phút." --tags auth,adr --auto-supersede

# Đề xuất brief tiết kiệm token (Progressive Disclosure 2 tầng, tránh lặp lại theo session)
vibe.bat --project "D:\Projects\MyApp" brain suggest "JWT TTL bao lâu?" --session-id s1 --max-tokens 600

# Xác thực khẳng định (chặn sai số & đảo nghĩa + kiểm tra file nguồn bị đổi)
vibe.bat --project "D:\Projects\MyApp" brain verify "JWT TTL 60 phút"

# Xem thống kê tiết kiệm token & mở Dashboard
vibe.bat --project "D:\Projects\MyApp" stats
dashboard.bat "D:\Projects\MyApp"
```

### 4. Tùy chọn nâng cao (không bắt buộc)
Bản portable chạy 100% offline không cần cài thêm thư viện nào. Nếu muốn mở rộng thêm:
- `pip install numpy` -> bật cache ma trận C-speed cho >10.000 chunk.
- `pip install fastembed` + đặt `EMBED_PROVIDER=auto-local` -> bật embedding dense đa ngôn ngữ offline (`multilingual-e5-small`).
- `pip install pypdf httpx fastapi uvicorn` -> bật đọc PDF, gọi OpenAI/Ollama/Notion API và HTTP REST API.
