# Ghi chú phát triển lô V2 — video hướng dẫn ERP nội bộ E1, E2, E3, E4, E5, E6

```mermaid
flowchart TD
  A["Đọc màn thật vận hành, e2e và dữ liệu giả seed"] --> B["Viết sáu kịch bản E1 đến E6 khớp menu gọn"]
  B --> C["Quay trên bộ máy chủ cổng 84 bằng giọng Google"]
  C --> D["Trích 24 khung hình soát bằng mắt và kiểm ffprobe"]
  D --> E{"Khung zoom, phụ đề, bảo mật giá vốn đạt?"}
  E -- "cần chỉnh bộ chọn hoặc góc zoom" --> B
  E -- "đạt" --> F["Commit theo pathspec và báo hoàn tất lô V2"]
  F --> G{"Duy duyệt bộ video nội bộ?"}
  G -- "cần chỉnh" --> B
  G -- "đạt" --> H["Đưa vào kho hướng dẫn vận hành Cá Về"]
```

## (a) Đã làm gì

- **Kịch bản Python (`scripts/guide_video/sessions/`):**
  - `scripts/guide_video/sessions/e1_login_overview.py` (**E1 — Đăng nhập và Tổng quan**, 24 lệnh / 21 bước có lời, đăng nhập `ql1`, `internal=True`): mở `/overview/` theo vai trò Quản lý, giới thiệu menu trái tự lọc theo quyền (`ACTIVE_NAV_KEYS`, `BR-PQ`), thu gọn/mở rộng thanh bên, ô tìm màn hình nhanh tại máy (không lưu lịch sử từ khoá), dải chỉ số đầu trang, khối `Cần chú ý`, `Đơn hàng gần đây` (che tên khách, đếm ngược giữ chỗ), tồn theo lô xếp theo hạn dùng sớm nhất (`FEFO`), mở `Tài khoản của tôi` xem `Phạm vi dữ liệu`, biểu mẫu `Đổi mật khẩu` (mỗi tài khoản 1 phiên duy nhất) và `Đăng xuất` về màn `Đăng nhập vận hành`.
  - `scripts/guide_video/sessions/e2_receive_batches.py` (**E2 — Nhập lô tại cảng (Mua hàng)**, 24 lệnh / 19 bước có lời, đăng nhập `chu_vua`, `internal=True`): xem danh sách `Nhà cung cấp`, mở thử hộp `Thêm nhà cung cấp` (nhắc không xoá chứng từ/đối tác cũ), chuyển sang `Mua hàng` xem 3 thẻ vòng đời mua hàng, bấm `Nhập lô tại cảng` lập phiếu mới cho `CA-THU` (`25 kg`, chỉnh ngắn hạn dùng `10` ngày, `zoom=False` tại ô giá mua và không đọc thành lời con số giá vốn theo bất biến 1), `Lưu nháp` (không lưu giá mua trên trình duyệt), `Ghi nhận phiếu nhập` sinh lô `Nháp` và mở `Xem phiếu` kiểm tra thanh vòng đời phiếu nhập (`BR-MH`, `BR-GV`).
  - `scripts/guide_video/sessions/e3_inventory_stocktake_returns.py` (**E3 — Kho & lô, kiểm kê, hàng hoàn**, 28 lệnh / 22 bước có lời, đăng nhập `chu_vua`, `internal=True`): xem `Kho & lô` tách theo từng lô và nguyên tắc `FEFO`, mở lô nháp `QA-LO-04` thực hiện `Mở bán lô` lên Shop, sang màn `Kiểm kê` chọn `Kho chính` nhắc luật chênh dương bắt buộc ghi lý do rồi duyệt phiếu `KK-2` điều chỉnh chênh lệch ròng `-1 kg`, cuối cùng sang màn `Hàng hoàn` mở phiếu `RT-1` xem thời gian rời kho lạnh và duyệt `Tái nhập vào lô` (`BR-LO`, `BR-KK`, `BR-HV`).
  - `scripts/guide_video/sessions/e4_catalog_prices.py` (**E4 — Danh mục & giá**, 26 lệnh / 21 bước có lời, đăng nhập `chu_vua`, `internal=True`): lọc mặt hàng, mở chi tiết `Cá thu` xem khối `Chữ hiển thị trên Shop`, mở hộp `Tải ảnh` (nhắc tránh chụp dính hoá đơn/đầu mối và gắn nhãn ảnh minh hoạ), thực hiện `Đặt giá mới` (`175.000đ`, mặc định áp dụng từ ngày mai để giữ giá đơn cũ) và `Lưu giá mới`, điểm qua các thẻ `Nhóm hàng`, `Bảng giá` (lưu lịch sử giá, không ghi đè), `Ưu đãi` (`Tạo ưu đãi` cho đơn đặt mới), rồi quay về `Tải file Excel` và `Nhập từ Excel` xem hướng dẫn đối chiếu trước khi áp dụng (`BR-DM`).
  - `scripts/guide_video/sessions/e5_vouchers.py` (**E5 — Mã giảm giá**, 24 lệnh / 20 bước có lời, đăng nhập `chu_vua`, `internal=True`): tiền khởi tạo 1 đơn mẫu áp mã `CAVE10` bằng `create_demo_order`, mở `/vouchers/` bấm `Tạo mã` lập mã mới `BIEN15` (`15%`, trần tối đa `40.000đ`, đơn tối thiểu `150.000đ`, `20` lượt dùng, giờ hiệu lực múi giờ Việt Nam, điều kiện hiển thị chặn ghi số điện thoại), xem hộp `Lượt dùng mã CAVE10` (chỉ có mã đơn, số giảm, giờ dùng — không lộ thông tin cá nhân khách theo bất biến 9), sau đó thực hiện `Tắt mã BIEN15` với lý do `Hết ngân sách` (`BR-DM-17..24`).
  - `scripts/guide_video/sessions/e6_orders_payments.py` (**E6 — Đơn & tiền**, 25 lệnh / 19 bước có lời, đăng nhập `chu_vua`, `internal=True`): lọc đơn trên `/orders/`, tìm và mở đơn giữ chỗ `QA-SO-01` giải thích đồng hồ giữ chỗ `15 phút` tự nhả tồn và bảng `Hàng & phân bổ lô` chốt `FEFO` ngay lúc đặt (`zoom=False` để không phóng cận cảnh cột giá vốn), sang `/orders/payments/` mở giao dịch `QA-TXN-90-UNMATCHED` giới thiệu nút `Gắn vào đơn` và lập phiếu hoàn, rồi quay lại tìm đơn đã thanh toán `QA-SO-04` thực hiện `Huỷ đơn` 2 bước với lý do `Khách đổi ý` (cấm ghi SĐT/tài khoản trong ghi chú) tới khi hiện thanh nhắc `Lập phiếu hoàn tiền` (`BR-BH`, `BR-TT`, `BR-HT`).
