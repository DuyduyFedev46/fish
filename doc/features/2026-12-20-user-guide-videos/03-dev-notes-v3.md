# Ghi chú phát triển lô V3 — Video hướng dẫn ERP (E7, E8, E8B, E9, E10, E11)

```mermaid
flowchart TD
  A["Đối chiếu màn thật trên vận hành và dữ liệu giả"] --> B["Viết sáu kịch bản nội bộ E7 tới E11"]
  B --> C["Chạy thử trên cụm máy chủ riêng cổng 85"]
  C --> D["Soi khung hình và chỉnh góc phóng cận"]
  D --> E["Quay chính thức bằng giọng Google Dịch"]
  E --> F{"Kiểm tra hình và tiếng đạt?"}
  F -- "chưa đạt" --> D
  F -- "đạt" --> G["Lưu ghi chú và bàn giao video"]
```

## 1. Phạm vi đã thực hiện

- Tác giả kịch bản và lời thoại cho 6 video hướng dẫn nội bộ (`internal=True`, xưng `"anh chị"`, câu thoại `≤ 20 từ`, dữ liệu giả `seed_qa`, số điện thoại dải `0900000xxx`, không đọc và không phóng cận giá vốn):
  1. `scripts/guide_video/sessions/e7_confirmation.py` (`E7` — Gọi xác nhận đơn, `qa_cs1`, `desktop`)
  2. `scripts/guide_video/sessions/e8_deliveries.py` (`E8` — Giao hàng: phân việc, in tem, quét mã tem, `qa_manager`, `desktop`)
  3. `scripts/guide_video/sessions/e8b_my_deliveries.py` (`E8B` — Việc giao của tôi trên điện thoại, `qa_courier1`, `mobile`)
  4. `scripts/guide_video/sessions/e9_pending_refunds.py` (`E9` — Hoàn tiền chờ chuyển, `qa_owner`, `desktop`)
  5. `scripts/guide_video/sessions/e10_customers.py` (`E10` — Khách hàng, `qa_owner`, `desktop`)
  6. `scripts/guide_video/sessions/e11_staff_permissions.py` (`E11` — Nhân sự và phân quyền, `qa_owner`, `desktop`)
- Bảng tổng hợp bước và lời thoại: `doc/features/2026-12-20-user-guide-videos/01-script-v3.md`.

## 2. Tinh chỉnh giao diện và góc zoom từ kiểm chứng khung hình

- **Tách `E8` thành `E8` (máy tính) và `E8B` (điện thoại)** theo quyết định của điều phối viên để giữ nguyên DSL `Session`.
- **Tránh lọt cột giá vốn vào khung zoom ở `E9`**: trên màn chi tiết đơn `QA-SO-10` (đăng nhập `qa_owner`), bảng `Hàng & phân bổ lô` nằm ngay phía trên khối `Hoàn tiền`. Khi đặt `zoom=True` ở khối `Hoàn tiền`, khung phóng cận kẹp sát đáy trang sẽ làm lộ dòng `Giá vốn/kg`. Đã tắt `zoom` tại bước khoanh vùng khối `Hoàn tiền` ở trang chi tiết đơn và chỉ bật `zoom` ở danh sách đơn, hàng đợi hoàn tiền và hộp xác nhận hoàn tiền (nơi không có cột giá vốn).
- **Tránh xén chữ ngang trên khung `mobile` (`390×844`) ở `E8B`**: các hộp thoại toàn màn (`Báo giao thất bại`, `Xác nhận đã giao xong`) đã chiếm gần trọn bề ngang điện thoại nên tắt `zoom` ở bước mở/khoanh hộp thoại để không xén ký tự đầu dòng, giữ `zoom` ở các nút hành động và nhãn nhắc không thu thêm tiền.
- **Ổn định bộ chọn qua mốc nửa đêm ở `E8B`**: màn `Việc giao của tôi` lọc nhóm `Đã xong` theo ngày giờ Việt Nam hiện tại (`todayInVietnam()`), nên bước chờ sau khi giao xong dùng `[data-group='COMPLETED'] li:first-child` để chạy ổn định cả trước và sau 00:00.

## 3. API công cụ đã dùng (`file:line`)

- `scripts/guide_video/dsl.py:30` — `Session(code, title, audience, app, device, login, internal)`
- `scripts/guide_video/recorder.py:482` — `StepContext.say(text)`
- `scripts/guide_video/recorder.py:490` — `StepContext.goto(path, say=...)`
- `scripts/guide_video/recorder.py:515` — `StepContext.click(..., role=..., text=..., css=..., say=..., zoom=...)`
- `scripts/guide_video/recorder.py:565` — `StepContext.type(..., label=..., text=..., say=..., zoom=...)`
- `scripts/guide_video/recorder.py:753` — `StepContext.scroll(..., role=..., css=..., say=...)`
- `scripts/guide_video/recorder.py:826` — `StepContext.wait_for(..., text=..., css=...)`
- `scripts/guide_video/recorder.py:878` — `StepContext.highlight(..., role=..., label=..., text=..., css=..., say=..., zoom=...)`

## 4. Kết quả xuất video và kiểm chứng

*(Đang cập nhật thời lượng bản chính thức sau khi quay lại bằng bộ đọc Google Dịch `1.15x` trên cụm cổng `85`.)*
