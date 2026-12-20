# Video hướng dẫn sử dụng Shop và ERP — danh sách việc

```mermaid
flowchart TD
  A["Duy: làm cả bộ video hướng dẫn trong đêm"] --> B["Dựng công cụ quay: kịch bản, giọng đọc, zoom, phụ đề"]
  B --> C["Quay thử một phần, điều phối tự xem"]
  C --> D["Ba nhóm quay song song theo quy trình"]
  D --> E["Điều phối xem từng video, soát giá vốn và dữ liệu khách"]
  E --> F["Gom vào một thư mục, có trang mục lục"]
  F --> G{"Duy xem sáng 21/12"}
```

> Điều phối · 2026-12-20 · Trạng thái: **ĐÃ DUYỆT** (Duy 20/12 tối: "làm hàng loạt lun đi… sáng mai anh coi đủ toàn bộ video").

## 1. Cách làm (chung cho mọi video)

- **Quay:** Playwright Chromium, kịch bản Python mỗi phần một tệp trong `scripts/guide_video/sessions/`. Chạy trên **bộ máy chủ thử ở máy
  local** (backend + Shop + ERP build sẵn, dữ liệu giả `seed_demo` + `seed_qa` + `frontend/e2e/shop_seed.py`), **cổng riêng cho video**
  (không dùng 8000/3000/3100 của e2e), nên không đụng staging, production hay dữ liệu thật.
- **Khung hình:** Shop quay khung điện thoại 390×844 (khách chủ yếu dùng điện thoại), ERP quay 1440×900; xuất MP4 H.264 1080p (Shop: dọc
  1080×1920; ERP: ngang 1920×1080), 30 fps.
- **Giọng đọc:** tiếng Việt, ưu tiên `edge-tts` giọng `vi-VN-HoaiMyNeural` (tự nhiên, lời thoại không có dữ liệu khách nên gửi đi được),
  dự phòng giọng `Linh` của macOS (`say`). Lời thoại viết theo kiểu nói chuyện, xưng "mình/bạn" cho Shop, "anh chị" cho ERP.
- **Đồng bộ:** sinh giọng đọc từng bước **trước**, đo độ dài, rồi kịch bản chờ đúng độ dài đó ở từng bước để hình và tiếng khớp.
- **Thao tác và zoom:** hiện con trỏ, vòng sáng khi bấm, chữ gõ chậm; mỗi bước ghi khung của phần tử đang thao tác, khi dựng thì zoom mượt vào
  khung đó (1,6–2,2 lần) rồi lùi ra.
- **Phụ đề:** chữ lời thoại cháy trên video (dễ xem khi tắt tiếng), thẻ mở đầu (tên phần, ai dùng) và thẻ kết.
- **Đầu ra:** `~/Movies/CaVe-HDSD/` (không commit video vào repo công khai), kèm `index.html` mục lục mở xem được ngay. Repo chỉ giữ công cụ,
  kịch bản và lời thoại.
- **An toàn:** chỉ dữ liệu giả. Video ERP là **nội bộ** (có màn giá vốn cho Chủ), ghi "Nội bộ" ở thẻ mở đầu, không đăng công khai. Video Shop
  đăng công khai được.

## 2. Danh sách phần (mỗi phần một quy trình đầu-cuối)

