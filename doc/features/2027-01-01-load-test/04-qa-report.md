# QA — LT-1 chịu tải và tranh chấp đơn/thanh toán trước go-live · lần 1 · 01/01/2027

```mermaid
flowchart TD
  A["Đọc code đơn, giữ chỗ, thanh toán"] --> B["Dựng món, lô, mã giảm giá giả trên staging"]
  B --> C["Khách ảo: xem hàng, đặt đơn, trả tiền, tra đơn"]
  C --> K1["Đều: 200 đơn trong 30 phút"]
  C --> K2["Dồn: 200 đơn trong 5 phút"]
  C --> K3["Tăng dần tới khi gãy"]
  B --> R["Tranh chấp: tranh mua, tiền về trùng, huỷ đúng lúc tiền về, mã giảm giá"]
  K1 --> KT["Kiểm tồn kho, đơn, log máy chủ"]
  K2 --> KT
  K3 --> KT
  R --> KT
  KT --> P["Production: chỉ xem hàng, tối đa 20 yêu cầu mỗi giây"]
  P --> KL{"Đạt 200 đơn trong 30 phút?"}
  KL -- "đạt" --> DX["Ghi lỗi tìm được và đề xuất cấu hình"]
```

## Kết luận: **ĐẠT** mục tiêu 200 đơn/30 phút, kèm 1 lỗi tranh chấp cần sửa trước go-live (B1) và 2 rủi ro hạ tầng (B2, B3)

- K1 (200 đơn rải đủ 30 phút thật): **200/200 đơn, 0 lỗi**, p95 toàn luồng 0,96 s, p95 tạo đơn 1,07 s. Máy chủ mới dùng ~4% CPU.
- K2 (200 đơn trong 5 phút, gấp 6 lần mục tiêu): **200/200, 0 lỗi**, p95 0,59 s.
- Sức chứa đo được (1 instance, 3 worker gunicorn sync): khoảng **130 đơn/phút ≈ 20 yêu cầu/giây**. Điểm gãy nằm giữa
  160 và 320 đơn/phút. Mục tiêu 6,7 đơn/phút còn dư khoảng **20 lần**.
- **Nút thắt là 3 worker gunicorn sync ngồi chờ DB, không phải CPU.** Lúc bão hoà CPU chỉ ~57–60% và RAM ~56%,
  nhưng yêu cầu xếp hàng tới 25–30 s.
- Tranh chấp: R1, R2, R3, R4, R5 **ĐẠT**. Không có ca mất tiền, không sai tồn, không trùng chứng từ.
- **B1 (Medium): deadlock khi tạo đơn.** Hai giỏ có cùng ≥2 món nhưng thêm vào giỏ theo thứ tự ngược nhau mà đặt cùng lúc
  thì một đơn nhận **500** (đơn rollback sạch, tồn không lệch). Tái hiện được 12/100 lần, nhóm đối chứng 0/100.
- **B2 (Medium, hạ tầng):** Cloud Run `maxScale=1` trả **429 "Rate exceeded."** khi khoảng 20–50 yêu cầu tới **cùng
  một lúc**, dù `concurrency=80`. Ca đông khách dồn cùng giây (ví dụ vừa đăng bài Facebook, tranh mua món hiếm) sẽ có
  khách thấy lỗi.
- **B3 (Medium, vận hành):** lỗi 500 **không có traceback trong log Cloud Run**, vì `settings.py` không cấu hình `LOGGING`.
  Không điều tra được sự cố thật khi go-live.

## Tổng: 19 ca · ✅ 15 · ❌ 3 (B1–B3) · ⏸ 1 (TTL job tranh với IPN, không chạy được trên staging)

## Môi trường và dữ liệu thử

| Thứ | Giá trị |
|---|---|
| API staging | `cangca-api-staging`, image `api:v37`, revision `00040-jh6` trong lúc thử. 1 CPU, 512 Mi, `maxScale=1`, `concurrency=80`, gunicorn `--workers 3` sync (`backend/Dockerfile:21-26`), `conn_max_age=600` (`backend/config/settings.py:113`) |
| Giới hạn tạm nới (điều phối viên đặt, **đã trả lại** ở revision `00041-wtd`) | `THROTTLE_SHOP_ORDER_CREATE=2000/hour`, `THROTTLE_SHOP_CHECKOUT=2000/hour`, `THROTTLE_SHOP_LOOKUP_TOKEN=2000/min`, `THROTTLE_SHOP_LOOKUP_IP=2000/min`, `THROTTLE_SHOP_VOUCHER_CHECK=2000/min`, `SHOP_MAX_OPEN_ORDERS_PER_IP=1000`. Giữ nguyên `SHOP_MAX_OPEN_ORDERS_PER_PHONE=2`, mỗi khách ảo một SĐT giả |
| Máy bắn tải | 1 máy ở VN, mỗi yêu cầu mở kết nối TLS mới (urllib, không giữ kết nối). Thời gian phía khách gồm cả mạng VN tới asia-southeast1 (~250 ms) |
| Món giả | `LT-CA1`…`LT-CA4` "Cá thử tải N (thử tải)", 100 000đ/kg; `LT-HIEM` "Cá hiếm (thử tải)" |
| Lô giả | `LT-CA1-270101-388A2`, `LT-CA2-270101-0C326`, `LT-CA3-270101-82BAA`, `LT-CA4-270101-F7D30` (2 000 kg); `LT-CA1-270101-82973`, `LT-CA2-270101-5AC13`, `LT-CA3-270101-D37AB`, `LT-CA4-270101-439EF` (nạp thêm trước K3); `LT-HIEM-270101-94CA9`, `LT-HIEM-270101-41683` (mỗi lô 5 kg) |
| Mã giảm giá giả | `LTVC0101110A` (3 lượt, dùng cho R4), `LTVC0101639D`, `LTVC01018FA9` (tạo thừa khi chạy lại script). **Cả 3 đã tắt** (`paused`, lý do OTHER) |
| Khách giả | "Khách thử tải NN", SĐT `0900xxxxxx`, địa chỉ "(địa chỉ giả)". Không dùng dữ liệu thật |

Luồng một khách ảo (`scripts/loadtest/shop_load.py`, theo đúng lời gọi của Shop ở `frontend/lib/api.ts:90-204`):
`GET /api/shop/catalog/` → `GET /api/shop/ordering-status/` → `GET /api/shop/catalog/<mã>/` cho 1–2 món → `POST
/api/shop/orders/` → `POST /api/shop/orders/<mã>/checkout/` → 70% khách trả tiền: gửi IPN `ORDER_PAID` sandbox giả vào
adapter staging `/ipn/sepay` (header `X-Secret-Key` đúng khoá sandbox) → 3 lần `POST /api/shop/orders/lookup/` bằng mã
tra đơn, cách nhau 5 s (Shop hỏi 5 s/lần, `frontend/features/checkout/orderState.ts:53`). Trung bình ~9 yêu cầu mỗi đơn.

