# QA tổng đợt 28/12 trên staging, trước khi lên production · lần 1 · 2026-12-28

```mermaid
flowchart TD
  A["Chạy lại hồi quy Shop và ERP trên máy, bản main"] --> B["Gọi tick trên staging: dọn đơn hết giờ giữ hàng"]
  B --> C["Gọi cổng chỉ xem: đủ dòng, sai mã bị từ chối, không sửa được"]
  C --> D["Quét API công khai và cổng: không giá vốn, không dữ liệu khách"]
  D --> E["Chủ thử tạm ngưng rồi mở lại, Shop đặt đơn được ngay"]
  E --> F["Xem trang đơn thiếu tiền và trang đơn thật ở 360 và 1280"]
  F --> G{"Đạt hết tiêu chí?"}
  G -- "đạt" --> H["APPROVED: được xin Duy lên thật"]
  G -- "chưa" --> I["REJECTED: không mở gate lên thật"]
```

> Vai `qa-tester`, chế độ **QA tổng** (worker Claude Opus 5.5) · main `afdf7793`. Staging: API `api:v37` revision
> `cangca-api-staging-00039-csm`, adapter `adapter:v6` (`cangca-adapter-staging-00005-cx7`), Shop build lại 28/12 (`/version.json` =
> `v37`), ERP không đổi từ 27/12. Production đang `api:v34`. Mã chỉ xem staging, token nội bộ staging và mật khẩu Chủ thử đọc thẳng vào
> biến, **không in, không ghi file, không có trong báo cáo**. Dữ liệu người nhận đều **giả**. Không gọi API production, không đọc secret
> production, không đổi cấu hình staging, không gọi IPN. Kịch bản và ảnh ở `/tmp/qatong1228/` (ngoài git, **không commit**).

## Kết luận: **APPROVED**. Cả đợt (OS-1, OS-2, CV-1, OS-2 N1 N5, S4, S10, adapter `/health`) đủ điều kiện xin Duy lên thật

- Không có lỗi Critical, High hay Medium. Không rò giá vốn, không rò dữ liệu khách ở API công khai lẫn cổng `/api/osin/v1/*`.
- CV-1 chạy thật trên staging: tick đúng token huỷ đúng 5 đơn thử quá hạn của QA lô S4 và nhả hàng, gọi lại ngay thì không làm gì thêm;
  không token, sai token đều 401, `GET` 405; thân trả về chỉ có số đếm và cờ.
- S4: sai mã, không mã, token nhân viên đều 401 cùng một thân với mọi view, mọi phương thức; đúng mã mà ghi thì 405; mã cổng gọi 9 API
  khác đều 401. F1 (CORS) đánh giá lại: **không có rủi ro thật**, chỉ là tài liệu 02b viết sai (xem mục S4).
- **Staging đang nhận đơn** sau khi thử: `ordering-status` trả `{"paused":false,"paused_since":null}`.
- 4 ghi nhận mức Low, không chặn, và một danh sách việc phải làm khi lên production (cuối báo cáo). Trong đó **G2 là bắt buộc**: production
  phải trỏ `OSIN_PORTAL_ADAPTER_HEALTHZ_URL` tới `/health`, không phải `/healthz` như ví dụ trong runbook.

## Tổng

| Nhóm | Số ca | ✅ | ❌ | ⏸ |
|---|---|---|---|---|
| CV-1 AC1–AC7 trên staging + QA lô | 7 | 7 (AC2, AC4, AC6, AC7 thấy trên staging; AC1, AC3, AC5 theo QA lô + test) | 0 | 0 |
| S4-AC1…AC6 + S10-AC3 trên staging (kịch bản `s4.py`) | 95 | 95 (9 lỗi đầu là lỗi kịch bản của em, chạy lại đạt, xem Lệnh) | 0 | 0 |
| Đi luồng Shop + ERP staging (tạm ngưng, mở lại, đặt đơn 360 + 1280, AuditLog, cổng lúc tạm ngưng) | 36 | 36 | 0 | 0 |
| Trang đơn thật trên Shop staging (tra đơn 360 + 1280) | 12 | 12 | 0 | 0 |
| Quét rò rỉ API công khai staging (18 endpoint + attention + 401) | 60 | 58 | 0 | 2 dương tính giả, như 27/12 |
| N1, N5 (`shop_pause_underpaid_hold.py`, bản build `main`) | 32 | 32 | 0 | 0 |
| Hồi quy `general_rules` + `full_flow` (local, `main`) | 417 | 416 | 0 | 1 (axe-core không có sẵn, như các lần trước) |
| Test backend chọn lọc (`osin_portal`, tick, `shop_ordering`) | 73 | 71 | 0 | 2 (bỏ qua có sẵn: ca chỉ chạy trên Postgres CI) |
| Test backend toàn bộ (local SQLite, tuần tự) | 4412 | 4391 | 0 | 21 (bỏ qua có sẵn) |

