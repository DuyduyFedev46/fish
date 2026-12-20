# QA tổng — LD-6 nút "Cài đặt" + LD-7 hai thẻ hướng dẫn cài app · trên staging · 21/12/2026

```mermaid
flowchart TD
  A["Mở Shop staging bản main mới nhất"] --> B["Thanh cài app: nút Cài đặt một dòng, đầu trang không nhảy"]
  B --> C["Bấm Cài đặt: sang màn hướng dẫn hoặc mở hộp cài của Android"]
  C --> D["Màn hướng dẫn: 2 thẻ iPhone và Android, mở sẵn đúng máy"]
  D --> E["Bấm thẻ và phím mũi tên đổi tại chỗ"]
  E --> F["Zalo, Facebook: lời nhắc mở trình duyệt nằm trên 2 thẻ"]
  F --> G["Hồi quy: chọn món, giỏ, điền thông tin giả, tới chọn thanh toán (không đặt)"]
  G --> H{"Mọi ca đạt?"}
  H -- "đạt" --> I["APPROVED: điều phối lên production"]
  H -- "chưa đạt" --> J["REJECTED: giao lại dev"]
```

> Vai: `qa-tester` (QA tổng, `claude-opus-5-5`) · Story: LD-6 (AC1–AC2), LD-7 (AC1–AC3) trong `02-stories.md` · Ghi chú dev: `03-dev-notes-shop-top.md`
> Môi trường: Shop staging https://cangca-loc-staging.web.app (build main `020e2f8`; gói `/_next/static/chunks/163-081fabec8a7485b9.js` của `/install-app/` có chuỗi "Android (Chrome)").
> Công cụ: Playwright Python + Chromium 1200 (headless), script tạm `/tmp/ld67qa/qa_ld67.py` và `/tmp/ld67qa/buy*.py`, ảnh ở `/tmp/ld67qa/shots/`.
> Không đặt đơn, không trả tiền, không gọi IPN; dữ liệu nhập form 100% giả ("Khách Thử QA", 0900000000, "12 Đường Giả, hẻm 3").

## Kết luận: **APPROVED** — 173/173 ca LD-6/LD-7 đạt trên 10 cấu hình thiết bị + 2 ca chế độ app; hồi quy mua tới chọn thanh toán đạt, 0 lỗi console

## Tổng: 180 ca · ✅ 180 · ❌ 0 · ⏸ 0
(173 ca tự động LD-6/LD-7 + 7 bước hồi quy mua hàng.)

## Theo AC

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| LD-6-AC1 nhãn "Cài đặt", một dòng, một hàng | ✅ | Mọi điện thoại (320/360/390/412, iOS, Android, Zalo, Facebook): `btnText="Cài đặt"`, chữ 1 dòng, `white-space: nowrap`, logo + câu + nút + X cùng hàng. Ảnh `ios-320-home-bar.png`, `ios-320-bar-zoom.png` |
| LD-6-AC1 không cuộn ngang | ✅ | `scrollWidth == clientWidth` ở 320/360/390/412/1280 |
| LD-6-AC1 chiều cao thanh = chỗ chừa (LD-1) | ✅ | Giữ 10 gói JS 1,5 giây: `data-install-prompt="reserve"`, khe 53 px trước JS = thanh 53 px sau JS; đầu header 53 → 53 → 53 px (lệch 0) trên cả 9 cấu hình điện thoại |
| LD-6-AC1 cả 2 biến thể bấm đi đúng nơi | ✅ | `guide_link`: sang `/install-app/` (9/9 cấu hình). `native_install` (Android có sự kiện cài giả): bấm gọi `prompt()` đúng 1 lần, khách huỷ thì thanh còn, vẫn ở `/` (Pixel 7, Android 320, Android 360) |
| LD-6-AC1 vùng bấm | ✅ | Nút "Cài đặt" 73,5–77,5 × 44 px, nút X 44 × 44 px |
| LD-6-AC1 máy tính 1280 | ✅ | Không có thanh, không có `data-install-prompt`, header ở top 0 |
| LD-6-AC2 câu hướng dẫn nhắc nút "Cài đặt" | ✅ | Thẻ Android: "…bấm nút “Cài đặt” ngay trên thanh đầu trang Shop", không còn “Cài” (Pixel 7, Android 320/360, Zalo 320/360) |
| LD-7-AC1 có 2 thẻ đúng tên | ✅ | `["iPhone (Safari)", "Android (Chrome)"]` trên cả 10 cấu hình |
| LD-7-AC1 mở sẵn đúng máy | ✅ | iPhone 13/iOS 320/360/Facebook iOS/máy tính → iPhone; Pixel 7/Android 320/360/Zalo Android → Android |
| LD-7-AC1 đổi tại chỗ | ✅ | Gắn `window.__qaMarker` trước khi bấm, sau bấm vẫn còn (không tải lại), URL giữ `/install-app/`, chỉ 1 panel hiện |
| LD-7-AC1 bàn phím + aria | ✅ | `role=tablist` có `aria-label`, `tab` có `aria-selected`, `aria-controls` trỏ đúng `tabpanel` có `aria-labelledby` ngược lại, roving `tabIndex` 0/−1; chuỗi phím →, ←, End, Home, ← đổi thẻ đúng và tiêu điểm theo thẻ đang chọn |
| LD-7-AC1 thẻ một dòng ≥ 44 px | ✅ | 2 thẻ cao 44 px, chữ 1 dòng kể cả 320 px |
| LD-7-AC2 thẻ iPhone | ✅ | 3 bước "Bấm nút Chia sẻ" → "Chọn “Thêm vào MH chính”" → "Bấm “Thêm” ở góc trên phải", 3 hình SVG, dòng "Dùng Chrome trên iPhone: … nút Chia sẻ …". Ảnh `iphone13-install-default.png` |
| LD-7-AC2 thẻ Android | ✅ | 3 bước "menu ⋮" → "“Cài đặt ứng dụng” hoặc “Thêm vào màn hình chính”" → "Bấm “Cài đặt”", 3 hình SVG. Ảnh `pixel7-install-default.png` |
| LD-7-AC2 nút một chạm Android | ✅ | Trước sự kiện: không có nút; bắn `beforeinstallprompt` giả → nút "Cài đặt" là phần tử đầu tiên của thẻ Android, nằm trên các bước (top 303 < 400 px), bấm gọi `prompt()` 1 lần (Pixel 7, Android 320/360). Máy tính 1280 bắn sự kiện giả: không hiện nút |
| LD-7-AC3 Zalo/Facebook | ✅ | Hộp "Bấm ••• (hoặc ⋮) … Mở bằng trình duyệt … Safari (iPhone) hoặc Chrome (Android)" có đáy 413,75 px ≤ đầu thẻ 429,75 px (Zalo 360, Facebook iOS 360); Zalo 320: 433,3 ≤ 449,3 px |
| LD-7-AC3 đã ở trong app | ✅ | Giả lập `display-mode: standalone`: "Bạn đang dùng app Cá Về rồi", 0 `tablist`; trang chủ không có thanh cài |
| LD-7-AC3 320/360/1280 không cuộn ngang, 0 lỗi console | ✅ | Cả 10 cấu hình: `scrollWidth == clientWidth`, 0 lỗi console/pageerror ở `/` và `/install-app/` |