## Số liệu chịu tải (thời gian tính bằng giây, đo phía khách)

| Kịch bản | Khách | Đơn tạo được | Thời gian chạy | Đơn/phút thực | Yêu cầu | Lỗi (5xx/mạng/429) | p50 | p95 | p99 | Tạo đơn p50 / p95 / p99 | IPN p95 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **K1** đều 200/30 phút | 200 | **200** | 1 820 s | 6,6 | 1 838 | **0 (0%)** | 0,30 | **0,96** | 1,51 | 0,51 / 1,07 / 1,59 | 0,81 |
| **K2** dồn 200/5 phút | 200 | **200** | 322 s | 37,3 | 1 863 | **0 (0%)** | 0,29 | **0,59** | 1,31 | 0,51 / 0,71 / 1,52 | 0,75 |
| K3 bậc 80/phút | 160 | 160 | 143 s | 67,0 | 1 470 | 0 (0%) | 0,30 | 1,25 | 1,55 | 0,51 / 1,49 / 1,72 | 1,55 |
| K3 bậc 160/phút | 320 | 319 | 144 s | 132,9 | 2 944 | 1 (0,03%) — 500 deadlock B1 | 0,44 | 1,37 | 1,72 | 0,59 / 1,50 / 1,66 | 1,58 |
| K3 bậc 320/phút | 640 | 638 | 298 s | 128,3 | 5 873 | 328 (5,6%) | 19,05 | **30,12** | 30,14 | 22,6 / 26,3 / 27,5 | 30,2 |
| K3 bậc 640/phút | 1 280 | 284 | 196 s | 87,2 | 7 049 | 2 997 (42,5%) | 16,8 | 30,1 | 30,2 | 4,0 / 30,1 / 30,2 | 30,1 |

- **Điểm gãy K3: giữa 160 và 320 đơn/phút.** Ở 320/phút p95 vượt 3 s (30 s) và lỗi 5,6% > 1%. Thông lượng thật dừng
  ở ~130 đơn/phút (~20 yêu cầu/giây, 5 873 yêu cầu / 298 s). Số đơn tạo thành công theo từng 30 s ở bậc 320 là 84, 85,
  78, 89, 71, 110, 99: máy chủ không nhanh hơn được nữa.
- Lỗi ở bậc 320: 326 IPN hết giờ chờ 30 s phía khách, do adapter thử 3 lần × 10 s (`adapter/app/config.py:60-62`).
  Cả 326 đơn đó **cuối cùng vẫn PROCESSING, có hoá đơn** (đã đối chiếu bằng kiểm cuối), tức tiền không mất. 2 lỗi 500 là
  deadlock B1.
- Bậc 640: 918 yêu cầu tạo đơn nhận 429. Trong đó ~600 là "Rate exceeded." của Cloud Run (B2), số còn lại là giới hạn
  2000 đơn/giờ của chính IP máy thử (đã dùng hết ngân sách). 78 IPN bị adapter trả 502 vì Django (Cloud Run) trả 429.
  Adapter coi 429 là lỗi không thử lại (`adapter/app/main.py:156-161`). Có **50 đơn còn BOOKED dù "khách đã trả"**:
  ngoài đời SePay phải gửi lại IPN thì mới vào được. Nếu lần gửi lại tới sau khi TTL đã huỷ đơn thì khoản đó thành
  ORPHAN vào hàng chờ hoàn của Chủ (xem R3), không mất im lặng.
- **Có 64 đơn máy chủ đã tạo mà khách không nhận được phản hồi** (hết giờ chờ ở bậc quá tải). Đơn giữ chỗ tới hết TTL.
  Nếu khách bấm lại cùng giỏ thì Shop gửi lại đúng `client_request_id` và nhận lại đơn cũ (`services.py:676-693`),
  nên không bị giữ chỗ đôi.

### Số liệu Cloud Run phía máy chủ (Cloud Monitoring + `gcloud logging read`, chỉ đọc)

| Khoảng | CPU p99 (max theo phút) | RAM p99 | Độ trễ máy chủ p95 (max theo phút) | Instance tối đa | Yêu cầu theo mã | Log 5xx | Log lỗi DB | WORKER TIMEOUT |
|---|---|---|---|---|---|---|---|---|
| K1 | 4% | 54% | 482 ms | 1 | 2xx 1 888 | 0 | 0 | 0 |
| K2 | 17% | 55% | 362 ms | 1 | 2xx 1 692 | 0 | 0 | 0 |
| K3 80/phút | 32% | 55% | 402 ms | 1 | 2xx 1 286 | 0 | 0 | 0 |
| K3 160/phút | **60%** | 55% | 1 711 ms | 1 | 2xx 3 283, 5xx 1 | 1 | 0 | 0 |
| K3 320/phút | **57%** | 56% | 1 414 ms | 1 | 2xx 6 453, 5xx 2 | 2 | 0 | 0 |
| K3 640/phút | 57% | 56% | 1 414 ms | 1 | 2xx 5 597, 4xx 2 223, 5xx 3 | 2 | 0 | 0 |
| Production đọc (cangca-api) | 24% | 54% | **84 ms** | 1 | 2xx 2 645 | 0 | 0 | 0 |

Đọc bảng: lúc bão hoà CPU đứng ở ~57–60%, RAM ~56% (khoảng 290 Mi / 512 Mi), không có lỗi DB hay worker timeout.
Thời gian khách chờ (25–30 s) thì lớn hơn nhiều so với thời gian máy chủ xử lý (~1,4–1,7 s). Kết luận: **yêu cầu xếp
hàng chờ 3 worker sync, mà mỗi worker phần lớn thời gian ngồi chờ Postgres trả lời.** Thêm CPU không giúp được. Phải
thêm chỗ xử lý đồng thời (worker/thread/instance).
Ghi chú: cùng một trang catalog, máy chủ staging trả lời p50 ~280 ms còn production p50 39 ms. Staging chậm hơn
production (dữ liệu nhiều hơn: catalog staging 11 KB, production 6 KB), nên sức chứa đo trên staging là **ước lượng
thận trọng** cho production.

## Production (chỉ GET công khai, `scripts/loadtest/prod_read.py`)

Tăng theo bậc 5 → 10 → 15 → 20 yêu cầu/giây, mỗi bậc 75 s (tổng 5 phút). Trang nội dung (`site-info`, trang chính sách
bảo mật, `footer-links`) giữ **≤ 10 yêu cầu/giây** vì giới hạn `public_content` là 600/phút/IP
(`backend/config/settings.py:270`). Phần còn lại là catalog và chi tiết 7 món.

| Bậc | Yêu cầu | Lỗi | 429 | p50 | p95 | p99 | Catalog p95 | Chi tiết món p95 | Nội dung p95 |
|---|---|---|---|---|---|---|---|---|---|
| 5 rps | 375 | 0 | 0 | 0,27 | 0,82 | 1,38 | 1,31 | 0,66 | 0,82 |
| 10 rps | 750 | 0 | 0 | 0,27 | 0,83 | 1,31 | 1,29 | 0,79 | 0,82 |
| 15 rps | 1 125 | 0 | 0 | 0,37 | 1,03 | 1,41 | 0,97 | 0,73 | 1,27 |
| 20 rps | 1 500 | 0 | 0 | 0,36 | 0,79 | 1,42 | 0,59 | 1,26 | 0,68 |
| **Tổng** | **3 750** | **0** | **0** | 0,34 | 0,84 | 1,41 | | | |