## CV-1 · Tick chạy luôn việc quá hạn gọi xác nhận

"STG" là gọi thật lên staging bằng `/tmp/qatong1228/bin/tick.py` lúc 18:42Z 27/12 (01:42 giờ VN 28/12). "LÔ" là bằng chứng QA lô
(`04-qa-report.md` cùng thư mục, backend thật trên máy). "BE" là test em chạy lại trong lượt này.

| AC | Kết quả | Bằng chứng |
|---|---|---|
| AC1 chuyển Quản lý | ✅ LÔ + BE · STG một phần | STG: thân có khoá `escalated` là số nguyên (`0`, staging không có phiếu gọi `PENDING` quá cửa sổ: `call_tasks` chỉ có 1 dòng `confirm` còn trong hạn và 1 dòng `refund`). Sau tick, `health.checks.confirmation_job_last_run_at` đổi từ `18:22:00Z` sang `18:42:39Z`, tức bước gọi xác nhận đã chạy hết và ghi mốc. Chuyển phiếu thật thì theo LÔ (P1 `PENDING` → `ESCALATED`) |
| AC2 cờ tự huỷ tắt | ✅ STG + LÔ | Staging không đặt `CONFIRMATION_AUTO_CANCEL_ENABLED`: `auto_cancelled: 0`, `blocked: 0`. Dòng `confirm` trong `call_tasks` vẫn còn sau tick |
| AC3 cờ bật | ✅ LÔ | Không bật cờ trên staging (không được đổi cấu hình) |
| AC4 lặp lại | ✅ STG + LÔ | Tick lần 2 ngay sau đó: `{"ok":true,"cancelled":0,"escalated":0,"auto_cancelled":0,"blocked":0,"confirmation_ok":true}`, 217 ms |
| AC5 một bước lỗi | ✅ BE + LÔ | Không ép lỗi được trên staging. `test_internal_tick_confirmation` (3 ca `test_ac5_*`) xanh trong lượt này |
| AC6 dữ liệu cấm | ✅ STG + LÔ | Thân đúng 6 khoá `ok, cancelled, escalated, auto_cancelled, blocked, confirmation_ok`. Log Cloud Run của staging quanh lúc tick (18:42:30–18:42:50Z, 32 dòng): không có SĐT; mã đơn chỉ xuất hiện trong dòng truy cập do chính em gọi `GET /api/sales/orders/?q=<mã>` để đối chiếu, tick không ghi mã đơn nào |
| AC7 quyền | ✅ STG | Không header: `401 {"detail":"Sai service token."}`. Sai token: 401 cùng thân. `GET` đúng token: 405. Không bước nào chạy (5 đơn vẫn `BOOKED` tới lúc gọi đúng token) |

**Việc 7, dọn đơn thử QA lô S4:** trước tick, cả 5 đơn `SO261228-595AE0`, `-8F23F0`, `-B54678`, `-171231`, `-9E3FEF` là `BOOKED`, hết giờ giữ
lúc 18:36Z. Sau tick lần 1 (`cancelled: 5`):

- ERP (token Chủ thử, `GET /api/sales/orders/?q=<mã>`): cả 5 đơn là `AUTO_CANCELLED`.
- Cổng `holding_orders`: cả 5 dòng `stock_released: true`, tức đã nhả 5 × 0,5 kg cá thu.
- Cổng `health`: trước tick là `ok:false` (có đơn treo quá 5 phút ân hạn), sau tick về `ok:true`, `ttl_job_last_run_at` = `18:42:39Z`.
  Đây cũng là bằng chứng S4 phát hiện được job TTL chết (02b §3.1).

**Tick lần 2 (19:14Z), dọn đơn thử của chính em** (`SO261228-836A08` 360 px, `SO261228-A71BE9` 1280 px, 0,5 kg cá thu mỗi đơn, đã mở
cổng thanh toán, hết giờ giữ lúc 19:13:45Z): `{"cancelled":2,"escalated":0,"auto_cancelled":0,"blocked":0,"confirmation_ok":true}`, gọi lại
ngay thì toàn 0. Cả 2 đơn `AUTO_CANCELLED`, `stock_released:true`, `health.ok:true`. Lần gọi này mất **10,3 s** vì API staging vừa ngủ
(khởi động nguội); lần sau 235 ms. Cloud Scheduler mặc định chờ 3 phút nên không sao, chỉ ghi để biết.

