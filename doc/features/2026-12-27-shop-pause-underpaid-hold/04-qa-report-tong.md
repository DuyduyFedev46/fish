# QA tổng OS-1, OS-2 trên staging, trước khi lên production · lần 1 · 2026-12-27

```mermaid
flowchart TD
  A["Chạy lại hồi quy Shop và ERP trên máy, bản main"] --> B["Quét API công khai staging: không giá vốn, không dữ liệu khách"]
  B --> C["Chủ thử bấm tạm ngưng trên ERP staging"]
  C --> D["Shop staging hiện màn tạm ngưng, giỏ còn, vẫn xem hàng"]
  D --> E["Chủ thử mở lại, đặt đơn thử được ngay"]
  E --> F["Kiểm nhật ký, quyền, khối Cần chú ý"]
  F --> G{"Đạt hết tiêu chí?"}
  G -- "đạt" --> H["APPROVED: được xin Duy lên thật"]
  G -- "chưa" --> I["REJECTED: không mở gate lên thật"]
```

> Vai `qa-tester`, chế độ **QA tổng** (worker Claude Opus 5.5) · main `18e8d801`. Staging chạy `api:v35` build từ `82472b7a`;
> từ `82472b7a` tới `18e8d801` chỉ đổi 3 file tài liệu, không đổi mã. Staging: Shop `cangca-loc-staging.web.app`, ERP
> `cangca-erp-staging.web.app`, API `cangca-api-staging-…run.app`. Dữ liệu người nhận đều **giả**. Không trả tiền, không gọi IPN,
> không đụng DB staging hay production, không gọi API production.

## Kết luận: **APPROVED**. OS-1 và OS-2 đủ điều kiện xin Duy lên thật

- Không có lỗi Critical, High hay Medium. Trên staging không rò giá vốn, không rò dữ liệu khách, không lộ tên người bấm ra API công khai.
- Đã thử trên staging bằng tài khoản Chủ thử: tạm ngưng, rồi Shop hiện màn tạm ngưng, rồi mở lại và đặt được ngay. **Staging đã mở lại
  nhận đơn** sau khi thử, `ordering-status` trả `{"paused":false,"paused_since":null}`.
- OS-2 (đơn chuyển thiếu) **chưa kiểm trên staging**: muốn có đơn chuyển thiếu phải gọi IPN sandbox, mà QA tổng không được gọi. Staging
  cũng không có job huỷ TTL (xem G1). OS-2 dựa vào bằng chứng QA lô chạy trên backend thật, cộng phần staging kiểm được là khối
  `underpaid_held` có trong `/api/dashboard/attention/`, đúng khoá và không có giá vốn hay dữ liệu khách.

## Tổng

| Nhóm | Số ca | ✅ | ❌ | ⏸ |
|---|---|---|---|---|
| Tiêu chí OS-1 (9) + OS-2 (7) | 16 | 16 (OS-1 trên staging; OS-2 theo QA lô + một phần staging) | 0 | 0 |
| Đi luồng trên **staging thật** (ERP Chủ thử 1280 + 360, Shop 360 + 1280, API) | 35 | 35 | 0 | 0 |
| Quét rò rỉ trên staging (18 endpoint công khai + attention + 401) | 60 | 58 | 0 | 2 dương tính giả, xem mục Rò dữ liệu cá nhân |
| Hồi quy `general_rules` + `full_flow` (local, main) | 417 | 416 | 0 | 1 (axe-core không có sẵn, như các lần trước) |
| Test backend `apps.sales.shop_ordering` (local) | 25 | 24 | 0 | 1 (bỏ qua có sẵn: ca đua thật chỉ chạy trên Postgres CI) |

## Theo AC

"STG" là chạy Chromium trên staging thật bằng kịch bản tạm `/tmp/qatong1227/staging_walk.py`. "LÔ" là bằng chứng của QA lô
(`04-qa-report.md`, backend thật trên máy). "BE" là test backend em chạy lại trong lượt này. Ảnh ở `/tmp/qatong1227/shots/` (11 ảnh,
**không commit**).

### OS-1 · Tạm ngưng nhận đơn

