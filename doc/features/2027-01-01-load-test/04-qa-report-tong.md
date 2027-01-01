# QA tổng đợt go-live 01/2027 (28/12 + LT-2) trên staging, trước khi lên production · lần 1 · 2027-01-01

```mermaid
flowchart TD
  A["Chạy lại bộ kiểm Shop và ERP trên máy, bản main"] --> B["Quét giá vốn bằng tài khoản từng vai"]
  B --> C["Chủ tạm ngưng trên ERP, Shop chặn đặt, mở lại đặt được ngay"]
  C --> D["Đơn trả thiếu và đơn không trả: chờ hết giờ giữ hàng"]
  D --> E["Đặt giỏ nhiều món và combo trên Shop, đối chiếu lô giữ chỗ"]
  E --> F["Cổng chỉ xem, tick nội bộ, tài liệu hướng dẫn, quét dữ liệu khách"]
  F --> G{"Đạt hết tiêu chí?"}
  G -- "đạt" --> H["APPROVED: điều phối lên production"]
  G -- "chưa" --> I["REJECTED: không lên production"]
```

> Vai `qa-tester`, chế độ **QA tổng** (worker Claude Opus 5.5) · main `3fbd6605` (origin/main lúc viết: `dbad6fb7`, chỉ thêm tài liệu và
> `scripts/loadtest`). Staging: `api:v38` (revision `cangca-api-staging-00049-w96` và các revision sau do điều phối đổi biến giới hạn), adapter
> `v7`, Shop `/version.json` = `v37` (LT-2 không đổi Shop). Mật khẩu Chủ thử và khoá SePay **sandbox** đọc thẳng vào biến, **không in, không
> ghi file, không có trong báo cáo**. Token Chủ lấy 1 lần, đăng xuất khi xong. Dữ liệu người nhận đều **giả** (`QA Tổng Giả …`,
> `0900777xxx`). Không gọi API production, không trả tiền thật, IPN chỉ gọi adapter **staging**. Kịch bản và ảnh ở `/tmp/golive-qa/`
> (ngoài git, **không commit**).

## Kết luận: **APPROVED**. Cả đợt (OS-1, OS-2, CV-1, S4, S10, HD-4, LT-2) trên `api:v38` + adapter `v7` đủ điều kiện lên production

- Không có lỗi Critical, High hay Medium. Không rò giá vốn (token 9 tài khoản × 14 API ở local; API công khai staging), không rò dữ liệu
  khách (API công khai, tra đơn, trang đơn, storage, cổng chỉ xem).
- OS-1 chạy thật trên staging bằng trình duyệt 360 + 1280: tạm ngưng trong ERP → Shop chặn đặt (cả gọi thẳng API: 503 `SHOP_PAUSED`),
  mở lại → đặt được ngay. **Staging đang nhận đơn** sau khi thử: `{"paused":false,"paused_since":null}`.
- OS-2 chạy thật với IPN sandbox: đơn trả thiếu được giữ qua giờ giữ hàng và hiện ở Cần chú ý + Hàng chờ thanh toán; đơn không trả bị huỷ và
  nhả hàng.
- LT-2: giỏ nhiều món và combo đặt trên Shop staging đúng dòng, đúng tổng, giữ đúng lô FEFO; hết hàng trả theo dòng, không lộ lô/kg, hoàn
  tác trọn đơn.
- 4 ghi nhận mức Low (G1–G4), không chặn. **G1** cần điều phối để ý khi lên production (`SHOP_EXPECTED_VERSION`).
- Còn lại trên staging: đơn thử OS-2 A `SO270101-D67654` (được giữ theo luật, không tự huỷ) — điều phối huỷ bằng "Huỷ và hoàn phần đã trả"
  nếu muốn dọn; các đơn thử khác đã tự huỷ hoặc sẽ tự huỷ theo TTL.