## S4 · Cổng chỉ xem cho đội trực osin

Gọi thật `https://cangca-api-staging-…run.app/api/osin/v1/<view>` bằng `/tmp/qatong1228/bin/s4.py` và `snap.py`.

| AC | Kết quả | Bằng chứng (staging) |
|---|---|---|
| S4-AC1 đủ các dòng "Có" | ✅ | 6 view có dữ liệu đều 200, `schema: osin.portal/v1`, `env: staging`, `complete: true`, `Cache-Control: no-store`, `nosniff`. `holding_orders` thấy đúng 5 đơn QA lô (trước tick) rồi chuyển `stock_released:true` (sau tick). `call_tasks` thấy `refund`/`owner` và `confirm`/`customer_service`. `payment_mismatches` rỗng vì staging không có khoản lệch (⏸ dòng thật, như QA lô) |
| S4-AC2 dữ liệu cấm | ✅ | Xem mục "Rò dữ liệu". Lúc Chủ thử tạm ngưng: `ordering_pause` = `paused:true`, `reason:"STOCK_UPDATE"`, `by_staff_alias:"owner"`, không có chuỗi `qa_owner` |
| S4-AC3 không quyền | ✅ | 5 kiểu (không header, sai mã, `Token <mã cổng>`, `Bearer <token Chủ>`, `Token <token Chủ>`) × 3 view (`health`, `no_such_view`, `bank_feed`) × 3 phương thức (`GET`, `POST`, `DELETE`) = 45 lời gọi: **đều 401, thân giống hệt từng byte** `{"detail":"Không có quyền.","code":"unauthorized"}`. Không lộ view nào có hay không, không lộ 405 |
| S4-AC3 mã cổng sang API khác | ✅ | `Bearer` và `Token <mã cổng>` gọi `/api/sales/orders/`, `/sales/payments/`, `/dashboard/attention/`, `/auth/me/`, `/staff/`, `/sales/shop-ordering/`, `/audit-logs/`, `/inventory/batches/`, `/reports/batches/`, `/reports/period/`: **đều 401** |
| S4-AC4 chỉ xem | ✅ | Đúng mã: `POST`, `PUT`, `PATCH`, `DELETE` vào `holding_orders` đều 405 |
| S4-AC5 lỗi khác "không có gì" | ✅ | `reported_paid`, `checkout_errors`, `bank_feed`: 501, `complete:false`, `items:[]`. Đúng mã + view lạ: 404 `unknown_view`. Vượt tần suất: 429 `throttled` (em vô tình chạm trần 60/phút trong lúc chạy kịch bản, chờ 65 s thì về 200) |
| S4-AC6 bán hàng không chậm | ✅ LÔ | QA lô đo 720 lời gọi, p95 ≤ 150 ms. Lượt này: `health` 212–313 ms, tick 1,6 s lần đầu (huỷ 5 đơn) và 217 ms lần sau; Shop đặt đơn 360 và 1280 bình thường |
| S10-AC3 khách nhận bản cũ thì nhận ra | ✅ | `https://cangca-loc-staging.web.app/version.json` (cả URL trơn và `?t=`): 200 `{"version":"v37"}`, `Cache-Control: no-cache, max-age=0`, `application/json`. `release.frontend_version_expected` = `v37`: khớp. Phần QA lô còn ⏸ nay đã kiểm xong |

### F1 (CORS cho origin Shop) đánh giá lại: Low, chỉ là tài liệu viết sai, không có rủi ro thật

- **Vì sao xảy ra:** `django-cors-headers` áp cho mọi đường dẫn vì `CORS_URLS_REGEX` mặc định là `r"^.*$"`
  (`corsheaders/conf.py:67-68`); settings Cá Về không đặt biến này, chỉ đặt `CORS_ALLOWED_ORIGINS` theo env (`backend/config/settings.py:180-184`).
  Vì vậy `/api/osin/` cũng nhận preflight của origin Shop và ERP staging như mọi API khác.
- **Đo lại trên staging:** preflight `OPTIONS` từ `cangca-loc-staging.web.app` và `cangca-erp-staging.web.app` trả
  `access-control-allow-origin: <origin đó>`, `allow-headers` có `authorization`. **Không có `access-control-allow-credentials`**
  (`CORS_ALLOW_CREDENTIALS` mặc định `False`, `corsheaders/conf.py:26-27`). Origin lạ `https://evil.example`: không có header nào.
