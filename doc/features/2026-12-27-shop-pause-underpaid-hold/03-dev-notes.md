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

## Lô 2 — FE Shop (`OS-1`, `OS-2`)

- **Vai:** `fe-dev` (`gemini-4-carbon`, mức `high`) · **Ngày:** 27/12/2026
- **Story / AC:** `OS-1-AC1`, `OS-1-AC3`, `OS-1-AC4`, `OS-1-AC8` (`BR-BH-37`); `OS-2` trang đơn `payment_short` (`BR-BH-03` sửa)
- **Lệch thiết kế:** Không có.

### 1. Hai file thêm ngoài danh sách gốc 02c (điều phối viên đã duyệt qua Orca `msg_e4a6274bf5e3`)

1. `frontend/features/checkout/components/OrderScreen.tsx`: chỉ thêm nhánh `screen === "payment_short"` điều hướng sang màn mới `PaymentShortView` (do `OrderScreen.tsx` là nơi điều phối toàn bộ `OrderScreenKey` sang các màn con).
2. `frontend/features/checkout/components/CheckoutScreen.module.css`: chỉ thêm lớp CSS cho màn tạm ngưng (`02b` §6.4 A) và thông báo lỗi hệ thống (`02b` §6.4 B), dùng toàn bộ token CSS sẵn có trong `globals.css`, không dùng inline style hay mã hex rời.

### 2. Quyết định nhỏ đã xác nhận với điều phối viên

- Trong `frontend/lib/types.ts`: ngoài `OrderState` thêm `"payment_short"` và kiểu lỗi `ShopPausedErrorData`, bổ sung hai trường tuỳ chọn `paid_total?: Money` và `missing?: Money` vào `OrderLookupResult` khớp contract `02b` §4.6.
- Trong `frontend/features/checkout/components/CheckoutScreen.tsx`: giữ nguyên nhánh mất kết nối mạng (`!(err instanceof ApiError)`) mở hộp thoại C4 ở đầu `handleSendError` để không ảnh hưởng kịch bản C4 của `shop_full_flow.py` (`BR-BH-27`); mọi `ApiError` có `status >= 500` không mang mã `SHOP_PAUSED` hoặc `SHOP_CLOSED` (500, 502, 503 khác, 504) hiển thị banner lỗi hệ thống `02b` §6.4 B (không chứa chữ `"tạm ngưng"`), giữ nguyên dữ liệu đã điền và giỏ hàng.
- Khi `SHOP_CLOSED` (thiếu chính sách quyền riêng tư đã đăng), giữ nguyên màn `EmptyState` cũ đúng `02b` §3.4 & §6.4 A.

### 3. Tóm tắt thay đổi theo file

- **Kiểu dữ liệu, API & mock trạng thái nhận đơn (`OS-1`):**
  - `frontend/features/site/types.ts`: thêm `OrderingStatusResponse` (`{ paused: boolean; paused_since: string | null }`) và trường tuỳ chọn `ordering?: OrderingStatusResponse` trên `SiteInfoResponse` (`02b` §2.3).
  - `frontend/features/site/api.ts`: thêm `getOrderingStatus()` gọi `GET /api/shop/ordering-status/` trực tiếp qua `apiFetch` (`cache: "no-store"`), tách hoàn toàn khỏi `siteInfoCache` 5 phút của `getSiteInfo()`; nhánh mock dùng điều kiện literal `process.env.NEXT_PUBLIC_USE_MOCK === "1"` + `import("./mock")` động để bản build thật cắt sạch seed.
  - `frontend/features/site/mock.ts`: thêm `ordering` vào `MOCK_SELLER_INFO`, hàm `mockOrderingStatus()`, `readMockOrderingStatus()`, `setMockOrderingPaused()` và gắn `window.__caveMock.setShopPaused(paused, pausedSince)` / `window.__caveMock.shopOrdering(...)` (lưu cờ ở `cangcaloc_mock_shop_ordering_v1`, không chứa dữ liệu khách).
