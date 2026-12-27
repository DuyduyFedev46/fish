# QA — S4, S10 cổng chỉ xem cho đội trực osin (staging) · lần 1 · 2026-12-28

```mermaid
flowchart TD
  A["Gọi đủ 9 view, sai mã, sai phương thức trên staging"] --> B["Đo 60 lần mỗi view, hai lượt"]
  B --> C["Đặt đơn thử lúc cổng bị gọi mỗi giây"]
  C --> D["Quét thân trả về: khoá và giá trị cấm"]
  D --> E["Thử token nhân viên và mã cổng chéo sang API khác"]
  E --> F["Thử tạm ngưng thật rồi mở lại, xem bí danh người bấm"]
  F --> G["Kiểm version.json bằng emulator Firebase local"]
  G --> H{"Có lỗi Critical, High, Medium?"}
  H -- "không" --> I["APPROVED"]
  H -- "có" --> J["REJECTED"]
```

> Vai `qa-tester` (worker Claude Sonnet 5.5). Nhánh `claude/osin-portal`. Staging: API `api:v37`, `APP_VERSION=v37`.
> Điều phối đổi revision giữa lượt kiểm (adapter `/health`): API `cangca-api-staging-00039-csm`, adapter
> `cangca-adapter-staging-00005-cx7` (`adapter:v6`). Cổng đọc trực tiếp `https://cangca-api-staging-675411800433.asia-southeast1.run.app/api/osin/v1/<view>`.
> Mã chỉ xem và token Chủ thử đọc vào biến, **không in, không ghi vào báo cáo**. Dữ liệu người nhận đều giả.
> Script đo để ở `/tmp/qas4/` (ngoài git, không commit).

## Kết luận: **APPROVED**

- Không có lỗi Critical, High hay Medium. Cả 6 view đều trả dưới 1 s ở p95 (cao nhất 150 ms), S4-AC6 không thấy chậm đi.
- Thân trả về không có tên, SĐT, địa chỉ, email, giá vốn, số tài khoản; khoá mỗi view **bằng đúng** danh sách 02b §3.
- `payment_adapter_ok` giờ là `true` (sau khi điều phối trỏ tới `/health` của adapter).
- **Chưa kiểm** (⏸, ghi rõ bên dưới): `version.json` trên Shop staging thật (Shop staging chưa build lại, trả 404), `payment_mismatches`
  với dòng thật (staging không có khoản lệch), `ttl_job_last_run_at` (staging chưa có job nền).
- 3 ghi nhận mức Low, không chặn (mục "Phát hiện").

## Tổng

| Nhóm | Số ca | ✅ | ❌ | ⏸ |
|---|---|---|---|---|
| Mã trả về (9 view, sai mã, phương thức, trailing slash, view lạ) | 24 | 24 | 0 | 0 |
| Hiệu năng p95 (6 view × 60 lần, hai lượt) | 12 | 12 | 0 | 0 |
| Bán hàng không chậm (S4-AC6) | 4 | 4 | 0 | 0 |
| Quét rò dữ liệu (9 view + trạng thái tạm ngưng) | 10 | 10 | 0 | 0 |
| Quyền chéo (token nhân viên ↔ cổng, mã cổng ↔ API khác) | 6 | 6 | 0 | 0 |
| S10-AC3 `version.json` | 3 | 2 (local) | 0 | 1 (staging thật) |

## Theo AC