- **Cổng có cần CORS không:** không. Nhà máy gọi máy tới máy, không qua trình duyệt.
- **Rủi ro khi trình duyệt gọi được:** gần như không có.
  - Cổng chỉ nhận `Authorization: Bearer <mã>`, không dùng cookie hay session (`authentication_classes = []`). Trình duyệt không tự gửi mã,
    nên trang Shop hay ERP, kể cả trang bị chèn mã độc, chỉ đọc được nếu đã **có sẵn mã**. Mà ai có mã thì gọi thẳng bằng `curl` được,
    không cần CORS.
  - CORS chỉ mở cho đúng origin của chính Cá Về, không mở cho trang lạ.
  - Mã cổng không nằm trong bản build Shop hay ERP, không nằm trong repo.
- **Đề xuất (không chặn lên thật):** sửa câu ở 02b §1.3 cho đúng thực tế. Nếu muốn khít thiết kế thì đặt
  `CORS_URLS_REGEX = r"^/api/(?!osin/).*$"` ở lô sau, kèm một test có header `Origin` của Shop.

## Ngoại lệ, biên, ca ngoài đường thuận (staging)

| Ca | Kết quả |
|---|---|
| Tick gọi lặp ngay sau lần đầu | ✅ không huỷ hay chuyển thêm |
| Tick không token hoặc sai token **trước** khi đơn được dọn | ✅ 401, 5 đơn vẫn `BOOKED` |
| `health` khi có đơn treo quá hạn mà job chưa chạy | ✅ `ok:false`, `complete:true` (phân biệt "hệ thống có vấn đề" với "không đọc được") |
| Đơn hết giờ giữ vừa bị huỷ vẫn hiện trong `holding_orders` (cửa sổ 60 phút) | ✅ `stock_released:true` |
| Lúc Shop đang tạm ngưng, đọc cổng `ordering_pause` | ✅ mã vai `owner`, không tên đăng nhập |
| Mở thẳng checkout lúc tạm ngưng, gọi thẳng API tạo đơn lúc tạm ngưng | ✅ màn tạm ngưng; API 503 `SHOP_PAUSED`, không tạo đơn |
| Mở lại xong đặt **ngay** ở cả 360 và 1280 | ✅ đặt được, `SO261228-836A08`, `SO261228-A71BE9` |
| Adapter vừa ngủ (scale về 0) lúc `health` gọi | ⚠ `payment_adapter_ok:false` ở lần đầu, xem G1 |

## Shop: trang đơn thiếu tiền (N5) và luồng mua chính

| Ca | Kết quả | Bằng chứng |
|---|---|---|
| N5 trang đơn `payment_short`: đúng 1 chữ "Tổng tiền đơn", tóm tắt 720.000đ / 500.000đ / 220.000đ, 360 + 1280 | ✅ | `shop_pause_underpaid_hold.py` trên bản build `main` `USE_MOCK=0`: 32 PASS. Ảnh `shots_local/order-payment-short-{360,1280}.png` em xem trực tiếp: một dòng "Tổng tiền đơn", phần "Món trong đơn" chỉ có từng món |
| N5 có mã giảm giá | ✅ | Dòng `Mã giảm giá (CA50)` −50.000đ, vẫn một "Tổng tiền đơn" |
| N1 `503 SHOP_CLOSED` giữ màn cũ | ✅ | cùng kịch bản, 360 + 1280 |
| N5 trên staging thật | ⏸ | Muốn có đơn `payment_short` phải gọi IPN sandbox, QA tổng không được gọi. Shop staging build từ cùng `main` với bản em kiểm |
| Luồng mua chính 360 + 1280 trên staging | ✅ | Giỏ → checkout → điền dữ liệu giả → đặt đơn 201, phản hồi không có tên/SĐT/địa chỉ, URL không có SĐT, 0 lỗi JS, không cuộn ngang. Ảnh `shop-checkout-form-*`, `shop-paused-*` |
| Trang đơn thật sau khi đặt (tra bằng mã đơn + SĐT giả) | ✅ | 360 và 1280: thấy mã đơn, "Cá Về đang giữ hàng cho bạn trong 29:xx", 70.000đ, nút "Thanh toán lại"; không hiện tên, SĐT, địa chỉ người nhận; 0 lỗi JS. Ảnh `shop-order-page-{360,1280}.png` |
| Tạm ngưng rồi mở lại | ✅ | Chủ thử bấm trên ERP 1280, Shop 360 + 1280 hiện màn tạm ngưng, giỏ còn, vẫn xem hàng. Bấm "Mở lại" thì `ordering-status` về `paused:false` ngay. AuditLog id 240 (pause, `reason_code: STOCK_UPDATE`), 241 (resume, `paused_minutes: 0`), `note` rỗng |

