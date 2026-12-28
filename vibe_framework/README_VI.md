# Vibe Enterprise Framework - Python Library

Thư viện Python toàn diện hỗ trợ các rules và skills của Vibe Enterprise Framework.

## Tính năng

- **Context Router**: Phân loại intent và định tuyến skill thông minh
- **Memory Manager**: Quản lý context theo nguyên tắc Memory First
- **Token Optimizer**: Tối ưu hóa sử dụng token cho LLM
- **Skill Discovery**: Tự động phát hiện và tải skills
- **Code Review**: Tiện ích review code cho frontend
- **Rules/Skills Parser**: Parse và validate các file .mdc

## Cài đặt

Chạy một lần từ thư mục gốc của repo có tệp `pyproject.toml`. Lệnh này cài CLI riêng cho tài khoản hiện tại và dùng trực tiếp mã nguồn của repo.

```powershell
uv tool install --editable .
```

## Theo dõi dự án

Đăng ký một lần cho mỗi thư mục. Danh sách được lưu tại `~/.vibe-framework/projects.sqlite3`.
Có thể đặt `VIBE_PROJECTS_DB` thành đường dẫn khác để dùng một danh sách riêng.

```powershell
vibe-framework projects add "D:\Projects\My App"
vibe-framework projects list
vibe-framework projects status
vibe-framework projects watch --interval 30
```

`status` kiểm tra tất cả dự án đã đăng ký, báo nhánh, commit và số tệp có thay đổi
với Git, hoặc dấu vết thay đổi tệp với thư mục thường. Dự án bị mất đường dẫn có
trạng thái `missing`. `watch` in JSON theo từng dòng khi trạng thái hoặc số liệu
thay đổi, nhận dự án mới ở lần kiểm tra kế tiếp và chạy đến khi nhấn Ctrl+C.
Các lệnh này kiểm tra workspace tại máy, không chạy build hay máy chủ của dự án.

### Dashboard theo ngày