Catalog và chi tiết món **không bị giới hạn tần suất** (không có throttle). Nội dung chạy sát trần 10 yêu cầu/giây ở bậc
20 mà không dính 429. Lần chạy đầu tự dừng ở bậc 5 vì lỗi **của script**: mã món production "Cá ngâm tương" có dấu cách,
phải mã hoá URL như Shop. Đã sửa rồi chạy lại đủ 5 phút. Lần đầu không gây lỗi gì phía máy chủ (log 5xx = 0).

## Tranh chấp (R1–R6) — chạy trên staging

| Mã | Kết quả | Bằng chứng |
|---|---|---|
| **R1** tranh mua | ✅ ĐẠT | 50 khách bắn cùng lúc (barrier), mỗi khách 1 kg `LT-HIEM`, lô `LT-HIEM-270101-41683` tồn 5 kg. **5 đơn thành công** (`SO270101-C982B2`, `-C56059`, `-11423E`, `-2B4488`, `-EA268E`), 4 `OUT_OF_STOCK`. Lô trước: có 5 / giữ 0 / bán được 5; sau: có 5 / giữ **5** / bán được **0**. Tổng giữ chỗ của 5 đơn = 5,0 kg, khớp `qty_reserved`. Không âm. 41 yêu cầu còn lại nhận 429 (21 của Cloud Run, xem B2, 20 do hết ngân sách IP máy thử). Lần 1 (lô `-94CA9`) cũng đúng 5 đơn / giữ 5 kg |
| **R2a** IPN trùng | ✅ ĐẠT | Đơn `SO270101-A8E528`, cùng mã GD `LTDUPDA7E2D290017` gửi **10 lần đồng thời** vào adapter: cả 10 trả 200 cùng một kết quả `MATCHED`. Đơn có **1 giao dịch, 1 hoá đơn** `INV270101-7521E1`, trừ 1,000 kg đúng 1 lần |
| **R2b** trả 2 lần (2 mã GD, tuần tự) | ✅ ĐẠT | `SO270101-709152`: lần 1 `MATCHED` + hoá đơn `INV270101-8D9B1E`, lần 2 `OVERPAID` (BR-TT-10) vào hàng chờ hoàn của Chủ. Không có hoá đơn thứ 2, không trừ kho thêm |
| **R2c** trả 2 lần đồng thời | ✅ ĐẠT | `SO270101-7287EC`: 1 `MATCHED` + 1 `OVERPAID`, 1 hoá đơn `INV270101-AEF891` |
| **R3a** IPN tới sau giờ giữ chỗ | ✅ ĐẠT | 5 đơn (`SO270101-AE9249`, `-FDF637`, `-B30A03`, `-486320`, `-6D497A`) đã quá `booked_expires_at`, job TTL chưa chạy, vẫn BOOKED. Gửi 5 IPN cùng lúc: cả 5 thành PROCESSING, 1 hoá đơn, 1 `MATCHED` mỗi đơn. Đúng code: tiền tới trước lúc huỷ thì đơn được giữ (`payments/services.py:312-379`) |
| **R3b** Chủ huỷ đơn chuyển thiếu đúng lúc IPN trả đủ tới, IPN thắng | ✅ ĐẠT (nhất quán) | 5 đơn (`SO270101-B45847`…`-26F1B0`): IPN 50 000đ → `UNDERPAID`; rồi bắn cùng lúc `cancel-underpaid` và IPN 100 000đ. IPN thắng cả 5 lần: đơn PROCESSING + hoá đơn; lệnh huỷ nhận 400 `UNDERPAID_CANCEL_NOT_ALLOWED`. Khoản 50 000đ vẫn `UNDERPAID` (OPEN) trong hàng chờ của Chủ để hoàn, không mất |
| **R3c** như R3b, lệnh huỷ thắng (IPN trễ 0,3 s và 0,6 s) | ✅ ĐẠT (nhất quán) | 6 đơn (`SO270101-F54928`, `-39EE38`, `-CF4D82`, `-182DCA`, `-8BC62F`, `-18A6F0`): đơn CANCELLED, lập phiếu hoàn 50 000đ, khoản 100 000đ tới sau thành `ORPHAN` vào hàng chờ, không có hoá đơn, tồn đã nhả. **Không có ca "đã trả tiền mà đã nhả tồn" im lặng** |
| R3d job TTL huỷ đúng lúc IPN tới | ⏸ chưa chạy thật | Staging **không có job TTL**: `cangca-ttl-trigger` (*/10) chỉ gọi `cangca-api` production (`gcloud scheduler jobs list`). Worker không có token nội bộ để tự gọi tick. Theo code: job khoá đơn rồi đọc lại trạng thái và kiểm tiền dưới khoá (`orders/services.py:711-717`). IPN cũng khoá cùng dòng đơn (`payments/services.py:312-313`), nên hai bên chạy nối tiếp. IPN sau khi huỷ → `ORPHAN` (`payments/services.py:326-327`), cùng kết quả R3c |
| **R4** mã giảm giá giới hạn lượt | ✅ ĐẠT | `LTVC0101110A` 3 lượt, 10 khách dùng cùng lúc: **3 đơn có mã** (`SO270101-83DD32`, `-E6C4BD`, `-25E901`), 7 đơn `VOUCHER_INVALID`. Sau: `held_count=3`, `status=used_up`. Không vượt lượt. Mã được khoá dòng trước khi đếm (`orders/services.py:365-374`, `catalog/vouchers/services.py:63-68`) |
| **R5** mã đơn không trùng | ✅ ĐẠT | 2 024 mã đơn Shop trả về qua mọi kịch bản + 64 đơn máy chủ tạo mà khách không nhận phản hồi = **2 088 mã, 0 trùng**. Đủ 2 088 đơn trong ERP, 0 đơn mất |
| **R6** deadlock 2 giỏ ngược thứ tự | ❌ **B1** | 5 lượt × 20 khách bắn cùng lúc, giỏ [`LT-CA1` 0,5 kg, `LT-CA2` 0,5 kg]. Đối chứng cùng thứ tự: **100/100 201**. Nửa số giỏ đảo thứ tự: **88 × 201, 12 × 500**, mỗi lỗi mất 1,5–4,1 s (khớp `deadlock_timeout` mặc định 1 s của Postgres) |

### Kiểm nhất quán sau mọi kịch bản (`scripts/loadtest/audit_staging.py`, chỉ đọc API ERP)