- **Tài liệu kịch bản & lời thoại:**
  - `doc/features/2026-12-20-user-guide-videos/01-script-v2.md`: đồng bộ đầy đủ bảng bước × bộ chọn × cờ zoom × lời thoại của cả 6 phần `E1`–`E6` (mọi câu thoại ≤ 20 từ, xưng `anh chị`, khớp menu gọn `ACTIVE_NAV_KEYS`).

### Danh sách MP4 đã xuất lại bằng giọng Google Dịch 1.15x và kiểm tra (`--ports 84`)

- Xác nhận dòng log TTS trên cả 6 phiên: `[tts] Bộ đọc đang dùng: google, tốc độ 1.15x` (`origin/main` `0b684c2`).
- Thư mục khung hình kiểm tra trực quan (`24` ảnh PNG, không commit vào git): `/Users/dangthiduyen/Movies/CaVe-HDSD/frames-v2/`.

| Mã | Tệp MP4 | Độ phân giải | Thời lượng mới | Dung lượng | Khung hình đã trích & kiểm bằng mắt (`/Users/dangthiduyen/Movies/CaVe-HDSD/frames-v2/`) |
|---|---|---|---:|---:|---|
| **E1** | `/Users/dangthiduyen/Movies/CaVe-HDSD/E1-login_overview.mp4` | `1920×1080` (30fps, H.264 + AAC) | `107,69s` (`1:48`) | `11,06 MB` | `E1-01-intro.png`, `E1-02-zoom.png`, `E1-03-subtitle.png`, `E1-04-outro.png` |
| **E2** | `/Users/dangthiduyen/Movies/CaVe-HDSD/E2-receive_batches.mp4` | `1920×1080` (30fps, H.264 + AAC) | `102,70s` (`1:43`) | `8,20 MB` | `E2-01-intro.png`, `E2-02-zoom.png`, `E2-03-subtitle.png`, `E2-04-outro.png` |
| **E3** | `/Users/dangthiduyen/Movies/CaVe-HDSD/E3-inventory_stocktake_returns.mp4` | `1920×1080` (30fps, H.264 + AAC) | `110,73s` (`1:51`) | `9,55 MB` | `E3-01-intro.png`, `E3-02-zoom.png`, `E3-03-subtitle.png`, `E3-04-outro.png` |
| **E4** | `/Users/dangthiduyen/Movies/CaVe-HDSD/E4-catalog_prices.mp4` | `1920×1080` (30fps, H.264 + AAC) | `108,60s` (`1:49`) | `11,50 MB` | `E4-01-intro.png`, `E4-02-zoom.png`, `E4-03-subtitle.png`, `E4-04-outro.png` |
| **E5** | `/Users/dangthiduyen/Movies/CaVe-HDSD/E5-vouchers.mp4` | `1920×1080` (30fps, H.264 + AAC) | `110,37s` (`1:50`) | `9,74 MB` | `E5-01-intro.png`, `E5-02-zoom.png`, `E5-03-subtitle.png`, `E5-04-outro.png` |
| **E6** | `/Users/dangthiduyen/Movies/CaVe-HDSD/E6-orders_payments.mp4` | `1920×1080` (30fps, H.264 + AAC) | `103,63s` (`1:44`) | `10,53 MB` | `E6-01-intro.png`, `E6-02-zoom.png`, `E6-03-subtitle.png`, `E6-04-outro.png` |

