# Giao việc — Tạm ngưng nhận đơn và giữ đơn chuyển thiếu

```mermaid
flowchart TD
  A{"Duy duyệt thiết kế và câu hỏi mở?"} -- "duyệt" --> B["Lô 1: máy chủ, tạm ngưng và giữ đơn thiếu tiền"]
  A -- "duyệt" --> C["Lô 2: Shop, màn tạm ngưng và lỗi hệ thống"]
  A -- "duyệt" --> D["Lô 3: ERP, nút tạm ngưng và đơn thiếu tiền"]
  B --> E["Điều phối tự chạy lại kiểm chứng, soát chỗ nhạy cảm"]
  C --> E
  D --> E
  E --> F{"QA kiểm thật, đạt?"}
  F -- "chưa đạt" --> B
  F -- "đạt" --> G["Gộp main, lên staging"]
  G --> H{"Duy duyệt lên thật?"}
```

> Tech Lead · 2026-12-27 · Trạng thái: **ĐÃ DUYỆT** 27/12/2026 (Duy: ok, mọi câu theo mặc định) (đi cùng `02b-tech-design.md`)
> Story: OS-1, OS-2 · Contract: `02b-tech-design.md` §1–§6 (dev đọc nguyên văn). Nhánh: worktree riêng từng lô, tách từ `origin/main`.

## Điều kiện đầu vào

- `02-stories.md` ĐÃ DUYỆT 27/12 · `02b-tech-design.md` Duy duyệt, Q1 (🔴) đã có câu trả lời hoặc Duy chọn mặc định.
- Điều phối áp câu chữ BR-BH-03, BR-BH-28, BR-BH-37 và bảng §1.5 (02b §5) vào `doc/business-process-spec.md` **trước** khi
  giao Lô 1 (dev không sửa file này).
- Lô 1 có migration (2 file) → không chạy song song với hồ sơ khác cũng thêm migration `sales`.
- Lô 2 và Lô 3 mock theo contract 02b, không chờ Lô 1. Gộp `main` theo thứ tự: Lô 1 → Lô 2 → Lô 3.
- e2e dùng cổng 8000/3000/3100: mỗi lúc một worker chạy e2e (AGENTS.md).

## Lô

| ☐/☑ | Lô | Story / AC | Kiểu | Phụ thuộc | Song song | Commit |
|---|---|---|---|---|---|---|
| ☐ | 1 | OS-1 (AC1–AC6, AC9 phía máy chủ), OS-2 (AC1–AC7 phía máy chủ) | BE | — | Lô 2, Lô 3 | |
| ☐ | 2 | OS-1-AC1, AC3, AC4, AC8 (Shop); OS-2 trang đơn `payment_short` | FE Shop | contract 02b §2.3, §3.4, §4.6 | Lô 1, Lô 3 | |
| ☐ | 3 | OS-1-AC5, AC6, AC7 (ERP); OS-2-AC3, AC5 (ERP) | FE ERP | contract 02b §2.2, §4.4, §4.5, §6.1–§6.3 | Lô 1, Lô 2 | |

---

### Lô 1 — BE (`be-dev`)

**File được sửa**
- Mới: `backend/apps/sales/models/shop_ordering.py`; `backend/apps/sales/shop_ordering/` (`__init__.py`, `services.py`,
  `api.py`, `serializers.py`, `README.md`, `tests/`).
- Mới: `backend/apps/sales/migrations/0026_shoporderingstatus.py`, `0027_grant_pause_shop_ordering.py` (đúng 2 file).
- `backend/apps/sales/models/__init__.py` (re-export).
- `backend/apps/sales/orders/services.py`: chỉ `create_order` (2 lần kiểm 02b §3.1), `cancel_unpaid_expired` (02b §4.2),
  hàm mới `cancel_underpaid_order` + `UNDERPAID_CANCEL_REASON_LABELS` (02b §4.4), docstring module.