2 088 đơn: PROCESSING 1 164, BOOKED 918, CANCELLED 6. Đã kiểm 0 đơn PROCESSING thiếu hoá đơn hoặc không có đúng 1
giao dịch `MATCHED`, 0 đơn BOOKED có hoá đơn, 0 đơn huỷ còn tiền `MATCHED`, 0 đơn sống không phân bổ lô.

| Lô | Đã nhập | Còn (`qty_available`) | Đang giữ | Đã bán theo đơn | Giữ theo đơn BOOKED | Nhập − còn = bán? | Giữ khớp? | Không âm |
|---|---|---|---|---|---|---|---|---|
| LT-CA1-270101-388A2 | 2 000 | 1 481,0 | 464,0 | 519,0 | 464,0 | ✅ | ✅ | ✅ |
| LT-CA2-270101-0C326 | 2 000 | 1 479,5 | 447,5 | 520,5 | 447,5 | ✅ | ✅ | ✅ |
| LT-CA3-270101-82BAA | 2 000 | 1 428,0 | 377,0 | 572,0 | 377,0 | ✅ | ✅ | ✅ |
| LT-CA4-270101-F7D30 | 2 000 | 1 430,0 | 296,5 | 570,0 | 296,5 | ✅ | ✅ | ✅ |
| LT-HIEM-270101-94CA9 | 5 | 5 | 5 | 0 | 5 | ✅ | ✅ | ✅ |
| LT-HIEM-270101-41683 | 5 | 5 | 5 | 0 | 5 | ✅ | ✅ | ✅ |
| 4 lô LT-CA nạp thêm (`-82973`, `-5AC13`, `-D37AB`, `-439EF`) | 3 190–3 202 | bằng đã nhập | 0 | 0 | 0 | ✅ | ✅ | ✅ |

FEFO đúng: mọi lô cùng hạn, nên lô tạo trước được trừ trước và các lô nạp thêm chưa bị đụng. Log Cloud Run cả ngày thử:
0 dòng lỗi DB, 0 `WORKER TIMEOUT`. 5xx chỉ gồm 1 + 2 lỗi 500 deadlock trong K3 (các 500 của R6 nằm ngoài khoảng đo K3).

## Đọc code: chỗ khoá và chỗ nghi tranh chấp

| Chỗ | Code | Nhận xét |
|---|---|---|
| Tạo đơn + chống trùng | `backend/apps/sales/orders/services.py:676-693` (`place_order`), `:553-667` (`create_order` trong `transaction.atomic`) | `client_request_id` unique. Request thua nhận `IntegrityError` ngoài atomic rồi đọc đơn đã có. Đúng |
| Giữ chỗ FEFO | `backend/apps/inventory/batches/services.py:92-118` (`allocate_fefo` đọc không khoá), `:121-130` (`reserve`: `select_for_update` rồi kiểm lại dưới khoá) | Không bán vượt tồn (R1 đạt). **Khoá lô theo thứ tự dòng trong giỏ**, `orders/services.py:608-657` → gây **B1** |
| Trần đơn mở theo SĐT/IP | `orders/services.py:235-241`, `:544-545` (kiểm ngoài transaction), `:566-569` (kiểm lại dưới khoá khách, **chỉ SĐT**) | Trần theo IP (5 đơn) kiểm không khoá, nên nhiều request cùng IP bắn cùng lúc có thể lọt quá 5. Low, là trần chống lạm dụng |
| Mã giảm giá | `orders/services.py:365-374` (`select_for_update` trên `Voucher`), `orders/voucher_redemptions.py:20-45` | Khoá mã rồi mới đếm lượt, theo thứ tự đơn → mã → lô. R4 đạt |
| Lập thanh toán | `payments/services.py:382-395` (`start_checkout`: UPDATE `payment_started_at`, không khoá), `payments/shop_api.py:24-39` | Không đổi trạng thái, không tranh chấp |
| IPN adapter | `adapter/app/main.py:229-325` (chỉ xác thực `X-Secret-Key`, `:95-106`), `adapter/app/sepay.py:207-231`, thử lại `:120-163` | Adapter mỏng, chống trùng do Django lo. Django 429 → adapter trả 502 ngay, không thử lại (`:156-161`) |
| IPN Django | `payments/internal_api.py:108-141`, `payments/services.py:301-380` (`_record_payment`: khoá đơn **trước** khi tra `bank_txn_id`; `bank_txn_id` unique ở `models/payments.py:46`) | Idempotent, R2 đạt. Hai đơn khác nhau cùng một mã GD sẽ rơi vào `IntegrityError` → 500, nhưng SePay không sinh ca này |
| Huỷ đơn hết TTL | `orders/services.py:696-766` (khoá từng đơn, đọc lại trạng thái, có tiền thì giữ — OS-2) | Idempotent. Job chỉ chạy ở production (⏸ R3d) |
| Huỷ đơn chuyển thiếu | `orders/services.py:779-871` (khoá đơn → giao dịch) | R3b/R3c nhất quán |
| Sinh mã đơn | `backend/apps/sales/utils.py:33-38` (`SO<yymmdd>-<6 hex>`, kiểm tồn tại rồi mới chèn) | 16,7 triệu mã mỗi ngày, xác suất trùng với 200 đơn/ngày ~0,1%. Nếu trùng thì `IntegrityError` → `place_order` không tìm thấy đơn theo `client_request_id` → ném lại → 500 (`orders/services.py:687-692`). Low |
| Tạm ngưng nhận đơn (OS-1) | `orders/services.py:526` và `:660` (kiểm đầu và cuối transaction), `shop_ordering/services.py:74-110` (`select_for_update` singleton) | Đúng theo code. **Không bấm tạm ngưng trên staging** vì sẽ chặn người khác đang thử |
| Throttle | `apps/common/throttling.py:18-46` + `DatabaseCache` (`settings.py:209-220`) | Mỗi yêu cầu Shop có throttle tốn thêm 2–3 truy vấn Postgres (đọc/ghi lịch sử). Đọc rồi ghi không nguyên tử, nên một IP bắn dồn có thể lọt quá trần một ít. Low |

## Lỗi

### B1 — Deadlock khi 2 đơn cùng lúc có chung ≥2 món nhưng thứ tự dòng khác nhau · Medium · R6
- **Bước tái hiện:** `python3 scripts/loadtest/races.py r6 --mode reverse --clients 20 --rounds 5 --phone-base <dải mới>`
  → 12/100 đơn nhận HTTP 500 (HTML "Server Error (500)"). Đối chứng `--mode same` → 0/100. Cũng xảy ra tự nhiên
  trong K3 (1 lần ở 160/phút, 2 lần ở 320/phút), vì giỏ của khách ảo chọn món ngẫu nhiên.
- **Mong đợi:** cả hai đơn thành công (còn tồn), hoặc một đơn nhận lỗi nghiệp vụ có mã.
- **Thực tế:** Postgres phát hiện deadlock giữa hai transaction cùng giữ `SELECT … FOR UPDATE` trên 2 dòng `Batch`
  theo thứ tự ngược nhau, rồi huỷ một bên. Lỗi `OperationalError` không được bắt nên thành 500. Transaction rollback
  sạch: kiểm cuối không thấy lệch tồn, không thấy đơn dở.
