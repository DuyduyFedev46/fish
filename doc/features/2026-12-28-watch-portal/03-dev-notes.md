# Ghi chú phát triển (BE Lô 1) — Cổng chỉ xem cho đội trực osin (S4, S10)

```mermaid
flowchart TD
  A["Đội trực osin gọi cổng chỉ xem"] --> B{"Quá giới hạn tần suất theo IP?"}
  B -- "quá 60 lần mỗi phút" --> T["Trả lỗi quá nhanh, dừng trước khi kiểm mã"]
  B -- "chưa quá" --> C{"Mã chỉ xem và môi trường hợp lệ?"}
  C -- "sai hoặc cổng đang tắt" --> U["Trả từ chối thống nhất, ghi cảnh báo không lộ mã"]
  C -- "đúng" --> D{"Phương thức chỉ đọc?"}
  D -- "không phải chỉ đọc" --> M["Từ chối thao tác sửa dữ liệu"]
  D -- "đúng chỉ đọc" --> E["Đọc các bảng có chỉ mục theo danh sách trường cho phép"]
  E --> F{"Kết quả đọc trọn vẹn?"}
  F -- "trọn vẹn" --> G["Trả dữ liệu đã lọc sạch giá vốn và thông tin khách"]
  F -- "vượt trần hoặc lỗi cơ sở dữ liệu" --> H["Đánh dấu chưa trọn vẹn hoặc báo tạm không đọc được"]
```

## 1. Phạm vi đã thực hiện (Lô 1 — BE: S4-AC1..AC6, S10 phần máy chủ, bổ sung CV-1)

Làm theo đúng hợp đồng `osin.portal/v1` ở `02b-tech-design.md` (§1–§9), bảng mặc định câu hỏi mở Q1–Q6 (§10), bảng giao việc `02c-giao-viec.md` mục **Lô 1**, và bổ sung nối mốc chạy bước gọi xác nhận trong `internal_tick.py` (CV-1).

### File mới và file đã sửa

- **App mới `backend/apps/osin_portal/`** (không model, không migration riêng):
  - `__init__.py`, `apps.py`, `README.md`
  - `auth.py`: `PortalUnauthorized` (401 thống nhất `{"detail": "Không có quyền.", "code": "unauthorized"}`), `OsinPortalIpThrottle` (`osin_portal_ip`, mặc định `60/min`), `hash_portal_key`, `configured_portal_env`, `configured_key_hashes` (tối đa 2 băm SHA-256 hex để xoay mã), `portal_key_ok` (so hằng thời gian mọi băm cấu hình bằng `hmac.compare_digest`, kiểm định dạng `Bearer <40..100 ký tự base64url>`).
  - `views.py`: `OsinPortalView` (`NoStoreMixin`, `authentication_classes = []`, `permission_classes = [AllowAny]`, `renderer_classes = [JSONRenderer]`), bọc giao dịch chỉ đọc (`SET TRANSACTION READ ONLY` + `SET LOCAL statement_timeout = '800ms'` trên PostgreSQL) cho 4 view đọc chứng từ; lỗi `DatabaseError` trả `503` với `complete: false, items: []`.
  - `builders.py`: 6 hàm dựng dict thủ công theo danh sách trường cho phép (`build_health`, `build_payment_mismatches`, `build_holding_orders`, `build_call_tasks`, `build_ordering_pause`, `build_release`); 3 view chưa làm (`reported_paid`, `checkout_errors`, `bank_feed`) trả `501` với `complete: false, items: []`.
  - `heartbeat.py`: `mark_job_run`, `last_job_run` ghi/đọc mốc ISO 8601 UTC trong cache dùng chung (TTL 7 ngày), nuốt mọi ngoại lệ cache để không ảnh hưởng job chính.
  - `management/commands/issue_osin_portal_key.py` (+ `__init__.py`): sinh `secrets.token_urlsafe(32)` và băm SHA-256 trên máy vận hành, `requires_system_checks = []` (không cần DB, không ghi file, không ghi log).
  - `tests/`: `test_auth.py`, `test_views.py`, `test_forbidden_data.py`, `test_commands.py` (29 test bao phủ S4-AC1..AC6, S10, CV-1, lưới quét khoá + chuỗi giả PII/giá vốn, `assertNumQueries` chống N+1).
- **Tách hàm kiểm sức khoẻ job dùng chung (02b §3.1a)**:
  - Mới `backend/apps/sales/orders/job_health.py` (`stale_booked_order_count`), nối lại trong `backend/apps/sales/management/commands/check_ttl_job_health.py` (giữ nguyên logger, thông điệp, exit code).
  - Mới `backend/apps/delivery/confirmation/job_health.py` (`stale_confirmation_task_counts`), nối lại trong `backend/apps/delivery/management/commands/check_confirmation_job_health.py` (giữ nguyên logger, thông điệp, exit code).
