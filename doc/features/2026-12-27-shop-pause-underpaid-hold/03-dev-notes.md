# Ghi chú phát triển — Tạm ngưng nhận đơn và giữ đơn chuyển thiếu

```mermaid
flowchart TD
  A["Khách đặt đơn hoặc job quét đơn hết giờ"] --> B{"Cửa hàng đang tạm ngưng?"}
  B -- "đang tạm ngưng" --> C["Từ chối đặt đơn mới, giữ nguyên đơn cũ"]
  B -- "đang mở" --> D["Tạo đơn và giữ chỗ hàng như bình thường"]
  A --> E{"Đơn hết giờ giữ chỗ có tiền về chưa?"}
  E -- "chưa có tiền" --> F["Tự huỷ và nhả hàng về kho"]
  E -- "đã nhận một phần tiền" --> G["Giữ hàng chờ Chủ hoặc Quản lý xử lý"]
  G --> H{"Khách bù đủ hay cửa hàng huỷ đơn?"}
  H -- "bù đủ và xác nhận" --> I["Chuyển đơn sang xử lý giao hàng"]
  H -- "huỷ đơn thiếu tiền" --> J["Nhả hàng và lập phiếu hoàn tiền chờ chi"]
```

> Hồ sơ: `doc/features/2026-12-27-shop-pause-underpaid-hold/` · Story: **OS-1, OS-2** · Thiết kế kỹ thuật: `02b-tech-design.md` (ĐÃ DUYỆT 27/12/2026, mọi câu hỏi mở §9 theo mặc định).

---

## Lô 1 — BE (`be-dev`, OS-1 & OS-2)

### 1. Kết quả kiểm chứng (trước / sau lô)

- **Số test trước lô (baseline):** `Ran 4342 tests in 273.314s — OK (skipped=19)`
- **Số test sau lô:** `Ran 4372 tests in 257.097s — OK (skipped=20)` (**+30 test mới**: 13 test ở `test_shop_ordering.py`, 15 test ở `test_underpaid_hold.py`, 1 test ở `test_requires.py`, 1 test ở `test_forbidden_prefixes.py`, cùng ca kiểm thứ tự lỗi `SHOP_PAUSED` trong `test_shop_create_error_order.py`; 1 test `skipUnless(postgresql)` cho ca đua khoá mức dòng chạy trên CI Postgres).
- **Kiểm tra migration:** `manage.py makemigrations --check --dry-run` → `No changes detected`.
- **Kiểm tra đặt tên, workspace AI & chốt chặn an toàn:**
  - `python3 scripts/check_naming.py` → `check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.`
  - `python3 scripts/sync_ai_workspace.py --check` → `sync_ai_workspace: OK - 0 file, 21 liên kết khớp .claude/.`
  - `python3 scripts/test_ai_guard.py` → `48/48 ca đúng, định dạng Claude và Antigravity đúng`.

### 2. File đã thêm / sửa

**File trong phạm vi `02c-giao-viec.md` Lô 1 (32 file tính cả file ghi chú này):**
- **Mới (11 file code/migration/test):**
  - `backend/apps/sales/models/shop_ordering.py`: model singleton `ShopOrderingStatus` (`pk=1`), `ShopPauseReason` (5 lý do chuẩn), permission `sales.pause_shop_ordering`, `CheckConstraint(id=1)`.
  - `backend/apps/sales/migrations/0026_shoporderingstatus.py`: tạo bảng `sales_shoporderingstatus` và ràng buộc `sales_shoporderingstatus_singleton_pk_1`.
  - `backend/apps/sales/migrations/0027_grant_pause_shop_ordering.py`: data migration tạo dòng `pk=1` (`is_paused=False`) và cấp `sales.pause_shop_ordering` cho 2 Group `owner`, `manager` (có hàm reverse gỡ quyền idempotent).
  - `backend/apps/sales/shop_ordering/__init__.py`, `services.py`, `serializers.py`, `api.py`, `README.md`: nghiệp vụ đọc trạng thái, `ensure_ordering_open`, `pause_shop_ordering`, `resume_shop_ordering` (khoá `select_for_update` trên `pk=1`, ghi `AuditLog`, idempotent `changed=False`), và 4 API view ERP/Shop.
  - `backend/apps/sales/shop_ordering/tests/__init__.py`, `test_shop_ordering.py`, `test_underpaid_hold.py`: 28 ca kiểm bao phủ toàn bộ 15 mục test bắt buộc của `02c` Lô 1.