## Tổng: 37 dòng kiểm (32 AC + 5 luồng chính) · ✅ 37 · ❌ 0 · ⏸ 0 — trong đó 17 dòng AC dựa một phần hoặc toàn bộ vào test local chạy lại trong lượt này và QA lô/QA tổng trước (ghi ✅ LÔ hoặc ✅ local); 3 phần không kiểm được trên staging (vai khác ngoài Chủ cho OS-1-AC5, tick thật CV-1, cổng S4 đúng mã) đã có bằng chứng local

## Theo AC

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| OS-1-AC1 tạm ngưng: khách không đặt được, thấy câu kèm số cửa hàng, vẫn xem hàng, giỏ còn | ✅ | Playwright staging 360 + 1280 (`os1_pause.py`): sau khi Chủ bấm tạm ngưng trong ERP, `/shop/checkout/` hiện `shop-paused-screen` "Cá Về tạm ngưng nhận đơn online … Gọi <số cửa hàng> …" (số lấy từ `site-info`, khớp `seller.phone`), không có nút Đặt hàng; `/shop/cart/` vẫn "Giỏ hàng (1)"; `/shop/` vẫn thấy món. Gọi thẳng `POST /api/shop/orders/` dữ liệu giả 2 lần: **503** `{"code":"SHOP_PAUSED","detail":"Cá Về tạm ngưng nhận đơn online.","paused_since":…}`, không tạo đơn. Ảnh `shots/os1/paused-{360,1280}-{checkout,cart}.png` |
| OS-1-AC2 đơn cũ vẫn đi tiếp khi tạm ngưng | ✅ LÔ | Đã kiểm ở QA lô và QA tổng 27–28/12 (test `apps.sales.shop_ordering`). Lần này chạy lại local `apps.sales.shop_ordering` trong bộ 110 test: OK |
| OS-1-AC3 đúng lúc bấm: không đơn nửa chừng | ✅ LÔ | Test backend `apps.sales.shop_ordering` (local, OK). Staging không dựng được hai thao tác cùng mili giây |
| OS-1-AC4 mở lại đặt được ngay | ✅ | Bấm "Mở lại nhận đơn" trong ERP → `GET /api/shop/ordering-status/` trả `{"paused":false,"paused_since":null}` ngay; Shop 360 + 1280 vào lại `/shop/checkout/` thấy form và nút Đặt hàng, không còn màn tạm ngưng. Sau đó đặt 2 đơn LT-2 bằng giao diện thành công |
| OS-1-AC5 vai không có quyền | ✅ local · ⏸ staging | Local (seed QA, token từng vai): `qa_warehouse`, `qa_courier1`, `qa_cs1`, `qa_nogroup` gọi `pause/` và `resume/` đều **403**; `qa_manager`, `qa_owner` **200**. Lý do bịa (chuỗi có SĐT, tên giả) → **400** `SHOP_PAUSE_REASON_INVALID`. Staging chỉ có tài khoản Chủ nên không kiểm vai khác; dải báo khi đang tạm ngưng có `can_toggle` theo quyền (QA tổng 28/12 đã kiểm) |
| OS-1-AC6 AuditLog ai, lúc nào, lý do | ✅ | Staging `GET /api/audit-logs/?action=pause_shop_ordering`: dòng id 3628 `actor_display=qa_owner_staging`, `changes={"is_paused":{"from":false,"to":true},"reason_code":"SYSTEM_ISSUE"}`, `note` rỗng. Local: 2 cặp pause/resume của `qa_manager`, `qa_owner` có `paused_minutes`, `reason_code` mã chọn sẵn |
| OS-1-AC7 dải báo ở Tổng quan | ✅ | ERP staging 1280 + 360: "Shop đang tạm ngưng nhận đơn từ 22:46 01/01, lý do: Thanh toán đang trục trặc · người bấm: qa_owner_staging" (giờ VN). Ảnh `shots/os1/erp-{1280,360}-paused.png` |
| OS-1-AC8 lỗi hệ thống không báo "tạm ngưng" | ✅ LÔ | e2e `general_rules`/`full_flow` local và QA tổng 28/12 (mock 503 khác). Không giả lập 503 trên staging |
| OS-1-AC9 API công khai cho đội trực | ✅ | `GET /api/shop/ordering-status/` khi tạm ngưng: đúng 2 khoá `{"paused":true,"paused_since":"2027-01-01T15:45:07Z"}`, không tên người bấm; `site-info` không có `paused_by`. Local cổng `ordering_pause` trả `by_staff_alias`, không tên thật |
| OS-2-AC1 đơn trả thiếu quá giờ giữ không tự huỷ | ✅ | Staging: đơn A `SO270101-D67654` (Cá thu 1 kg, 165.000đ) tạo 22:51 bằng API dữ liệu giả, lập thanh toán, IPN sandbox qua adapter staging `order_amount=115000` → 200 `{"match_status":"UNDERPAID"}`. Giữ chỗ tới 23:21. Điều phối gọi tick 23:23 (`cancelled:91`): đơn A vẫn `BOOKED`, `held_for_payment:true`, lô `LO-0918` vẫn giữ 1,000 kg; Shop tra đơn: `state=payment_short`, "Đã nhận một phần tiền" |
| OS-2-AC2 đơn chưa trả đồng nào quá giờ thì huỷ, nhả hàng | ✅ | Đơn B `SO270101-9EA324` (không trả) sau cùng lần tick: `AUTO_CANCELLED`, Shop "Đã huỷ vì quá giờ thanh toán"; `LO-0918` giảm giữ chỗ về còn 1,000 kg (chỉ đơn A) → đã nhả hàng |
| OS-2-AC3 Chủ thấy ở Cần chú ý, thiếu bao nhiêu, quá bao lâu | ✅ | `GET /api/dashboard/attention/`: `underpaid_held={"count":1,"alert_hours":24,"items":[{"order_code":"SO270101-D67654","total_amount":"165000","paid_total":"115000","missing":"50000","hold_expired_at":…,"urgent":false}]}`. ERP 360 + 1280 Tổng quan: "1 đơn chuyển thiếu đang chờ xử lý · SO270101-D67654 · thiếu 50.000 đ · quá giờ 2 phút", bấm vào mở chi tiết đơn "Quá giờ, đang chờ xử lý tiền thiếu · Tiếp theo: Huỷ và hoàn phần đã trả". `/orders/payments/` (Hàng chờ thanh toán): "115.000 đ · Chuyển thiếu · Chờ xử lý · SO270101-D67654 · Đơn quá giờ, đang giữ · Thiếu 50.000 đ". Ảnh `shots/os2-{overview,target,payments}-{360,1280}.png` |
| OS-2-AC4 khách bù đủ thì đi tiếp | ✅ LÔ | Test `apps.sales.shop_ordering.tests.test_underpaid_hold` (local OK). Không bù trên staging để giữ đơn A cho AC1, AC3 |
| OS-2-AC5 Chủ huỷ, nhả hàng, sinh phiếu hoàn | ✅ LÔ | Test `test_underpaid_hold` (local OK). Staging: đơn A có `available_actions` chứa `cancel_underpaid`; không bấm huỷ để đơn tự về theo luồng (không phát sinh phiếu hoàn thật) |
| OS-2-AC6 không lộ giá vốn, không thêm PII | ✅ | `dashboard/attention` trả `underpaid_held` chỉ có số đếm, mã đơn, số tiền (xem mục Rò dữ liệu). Tra đơn công khai đơn A: không tên/SĐT/địa chỉ, không khoá giá vốn |
| OS-2-AC7 đơn đã tự huỷ trước bản này không đổi | ✅ LÔ | Test `test_underpaid_hold` (local OK) |
| CV-1-AC1…AC6 tick chạy việc quá hạn gọi xác nhận | ✅ LÔ · ⏸ staging | Local: `test_internal_tick`, `test_internal_tick_confirmation`, `test_confirmation_escalation` trong bộ 110 test OK. QA tổng 28/12 đã chạy tick thật trên staging. Lần này không có token nội bộ nên không gọi tick; hàng gọi xác nhận staging có 1.000 dòng PENDING (đơn đo tải), **0** dòng quá cửa sổ mà chưa chuyển |
| CV-1-AC7 không/sai `X-Internal-Token` | ✅ | Staging `POST /api/internal/jobs/periodic-tick/` không token và sai token: **401** `{"detail":"Sai service token."}` |
| S4-AC1 đủ các dòng | ✅ local | Local với mã giả 48 ký tự (`OSIN_PORTAL_ENV=staging`): `health`, `payment_mismatches`, `holding_orders`, `call_tasks`, `ordering_pause`, `release` đều **200** `complete:true`; `bank_feed` **501** `complete:false`; view lạ **404** `unknown_view`. Staging: không có mã chỉ xem (không được đọc secret này), QA tổng 28/12 đã kiểm thật |
| S4-AC2 không PII, giá vốn | ✅ local | Khoá trả về của 6 view (local): không có khoá tên/SĐT/địa chỉ/cost; quét số kiểu SĐT trong thân: 0 |
| S4-AC3 không quyền bị từ chối, không lộ | ✅ | **Staging**: không mã, `Bearer` sai, `Token` nhân viên → **401** cùng thân `{"detail":"Không có quyền.","code":"unauthorized"}` cho cả 5 view có thật lẫn view không tồn tại. Local: mã ngắn hơn 40 ký tự cũng 401 |
| S4-AC4 chỉ xem | ✅ | Staging `POST` không mã: 401. Local đúng mã: `POST`, `DELETE` → **405** |
| S4-AC5 đang lỗi không nhầm "không có gì" | ✅ local | `bank_feed` 501 `complete:false`; QA tổng 28/12 đã kiểm 429/503 |
| S4-AC6 bán hàng không chậm | ✅ LÔ | QA lô S4 (p95 cổng 150 ms). LT-1 kiểm lại v38 (`57e9e437`) không hồi quy |
| S10-AC2…AC4 lên bản có người canh | ✅ LÔ · ghi nhận | Local `release` trả `backend_version`, `frontend_version_expected`. Staging `/version.json` = `{"version":"v37"}`, `cache-control: no-cache, max-age=0`. API đã là v38 nhưng Shop không build lại (LT-2 không đổi Shop), xem ghi nhận G1 |
| HD-4-AC1…AC5 tài liệu hướng dẫn | ✅ | `/guide/` ERP staging 360 + 1280: **200**, có mục "5.2 Tạm ngưng nhận đơn và mở lại nhận đơn trực tuyến trên Shop", "5.3 Đơn chuyển thiếu được giữ…", FAQ 13 "Muốn ngừng nhận đơn tạm thời thì làm sao?", FAQ 14 "Khách chuyển thiếu tiền thì đơn có bị huỷ không?", có "quá 24 giờ báo khẩn". Không có địa chỉ `run.app`, không token trong trang |
| LT-2-AC1 khoá lô theo thứ tự, giỏ nhiều món và combo đúng dòng, đúng tổng, FEFO; hết hàng theo dòng không lộ lô/kg | ✅ | Shop staging bằng giao diện (`lt2_shop.py`): [360] `SO270101-E62C0E` = Cá thu 1 kg + Hũ mực 1 hũ = **345.000đ**; [1280] `SO270101-D52214` = Cá thu 1 kg + Bạch tuộc 0,5 kg + Mực ống 0,5 kg + Hũ mực 2 hũ = **782.500đ** (đúng 165.000 + 140.000 + 117.500 + 360.000). ERP chi tiết đơn: 4 dòng đúng thứ tự giỏ; lô giữ: `LO-0918` (Cá thu), `LO-0922` (Bạch tuộc), `LO-0907` (Mực ống), `NT-MUC-TP-261224-27455` 1,000 kg cho 2 hũ (0,5 kg/hũ). Mỗi món có 2 lô cùng HSD 12/06/2027, hệ thống chọn lô **nhập sớm hơn** (24/09, 19/09 so với 10/11) → đúng FEFO. Lượng giữ khớp tổng đơn thử (Cá thu 4,000 kg = 4 đơn × 1 kg). Hết hàng: giỏ Cá thu 1 kg + Hũ mực 10 hũ → **400** `{"lines":[{"item_code":"HU-MUC-NGAM-MAU","stock_level":"short"}],"code":"OUT_OF_STOCK"}`, không mã lô, không số kg, Cá thu không bị giữ thêm (vẫn 4,000 kg) → hoàn tác cả đơn. Local test `test_order_deadlock_and_logging` (khoá theo pk, gộp lô chung giữa món lẻ và combo) OK |
| LT-2-AC2 thử lại deadlock 1 lần, lặp lại thì 400 `ORDER_BUSY` | ✅ LÔ | Local test `test_deadlock_40p01_*`, `test_non_deadlock_operational_error_is_not_retried` OK; test 2 luồng thật cần Postgres bị bỏ qua trên SQLite (chạy trên GitHub Actions). LT-1 kiểm lại v38 trên staging: B1 đóng |
| LT-2-AC3 log 500 có che DETAIL, SĐT, email | ✅ LÔ | Local test `test_request_console_redacts_*`, `test_root_console_redacts_*`, `test_uncaught_500_logs_traceback_without_pii_*` OK. QA tổng không đọc log Cloud Run (không gcloud ngoài 2 secret được phép) |
| LT-2-AC4 gunicorn `sync` 3 worker | ✅ LÔ | `backend/Dockerfile` ở `cbc135d7`; số đo trong `04-qa-report.md` mục "Chạy lại với gthread 3x2". Không đọc cấu hình Cloud Run |
| LT-2-AC5 adapter thử lại khi 429 | ✅ LÔ | Local `adapter/tests/test_ipn.py` 31 passed (có `test_django_429_then_200_retries_*`, `test_django_429_exhausting_retries_*`). IPN staging thật qua adapter v7 trả 200 |