| AC | Kết quả | Bằng chứng |
|---|---|---|
| OS-1-AC1 | ✅ STG | Chủ thử tạm ngưng trên ERP. Shop 360 và 1280 mở `/shop/checkout/` thì hiện màn `shop-paused-screen` "Cá Về tạm ngưng nhận đơn online", không có form. Số gọi trên màn trùng `seller.phone` của site-info, tức lấy từ cấu hình cửa hàng, không viết cứng. Giỏ `cangcaloc_cart_v1` còn nguyên. `/shop/` vẫn hiện hàng, không cuộn ngang, 0 lỗi JS. Gọi thẳng `POST /api/shop/orders/` thì trả **503 `SHOP_PAUSED`**, không có `order_code`. Ảnh `shop-paused-360.png`, `shop-paused-1280.png` |
| OS-1-AC2 | ✅ LÔ | Đơn tạo trước khi tạm ngưng vẫn nhận IPN và đi tiếp. Trên staging không gọi IPN nên không kiểm lại |
| OS-1-AC3 | ✅ LÔ + BE | `test_os1_ac3_race_at_commit_check_rolls_back_order_stock_and_voucher` xanh. Ca đua thật trên Postgres chạy ở CI (xanh khi gộp `main`) |
| OS-1-AC4 | ✅ STG | Chủ thử bấm "Mở lại" trên ERP. `ordering-status` trả `paused:false` ngay lần gọi đầu, có `Cache-Control: no-store`. Shop 360 và 1280 mở checkout thì có form ngay. Đặt đơn thử thành công cả hai khổ: `SO261227-13770B` (360) và `SO261227-E421F0` (1280). Ảnh `erp-overview-resumed-1280.png`, `shop-checkout-form-*.png`, `shop-after-order-*.png` |
| OS-1-AC5 | ✅ BE + LÔ (⚠ staging chỉ có Chủ thử) | `test_os1_ac5_unauthorized_roles_get_403_and_anonymous_401`: `warehouse_staff`, `delivery_staff`, `customer_service` gọi pause/resume đều 403, trạng thái và AuditLog không đổi. QA lô kiểm trên giao diện: NV kho không thấy nút, chỉ thấy dải báo. STG: chưa đăng nhập gọi `pause/`, `resume/`, `shop-ordering/` đều **401**. Chủ thử có `can_toggle:true` và thấy nút |
| OS-1-AC6 | ✅ STG | Hộp thoại có đúng 5 radio lý do, không có ô chữ, nút khoá khi chưa chọn. `GET /api/audit-logs/?action=…` trên staging: `pause_shop_ordering` có người bấm `qa_owner_staging`, giờ và `changes.reason_code = STOCK_UPDATE`. `resume_shop_ordering` có `paused_minutes` và `reason_code`. `note` rỗng, không có tên, SĐT hay địa chỉ. Ảnh `erp-pause-dialog-1280.png` |
| OS-1-AC7 | ✅ STG | ERP Tổng quan hiện dải "Shop đang tạm ngưng nhận đơn từ 23:00 27/12, lý do: Đang cập nhật hàng · người bấm: qa_owner_staging.", có `role="status"` và giờ Việt Nam. Ở 360 px dải vẫn hiện, có nút "Mở lại nhận đơn", không cuộn ngang. Ảnh `erp-overview-paused-1280.png`, `erp-overview-paused-360.png` |
| OS-1-AC8 | ✅ LÔ | Shop thật bị chặn 503 không mã hoặc 502 thì hiện banner lỗi hệ thống, không có chữ "tạm ngưng". Trên staging không giả lập lỗi máy chủ |
| OS-1-AC9 | ✅ STG | `/api/shop/ordering-status/` và `site-info.ordering` có **đúng 2 khoá** `paused`, `paused_since`, cả lúc tạm ngưng lẫn lúc mở. Không có người bấm, không có lý do |

### OS-2 · Đơn chuyển thiếu không tự huỷ

| AC | Kết quả | Bằng chứng |
|---|---|---|
| OS-2-AC1 | ✅ LÔ + BE · ⏸ staging | Job chạy 2 lần mà đơn thiếu 50.000 quá giờ vẫn `BOOKED`, hàng vẫn giữ. `apps.sales.shop_ordering` (gồm `test_underpaid_hold`): `Ran 25 tests … OK` |
| OS-2-AC2 | ✅ LÔ + BE · ⏸ staging | Đơn chưa trả đồng nào thì `AUTO_CANCELLED`. Staging không có job TTL nên không quan sát được (G1) |
| OS-2-AC3 | ✅ LÔ · STG một phần | STG: Chủ thử gọi `/api/dashboard/attention/` được 200, có khối `underpaid_held` đúng 3 khoá `{count, alert_hours, items}`, `alert_hours = 24`, `count = 0` (staging chưa có đơn chuyển thiếu). Giao diện có dữ liệu thì theo QA lô |
| OS-2-AC4 | ✅ LÔ | Bù đủ rồi xác nhận ở Hàng chờ thì đơn sang `PROCESSING` |
| OS-2-AC5 | ✅ LÔ | Huỷ thì nhả giữ chỗ, có đúng 1 phiếu hoàn `PENDING` kể cả khi bấm đúp |
| OS-2-AC6 | ✅ STG + LÔ | STG: attention không có khoá giá vốn, tên, SĐT hay địa chỉ. Không token thì 401. Các chỗ khác theo QA lô |
| OS-2-AC7 | ✅ LÔ | Đơn đã `AUTO_CANCELLED` thì không bị khôi phục |