- `backend/apps/sales/orders/api.py`: chỉ action mới `cancel-underpaid`.
- `backend/apps/sales/orders/next_steps.py`: chỉ khối BOOKED (bỏ `auto_cancel` khi có tiền, thêm `cancel_underpaid`).
- `backend/apps/sales/orders/serializers.py`: chỉ thêm `held_for_payment`.
- `backend/apps/sales/orders/shop_state.py`, `shop_labels.py`, `shop_api.py` (chỉ `_lookup_payload` thêm `paid_total`/`missing` cho `payment_short`; **không** thêm chặn ở `ShopOrderCreateView`), route `GET /api/shop/ordering-status/` (view đặt trong `shop_ordering/api.py`).
- `backend/apps/sales/payments/services.py`: chỉ thêm `has_received_payment`, `underpaid_held_orders`.
- `backend/apps/sales/payments/serializers.py`: chỉ `get_order` thêm `missing`, `reserved_until`, `held_for_payment`.
- `backend/apps/content/site/services.py`: chỉ thêm khoá `ordering`.
- `backend/apps/delivery/attention_api.py`: nhánh `underpaid_held` + điều kiện 403.
- `backend/apps/reports/dashboard_api.py`: chỉ `booked_soon` và `recent_orders` (`held_for_payment`).
- `backend/apps/sales/management/commands/check_ttl_job_health.py`: loại đơn có tiền.
- `backend/config/api_urls.py`: 4 route mới (3 ERP, 1 Shop).
- `backend/config/settings.py`: chỉ `UNDERPAID_HOLD_ALERT_HOURS` (nếu Duy giữ mặc định Q1).
- Test sửa theo thứ tự lỗi mới: `backend/apps/sales/orders/tests/test_shop_create_error_order.py` (docstring + ca `SHOP_PAUSED`).
- `backend/apps/sales/README.md`, `backend/apps/sales/payments/README.md`, `backend/README.md` (bản đồ module).
- `doc/features/2026-12-27-shop-pause-underpaid-hold/03-dev-notes.md`.

**Không được đụng**: `consent.py` (giữ `SHOP_CLOSED` như cũ), `_record_payment`, `resolve_payment`, `cancel_paid_order`,
`issue_invoice`, `checkout.py`, mọi migration cũ, `frontend/`, `erp-console/`, `doc/business-process-spec.md`,
`doc/decisions.md`, `02*.md`.

**Test bắt buộc** (Django `TestCase`/`APITestCase`, dữ liệu giả, user theo Group từ `apps/common/tests/fixtures.py`)
1. Pause/resume: `owner`, `manager` → 200 + AuditLog đúng `action`, `actor`, `reason_code`; bấm lần hai → `changed=false`,
   không thêm AuditLog. `warehouse_staff`, `delivery_staff`, `customer_service` → 403, `is_paused` không đổi; chưa đăng
   nhập → 401. `reason_code` lạ → 400. GET bằng vai không có quyền: `paused_by` là `null`.
2. Tạo đơn khi tạm ngưng → 503 `{"code": "SHOP_PAUSED", "detail": …, "paused_since": …}`, không có `SalesOrder`, không giữ chỗ, không giữ lượt mã.
3. Gửi lại `client_request_id` của đơn tạo trước khi tạm ngưng → 200 đơn cũ.
4. Đua (OS-1-AC3): patch `ensure_ordering_open` để lần gọi thứ hai raise → rollback trọn (`qty_reserved`, lượt mã, số đơn như trước).
5. Đơn cũ khi tạm ngưng: lập tham số cổng và IPN khớp đủ vẫn chạy.
6. Mở lại → tạo đơn được ngay (không cache); `TransactionTestCase` không có dòng pk=1 → coi là đang mở.
7. site-info và `/api/shop/ordering-status/`: khoá `ordering` đúng 2 khoá, không có người bấm, lý do; `ordering-status` có `Cache-Control: no-store`.
8. `cancel_unpaid_expired`: đơn UNDERPAID quá hạn → vẫn BOOKED, giữ chỗ còn; chạy 2 lần không đổi; đơn không tiền → AUTO_CANCELLED;
   đơn có khoản đã có phiếu hoàn PENDING → AUTO_CANCELLED; đơn đã AUTO_CANCELLED từ trước không đổi (OS-2-AC7).