- **Nối mốc chạy job (`mark_job_run`)**:
  - `backend/apps/sales/orders/services.py`: gọi `mark_job_run("ttl_job")` ở cuối `cancel_unpaid_expired`.
  - `backend/apps/delivery/management/commands/process_confirmation_deadlines.py`: gọi `mark_job_run("confirmation_job")` ở cuối `handle`.
  - `backend/apps/sales/orders/internal_tick.py` (bổ sung sau khi CV-1 gộp `main`): gọi `mark_job_run("confirmation_job")` khi bước quét hạn gọi xác nhận hoàn tất không lỗi, giữ nguyên thứ tự bước và thân trả về.
- **Chỉ mục cơ sở dữ liệu (02b D7, §9 — chỉ thêm chỉ mục)**:
  - `backend/apps/sales/models/orders.py` (`SalesOrder`: `(status, booked_expires_at)`), `backend/apps/sales/models/refunds.py` (`Refund`: `(status)`), migration `backend/apps/sales/migrations/0028_osin_portal_indexes.py`.
  - `backend/apps/delivery/models.py` (`DeliveryNote`: `(status)`), migration `backend/apps/delivery/migrations/0012_deliverynote_status_index.py`.
- **Cấu hình, định tuyến, chính sách AI và tài liệu**:
  - `backend/config/settings.py`: đăng ký `apps.osin_portal`, khoá throttle `osin_portal_ip` (`60/min`), nhóm biến `OSIN_PORTAL_*`, `APP_VERSION`, `SHOP_EXPECTED_VERSION`.
  - `backend/config/api_urls.py`: `re_path(r"^osin/v1/(?P<view_name>[a-z_]{1,40})/?$", OsinPortalView.as_view(), name="osin-portal")` trước `include(router.urls)`.
  - `backend/apps/ai/policy/rules.py`: thêm `"/api/osin/"` vào `FORBIDDEN_PREFIXES`.
  - `backend/README.md`: thêm dòng `osin_portal` vào bảng sơ đồ module.
  - `doc/ops/moi-truong.md`: thêm mục runbook "Cổng chỉ xem cho đội trực osin" và bước `SHOP_RELEASE_VERSION=<phiên_bản> node scripts/write-version.mjs` + lệnh `curl` kiểm `Cache-Control` của `/version.json`.

## 2. Endpoint mới & JSON mẫu thực tế

Route: `GET /api/osin/v1/<view_name>` (nhận cả có và không có `/` cuối), header `Authorization: Bearer <mã chỉ xem>`, trả `Cache-Control: no-store`.

### `GET /api/osin/v1/health`

```json
{
  "schema": "osin.portal/v1",
  "view": "health",
  "env": "staging",
  "generated_at": "2026-12-28T08:00:00Z",
  "complete": true,
  "items": [],
  "ok": true,
  "app_version": "api:v36",
  "checks": {
    "db": true,
    "ttl_job_last_run_at": "2026-12-28T07:50:00Z",
    "confirmation_job_last_run_at": "2026-12-28T07:50:01Z",
    "payment_adapter_ok": true,
    "last_backup_at": null
  }
}
```

### `GET /api/osin/v1/payment_mismatches`

```json
{
  "schema": "osin.portal/v1",
  "view": "payment_mismatches",
  "env": "staging",
  "generated_at": "2026-12-28T08:00:00Z",
  "complete": true,
  "items": [
    {
      "order_code": "SO261228-PM0001",
      "kind": "short",
      "expected_amount": "300000",
      "received_amount": "120000",
      "received_at": "2026-12-28T07:50:00Z",
      "order_state": "BOOKED",
      "hold_expires_at": "2026-12-28T08:20:00Z"
    }
  ]
}
```

### `GET /api/osin/v1/holding_orders`

```json
{
  "schema": "osin.portal/v1",
  "view": "holding_orders",
  "env": "staging",
  "generated_at": "2026-12-28T08:00:00Z",
  "complete": true,
  "items": [
    {
      "order_code": "SO261228-HO0001",
      "created_at": "2026-12-28T07:50:00Z",
      "hold_expires_at": "2026-12-28T08:20:00Z",
      "payment_started_at": "2026-12-28T07:55:00Z",
      "amount": "150000",
      "stock_released": false
    }
  ]
}
```

### `GET /api/osin/v1/call_tasks`

```json
{
  "schema": "osin.portal/v1",
  "view": "call_tasks",
  "env": "staging",
  "generated_at": "2026-12-28T08:00:00Z",
  "complete": true,
  "items": [
    {
      "order_code": "SO261228-CT0002",
      "kind": "confirm",
      "since": "2026-12-28T07:40:00Z",
      "due_at": "2026-12-28T08:05:00Z",
      "assigned_role": "customer_service"
    }
  ]
}
```

### `GET /api/osin/v1/ordering_pause` & `GET /api/osin/v1/release`

```json
{
  "schema": "osin.portal/v1",
  "view": "ordering_pause",
  "env": "staging",
  "generated_at": "2026-12-28T08:00:00Z",
  "complete": true,
  "items": [],
  "paused": true,
  "since": "2026-12-28T07:30:00Z",
  "reason": "PAYMENT_ISSUE",
  "by_staff_alias": "owner"
}
```

