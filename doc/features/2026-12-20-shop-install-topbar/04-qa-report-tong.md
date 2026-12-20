# QA tổng đợt 20/12 — trước khi lên production · lần 1 · 2026-12-20

```mermaid
flowchart TD
  A["Chạy lại toàn bộ kiểm thử tự động trên máy"] --> B["Đi lại luồng mua trên staging thật, điện thoại và máy tính"]
  B --> C["Thanh cài app, màn hướng dẫn cài, ô nhớ người nhận"]
  C --> D["Quét API công khai: không giá vốn, không dữ liệu khách"]
  D --> E["Menu ERP gọn: staging công khai, từng vai trên máy"]
  E --> F{"Đạt hết tiêu chí?"}
  F -- "đạt" --> G["APPROVED: thanh cài app và menu ERP được xin lên thật"]
  G --> H{"Duy duyệt câu chữ trang Quyền riêng tư?"}
  H -- "chưa" --> I["Nhớ người nhận chưa được lên thật"]
  H -- "duyệt, đã nạp trang" --> J["Nhớ người nhận được lên thật"]
```

> Vai `qa-tester`, chế độ **QA tổng** (worker Claude Opus 5.5) · main `7444888` · Staging: Shop `cangca-loc-staging.web.app`,
> ERP `cangca-erp-staging.web.app`, API `cangca-api-staging-…run.app`. Mọi dữ liệu người nhận là **giả**. Không trả tiền, không gọi IPN,
> không đụng DB staging/production (chỉ gọi API công khai như khách).

## Kết luận: **APPROVED** — IT-1, IT-2, EM-1 đủ điều kiện lên thật; RC-1 đạt kỹ thuật nhưng **vẫn bị chặn production bởi AC11**

- Không có lỗi Critical, High hay Medium nào trong đợt. Không rò giá vốn, không rò dữ liệu khách trên API công khai staging.
- **RC-1-AC11 chưa làm** (đã biết, không tính là lỗi của đợt): trang Quyền riêng tư trên staging, mục 5, vẫn có câu "Các thông tin này
  không chứa họ tên, số điện thoại hay địa chỉ". Câu này **đã sai trên staging** vì RC-1 đã chạy ở đó. Lên production phải đi kèm hoặc
  sau khi Duy duyệt và nạp đoạn thay thế ở `doc/features/2026-12-20-checkout-remember-customer/05-phap-ly.md` §4.
- Hai cách lên thật hợp lệ: (a) lên cả 3 việc **sau khi** nạp xong AC11; (b) lên IT-1, IT-2, EM-1 trước, RC-1 chờ AC11 (cần build Shop
  không kèm RC-1 hoặc có cờ tắt; hiện code RC-1 đã ở `main`, điều phối viên tự quyết cách tách).

## Tổng

| Nhóm | Số ca | ✅ | ❌ | ⏸ |
|---|---|---|---|---|
| Tiêu chí 3 hồ sơ (IT-1 10, IT-2 9, RC-1 11, EM-1 6) | 36 | 35 | 0 | 1 (RC-1-AC11) |
| Kịch bản QA tổng trên **staging thật** (thanh cài, `/install-app/`, luồng mua, nhớ người nhận) | 106 | 106 | 0 | 0 |
| Kịch bản EM-1 trên ERP build thật + backend local (6 tài khoản × 1280/360) | 68 | 68 | 0 | 0 |
| Bộ e2e và test có sẵn (xem mục Lệnh đã chạy) | 2.103 | 2.101 | 0 | 2 (bỏ qua có lý do) |

Hai lượt đỏ của kịch bản staging lúc đầu là lỗi **kịch bản QA**, không phải lỗi sản phẩm: (1) em ghi `dismissed_at` dạng chuỗi ISO
trong khi code lưu số mili-giây; (2) đếm nhầm yêu cầu prefetch `_rsc` của Next.js là yêu cầu từ thanh; (3) chờ điều hướng sang
`/install-app/` chỉ 1,5 giây. Đã sửa kịch bản và chạy lại toàn bộ, kết quả ở bảng trên. Một lượt "đặt lần 2" bị máy chủ trả
`TOO_MANY_OPEN_ORDERS` vì SĐT giả đó đã có 2 đơn chưa trả từ lượt trước: **đúng luật BR-BH-31** (tối đa 2 đơn chưa trả mỗi SĐT);
đã chạy lại bằng SĐT giả khác, lần 2 điền sẵn và tạo đơn thành công.

## Theo AC (việc × AC × kết quả × bằng chứng)