- **Màn đặt hàng Shop (`OS-1-AC1`, `AC3`, `AC4`, `AC8`):**
  - `frontend/features/checkout/components/CheckoutScreen.tsx` & `CheckoutScreen.module.css`: gọi `getOrderingStatus()` song song với `getSiteInfo()` và `getPrivacyPolicy()` khi mở trang (lỗi `ordering-status` vẫn coi như đang mở theo `02b` §3.5); tách `SHOP_PAUSED` sang màn tạm ngưng mới có tiêu đề `"Cá Về tạm ngưng nhận đơn online"`, câu mô tả kèm hotline từ `pickHotline`, và 3 nút `"Gọi {hotline}"` · `"Thử lại"` · `"Xem giỏ"`; tách `5xx` không mã sang banner lỗi hệ thống `02b` §6.4 B.
- **Trang đơn thiếu tiền quá giờ (`OS-2`, `payment_short`):**
  - `frontend/lib/types.ts`: thêm `"payment_short"` vào `OrderState`, `ShopPausedErrorData`, và `paid_total?: Money`, `missing?: Money` vào `OrderLookupResult`.
  - `frontend/features/checkout/orderState.ts`: thêm `"payment_short"` vào `OrderScreenKey` và nhánh `case "payment_short"` trong `screenFor` trả `{ screen: "payment_short", banner: null, pollMs: POLL_SLOW_MS }` (30 giây); giữ nguyên `isPaymentScreen` (`false`) và `effectiveState` (chỉ đổi `awaiting_payment`).
  - `frontend/features/checkout/components/OrderStatusBadge.tsx`: thêm tông `"warn"` cho `payment_short`.
  - `frontend/features/checkout/components/PaymentShortView.tsx` & `PaymentShortView.module.css` (mới), gắn từ `OrderScreen.tsx`: hiện nhãn trạng thái `"Đã nhận một phần tiền"`, tiêu đề `"Cá Về đã nhận một phần tiền"`, câu mô tả `02b` §6.4 C kèm `{missing}` và `{hotline}`, bảng tổng tiền / đã nhận / còn thiếu, danh sách món `OrderLines`, nút gọi cửa hàng / tiếp tục mua và khối tra đơn khác; không có đồng hồ đếm ngược, không có mã QR hay tên cổng thanh toán, không có thông tin người nhận.
  - `frontend/lib/mock.ts`: thêm đơn mẫu `SO000000-MOCKB5` (tổng `720.000đ`, đã nhận `500.000đ`, thiếu `220.000đ`, quá hạn giữ hàng → `state = "payment_short"`), nhánh `SHOP_PAUSED` trong `mockCreateOrder` (sau bước trả đơn cũ theo `client_request_id`, kích hoạt qua `window.__caveMock.setShopPaused(true)` hoặc `#paused`) và nhánh `#server503` cho lỗi 503 không mã.
- **Test đơn vị & E2E:**
  - `frontend/scripts/test-order-state.mjs`: thêm 6 ca kiểm cho `payment_short` (`screenFor` không `result` / `result=success` / `result=cancel`, `isPaymentScreen === false`, `effectiveState` khi `remaining = 0`, `buildOrderTimeline === []`).
  - `frontend/e2e/shop_pause_underpaid_hold.py` (mới): kiểm 360 px và 1280 px ở cả hai chế độ — (1) phục vụ `frontend/out` (`USE_MOCK=0`) trên cổng ngẫu nhiên `127.0.0.1:0` kèm `route` theo contract `02b`, và (2) chạy trực tiếp với dev server `NEXT_PUBLIC_USE_MOCK=1` trên cổng riêng `3201`.

### 4. Số lượng test trước và sau Lô 2

