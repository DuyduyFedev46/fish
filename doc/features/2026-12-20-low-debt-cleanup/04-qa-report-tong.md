# QA tổng — Trả nợ Low đợt 20/12 (LD-1…LD-5) trên staging · 20/12/2026

```mermaid
flowchart TD
  A["Chạy lại bộ kiểm tự động trên máy"] --> B["Đi lại trên staging thật: điện thoại và máy tính"]
  B --> C["Đặt 4 đơn thử bằng dữ liệu giả, không trả tiền"]
  C --> D["Quét API công khai: giá vốn và dữ liệu khách"]
  D --> E["ERP: menu gọn, bật và tắt AI"]
  E --> F{"Mọi tiêu chí đều đạt?"}
  F -- "đạt" --> G{"Duy duyệt lên thật?"}
  F -- "chưa đạt" --> H["Trả lại dev"]
```

Người kiểm: worker `qa-tester` (Claude Opus 5.5), chế độ QA tổng. Bản kiểm: `main` `0357f88`, staging Shop
https://cangca-loc-staging.web.app , ERP https://cangca-erp-staging.web.app , API staging (backend không đổi trong đợt này).

## Kết luận: APPROVED. 12/12 AC đạt trên staging và local, hồi quy xanh, không rò giá vốn hay dữ liệu khách

## Tổng: 12 AC · ✅ 12 · ❌ 0 · ⏸ 0 (cộng 1 mục ⏸ ngoài AC: menu ERP trên staging khi đã đăng nhập, xem Ghi nhận)

## Theo AC

Môi trường: "staging" nghĩa là chạy Playwright Chromium trên staging thật. "iPhone 13" và "Pixel 7" là thông số giả lập
`p.devices` của Playwright, cùng chạy trên Chromium (máy không có WebKit).

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| LD-1-AC1 | ✅ | **Staging**, iPhone 13 và Pixel 7, giữ mọi gói JS `/_next/static/*.js` 1,5 giây. Ở `/` và `/about/`: đầu header 53 px trước khi JS chạy, 53 px sau khi chạy. Bộ lấy mẫu theo từng khung hình (MutationObserver + rAF) cho min = max = 53, tức lệch 0 px. `html[data-install-prompt=reserve]` có sẵn trước khi JS chạy. Ở `/shop/`: trang trắng tới khi JS chạy (xem Ghi nhận 1), header vẽ lần đầu đã ở 53 px và giữ nguyên, min = max = 53. Ảnh `ld1-iPhone13-shop.png`, `ld1-Pixel7-shop.png` |
| LD-1-AC2 | ✅ | **Staging**, giữ JS 1,5 giây: `/shop/cart/`, `/shop/checkout/`, `/install-app/` trên iPhone 13 và Pixel 7, cùng `/` và `/shop/` ở máy tính 1280: không có thuộc tính chừa chỗ, header ở 0 px ở mọi khung hình. Đã bấm X rồi tải lại (còn trong 7 ngày): không có thanh, header ở 0 |
| LD-1-AC3 | ✅ | **Staging**: bấm X ở đầu `/` thì `scrollY = 0`, header 0, thanh và chỗ chừa mất (cả 2 máy). Ngoài đường thuận: cuộn `/shop/` xuống 400 px rồi bấm X (bấm bằng JS để Playwright không tự cuộn tới nút) thì `scrollY` từ 400 thành 347, tức chỉ mất đúng 53 px của thanh. Trang không nhảy lên đầu, tiêu điểm ở `main-content`. **Local**: `install_app` 85 đạt, 0 lỗi |
| LD-2-AC1 | ✅ | **Staging**, cả 2 máy: từ `/shop/` và `/about/` bấm "Cài", sang `/install-app/`, bấm "Quay lại" thì về đúng trang trước |
| LD-2-AC2 | ✅ | **Staging**, cả 2 máy: mở thẳng `/install-app/` ở tab mới rồi bấm "Quay lại" thì về `/`, không rời Shop |
| LD-3-AC1 | ✅ | **Local**: ERP build `NEXT_PUBLIC_AI_FEATURES=1`, BE `AI_ENABLED=1` (SQLite tạm, `seed_demo` + `seed_qa`), `qa_owner` và `qa_manager`, 360 + 1280. Menu avatar chỉ có "Tài khoản của tôi" và "Đăng xuất"; `/account/` không có "AI của tôi"; gõ thẳng `/ai/settings/` vẫn mở màn "AI của tôi" (16/16). Build tắt AI (giống staging): không có mục, `/ai/settings/` báo "Không tìm thấy trang này" (16/16). Ảnh `ld3-*` |
| LD-3-AC2 | ✅ | `cd erp-console && npm ci && npm test`: 123 file, 1412 ca đạt |
| LD-4-AC1 | ✅ | **Staging**, 360 và 1280, BE staging thật: form đã điền sẵn người A, khách chưa sửa gì. Gõ 9 số thì chưa xoá. Gõ đủ 10 số của một SĐT lạ thì xoá tên, số nhà, phường; banner ẩn; ô nhớ bỏ tick. **Local**: `shop_saved_recipients.py` có ca tự tick lại thì giữ |
| LD-4-AC2 | ✅ | **Staging**, 360 và 1280: sửa số nhà rồi gõ SĐT lạ thì giữ nguyên tên, số nhà và phường đang có. Gõ lại SĐT của A thì giữ chữ đang sửa (đúng bản sửa B1). **Local**: `shop_saved_recipients.py` có ca gõ SĐT người đã lưu B thì điền B |
| LD-4-AC3 | ✅ | `node scripts/test-saved-recipients.mjs` 92/92; `shop_saved_recipients.py` 55 đạt, 0 lỗi. Chỉ dùng dữ liệu giả |
| LD-5-AC1 | ✅ | **Staging**, 360 và 1280: `#f-remember-recipient` có `aria-describedby="f-remember-recipient-hint"` khi chưa có lỗi, phần tử gợi ý có trong DOM |
| LD-5-AC2 | ✅ | **Staging**. Ở 360: banner xuống 2 dòng, dấu `·` ẩn, không treo cuối dòng (ảnh `ld5-360-prefilled.png`). Ở 1280: dấu `·` nằm cùng dòng giữa chữ và link (ảnh `ld5-1280-prefilled.png`; bộ đo tự động báo "treo" vì nút có vùng bấm 44 px, đã soát ảnh và xác nhận không treo). Toast "Đã xoá thông tin đã lưu": ở 360, toast ở y = 552–600 còn nút "Đặt hàng" ở y = 718–766; ở 1280, toast ở góc trên phải. Không chồng nhau (ảnh `ld5-360-toast.png`, `ld5-1280-toast.png`) |