- **Nguyên nhân:** `backend/apps/sales/orders/services.py:608-657` (gọi `reserve` ở `:636`) giữ chỗ lần lượt theo dòng giỏ; mỗi dòng gọi
  `batches.reserve` (`backend/apps/inventory/batches/services.py:121-130`) khoá lô tới hết transaction.
- **Ảnh hưởng:** khách thấy "lỗi máy chủ" đúng lúc đông người mua cùng các món hot. Thử lại thì được. Không mất tiền,
  không sai kho.
- **Đề xuất sửa (BE):** trong `create_order`, tính trước mọi cặp (thành phần, kg), rồi khoá lô theo **một thứ tự cố
  định** (ví dụ `Batch.objects.select_for_update().filter(pk__in=…).order_by("pk")` một lần trước vòng giữ chỗ), hoặc
  gọi `reserve` theo thứ tự `batch.pk` tăng dần. Thêm test 2 luồng Postgres (chạy trên CI Postgres). Dự phòng thêm: bắt
  `OperationalError` deadlock và thử lại transaction 1 lần.

### B2 — Cloud Run `maxScale=1` trả 429 "Rate exceeded." khi yêu cầu dồn cùng lúc · Medium · hạ tầng
- **Bước tái hiện:** bắn N yêu cầu `GET /api/shop/catalog/` cùng lúc vào staging. N=10: 10×200. N=20: 19×200 + 1×429.
  N=30: 30×200. N=50: 38×200 + 12×429. N=80: 40×200 + 40×429. Thân 429 là chữ "Rate exceeded." của Cloud Run, không
  phải throttle của DRF.
- **Ảnh hưởng:** 200 đơn/30 phút rải đều thì không sao (K1, K2 0 lỗi). Nhưng nếu vài chục người mở Shop **trong cùng một
  giây** (vừa đăng bài, tranh mua món hiếm như R1) thì một phần sẽ thấy lỗi tải trang hoặc lỗi đặt đơn. IPN rơi vào
  lúc này sẽ nhận 502 và phải chờ SePay gửi lại.
- **Đề xuất:** xem mục "Đề xuất cấu hình" bên dưới (`maxScale` 2–3, `min-instances=1`, thêm thread).

### B3 — Lỗi 500 không để lại traceback trong log · Medium · vận hành
- **Bước tái hiện:** lỗi 500 lúc 13:32:26Z trên staging. `gcloud logging read` quanh mốc đó chỉ có dòng access log
  `POST /api/shop/orders/ 500`, không có traceback (đã lọc severity>=ERROR và mọi dòng không phải httpRequest).
- **Nguyên nhân:** `backend/config/settings.py` không có `LOGGING`. Django mặc định chỉ gửi `django.request` tới
  `mail_admins` khi `DEBUG=0`, không in ra console.
- **Ảnh hưởng:** khi go-live, một lỗi như B1 sẽ không truy được nguyên nhân. Nguyên nhân B1 ở báo cáo này phải suy ra
  bằng thử nghiệm đối chứng.
- **Đề xuất:** thêm `LOGGING` có handler console cho `django.request` mức ERROR (traceback chuẩn không chứa dữ liệu
  khách; không bật ghi biến cục bộ, không log `request.data`, bất biến 9).

### Ghi nhận thêm (Low, không chặn)
- **Staging không có job TTL** (`cangca-ttl-trigger` chỉ gọi production). Vì vậy 918 đơn giả BOOKED trên staging không
  bao giờ tự huỷ, và tồn các lô `LT-*` bị giữ mãi. Đề xuất thêm một scheduler tick cho `cangca-api-staging`, hoặc điều
  phối viên gọi `POST /api/internal/jobs/periodic-tick/` trên staging một lần để dọn.
- Adapter coi 429 từ Django là lỗi không thử lại (`adapter/app/main.py:156-161`). Đề xuất thử lại 429 có giãn cách như
  5xx.
- Hai khoản chuyển thiếu cộng lại đủ tiền vẫn không tự xác nhận đơn, vì mỗi khoản được so riêng với tổng đơn
  (`payments/services.py:332-333`, BR-TT-04). Đây là thiết kế hiện tại, ghi lại để PO biết.

## Đề xuất cấu hình (có số liệu chống lưng)

| Thông số | Hiện tại | Đề xuất cho go-live | Lý do (số đo) |
|---|---|---|---|
| gunicorn | `--workers 3` sync | `--workers 3 --threads 4 --worker-class gthread` (12 yêu cầu đồng thời) | Bão hoà ở ~20 yêu cầu/giây với CPU chỉ ~57–60% và 0 lỗi DB: worker ngồi chờ I/O DB. Thread nhân số chỗ chờ mà không tốn thêm RAM đáng kể (RAM đang 56% của 512 Mi). Ước tính thô: 2–3 lần thông lượng, tới khi CPU chạm ~90% |
| `maxScale` | 1 | **2** (có thể 3) | B2: 429 của Cloud Run từ khoảng 20–50 yêu cầu dồn cùng giây. Instance thứ 2 chỉ tính tiền khi có tải |
| `min-instances` | 0 | 1 trong giờ bán (hoặc giữ tick 10 phút để ấm máy như hiện tại) | Lần đầu IPN chạy thử mất ~4,5 s vì máy lạnh (chạy thử SMOKE). Lúc máy đã ấm thì IPN p95 0,8 s |
| Kết nối DB | `conn_max_age=600`, mỗi worker 1 kết nối | Giữ `conn_max_age`. Với gthread, số kết nối = workers × threads × instance = 3 × 4 × 2 = **24**. Cần kiểm trần kết nối của Supabase `fissh1` (staging và production dùng chung instance) và xem `DATABASE_URL` đang dùng pooler hay kết nối trực tiếp | Đợt thử chưa thấy lỗi kết nối DB nào với 3 kết nối. Worker không được đọc secret `DATABASE_URL` nên chưa biết đang dùng pooler hay kết nối trực tiếp |
| Timeout adapter → Django | 10 s × 3 lần | Giữ nguyên, thêm thử lại khi gặp 429 | Ở bậc quá tải, 326 IPN hết giờ phía khách nhưng Django vẫn ghi nhận đủ cả 326. 78 IPN nhận 502 vì 429 |
| RAM | 512 Mi | Giữ 512 Mi nếu chỉ thêm thread; lên 1 Gi nếu tăng số worker process | RAM p99 54–56% với 3 process |

> **Cập nhật sau lần chạy lại (mục dưới):** đổi sang gthread 3×2 **không tăng trần** (vẫn ~125 đơn/phút, CPU vẫn
> ~58–65%) và làm deadlock B1 nặng hơn (12 → 49/100). Dòng gunicorn ở bảng trên vì vậy **chưa được số liệu chống
> lưng**. Chưa nên đổi gunicorn khi B1 chưa sửa. Xem mục "Chạy lại với gthread 3x2".