Ghi chú: ảnh `shop-after-order-*.png` trắng vì sau khi đặt, Shop chuyển sang cổng thanh toán mà kịch bản chặn (giống 27/12). Trang đơn của
Cá Về được chụp riêng bằng tra đơn như trên.

## Hồi quy OS-1, OS-2 (đã APPROVED 27/12, staging đổi image)

| Ca | Kết quả |
|---|---|
| OS-1-AC1, AC4, AC6, AC7, AC9 trên staging (ERP 1280 + 360, Shop 360 + 1280, AuditLog) | ✅ 36/36 trong `staging_walk.py` |
| OS-1-AC5 chưa đăng nhập gọi `shop-ordering/` | ✅ 401 |
| OS-2-AC3, AC6 `/api/dashboard/attention/` (Chủ thử) có khối `underpaid_held` đúng 3 khoá, không giá vốn, không dữ liệu khách; không token 401 | ✅ |
| `apps.sales.shop_ordering` (gồm `test_underpaid_hold`) | ✅ trong 73 test chọn lọc |
| OS-2-AC1, AC2 (job có huỷ hay không với đơn chuyển thiếu) | ✅ BE + QA lô 27/12. Staging nay **đã** có cách gọi tick tay; nhưng vẫn không có đơn chuyển thiếu thật (cần IPN) |

## Phân quyền

| Ai | API nghiệp vụ | Cổng `/api/osin/v1/*` | Tick nội bộ |
|---|---|---|---|
| Chủ thử (`owner`) token ERP | ✅ 200 (orders, attention, shop-ordering, audit-logs) | ✅ 401 (cả `Token` và `Bearer`) | — |
| Mã cổng | ✅ 401 ở 10 API nghiệp vụ | ✅ 200 GET, 405 ghi, 404 view lạ, 501 view chưa làm | — |
| Chưa đăng nhập | ✅ 401 (attention, shop-ordering) | ✅ 401 | ✅ 401 |
| Token nội bộ staging | — | — | ✅ 200 `POST`, 405 `GET` |
| `manager`, `warehouse_staff`, `delivery_staff`, `customer_service` | theo test backend và QA lô | theo `osin_portal/tests/test_auth.py` (token 5 Group → 401) | — |

Staging vẫn chỉ có tài khoản Chủ thử (G2 của QA tổng 27/12 chưa làm).

## Rò giá vốn (staging)

| Chỗ | Kết quả |
|---|---|
| `GET /api/shop/catalog/` và chi tiết cả 12 món, `ordering-status`, `site-info`, `content/entries`, `categories`, `footer-links` | ✅ không có khoá `cost`, `landed`, `margin`, `cogs`, `sellable`, `unit_cost`, `purchase_price`, `supplier`; chi tiết món chỉ có `availability`, `stock_level`, không số kg tồn |
| `/api/dashboard/attention/` (Chủ thử) | ✅ không có |
| Cổng, cả 9 view | ✅ không có khoá `cost`, `landed_unit_cost`, `unit_cost`, `cogs`, `margin`, `profit`, `pnl`, `supplier`; `amount` là giá bán đơn (`"70000"` = 0,5 kg × 140.000đ) |

## Rò dữ liệu cá nhân (staging)

| Chỗ | Kết quả |
|---|---|
| Cổng, cả 9 view | ✅ không khoá `name`, `customer_name`, `recipient_*`, `phone`, `address`, `email`, `username`, `display_name`, `user_id`, `id`, `bank_txn_*`, `account_number`, `raw_payload`, `note`, `claimed_by`, `assigned_to`; không chuỗi dạng SĐT, không `@`, không `qa_owner` |
| Thân tick và log Cloud Run lúc tick | ✅ chỉ số đếm và cờ, xem CV-1 AC6 |
| Catalog, content | ✅ không khoá dữ liệu khách, không chuỗi dạng SĐT |
| `site-info` | ✅ máy quét báo 2 chỗ, cả hai **dương tính giả** như 27/12: khoá cờ `address_search_enabled` và hotline **người bán** trong `confirmation_policy`, trùng `seller.phone` (thông tin bắt buộc công khai). Báo cáo không chép số này |
| Phản hồi tạo đơn, URL Shop, trang đơn tra bằng SĐT | ✅ không có tên, SĐT hay địa chỉ giả |
| `GET /api/shop/orders/lookup/` | ✅ bị chặn, chỉ nhận POST |
| AuditLog pause/resume | ✅ `note` rỗng, không dữ liệu khách |
| Báo cáo, ảnh | ✅ chỉ dữ liệu giả ("Nguyễn Thử Tổng Hai", `09000022xx`, "28 Đường Thử QA") |

