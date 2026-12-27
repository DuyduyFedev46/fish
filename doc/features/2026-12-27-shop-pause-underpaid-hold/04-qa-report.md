# QA — Tạm ngưng nhận đơn và giữ đơn chuyển thiếu (OS-1, OS-2) · lần 1 · 27/12/2026

```mermaid
flowchart TD
  A["Lấy mã nhánh đã gộp 3 lô"] --> B["Cài sạch và chạy hồi quy Shop + ERP"]
  B --> C["Chạy hai bộ kiểm mới của lô"]
  C --> D["Dựng backend thật + Shop + ERP, kiểm từng tiêu chí"]
  D --> E["Thử ca ngoài đường thuận: bấm đúp, sai quyền, đua, lỗi hệ thống"]
  E --> F{"Có lỗi chặn?"}
  F -- "không" --> G["APPROVED, ghi vài điểm nhắc"]
  F -- "có" --> H["REJECTED, giao lại đúng lô"]
```

## Kết luận: APPROVED — 16/16 tiêu chí đạt bằng chạy thật, không có lỗi chặn; có 5 điểm ghi nhận mức Thấp (mục "Lỗi và ghi nhận")

Mã kiểm: nhánh `claude/os-pause` (commit `8c0f7419`, đã gộp 3 lô BE, Shop, ERP). Kiểm trên stack local: backend Django thật
(SQLite tạm, cổng 8000), Shop build `USE_MOCK=0` (cổng 3000), ERP build `USE_MOCK=0` (cổng 3100), dữ liệu 100% giả. Không đụng
staging, production hay DB thật. Ảnh chụp để ở `/tmp/qa_os/shots/` (ngoài git).

## Tổng: 122 ca kiểm thật + 48 ca spec + 416 ca hồi quy · ✅ tất cả · ❌ 0 · ⏸ 3

| Nhóm | Kết quả |
|---|---|
| Kiểm API trên backend thật (kịch bản QA, ngoài git) | 74 PASS · 0 FAIL |
| Kiểm giao diện trên backend thật, 360 + 1280 px (Shop và ERP) | 48 PASS · 0 FAIL |
| Spec mới Shop `frontend/e2e/shop_pause_underpaid_hold.py` (API giả lập qua `route`) | 26 PASS · 0 FAIL |
| Spec mới ERP `erp-console/e2e/shop_pause_underpaid_hold.py` (ERP mock, cổng riêng 3301) | 22 PASS · 0 FAIL |
| Hồi quy `general_rules` + `full_flow` (backend thật) | 224 + 192 PASS · 0 FAIL · 1 SKIP (axe-core không có sẵn máy, đã có từ trước) |
| Backend toàn bộ | `Ran 4372 tests in 265.617s … OK (skipped=20)`, `makemigrations --check` sạch |
| ERP `tsc` + vitest | `tsc` sạch · 130 file, 1515 test đạt |
| Shop `tsc` + `test-order-state.mjs` | `tsc` sạch · 107/107 đạt |

⏸ (chưa kiểm được, không ghi ✅): (1) ca đua thật OS-1-AC3 trên PostgreSQL, chỉ chạy được trên GitHub Actions (quyết định 10/10);
(2) màn `SHOP_CLOSED` (thiếu chính sách quyền riêng tư) trên giao diện, spec có dựng route nhưng không có dòng khẳng định (phía
backend đã có test thứ tự lỗi, xanh); (3) axe-core ở 360 px (không có trên máy, như các lô trước).