- **Sửa (20 file code/doc/test theo `02c`):**
  - `backend/apps/sales/models/__init__.py`: re-export `ShopOrderingStatus`, `ShopPauseReason`.
  - `backend/apps/sales/orders/services.py`: kiểm `ensure_ordering_open()` 2 điểm trong `create_order` (sau đối chiếu `client_request_id` và cuối `transaction.atomic()` sau giữ chỗ FEFO); cập nhật `cancel_unpaid_expired` kiểm lại `has_received_payment(order, under_lock=True)` dưới `select_for_update` để giữ đơn có tiền; thêm `UNDERPAID_CANCEL_REASON_LABELS` và `cancel_underpaid_order` (nhả lô + nhả voucher + tạo `RefundTransaction` `PENDING` cho phần còn hoàn được của từng khoản `CONFIRMED`/`UNDERPAID`, luỹ đẳng theo `request_id`, chặn 409 `PAYMENT_DUPLICATE_WARNING`).
  - `backend/apps/sales/orders/api.py`: thêm `@action` `POST /api/sales/orders/{id}/cancel-underpaid/` (`required_perms=("sales.cancel_paid_order", "sales.create_refund")`), annotate `_has_countable_payment` trên queryset để tránh N+1 query.
  - `backend/apps/sales/orders/next_steps.py`: với đơn `BOOKED` đã nhận tiền, bỏ gợi ý `auto_cancel` và thêm bước `cancel_underpaid` cho người có đủ 2 quyền.
  - `backend/apps/sales/orders/serializers.py`: thêm `held_for_payment` vào `SalesOrderListSerializer` và `SalesOrderDetailSerializer`.
  - `backend/apps/sales/orders/shop_state.py`, `shop_labels.py`, `shop_api.py`: thêm trạng thái công khai `payment_short` (`"Đã nhận một phần tiền"`) khi đơn `BOOKED` đã hết giờ giữ chỗ nhưng có tiền về, trả thêm `paid_total` và `missing` (ẩn hoàn toàn dữ liệu cá nhân người nhận).
  - `backend/apps/sales/payments/services.py`: thêm `countable_payments_queryset`, `received_payment_exists`, `has_received_payment`, `is_order_held_for_payment`, `underpaid_held_orders`.
  - `backend/apps/sales/payments/serializers.py`: khối `order` ở hàng đợi đối soát thanh toán trả thêm `missing`, `reserved_until`, `held_for_payment`.
  - `backend/apps/content/site/services.py`: `get_public_site_info()` thêm khối `ordering: {"is_paused": ..., "paused_since": ...}`.
  - `backend/apps/delivery/attention_api.py`: thêm khối `underpaid_held` cho người có quyền `sales.confirm_payment_manual`, cập nhật điều kiện 403 khi user có bất kỳ 1 trong 3 quyền (`confirm_order`, `manage_delivery_status`, `confirm_payment_manual`).
  - `backend/apps/reports/dashboard_api.py`: `booked_soon` loại đơn đã có tiền về; `recent_orders` thêm `held_for_payment` (annotate `_has_countable_payment`, không tăng số câu SQL).
  - `backend/apps/sales/management/commands/check_ttl_job_health.py`: loại đơn đã có tiền về khỏi cảnh báo chết job TTL (`BR-BH-04`).
  - `backend/config/api_urls.py`: đăng ký 3 route ERP (`/api/sales/shop-ordering/`, `pause/`, `resume/`) và 1 route Shop (`/api/shop/ordering-status/`).
  - `backend/config/settings.py`: thêm `UNDERPAID_HOLD_ALERT_HOURS = int(os.environ.get("UNDERPAID_HOLD_ALERT_HOURS", "24"))`.
  - `backend/apps/sales/orders/tests/test_shop_create_error_order.py`: cập nhật docstring thứ tự kiểm tra và thêm ca kiểm `SHOP_PAUSED` đứng sau `client_request_id` replay, đứng trước kiểm đồng ý dữ liệu cá nhân và FEFO.
  - `backend/apps/sales/README.md`, `backend/apps/sales/payments/README.md`, `backend/README.md`: cập nhật bản đồ module.