## Chạy lại với gthread 3x2 · 01/01/2027 (14:21–14:50 UTC)

```mermaid
flowchart TD
  A["Staging đổi sang 3 tiến trình, mỗi tiến trình 2 luồng"] --> B["Nới giới hạn theo IP như lần trước"]
  B --> C["Chạy lại dồn 200 đơn và tăng dần 160, 320, 640 đơn mỗi phút"]
  C --> D["Chạy lại tranh mua, tiền về trùng, khoá ngược"]
  D --> E["Kiểm tồn, đơn, log máy chủ"]
  E --> F{"Trần có tăng không?"}
  F -- "không" --> G["Ghi nút thắt mới và đề xuất đo tiếp"]
```

**Cấu hình:** `cangca-api-staging` image `api:v37`, lệnh chạy `gunicorn … --workers 3 --threads 2 --worker-class gthread
--timeout 120`. Revision `00042-bzr` lúc chạy K2, revision `00043-g6d` từ K3 trở đi (điều phối viên nâng
`THROTTLE_SHOP_ORDER_CREATE` / `THROTTLE_SHOP_CHECKOUT` lên `20000/hour`). Vẫn `maxScale=1`, 1 CPU, 512 Mi. Nới giới hạn
theo IP như lần 1. Dữ liệu giả như cũ, SĐT dải mới `0900600000`–`0900830099`, thêm lô `LT-HIEM-270101-0126A` (5 kg) và
mã `LTVC0101C617` (không dùng, **đã tắt**).
Lần chạy K3 160/320 đầu tiên (14:26–14:31 UTC) bị bỏ: 148 và 517 yêu cầu tạo đơn nhận 429 của DRF, vì mức `2000/hour`
của IP máy thử vẫn còn đầy lượt của lần 1. Đã chạy lại sau khi nâng lên `20000/hour`. Số dưới đây là lần chạy lại.
Staging hiện **đã trả về** lệnh chạy sync 3 worker và gỡ 6 giới hạn đã nới (điều phối viên xác nhận).

### So sánh trước/sau (thời gian tính bằng giây, đo phía khách)

| Kịch bản | Cấu hình | Đơn tạo / khách | Đơn/phút thực | p50 | p95 | p99 | Tạo đơn p95 | Lỗi 5xx/mạng | 429 Cloud Run | CPU p99 (max/phút) | RAM p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| K2 200/5 phút | sync 3 | 200 / 200 | 37,3 | 0,29 | 0,59 | 1,31 | 0,71 | 0 | 0 | 17% | 55% |
| K2 200/5 phút | **gthread 3×2** | 200 / 200 | 37,1 | 0,33 | 0,75 | 1,39 | 0,69 | 0 | 0 | 17% | 56% |
| K3 160/phút | sync 3 | 319 / 320 | 132,9 | 0,44 | 1,37 | 1,72 | 1,50 | 1 (500) | 0 | 60% | 55% |
| K3 160/phút | **gthread 3×2** | 318 / 320 | 124,8 | 0,52 | **2,76** | 3,06 | 2,91 | 2 (500) | 0 | 65% | 57% |
| K3 320/phút | sync 3 | 638 / 640 | 128,3 | 19,05 | 30,12 | 30,14 | 26,30 | 328 (326 IPN hết giờ + 2×500) | 0 | 57% | 56% |
| K3 320/phút | **gthread 3×2** | 639 / 640 | 122,5 | 19,57 | 30,12 | 30,14 | 27,92 | 336 (335 IPN hết giờ + 1×500) | 0 | 59% | 58% |
| K3 640/phút | sync 3 | 284 / 1 280 | 87,2 | 16,8 | 30,1 | 30,2 | 30,13 | 429 | ~600 (yêu cầu tạo đơn) | 57% | 56% |
| K3 640/phút | **gthread 3×2** | 229 / 1 280 | 79,1 | 0,45 | 30,1 | 30,3 | 30,13 | 717 | **1 019 khách** (toàn bộ 429 là của Cloud Run) | 59% | 59% |

| Ca tranh chấp | sync 3 | gthread 3×2 |
|---|---|---|
| R1 tranh mua `LT-HIEM` tồn 5 kg, 50 khách cùng lúc | 5 đơn, giữ 5 kg, 4 `OUT_OF_STOCK`, 21 × 429 Cloud Run | ✅ **5 đơn** (`SO270101-F9AAA5`, `-665EFB`, `-DF5918`, `-396492`, `-AF3A65`), lô `-0126A` trước bán được 5 / sau giữ **5**, bán được **0**, tổng giữ của 5 đơn 5,0 kg. 14 `OUT_OF_STOCK`, **31 × 429 Cloud Run** |
| R2a 10 IPN trùng mã GD | 1 giao dịch, 1 hoá đơn | ✅ `SO270101-6B62FB`: 10 × 200, 1 `MATCHED`, 1 hoá đơn `INV270101-39D435` |
| R2b/R2c trả 2 lần (tuần tự / đồng thời) | 1 `MATCHED` + 1 `OVERPAID`, 1 hoá đơn | ✅ `SO270101-FDBE6C` (`INV270101-AC7017`) và `SO270101-228F34` (`INV270101-159996`): 1 `MATCHED` + 1 `OVERPAID`, 1 hoá đơn |
| R6 cùng thứ tự (đối chứng), 5 × 20 | 100 × 201 | 78 × 201, 0 × 500, 22 × 429 Cloud Run |
| **R6 ngược thứ tự**, 5 × 20 | 88 × 201, **12 × 500** | 47 × 201, **49 × 500**, 4 × 429 Cloud Run. Mỗi lỗi mất 1,6–8,3 s |

| Loạt GET catalog cùng lúc | sync 3: số 429 | gthread 3×2: số 429 |
|---|---|---|
| 10 / 20 / 30 / 50 / 80 yêu cầu | 0 / 1 / 0 / 12 / 40 | 0 / 0 / 2 / 17 / 45 |

**Kiểm nhất quán sau lần chạy lại** (`audit_staging.py --since 2027-01-01T12:40:00Z`, chỉ đọc):
- 4 011 đơn ERP tạo từ 12:40Z: PROCESSING 2 238, BOOKED 855, AUTO_CANCELLED 902 (job TTL staging điều phối viên đã cho
  chạy), CANCELLED 6.
- 0 vấn đề trạng thái/hoá đơn/giao dịch.
- **R5:** 3 347 mã từ phản hồi tạo đơn, 0 trùng.
- **Tồn:** 11 lô `LT-*` khớp tuyệt đối (đã nhập − còn = đã bán; đang giữ = giữ của đơn BOOKED), không số âm.
  Lượt kiểm đầu có 10 đơn script đọc lỗi (`RuntimeError` ở bước tra); đọc lại đủ 10 thì mọi lô khớp.
- **Log Cloud Run cả đợt (14:21–14:46Z):** 58 dòng HTTP 5xx, 49 trong số đó là R6. 0 dòng lỗi DB, 0 `WORKER TIMEOUT`.
  Vẫn **không có traceback** (B3), nên lỗi deadlock không hiện chữ "deadlock" trong log.