## Theo AC

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| OS-1-AC1 | ✅ | Backend thật: đặt đơn lúc tạm ngưng → 503 `SHOP_PAUSED`, không tạo đơn, `qty_reserved` không đổi, catalog vẫn 200. UI thật 360 + 1280: bấm Đặt hàng đúng lúc Chủ tạm ngưng → màn "Cá Về tạm ngưng nhận đơn online" có số gọi lấy từ cấu hình cửa hàng (`0900000999` = `SELLER_PHONE`), giỏ còn nguyên (`localStorage`), `/shop/` vẫn xem hàng. Ảnh `real/shop-paused-{360,1280}.png` |
| OS-1-AC2 | ✅ | Đơn tạo trước khi tạm ngưng vẫn nhận tiền IPN (200) và rời `BOOKED` sang đã thanh toán trong lúc tạm ngưng. Chỉ `create_order` bị chặn (`services.py:526, :660`); xác nhận và giao hàng không đi qua chốt này |
| OS-1-AC3 | ✅ (một phần ⏸) | Test BE `test_os1_ac3_race_at_commit_check_rolls_back_order_stock_and_voucher` xanh (đơn, giữ chỗ, lượt mã đều rollback). Mô phỏng 12 request song song + bật/tắt: không đơn nửa chừng, số đơn = số request thành công, `qty_reserved` khớp. Ca đua thật trên Postgres ⏸ (xem ghi nhận N4) |
| OS-1-AC4 | ✅ | Mở lại → `ordering-status` trả `paused:false` ngay, đặt đơn được ngay; UI: mở lại rồi bấm "Thử lại" → về form (giữ dữ liệu đã nhập). Spec: `site-info` đệm cũ `paused=true` nhưng `ordering-status=false` → vẫn mở form |
| OS-1-AC5 | ✅ | Bảng quyền bên dưới. Giao diện: NV kho không thấy nút, thấy dải báo nhưng không có nút "Mở lại" và không thấy tên người bấm |
| OS-1-AC6 | ✅ | AuditLog `pause_shop_ordering`/`resume_shop_ordering` có người, giờ, `reason_code` cố định, `paused_minutes`; lý do ngoài danh sách (kể cả chuỗi có SĐT) → 400 `SHOP_PAUSE_REASON_INVALID`, không ghi log; hộp thoại ERP chỉ có 5 radio, không ô chữ tự do; không có tên/SĐT/địa chỉ trong log |
| OS-1-AC7 | ✅ | UI thật: dải "Shop đang tạm ngưng nhận đơn từ 22:44 27/12, lý do: Thanh toán đang trục trặc" ở Tổng quan, Chủ và NV kho đều thấy; 360 px không cuộn ngang. Ảnh `real/erp-overview-paused-underpaid-{360,1280}.png`, `erp-overview-paused-warehouse-1280.png` |
| OS-1-AC8 | ✅ | Chặn 503 không mã (route trên Shop thật) → banner lỗi hệ thống có số gọi, không có chữ "tạm ngưng"; spec thêm 502 cũng đúng; giỏ và form giữ nguyên. Ảnh `real/shop-system-error-{360,1280}.png` |
| OS-1-AC9 | ✅ | `/api/shop/ordering-status/` và khối `ordering` của site-info có đúng 2 khoá `paused`, `paused_since`, không người bấm, không lý do; `Cache-Control` có `no-store` (cả lúc mở và lúc tạm ngưng) |
| OS-2-AC1 | ✅ | Đơn chuyển thiếu 50.000 quá giờ: chạy job 2 lần vẫn `BOOKED`, hàng vẫn giữ, không sinh AuditLog; health check TTL exit 0 (không báo "job chết" giả) |
| OS-2-AC2 | ✅ | Đơn chưa trả đồng nào quá giờ → `AUTO_CANCELLED`, nhả hàng như cũ |
| OS-2-AC3 | ✅ | UI thật: Cần chú ý hiện "đơn chuyển thiếu đang chờ xử lý", dòng có mã đơn, thiếu bao nhiêu, quá giờ; đơn quá 24 giờ → `urgent=true` và chữ "quá 24 giờ, cần xử lý ngay"; Hàng chờ thanh toán có chip "Đơn quá giờ, đang giữ" và "Thiếu 230.000 đ"; chi tiết đơn giữ chip "Giữ chỗ", không đổi thành "Hết giờ giữ chỗ". Ảnh `real/erp-payment-queue-*.png` |
| OS-2-AC4 | ✅ | Thiếu 100.000 rồi bù 65.000 (đủ tổng) quá giờ: đơn vẫn `BOOKED` (đúng mặc định Q2), Chủ bấm xác nhận ở Hàng chờ (`resolve` `CONFIRM_ORDER`) → đơn sang `PROCESSING`, có hoá đơn và phiếu giao |
| OS-2-AC5 | ✅ | Chủ huỷ: đơn `CANCELLED`, nhả giữ chỗ (`qty_reserved` giảm đúng 1 kg), phiếu hoàn `PENDING` đúng 50.000. UI: bấm đúp nút "Huỷ và lập phiếu hoàn tiền" → đúng 1 phiếu hoàn. Ảnh `real/erp-cancel-underpaid-dialog-*.png`, `erp-order-cancelled-1280.png` |
| OS-2-AC6 | ✅ | Cần chú ý, Hàng chờ, tra đơn `payment_short`, AuditLog huỷ: quét không thấy tên, SĐT, địa chỉ, `unit_cost`, `landed`, `cogs`. NV kho không thấy khối `underpaid_held` |
| OS-2-AC7 | ✅ | Đơn đã `AUTO_CANCELLED` chạy job thêm lần nữa vẫn `AUTO_CANCELLED`, không khôi phục |

## Ngoại lệ và biên (bắt buộc ngoài đường thuận)