Ảnh ở thư mục tạm `/tmp/qatong2012/shots/` (43 ảnh, **không commit**). "Staging" = chạy Chromium trên site staging thật; "local" = bộ
e2e trên máy (backend SQLite tạm, Shop/ERP build thật `USE_MOCK=0`).

### IT-1 — Thanh cài app trên cùng

| AC | Kết quả | Bằng chứng |
|---|---|---|
| IT-1-AC1 | ✅ | Staging, 360 px, UA iPhone Safari và Android Chrome, ngữ cảnh mới: thanh hiện ngay lần mở đầu ở `/`, `/shop/`, trang món, `/blog/`, `/about/`; nằm sát mép trên (y = 0), chữ đúng, X ≥ 44×44, không cuộn ngang, không che logo/giỏ/ô tìm. Ảnh `it1-ios-home-360.png`, `it1-android-home-360.png` |
| IT-1-AC2 | ✅ | Staging: bấm X ẩn ngay, tải lại vẫn ẩn; giả đồng hồ X cách 6 ngày → ẩn, 8 ngày → hiện (cả 2 UA). Local: `install_app` 74/74 |
| IT-1-AC3 | ✅ (local) | Hộp cài thật chỉ có trên máy thật; local giả lập sự kiện cài: `install_app`, `install_app_qa` xanh |
| IT-1-AC4 | ✅ (local) | Như trên, ca huỷ ở hộp cài: thanh còn, lần sau sang `/install-app/` |
| IT-1-AC5 | ✅ | Staging: iPhone Safari bấm "Cài" → `/install-app/` nhánh `ios_safari`; Android Chrome không có sự kiện cài → nhánh `android_manual` |
| IT-1-AC6 | ✅ | Staging: không thanh ở `/shop/cart/`, `/shop/checkout/`, `/shop/orders/`, `/install-app/` (2 UA). Local: đơn chờ trả tiền không thanh |
| IT-1-AC7 | ✅ | Staging: máy tính 1280 không thanh (ảnh `it1-desktop-home-1280.png`). Local: standalone và build tắt cờ không thanh |
| IT-1-AC8 | ✅ | Staging: không còn phần tử `[data-install-prompt]` (dải đáy cũ); nút Zalo, thanh menu đáy đúng chỗ (ảnh `it1-ios-home-360.png`) |
| IT-1-AC9 | ✅ | Staging: sau khi bấm X, 0 yêu cầu mạng (trừ prefetch trang của Next.js, không do thanh); `shop_install_prompt_v1` chỉ có `visits`, `dismissed_at`, `installed` |
| IT-1-AC10 | ✅ (local) | `install_app_qa`: `role="region"` nhãn "Gợi ý cài app", không cướp tiêu điểm, X trả tiêu điểm về `#main-content` |

### IT-2 — Màn `/install-app/`

| AC | Kết quả | Bằng chứng (staging, mở thẳng link ở ngữ cảnh mới) |
|---|---|---|
| IT-2-AC1 | ✅ | iPhone Safari 360 và 1280: nhánh `ios_safari`, có "Thêm vào MH chính", "Về trang chủ". Ảnh `it2-ios_safari-360.png`, `it2-ios_safari_1280-1280.png` |
| IT-2-AC2 | ✅ | Chrome iPhone: nhánh `ios_other`, câu "Mở bằng Safari để thêm Cá Về vào màn hình chính", nút "Chép link". Ảnh `it2-ios_chrome-360.png` |
| IT-2-AC3 | ✅ | Zalo Android: nhánh `in_app`, "Mở bằng trình duyệt", "Chép link". Bản sửa L2 đã có trên staging ("Bấm “Cài app Cá Về” trên màn này…"). Ảnh `it2-zalo-360.png` |
| IT-2-AC4 | ✅ | Firefox Android và Chrome Android không sự kiện: nhánh `android_manual`, "Thêm vào màn hình chính". Ảnh `it2-firefox-360.png` |
| IT-2-AC5 | ✅ (local) | Cần sự kiện cài: `install_app`, `install_app_qa` xanh |
| IT-2-AC6 | ✅ | Máy tính 1280: "Mở trang này trên điện thoại để cài app Cá Về", 0 lỗi console. Ảnh `it2-desktop-1280.png` |
| IT-2-AC7 | ✅ | Mọi nhánh trên mở thẳng `/install-app/` ở ngữ cảnh chưa từng vào Shop, HTTP 200, đúng nhánh |
| IT-2-AC8 | ✅ | `curl` staging: `HTTP/2 200`, `<title>Cài app Cá Về</title>`, `x-robots-tag: noindex, nofollow` |
| IT-2-AC9 | ✅ (local) | Build tắt cờ: `install_app_qa` xanh (QA lô đã chụp ảnh) |

