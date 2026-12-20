# Ghi chú phát triển lô V1 — video hướng dẫn Shop S1 (bản lời thoại thay thế), S2, S3, S4, S5

```mermaid
flowchart TD
  A["Đọc màn thật Shop, e2e và dữ liệu giả seed"] --> B["Viết kịch bản S2, S3, S4, S5 và lời thoại S1 thay thế"]
  B --> C["Quay trên bộ máy chủ cổng 83 từ origin/main"]
  C --> D["Trích 16 khung hình xem bằng mắt và kiểm ffprobe"]
  D --> E{"Khung zoom, phụ đề, âm thanh đạt?"}
  E -- "cần chỉnh cuộn hoặc mục lục" --> B
  E -- "đạt" --> F["Commit theo pathspec và báo hoàn tất lô V1"]
```

## (a) Đã làm gì

- **Kịch bản Python (`scripts/guide_video/sessions/`):**
  - `scripts/guide_video/sessions/s2_checkout.py` (**S2 — Đặt hàng và thanh toán**, 25 bước): chọn món lẻ từng `0,5 kg`, xem giỏ hàng, giải thích giữ chỗ `30 phút` và giá đã gồm giao hàng tại Phan Thiết, áp mã giảm giá `CAVE10`, điền người nhận giả (`Lê Thị Mẫu`, `0900000001`), chọn địa chỉ danh mục mới tìm không dấu (`Lâm Đồng` → `Phường Phan Thiết`), tick nhớ người nhận trên máy (`RC-1`), đồng ý `Chính sách quyền riêng tư`, bấm `Đặt hàng` sang trang mã QR.
  - `scripts/guide_video/sessions/s3_lookup.py` (**S3 — Tra cứu đơn**, 19 bước): mở mục `Đơn hàng`, tra đơn `QA-SO-05` (`0900000005`) qua `POST` xem tiến độ 5 bước (ẩn người nhận trên trang công khai), rồi tra lại đơn giữ chỗ `QA-SO-01` (`0900000001`) bấm `Thanh toán` mở lại màn mã QR mà không tạo đơn trùng.
  - `scripts/guide_video/sessions/s4_install_app.py` (**S4 — Cài app Cá Về lên điện thoại**, 17 bước, gộp vào `V1` theo `main 020e2f8`): giả lập User-Agent iPhone Safari trên khung `390×844`, giới thiệu thanh gợi ý đầu trang nút `Cài đặt` (nút đóng `×` ẩn 7 ngày), mở `/install-app/`, đi qua 3 bước thẻ `iPhone (Safari)` (`Chia sẻ` → `Thêm vào MH chính` → `Thêm`), chuyển sang thẻ `Android (Chrome)` xem 3 bước (`menu ⋮` → `Cài đặt ứng dụng` → `Cài đặt`), rồi về trang chủ.
  - `scripts/guide_video/sessions/s5_policies_kitchen.py` (**S5 — Chính sách, Góc bếp, liên hệ**, 18 bước): chân trang pháp lý hộ kinh doanh, mở nhóm `Chính sách`, xem `Chính sách đổi trả và hoàn tiền` (nhảy mục lục, nhấn mạnh không bao giờ hỏi OTP/mật khẩu), chuyển sang `Chính sách giao hàng` và `Chính sách quyền riêng tư`, mở `Góc bếp` lọc `Món hấp`, đọc bài `Cá thu hấp gừng hành` và thêm `0,5 kg` cá thu từ thẻ món cuối bài, xem trang `Liên hệ` & thẻ `Zalo`.
- **Tài liệu lời thoại:**
  - `doc/features/2026-12-20-user-guide-videos/01-script-v1.md`: bảng tổng hợp bước × lời thoại của cả 5 phần (`S1` bản lời thoại đề xuất thay thế — không tạo/đè `s1_browse.py` của `V0` — cùng `S2`, `S3`, `S4`, `S5`), mọi câu thoại ≤ 20 từ, xưng `mình / bạn`.

### Danh sách MP4 đã xuất lại bằng giọng Google Dịch 1.15x và kiểm tra (`--ports 83`)

- Xác nhận dòng log TTS trên cả 4 phiên: `[tts] Bộ đọc đang dùng: google, tốc độ 1.15x` (`origin/main` `0b684c2`).