**File bổ sung ngoài `02c` đã xin phép và được điều phối viên duyệt qua Orca (17 file):**
- Cập nhật 8 file test hiện hữu theo tập khoá mới (`ordering`, `underpaid_held`, `held_for_payment`, `missing`, `reserved_until`) và hành vi `BR-BH-03` mới (đơn `UNDERPAID` quá hạn không còn bị tự huỷ, đơn không tiền vẫn tự huỷ):
  1. `backend/apps/content/site/tests/test_site_info.py`
  2. `backend/apps/content/site/tests/test_site_info_shop.py`
  3. `backend/apps/delivery/tests/test_confirmation_operations.py`
  4. `backend/apps/delivery/tests/test_confirmation_routes.py`
  5. `backend/apps/reports/tests/test_p8_lo5_pnl_dashboard.py`
  6. `backend/apps/inventory/batches/tests/test_p8_lo5_qa_edges.py`
  7. `backend/apps/sales/orders/tests/test_s10_api.py`
  8. `backend/apps/sales/payments/tests/test_s12_payment_queue.py`
- Kỷ luật registry, phân quyền capabilities, nhãn quyền và chính sách AI (9 file):
  9. `backend/apps/ai/registry/tests/test_discipline.py`: tăng tổng số `@action` từ `33` lên `34` cho `cancel_underpaid`.
  10. `backend/apps/accounts/capabilities/registry.py`: khai `requires=("create_refund",)` cho việc `cancel_paid`.
  11. `backend/apps/accounts/capabilities/tests/test_requires.py`: thêm ca kiểm phụ thuộc `cancel_paid -> create_refund`.
  12. `backend/apps/ai/policy/rules.py`: thêm `"/api/sales/shop-ordering/"` vào `FORBIDDEN_PREFIXES` và `"held_for_payment"` vào `SCRUB_PII_KEYS`.
  13. `backend/apps/ai/registry/tests/test_forbidden_prefixes.py`: thêm ca kiểm chặn trợ lý AI gọi `/api/sales/shop-ordering/`.
  14. `backend/apps/accounts/auth/services.py`: thêm nhãn `CAPABILITY_LABELS["sales.pause_shop_ordering"] = "Tạm ngưng và mở lại nhận đơn Shop"`.
  15. `backend/apps/accounts/auth/tests/test_s47_me_labels.py`: cập nhật tập quyền kỳ vọng của nhóm `manager` có thêm `sales.pause_shop_ordering` (khớp bảng §1.5 trong `doc/business-process-spec.md`).
  16. `backend/apps/sales/orders/tests/test_privacy_consent.py`: thêm `"ShopOrderingStatus"` vào tập model kiểm kê của app `sales`.
  17. `backend/apps/ai/registry/tests/snapshots/commands_index_snapshot.json`: thêm `"sales.salesorder.cancel_underpaid"`.

### 3. Migration & Quy tắc nghiệp vụ đã cài