## Bảng theo thiết bị (staging thật)

| Cấu hình | Viewport | UA | Ca đạt/tổng |
|---|---|---|---|
| iPhone 13 | 390 × 664 | Safari iOS 18.1 | 16/16 |
| Pixel 7 | 412 × 839 | Chrome 131 Android 14 | 19/19 |
| iOS 320 | 320 × 640 | Safari iOS 18.1 | 16/16 |
| Android 320 | 320 × 640 | Chrome Android | 19/19 |
| iOS 360 | 360 × 780 | Safari iOS 18.1 | 16/16 |
| Android 360 | 360 × 780 | Chrome Android | 19/19 |
| Máy tính | 1280 × 800 | Chrome macOS | 13/13 |
| Zalo Android 360 | 360 × 780 | Chrome Android + `Zalo/24.05.01` | 18/18 |
| Zalo Android 320 | 320 × 640 | như trên | 18/18 |
| Facebook iOS 360 | 360 × 780 | `[FBAN/FBIOS;FBAV/460…]` | 17/17 |
| iOS 360 chế độ app | 360 × 780 | Safari + standalone giả | 2/2 |
| **Tổng** | | | **173/173** |

## Đối chiếu nội dung với tài liệu chính thức

| Nội dung trên màn | Nguồn | Kết quả |
|---|---|---|
| Safari iPhone: Chia sẻ → "Thêm vào MH chính" → "Thêm" | Apple Support "Bookmark a website in Safari on iPhone" — https://support.apple.com/guide/iphone/bookmark-a-website-iph42ab2f3a7/ios (mở trang, nút Chia sẻ, Add to Home Screen; nếu không thấy thì Edit Actions). "Thêm vào MH chính" là nhãn tiếng Việt của iOS | ✅ đúng iOS 17–18 |
| Chrome trên iPhone: nút Chia sẻ ở thanh địa chỉ → Thêm vào MH chính | Chrome iOS dùng bảng Chia sẻ của hệ điều hành (iOS 16.4 trở lên) | ✅ |
| Chrome Android: ⋮ → "Cài đặt ứng dụng"/"Thêm vào màn hình chính" → "Cài đặt" | Google Chrome Help "Use web apps – Android" — https://support.google.com/chrome/answer/9658361 (More → Add to home screen → Install); web.dev "Installation" — https://web.dev/learn/pwa/installation; Chrome DevTools gọi mục này "Install app (or Add to home screen)" | ✅ ghi cả 2 nhãn là hợp lý vì nhãn đổi theo bản Chrome |

