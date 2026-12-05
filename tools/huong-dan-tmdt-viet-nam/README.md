# Soạn hồ sơ thương mại điện tử Việt Nam

Công cụ AI cho người chuẩn bị thông báo hoặc đăng ký website/app thương mại điện tử. Nhập tên website/app và mô tả chức năng. Công cụ trả về hướng thủ tục, từng chính sách, nội dung điền hồ sơ và danh sách dữ kiện cần xác nhận. Mỗi mục có nút sao chép.

## Dùng ngay trong Claude, Codex hoặc Antigravity

Sao chép yêu cầu sau vào chat của công cụ bạn đang dùng:

> Đọc skill tại https://github.com/dukeng2305/huong-dan-tmdt-viet-nam/blob/main/.agents/skills/ho-so-tmdt/SKILL.md và dùng nó để giúp mình chuẩn bị hồ sơ thương mại điện tử. Hãy bắt đầu bằng cách hỏi tên website/app và chức năng. Sau đó hỏi những thông tin còn thiếu, soạn từng chính sách và cho mình nội dung điền từng ô hồ sơ. Hãy làm ngay trong chat.

Nếu chat không mở được GitHub, tải hoặc sao chép [SKILL.md](.agents/skills/ho-so-tmdt/SKILL.md) rồi gửi trực tiếp trong chat.

### Dùng như skill trong dự án

Mở hoặc clone repo như một thư mục dự án. Sau đó gọi skill:

- Claude Code: `/ho-so-tmdt`. [Tài liệu Claude Code](https://code.claude.com/docs/en/skills)
- Codex: `$ho-so-tmdt`. [Tài liệu Codex](https://learn.chatgpt.com/docs/build-skills)
- Antigravity: `/ho-so-tmdt`. [Tài liệu Antigravity](https://antigravity.google/docs/skills)

AI hỏi về mô hình trước, rồi chỉ hỏi thêm thông tin cần thiết. Phần trả lời gồm thủ tục phù hợp, bản nháp chính sách, nội dung điền từng ô và checklist trước khi nộp. Dùng qua chat không cần chạy Node.js hay cấu hình khóa OpenAI API của repo.

## Chạy bản web cục bộ

Cần Node.js 22 trở lên và một khóa OpenAI API. Tạo file `.env` tại thư mục dự án với nội dung sau, rồi thay giá trị mẫu bằng khóa của bạn:

```dotenv
OPENAI_API_KEY=your_api_key
```

```bash
node --env-file=.env server.mjs
```

Mở [http://localhost:3000](http://localhost:3000). Có thể đặt `OPENAI_MODEL` để chọn model hỗ trợ Structured Outputs.

**Ví dụ nhập**

- Tên: Cửa hàng vòng tay ABC
- Chức năng: Khách chọn đá, tự thiết kế vòng, đặt đơn trên web và nhận hàng thu COD.

## Rà soát trước khi nộp

- Điền các giá trị được đánh dấu `[Cần xác nhận]` và đối chiếu chính sách với hoạt động thực tế. Tránh nhập CCCD, khóa API hoặc dữ liệu khách hàng vào biểu mẫu. Tên và mô tả nhập vào được gửi tới API để tạo nội dung.
- Khi biểu mẫu có cả ô chữ và chỗ tải PDF, kiểm tra cả hai. Hồ sơ được người dùng rà soát và tự nộp trên cổng.
- Để cung cấp bản dùng trực tuyến, chạy trên máy chủ Node qua HTTPS, đặt khóa API ở máy chủ và cấu hình giới hạn sử dụng API.

## Nguồn đối chiếu

- [Nghị định 248/2026/NĐ-CP và phụ lục](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/7/248-ndcp.signed.pdf)
- [Cổng Dịch vụ công quốc gia](https://dichvucong.gov.vn/)
- [Hướng dẫn trên Online.gov.vn](https://online.gov.vn/tin-tuc?danhMuc=H%C6%B0%E1%BB%9Bng+d%E1%BA%ABn)