| Mã | Tệp MP4 | Độ phân giải | Thời lượng mới | Dung lượng mới | Khung hình đã trích & kiểm bằng mắt (`~/Movies/CaVe-HDSD/.frames-v1/`) |
|---|---|---|---:|---:|---|
| **S2** | `/Users/dangthiduyen/Movies/CaVe-HDSD/S2-checkout.mp4` | `1080×1920` (30fps, H.264 + AAC) | `119,20s` (`1:59`) | `18,00 MB` | `S2-checkout-01-open.png`, `S2-checkout-02-zoom.png`, `S2-checkout-03-sub.png`, `S2-checkout-04-end.png` |
| **S3** | `/Users/dangthiduyen/Movies/CaVe-HDSD/S3-lookup.mp4` | `1080×1920` (30fps, H.264 + AAC) | `72,67s` (`1:13`) | `10,16 MB` | `S3-lookup-01-open.png`, `S3-lookup-02-zoom.png`, `S3-lookup-03-sub.png`, `S3-lookup-04-end.png` |
| **S4** | `/Users/dangthiduyen/Movies/CaVe-HDSD/S4-install_app.mp4` | `1080×1920` (30fps, H.264 + AAC) | `77,89s` (`1:18`) | `12,70 MB` | `S4-install_app-01-open.png`, `S4-install_app-02-zoom-ios.png`, `S4-install_app-03-sub-android.png`, `S4-install_app-04-end.png` |
| **S5** | `/Users/dangthiduyen/Movies/CaVe-HDSD/S5-policies_kitchen.mp4` | `1080×1920` (30fps, H.264 + AAC) | `88,10s` (`1:28`) | `16,43 MB` | `S5-policies_kitchen-01-open.png`, `S5-policies_kitchen-02-zoom.png`, `S5-policies_kitchen-03-sub.png`, `S5-policies_kitchen-04-end.png` |

- Trang mục lục cập nhật: `/Users/dangthiduyen/Movies/CaVe-HDSD/index.html`.

## (b) Giả định & tinh chỉnh sau khi soi khung hình thật

1. **Chống thanh dính đáy che thẻ phương thức thanh toán ở S2:** Trên khung điện thoại `390×844`, thanh tóm tắt `[data-cart-summary]` cao ~210 px khi có dòng giảm giá `CAVE10`. Lượt quay đầu thấy `label[for='f-pay-qr']` nằm ở vùng `y ≈ 600..700` (nhỏ hơn ngưỡng cuộn `844 - 84 = 760` của `recorder.py`), bị thanh dính đáy che nửa dưới. Đã thêm bước cuộn xuống cuối trang ngay trước `highlight(css="label[for='f-pay-qr']")` và chuyển điểm highlight ở giỏ lên dòng `"Mua tối thiểu 0,5 kg mỗi món."` (tránh nút nổi Zalo góc phải); quay lại và soi `S2-checkout-02-zoom.png`, `S2-checkout-03-sub.png` đã hoàn toàn không chồng lấp.
2. **Giả lập User-Agent iPhone Safari cho S4 không sửa lõi công cụ:** `recorder.py` bật `is_mobile=True, has_touch=True` nhưng giữ UA mặc định của HeadlessChrome macOS (`maxTouchPoints = 1`), khiến `detectPlatform()` trả `"desktop"` và ẩn thanh `install-prompt`. Đã gắn `s.page.context.add_init_script(...)` đặt `navigator.userAgent` thành iPhone Safari 17.4 ngay đầu `steps(s)` (chỉ khi `getattr(s, "config", None) is not None` để không ngắt bộ thu lời thoại tĩnh `StepCollector`).
3. **Nhãn mục lục chính sách ở S5:** `headingAnchors` trong `frontend/features/content/headings.ts` cắt tiền tố số thứ tự đầu dòng (`"4. "`, `"5. "`) khỏi nhãn link trong `<ol>` của `PolicyNav`; đã cập nhật bộ chọn ở `s5_policies_kitchen.py` sang `"Xử lý tiền đã chuyển khi đơn huỷ"` và `"Lưu trên trình duyệt của bạn"`.
4. **Dữ liệu an toàn (Bất biến 1 & 9):** Chỉ dùng dữ liệu giả của seed (`Lê Thị Mẫu`, `0900000001`, `0900000005`, `0900000000`, `1 Đường Thử, Phường Mẫu`, `QA-SO-01`, `QA-SO-05`, `CAVE10`); lời thoại không đọc bất kỳ số điện thoại hay tên cá nhân nào thành tiếng; không có giá vốn.

## (c) API ngoài và module trong repo đã dùng (`file:line`)