- **Migration:**
  - `sales.0026_shoporderingstatus`: tạo bảng `sales_shoporderingstatus` (`id=1`, `is_paused`, `paused_at`, `paused_by`, `reason_code`, `note`, `resumed_at`, `resumed_by`, `updated_at`), permission `pause_shop_ordering`, và `CheckConstraint(id=1)`.
  - `sales.0027_grant_pause_shop_ordering`: `RunPython` idempotent tạo sẵn dòng `pk=1` (`is_paused=False`) và gán `sales.pause_shop_ordering` cho `owner` + `manager` (chạy `create_permissions` cho app `sales` trước khi tra `Permission`).
- **Quy tắc nghiệp vụ:**
  - **BR-BH-37 (OS-1):** Chủ hoặc Quản lý bật/tắt tạm ngưng nhận đơn Shop tức thì, ghi `AuditLog` (`SHOP_ORDERING_PAUSE`, `SHOP_ORDERING_RESUME`). Kiểm chặn 2 điểm trong `create_order` trả HTTP 503 `SHOP_PAUSED` sau bước phát lại `client_request_id`, không giữ lô, không tốn mã đơn, không chặn thanh toán/IPN của đơn đã tạo trước đó.
  - **BR-BH-03 sửa 27/12 & BR-BH-28 (OS-2):** Đơn `BOOKED` quá hạn `reserved_until` nhưng đã có giao dịch `CONFIRMED` hoặc `UNDERPAID` chưa gắn phiếu hoàn (`PENDING`/`COMPLETED`) thì **không** bị job TTL tự huỷ; giữ nguyên `qty_reserved`, đưa vào khối `underpaid_held` ở Cần chú ý, trạng thái tra đơn Shop chuyển sang `payment_short`. Chủ/Quản lý có thể xác nhận khi khách bù đủ hoặc gọi `cancel-underpaid` để huỷ đơn, nhả lô, nhả voucher và sinh phiếu hoàn `PENDING` cho từng khoản còn hoàn được.
  - **Bất biến 1 & 9:** Không lộ giá vốn (`unit_cost`, `landed_unit_cost`) và không lộ dữ liệu cá nhân khách (`name`, `phone`, `delivery_address`) ở `/api/shop/ordering-status/`, `/api/public/site-info/`, tra đơn công khai `payment_short`, hay khối `underpaid_held` của `/api/dashboard/attention/`. ERP `GET /api/sales/shop-ordering/` ẩn `paused_by` (`null`) với vai không có quyền `sales.pause_shop_ordering`.

### 4. Endpoint mới & Contract JSON mẫu (dữ liệu giả)

1. **`GET /api/shop/ordering-status/`** (công khai, `Cache-Control: no-store`, không trả lý do hay người thao tác):
   ```json
   {
     "is_paused": true,
     "paused_since": "2026-12-27T14:30:00Z"
   }
   ```
2. **`GET /api/sales/shop-ordering/`**, **`POST /api/sales/shop-ordering/pause/`**, **`POST /api/sales/shop-ordering/resume/`** (ERP):
   ```json
   {
     "is_paused": true,
     "paused_since": "2026-12-27T14:30:00Z",
     "reason_code": "OUT_OF_STOCK",
     "reason_label": "Hết hàng trong ngày",
     "note": "Chờ ghe sáng mai cập cảng",
     "paused_by": {"id": 1, "display_name": "Chủ Vựa Giả Lập"},
     "updated_at": "2026-12-27T14:30:00Z",
     "can_toggle": true,
     "changed": true
   }
   ```
3. **`POST /api/shop/orders/` khi đang tạm ngưng** → HTTP `503`:
   ```json
   {
     "code": "SHOP_PAUSED",
     "detail": "Cửa hàng đang tạm ngưng nhận đơn trực tuyến. Vui lòng thử lại sau hoặc gọi hotline để được hỗ trợ.",
     "paused_since": "2026-12-27T14:30:00Z"
   }
   ```
