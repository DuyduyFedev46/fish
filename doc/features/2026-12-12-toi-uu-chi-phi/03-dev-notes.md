# Dev notes — Tối ưu chi phí hạ tầng (phương án F1)

```mermaid
flowchart TD
  A["Bộ lập lịch gọi máy chủ mỗi 10 đến 15 phút"] --> B{"Khoá nội bộ khớp?"}
  B -- "không có hoặc sai" --> C["Từ chối truy cập"]
  B -- "đúng khoá" --> D["Quét đơn giữ chỗ đã quá hạn thanh toán"]
  D --> E["Tự huỷ đơn quá hạn, nhả hàng và mã giảm giá"]
  E --> F["Trả về số đơn đã huỷ, giữ ấm máy chủ và cơ sở dữ liệu"]
```

## BE (TICK-01 — Endpoint nội bộ chạy việc định kỳ)

**Lệch thiết kế:** không có.

### File
- Mới:
  - `backend/apps/sales/orders/internal_tick.py` (`PeriodicTickInternalView`).
  - `backend/apps/sales/orders/tests/test_internal_tick.py` (8 ca kiểm thử TDD phủ xác thực khoá, huỷ đơn quá TTL, tính luỹ đẳng, chặn phương thức khác POST, không rò dữ liệu cá nhân/giá vốn).
- Sửa:
  - `backend/apps/sales/payments/internal_api.py` (tách `check_internal_token(request)` dùng chung từ `_token_ok` và nhánh trả `401` của `_handle_payment_ipn`, giữ nguyên hoàn toàn hành vi cũ).
  - `backend/config/api_urls.py` (thêm import `PeriodicTickInternalView` và 1 dòng route `internal/jobs/periodic-tick/`).

### Endpoint mới & JSON mẫu
- `POST /api/internal/jobs/periodic-tick/`
  - `authentication_classes = []`, `permission_classes = [AllowAny]` (tự xác thực bằng khoá dịch vụ nội bộ, không đi qua token người dùng ERP, tiền tố `/api/internal/` đã nằm sẵn trong `FORBIDDEN_PREFIXES` của AI).
  - Header bắt buộc: `X-Internal-Token: <INTERNAL_SERVICE_TOKEN>`.
  - Phản hồi khi đúng khoá (`200 OK`):
    ```json
    {"ok": true, "cancelled": 2}
    ```
    *(Gọi lại ngay sau đó trả `{"ok": true, "cancelled": 0}` — luỹ đẳng; tuyệt đối không chứa mã đơn, tên, SĐT, địa chỉ hay giá vốn).*
  - Phản hồi khi thiếu khoá, sai khoá hoặc máy chủ chưa cấu hình `INTERNAL_SERVICE_TOKEN` (`401 Unauthorized`, giống hệt `SepayGatewayIpnInternalView`):
    ```json
    {"detail": "Sai service token."}
    ```
  - Phản hồi khi gọi `GET` / `PUT` / `PATCH` / `DELETE` (`405 Method Not Allowed`).

### Cách gọi từ Cloud Scheduler & biến môi trường cần có (ghi chú cho `doc/ops/moi-truong.md`)
- **Biến môi trường trên Cloud Run Service (`cangca-api-staging` / `cangca-api`)**:
  - `INTERNAL_SERVICE_TOKEN`: bắt buộc phải gắn từ Secret Manager (biến này vốn đã có sẵn trên `cangca-api` và `cangca-api-staging` để nhận IPN từ `cangca-adapter`; nếu rỗng endpoint luôn trả `401`).
- **Cấu hình job trên Cloud Scheduler (`cangca-ttl-trigger`)**:
  - Lịch chạy: `*/15 * * * *` (hoặc `*/10 * * * *`), múi giờ `Asia/Ho_Chi_Minh`.
  - Target type: `HTTP`.
  - HTTP method: `POST`.
  - URL:
    - Staging: `https://<domain-cangca-api-staging>/api/internal/jobs/periodic-tick/`
    - Production: `https://cangca-api-675411800433.asia-southeast1.run.app/api/internal/jobs/periodic-tick/`
  - Headers:
    - `X-Internal-Token: <giá trị secret INTERNAL_SERVICE_TOKEN tương ứng môi trường>`
    - `Content-Type: application/json`
  - Ví dụ kiểm nhanh bằng `curl`:
    ```bash
    curl -sS -X POST "https://<api-host>/api/internal/jobs/periodic-tick/" \
      -H "X-Internal-Token: $INTERNAL_SERVICE_TOKEN"
    ```

### Migration
Không có.

### Rule & bất biến đã thực thi
- `BR-BH-03`, `BR-BH-04`: Tự huỷ đơn `BOOKED` quá `booked_expires_at` sang `AUTO_CANCELLED`, nhả tồn giữ chỗ trên lô và lượt mã giảm giá (`BR-DM-20`), ghi `AuditLog` với `actor=None`, đảm bảo luỹ đẳng (idempotent).
- Bất biến 1 & Bất biến 9: Phản hồi chỉ có 2 khoá `ok` và `cancelled`; log chỉ ghi số lượng đơn nguyên dương khi có đơn bị huỷ, không ghi payload, mã đơn hay thông tin cá nhân khách.

### Giả định & điều còn nợ
- Chưa sửa `doc/ops/moi-truong.md` theo đúng phân công trong spec (điều phối viên sẽ cập nhật bảng "Lịch chạy các job").
- Kiểm thử tương tranh trên PostgreSQL chạy trên GitHub Actions khi đẩy nhánh.