Chạy `vibe-dashboard --port 8765` và mở [Dự án](http://127.0.0.1:8765/projects).
Chọn tất cả dự án hoặc một dự án, khoảng 7/14/30 ngày, rồi bấm cột của ngày cần xem.
Trang hiển thị token đầu vào, token đầu vào đã cache, token đầu ra và tổng token Codex.
Token được tính theo chênh lệch giữa các bản ghi tích lũy của mỗi phiên, theo múi giờ
của máy chạy dashboard. Ngày thiếu bản ghi có dấu `—`.

Mục **Phiên và yêu cầu tốn token nhất** xếp tối đa năm phiên Codex mỗi dự án
trong khoảng 7/14/30 ngày đã chọn. Bảng hiển thị lượt tốn nhất của từng phiên
và của toàn dự án. Token của một yêu cầu là phần tăng trong lượt Codex tương ứng,
gồm cả đầu vào đã cache. Nếu lượt có thêm tin nhắn, tổng phản ánh cả lượt.
Dashboard chỉ đọc đoạn trích yêu cầu từ log Codex để hiển thị. Nếu log thiếu
nội dung yêu cầu hoặc thiếu ranh giới lượt, dashboard báo thiếu dữ liệu.
Bấm **Chi tiết phiên** để xem tổng token, đầu vào, cache và đầu ra của từng lượt
trong khoảng đã chọn. Có thể sắp xếp theo token giảm dần, tăng dần hoặc theo thứ
tự yêu cầu. Dấu `—` cho biết lượt đó thiếu số liệu. Số token chưa gắn được với
yêu cầu vẫn xuất hiện trong tổng phiên và được ghi rõ phía trên bảng.
**Mở phiên gốc trong Codex** mở liên kết phiên bằng ứng dụng desktop đã đăng ký
giao thức `codex://` và có quyền truy cập phiên đó.

`projects watch` lưu thời điểm phát hiện thay đổi vào cơ sở dữ liệu danh sách.
Lần quét đầu là mốc ban đầu. Lịch sử có từ lần chạy phiên bản watch hỗ trợ ghi thời điểm.
Mỗi ngày hiển thị số lần phát hiện thay đổi và tối đa mười bản ghi gần nhất mỗi dự án,
kèm nhánh, commit và tối đa 20 đường dẫn tệp khác HEAD với Git.

Mở terminal tại dự án cần theo dõi và chạy các lệnh sau. Có thể truyền `--root "D:\Projects\My App"` sau tên lệnh để chỉ định dự án khác.

```powershell
vibe-framework stats
vibe-framework session-stats
vibe-framework ask "redesign landing page"
vibe-dashboard --port 8765
```

Mở [dashboard](http://127.0.0.1:8765) để xem **Project activity**. Dashboard đọc lại dữ liệu mỗi 3 giây. Chạy build hoặc khởi động ứng dụng thông thường không tạo token AI.

- **Codex** đọc các tệp JSONL trong `$CODEX_HOME/sessions`, mặc định là `~/.codex/sessions`. Chỉ tính phiên có thư mục làm việc ban đầu trùng với dự án. Tổng dựa trên bản ghi tích lũy mới nhất mỗi phiên còn lưu. Token đầu vào đã gồm phần được cache. Dấu gạch ngang hoặc `null` nghĩa là chưa nhận được số liệu. Khi dùng Orca, kiểm tra biến `CODEX_HOME` trong terminal chạy dashboard.
- **Cursor** dùng hai hook dự án trong [hooks.json](../.cursor/hooks.json). Với dự án khác, gộp hai mục vào `hooks` của `.cursor/hooks.json`, giữ nguyên các hook sẵn có. Cursor cần gọi được `vibe-framework` trên PATH. Mỗi `afterAgentResponse` tăng bộ đếm và ước tính token từ văn bản trả lời. `preCompact` ghi kích thước ngữ cảnh gần nhất trước khi thu gọn. Hai chỉ số này không dùng để tính hóa đơn.
- **Workflow** đếm các lượt `ask`, cache hit và token ngữ cảnh ước tính từ skill đã cài. Lệnh này dựng ngữ cảnh tại máy và không gọi dịch vụ AI. Nếu thiếu skill, kiểm tra `hint`, `skipped` và thư mục `--root`. Bộ đếm Workflow và Cursor nằm trong `.cache/vibe_usage.sqlite3` của dự án, không lưu nội dung phản hồi.
- **Session Context** hiển thị dữ liệu tệp do tích hợp gửi đến `POST /api/read` khi chạy `vibe-framework serve-api` trên cổng 8767. Trường `total_tokens` ở cấp ngoài của `session-stats` là số token tệp, còn `usage.total_tokens` là tổng do Codex báo. `session-clear --force` chỉ xóa bộ nhớ tệp mặc định `.cache/session_memory.json`.

Giữ `.cache/` ngoài Git. Bộ nhớ `ask` dùng `.cache/memory.json` riêng. Chỉ số ở các nguồn có thể trùng nội dung, vì vậy không cộng chúng thành một tổng chung.

## Bộ não thứ hai theo dự án

Nhập thư mục ghi chú đã chọn hoặc một tệp UTF-8 `.md` / `.txt` tối đa 256 KiB.
Có thể nhập nhiều nguồn vào cùng dự án. Nhập lại cùng thư mục cập nhật ghi chú
đã sửa và bỏ khỏi chỉ mục những tệp đã xóa khỏi thư mục đó.

```powershell
vibe-framework projects add "E:\DOWNLOADS\second-brain"
vibe-framework brain ingest "E:\DOWNLOADS\second-brain" "E:\DOWNLOADS\second-brain\data"
vibe-framework brain search "E:\DOWNLOADS\second-brain" "dự án Apollo"
vibe-framework ask --root "E:\DOWNLOADS\second-brain" --with-brain --max-tokens 1200 "dự án Apollo"
```

Ghi chú được lưu trong SQLite cùng danh sách dự án. Truy vấn tìm từ khóa tiếng Việt
có hoặc không có dấu, trả tối đa bốn đoạn kèm đường dẫn và số dòng. `ask --with-brain`
lấy tối đa một phần tư ngân sách ngữ cảnh cho ghi chú, với trần 768 token ước tính.
Mỗi lần gọi đọc bản ghi chú mới nhất, kể cả khi skill context lấy từ cache.
Luồng này chạy tại máy và dùng trực tiếp các tệp ghi chú của Second Brain.
Hybrid RAG của thư mục mẫu cần thiết lập Neo4j và nhà cung cấp mô hình riêng.

## Sử dụng nhanh

```python
from vibe_framework import ContextRouter, MemoryManager, SkillDiscovery, MemoryTier

# Định tuyến request đến skill phù hợp
router = ContextRouter()
route = router.route("Tạo landing page cho sản phẩm SaaS")
print(f"Skill: {route.skill.value}, Độ tin cậy: {route.confidence}")

# Quản lý context với memory
memory = MemoryManager()
memory.store("project_info", {"name": "myapp"}, tier=MemoryTier.HOT)
context = memory.retrieve("project_info")

# Phát hiện skills áp dụng
discovery = SkillDiscovery()
skills = discovery.detect_skills("Build landing page với full implementation")
print(f"Skills phát hiện: {[s.skill for s in skills]}")
```

## Cấu trúc Module

### Module Cốt lõi

| Module | Mô tả |
|--------|--------|
| `context_router` | Phân loại intent và định tuyến skill |
| `memory_manager` | Quản lý context theo nguyên tắc Memory First |
| `token_optimizer` | Tối ưu hóa sử dụng token |
| `skill_discovery` | Phát hiện và tải skills tự động |

### Module Tiện ích

| Module | Mô tả |
|--------|--------|
| `utils/text_utils` | Xử lý văn bản |
| `utils/file_utils` | Thao tác file |
| `utils/code_utils` | Phân tích code |
| `utils/http_utils` | HTTP request helpers |
| `utils/security_utils` | Bảo mật |

## Tích hợp Framework

Thư viện này được thiết kế để làm việc với các rules và skills của Vibe Enterprise Framework:

- **133 files rules** bao gồm các patterns kiến trúc enterprise
- **Skills** cho frontend, security, testing, và nhiều hơn nữa
- **Pre-review và post-review gates** để đảm bảo chất lượng

## Tương thích đa vibe tools

Dùng lệnh `vibe` cho các runtime nằm trong `VibeTool`:

```bash
# Xem trước trước khi ghi file
python -m vibe_framework vibe sync --tool cursor --dry-run

# Đồng bộ instructions và cài plugin cho tool tương ứng
python -m vibe_framework vibe sync --tool claude-code
python -m vibe_framework vibe install-plugins --tool cursor
```

Lệnh `vibe sync` cũng hỗ trợ Windsurf, Antigravity, Cline, Roo Code, Copilot
và Aider. Chạy `python -m vibe_framework vibe --help` để xem danh sách mới nhất.
Grok được xử lý qua cross-agent skill registry:

```bash
python -m vibe_framework.cross_agent --agent grok --skills
```

## License

MIT