## Luồng chính không hồi quy

| Luồng | Kết quả | Bằng chứng |
|---|---|---|
| Shop: trang chủ → danh mục → trang món → giỏ → đặt → mở cổng | ✅ | 360 + 1280 trên staging: giỏ lưu đúng mã, checkout có "Chuyển khoản", bấm đúp Đặt hàng → đúng 1 đơn và đúng 1 lần mở cổng SePay sandbox (cổng bị chặn trong trình duyệt, không trả tiền). Console không lỗi đỏ. Ảnh `shots/lt2/{home,catalog,cart,checkout,order-page}-{360,1280}.png` |
| ERP: Tổng quan, Đơn, chi tiết đơn, Gọi xác nhận, Giao hàng, Kho & lô | ✅ | 360 + 1280 (`erp_main.py`): mở được, không văng đăng nhập, không cuộn ngang, console không lỗi đỏ; Tổng quan có khối "Cần chú ý"; chi tiết đơn `/orders/detail/?id=4953` mở được. Ảnh `shots/erp/*.png` |
| `/guide/` ERP staging | ✅ | Xem HD-4 |
| e2e local `general_rules` | ✅ | 224 PASS, 0 FAIL, 1 SKIP (axe-core không cài sẵn) |
| e2e local `full_flow` | ✅ | 192 PASS, 0 FAIL, 0 SKIP |