## Ngoại lệ, biên, ca ngoài đường thuận (staging)

| Ca | Kết quả |
|---|---|
| Mở thẳng `/shop/checkout/` khi đang tạm ngưng, giỏ đã có hàng | ✅ hiện màn tạm ngưng ngay, không hiện form rồi mới báo lỗi |
| Gọi thẳng API tạo đơn khi đang tạm ngưng, bỏ qua giao diện | ✅ 503 `SHOP_PAUSED`, không tạo đơn |
| Mở lại xong đặt **ngay** (không chờ hết bộ nhớ đệm 5 phút của site-info) | ✅ đặt được cả 360 và 1280 |
| `site-info` và `ordering-status` đọc ngay sau khi bấm | ✅ cả hai đổi ngay, `ordering-status` có `no-store` |
| Ca bấm đúp, lý do ngoài danh sách, hai người bấm cùng lúc, 503 không mã, huỷ đơn thiếu tiền bấm đúp | ✅ theo QA lô và BE (không lặp lại trên staging để khỏi làm bẩn AuditLog staging) |

## Phân quyền

| Group | Xem trạng thái ERP | Tạm ngưng / mở lại | Nguồn |
|---|---|---|---|
| `owner` | ✅ thấy người bấm, `can_toggle:true` | ✅ 200 (bấm thật trên ERP) | STG |
| `manager` | ✅ | ✅ 200 | BE, LÔ |
| `warehouse_staff`, `delivery_staff`, `customer_service` | ✅ `paused_by:null`, `can_toggle:false` | ✅ 403, trạng thái không đổi | BE, LÔ |
| chưa đăng nhập | 401 | 401 | STG + BE |

Staging chỉ có tài khoản Chủ thử `qa_owner_staging`, chưa có tài khoản thử cho các nhóm khác. Phần theo Group khác nên dựa vào test
backend và QA lô, không kiểm trên staging. Mật khẩu đọc thẳng vào biến môi trường bằng `gcloud secrets versions access` (secret
**staging**), không in, không ghi file. Đăng nhập 1 lần, dùng lại token cho mọi bước, ERP nhận token qua `localStorage`.

## Rò giá vốn (staging)

| Endpoint | Kết quả |
|---|---|
| `GET /api/shop/catalog/` và chi tiết cả 12 món | ✅ không có khoá `cost`, `landed`, `margin`, `cogs`, `sellable`, `unit_cost`, `supplier` |
| `/api/shop/ordering-status/`, `/api/public/site-info/`, `public/content/entries/`, `categories/`, `footer-links/` | ✅ không có |
| `/api/dashboard/attention/` (token Chủ thử) | ✅ không có, kể cả trong khối mới `underpaid_held` |

## Rò dữ liệu cá nhân (staging)

| Chỗ | Kết quả |
|---|---|
| `ordering-status`, `site-info.ordering` | ✅ không có người bấm (`paused_by`), không có lý do |
| Catalog, content | ✅ không có khoá `customer`, `recipient`, `address`, `phone`, không có chuỗi dạng SĐT |
| `site-info` | ✅ máy quét báo 2 chỗ, cả hai đều **dương tính giả**: khoá cờ `address_search_enabled`, và hotline **người bán** trong `confirmation_policy.hotline`, trùng `seller.phone`. Đây là thông tin bắt buộc công khai và có từ trước |
| Phản hồi tạo đơn | ✅ không có tên, SĐT hay địa chỉ giả |
| `POST /api/shop/orders/lookup/` 2 đơn thử | ✅ 200, trạng thái "Chờ thanh toán", không có tên, SĐT hay địa chỉ. `GET` bị chặn |
| URL Shop sau khi đặt, AuditLog pause/resume | ✅ không có SĐT hay dữ liệu khách |
| Báo cáo và ảnh | ✅ chỉ dữ liệu giả ("Nguyễn Thử Tổng", `09000022xx`, "27 Đường Thử QA"). Báo cáo không chép SĐT người bán |

