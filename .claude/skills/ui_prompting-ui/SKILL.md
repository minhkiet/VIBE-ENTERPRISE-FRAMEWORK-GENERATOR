---
name: ui_prompting-ui
description: Prompting UI MCP (prompting-catalog + prompting-studio + studio-gate) for UI pattern search, density budgets, 3-device visual capture, and automated Impeccable + mobile UI checks.
---

# Prompting UI MCP Integration

## Mục tiêu

Tích hợp [huybndc/prompting-ui-mcp](https://github.com/huybndc/prompting-ui-mcp) (`v0.2.0`) vào Vibe Enterprise Framework để cung cấp vòng lặp thiết kế và kiểm định UI khép kín bằng bằng chứng thị giác:
- Tra cứu **37 layouts**, **161 React specimens** (kèm `codePath` và `promptSnippet`), **29 App Kits**, **15 templates/gu** và **12 UI resources** bằng tiếng Việt hoặc tiếng Anh, chạy hoàn toàn offline (`prompting-catalog`).
- Chụp ảnh màn hình trên **3 kích thước thiết bị** (`iphone` 402×874, `ipad` 810×1080, `desktop` 1280×720), lưu lịch sử phiên bản, đo mật độ viewport và chạy luồng Playwright nhiều bước (`prompting-studio`).
- Quét kỹ thuật tự động bằng **Impeccable + mobile checks** (tap targets >= 44×44 px, input font >= 16 px, tràn ngang, chồng chữ, lỗi console), xếp hạng **top 3 lỗi cần sửa trước** qua `studio_check` hoặc CLI gate `mcp/studio-gate.mjs`.

## Khi nào dùng

Dùng khi cần:
- Thiết kế màn hình mới, dashboard, landing page, mobile UI mà không muốn tự bịa pattern hay rơi vào "AI slop".
- Giữ ngân sách mật độ (density budget), quy tắc gom/gập thao tác phụ và chốt "Hợp đồng gu" 5 dòng trước khi code.
- Chụp đối chiếu trước/sau (before/after) ở cả mobile, tablet, desktop và chạy cổng kiểm chất lượng UI tự động trong CI hoặc trước khi bàn giao.

## Hai MCP Server đã tích hợp

| Server | Entrypoint | Phụ thuộc tối thiểu | Nhiệm vụ |
| --- | --- | --- | --- |
| `prompting-catalog` | `node tools/prompting-ui-mcp/mcp/catalog.mjs` | `cd tools/prompting-ui-mcp/mcp && npm install` | `ui_search`, `ui_recommend`, `ui_get`, `ui_kit` |
| `prompting-studio` | `node tools/prompting-ui-mcp/mcp/studio.mjs` | `cd tools/prompting-ui-mcp && npm ci && npx playwright-core install --only-shell chromium` | `studio_list_apps`, `studio_list_screens`, `studio_capture`, `studio_delete`, `studio_coverage`, `studio_run_flow`, `studio_upload`, `studio_review`, `studio_get_screen`, `studio_review_queue`, `studio_check` |

> Lưu ý runtime: Chế độ standalone in-process của `prompting-studio` (không cần chạy Next.js dev server cổng 3000) yêu cầu **Node.js >= 22.15** (khuyến nghị **Node 24**). Trên Node cũ hơn, bật web viewer bằng `npm run dev -- --hostname 127.0.0.1` và đặt `PROMPTING_URL=http://127.0.0.1:3000`.

## Quy trình 5 bước chuẩn (Prompting UI Loop)

### Bước 1: Tra cứu Catalog trước khi code (`prompting-catalog`)
1. Gọi `ui_search` theo loại màn hình (`kind: "layout"`) để xem ngân sách mật độ và phần nên gập.
2. Nếu chưa chốt phong cách, gọi `ui_search` với `kind: "gu"`, sau đó gọi `ui_get(id)` để lấy **Hợp đồng gu** 5 dòng.
3. Gọi `ui_search` (đặt `explore: true` khi muốn mẫu ít dùng, tránh lặp lối mòn) để tìm specimen/component cụ thể, sau đó gọi `ui_get(id)` và đọc file tại `codePath`.
4. Nếu dựng cả app hoàn chỉnh, gọi `ui_kit(id)` để lấy danh sách màn, khối và brief 4 lớp.

### Bước 2: Cài đặt code & chụp 3 thiết bị (`prompting-studio`)
- Sau khi sửa UI trên localhost, gọi `studio_capture` với `app`, `name`, `state`, `url` (giữ nguyên `app/name/state` để tạo version mới tiện so sánh before/after; dùng `steps` kết thúc bằng `expect` cho luồng nhiều bước).

### Bước 3: Quét kỹ thuật & đo mật độ (`studio_check` / `studio-gate.mjs`)
- Gọi `studio_check(url, capturedId?, compareUrl?, screenId?)` để chạy Impeccable + mobile check và lấy **top 3 việc cần sửa trước**.
- Hoặc chạy trực tiếp cổng CLI gate (mã thoát `0` sạch, `1` lỗi chặn/HTTP 4xx-5xx, `2` lỗi input/runtime):
  ```bash
  node tools/prompting-ui-mcp/mcp/studio-gate.mjs --url http://127.0.0.1:5173/dashboard --fail-on error
  ```

### Bước 4: Tự đánh giá & kiểm tra độ phủ
- Gọi `studio_get_screen(id, scale?)` để xem lại ảnh trực tiếp.
- Gọi `studio_review(id, comment, score?)` ghi nhận xét ngắn gọn.
- Gọi `studio_coverage(app)` để phát hiện trạng thái/thiết bị còn thiếu; dùng `studio_run_flow` khi cần chạy toàn bộ nhánh từ `docs/flows/<app>.md`.

### Bước 5: Đọc hàng đợi duyệt của User
- Gọi `studio_review_queue` để đọc mockup đã được User duyệt và yêu cầu chỉnh sửa. Agent **không** tự duyệt thay User.

## Setup & Đăng ký MCP nhanh

```powershell
# Cài nhanh Catalog MCP (offline)
.\tools\prompting-ui-mcp\setup-prompting-ui.ps1

# Cài đầy đủ Catalog + Studio + Chromium headless shell
.\tools\prompting-ui-mcp\setup-prompting-ui.ps1 -Full

# Đăng ký cả hai MCP server vào cấu hình IDE/Agent
python tools/mcp_config_generator.py --add prompting-ui
python tools/mcp_config_generator.py --target codex --add prompting-ui
```

## Provenance & License

- **Nguồn:** `https://github.com/huybndc/prompting-ui-mcp` (`v0.2.0`, commit `d6d37038cd869a8a71f4478029bef369faecb7fb`)
- **Tác giả:** Quang Huy Dao (Chung-Ang University)
- **Giấy phép:** Apache-2.0 (`tools/prompting-ui-mcp/LICENSE`, `NOTICE`, `THIRD_PARTY_NOTICES.md`)