- `scripts/guide_video/dsl.py:37` — `Session(code, title, audience, app, device, login, internal)`
- `scripts/guide_video/recorder.py:245` — `LiveStepRunner` (`goto` `:487`, `click` `:515`, `type` `:565`, `check` `:717`, `scroll` `:753`, `wait_for` `:826`, `highlight` `:877`, `page` `:256`)
- `scripts/guide_video/render.py:49` — CLI `render.py --session ... --ports 83`
- `scripts/guide_video/stack.py:55` — dữ liệu seed video (`CAVE10` `:100`, `booked_expires_at` 12 phút `:117`, `SELLER_ZALO="0900000000"` `:409`)
- `playwright.sync_api.BrowserContext.add_init_script` (gọi qua `s.page.context.add_init_script` ở `scripts/guide_video/recorder.py:983` và `scripts/guide_video/sessions/s4_install_app.py:24`)
- `playwright.sync_api.Page.evaluate` (gọi qua `s.page.evaluate` ở `scripts/guide_video/recorder.py:815` và `scripts/guide_video/sessions/s2_checkout.py:129`)
- Đối chiếu giao diện Shop:
  - `frontend/features/cart/components/CartScreen.tsx:208,338,359` (mã giảm giá điện thoại, dòng mức tối thiểu, nút tiếp tục)
  - `frontend/features/checkout/components/CheckoutScreen.tsx:815,832,881,908,940` (`#f-name`, `#f-phone`, `label[for='f-remember-recipient']`, `#f-consent`, nút `Đặt hàng`)
  - `frontend/features/checkout/components/AddressField.tsx:99,127,163` (`#f-addr-province`, `#f-addr-ward`, `#f-addr`)
  - `frontend/features/checkout/components/PaymentChoice.tsx:12` (`label[for='f-pay-qr']`)
  - `frontend/features/checkout/components/LookupForm.tsx:82,95,106` (`#lookup-code`, `#lookup-phone`, nút `Tra cứu`)
  - `frontend/features/checkout/components/OrderView.tsx:89,99,127` (`Sao chép mã đơn`, `#order-status-title`, `#order-lines-title`)
  - `frontend/features/install-prompt/InstallPrompt.tsx:179,202,212` (`[data-testid='install-prompt']`, nút `Cài đặt`, `Đóng gợi ý cài app` — tại `origin/main` `020e2f8`)
  - `frontend/features/install-prompt/InstallAppScreen.tsx:438,518,528,542` (`[data-testid='install-app-screen']`, 2 thẻ `iPhone (Safari)` và `Android (Chrome)` — tại `origin/main` `020e2f8`)
  - `frontend/components/ShopFooter.tsx:121,274,275` (`summary` thu gọn nhóm `Chính sách` và `Về Cá Về` trên điện thoại)
  - `frontend/features/content/headings.ts:41` (`headingAnchors` bỏ số thứ tự đầu dòng của mục lục)
  - `frontend/features/site/components/PolicyNav.tsx:104` (`nav` `Các chính sách` cuối bài trên điện thoại)
  - `frontend/features/content/components/ContactView.tsx:89` (thẻ liên hệ `Zalo` `a[href*='zalo.me']`)

## (d) Output cổng kiểm chứng

### 1. `python3 -B -m py_compile scripts/guide_video/sessions/s2_checkout.py scripts/guide_video/sessions/s3_lookup.py scripts/guide_video/sessions/s4_install_app.py scripts/guide_video/sessions/s5_policies_kitchen.py`
```text
(exit code 0, không lỗi cú pháp)
```

### 2. `python3 scripts/check_naming.py`
```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
```

### 3. `ffprobe` 4 tệp MP4 xuất lại bằng giọng Google Dịch (`google, tốc độ 1.15x`)
```text
=== /Users/dangthiduyen/Movies/CaVe-HDSD/S2-checkout.mp4 ===
stream|index=0|codec_name=h264|codec_type=video|width=1080|height=1920|r_frame_rate=30/1
stream|index=1|codec_name=aac|codec_type=audio|sample_rate=44100|channels=1|r_frame_rate=0/0
format|filename=/Users/dangthiduyen/Movies/CaVe-HDSD/S2-checkout.mp4|duration=119.200000|size=17998582
=== /Users/dangthiduyen/Movies/CaVe-HDSD/S3-lookup.mp4 ===
stream|index=0|codec_name=h264|codec_type=video|width=1080|height=1920|r_frame_rate=30/1
stream|index=1|codec_name=aac|codec_type=audio|sample_rate=44100|channels=1|r_frame_rate=0/0
format|filename=/Users/dangthiduyen/Movies/CaVe-HDSD/S3-lookup.mp4|duration=72.666667|size=10155274
=== /Users/dangthiduyen/Movies/CaVe-HDSD/S4-install_app.mp4 ===
stream|index=0|codec_name=h264|codec_type=video|width=1080|height=1920|r_frame_rate=30/1
stream|index=1|codec_name=aac|codec_type=audio|sample_rate=44100|channels=1|r_frame_rate=0/0
format|filename=/Users/dangthiduyen/Movies/CaVe-HDSD/S4-install_app.mp4|duration=77.885011|size=12698626
=== /Users/dangthiduyen/Movies/CaVe-HDSD/S5-policies_kitchen.mp4 ===
stream|index=0|codec_name=h264|codec_type=video|width=1080|height=1920|r_frame_rate=30/1
stream|index=1|codec_name=aac|codec_type=audio|sample_rate=44100|channels=1|r_frame_rate=0/0
format|filename=/Users/dangthiduyen/Movies/CaVe-HDSD/S5-policies_kitchen.mp4|duration=88.100000|size=16429640
```

## (e) Còn lại gì & câu hỏi

- Toàn bộ kịch bản và 4 tệp MP4 của lô `V1` (`S2`, `S3`, `S4`, `S5`, kèm lời thoại `S1` thay thế trong `01-script-v1.md`) đã được xuất lại bằng giọng Google Dịch (`google, tốc độ 1.15x`), kiểm tra lại khung hình zoom và phụ đề khớp lời, không bị chồng lấp. Không còn câu hỏi chặn.