## Phân quyền tạm ngưng (local, token từng vai)

| Vai | `POST pause/` | `POST resume/` |
|---|---|---|
| owner | 200 | 200 |
| manager | 200 | 200 |
| warehouse_staff | 403 | 403 |
| delivery_staff | 403 | 403 |
| customer_service | 403 | 403 |
| không nhóm | 403 | 403 |

## Rò giá vốn (local, seed `seed_demo` + `seed_qa`, token từng vai)

Khoá tìm: `*cost*`, `*margin*`, `*profit*`, `*pnl*`, `*landed*`, `purchase_price`. ⚠ = có khoá giá vốn trong thân (chỉ được phép với Chủ).

| Tài khoản | orders | batches | item-promotions | vouchers | items | delivery/notes | confirmation/queue | dashboard/summary | dashboard/attention | shop/catalog | bundle-lines | reports/batches | ledger |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qa_owner | 200 | 200 ⚠`landed_unit_cost` | 200 | 200 | 200 | 200 | 200 | 200 ⚠`unit_cost` | 200 | 200 | 200 | 200 ⚠ báo cáo lãi lỗ | 200 |
| qa_manager | 200 | 200 | 200 | 403 | 200 | 200 | 200 | 200 | 200 | 200 | 200 | 403 | 200 |
| qa_warehouse | 200 | 200 | 403 | 403 | 200 | 200 | 403 | 200 | 200 | 200 | 200 | 403 | 200 |
| qa_courier1 | 200 | 403 | 403 | 403 | 403 | 200 | 403 | 403 | 403 | 200 | 403 | 403 | 403 |
| qa_cs1 | 200 | 403 | 403 | 403 | 403 | 403 | 200 | 403 | 200 | 200 | 403 | 403 | 403 |
| qa_warehouse_courier | 200 | 200 | 403 | 403 | 200 | 200 | 403 | 200 | 200 | 200 | 200 | 403 | 200 |
| qa_warehouse_cs | 200 | 200 | 403 | 403 | 200 | 200 | 200 | 200 | 200 | 200 | 200 | 403 | 200 |
| qa_nogroup | 403 | 403 | 403 | 403 | 403 | 403 | 403 | 403 | 403 | 200 | 403 | 403 | 403 |
| ẩn danh | 401 | 401 | 401 | 401 | 401 | 401 | 401 | 401 | 401 | 200 | 401 | 401 | 401 |

