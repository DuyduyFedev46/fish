# Tài liệu hướng dẫn sử dụng đầy đủ Cá Về (HDSD) — tiêu chí nghiệm thu

```mermaid
flowchart TD
  A["Duy: cần một tài liệu hướng dẫn từ đầu tới cuối, có ảnh từng bước và rule"] --> B["Dùng lại kịch bản video, chạy ở chế độ chụp ảnh"]
  B --> C["Thêm kịch bản còn thiếu: cây nhóm hàng, câu chữ Shop, Hot deal"]
  C --> D["Ghép thành một tài liệu theo đúng thứ tự vận hành, mỗi chương có rule"]
  D --> E{"QA soát ảnh, rule, dữ liệu giả?"}
  E -- "chưa đạt" --> C
  E -- "đạt" --> F["Gộp main, gửi Duy file HTML và PDF"]
```

> Điều phối · 2026-12-24 · Luồng **NHANH** (tài liệu + công cụ, không đổi nghiệp vụ, không đổi code sản phẩm).
> Yêu cầu nguyên văn của Duy: "tạo 1 tài liệu hdsd full từ đầu tới cuối, từ lúc config cho tới bán hàng, full quy trình tất cả,
> có hình ảnh từng bước và rule".

## Quyết định của điều phối viên (Duy đã nói "làm", không cần dừng)

- **Ảnh chụp trên máy chủ thử ở máy local với dữ liệu giả** (bộ `scripts/guide_video/stack.py`), không chụp staging hay production.
  Lý do: production có đơn và khách thật (bất biến 9), staging có dữ liệu mẫu lẫn lộn.
- **Tài liệu là nội bộ** (có màn giá vốn cho Chủ). File HTML + PDF xuất ra `~/Documents/CaVe-HDSD/`, **không commit ảnh vào repo**
  (repo công khai). Repo chỉ giữ công cụ, kịch bản và nội dung chữ (mục lục, rule).
- Việc video V4 (S6, E12 Hot deal) đang treo được gộp vào việc này: kịch bản Hot deal viết một lần, dùng cho cả video lẫn tài liệu.

## HD-1 — Tài liệu HDSD đầy đủ có ảnh từng bước và rule · Must

| AC | Cho | Khi | Thì |
|---|---|---|---|
| HD-1-AC1 (thứ tự) | tài liệu đã sinh | mở mục lục | đủ các chương theo thứ tự vận hành: 0 Tổng quan và vai trò · 1 Cài đặt ban đầu (đăng nhập, nhân sự và phân quyền, cây nhóm hàng, mặt hàng và ảnh, giá niêm yết, mã giảm giá, câu chữ Shop/CMS, cài app ERP) · 2 Mua hàng và nhập lô · 3 Kho, lô, kiểm kê, hàng hoàn · 4 Bán hàng (Hot deal và giá khuyến mãi, khách xem hàng, đặt hàng và thanh toán, tra cứu đơn, cài app Shop, trang chính sách) · 5 Xử lý đơn (Đơn và tiền, gọi xác nhận, giao hàng, việc giao của tôi) · 6 Sau bán (huỷ đơn và hoàn tiền, khách hàng) · 7 Phụ lục (bảng trạng thái đơn, bảng vai × quyền, câu hỏi thường gặp) |
| HD-1-AC2 (ảnh từng bước) | mỗi chương thao tác | đọc từng bước | mỗi bước có **một ảnh chụp thật** của màn đó, vùng cần bấm/điền được khoanh đỏ, kèm số bước và câu hướng dẫn tiếng Việt; Shop chụp khung điện thoại 390 px, ERP chụp 1440 px |
| HD-1-AC3 (rule) | mỗi chương | đọc hộp "Quy tắc cần nhớ" ở đầu hoặc cuối chương | liệt kê các rule nghiệp vụ liên quan bằng lời đời thường, mỗi rule ghi mã `BR-*` gốc; nội dung khớp `doc/business-process-spec.md` và `doc/decisions.md`, không bịa rule mới |
| HD-1-AC4 (sơ đồ) | đầu tài liệu và đầu mỗi chương | mở | có sơ đồ luồng (Mermaid, nhãn tiếng Việt đời thường) hiện thành hình trong HTML và PDF (không cần mạng khi mở PDF) |
| HD-1-AC5 (dữ liệu giả) | toàn bộ ảnh | soát | chỉ dữ liệu giả của bộ seed (tên, SĐT, địa chỉ giả); không có URL staging/production, không token, không mật khẩu hiện rõ |
| HD-1-AC6 (đầu ra) | chạy một lệnh | `python3 scripts/guide_doc/render_doc.py --ports 84` | sinh `~/Documents/CaVe-HDSD/HDSD-Ca-Ve.html` (mở offline, ảnh nằm cạnh trong `img/`) và `HDSD-Ca-Ve.pdf`; trang bìa ghi "Nội bộ", ngày sinh tài liệu, commit nguồn |
| HD-1-AC7 (chạy lại được) | giao diện đổi | chạy lại lệnh | ảnh và tài liệu sinh lại toàn bộ, không sửa tay; chạy riêng một chương bằng `--chapter <mã>` |
| HD-1-AC8 (video không gãy) | đã thêm kịch bản mới | chạy `render.py --session <mới> --draft` | video nháp của kịch bản mới vẫn dựng được (kịch bản dùng chung cho video và tài liệu) |