| AC | Kết quả | Bằng chứng (chạy thật trên staging) |
|---|---|---|
| S4-AC1 thấy đủ các dòng "Có" ở mục 9 | ✅ | 6 view có dữ liệu đều 200, `complete:true`: `health`, `payment_mismatches`, `holding_orders`, `call_tasks`, `ordering_pause`, `release`. `holding_orders` thấy 5 đơn thử vừa đặt; `call_tasks` thấy 2 dòng (`refund`, `confirm`). `payment_mismatches` rỗng vì staging không có khoản lệch (⏸ phần dòng thật, xem Phát hiện) |
| S4-AC2 không dữ liệu cấm | ✅ | Xem mục "Quét rò rỉ" |
| S4-AC3 không quyền bị từ chối, không lộ | ✅ | Không mã, sai mã, mã sai kiểu `Token`, token nhân viên: đều **401** cùng thân `{"detail":"Không có quyền.","code":"unauthorized"}`. Sai mã gọi view lạ `no_such_view` và view chưa làm `bank_feed` cũng **401**, không lộ view nào có hay không. POST sai mã cũng 401 (không lộ 405) |
| S4-AC4 chỉ xem | ✅ | Đúng mã: `POST`, `PUT`, `PATCH`, `DELETE` đều **405**. Không có đường nào để sửa đơn, tiền, kho |
| S4-AC5 đang lỗi không nhầm với "không có gì" | ✅ | `reported_paid`, `checkout_errors`, `bank_feed`: **501**, `complete:false`, `items:[]`. Vượt tần suất: **429** kèm `Retry-After` (không phải 200 rỗng). Đúng mã nhưng view lạ: **404** `unknown_view`. 503 khi DB lỗi không giả lập được trên staging (theo test backend) |
| S4-AC6 khách không thấy chậm | ✅ | Xem mục "Bán hàng" |
| S10-AC3 khách nhận bản cũ thì nhận ra | ✅ cổng · ⏸ staging thật | `release` trả `backend_version:"v37"`, `frontend_version_expected:"v37"`. `version.json` kiểm bằng emulator Firebase local, xem mục "S10-AC3" |

## Mã trả về (staging thật)