### RC-1 — Nhớ người nhận trên máy khách

| AC | Kết quả | Bằng chứng |
|---|---|---|
| RC-1-AC1 | ✅ | Staging: ô "Nhớ thông tin người nhận trên máy này cho lần đặt sau" mặc định chưa tick, dòng giải thích đúng; local `shop_saved_recipients` 49/49 (gồm ô tách riêng với ô đồng ý chính sách, không tick vẫn đặt được) |
| RC-1-AC2 | ✅ | Staging: tạo đơn thành công khi đã tick → có đúng 1 khoá `shop_saved_recipients_v1`, không chứa mã đơn, giỏ, toạ độ, ghi chú, mã giảm giá; chỉ 1 khoá chứa SĐT giả |
| RC-1-AC3 | ✅ | Staging: lần 2 mở `/shop/checkout/` tự điền tên, SĐT, tỉnh Lâm Đồng, Phường Phan Thiết, số nhà; ô tick bật; banner "Đã điền thông tin lần trước · Xoá thông tin đã lưu"; đặt đơn lần 2 thành công. 360 + 1280. Ảnh `rc1-prefilled-360.png`, `rc1-prefilled-1280.png` |
| RC-1-AC4 | ✅ (local) | `shop_saved_recipients`: 2 người nhận, gõ vài số đầu không gợi ý, đủ 10 số đổi người |
| RC-1-AC5 | ✅ (local) | Cập nhật theo SĐT, tối đa 3, bỏ người lâu nhất |
| RC-1-AC6 | ✅ | Staging 1280: bấm "Xoá thông tin đã lưu" → khoá mất, form trống, bỏ tick, Toast "Đã xoá thông tin đã lưu trên máy này". Ảnh `rc1-cleared-1280.png` |
| RC-1-AC7 | ✅ (local) | Bỏ tick rồi đặt: xoá bản của SĐT đó |
| RC-1-AC8 | ✅ (local) | Dữ liệu hỏng, khác `consentVersion`, mã phường không còn, `localStorage` ném `SecurityError`: không lỗi console, vẫn đặt được |
| RC-1-AC9 | ✅ | Staging: không yêu cầu mạng nào chở SĐT/số nhà ngoài `POST /api/shop/orders/`; `sessionStorage`, console sạch |
| RC-1-AC10 | ✅ | Staging: `/`, `/shop/cart/`, `/shop/orders/` không hiện tên/SĐT đã lưu |
| RC-1-AC11 | ⏸ **chặn production** | Staging `public/content/entries/<trang quyền riêng tư>/` mục 5 vẫn còn câu cũ "không chứa họ tên, số điện thoại hay địa chỉ" (kiểm 20/12 19:2x) |

### EM-1 — Menu ERP gọn

| AC | owner | manager | warehouse_staff | delivery_staff | customer_service | superuser | Kết quả |
|---|---|---|---|---|---|---|---|
| AC1 menu chủ, khu rỗng ẩn tiêu đề | ✅ | | | | | ✅ | ✅ |
| AC2 giao của "Giữ" và quyền | | ✅ | ✅ | ✅ | ✅ | | ✅ |
| AC3 ô tìm nhanh không có mục ẩn (gõ "Báo cáo lãi lỗ", "Nội dung", "Nhật ký") | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| AC3 trang Tài khoản | | | | | | | ✅ theo QA lô (AI tắt); B1 lô (bật AI) vẫn Low |
| AC4 gõ thẳng `/reports/`, `/content/`, `/suppliers/`, `/audit-logs/` | ✅ | | ✅ | | | | ✅ |
| AC5 một danh sách hằng số | | | | | | | ✅ `ACTIVE_NAV_KEYS` ở `erp-console/shared/lib/nav.ts:570` (tiêu chí mã nguồn) |
| AC6 trang đầu không vòng lặp | ✅ `/overview/` | ✅ `/overview/` | ✅ `/overview/` | ✅ `/my-deliveries/` | ✅ `/confirmation/` | ✅ `/overview/` | ✅ |

Menu thực tế (1280 = ngăn kéo 360, cả 6 tài khoản khớp):
owner/superuser: Tổng quan · Đơn & tiền, Khách hàng, Gọi xác nhận, Giao hàng · Mua hàng, Kho & lô, Danh mục & giá, Mã giảm giá · Nhân sự, Phân quyền.
manager: bỏ Mã giảm giá, Nhân sự, Phân quyền. warehouse_staff: Tổng quan, Đơn & tiền, Giao hàng, Mua hàng, Kho & lô, Danh mục & giá.
delivery_staff: Việc giao của tôi. customer_service: Đơn & tiền, Gọi xác nhận. Ảnh `em1-<tài khoản>-1280.png`, `em1-<tài khoản>-360-drawer.png`, `em1-<tài khoản>-search.png`.