| Bộ kiểm thử | Trước Lô 2 | Sau Lô 2 | Ghi chú |
|---|---|---|---|
| `frontend/scripts/test-order-state.mjs` | 101/101 đạt | 107/107 đạt | +6 ca cho `payment_short` |
| Toàn bộ `frontend/scripts/test-*.mjs` (14 file) | 945/945 đạt | 951/951 đạt | 0 lỗi |
| `frontend/e2e/shop_pause_underpaid_hold.py` (contract route, `USE_MOCK=0`) | — | 26/26 PASS | 360 px & 1280 px, 0 lỗi console, 0 rò PII |
| `frontend/e2e/shop_pause_underpaid_hold.py --mock-server` (dev server cổng `3201`) | — | 10/10 PASS | Đã chụp & soát 6 ảnh 360/1280 ngoài git |

> Không chạy `frontend/e2e/run_shop_e2e.py` (cổng `8000/3000/3100`) theo đúng chỉ dẫn giao việc để tránh đụng các lô đang chạy song song; phần này QA chạy sau khi gộp.

### 5. API trong repo và thư viện ngoài đã dùng (`file:line`)

- `frontend/lib/api.ts:32` — `apiFetch` (gọi `GET /api/shop/ordering-status/` với `cache: "no-store"`).
- `frontend/lib/format.ts:29,102` — `formatPriceVnd`, `formatTimeDayVn` (định dạng tiền VNĐ và giờ Việt Nam).
- `frontend/lib/phone.ts:16` — `pickHotline` (lấy hotline hợp lệ từ `site-info`).
- `frontend/components/shopLinks.ts:24` — `contactTarget` (chuẩn hoá đích `tel:` hoặc trang liên hệ).
- `frontend/components/ui/Banner.tsx:26` — `Banner` (`tone="crit"`, `live="assertive"`).
- `frontend/components/ui/Button.tsx:44` — `Button` (`primary`, `secondary`, `ghost`, `loading`).
- `frontend/components/ui/Icon.tsx:130` — `Icon` (`clock`, `phone`, `refresh`, `warning`, `copy`).
- `frontend/components/ui/Toast.tsx:51` — `useToast` (thông báo trạng thái khi sao chép mã đơn hoặc kiểm lại trạng thái tạm ngưng).
- `frontend/components/ui/cx.ts:4` — `cx` (ghép class CSS Module).
- `frontend/features/checkout/components/OrderLines.tsx:26` — `OrderLines` (danh sách món trong đơn trên `PaymentShortView`).
- `frontend/features/checkout/components/LookupForm.tsx:29` — `LookupForm` (khối `"Tra đơn khác"` trên `PaymentShortView`).
- `frontend/features/checkout/components/OrderStatusBadge.tsx:20` — `OrderStatusBadge` (nhãn trạng thái đơn tông `"warn"`).
- `frontend/node_modules/@types/react/index.d.ts:1883,1993,2045,2069,2077` — `useState`, `useRef`, `useEffect`, `useCallback`, `useMemo` (`react`).
- `frontend/node_modules/next/dist/client/components/navigation.d.ts:24,62` — `useSearchParams`, `useRouter` (`next/navigation`).
- `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/site-packages/playwright/sync_api/__init__.py:88` — `sync_playwright` (`playwright.sync_api`).

### 6. Bằng chứng cổng kiểm chứng (20 dòng cuối mỗi lệnh)

#### 6.1 `cd frontend && npm ci && npx tsc --noEmit && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build`

