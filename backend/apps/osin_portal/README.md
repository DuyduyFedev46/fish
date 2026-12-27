# `apps.osin_portal` — Cổng chỉ xem cho đội trực osin (S4, S10)

```mermaid
flowchart TD
  A["Đội trực osin gọi GET mỗi phút"] --> B{"Quá giới hạn tần suất?"}
  B -- "quá hạn" --> T["Từ chối tạm thời"]
  B -- "chưa" --> C{"Mã chỉ xem hợp lệ?"}
  C -- "sai hoặc cổng tắt" --> U["Từ chối, không lộ tên màn"]
  C -- "đúng" --> D{"Phương thức chỉ đọc?"}
  D -- "không phải GET" --> M["Từ chối thao tác ghi"]
  D -- "đúng GET" --> E["Đọc dữ liệu theo danh sách trường cho phép"]
  E --> F["Trả kết quả không có dữ liệu khách và giá vốn"]
```

Cổng máy-tới-máy theo hợp đồng `osin.portal/v1` (`doc/features/2026-12-28-watch-portal/02b-tech-design.md`).
Không có model riêng, không ghi dữ liệu, không nhận phiên đăng nhập hay token nhân viên ERP.

## Cấu trúc module

- `auth.py`: kiểm tra băm SHA-256 của mã chỉ xem (`OSIN_PORTAL_KEY_SHA256`, tối đa 2 băm để xoay mã), `PortalUnauthorized` (401 thống nhất), `OsinPortalIpThrottle` (`osin_portal_ip`, mặc định `60/min`).
- `views.py`: `OsinPortalView` (`GET /api/osin/v1/<view_name>`), giao dịch chỉ đọc với giới hạn thời gian truy vấn trên PostgreSQL, `Cache-Control: no-store`.
- `builders.py`: 6 hàm dựng theo danh sách trường cho phép (`health`, `payment_mismatches`, `holding_orders`, `call_tasks`, `ordering_pause`, `release`). Ba view chưa làm (`reported_paid`, `checkout_errors`, `bank_feed`) trả `501` với `complete: false`.
- `heartbeat.py`: `mark_job_run`, `last_job_run` ghi/đọc mốc chạy job nền trong cache dùng chung, nuốt lỗi cache để không ảnh hưởng job chính.
- `management/commands/issue_osin_portal_key.py`: sinh cặp mã gốc 256 bit và băm SHA-256 trên máy người vận hành (không ghi DB, không ghi file).