Vai khác chỉ thấy cờ `"can_cost":false` ở `dashboard/summary` (cờ, không phải số). Chi tiết đơn và chi tiết lô của `qa_manager`,
`qa_warehouse`, `qa_cs1`: 0 khoá giá vốn; `reports/batch/<mã>/` 403. `delivery_staff` xem chi tiết đơn không thuộc mình: 404.
Staging: `shop/catalog`, `site-info`, `ordering-status`, `public/content/*`, tra đơn công khai: 0 khoá giá vốn; HTML danh mục Shop không có
`landed`, `unit_cost`, `qty_available`.

## Rò dữ liệu cá nhân

- API công khai staging (`shop/catalog`, `ordering-status`, `public/content/entries|categories|footer-links`): 0 khoá tên/SĐT/địa chỉ,
  0 số kiểu SĐT. `site-info` có `phone`, `address`, `email` của **người bán** (số hotline cửa hàng), đúng thiết kế.
- Tra đơn công khai (`POST /api/shop/orders/lookup/`, bằng mã tra đơn và bằng SĐT): không tên, SĐT, địa chỉ người nhận, `delivery: null`;
  `GET` → **405**.
- Trang đơn công khai Shop 360 + 1280: không hiện tên, SĐT người nhận; `localStorage`, `sessionStorage`, URL không có tên, SĐT.
- Cổng chỉ xem (local): 0 khoá PII, 0 số kiểu SĐT.
- Hàng gọi xác nhận ERP trả tên/SĐT/địa chỉ cho Chủ: đúng quyền (Chủ được xem).