```text
Route (app)                                 Size  First Load JS
┌ ○ /                                    7.95 kB         144 kB
├ ○ /_not-found                            574 B         104 kB
├ ○ /about                               4.57 kB         141 kB
├ ○ /blog                                6.16 kB         150 kB
├ ○ /install-app                         5.57 kB         138 kB
├ ○ /pages                               5.39 kB         141 kB
├ ○ /shop                                7.86 kB         148 kB
├ ○ /shop/cart                           11.3 kB         152 kB
├ ○ /shop/checkout                       22.2 kB         161 kB
├ ○ /shop/item                           6.62 kB         143 kB
└ ○ /shop/orders                         13.8 kB         153 kB
+ First Load JS shared by all             103 kB
  ├ chunks/255-0e5ac6cd71b0e266.js       46.7 kB
  ├ chunks/4bd1b696-c023c6e3521b1417.js  54.2 kB
  └ other shared chunks (total)          2.06 kB


○  (Static)  prerendered as static content
```

#### 6.2 `cd frontend && node scripts/check-no-mock.mjs`

```text
check-no-mock: 4 file mock, 29 chuỗi seed, 76 file build (out/)
check-no-mock: XANH — không thấy seed mock nào trong bản build.
```

#### 6.3 `python3 scripts/check_naming.py`

```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemGroupModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
```

## Lô 3 — FE ERP (`OS-1`, `OS-2` — `BR-BH-37`, `BR-BH-03`, `BR-BH-28`)

### 1. Số lượng test trước và sau lô
- **Vitest trước lô:** `130 test files`, `1502 tests` PASS.
- **Vitest sau lô:** `130 test files`, `1515 tests` PASS (`+13` ca kiểm mới tại `erp-console/features/overview/view.test.ts` và `erp-console/features/orders/orderDetailModel.test.ts`).
- **Playwright E2E mới (`erp-console/e2e/shop_pause_underpaid_hold.py`):** chạy với máy chủ mock cổng riêng `3301` → `22/22 PASS`. Ảnh chụp 1280 px và 360 px lưu ngoài git tại `/tmp/osin-pause-erp-shots/` (`overview-open-owner-1280.png`, `pause-dialog-1280.png`, `overview-paused-owner-1280.png`, `overview-paused-staff-1280.png`, `overview-underpaid-held-1280.png`, `overview-underpaid-urgent-1280.png`, `payment-queue-held-1280.png`, `cancel-underpaid-409-1280.png`, `order-cancelled-underpaid-1280.png`, `overview-paused-held-360.png`).

### 2. Trang, thành phần và hàm API đã thêm / sửa
- **Tổng quan (`erp-console/features/overview/`):**
  - `types.ts`: bổ sung `ShopPauseReasonCode`, `ShopOrderingReason`, `ShopOrderingStatus`, `UnderpaidHeldItem` (kèm `urgent: boolean`), `UnderpaidHeldAttention` (kèm `alert_hours: number`), mở rộng `RecentOrder` có `held_for_payment?: boolean` (không đụng `shared/`).
  - `api.ts`: thêm `getShopOrderingStatus()`, `pauseShopOrdering(reasonCode)`, `resumeShopOrdering()` gọi `/api/sales/shop-ordering/` kèm nhánh mock.
  - `mock.ts`: thêm `mockShopOrdering` (phân quyền `owner`/`manager` `200`, `changed=false` khi bấm trùng trạng thái, 3 vai nhân viên `403`, chưa đăng nhập `401`, `paused_by=null` cho vai không quyền, `reason_code` lạ `400 SHOP_PAUSE_REASON_INVALID`), nối `underpaid_held` vào `mockAttention` cho người có `sales.confirm_payment_manual`.
  - `view.ts` (+ `view.test.ts`): thêm `shopOrderingBannerText`, `underpaidOverdueText`, `underpaidHeldRows`, dòng `underpaid_held` trong `attentionRows`, và tham số `heldForPayment` cho `orderLine`.
  - `components/ShopOrderingBanner.tsx` (mới): dải trạng thái nhận đơn Shop trên KPI Tổng quan + hộp thoại tạm ngưng (5 radio lý do cố định, không ô chữ tự do) / mở lại, xử lý `changed=false` và `403`.
  - `components/OverviewScreen.tsx`, `components/AttentionBlock.tsx`, `overview.module.css`, `README.md`: gắn `ShopOrderingBanner` phía trên KPI, vẽ danh sách tối đa 10 đơn dưới dòng đếm `underpaid_held`, truyền `held_for_payment` ở bảng Đơn hàng gần đây.