## Ngoại lệ & biên
- Ngoài đường thuận LD-6: Android có sự kiện cài, khách **huỷ** hộp cài → thanh vẫn còn, nhãn vẫn "Cài đặt" một dòng, không chuyển trang ✅.
- Ngoài đường thuận LD-7: máy tính có sự kiện cài giả → không hiện nút một chạm ✅; chế độ app → giữ màn cũ ✅; 320 px trong Zalo (hộp nhắc dài nhất) → không cuộn ngang ✅.
- Sau khi khách huỷ hộp cài trên `/install-app/`, nút một chạm biến mất (Chrome chỉ cho gọi `prompt()` một lần mỗi sự kiện) — đúng hành vi, các bước ⋮ vẫn còn.

## Phân quyền · Rò giá vốn · Rò dữ liệu cá nhân
- Thay đổi chỉ ở giao diện Shop công khai, không đụng API, không đụng ERP. Không có ca phân quyền mới.
- Màn `/install-app/` và thanh cài không đọc/ghi dữ liệu khách. Form thanh toán chỉ nhập dữ liệu giả, không bấm "Đặt hàng"; 0 yêu cầu POST/PUT gửi đi trong cả luồng hồi quy.

## Hồi quy nhanh luồng mua (iPhone Safari 360, staging)
| Bước | Kết quả |
|---|---|
| `/` → "Xem hàng đang có" → `/shop/` có 6 món | ✅ `buy-1-shop.png` |
| Trang món Cá thu: chọn 1 kg, "Thêm vào giỏ"; thanh cài vẫn hiện ở trang món | ✅ `buy-2-item.png` |
| Giỏ hàng: 1 món 165.000đ, **không** có thanh cài (nơi cấm) | ✅ `buy-3-cart.png` |
| "Tiếp tục: nhập thông tin nhận hàng" → `/shop/checkout/`, không có thanh cài | ✅ `buy-4-checkout.png` |
| Ngoài đường thuận: bấm "Đặt hàng" khi để trống → "Còn 5 chỗ cần sửa", 5 ô `aria-invalid`, 0 yêu cầu gửi đi | ✅ `buy-5-empty-submit.png` |
| Điền giả, chọn Tỉnh Lâm Đồng → Phường Phan Thiết, địa chỉ giả | ✅ `buy-5b-province.png` |
| Phương thức "Chuyển khoản ngân hàng (quét mã QR)" đã chọn, nút "Đặt hàng" bấm được, 0 lỗi ô, không cuộn ngang, 0 lỗi console; **dừng, không đặt** | ✅ `buy-6-payment.png` |

## Lỗi
Không có lỗi chặn.

Ghi nhận (Low, không chặn, đề xuất việc sau):
- **N1 — iOS 26 đổi chỗ nút Chia sẻ.** Safari iOS 26 (bố cục thu gọn mặc định) phải bấm "⋯" trước rồi mới tới "Chia sẻ"; Apple Support bản mới cũng ghi "More/Page Menu". Bước 1 hiện ghi "Ở thanh dưới hoặc góc trên của Safari", vẫn đúng iOS 17–18 theo AC. Đề xuất PO cân nhắc thêm "(iOS 26: bấm ⋯ trước)" ở đợt sau.
- **N2 — Nút Zalo nổi đè chữ bước 3** trong ảnh chụp toàn trang 320 px (`android-320-install-android-native.png`). Nút này cố định ở góc, khách cuộn là thấy chữ; có từ trước LD-7, không phải lỗi mới.
- Chân trang staging còn chữ giữ chỗ "[Mã số thuế]", "[Địa chỉ vựa]" — là dữ liệu người bán của Lộc (G2, ngoài phạm vi).

## Lệnh đã chạy (tóm tắt output)
```
$ python3 -I /tmp/ld67qa/qa_ld67.py          # 10 cấu hình + chế độ app, staging thật
TOTAL 173 pass 173 fail 0
iphone13 [16, 0] · pixel7 [19, 0] · ios-320 [16, 0] · android-320 [19, 0] · ios-360 [16, 0]
android-360 [19, 0] · desktop-1280 [13, 0] · zalo-android-360 [18, 0] · zalo-android-320 [18, 0]
fb-ios-360 [17, 0] · ios-360-standalone [2, 0]

$ python3 -I /tmp/ld67qa/buy5.py             # bấm Đặt hàng khi trống
EMPTY SUBMIT alerts ['Còn 5 chỗ cần sửa…', 'f-name', 'f-phone', …] posts [] url …/shop/checkout/

$ python3 -I /tmp/ld67qa/buy6.py             # điền giả tới chọn thanh toán
wards has Phan Thiết: ['Phường Phan Thiết', 'Phường Phú Thủy'] 124
pay checked True btn enabled True inline alerts 0
sw [360, 360] errs [] posts []
```
Lưu ý đo: lần chạy đầu 2 ca "một dòng" báo đỏ do script đếm cả khung `<span>` lẫn dòng chữ (2 hình chữ nhật cùng một dòng); đo lại theo nút văn bản thì 1 dòng, ảnh `ios-320-bar-zoom.png` xác nhận. Không phải lỗi sản phẩm.