## Hồi quy

| Bộ | Kết quả |
|---|---|
| `general_rules` | 224 đạt, 0 lỗi, 1 bỏ qua (axe-core) |
| `full_flow` | 192 đạt, 0 lỗi |
| `shop_pause_underpaid_hold.py` | 32 đạt, 0 lỗi |
| Test backend chọn lọc | `Ran 73 tests in 1.192s` · `OK (skipped=2)` |
| Test backend toàn bộ | `Ran 4412 tests in 243.063s` · `OK (skipped=21)`; `makemigrations --check --dry-run` → `No changes detected` |
| Shop, ERP staging trong lúc thử | 0 lỗi JS, không cuộn ngang ở 360 |

## Lỗi

Không có lỗi chặn. Ghi nhận (không chặn, gửi điều phối viên):

- **G1 · Low · cổng S4:** lần gọi `health` đầu tiên trong lượt (18:25Z) trả `payment_adapter_ok:false` dù adapter vẫn sống. Gọi thẳng
  adapter `/health` ngay sau đó: 200, 0,16–0,22 s. Một phút sau (hết cache 60 s), `health` trả `true`. Nguyên nhân gần chắc là adapter
  staging đang ngủ (scale về 0), lần thức dậy lâu hơn hạn 0,5 s mà backend chờ (02b §3.1), rồi kết quả `false` được giữ 60 s. Trên production
  thì nhà máy có thể báo động giả "adapter chết" vào sáng sớm, lúc ít đơn. Hướng xử lý (Duy chọn, không chặn): nhà máy chỉ báo khi `false`
  lặp 2 lần liền, hoặc tăng hạn chờ lên khoảng 2 s, hoặc đặt adapter production `min-instances=1` (tốn tiền).
- **G2 · Low · runbook, phải làm đúng khi lên thật:** `doc/ops/moi-truong.md` mục "Cấp, xoay và thu hồi mã chỉ xem", bước 2, ví dụ
  `OSIN_PORTAL_ADAPTER_HEALTHZ_URL=…/healthz`. Nhưng Cloud Run chặn `/healthz` trên `*.run.app`, nên staging đã đổi sang `/health` (nhật ký
  28/12). Production phải dùng `https://cangca-adapter-675411800433.asia-southeast1.run.app/health`, và adapter production phải lên `adapter:v6`
  **trước**. Đề nghị sửa ví dụ trong runbook.
- **G3 · Low · tài liệu:** F1 của QA lô, xem mục S4. Sửa câu CORS ở 02b §1.3, hoặc thêm `CORS_URLS_REGEX` ở lô sau.
- **G4 · thông tin · nhãn phiên bản:** staging đặt `APP_VERSION=v37`, còn runbook ví dụ `api:v37`. Không sai, vì nhà máy chỉ so
  `frontend_version_expected` với `version.json`. Nhưng production nên chọn **một** kiểu và giữ `SHOP_RELEASE_VERSION` lúc build Shop **đúng
  bằng** `SHOP_EXPECTED_VERSION` (hoặc `APP_VERSION`), nếu không nhà máy sẽ báo "khách chưa dùng bản mới" sai.
- Vẫn còn từ QA tổng 27/12: staging chưa có Cloud Scheduler gọi tick (nay gọi tay được), chưa có tài khoản thử cho 4 Group khác `owner`.

## Đơn thử trên staging

| Đơn | Ai tạo | Trạng thái cuối |
|---|---|---|
| `SO261228-595AE0`, `-8F23F0`, `-B54678`, `-171231`, `-9E3FEF` | QA lô S4 | `AUTO_CANCELLED` bằng tick 18:42:39Z, đã nhả hàng |
| `SO261228-836A08` (360, SĐT giả `0900002282`), `SO261228-A71BE9` (1280, SĐT giả `0900002281`) | QA tổng (em) | `AUTO_CANCELLED` bằng tick 19:14:20Z (`cancelled: 2`), đã nhả hàng (`stock_released:true`) |