- **Đơn & tiền (`erp-console/features/orders/`):**
  - `types.ts`, `messages.ts`, `api.ts`: thêm `held_for_payment` trên `OrderListItem`, `OrderDetail`, `QueueOrderRef` (kèm `missing`, `reserved_until`); thêm `UnderpaidCancelReasonCode`, `CancelUnderpaidInput`, `CancelUnderpaidResult` và hàm `cancelUnderpaidOrder()` gọi `POST /api/sales/orders/{id}/cancel-underpaid/`.
  - `orderDetailModel.ts` (+ `orderDetailModel.test.ts`): `holdInfo` và `effectiveOrderStatus` nhận `heldForPayment` (giữ nguyên chip `BOOKED`, ô giữ chỗ hiện `"Quá giờ, đang chờ xử lý tiền thiếu"`); `orderActionPlan` thêm mục menu `cancel_underpaid` (`"Huỷ và hoàn phần đã trả"`, bỏ khoá `BLOCKED_CANCEL_BOOKED`); thêm `UNDERPAID_CANCEL_REASONS` và `underpaidOrderPaidTotal`.
  - `components/CancelUnderpaidModal.tsx` (mới): chọn 1 trong 4 lý do §4.4, ghi chú tuỳ chọn (≤ 200 ký tự, bắt `400 BR-GH-19`), `request_id` UUID sinh một lần chống bấm đúp, bắt `409 PAYMENT_DUPLICATE_WARNING` báo đối chiếu sao kê ở Hàng chờ thanh toán trước khi huỷ.
  - `components/OrdersScreen.tsx`, `components/OrderDetailScreen.tsx`, `components/PaymentQueueScreen.tsx`: truyền `held_for_payment`, nối hộp thoại `CancelUnderpaidModal`, hiển thị chip `"Đơn quá giờ, đang giữ"` + `"Thiếu {missing}"` ở Hàng chờ thanh toán.
  - `mock.ts`: bổ sung `held_for_payment`, `cancel-underpaid`, `mockUnderpaidHeldAttention`, `mockUnderpaidHeldRecentOrders` và helper E2E `ageUnderpaidOrder`, `cancelUnderpaidJson`.

### 3. Cập nhật contract đã áp dụng & quyết định nhỏ
- **Bổ sung contract `underpaid_held` (điều phối chốt với Lô 1 BE):** khối `underpaid_held` ở `/api/dashboard/attention/` giữ nguyên các khoá `02b` §4.5 và thêm `alert_hours: 24` ở cấp khối cùng `urgent: boolean` trên từng phần tử `items[]` (máy chủ tính khi quá 24 giờ kể từ `hold_expired_at`). FE dùng trực tiếp cờ `item.urgent` để hiển thị `"quá 24 giờ, cần xử lý ngay"`, **không tự tính ngưỡng** ở trình duyệt.
- **Thuật ngữ chuẩn ERP:** câu cảnh báo và nhãn nút trong `CancelUnderpaidModal` dùng đầy đủ `"phiếu hoàn tiền"` (`"Hàng giữ cho đơn sẽ được nhả. Hệ thống lập phiếu hoàn tiền {paid_total} chờ anh/chị chuyển trả."`, nút `"Huỷ và lập phiếu hoàn tiền"`) để khớp `doc/thuat-ngu-va-trang-thai.md` và cổng `shared/lib/noLabelCopies.test.ts` (`/phiếu hoàn(?! tiền)/i`).
- **Hàng chờ thanh toán:** chip `"Đơn quá giờ, đang giữ"` và `"Thiếu {missing}"` đặt ngay trong cột `Đơn` để giữ nguyên bộ 6 tiêu đề cột chuẩn của bảng Hàng chờ.
- **Lệch thiết kế:** không có.