| Ca | Kết quả |
|---|---|
| Đúng mã, 6 view có dữ liệu | 200, `Content-Type: application/json`, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff` |
| Đúng mã, `reported_paid`, `checkout_errors`, `bank_feed` | 501, `complete:false` |
| Đúng mã, `no_such_view` | 404 `{"detail":"Không có view này.","code":"unknown_view"}` |
| Không mã / sai mã / `Token <mã cổng>` (mọi view, kể cả view lạ, view chưa làm, POST) | 401, thân giống hệt nhau |
| `POST` `PUT` `PATCH` `DELETE` đúng mã | 405 |
| `OPTIONS` đúng mã | 200 (mô tả endpoint); sai mã vẫn qua kiểm mã |
| Có `/` cuối (`/health/`) | 200 |
| Tên view hoa `/Health`, `/health%20` | 404 HTML mặc định Django, không lộ gì |
| `/../x` | 302 do lớp Google chuẩn hoá đường dẫn, về `/api/osin/x`, không tới cổng |
| 70 lời gọi liên tiếp một IP | 60 × 200 rồi 10 × 429 (`retry-after: 45`, thân `"code":"throttled"`); chờ 65 s thì về 200 |

## Hiệu năng (p95, 60 lần mỗi view, bỏ lần đầu)

Đo từ máy QA qua Internet, một kết nối giữ nguyên, cách nhau 1,25 s (để không chạm trần `60/min/IP`). Số này gồm cả mạng
(~80–100 ms), nên là cận trên của thời gian xử lý ở máy chủ. **Lượt 2 là lượt chính**, đo sau khi đổi sang revision
`cangca-api-staging-00039-csm` (`health` đã gọi adapter `/health` thật). Lượt 1 đo lúc điều phối đổi revision giữa chừng, giữ lại để đối chiếu.

| View | Lượt 2: p50 | **p95** | max | Lượt 1: p50 | p95 | max |
|---|---|---|---|---|---|---|
| `health` | 106 ms | **122 ms** | 174 ms | 115 | 126 | 130 |
| `payment_mismatches` | 109 ms | **119 ms** | 123 ms | 112 | 123 | 125 |
| `holding_orders` | 112 ms | **121 ms** | 1139 ms | 114 | 125 | 154 |
| `call_tasks` | 128 ms | **136 ms** | 165 ms | 135 | 162 | 6728 ms |
| `ordering_pause` | 111 ms | **150 ms** | 1167 ms | 110 | 120 | 127 |
| `release` | 90 ms | **100 ms** | 126 ms | 86 | 94 | 108 |

Mọi view đạt p95 < 1 s (cao nhất 150 ms). Ba lời gọi riêng lẻ vượt 1 s: xem Phát hiện F2. Tất cả 720 lời gọi đều 200.

## Bán hàng không chậm (S4-AC6)

"Tải" là một luồng gọi cổng liên tục, xoay vòng 6 view, **mỗi 1,05 s** (≈ 57 lời gọi/phút, sát trần 60/min) trong lúc đặt đơn.
Đơn đặt bằng `POST /api/shop/orders/` với dữ liệu giả (tên "Khách Giả QA S4", SĐT `0900000xxx`), có `privacy_consent` đúng bản chính sách.

| Phép đo | Không gọi cổng | Có gọi cổng mỗi giây |
|---|---|---|
| Tạo đơn (201) | 996, 385, 2454, 384 ms (4 đơn, trung vị 690) | 474 ms (1 đơn) |
| Cùng đường mã nhưng bị từ chối 400 (cùng bước kiểm tồn và giới hạn đơn mở) | 262 ms | 246–273 ms (5 lần, trung vị 268) |
| `GET /api/public/site-info/` (40 lần) | p50 96, p95 103 ms | p50 94, p95 101 ms |
| `GET /api/shop/ordering-status/` (40 lần) | p50 91, p95 99 ms | p50 95, p95 102 ms |
| `GET /api/public/content/pages/by-role/privacy/` (40 lần) | p50 97, p95 104 ms | p50 95, p95 103 ms |

Kết luận: gọi cổng liên tục không làm Shop chậm đi. Tạo đơn dao động 384–2454 ms ngay khi không gọi cổng nên mẫu đơn nhỏ; số có sức nặng
là 3 đường GET công khai (40 lần mỗi đường, chênh ≤ 4 ms) và đường từ chối 400 (262 so với 268 ms). Hạn chế: chỉ có 5 đơn vì staging chặn
`TOO_MANY_OPEN_ORDERS` (tối đa 5 đơn chưa thanh toán mỗi IP, `backend/apps/sales/orders/services.py:238-241`), và QA không được huỷ đơn để đặt thêm.

`holding_orders` thấy đúng 5 đơn thử, mỗi dòng đúng 6 trường cho phép (`order_code`, `created_at`, `hold_expires_at` = +30 phút,
`payment_started_at: null`, `amount: "70000"`, `stock_released: false`), không có tên, SĐT, địa chỉ. **5 đơn thử còn nằm ở staging**
(`SO261228-595AE0`, `-8F23F0`, `-B54678`, `-171231`, `-9E3FEF`, giữ 0,5 kg cá thu mỗi đơn). Staging chưa có job TTL nên chúng sẽ không tự hết hạn
(xem Phát hiện F3); điều phối cần huỷ tay nếu muốn trả hàng.

## Quét rò rỉ (S4-AC2)

Gọi lại cả 9 view ở trạng thái hiện có dữ liệu thật (5 đơn đang giữ, 2 việc gọi), rồi quét bằng script `/tmp/qas4`:

| Kiểm | Kết quả |
|---|---|
| Khoá cấp trên cùng từng view = khung chung + trường riêng đúng 02b §3 (`health`: `ok`, `app_version`, `checks`; `ordering_pause`: `paused`, `since`, `reason`, `by_staff_alias`; `release`: `backend_version`, `frontend_version_expected`, `deploying`, `started_at`) | ✅ cả 9 view, không dư không thiếu |
| `health.checks` có đúng 5 khoá | ✅ `db`, `ttl_job_last_run_at`, `confirmation_job_last_run_at`, `payment_adapter_ok`, `last_backup_at` |
| Khoá mỗi dòng `holding_orders` (5 dòng), `call_tasks` (2 dòng) = đúng danh sách cho phép | ✅ |
| Quét chuỗi cấm trong thân (tên "Khách Giả", "Giả QA", "Nguyễn", SĐT `0900…`, `@`, `cost`, `landed`, `margin`, `profit`, `lãi`, `giá vốn`, `account`, `bank_txn`, `raw_payload`, `phone`, `address`, `name`, `email`, `username`, `display_name`) | ✅ 0 lần trúng, cả 9 view |
| Tạm ngưng thật rồi quét `ordering_pause` | ✅ Chủ thử `qa_owner_staging` bấm tạm ngưng: `by_staff_alias:"owner"` (mã vai), **không** có chuỗi `qa_owner` trong thân; `reason:"STOCK_UPDATE"` là mã cố định. Mở lại ngay (`finally`): `ordering-status` công khai về `paused:false`, `ordering_pause` về `paused:false` |
| `call_tasks.assigned_role` | ✅ `owner`, `customer_service` là mã Group, không có người cụ thể |
| Số tiền | ✅ chuỗi thập phân (`"70000"`), không float |
| `Cache-Control` | ✅ `no-store` |

⏸ `payment_mismatches` trên staging luôn rỗng nên **không quét được dòng thật** (không thể tạo khoản lệch mà không gọi IPN, QA không được gọi).
Khoá của view này dựa vào test backend (điều phối báo `Ran 4412 tests … OK`). Đề nghị đánh dấu khi lên production là việc cần mắt người nhìn lần đầu có dữ liệu thật.

## Quyền chéo (S4-AC3, 02b §2.3)

Token Chủ thử `qa_owner_staging` (đăng nhập bằng `POST /api/auth/token/`; xác nhận token hợp lệ: `GET /api/auth/me/` → 200):

| Ca | Kết quả |
|---|---|
| Token nhân viên gửi `Authorization: Bearer <token>` tới `/osin/v1/health` | ✅ 401 |
| Token nhân viên gửi `Authorization: Token <token>` tới `/osin/v1/health` | ✅ 401 `unauthorized` |
| Mã cổng gửi `Bearer` tới `/api/sales/orders/` | ✅ 401 |
| Mã cổng gửi `Token` tới `/api/sales/orders/` | ✅ 401 |
| Mã cổng gửi `Bearer` tới `/api/dashboard/attention/`, `/api/auth/me/`, `/api/sales/shop-ordering/` | ✅ 401 cả ba |

## Adapter `/health` (mục điều phối nhờ thêm)

`GET /osin/v1/health` sau khi đổi sang `cangca-api-staging-00039-csm`: `"ok":true`, `"app_version":"v37"`,
`"checks":{"db":true,"ttl_job_last_run_at":null,"confirmation_job_last_run_at":null,"payment_adapter_ok":true,"last_backup_at":null}`.
✅ `payment_adapter_ok` đúng mong đợi là `true` (trước đó là `null`). `ttl_job_last_run_at` và `confirmation_job_last_run_at` vẫn `null`
vì staging chưa có Cloud Scheduler gọi tick, đúng theo thiết kế (ghi `null` là thông tin đúng). Không đo riêng độ trễ lời gọi adapter:
p95 `health` 122 ms (có cache 60 s cho adapter).

## S10-AC3 · `version.json`

| Ca | Kết quả |
|---|---|
| `node scripts/test-write-version.mjs` | ✅ `OK 27/27 ca đạt` |
| `SHOP_RELEASE_VERSION=v37 node write-version.mjs` trên `out/` tạm → `out/version.json` | ✅ `{"version":"v37"}` |
| Serve bằng emulator Firebase Hosting với **chính** `frontend/firebase.staging.json` (copy, `public: out`) | ✅ `GET /version.json` → 200, `Content-Type: application/json`, `Cache-Control: no-cache, max-age=0`; trang khác không bị đổi header |
| `https://cangca-loc-staging.web.app/version.json` | ⏸ **404** (Shop staging chưa build lại với `version.json`, như điều phối đã báo). Chưa kiểm so với `release.frontend_version_expected` trên staging thật |
| `firebase.json` (production) | có khối `/version.json` `no-cache` (đọc file, dòng 57-63); chưa serve thử |