AuditLog staging có thêm 2 dòng: pause id 240, resume id 241. **Trạng thái cuối: staging đang nhận đơn.**

## Chưa kiểm

- N5 trên staging với đơn thiếu tiền thật, `payment_mismatches` với dòng thật (cần IPN sandbox, không thuộc quyền QA tổng).
- CV-1 AC1 chuyển phiếu thật trên staging (staging không có phiếu gọi quá cửa sổ), AC3 bật cờ (không đổi cấu hình staging), AC5 ép lỗi.
- Cloud Scheduler thật gọi tick (staging không có lịch; production có `cangca-ttl-trigger`).
- Quyền theo Group khác `owner` trên staging (chưa có tài khoản).
- Máy thật (iPhone, Android); chỉ chạy Chromium 360 và 1280.

## Việc trước và khi lên production (Duy duyệt rồi mới làm)

Production đang `api:v34`, nên lần lên này gồm OS-1, OS-2, CV-1, N1, N5, S4, S10 và adapter `/health`.

**1. Thứ tự deploy** (cùng image đã chạy ở staging, không build lại backend):

1. **Adapter** `adapter:v6` lên `cangca-adapter`. Chỉ thêm `GET /health`, IPN không đổi. Kiểm: `GET …/health` 200, IPN không khoá vẫn 401.
2. **Migrate production** bằng job `cangca-migrate` đổi image sang `api:v37`. Phải thấy 4 migration chỉ thêm: `sales.0026_shoporderingstatus`,
   `sales.0027_grant_pause_shop_ordering`, `sales.0028_osin_portal_indexes`, `delivery.0012_deliverynote_status_index`. Bảng còn nhỏ nên
   tạo chỉ mục chỉ mất vài trăm ms.
3. **API** `api:v37` lên `cangca-api`, đổi biến trong **một lệnh** `gcloud run services update … --update-env-vars …` (xem mục 2). Giữ revision
   v34 để quay lại.
4. **Shop production** build lại (OS-1 màn tạm ngưng, N1, N5, `version.json`): lệnh production ở `moi-truong.md` mục Deploy, kèm
   `SHOP_RELEASE_VERSION=<đúng giá trị SHOP_EXPECTED_VERSION> node scripts/write-version.mjs`. Vẫn không truyền `NEXT_PUBLIC_PWA_MODE` nếu Duy
   chưa duyệt.
5. **ERP production** build lại (dải tạm ngưng, nút tạm ngưng/mở lại, khối `underpaid_held`; ERP đã đổi 28 file từ v34), rồi **đăng lại
   `/guide/`** bằng `scripts/guide_doc/publish_guide.py --site cangca-erp`.
6. **Smoke:**
   - `ordering-status` 200 `paused:false` + `no-store`.
   - `pause/` không token 401.
   - Cổng production với mã production: `health` 200 `env:"production"`, `ok:true`.
   - `release.frontend_version_expected` khớp `https://<shop>/version.json?t=…`.
   - Sau ≤ 15 phút xem log `cangca-ttl-trigger`: `POST /api/internal/jobs/periodic-tick/` 200, `confirmation_ok:true`.

**2. Biến môi trường production cho S4, S10** (trên `cangca-api`):

| Biến | Giá trị | Ghi chú |
|---|---|---|
| `OSIN_PORTAL_ENV` | `production` | Bắt buộc. Thiếu thì cổng tắt (401) |
| `OSIN_PORTAL_KEY_SHA256` | băm của **mã production mới**, sinh bằng `manage.py issue_osin_portal_key` | Khác mã staging. Mã gốc chỉ giao nhà máy |
| `APP_VERSION` | nhãn bản (vd `v37`) | Đặt lại mỗi lần deploy backend |
| `SHOP_EXPECTED_VERSION` | bằng `SHOP_RELEASE_VERSION` lúc build Shop | G4 |
| `OSIN_PORTAL_ADAPTER_HEALTHZ_URL` | `https://cangca-adapter-675411800433.asia-southeast1.run.app/health` | **`/health`, không phải `/healthz`** (G2) |
| `SEPAY_ENV` | phải đang là `PRODUCTION` | Lệch với `OSIN_PORTAL_ENV` thì `health.ok:false` |
| `CONFIRMATION_AUTO_CANCEL_ENABLED` | **giữ chưa đặt** | CV-1 chỉ chuyển Quản lý; bật tự huỷ chờ `legal-vn` duyệt câu thông báo huỷ (`moi-truong.md`, bảng job) |