## Lỗi

Không có lỗi Critical, High, Medium.

## Ghi nhận (Low, không chặn)

- **G1 · S10:** Shop staging `/version.json` là `v37` trong khi API là `v38`. LT-2 không đổi Shop nên hợp lý, nhưng khi lên production
  điều phối cần đặt `SHOP_EXPECTED_VERSION` khớp bản Shop thật đang phục vụ (không mặc định bằng `APP_VERSION`), nếu không cổng `release`
  sẽ báo lệch bản. Em không đọc được cổng staging để xem giá trị hiện tại.
- **G2 · dữ liệu thử:** staging còn ~1.000 phiếu gọi xác nhận PENDING của đơn đo tải và các đơn thử QA tổng (để TTL tự huỷ). Không ảnh
  hưởng production.
- **G3 · kiểm trên staging phải nới giới hạn:** các đơn đo tải chạy từ cùng IP làm `THROTTLE_SHOP_ORDER_CREATE` và
  `SHOP_MAX_OPEN_ORDERS_PER_IP` chặn đơn thử (429, rồi 400 `TOO_MANY_OPEN_ORDERS`). Đúng luật BR-BH-31. Điều phối đã nới tạm rồi trả về
  mặc định.
- **G4 · lệch tạm giữa danh mục và tồn:** `LT-HIEM` báo `out` ở danh mục trước khi điều phối gọi tick, sau tick nhả hàng thì đặt được và
  danh mục đổi sang `in`. Đúng hành vi (tồn bị đơn đo tải giữ), không phải lỗi.