| Mã | Phần | Người xem | Nội dung chính (bước) | Dài | Nguồn e2e tham khảo |
|---|---|---|---|---|---|
| S1 | Xem hàng và tìm món | Khách | trang chủ → danh mục → món → xem giá/kg, tồn 3 mức → tìm món | 2' | `shop_design_screens.py`, `shop_general_rules.py` |
| S2 | Đặt hàng và thanh toán | Khách | thêm giỏ (0,5 kg) → giỏ → mã giảm giá → form đặt (tên, SĐT, địa chỉ, ô nhớ người nhận) → chọn thanh toán → cổng | 3' | `shop_full_flow.py`, `shop_payment_choice.py`, `shop_saved_recipients.py` |
| S3 | Tra cứu đơn | Khách | trang đơn → nhập mã đơn + SĐT → xem trạng thái, thanh toán tiếp | 1'30 | `shop_full_flow.py` |
| S4 | Cài app Cá Về lên điện thoại | Khách | thanh "Cài đặt" → iPhone Safari (Chia sẻ → Thêm vào MH chính) → Android Chrome | 2' | `shop_install_app.py` (quay sau khi LD-7 lên) |
| S5 | Chính sách, Góc bếp, liên hệ | Khách | chân trang → đổi trả, giao hàng, quyền riêng tư → Góc bếp → nhắn Zalo | 1'30 | `shop_content_pages.py`, `shop_footer_consent.py` |
| E1 | Đăng nhập và Tổng quan | Mọi nhân viên | đăng nhập → menu theo vai → Tổng quan → tài khoản, đổi mật khẩu | 2' | `shop_erp_flow.py` |
| E2 | Nhập lô tại cảng (Mua hàng) | Chủ, Quản lý | nhà cung cấp → phiếu mua → dòng lô (kg, giá vốn, hạn) → nhận hàng | 3' | `shop_erp_flow.py` |
| E3 | Kho & lô, kiểm kê, hàng hoàn | Chủ, NV kho | tồn theo lô, hạn dùng (FEFO) → kiểm kê → hàng hoàn | 3' | `shop_erp_flow.py` |
| E4 | Danh mục & giá | Chủ | món, ảnh, nhóm → đặt giá bán → ưu đãi → tải/nhập Excel | 3' | `shop_erp_flow.py` |
| E5 | Mã giảm giá | Chủ | tạo mã, giới hạn, ngày → xem lượt dùng → tắt mã | 2' | `shop_full_flow.py` |
| E6 | Đơn & tiền | Chủ, Quản lý, CSKH | danh sách đơn, lọc → chi tiết đơn → hàng chờ thanh toán → huỷ đơn có lý do | 3' | `shop_erp_flow.py` |
| E7 | Gọi xác nhận đơn | NV gọi xác nhận | hàng gọi → kịch bản gọi → ghi kết quả → đơn sang giao | 2'30 | `shop_erp_flow.py` |
| E8 | Giao hàng | Quản lý, NV giao | phân việc giao → in tem → quét mã tem → "Việc giao của tôi" trên điện thoại → giao xong | 3' | `shop_erp_flow.py` |
| E9 | Hoàn tiền chờ chuyển | Chủ, Quản lý | đơn huỷ sau khi trả → hoàn tiền chờ chuyển → đánh dấu đã chuyển | 2' | `shop_erp_flow.py` |
| E10 | Khách hàng | Chủ, CSKH | tìm khách theo SĐT → lịch sử đơn → che dữ liệu theo quyền | 1'30 | `shop_erp_flow.py` |
| E11 | Nhân sự và phân quyền | Chủ | thêm nhân viên → gán vai → phạm vi dữ liệu → khoá tài khoản | 2'30 | `shop_erp_flow.py` |
| S6, E12 | Hot deal, giá khuyến mãi, Tươi sống/Cấp đông/Ngâm tương | Khách, Chủ | quay **sau khi** đợt danh mục Shop (CR-1…CR-13) lên production | 2' + 3' | hồ sơ `2026-12-12-shop-category-rename` |

## 3. Lô việc

| Lô | Việc | Vai | Phụ thuộc |
|---|---|---|---|
| V0 | Công cụ `scripts/guide_video/` (bộ máy chủ video cổng riêng, quay, giọng đọc, zoom, phụ đề, thẻ, mục lục) + quay S1 làm mẫu | dev Gemini | — |
| V1 | S1–S3, S5 | dev Gemini | V0 |
| V2 | E1–E6 | dev Gemini | V0 |
| V3 | E7–E11 | dev Gemini | V0 |
| V4 | S4 (sau LD-7), S6 + E12 (sau CR) | dev Gemini | LD-7, CR |
| VQ | Điều phối xem từng video: tiếng khớp hình, zoom đúng chỗ, không lộ giá vốn ngoài video nội bộ, không dữ liệu thật | điều phối | V1–V4 |