- Trang mục lục cập nhật tự động: `/Users/dangthiduyen/Movies/CaVe-HDSD/index.html`.

## (b) Giả định & tinh chỉnh sau khi soi khung hình thật

1. **Không đặt `zoom=True` trên thao tác bấm chuyển trang hoặc mở hộp thoại nổi:** `StepRunner.click` đo toạ độ phần tử trước khi bấm; nếu bật `zoom=True` trên nút mở modal hoặc chuyển URL, khung `zoompan` sẽ phóng vào góc nút cũ thay vì hộp thoại ở giữa màn hình. Toàn bộ bước mở modal/chuyển trang trong `E1`–`E6` được tách thành `click(..., zoom=False)` rồi `highlight(css="[role='dialog']", ..., zoom=True)` hoặc `type(..., zoom=True)` ngay trên ô nhập bên trong hộp thoại.
2. **Bảo vệ tuyệt đối giá vốn (bất biến 1) và menu gọn (`ACTIVE_NAV_KEYS`):** Mọi video đặt `internal=True` (hiện nhãn `NỘI BỘ — TÀI LIỆU VẬN HÀNH`), không đọc bất kỳ con số giá vốn nào trong lời thoại, và tắt `zoom=False` ở cả ô nhập giá mua (`input[name='rate-0']` trong `E2`) lẫn bảng `Hàng & phân bổ lô` (trong `E6`). Lời thoại đã rà soát loại bỏ hoàn toàn các mục đang ẩn ngoài `ACTIVE_NAV_KEYS` (`Báo cáo lãi lỗ`, `Nội dung`, `Nhật ký`, `Sổ nhập xuất`, `AI`); các trang con `Nhà cung cấp` (`/suppliers/`), `Kiểm kê` (`/stocktake/`), `Hàng hoàn` (`/returns/`) vẫn mở trực tiếp theo quy tắc `EM-1-AC4`.
3. **Bộ chọn `StatusPath` và nút xác nhận trong `Modal`:**
   - Thành phần `StatusPath` xuất nhãn qua `section[aria-label=...]` thay vì chữ hiển thị trực tiếp, nên `E2` và `E3` dùng `css="section[aria-label='Vòng đời của phiếu nhập']"` và `css="section[aria-label='Vòng đời của lô']"`.
   - Trong `E5`, nút xác nhận `Tắt mã` bên trong hộp thoại được khoanh bằng `css="[role='dialog'] button.btn.primary"` để tránh `get_by_role("button", name="Tắt mã")` khớp chuỗi con với nút `aria-label="Tắt mã BIEN15"` ở bảng nền phía sau lớp phủ `Modal`.