9. Đua job ↔ tiền về: `TransactionTestCase` + `skipUnless(connection.vendor == "postgresql")`, luồng chính giữ khoá đơn,
   ghi UNDERPAID rồi commit; luồng job chờ khoá và bỏ qua (chạy trên GitHub Actions, không Postgres máy).
10. Bù đủ → `resolve_payment` CONFIRM_ORDER → PROCESSING (hồi quy Q9).
11. `cancel_underpaid_order`: nhả giữ chỗ, CANCELLED, phiếu hoàn PENDING đúng số còn hoàn được; gửi lại cùng `request_id` → không
    phiếu thứ hai; khoản có `duplicate_warning` → 409, đơn vẫn BOOKED; đơn không tiền → 400; 3 vai nhân viên → 403;
    tiền về sau khi huỷ → ORPHAN.
12. Cần chú ý: `owner` thấy `underpaid_held` đủ khoá 02b §4.5; assert không có `name`, `phone`, `delivery_address`,
    `customer`, `unit_cost`, `landed_unit_cost`; vai không có `confirm_payment_manual` không có khoá này.
13. `check_ttl_job_health`: chỉ có đơn thiếu tiền quá hạn → exit 0; có đơn không tiền quá hạn → exit 1.
14. Tra đơn Shop: đơn thiếu tiền quá giờ → `state = "payment_short"`, có `paid_total`, `missing`, không có người nhận.
15. Migration: sau migrate, `owner`/`manager` có `sales.pause_shop_ordering`, 3 vai khác không.

**Cổng kiểm chứng**
```bash
cd backend && DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py collectstatic --noinput
cd backend && DJANGO_SECRET_KEY=test .venv/bin/python manage.py test --parallel 1 && .venv/bin/python manage.py makemigrations --check --dry-run
python3 scripts/check_naming.py && python3 scripts/sync_ai_workspace.py --check && python3 scripts/test_ai_guard.py
```
Phải thấy `Ran N tests … OK`; dán số test gốc (trước lô) và sau lô vào `03-dev-notes.md`.

---

### Lô 2 — FE Shop (`fe-dev`)

**File được sửa**
- `frontend/features/site/api.ts`: thêm `getOrderingStatus()` gọi `/api/shop/ordering-status/`, **không** qua cache site-info, có nhánh mock.
- `frontend/features/site/types.ts`, `frontend/features/site/mock.ts` (thêm `ordering`; mock bật được tạm ngưng bằng `window.__caveMock`
  hoặc biến mock theo cách hiện có).
- `frontend/features/checkout/components/CheckoutScreen.tsx`: gọi `getOrderingStatus()` lúc mở; tách `SHOP_PAUSED`/`SHOP_CLOSED`
  khỏi 503 chung (dòng 678); nhánh 5xx/mạng → banner lỗi hệ thống; màn tạm ngưng có "Thử lại" (02b §3.4, §3.5, §6.4 A và B).
- `frontend/features/checkout/orderState.ts` (+ test): `case "payment_short"`; màn mới trong `frontend/features/checkout/components/`
  (02b §4.6, §6.4 C); `OrderStatusBadge.tsx` thêm tông cho state mới.
- `frontend/lib/types.ts` (chỉ `OrderState` thêm `"payment_short"`, kiểu lỗi), `frontend/lib/mock.ts` (đơn mẫu thiếu tiền quá giờ, lỗi `SHOP_PAUSED`).
- `frontend/e2e/` (spec mới), `doc/features/2026-12-27-shop-pause-underpaid-hold/03-dev-notes.md`.

**Không được đụng**: `backend/`, `erp-console/`, cache 5 phút của `getSiteInfo` (giữ nguyên), luồng thanh toán QR, `doc/`
ngoài `03-dev-notes.md`, `package.json`/`package-lock.json`.