**ERP staging:** không có tài khoản demo staging trong `doc/ops/` (mật khẩu chỉ nằm ở Secret Manager, worker không được đọc), nên
trên staging chỉ kiểm phần công khai: trang `/login/` 200, có ô tài khoản/mật khẩu (1280 + 360, 0 lỗi console); `/reports/`,
`/content/`, `/overview/` chưa đăng nhập đều về `/login/?next=…` (trang ẩn vẫn tồn tại, không lộ dữ liệu); header
`x-robots-tag: noindex, nofollow`. Menu theo vai kiểm trên ERP local như bảng trên.

## Ngoại lệ, biên, ca ngoài đường thuận

| Ca | Kết quả |
|---|---|
| Đồng hồ: X cách 6 ngày ẩn, 8 ngày hiện (staging) | ✅ |
| Bấm "Cài" khi không có sự kiện cài trên Android Chrome (staging, lần đầu điều hướng chậm > 1,5 s) | ✅ mở đúng `/install-app/` |
| Đặt đơn thứ 3 cùng SĐT giả khi đã có 2 đơn chưa trả (staging) | ✅ máy chủ chặn `TOO_MANY_OPEN_ORDERS`, đúng BR-BH-31; form không lưu người nhận khi đơn lỗi |
| Chuyển storage sang ngữ cảnh 1280 khác (giả "cùng máy, cửa sổ khác") | ✅ vẫn điền sẵn, xoá được |
| Cổng thanh toán bị chặn (route chặn mọi địa chỉ `sepay`) sau khi tạo đơn | ✅ không lỗi console ở luồng thành công; đơn để TTL tự huỷ |

## Phân quyền

| Group | Menu ERP | Gõ địa chỉ trang ẩn | API nội bộ khi chưa đăng nhập |
|---|---|---|---|
| owner, manager, warehouse_staff, delivery_staff, customer_service, superuser | đúng danh sách gọn ∩ quyền (local) | owner, warehouse_staff mở được như cũ (local) | — |
| chưa đăng nhập | — | ERP staging chuyển về `/login/` | staging: `auth/me/`, `sales/orders/`, `reports/batches/`, `dashboard/summary/`, `audit-logs/`, `confirmation/search/`, `staff/groups/` đều **401** |

Không có token từng Group trên staging, nên phần API theo Group trên staging **chỉ kiểm phần công khai**; phần theo Group đã có trong
`general_rules` và `full_flow` chạy local (xanh).

## Rò giá vốn (API công khai staging)

| Endpoint | Kết quả |
|---|---|
| `GET /api/shop/catalog/` (6 món) | ✅ khoá: `item_code, name, price, min_qty, qty_step, unit, stock_level, group, image…`; **không** có khoá chứa `cost`, `landed`, `margin`, `sellable` |
| `GET /api/shop/catalog/<mã>/` cả 6 món | ✅ không có khoá giá vốn, không `sellable_qty` (chỉ `stock_level` dạng mức) |
| `GET /api/public/site-info/`, `public/content/entries/`, `categories/`, `footer-links/` | ✅ không có số liệu giá vốn |

## Rò dữ liệu cá nhân

| Chỗ | Kết quả |
|---|---|
| `public/site-info/` | ✅ chỉ thông tin **người bán** (bắt buộc công khai), không có dữ liệu khách |
| `POST shop/orders/lookup/` (mã + SĐT giả của đơn thử) | ✅ trả trạng thái, dòng hàng, tiền; **không** tên, SĐT, địa chỉ người nhận. `GET` bị chặn 405; mã sai trả 404 chung |
| Catalog, item detail, content | ✅ không chuỗi dạng SĐT, không khoá `customer`, `recipient`, `address` |
| Trình duyệt staging sau đặt đơn | ✅ PII chỉ trong khoá `shop_saved_recipients_v1` khi khách tick; không ở URL, console, `sessionStorage`, yêu cầu mạng khác |
| Ảnh và báo cáo | ✅ chỉ dữ liệu giả ("Nguyễn Thử Tổng", `09000020xx`, "12 Đường Thử QA") |

## Hồi quy

