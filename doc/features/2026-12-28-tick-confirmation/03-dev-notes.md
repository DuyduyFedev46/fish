# Dev notes BE — Lịch 10 phút chạy luôn việc quá hạn gọi xác nhận (CV-1)

```mermaid
flowchart TD
  A["Bộ lập lịch gọi máy chủ mỗi 10 phút"] --> B{"Khoá dịch vụ nội bộ đúng?"}
  B -- "không có hoặc sai" --> C["Từ chối truy cập"]
  B -- "đúng khoá" --> D["Dọn đơn giữ chỗ đã quá hạn thanh toán"]
  D --> E["Quét phiếu gọi khách không nghe máy quá hạn để chuyển Quản lý"]
  E --> F{"Công tắc tự huỷ đang bật?"}
  F -- "đang tắt" --> G["Giữ nguyên các phiếu chờ Quản lý quyết"]
  F -- "đang bật" --> H["Tự huỷ đơn quá hạn quyết hoặc ghi nhận chặn nếu lô đã đóng"]
  E -- "gặp lỗi bất ngờ" --> I["Ghi nhận cờ lỗi và tên lớp lỗi, vẫn giữ kết quả dọn đơn giữ chỗ"]
  H -- "gặp lỗi bất ngờ" --> I
  G --> K["Trả về các bộ đếm và cờ trạng thái"]
  H --> K
  I --> K
```

## BE (CV-1 — Gộp quét hạn gọi xác nhận vào `periodic-tick`)

**Lệch thiết kế:** không có.

### Đã làm gì (File đã sửa & tạo mới)
- Mới:
  - `backend/apps/sales/orders/tests/test_internal_tick_confirmation.py`: 11 ca kiểm thử TDD (RED → GREEN) phủ đủ AC1–AC7:
    - **AC1**: chuyển `PENDING` quá cửa sổ không nghe máy sang `ESCALATED` (`UNREACHABLE`), bỏ qua phiếu còn trong cửa sổ, trả `escalated` kiểu `int`.
    - **AC2**: `CONFIRMATION_AUTO_CANCEL_ENABLED=False` không tự huỷ đơn `ESCALATED` quá hạn quyết, `auto_cancelled = 0`.
    - **AC3**: `CONFIRMATION_AUTO_CANCEL_ENABLED=True` tự huỷ đơn `ESCALATED` quá hạn quyết, hoàn tồn kho, lập phiếu hoàn `PENDING`, chuyển `REFUND_CALL`; khi lô đã `CLOSED` (`BR-LO-05`) thì chặn và trả `blocked = 1` kiểu `int`; phiếu vừa chuyển `ESCALATED` trong cùng lượt tick chưa bị tự huỷ ngay (dùng chung mốc `now`).
    - **AC4**: gọi tick hai lần liên tiếp luỹ đẳng (lần hai trả toàn bộ bộ đếm `0`, không sinh thêm `Refund` hay `AuditLog`).
    - **AC5**: `mock.patch` bước gọi xác nhận (`escalate_expired_windows` và `auto_cancel_overdue`) ném ngoại lệ chứa thông tin nhạy cảm giả → đơn giữ chỗ quá TTL vẫn bị huỷ, HTTP `200` kèm `confirmation_ok: false`, log `ERROR` chỉ ghi `type(exc).__name__`; bước TTL lỗi vẫn giữ nguyên hành vi cũ (không nuốt ngoại lệ).
    - **AC6**: khi cả 4 nhánh (huỷ TTL, chuyển Quản lý, tự huỷ, chặn do lô đóng) chạy trong một lượt, thân JSON và toàn bộ log chỉ có 6 khoá số đếm/cờ, tuyệt đối không chứa mã đơn, mã phiếu giao, tên, SĐT, địa chỉ hay giá vốn.
    - **AC7**: thiếu hoặc sai `X-Internal-Token` (kể cả gửi `Authorization: Token` của Chủ ERP) bị từ chối `401`, không bước nào chạy.
  - `doc/features/2026-12-28-tick-confirmation/03-dev-notes.md` (tài liệu này).
- Sửa:
  - `backend/apps/sales/orders/internal_tick.py`: sau `services.cancel_unpaid_expired()`, gọi `confirmation_services.escalate_expired_windows(now=now)` và `confirmation_services.auto_cancel_overdue(now=now)` (chung mốc `now = timezone.now()`) trong khối `try/except Exception`; khi lỗi đặt `confirmation_ok = False` và ghi `logger.error("Bước quét hạn gọi xác nhận gặp lỗi: %s", type(exc).__name__)`; mở rộng thân phản hồi thành 6 khoá chuẩn; cập nhật docstring ghi mã `CV-1` (28/12).
  - `backend/apps/sales/orders/tests/test_internal_tick.py`: chỉ cập nhật các assert kiểm tra nguyên thân JSON `200` sang cấu trúc 6 khoá mới.

### Endpoint & JSON mẫu
- `POST /api/internal/jobs/periodic-tick/` (giữ nguyên đường dẫn, phương thức và xác thực `X-Internal-Token`)
- Phản hồi `200 OK` (bình thường):
  ```json
  {
    "ok": true,
    "cancelled": 1,
    "escalated": 2,
    "auto_cancelled": 0,
    "blocked": 0,
    "confirmation_ok": true
  }
  ```