Các biến còn lại (`OSIN_PORTAL_MAX_ITEMS`, `…RECENT_RELEASE_MINUTES`, `…STATEMENT_TIMEOUT_MS`, `THROTTLE_OSIN_PORTAL_IP`) để mặc định.

**3. Lưu ý vận hành**

- **CV-1 lần tick đầu ở production:** lệnh `process_confirmation_deadlines` chưa từng có lịch chạy ở production. Vì vậy lần tick đầu có thể
  chuyển **một loạt** phiếu gọi `PENDING` đã quá cửa sổ lên Quản lý cùng lúc (không huỷ đơn nào vì cờ tắt). Nên báo trước Lộc và Quản lý,
  hoặc trước khi deploy chạy lệnh chỉ đọc `check_confirmation_job_health` để biết số phiếu sẽ chuyển.
- Quay lại: chuyển traffic về revision v34, build lại Shop và ERP bản trước. Migration chỉ thêm nên v34 vẫn chạy được trên DB đã migrate.
- Lần đầu production có khoản lệch thật: mở `payment_mismatches` xem bằng mắt một lần (QA lô và QA tổng chưa thấy dòng thật).

## Lệnh đã chạy (output tóm tắt)

```text
python3 -m venv backend/.venv && pip install -r backend/requirements.txt      → VENV_OK
cd frontend && npm ci ; cd erp-console && npm ci                              → found 0 vulnerabilities (cả hai)
python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow
  → == general_rules: 224 PASS, 0 FAIL, 1 SKIP · == full_flow: 192 PASS, 0 FAIL, 0 SKIP · EXIT 0
python3 frontend/e2e/shop_pause_underpaid_hold.py --shots-dir /tmp/qatong1228/shots_local
  → == shop_pause_underpaid_hold: 32 PASS, 0 FAIL · EXIT 0
cd backend && DJANGO_SECRET_KEY=test manage.py test apps.osin_portal apps.sales.orders.tests.test_internal_tick_confirmation \
    apps.sales.orders.tests.test_internal_tick apps.sales.shop_ordering --parallel 1
  → Ran 73 tests in 1.192s · OK (skipped=2)
cd backend && DJANGO_SECRET_KEY=test manage.py test --parallel 1
  → lần 1: FAILED (errors=37), cả 37 là "Missing staticfiles manifest entry" vì em quên bước collectstatic một lần
  → chạy collectstatic (154 file) rồi chạy lại: Ran 4412 tests in 243.063s · OK (skipped=21)
manage.py makemigrations --check --dry-run → No changes detected
(kịch bản tạm) tick.py      → không token 401 · sai token 401 · GET 405 · tick 1: 200 {cancelled:5, escalated:0, auto_cancelled:0,
                               blocked:0, confirmation_ok:true} · tick 2: 200 toàn 0
(tick lần 2 19:14Z)        → tick 1: 200 10343 ms {cancelled:2, …, confirmation_ok:true} · tick 2: 200 235 ms toàn 0 · 2 đơn AUTO_CANCELLED
(kịch bản tạm) snap.py      → trước: 5 đơn BOOKED, health ok:false (18:42Z) · sau: 5 đơn AUTO_CANCELLED, stock_released:true, health ok:true
(kịch bản tạm) s4.py        → 86 PASS, 9 FAIL lần đầu. 9 FAIL đều do kịch bản của em: đọc header phân biệt hoa thường (6), chạm trần
                               60/phút (1), sai đường /reports/pnl/ (2). Chạy lại sau 65 s: 6 view no-store + nosniff, view lạ 404
                               unknown_view, /reports/batches/ và /reports/period/ 401 → 95/95
(kịch bản tạm) staging_walk.py → == staging_walk: 36 PASS, 0 FAIL ; FINALLY resume 200 {'paused': False, 'paused_since': None}
(kịch bản tạm) order_page.py   → 12 PASS (360 + 1280)
(kịch bản tạm) leak_scan.py    → 58 PASS, 2 dương tính giả (đã soát tay)
curl version.json staging   → 200 {"version":"v37"}, cache-control: no-cache, max-age=0
gcloud logging read (staging, 18:42:30–18:42:50Z, chỉ đọc) → 32 dòng, 0 SĐT, tick không ghi mã đơn
```

Runner e2e chỉ chạy local (backend SQLite tạm, Shop và ERP build `USE_MOCK=0` trên cổng 8000/3000/3100). Cổng trống trước khi chạy và đã
được trả lại sau khi chạy. Phần staging kiểm bằng trình duyệt và API như trên.