```json
{
  "schema": "osin.portal/v1",
  "view": "release",
  "env": "staging",
  "generated_at": "2026-12-28T08:00:00Z",
  "complete": true,
  "items": [],
  "backend_version": "api:v36",
  "frontend_version_expected": "shop-sha-01",
  "deploying": null,
  "started_at": null
}
```

## 3. Bất biến nghiệp vụ & bảo mật đã cài

- **Bất biến 1 (Không rò giá vốn)** và **Bất biến 9 (Không rò dữ liệu cá nhân khách/nhân viên)**: mọi view dùng `.only(...)` chỉ đọc đúng cột cần và dựng dict theo danh sách trường cho phép; lưới test quét đệ quy tập khoá `SCRUB_PII_KEYS ∪ COST_KEYS ∪ EXTRA_FORBIDDEN_KEYS` và quét chuỗi giả trên toàn bộ thân trả về.
- **Tách quyền tuyệt đối**: `authentication_classes = []`, token nhân viên đủ 5 Group (`owner`, `manager`, `warehouse_staff`, `delivery_staff`, `customer_service`) không vào được cổng, và mã cổng không vào được API ERP/nội bộ.
- **Chống lộ sự tồn tại của view & chống dò mã**: throttle `60/min` theo IP chạy trước kiểm mã; sai mã trả cùng một thân 401 cho mọi tên view và mọi phương thức HTTP; log 401 không ghi mã, header hay IP.
- **Chỉ đọc & an toàn hiệu năng (BR-BH-03/04, OS-1 BR-BH-37, OS-2)**: chỉ mở `GET` (phương thức khác trả `405`); trên PostgreSQL chạy `SET TRANSACTION READ ONLY` ở giao dịch cấp cao nhất (tránh làm khoá giao dịch bao ngoài của `TestCase` khi chạy savepoint trên CI PostgreSQL 16) kèm `SET LOCAL statement_timeout = '800ms'`; trần `200` dòng, số câu SQL cố định O(1) không phụ thuộc số dòng.

## 4. Lệch thiết kế

- **Không có lệch thiết kế** so với `02b-tech-design.md` (§1–§10, áp dụng mặc định cho Q1–Q6).
- Bổ sung duy nhất theo chỉ đạo điều phối viên cho thay đổi mới gộp `main` ngày 28/12 (CV-1): `PeriodicTickInternalView` trong `backend/apps/sales/orders/internal_tick.py` gọi thêm `mark_job_run("confirmation_job")` ngay khi bước quét hạn gọi xác nhận hoàn tất không lỗi, để `health.checks.confirmation_job_last_run_at` phản ánh đúng nhịp 10 phút trên Cloud Run.

## 5. Điều còn nợ / bước tiếp theo

- **Lô 2 (FE Shop)**: script `frontend/scripts/write-version.mjs` và cấu hình header `Cache-Control` cho `/version.json` trên Firebase Hosting (đã ghi sẵn bước gọi vào runbook `doc/ops/moi-truong.md`).
- **Ba view trả 501 ở lát này**: `reported_paid` (chờ S6), `checkout_errors` (chờ S7), `bank_feed` (chờ chốt Q6 với Lộc); `health.checks.last_backup_at` để `null` tới S13.

## Lô 3 nhỏ: adapter /health

- **Bối cảnh (S4 — `health.checks.payment_adapter_ok`)**: Trên tên miền `*.run.app`, Google Frontend chặn đường dẫn `/healthz` (trả trang 404 của Google trước khi yêu cầu tới container), trong khi adapter trước đó chỉ mở `GET /healthz` (`adapter/app/main.py:63`).
- **File đã sửa / thêm**:
  - `adapter/app/main.py`: gắn thêm route `@app.get("/health")` dùng chung hàm `healthz()` với `@app.get("/healthz")` (không lặp logic, giữ nguyên `/healthz` cho probe nội bộ Cloud Run).
  - `adapter/tests/test_health.py` (mới): 3 test cho `GET /health` (`200`), `GET /healthz` giữ nguyên và khớp thân với `/health`, và ca ngoài đường thuận `POST /health` (`405`).
- **Endpoint mới & JSON mẫu**:
  - `GET /health` → HTTP `200`:
    ```json
    {"status": "ok"}
    ```
- **Migration & rule nghiệp vụ**: Không có migration, không thêm thư viện, không đổi rule `BR-*`, không đụng dữ liệu khách hay giá vốn.
- **Lưu ý vận hành còn lại**: Khi triển khai `cangca-api-staging` / `cangca-api` gọi qua tên miền `*.run.app`, đặt `OSIN_PORTAL_ADAPTER_HEALTHZ_URL` trỏ vào đường dẫn `/health` của dịch vụ adapter sau khi adapter bản mới lên môi trường tương ứng.