Việc còn lại sau khi build lại Shop staging: gọi `curl https://cangca-loc-staging.web.app/version.json`, so với `release.frontend_version_expected` (`v37`).

## Phát hiện

| Mã | Mức | Mô tả | Bước tái hiện / số đo |
|---|---|---|---|
| F1 | Low | CORS không chặn Shop khỏi cổng như 02b §1.3 viết ("Trình duyệt từ Shop/ERP gọi sang sẽ bị chặn bởi CORS"). Có `Origin: https://cangca-loc-staging.web.app` thì cả preflight `OPTIONS` và `GET` đúng mã đều trả `access-control-allow-origin` cho origin đó; `Origin` lạ (`https://evil.example`) không được. Hậu quả thực tế nhỏ: mã cổng không nằm trong trình duyệt nào, không mã thì 401. Nhưng tài liệu nói sai so với chạy thật | `curl -D - -H "Origin: https://cangca-loc-staging.web.app" -H "Authorization: Bearer <mã>" …/api/osin/v1/release` → có `access-control-allow-origin`. Đề xuất: sửa câu trong 02b, hoặc loại `/api/osin/` khỏi CORS |
| F2 | Low | Vài lời gọi riêng lẻ chậm hơn 1 s dù p95 ổn: lượt 2 `holding_orders` 1139 ms, `ordering_pause` 1167 ms (mỗi view 1 lần trong 60); lượt 1 `call_tasks` 6728 ms (trùng lúc điều phối đổi revision, nhiều khả năng khởi động nguội). Không lặp lại ở các lần đo sau | Số trong bảng Hiệu năng. Nên để mắt khi nền tảng osin gọi thật; nếu spike lặp lại thì tăng `min-instances` hoặc đo ở server |
| F3 | Low (hạ tầng staging, không phải lỗi mã) | Staging chưa có job TTL: đơn thử sẽ giữ hàng mãi (5 đơn / 2,5 kg cá thu) và `health.checks.ttl_job_last_run_at` luôn `null`. Muốn thấy nó khác `null` cần lịch gọi tick | Xem `holding_orders` sau 30 phút: `hold_expires_at` qua mà đơn vẫn `BOOKED`, `stock_released:false`. Đúng như 02b §3.3 mô tả ("dấu hiệu job TTL chết") |

Ghi chú không phải lỗi: 60 lời gọi/phút/IP là trần (`THROTTLE_OSIN_PORTAL_IP`). Nền tảng osin gọi 6 view × 1 lần/phút nên dư; nhưng **gọi cả 6 view mỗi giây** (như
bài kiểm hiệu năng đầu spec ghi "gọi liên tục mỗi giây vào cả 6 view") sẽ vượt trần và nhận 429 sau 10 giây, vì vậy QA gọi xoay vòng 1 view mỗi giây.

## Còn lại và đề xuất

- Build lại Shop staging có `version.json` rồi kiểm `curl` thật (S10-AC3 phần staging).
- Khi có khoản lệch thật ở production (hoặc tạo bằng IPN sandbox), kiểm lại `payment_mismatches` một lần bằng mắt.
- Huỷ 5 đơn thử trên staging nếu cần trả hàng (QA không có quyền huỷ đơn chưa trả tiền ở lượt này).
- Không có việc phải dev sửa trước khi lên production; F1 sửa tài liệu hoặc cấu hình CORS khi tiện.