| Bộ | Kết quả |
|---|---|
| `general_rules` | 205 đạt, 0 lỗi, 1 bỏ qua (axe-core không có sẵn, không cài thêm) |
| `full_flow` | 137 đạt, 0 lỗi |
| `install_app` (cài app cũ S1–S7 + IT-1/IT-2) | 74 đạt, 0 lỗi, 1 bỏ qua (cắt mạng Service Worker, Chromium không hỗ trợ đồng nhất; đã kiểm thay bằng `/offline/` + Cache Storage) |
| `install_app_qa` (bài QA độc lập) | 65 đạt, 0 lỗi |
| `shop_saved_recipients` | 49 đạt, 0 lỗi |
| `test-install-prompt.mjs` / `test-saved-recipients.mjs` | 96/96, 72/72 |
| `erp-console` `npm test` | 1403/1403 |

## Lỗi

Không có lỗi chặn. Ghi nhận (không chặn, chuyển điều phối viên):

- **G1 · Low · RC-1 (staging config):** staging trả `privacy_consent_required: false`, nên form staging **không có** ô đồng ý chính
  sách; e2e local chạy với cờ bật. Ca "ô nhớ tách riêng với ô đồng ý" chỉ kiểm được ở local. Nên xác nhận cờ này trên production trước
  khi lên (em không đọc cấu hình production).
- **G2 · Low · staging dữ liệu:** thông tin người bán trên staging còn chữ giữ chỗ (`[Mã số thuế]`, `[Loại hình kinh doanh]`,
  `[Link fanpage Facebook]`). Chỉ là staging, không phải lỗi đợt này.
- Còn mở từ QA lô, không đổi: IT L1 (thanh đẩy đầu trang 53 px khi JS chậm), IT L3 (nút quay lại về `/`), EM-1 B1 (bật AI thì
  trang Tài khoản còn "AI của tôi"), RC-1 quan sát 1–4 (Low, PO/Duy quyết). IT L2 **đã sửa và có trên staging**.

## Đơn thử trên staging (để TTL tự huỷ, không trả tiền)

3 đơn có mã ghi nhận + 1 đơn ở lượt kịch bản đầu (bị dừng giữa chừng, không lấy mã), đều 0,5 kg Cá thu, SĐT giả `0900002012`/`0900002013`:
`SO261220-812AF9` (giữ chỗ tới 19:43 giờ VN, trạng thái "Chờ thanh toán" lúc kiểm), `SO261220-DF316F`, `SO261220-165CC0`. Không gọi IPN,
cổng SePay bị chặn trong trình duyệt.

## Chưa kiểm

- Máy thật (iPhone Safari, Zalo, Android) và hộp cài thật của hệ điều hành: chỉ giả lập UA trên Chromium.
- ERP staging sau đăng nhập (không có tài khoản demo staging); EM-1 kiểm trên ERP local build thật.
- API staging theo token từng Group (không có token): chỉ kiểm phần công khai + 401 khi chưa đăng nhập.

## Lệnh đã chạy (tóm tắt output)

```text
cd frontend && npm ci                      → found 0 vulnerabilities
node scripts/test-install-prompt.mjs       → test-install-prompt: 96/96 đạt
node scripts/test-saved-recipients.mjs     → test-saved-recipients: 72/72 đạt
cd erp-console && npm ci && npm test       → Tests 1403 passed (1403)
python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow
   lượt 1: build Shop lỗi next/font (tải Google Fonts trả dữ liệu lạ, không do code) → chạy lại một lần theo spec
   lượt 2: PASS general_rules 205 đạt, 0 lỗi, 1 bỏ qua · PASS full_flow 137 đạt, 0 lỗi, 0 bỏ qua · EXIT 0
python3 frontend/e2e/run_shop_e2e.py --suite install_app   → install_app: 74 PASS, 0 FAIL, 1 SKIP · EXIT 0
python3 frontend/e2e/run_install_app_qa.py                 → install_app_qa: 65 PASS, 0 FAIL · EXIT 0
python3 frontend/e2e/shop_saved_recipients.py              → saved_recipients: 49 PASS, 0 FAIL · EXIT 0
python3 scripts/check_naming.py                            → OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
Kịch bản tạm /tmp/qatong2012/staging_walk.py (staging)     → 77 ca thanh cài + /install-app/ đạt; luồng mua + RC-1: 29/29 đạt
Kịch bản tạm /tmp/qatong2012/erp_menu_local.py (local)     → erp_menu: 68 PASS, 0 FAIL
curl staging: catalog/site-info/content 200, lookup sai 404, lookup GET 405, 7 API nội bộ 401, /install-app/ 200 + noindex
```