### Nhận xét
1. **gthread 3×2 không nâng trần.** Thông lượng tối đa vẫn ~122–125 đơn/phút (trước ~128–133). CPU vẫn ~58–65%, RAM tăng
   nhẹ 56 → 59%. Bậc 160/phút còn chậm hơn (p95 2,76 s so với 1,37 s). Giả thuyết "3 worker ngồi chờ DB, thêm luồng là
   chạy được nhiều hơn" **không đúng**: nút thắt nằm sau worker.
2. **Nghi nút thắt là khoá dòng "nóng" trong Postgres**, chưa chứng minh được vì worker không xem được DB:
   - Mọi đơn thử chỉ mua 4 món, tức 4 dòng `Batch`. Mỗi đơn giữ khoá `SELECT … FOR UPDATE` trên dòng lô tới hết transaction
     (`inventory/batches/services.py:121-130`, `orders/services.py:608-657`), nên đơn cùng món xếp hàng nối tiếp nhau.
   - Throttle lưu trong `DatabaseCache` (`settings.py:209-220`). Toàn bộ tải đến từ **một IP**, nên mọi yêu cầu có throttle
     cùng đọc/ghi một vài dòng `django_cache`. Đây là điểm nghẽn **do cách thử**, khách thật nhiều IP sẽ không có.
   - Thêm luồng chỉ làm nhiều transaction chờ khoá cùng lúc hơn. Điều này khớp với deadlock tăng 4 lần và p95 ở bậc 160
     xấu đi.
3. **B1 trở nên nghiêm trọng hơn khi tăng song song.** Với gthread, 49% giỏ ngược thứ tự bắn cùng lúc nhận 500. Phải
   sửa B1 (khoá lô theo thứ tự cố định) **trước** khi đổi gunicorn hay tăng `maxScale`, vì cả hai đều tăng số transaction
   chạy song song.
4. **B2 không đổi:** Cloud Run vẫn trả 429 "Rate exceeded." từ khoảng 30–50 yêu cầu dồn cùng lúc, và ở bậc 640/phút
   toàn bộ 429 là của Cloud Run. Thêm thread trong container không thay được `maxScale`.
5. **Mục tiêu 200 đơn/30 phút vẫn ĐẠT** với cả hai cấu hình (K2 200/200, 0 lỗi).

### Đề xuất đo tiếp (để chọn cấu hình có số liệu)
- Sửa B1 rồi chạy lại R6 (phải về 0 × 500) và K3 160/320 với **sync 3** để có số nền mới.
- Nhờ điều phối viên (có quyền DB) chụp `pg_stat_activity` (cột `wait_event_type`/`wait_event`) trong 1 phút ở bậc 320/phút
  để xác nhận chờ `Lock` trên `inventory_batch` / `django_cache` hay chờ mạng.
- Thử `maxScale=2` với sync 3 (đổi biến duy nhất). Đo lại loạt GET cùng lúc (B2) và K3 320/phút.
- Nếu muốn bỏ điểm nghẽn do cách thử: cho throttle Shop dùng cache không phải Postgres, hoặc bắn tải từ ≥2 IP.

## Kiểm lại sau LT-2 (v38) · 01/01/2027 (15:16–15:40 UTC)

```mermaid
flowchart TD
  A["Staging lên bản sửa khoá lô và ghi log lỗi"] --> B["Bắn giỏ ngược thứ tự và đối chứng"]
  B --> C["Tranh mua, tiền về trùng, dồn 200 đơn"]
  C --> D["Tạo một lỗi máy chủ có chủ đích"]
  D --> E["Đọc log: có chi tiết lỗi, không có dữ liệu khách"]
  E --> F["Kiểm tồn kho và mã đơn"]
  F --> G{"Còn lỗi khoá lô?"}
  G -- "không" --> H["Đóng B1, B3; báo trả giới hạn"]
```

**Cấu hình:** `cangca-api-staging` image **`api:v38`** (main `3fbd6605`: LT-2 khoá lô theo thứ tự pk, thử lại 1 lần
khi gặp `40P01`, lỗi lặp trả 400 `ORDER_BUSY`, `LOGGING` có bộ lọc che dữ liệu `config.log_redaction.PiiRedactionFilter`
ở `backend/config/settings.py:486-526`). Revision `00046-9gm`. gunicorn sync 3 worker, `maxScale=1`, adapter `v7`.
Nới tạm `THROTTLE_SHOP_ORDER_CREATE=20000/hour`, `THROTTLE_SHOP_CHECKOUT=20000/hour`, `SHOP_MAX_OPEN_ORDERS_PER_IP=1000`.
Dữ liệu giả như cũ, SĐT dải mới `0900900000`–`0900930005`, thêm lô `LT-HIEM-270101-892DD` (5 kg) và mã `LTVC010154C1`
(không dùng, **đã tắt**).

### Kết quả

| Ca | api:v37 sync 3 (lần 1) | v37 gthread 3×2 | **api:v38 sync 3** |
|---|---|---|---|
| R6 ngược thứ tự, 5 lượt × 20 khách | 88 × 201, **12 × 500** | 47 × 201, **49 × 500** | ✅ **100 × 201, 0 × 500, 0 × `ORDER_BUSY`** (mỗi lượt 20/20) |
| R6 đối chứng cùng thứ tự, 5 × 20 | 100 × 201 | 78 × 201, 22 × 429 | ✅ 100 × 201 |
| R6 ngược thứ tự, **5 lượt × 40 khách** | — | — | ✅ **200 × 201, 0 × 500, 0 × `ORDER_BUSY`**, 0 × 429 |
| R6 đối chứng, 5 × 40 | — | — | ✅ 200 × 201 |
| R1 tranh mua tồn 5 kg, 50 khách cùng lúc | 5 đơn, giữ 5 kg | 5 đơn, giữ 5 kg | ✅ **5 đơn** (`SO270101-3D87AA`, `-F75BAC`, `-F211BE`, `-C494B6`, `-F48627`), 45 `OUT_OF_STOCK`, 0 × 429. Lô `LT-HIEM-270101-892DD`: trước giữ 0 / bán được 5; sau giữ **5** / bán được **0**. Tổng giữ của 5 đơn 5,0 kg, không lô nào âm |
| R2a 10 IPN trùng mã GD | 1 giao dịch, 1 hoá đơn | như cũ | ✅ `SO270101-579017`: 10 × 200, 1 `MATCHED`, 1 hoá đơn `INV270101-518596` |
| R2b/R2c trả 2 lần | 1 `MATCHED` + 1 `OVERPAID` | như cũ | ✅ `SO270101-B56951` (`INV270101-2108A9`), `SO270101-2175AB` (`INV270101-DAC89B`): 1 `MATCHED` + 1 `OVERPAID`, 1 hoá đơn |
| K2 200 đơn/5 phút | 200/200, p50/95/99 0,29/0,59/1,31 | 200/200, 0,33/0,75/1,39 | ✅ **200/200**, 37,7 đơn/phút, p50/95/99 **0,29/0,88/1,48**, tạo đơn 0,51/0,73/1,10, IPN p95 1,46. **0 lỗi 5xx/mạng**, 0 × 429 Cloud Run, CPU p99 39%, RAM 55% |