**Kiểm**: ảnh 360 px và 1280 px cho 3 màn (tạm ngưng, banner lỗi hệ thống, trang đơn `payment_short`); Playwright:
503 không mã → banner lỗi, không có chữ "tạm ngưng"; 503 `SHOP_PAUSED` → màn tạm ngưng có hotline, giỏ còn nguyên;
"Thử lại" khi đã mở → về form; trang đơn `payment_short` không có đồng hồ, không mã QR.

**Cổng kiểm chứng**
```bash
cd frontend && npm ci && npx tsc --noEmit && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build
python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow
python3 scripts/check_naming.py
```

---

### Lô 3 — FE ERP (`fe-dev`)

**File được sửa**
- Mới: `erp-console/features/overview/components/ShopOrderingBanner.tsx` (+ hộp thoại tạm ngưng/mở lại), hàm API + mock + kiểu
  trong `erp-console/features/overview/api.ts`, `mock.ts`, `types.ts`.
- `erp-console/features/overview/components/OverviewScreen.tsx` (chỉ gắn dải phía trên KPI), `AttentionBlock.tsx`,
  `view.ts` (+ `view.test.ts`): dòng `underpaid_held` và danh sách tối đa 10 đơn (02b §6.3), `overview.module.css`, `README.md`.
- `erp-console/features/orders/orderDetailModel.ts` (+ test): `holdInfo`/`effectiveOrderStatus` nhận `heldForPayment`; mục menu `cancel_underpaid`.
- `erp-console/features/orders/components/OrdersScreen.tsx`, `OrderDetailScreen.tsx` (chỉ truyền `held_for_payment`), hộp thoại mới
  `CancelUnderpaidModal.tsx`, `PaymentQueueScreen.tsx` (chip + số thiếu), `erp-console/features/orders/api.ts`, `mock.ts`, `types.ts`, `messages.ts`.
- `erp-console/e2e/` (spec mới), `doc/features/2026-12-27-shop-pause-underpaid-hold/03-dev-notes.md`.

**Không được đụng**: `backend/`, `frontend/`, khung app `shared/` (dải báo chỉ ở Tổng quan trừ khi Duy chọn khác ở Q5),
`package.json`/`package-lock.json`, `doc/` ngoài `03-dev-notes.md`.

**Kiểm**: vitest cho `view.ts`, `orderDetailModel.ts`; Playwright ảnh 1280 px (và 360 px cho Tổng quan): Chủ thấy nút và tạm
ngưng được, dải hiện đúng giờ VN và lý do; NV kho thấy dải, không thấy nút; đơn thiếu tiền quá giờ không bị đổi chip sang
"Hết giờ giữ chỗ"; huỷ đơn thiếu tiền ra phiếu hoàn; 409 nghi trùng hiện câu đối chiếu sao kê. Không có tên/SĐT khách trong
dòng Cần chú ý.

**Cổng kiểm chứng**
```bash
cd erp-console && npm ci && npx tsc --noEmit && npm test && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build
python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow
python3 scripts/check_naming.py
```

---

## Sau ba lô

1. Điều phối tự chạy lại cổng của cả ba lô trên nhánh đã gộp, tự soát diff: phân quyền 3 endpoint mới, khoá đơn → giao dịch ở
   `cancel_underpaid_order`, không dữ liệu khách ở Cần chú ý/AuditLog, migration chỉ thêm.
2. `qa-tester` (Sonnet) kiểm theo AC OS-1, OS-2, có ca ngoài đường thuận (bấm đúp, đua, 503 không mã, vai không quyền).
3. QA đạt → gộp `main`, lên staging. Trước gate lên thật: QA tổng (Opus).
4. Sau khi lên: cập nhật `doc/ops/` nếu Lộc cần hướng dẫn bấm tạm ngưng (việc của điều phối, ngoài các lô này).