- Phản hồi `200 OK` (khi bước quét hạn gọi xác nhận ném ngoại lệ):
  ```json
  {
    "ok": true,
    "cancelled": 1,
    "escalated": 0,
    "auto_cancelled": 0,
    "blocked": 0,
    "confirmation_ok": false
  }
  ```
- Phản hồi `401 Unauthorized` (thiếu/sai `X-Internal-Token`):
  ```json
  {"detail": "Sai service token."}
  ```

### Hàm và API đã dùng (đối chiếu `file:line`)
- Trong repo:
  - `apps.sales.payments.internal_api.check_internal_token`: `backend/apps/sales/payments/internal_api.py:36`
  - `apps.sales.orders.services.cancel_unpaid_expired`: `backend/apps/sales/orders/services.py:696`
  - `apps.delivery.confirmation.services.escalate_expired_windows`: `backend/apps/delivery/confirmation/services.py:657`
  - `apps.delivery.confirmation.services.auto_cancel_overdue`: `backend/apps/delivery/confirmation/services.py:713`
  - `apps.delivery.confirmation.services.record_call` (dùng trong test): `backend/apps/delivery/confirmation/services.py:100`
  - `apps.sales.orders.services.create_order` (dùng trong test): `backend/apps/sales/orders/services.py:485`
  - `apps.sales.payments.services.confirm_payment` (dùng trong test): `backend/apps/sales/payments/services.py:134`
  - `apps.inventory.batches.services.create_batch` / `publish_batch` (dùng trong test): `backend/apps/inventory/batches/services.py:54`, `:146`
  - `apps.common.tests.fixtures.make_user` (dùng trong test): `backend/apps/common/tests/fixtures.py:17`
  - `apps.accounts.roles` (`OWNER`, `CUSTOMER_SERVICE`, dùng trong test): `backend/apps/accounts/roles.py:9`, `:13`
  - `apps.delivery.models.DeliveryNote` / `ConfirmationTask` (dùng trong test): `backend/apps/delivery/models.py:16`, `:90`
- Thư viện ngoài & chuẩn (trong `backend/.venv/lib/python3.11/site-packages/` & Python 3.11 stdlib):
  - `django.utils.timezone.now`: `django/utils/timezone.py:200`
  - `django.test.TestCase`: `django/test/testcases.py:1366`
  - `django.test.override_settings`: `django/test/utils.py:468`
  - `rest_framework.permissions.AllowAny`: `rest_framework/permissions.py:133`
  - `rest_framework.response.Response`: `rest_framework/response.py:14`
  - `rest_framework.views.APIView`: `rest_framework/views.py:105`
  - `rest_framework.authtoken.models.Token`: `rest_framework/authtoken/models.py:8`
  - `rest_framework.test.APIClient`: `rest_framework/test.py:267`
  - `unittest.mock.patch`: `unittest/mock.py:1695`

### Migration
Không có.

### Rule nghiệp vụ & bất biến đã thực thi
- `BR-BH-03`, `BR-BH-04`, `BR-DM-20`: Giữ nguyên bước tự huỷ đơn giữ chỗ quá TTL, nhả giữ chỗ lô và lượt voucher, luỹ đẳng.
- `CS-07`, `BR-GH-13`: Chuyển phiếu `PENDING` đã gọi không nghe máy và quá cửa sổ `CONFIRMATION_UNREACHABLE_WINDOW_MINUTES` sang `ESCALATED` (`UNREACHABLE`).
- `CS-08`, `BR-HT-10`, `BR-LO-05`: Tự kiểm cờ `CONFIRMATION_AUTO_CANCEL_ENABLED`; khi bật, tự huỷ đơn `ESCALATED` quá hạn `CONFIRMATION_MANAGER_DECISION_MINUTES` (hoặc đánh dấu chặn `BR-LO-05` nếu lô đã đóng).
- Bất biến 1 & Bất biến 9: Không trả và không ghi log mã đơn, mã phiếu giao, tên, SĐT, địa chỉ khách hay giá vốn; khi bước gọi xác nhận lỗi chỉ ghi `type(exc).__name__` (không dùng `logger.exception` hay `str(exc)`).

### Cổng kiểm chứng
- `cd backend && DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py collectstatic --noinput`:
  `0 static files copied to '.../backend/staticfiles', 154 unmodified, 403 post-processed.`
- `cd backend && DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py test --parallel 1`:
  `Ran 4383 tests in 277.800s — OK (skipped=20)`
- `cd backend && DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py makemigrations --check --dry-run`:
  `No changes detected`
- `python3 scripts/check_naming.py`:
  `check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.`
- `python3 scripts/sync_ai_workspace.py --check`:
  `sync_ai_workspace: OK - 0 file, 21 liên kết khớp .claude/.`
- `python3 scripts/test_ai_guard.py`:
  `48/48 ca đúng, định dạng Claude và Antigravity đúng`

### Giả định & điều còn nợ
- Giả định: không có.
- Điều còn nợ: không có (kiểm thử tương tranh PostgreSQL chạy trên GitHub Actions khi điều phối viên đẩy nhánh).