4. **`POST /api/sales/orders/{id}/cancel-underpaid/`** (`owner`/`manager`, body `{"reason_code": "CUSTOMER_DECLINED_TOPUP", "note": "", "request_id": "550e8400-e29b-41d4-a716-446655440000"}`) → HTTP `200`:
   ```json
   {
     "order": {"id": 42, "order_code": "SO261227-102938", "status": "CANCELLED", "held_for_payment": false},
     "refunds": [
       {"id": 7, "payment": 15, "amount": 200000, "status": "PENDING"}
     ]
   }
   ```
5. **`GET /api/dashboard/attention/` — khối `underpaid_held`** (chỉ trả khi có `sales.confirm_payment_manual`):
   ```json
   {
     "count": 1,
     "alert_hours": 24,
     "items": [
       {
         "order_id": 42,
         "order_code": "SO261227-102938",
         "total_amount": 500000,
         "paid_total": 200000,
         "missing": 300000,
         "hold_expired_at": "2026-12-26T10:00:00Z",
         "last_payment_at": "2026-12-26T09:50:00Z",
         "has_duplicate_warning": false,
         "urgent": true
       }
     ]
   }
   ```
6. **`GET /api/shop/orders/{order_code}/` khi đơn thiếu tiền đã quá hạn giữ chỗ** → `state: "payment_short"`:
   ```json
   {
     "order_code": "SO261227-102938",
     "state": "payment_short",
     "state_label": "Đã nhận một phần tiền",
     "total_amount": 500000,
     "paid_total": 200000,
     "missing": 300000
   }
   ```

### 5. Lệch nhỏ đã duyệt & Lưu ý cho QA / Lô 3

1. **Cảnh báo khẩn quá 24 giờ ở `underpaid_held` (Q1 — điều phối viên đã duyệt):**
   - Giữ nguyên toàn bộ khoá trong `02b-tech-design.md` §4.5, đồng thời bổ sung `"alert_hours": 24` ở khối `underpaid_held` và `"urgent": bool` trên từng phần tử `items` (`true` khi thời gian kể từ `hold_expired_at` ≥ `UNDERPAID_HOLD_ALERT_HOURS`, tính sẵn ở máy chủ). Lô 3 FE ERP dùng trực tiếp hai khoá này.
2. **Phụ thuộc quyền `cancel_paid` → `create_refund` (điều phối viên đã duyệt):**
   - Action `cancel-underpaid` yêu cầu đồng thời `("sales.cancel_paid_order", "sales.create_refund")`. Để không bao giờ xảy ra lỗi giao diện bật nút huỷ nhưng bấm bị 403 vì thiếu quyền lập phiếu hoàn tiền, việc `cancel_paid` trong `backend/apps/accounts/capabilities/registry.py` đã khai `requires=("create_refund",)`.
   - **Nhắc QA kiểm thêm:** tạo/sửa một nhóm quyền tuỳ biến cố bật `cancel_paid` mà tắt `create_refund` để xác nhận ràng buộc phụ thuộc capabilities chặn/kéo theo đúng như thiết kế.
3. **Chính sách trợ lý AI (`apps/ai/policy/rules.py` — điều phối viên đã duyệt):**
   - Thêm `"/api/sales/shop-ordering/"` vào `FORBIDDEN_PREFIXES` (tạm ngưng/mở lại nhận đơn chỉ do Chủ/Quản lý bấm tay trên ERP). Action `cancel-underpaid` đã tự động rơi vào tầng xác nhận mức C vì hai quyền của nó nằm sẵn trong `FORCE_C_PERMS`.
   - Thêm `"held_for_payment"` vào `SCRUB_PII_KEYS` theo tiền lệ `PV-07` để đầu ra tóm tắt của `ai.orders_list` giữ nguyên kích thước dưới ngưỡng `AI_RESULT_MAX_CHARS = 3000`.

### 6. Việc còn lại

- Phần BE của Lô 1 (OS-1, OS-2) đã hoàn tất, không còn hạng mục nợ phía máy chủ.
- Lô 2 (FE Shop) và Lô 3 (FE ERP) ghép giao diện theo contract trên và chạy kiểm thử e2e trình duyệt ở bước QA.