K2 có **279 lượt tra đơn nhận 429 của DRF**. Lần này `THROTTLE_SHOP_LOOKUP_TOKEN` không được nới, nên vẫn ở mặc định
60/phút/IP (`backend/config/settings.py:261`), mà toàn bộ khách ảo đi ra từ một IP. Đây là do cách thử, không phải hồi
quy: khách thật mỗi người một IP, mỗi người hỏi 5 s/lần, tức 12 lần/phút. Tạo đơn, lập thanh toán và IPN không có lỗi
nào.

### Log sau LT-2 (B3)
- **15:16:54–15:25:40Z** (R6, R1, R2, K2): 0 dòng HTTP 5xx, 0 dòng ERROR, 0 dòng có `deadlock`/`40P01`/`ORDER_BUSY`,
  0 lỗi DB, 0 `WORKER TIMEOUT`. Có 1 dòng khớp "0900" nhưng đó là mã đơn `SO270101-C70900` trong access log, không phải SĐT.
- Ca này không có lỗi 500 tự nhiên nào, nên em **tạo một lỗi 500 có chủ đích** (15:25:40Z): 2 đơn giả cùng nhận IPN
  đồng thời với **cùng một mã giao dịch**, chạm ràng buộc unique `bank_txn_id` (đã ghi ở mục đọc code, `payments/services.py:301-379`).
  Chạy 3 lượt, 6 đơn (`SO270101-2BC249`/`-443CCE`, `-FAD712`/`-BCD334`, `-9EB325`/`-BF1B37`).
  - Log: 3 dòng HTTP 500, 9 dòng ERROR, **6 traceback đầy đủ** kết thúc bằng
    `django.db.utils.IntegrityError: duplicate key value violates unique constraint "sales_paymenttransaction_bank_txn_id_key"`.
  - Quét 252 dòng ERROR: **0 SĐT dạng `0900xxxxxx`, 0 email, 0 tên "Khách thử tải", 0 địa chỉ giả, 0 dòng `DETAIL:`**
    (bộ lọc đã bỏ dòng `DETAIL` chứa giá trị khoá).
  - ✅ **B3 đóng:** lỗi 500 giờ có traceback và không lộ dữ liệu khách.
- Ghi nhận thêm (Low, ca không có ngoài đời vì SePay không dùng một mã giao dịch cho 2 đơn): ở ca trên, adapter thử lại
  sau 500 thì nhận kết quả `{"matched": true, "match_status": "MATCHED"}` của giao dịch đã ghi cho **đơn kia**, còn đơn
  này vẫn BOOKED, không có giao dịch. Lý do: `_record_payment` trả giao dịch đã có theo `bank_txn_id` mà không kiểm xem
  giao dịch đó có thuộc đúng đơn không (`payments/services.py:316-318`). Adapter trả 200 nên SePay không gửi lại. Đề
  xuất: khi `existing.sales_order_id != order.pk` thì trả 409 thay vì kết quả của đơn khác.

### Kiểm nhất quán sau v38 (`audit_staging.py --since 2027-01-01T12:40:00Z`, chỉ đọc)
- 4 825 đơn ERP tạo từ 12:40Z: PROCESSING 2 396, BOOKED 1 518, AUTO_CANCELLED 905, CANCELLED 6.
- **0 vấn đề** trạng thái/hoá đơn/giao dịch. 0 đơn thiếu trong ERP.
- **R5:** 4 028 mã từ phản hồi tạo đơn, 0 trùng.
- **Tồn:** 12 lô `LT-*` khớp tuyệt đối (đã nhập − còn = đã bán; đang giữ = giữ của đơn BOOKED), không số âm.

### Kết luận kiểm lại: **ĐẠT, không hồi quy**
- ✅ **B1 đóng:** 0 lỗi 500 và 0 `ORDER_BUSY` qua 300 đơn giỏ ngược thứ tự bắn cùng lúc (20 và 40 khách mỗi lượt).
- ✅ **B3 đóng:** traceback có trong log, đã che dữ liệu khách.
- R1, R2, R5, tồn kho và K2 không hồi quy.
- **B2** (Cloud Run 429 khi yêu cầu dồn cùng giây) chưa đổi gì, vẫn `maxScale=1`. Lần này R1 và R6×40 không dính 429,
  nhưng chưa có số đo mới để coi là đã hết.

## Dọn dữ liệu
- Không xoá gì. 3 mã giảm giá giả đã **tắt** bằng trạng thái (`paused`).
- 918 đơn giả BOOKED: không có API huỷ đơn chưa trả tiền, và staging không có job TTL (xem Ghi nhận), nên còn nguyên.
  Chúng chỉ giữ tồn của các lô `LT-*`.
- 1 164 đơn giả PROCESSING và 6 đơn CANCELLED (có phiếu hoàn giả 50 000đ của R3c) còn trên staging. Chúng sẽ hiện ở
  hàng đợi gọi xác nhận / giao hàng / hàng chờ tiền lệch của staging. **Hỏi điều phối viên** có cần huỷ hàng loạt bằng
  `cancel`, việc này sẽ sinh thêm phiếu hoàn giả.
- Token ERP staging chỉ lưu ở file tạm ngoài repo (quyền 600), đã xoá sau khi xong. Không có file `out/` nào trong
  commit (`.gitignore` có `out/`).

## Lệnh đã chạy (tóm tắt)
```
python3 scripts/loadtest/login_once.py                     # 1 lần đăng nhập staging
python3 scripts/loadtest/setup_staging_data.py             # + --bulk-kg 5000 --rare-kg 0 ; --bulk-kg 0 --rare-kg 5
python3 scripts/loadtest/shop_load.py --label K1 --orders 200 --duration 1800 --phone-base 100000
python3 scripts/loadtest/shop_load.py --label K2 --orders 200 --duration 300  --phone-base 200000
python3 scripts/loadtest/shop_load.py --label K3_<r> --orders <2r> --duration 120 --phone-base <…>   # r = 80,160,320,640
python3 scripts/loadtest/races.py r3-prepare|r3-expired|r1|r2|r3-cancel [--ipn-delay 0.3|0.6]|r4|r6 --mode same|reverse
python3 scripts/loadtest/audit_staging.py --since 2027-01-01T12:40:00Z --save out/AUDIT_FINAL.json
python3 scripts/loadtest/cloud_metrics.py --service cangca-api-staging|cangca-api --start … --end …
python3 scripts/loadtest/prod_read.py                      # production, chỉ GET
python3 -m py_compile scripts/loadtest/*.py                # OK
python3 scripts/check_naming.py                            # OK - không phát sinh vi phạm mới
```