| Ca | Kết quả | Bằng chứng |
|---|---|---|
| Bấm tạm ngưng 2 lần (kể cả đổi lý do ở lần 2) | ✅ | Lần 1 `changed:true`, lần 2 `changed:false`, giữ lý do đầu, chỉ 1 AuditLog. Mở lại 2 lần: lần 2 `changed:false`, không thêm AuditLog |
| Tạo đơn đúng lúc tạm ngưng | ✅ / ⏸ | Xem OS-1-AC3 |
| 503 không mã → không có chữ "tạm ngưng" | ✅ | UI 360 + 1280 trên Shop thật; spec thêm 502 |
| Đơn không tiền vẫn tự huỷ | ✅ | OS-2-AC2 |
| Đơn thiếu tiền quá 24 giờ → urgent | ✅ | API `urgent:true`, UI đổi câu khẩn |
| Huỷ đơn thiếu tiền bấm đúp cùng `request_id` | ✅ | API: 2 lần gọi, 1 bộ phiếu hoàn (cùng id); UI: bấm đúp 1 phiếu. Gọi lại với `request_id` mới → 400 `UNDERPAID_CANCEL_NOT_ALLOWED`, không phiếu thứ hai |
| Khoản nghi trùng → 409 | ✅ | `duplicate_warning` đặt trên khoản → 409 `PAYMENT_DUPLICATE_WARNING`; đơn vẫn `BOOKED`, không có phiếu hoàn mới (rollback trọn). Spec ERP: hộp thoại báo đối chiếu sao kê |
| `cancel_note` chứa dãy số dài (SĐT) | ✅ | 400, đơn không bị huỷ |
| Tiền về muộn sau khi đã huỷ | ✅ | Khoản thành `ORPHAN` (vào hàng chờ hoàn) |
| Ma trận: bật `cancel_paid` mà thiếu `create_refund` | ✅ | NV kho: bật riêng `cancel_paid` → 400 `CAPABILITY_REQUIRES` ("Hãy bật cả hai việc cùng lúc"), ma trận không đổi; bật cả hai → 200 và nhóm đó huỷ được đơn thiếu tiền; tắt riêng `create_refund` khi `cancel_paid` còn bật → 400 `CAPABILITY_REQUIRES`. Chủ chỉ chỉnh được 5 nhóm cố định (POST tạo nhóm trả 405) |
| Đơn quá giờ có tiền không đếm vào KPI "Sắp hết giữ chỗ" | ✅ | Ổ đếm "Sắp hết giữ chỗ" ở Tổng quan thật hiện 0 khi chỉ có đơn thiếu tiền quá giờ (ảnh ERP 360); test BE `test_underpaid_hold` phủ |

## Phân quyền (Group × hành động, backend thật)

| Vai | Xem trạng thái | Tạm ngưng / mở lại | Huỷ đơn thiếu tiền | Thấy `underpaid_held` ở Cần chú ý |
|---|---|---|---|---|
| `owner` | ✅ thấy cả người bấm | ✅ 200 | ✅ 200 | ✅ thấy |
| `manager` | — | ✅ 200 (pause) | quyền theo `cancel_paid` + `create_refund` (có sẵn theo seed) | theo 02b §4.5 chỉ người có `confirm_payment_manual` |
| `warehouse_staff` | ✅ `paused_by:null`, `can_toggle:false` | ✅ 403 (pause, resume) | ✅ 403 | không thấy |
| `delivery_staff` | — | ✅ 403 (pause, resume) | ✅ 403 | — |
| `customer_service` | ✅ `paused_by:null` | ✅ 403 (pause, resume) | ✅ 403 | — |
| không nhóm | — | ✅ 403 | ✅ 403 | — |
| chưa đăng nhập | — | ✅ 401 | — | — |

Sau các lần bị 403/401, `is_paused` không đổi, đơn vẫn `BOOKED`, không có phiếu hoàn.

## Rò giá vốn · Rò dữ liệu cá nhân

- Giá vốn: JSON của `shop-ordering`, `underpaid_held`, Hàng chờ thanh toán, tra đơn `payment_short`, AuditLog huỷ đơn không có `unit_cost`, `landed_unit_cost`, `cogs`. ✅
- Dữ liệu khách: Cần chú ý, Hàng chờ, tra đơn `payment_short`, AuditLog pause/resume/huỷ không chứa tên, SĐT, địa chỉ (dữ liệu giả `Lê Thị Mẫu`, `0900000…`, `1 Đường Thử`). Trang đơn Shop không hiện người nhận. Spec Shop thêm: không tên nhà cung cấp cổng thanh toán, không đồng hồ đếm ngược, không mã QR. Không lỗi JS ở Shop và ERP. ✅
- `/api/shop/ordering-status/` công khai không lộ người bấm hay lý do, có `no-store`. ✅

## Hồi quy