## Hồi quy

| Bộ | Kết quả |
|---|---|
| `general_rules` | 224 đạt, 0 lỗi, 1 bỏ qua (axe-core) |
| `full_flow` | 192 đạt, 0 lỗi |
| `apps.sales.shop_ordering` | `Ran 25 tests in 1.665s` · `OK (skipped=1)` |
| Shop staging trong lúc thử (trang chủ Shop, checkout, ERP Tổng quan) | 0 lỗi JS, không cuộn ngang ở 360 |

## Lỗi

Không có lỗi chặn. Ghi nhận (không chặn, gửi điều phối viên):

- **G1 · Low · staging vận hành:** staging không có job huỷ TTL (`moi-truong.md`: "Job nền chưa có"). Ở ERP staging, ô "Sắp hết giữ
  chỗ" hiện 13 và nhiều đơn cũ hiện "Hết giờ giữ chỗ" mà chưa bị huỷ. Vì vậy OS-2-AC1 và AC2 (job có huỷ hay không) không quan sát được
  trên staging. Production có job `cangca-ttl` (*/15). **Sau khi lên thật nên xem log job đầu tiên**: dòng "Job huỷ TTL khoẻ", không lỗi.
- **G2 · thông tin:** staging chưa có tài khoản thử cho `manager`, `warehouse_staff`, `delivery_staff`, `customer_service`. Nếu muốn
  QA tổng sau này kiểm quyền theo từng Group ngay trên staging thì cần tạo các tài khoản đó, mật khẩu để trong secret staging.
- **G3 · thông tin:** khi Chủ bấm, dải báo hiện "người bấm: qa_owner_staging", tức tên đăng nhập. Đúng thiết kế (`display_name` rỗng
  thì dùng username). Trên production thì sẽ là tên Chủ.
- Vẫn mở từ QA lô, không đổi: 5 điểm mức Thấp ở `04-qa-report.md`.

## Đơn thử trên staging (không trả tiền, để TTL hoặc người vận hành dọn)

`SO261227-13770B` (360 px, SĐT giả `0900002272`) và `SO261227-E421F0` (1280 px, SĐT giả `0900002271`). Cả hai 0,5 kg Cá thu, "Chờ
thanh toán", cổng SePay bị chặn trong trình duyệt, không gọi IPN. AuditLog staging có thêm 2 dòng: pause id 216, resume id 217.
**Trạng thái cuối: staging đang nhận đơn.**

## Chưa kiểm

- OS-2 trên staging với đơn chuyển thiếu thật (cần IPN sandbox, không thuộc quyền QA tổng).
- Quyền theo Group khác `owner` trên staging (chưa có tài khoản).
- OS-1-AC8 trên staging (cần làm hỏng máy chủ, không làm).
- Máy thật (iPhone, Android); chỉ chạy Chromium 360 và 1280.

## Lệnh đã chạy (output tóm tắt)

```text
python3 -m venv backend/.venv && pip install -r backend/requirements.txt         → OK
cd frontend && npm ci ; cd erp-console && npm ci                                 → found 0 vulnerabilities (cả hai)
python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow
  → PASS general_rules: 224 đạt, 0 lỗi, 1 bỏ qua · PASS full_flow: 192 đạt, 0 lỗi, 0 bỏ qua · EXIT 0
cd backend && DJANGO_SECRET_KEY=test manage.py test apps.sales.shop_ordering --parallel 1
  → Ran 25 tests in 1.665s · OK (skipped=1)
(kịch bản tạm) /tmp/qatong1227/staging_walk.py  → == staging_walk: 35 PASS, 0 FAIL ; FINALLY resume 200 {'paused': False, 'paused_since': None}
(kịch bản tạm) /tmp/qatong1227/leak_scan.py     → 58 PASS, 2 dương tính giả (đã soát tay, xem mục Rò dữ liệu cá nhân)
curl staging: ordering-status 200 + no-store; pause/resume/shop-ordering/attention không token 401; lookup 2 đơn thử 200 không PII
```

Runner e2e chỉ chạy local (backend SQLite tạm, Shop và ERP build `USE_MOCK=0` trên cổng 8000/3000/3100), giống các lần QA tổng trước.
Phần staging kiểm bằng trình duyệt và API như trên.