4. **Ô nhập `datetime-local` trên Chromium (`vi-VN`):** Ở `E5`, hai trường `starts_at` và `ends_at` dùng `s.page.locator(...).fill(...)` (chỉ chạy khi `hasattr(s, "config")` để bộ thu lời thoại tĩnh `StepCollector` không bị ngắt sớm) kết hợp `s.highlight(..., zoom=True)`, giúp ngày giờ điền chuẩn xác và vẫn phóng cận cảnh mượt.

## (c) API ngoài và trong repo đã dùng (kèm `file:line`)

- Hợp đồng DSL và bộ quay video `guide_video`:
  - `guide_video.dsl.Session`: `scripts/guide_video/dsl.py:37`
  - `StepCollector` (`say`, `goto`, `click`, `type`, `select`, `scroll`, `wait_for`, `highlight`, `create_demo_order`): `scripts/guide_video/dsl.py:103,121,124,127,130,136,142,145,148,157`
  - `StepRunner` (`create_demo_order`, `say`, `goto`, `click`, `type`, `select`, `scroll`, `wait_for`, `highlight`): `scripts/guide_video/recorder.py:272,474,487,515,565,683,753,826,877`
  - `guide_video.tts.configure_voice` (mặc định `google`, `1.15x`): `scripts/guide_video/tts.py:93`
  - Seed tài khoản giả thân thiện (`ql1`, `chu_vua`) và mã `CAVE10` (`EXTRA_VIDEO_SEED_CODE`): `scripts/guide_video/stack.py:55,651`
- Thư viện ngoài (Playwright Python):
  - `playwright.sync_api.Locator.fill` (gọi qua `s.page.locator(...).fill(...)` ở `scripts/guide_video/sessions/e5_vouchers.py:70,77`): `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/site-packages/playwright/sync_api/_generated.py:15944`
- Đối chiếu giao diện ERP và dữ liệu giả seed:
  - `erp-console/shared/lib/nav.ts:570` (`ACTIVE_NAV_KEYS`)
  - `erp-console/shared/ui/shell/Sidebar.tsx:55,60` (`[data-testid='sidebar-toggle']`, `#rail-left-nav`)
  - `erp-console/shared/ui/detail/StatusPath.tsx:28` (`section[aria-label=...]`)
  - `erp-console/shared/ui/detail/InfoStrip.tsx:7` (`section[aria-label='Tóm tắt đơn']`)
  - `erp-console/shared/ui/overlay/Modal.tsx:79,83` (`[role='dialog']`, lớp phủ `aria-label="Đóng"`)
  - `erp-console/features/auth/components/AccountScreen.tsx:159` (`[data-testid='data-scopes']`)
  - `erp-console/features/purchasing/components/ReceiptListTab.tsx:88` (`[data-testid='new-receipt']`)
  - `erp-console/features/purchasing/components/ReceiveBatchesForm.tsx:223` (`[data-testid='receive-success']`)
  - `erp-console/features/catalog/components/ItemFileActions.tsx:80,85` (`[data-testid='item-export']`, `[data-testid='item-import-link']`)
  - `erp-console/features/catalog/components/ItemImportScreen.tsx:550` (`[data-testid='import-guide']`)
  - `erp-console/features/catalog/components/VoucherList.tsx:124,132,149` (`Tạo mã`, `Tắt mã <CODE>`, `Lượt dùng mã <CODE>`)
  - `erp-console/features/catalog/components/VoucherDisableDialog.tsx:61,87` (`[role='dialog'] button.btn.primary`, lý do `Hết ngân sách`)
  - `erp-console/features/orders/components/OrderDetailScreen.tsx:271,285,381` (cảnh báo `Lập phiếu hoàn tiền`, `Tóm tắt đơn`, `Hàng & phân bổ lô`)
  - `erp-console/features/orders/components/CancelOrderModal.tsx:76,90,119` (`select[name='reason_code']`, `textarea[name='note']`, `button.btn.danger`)
  - `backend/apps/accounts/qa_fixture/build.py:110,122,354,480` (`QA-SO-01`, `QA-SO-04`, `QA-TXN-90-UNMATCHED`, `QA-LO-04`)