---

## Sửa nhỏ sau QA (N1, N5) 28/12

- **Vai:** `fe-dev` (`gemini-4-carbon`, mức `high`) · **Story:** `OS-1`, `OS-2` (`BR-BH-37`, `BR-BH-03`)
- **Lệch thiết kế:** Không có.

### 1. Thay đổi theo file

- `frontend/features/checkout/components/PaymentShortView.tsx`:
  - **N5:** bỏ truyền `total` và `totalLabel` vào lời gọi `OrderLines` (không đụng `OrderLines.tsx`, nơi chỉ vẽ dòng tổng khi `total !== undefined` ở `:60`, còn dòng `discount` ở `:53-58` vẫn hiện bình thường). Giữ nguyên khối tóm tắt đơn phía trên (`Tổng tiền đơn`, `Đã nhận`, `Còn thiếu`), nhờ đó trang đơn `payment_short` ở cả `360 px` và `1280 px` chỉ còn đúng một chữ `"Tổng tiền đơn"`.
- `frontend/e2e/shop_pause_underpaid_hold.py`:
  - **N1:** thêm khẳng định `report.ok(...)` ở `360 px` và `1280 px` cho ca `503 SHOP_CLOSED` (route `mode = "closed"`): giữ đúng màn `EmptyState` trước `OS-1` (`CheckoutScreen.tsx:895-916`, đã xác nhận với điều phối viên qua Orca `msg_359aea3e0b80`), tiêu đề `"Cá Về tạm ngưng nhận đơn online"`, mô tả kèm hotline, ghi chú `"Giỏ hàng vẫn được giữ."`, giỏ hàng còn nguyên, không có `data-testid="shop-paused-screen"` và không có nút `"Thử lại"`.
  - **N5:** thêm khẳng định đếm `"Tổng tiền đơn"` trên trang `payment_short` bằng `1` ở cả `360 px` và `1280 px` (chế độ `route` và `--mock-server`), số tiền khối tóm tắt giữ nguyên, đồng thời bổ sung ca tra đơn `SO261227-SHORT2` có mã giảm giá vẫn hiện dòng `"Mã giảm giá (CA50)"` `−50.000đ`.

### 2. API trong repo và thư viện ngoài đã dùng (`file:line`)

- `frontend/features/checkout/components/OrderLines.tsx:26,53-67` — `OrderLines` (prop `total?: Money`, `totalLabel?: string`, `discount?: { code: string; amount: Money }`).
- `frontend/features/checkout/components/CheckoutScreen.tsx:694-696,895-916` — nhánh `SHOP_CLOSED` hiển thị `EmptyState` trước `OS-1`.
- `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/site-packages/playwright/sync_api/_generated.py:10185,10564,10602` — `Page.locator`, `Page.get_by_test_id`, `Page.get_by_text(..., exact=True)` (`playwright.sync_api`).

### 3. Kết quả kiểm chứng

- `cd frontend && npm ci && npx tsc --noEmit && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build` → `0 vulnerabilities`, `tsc` sạch, build tĩnh `13/13` trang đạt; `node scripts/check-no-mock.mjs` xanh; `node scripts/test-order-state.mjs` `107/107` đạt.
- `python3 frontend/e2e/shop_pause_underpaid_hold.py` → `32 PASS, 0 FAIL` (`+6` ca kiểm mới cho N1 và N5 ở `360 px` + `1280 px`); chế độ `--mock-server` → `10 PASS, 0 FAIL`.
- `python3 frontend/e2e/run_shop_e2e.py --suite general_rules` → `PASS general_rules: 224 đạt, 0 lỗi, 1 bỏ qua` (exit `0`).
- `python3 scripts/check_naming.py` → `check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.`
- **Việc còn nợ:** Không có.