## Lệnh đã chạy

Local trên worktree (cổng 8000/3000/3100 chỉ mình em dùng; `backend/.venv` dựng từ `requirements.txt`, `npm ci` sạch ở `frontend/` và
`erp-console/`, 0 vulnerabilities):

```
$ python3 frontend/e2e/run_shop_e2e.py --suite general_rules        # exit 0
PASS CR-11-AC8 món Sắp có & mô tả mục Ngâm tương không có câu chữ công dụng/sức khoẻ/ATTP cấm
== general_rules: 224 PASS, 0 FAIL, 1 SKIP            # SKIP: axe-core không có sẵn trên máy
======== TỔNG KẾT
PASS  general_rules: 224 đạt, 0 lỗi, 1 bỏ qua

$ python3 frontend/e2e/run_shop_e2e.py --suite full_flow            # exit 0
PASS [1280] CR-10-AC2 màn đặt hàng hiện đúng '2 hũ' và tổng '390.000đ'
== full_flow: 192 PASS, 0 FAIL, 0 SKIP
======== TỔNG KẾT
PASS  full_flow: 192 đạt, 0 lỗi, 0 bỏ qua

$ manage.py test apps.sales.orders.tests.test_order_deadlock_and_logging apps.sales.orders.tests.test_shop_create --parallel 1
Ran 39 tests in 0.844s
OK (skipped=1)                                        # test 2 luồng cần PostgreSQL

$ manage.py test apps.sales.orders.tests.test_internal_tick apps.sales.orders.tests.test_internal_tick_confirmation \
    apps.delivery.tests.test_confirmation_escalation apps.osin_portal apps.sales.shop_ordering --parallel 1
Ran 110 tests in 3.766s
OK (skipped=2)

$ adapter: pytest -q tests/test_ipn.py
31 passed, 1 warning in 1.80s
```

Điều phối đã chạy toàn bộ trên `3fbd6605`: backend `Ran 4425 tests … OK (skipped=22)`, `makemigrations` No changes, adapter 75 passed
(không chạy lại toàn bộ trong lượt này).

Staging (kịch bản ở `/tmp/golive-qa/scripts/`, ảnh ở `/tmp/golive-qa/shots/`): `os1_pause.py` (26 PASS, 0 FAIL ở lần chạy cuối; lần đầu
FAIL do kịch bản thêm món sai nút, đã sửa kịch bản, không phải lỗi sản phẩm), `os1_api.py`, `stg_os2_create.py`, `os2_check.py`,
`payq2.py`, `lt2_shop.py` (16 PASS, 0 FAIL), `lt2_verify.py`, `lt2_batches.py`, `lt2_oos.py`, `lookup_pii.py`, `erp_main.py`
(34 PASS, 0 FAIL), `guide.py`, `cv1.py`, `stg_read.py`. Local: `cost_scan.py`, `local_roles.py`.