## (d) Output cổng kiểm chứng

### 1. `python3 -B -m py_compile scripts/guide_video/sessions/e1_login_overview.py scripts/guide_video/sessions/e2_receive_batches.py scripts/guide_video/sessions/e3_inventory_stocktake_returns.py scripts/guide_video/sessions/e4_catalog_prices.py scripts/guide_video/sessions/e5_vouchers.py scripts/guide_video/sessions/e6_orders_payments.py`
```text
py_compile: OK (exit 0)
```

### 2. `python3 scripts/check_naming.py`
```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
```

### 3. `ffprobe` 6 tệp MP4 xuất lại bằng giọng Google Dịch (`google, tốc độ 1.15x`)
```text
=== /Users/dangthiduyen/Movies/CaVe-HDSD/E1-login_overview.mp4 ===
stream|index=0|codec_name=h264|codec_type=video|width=1920|height=1080|r_frame_rate=30/1
stream|index=1|codec_name=aac|codec_type=audio|sample_rate=44100|channels=1|r_frame_rate=0/0
format|filename=/Users/dangthiduyen/Movies/CaVe-HDSD/E1-login_overview.mp4|duration=107.688005|size=11060396
=== /Users/dangthiduyen/Movies/CaVe-HDSD/E2-receive_batches.mp4 ===
stream|index=0|codec_name=h264|codec_type=video|width=1920|height=1080|r_frame_rate=30/1
stream|index=1|codec_name=aac|codec_type=audio|sample_rate=44100|channels=1|r_frame_rate=0/0
format|filename=/Users/dangthiduyen/Movies/CaVe-HDSD/E2-receive_batches.mp4|duration=102.700000|size=8195793
=== /Users/dangthiduyen/Movies/CaVe-HDSD/E3-inventory_stocktake_returns.mp4 ===
stream|index=0|codec_name=h264|codec_type=video|width=1920|height=1080|r_frame_rate=30/1
stream|index=1|codec_name=aac|codec_type=audio|sample_rate=44100|channels=1|r_frame_rate=0/0
format|filename=/Users/dangthiduyen/Movies/CaVe-HDSD/E3-inventory_stocktake_returns.mp4|duration=110.733333|size=9551747
=== /Users/dangthiduyen/Movies/CaVe-HDSD/E4-catalog_prices.mp4 ===
stream|index=0|codec_name=h264|codec_type=video|width=1920|height=1080|r_frame_rate=30/1
stream|index=1|codec_name=aac|codec_type=audio|sample_rate=44100|channels=1|r_frame_rate=0/0
format|filename=/Users/dangthiduyen/Movies/CaVe-HDSD/E4-catalog_prices.mp4|duration=108.600000|size=11499291
=== /Users/dangthiduyen/Movies/CaVe-HDSD/E5-vouchers.mp4 ===
stream|index=0|codec_name=h264|codec_type=video|width=1920|height=1080|r_frame_rate=30/1
stream|index=1|codec_name=aac|codec_type=audio|sample_rate=44100|channels=1|r_frame_rate=0/0
format|filename=/Users/dangthiduyen/Movies/CaVe-HDSD/E5-vouchers.mp4|duration=110.366667|size=9741664
=== /Users/dangthiduyen/Movies/CaVe-HDSD/E6-orders_payments.mp4 ===
stream|index=0|codec_name=h264|codec_type=video|width=1920|height=1080|r_frame_rate=30/1
stream|index=1|codec_name=aac|codec_type=audio|sample_rate=44100|channels=1|r_frame_rate=0/0
format|filename=/Users/dangthiduyen/Movies/CaVe-HDSD/E6-orders_payments.mp4|duration=103.633333|size=10533850
```

## (e) Còn lại gì & câu hỏi

- Toàn bộ 6 kịch bản (`e1`–`e6`), tài liệu lời thoại `01-script-v2.md`, ghi chú `03-dev-notes-v2.md` và 6 tệp MP4 (`E1`–`E6`) đã được xuất lại bằng giọng Google Dịch (`google, tốc độ 1.15x`), kiểm `ffprobe` đủ luồng hình + tiếng và soát trực quan 24 khung hình khớp phụ đề/góc zoom. Không còn việc nợ hay câu hỏi chặn.