`python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow` thoát 0: general_rules 224 PASS, full_flow 192 PASS, 0 FAIL.
`npm ci` sạch ở `erp-console` và `frontend` (0 vulnerabilities, không `--legacy-peer-deps`); hai bản build `USE_MOCK=0` do runner dựng đều qua.
`check_naming` (không phát sinh vi phạm mới), `sync_ai_workspace --check`, `test_ai_guard` (48/48) xanh.

## Lỗi và ghi nhận

Không có lỗi Critical, High hay Medium. Năm điểm mức Thấp, không chặn:

- **N1 · Thấp · Tài liệu** — Dòng đầu `frontend/e2e/shop_pause_underpaid_hold.py` nói giữ màn `SHOP_CLOSED` khi thiếu chính sách, nhưng spec không có dòng khẳng định nào cho ca này (`:337` chỉ dựng route). Phía backend đã có test. Nên thêm một dòng `ok(...)` hoặc sửa lại phần mô tả (Lô 2).
- **N2 · Thấp · Thiết kế** — Cần chú ý chỉ hiện tối đa 10 đơn, cũ nhất trước (02b §4.5). Khi có hơn 10 đơn thiếu tiền, đơn mới quá giờ không hiện ở danh sách dù số đếm vẫn đúng (gặp khi chạy lặp trên cùng DB). Đúng thiết kế; Duy cân nhắc có cần nút "Xem tất cả" hay không.
- **N3 · Thấp · Phân quyền** — Quyền `sales.pause_shop_ordering` không có trong sổ việc của ma trận Phân quyền (`registry.py`): chỉ Chủ và Quản lý có qua migration `0027`, không bật hoặc tắt được cho nhóm khác ở màn Phân quyền. Đúng với OS-1-AC5 (Chủ và Quản lý), nhưng nên ghi vào 03-dev-notes nếu Duy muốn chỉnh sau này.
- **N4 · Ghi nhận · Môi trường** — (a) Ca đua HTTP song song trên SQLite tạm đôi lúc trả 500 `database is locked`: do SQLite không cho nhiều luồng ghi, không phải lỗi sản phẩm; ca đua thật chỉ kiểm được trên Postgres (CI). (b) Venv của checkout chính đang là Django 5.1.15, lệch `requirements.txt` (5.2.18), làm test `PostgresRaceFixtureMixin` lỗi `TypeError`; worktree này không có `.venv`, QA dùng venv Django 5.2.18 của worktree khác (nối tạm, đã gỡ). Nên cập nhật venv chính.
- **N5 · Thấp · Ngoài phạm vi lô** — Với đơn có `payment_short`, trang đơn Shop ở 360 px lặp hai khối "Tổng tiền đơn 330.000đ" (khối tóm tắt trên và khối tổng dưới). Không sai số liệu.

## Lệnh đã chạy (tóm tắt output)

```text
cd erp-console && npm ci      -> found 0 vulnerabilities
cd frontend && npm ci         -> found 0 vulnerabilities
python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow
  == general_rules: 224 PASS, 0 FAIL, 1 SKIP   == full_flow: 192 PASS, 0 FAIL, 0 SKIP   exit=0
python3 frontend/e2e/shop_pause_underpaid_hold.py --shots-dir /tmp/qa_os/shots/shop-spec
  == shop_pause_underpaid_hold: 26 PASS, 0 FAIL
BASE=http://127.0.0.1:3301 SHOTS=/tmp/qa_os/shots/erp-spec python3 erp-console/e2e/shop_pause_underpaid_hold.py
  22/22 PASS
kịch bản QA ngoài git (backend thật 8000): probe API   == os_probe: 74 PASS, 0 FAIL, 0 SKIP
kịch bản QA ngoài git (Shop 3000 + ERP 3100 thật):     == ui_real: 48 PASS, 0 FAIL, 0 SKIP
cd backend && manage.py test --parallel 1  -> Ran 4372 tests in 265.617s / OK (skipped=20)
manage.py makemigrations --check --dry-run -> No changes detected
erp-console: npx tsc --noEmit (sạch), npm test -> Test Files 130 passed, Tests 1515 passed
frontend: npx tsc --noEmit (sạch), node scripts/test-order-state.mjs -> 107/107 đạt
check_naming: OK (6437 vi phạm cũ, không phát sinh mới) · sync_ai_workspace --check: OK · test_ai_guard: 48/48
```

Ảnh 360 + 1280 (ngoài git, `/tmp/qa_os/shots/real/`): `shop-paused`, `shop-system-error`, `shop-payment-short`,
`erp-overview-paused-underpaid`, `erp-payment-queue`, `erp-pause-dialog`, `erp-cancel-underpaid-dialog` (cả 360 và 1280),
`erp-order-cancelled-1280`, `erp-overview-paused-warehouse-1280`. Ảnh của hai spec ở `/tmp/qa_os/shots/shop-spec/` và `/tmp/qa_os/shots/erp-spec/`.