### Đặt hàng thử trên staging (dữ liệu giả, không trả tiền)

Đã đặt 4 đơn: mỗi khổ 360 và 1280 đặt 2 lần, lần 2 tự điền sẵn từ lần 1. Mã đơn `SO261220-69ABF0`, `SO261220-BEC0FC`,
`SO261220-F1CDFF`, `SO261220-75714F`; API trả 201. Lệnh chuyển sang cổng `pay-sandbox.sepay.vn` bị Playwright chặn và trả
trang giả, nên không quét mã, không trả tiền, không gọi IPN. Các đơn còn chờ trả, sẽ tự huỷ khi hết giữ chỗ 30 phút.
Tên người nhận dùng "Lê Thị Mẫu QA", SĐT `090000007x`, số nhà "1 Đường Thử", phường Phan Thiết, đều là dữ liệu giả.

## Luồng mua chính trên staging (360 + 1280)

Đi theo thứ tự trang chủ → danh mục "Cá" → trang món → "Thêm vào giỏ" → giỏ → form đặt hàng: đạt ở cả 360 và 1280 (10/10 ca).
Form hiện bước 2 "Nhận hàng" và có khối "Phương thức thanh toán" (Chuyển khoản, quét mã QR). Không cuộn ngang, không có lỗi JS.
Ảnh `flow-360-*.png`, `flow-1280-*.png`.

## Trang Quyền riêng tư (staging)

`/pages/?slug=quyen-rieng-tu` (bản 4, hiệu lực 20/12 22:01) mở được ở 360 và 1280. Mục lục có 7 mục. **Mục 5 "Lưu trên trình
duyệt của bạn"** có đủ các ý: giỏ hàng, từ tìm kiếm, mã tra đơn tạm, việc ghi nhớ đã đóng gợi ý cài app; phần "Nhớ thông tin
người nhận" (chỉ khi khách tick, tối đa 3 người, không gửi về Cá Về, xoá bằng nút "Xoá thông tin đã lưu"); và phần đặt hộ người
khác. Ảnh `privacy-360.png`, `privacy-1280.png`.

## Phân quyền

Đợt này không đổi backend hay quyền. LD-3 kiểm bằng vai Chủ (`qa_owner`) và Quản lý (`qa_manager`) ở local. Menu trái của Chủ
có 11 mục, của Quản lý có 8 mục, giống nhau khi bật và tắt AI, khớp `ACTIVE_NAV_KEYS` (`erp-console/shared/lib/nav.ts:570`).
Các vai khác có test `npm test` (`nav.test.ts`, `Shell.test.ts`).

## Rò giá vốn và dữ liệu khách (API công khai staging)

| Endpoint | Kết quả |
|---|---|
| `GET /api/shop/catalog/` | Khoá: `item_code, name, price, unit, min_qty, qty_step, stock_level, short_note, image, group, item_type`. Không có giá vốn, không có `sellable_qty`, chỉ có mức tồn dạng nhãn |
| `GET /api/shop/catalog/CA-HOI-NU/` | Như trên, thêm `description, origin, spec, storage`. Không có giá vốn hay số tồn |
| `GET /api/public/site-info/` | Chỉ có thông tin người bán (hotline của vựa) và chính sách. Không có dữ liệu khách |
| `GET /api/public/content/*` (pages, categories, entries, footer-links) | Không có khoá giá vốn hay dữ liệu khách |
| `GET /api/shop/orders/<mã>/` (không có mã tra đơn) | 404 với cả 4 đơn thử, không lộ đơn |
| `POST /api/shop/orders/lookup/` sai SĐT | 404 `ORDER_NOT_FOUND` |
| `POST /api/shop/orders/lookup/` đúng mã và SĐT | 200. Khoá: `order_code, status, delivery, lines, subtotal, total_amount…`. **Không** có tên, SĐT hay số nhà người nhận, không có giá vốn |

Trên trình duyệt (staging): console và URL suốt luồng LD-4 không chứa tên hay SĐT thử. Bấm "Xoá thông tin đã lưu" thì SĐT
không còn trong `localStorage`. `general_rules` (local, có quét API và HTML Shop) 205 đạt. `full_flow` (có quét dữ liệu cá
nhân) 137 đạt.

## Hồi quy (local, `backend/.venv` tạm dựng theo `requirements.txt`, Django 5.2.18)

| Bộ | Kết quả |
|---|---|
| `general_rules` | 205 đạt, 0 lỗi, 1 bỏ qua (axe-core không có trên máy) |
| `full_flow` | 137 đạt, 0 lỗi |
| `install_app` | 85 đạt, 0 lỗi, 1 bỏ qua (`set_offline` trên Service Worker, như các vòng trước) |
| `shop_saved_recipients.py` | 55 đạt, 0 lỗi |
| `test-install-prompt.mjs` / `test-saved-recipients.mjs` | 217/217 · 92/92 |
| `erp-console npm test` | 1412 đạt (123 file) |
| `check_naming` | OK, không có vi phạm mới |

Lệnh gộp `run_shop_e2e.py --suite general_rules --suite full_flow --suite install_app` bị dừng giữa bộ `install_app`. Lý do là
em đặt giới hạn thời gian cho tiến trình nền quá ngắn (10 phút), không phải do có ca lỗi; lúc đó `general_rules` và
`full_flow` đã xong và xanh. Em chạy lại riêng `--skip-build --suite install_app` trên cùng bản build, kết quả 85 đạt, 0 lỗi.
Không chạy test Django và adapter vì đợt này không đổi backend.

## Lỗi

Không có lỗi chặn.

## Ghi nhận (không chặn)

1. **`/shop/` trắng trang tới khi JS chạy** (giữ JS 1,5 giây thì `body` rỗng, không có header). Production (`b71f0da`) cũng
   vậy, nên đây là hành vi có từ trước, không phải lỗi của LD. Header vẽ lần đầu đã ở đúng chỗ nên LD-1-AC1 vẫn đạt. Nếu muốn
   khách thấy khung trang sớm hơn trên mạng chậm thì nên mở một việc riêng.
2. **Menu ERP trên staging khi đã đăng nhập: ⏸.** Em không có tài khoản staging và không đọc secret. Trang đăng nhập staging
   mở được ở 360 và 1280, không có lỗi JS. Menu gọn đã kiểm ở local bằng bản build tắt AI, cùng commit với staging.
3. "iPhone 13" chạy bằng Chromium với thông số iPhone, chưa kiểm trên Safari thật.
4. Build ERP lần đầu lỗi `next/font` (mạng tải font). Xoá `.next` rồi build lại thì xanh.
5. 4 đơn thử trên staging để giữ chỗ tự hết hạn (xem mục Đặt hàng thử).
6. Ảnh nằm ở thư mục tạm `/tmp/ldqa/shots/` (42 ảnh), không commit.

## Lệnh đã chạy

```
cd frontend && npm ci && node scripts/test-install-prompt.mjs && node scripts/test-saved-recipients.mjs   # 0 lỗ hổng · 217/217 · 92/92
cd erp-console && npm ci && npm test                                                                       # 1412 passed
python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow --suite install_app          # 205/0 · 137/0 · (dừng vì giới hạn thời gian)
python3 frontend/e2e/run_shop_e2e.py --skip-build --suite install_app                                     # 85/0/1
python3 frontend/e2e/shop_saved_recipients.py                                                              # 55/0
python3 scripts/check_naming.py                                                                            # OK
ERP build NEXT_PUBLIC_AI_FEATURES=1 + BE AI_ENABLED=1, rồi build tắt AI + BE AI_ENABLED=0               # 16/16 · 16/16
Script Playwright trên staging (thư mục nháp ngoài repo): LD-1/LD-2, luồng mua, form đặt hàng, quyền riêng tư; curl quét API
```
