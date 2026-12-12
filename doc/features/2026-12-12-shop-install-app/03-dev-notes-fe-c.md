# Ghi chú thực hiện FE-C — S7 chống trả tiền hai lần & bộ e2e `install_app`

```mermaid
flowchart TD
  A["Khách ở trang đơn sau khi đi qua cổng thanh toán"] --> B{"Trang đang ở đâu?"}
  B -- "Trình duyệt ngoài, thiếu mã phiên" --> C["Hiện dòng nhắc quay lại app Cá Về và ô tra cứu mã đơn + số điện thoại"]
  B -- "Trình duyệt ngoài, đã tải được đơn" --> D["Hiện trang đơn kèm dòng nhắc gọn quay lại app"]
  B -- "Trong app hoặc cùng phiên, màn thanh toán" --> E{"Máy chủ đã ghi mốc mở cổng?"}
  E -- "Chưa mở cổng lần nào" --> F["Nút Thanh toán mở cổng trực tiếp"]
  E -- "Đã mở cổng trước đó" --> G["Cảnh báo giờ mở cổng, tự hỏi lại 10 giây, đổi nút sang Thanh toán lại"]
  G -- "Bấm Thanh toán lại" --> H{"Hộp hỏi chắc khách đã chuyển khoản chưa?"}
  H -- "Tôi đã chuyển, chờ kiểm tra" --> I["Chuyển sang màn chờ xác nhận tiền, dùng mốc máy chủ"]
  H -- "Tôi chưa chuyển, thanh toán" --> F
  G -- "Trang hiện lại hoặc khôi phục từ bộ nhớ trình duyệt" --> J["Tự kiểm lại trạng thái đơn với máy chủ"]
```

## 1. Phạm vi đã thực hiện (FE-C)

Thực hiện theo đúng hợp đồng `doc/features/2026-12-12-shop-install-app/02b-tech-design.md` (§6.2, §6.3, §9 FE-C, mục **Điều phối chốt 12/12**) và bảng câu chữ `02a-ux-flow.md` (§3.5, §4 `C-15…C-17`). Không thêm package, không sửa backend, không sửa `gateway.ts`, `orderState.ts`, `lookupToken.ts`, `requestId.ts`, `CheckoutScreen.tsx`.

### 1.1 S7 — Ba lớp chống trả hai lần & quay về từ cổng (`BR-TT-13`, `BR-TT-19`, `BR-BH-33`, `BR-BH-34`, bất biến 9)

- **`frontend/features/checkout/gatewayReturn.ts`** (mới, thuần TypeScript):
  - `repayWarning(order, screen)`: kích hoạt ở màn `payment` (`D1`, không có `result` trên URL) khi đơn còn `awaiting_payment` và máy chủ đã trả `payment_pending_since` hợp lệ (nguồn từ `SalesOrder.payment_started_at` tại `backend/apps/sales/payments/services.py:344-346` và `backend/apps/sales/orders/shop_api.py:268-270`).
  - `REPAY_POLL_MS = 10_000`: hằng nhịp tự hỏi lại máy chủ 10 giây/lần cho màn `D1` đã từng mở cổng.
  - `shouldShowAppReturnHint({ result, standalone, hasLaunchedAsApp, isIOS })`: chỉ bật khi đồng thời có `result` trên URL, `!standalone`, và `hasLaunchedAsApp || isIOS`.
  - `appReturnCopy(phase, result)`: trả câu chữ `C-15` (`phase="form"`, `result="success"`), `C-16` (`phase="form"`, `result="cancel"|"error"`), `C-17` (`phase="loaded"`).
  - `orderInstallPromptContext(screen, phase)`: trả `"order_paid"` khi `phase === "loaded"` và `screen ∈ {"order", "order_partial_cancel", "delivered"}`, ngược lại `"off"` (`02b` §6.3, `S4-AC3`, `S4-AC6`).
- **`frontend/features/checkout/components/GatewayReturnNotice.tsx` + `.module.css`** (mới):
  - `Banner tone="warn" live="polite"` hiện tiêu đề `"Bạn đã mở trang thanh toán lúc {HH:MM}"` (theo giờ Việt Nam `formatTime`), lời nhắc không chuyển khoản lại và nút `"Kiểm tra lại"` (có trạng thái `loading` / `aria-busy`).
- **`frontend/features/checkout/components/AppReturnHint.tsx` + `.module.css`** (mới):
  - Đọc `isStandalone`, `hasLaunchedAsApp`, `isIOS` từ `@/features/pwa/displayMode` sau khi mount để không lệch hydration tĩnh; hiện `Banner tone="info" live="polite"` không cướp tiêu điểm.
- **`frontend/features/checkout/components/PaymentView.tsx`**:
  - Nhận `repayOpenedAt`, `checkingPayment`, `onCheckPayment`, `appReturnHint`; hiện `GatewayReturnNotice` ở đầu cột chính và đổi nhãn nút CTA từ `"Thanh toán"` sang `"Thanh toán lại"` khi `repayOpenedAt` khác rỗng.
- **`frontend/features/checkout/components/OrderScreen.tsx`**:
  - **Lớp 1**: lắng nghe `document.visibilityState === "visible"` và `window` `pageshow` (`event.persisted === true`) để gọi `refresh()` khi đang có đơn + mã tra đơn trong phiên, đồng thời gỡ trạng thái `paying` nếu trang khôi phục từ bfcache / khung trình duyệt phủ.
  - **Lớp 2**: tự hỏi lại máy chủ mỗi `10 giây` khi `warning !== null` và `document.visibilityState === "visible"`; bấm `"Thanh toán lại"` ở `D1` đã mở cổng sẽ mở `Dialog` `"Bạn chưa chuyển khoản cho đơn {mã}?"` với 2 nút `"Tôi đã chuyển, chờ kiểm tra"` (mặc định nhận tiêu điểm, chuyển sang `/shop/orders/?code=…&result=success` màn `D3` dùng mốc `payment_pending_since` của máy chủ) và `"Tôi chưa chuyển, thanh toán"` (gọi `pay()` cho đúng đơn cũ).
  - **Lớp 3**: gắn `AppReturnHint` ở nhánh form tra cứu (`phase === "form"`) và các nhánh đã tải đơn (`PaymentView`, `PendingView`, `ExpiredView`, `OrderView`).
  - **Gợi ý cài trên trang đơn**: truyền `installPrompt={orderInstallPromptContext(screen, phase)}` (và `installPrompt="off"` ở `OrderFallback`) xuống `ShopFrame`.
- **`frontend/features/checkout/README.md`**: cập nhật sơ đồ Mermaid và danh mục tệp.

### 1.2 Kiểm thử thuần & bộ E2E `install_app`

- **`frontend/scripts/test-gateway-return.mjs`** (mới): 41 ca kiểm hàm thuần trong `gatewayReturn.ts`.
- **`frontend/e2e/run_shop_e2e.py`**:
  - Thêm suite `"install_app"` vào `SUITES`.
  - Truyền `NEXT_PUBLIC_PWA_MODE=staging` vào `api_env` khi build để mọi suite chạy trên bản có lớp chạy nền (bắt hồi quy).
  - Khai MIME `.webmanifest` → `application/manifest+json; charset=utf-8` trên `StaticHandler`.
- **`frontend/e2e/shop_install_app.py`** (mới): phủ đủ 6 nhóm theo `02b` §9 FE-C và đường biểu tượng `/brand/*` theo mục **Điều phối chốt (12/12)**:
  1. `<head>` & `manifest.staging.webmanifest` (`start_url`, `scope`, `display`, `short_name` ≤ 12 ký tự, 3 biểu tượng `/brand/icon-192.png`, `/brand/icon-512.png`, `/brand/icon-maskable-512.png`, không chứa `cangca`/`Lộc`, `erp-console/out` không có manifest/`sw.js`).
  2. Đăng ký lớp chạy nền scope `/`, chuyển hướng `/shop/orders?code=…` → `/shop/orders/?code=…` khi có SW, và `service_workers="block"` sạch lỗi console (`S1-AC8`).
  3. Đi luồng đặt đơn + tra đơn có SW: `Cache Storage` chỉ chứa `shop-offline-v*` với đúng `{"/offline/", "/brand/icon-192.png"}`, 0 `/api/`, 0 trang đơn, 0 PII ở storage/URL/console/cache, 0 request bên thứ ba.
  4. Màn mất mạng `/offline/` + kiểm cắt mạng điều hướng `/shop/`, `/shop/orders/?code=…`, `/shop/checkout/` và bấm `"Thử lại"` khi có mạng lại.
  5. Gợi ý cài ở 360 px: Android Chrome (lần 1 ẩn, lần 2 hiện, giỏ/checkout/đơn chờ tiền ẩn, `"Để sau"` ẩn ngày 29 & hiện lại ngày 31 bằng `clock.set_fixed_time`, đơn đã trả hiện ngay lần 1, `"Cài"` đồng ý ẩn vĩnh viễn), Safari iPhone (sheet 3 bước, Esc, `"Đã thêm"`), Chrome iPhone, Zalo/Facebook, chuỗi UA lạ, máy tính 1280 px, chế độ `standalone`.
  6. S7 ở cả `360 px` và `1280 px`: đơn chưa mở cổng vs đơn đã có `payment_pending_since`, cảnh báo `GatewayReturnNotice`, nút `"Kiểm tra lại"`, hộp hỏi chắc (bẫy focus, Esc, nhánh `"Tôi chưa chuyển"` và nhánh `"Tôi đã chuyển"` sang `D3`), `pageshow` persisted tự chuyển sang đơn đã trả khi tiền về, và `AppReturnHint` (`C-15`, `C-16`, `C-17`) trên Safari iPhone thiếu mã phiên + chụp ảnh giao diện tại `frontend/e2e/shots/install-app-c/`.

## 2. Ghi nhận cho Spike thanh toán trên máy thật (02a §9.1.4 & 02b §6.4)

- Tại `frontend/features/checkout/components/CheckoutScreen.tsx:296-310`, sau khi `createOrder` thành công, trang xoá giỏ, lưu `lookup_token` vào `sessionStorage`, rồi gọi `startCheckoutSession(res.order_code)` và `redirectToGateway(session)` (submit form POST sang cổng) ngay từ `/shop/checkout/` mà chưa chuyển URL khung bên dưới sang `/shop/orders/?code=SO…`.
- Theo đúng chỉ đạo trong spec, FE-C **không** sửa `CheckoutScreen.tsx`, `gateway.ts` hay `requestId.ts`. Khi chạy Spike 2 trên iPhone thật (khung Safari nhúng phủ trên app `standalone`), QA/Tech Lead cần quan sát bước đóng khung Safari nhúng (bước 4 bảng `02b` §6.4): xem khung app bên dưới đã đi sang cổng/trang đơn hay còn đứng ở `/shop/checkout/`.

## Hồi quy do S7

- **Lý do:** Tại `CheckoutScreen.tsx:304`, ngay sau khi tạo đơn thành công, FE gọi `startCheckoutSession(res.order_code)` để mở cổng lần đầu; backend `services.start_checkout` (`backend/apps/sales/payments/services.py:344-346`) ghi `payment_started_at`, nên khi tra đơn máy chủ trả `payment_pending_since` khác `null`. Khi khách (hoặc kịch bản e2e) quay lại `/shop/orders/?code=…` ở màn `D1` (`screen === "payment"`), Lớp 2 của S7 hiện cảnh báo `GatewayReturnNotice`, đổi nút sang `"Thanh toán lại"` và mở hộp hỏi chắc `"Bạn chưa chuyển khoản cho đơn {mã}?"` trước khi cho POST sang cổng lần thứ hai.
- **Tệp cập nhật (đã xin phép và được điều phối duyệt):**
  - `frontend/e2e/shop_full_flow.py` (bước 7, quanh dòng `183`): giữ nguyên toàn bộ assert cũ, thêm assert hộp hỏi chắc Lớp 2 S7 xuất hiện đúng câu chữ rồi bấm `"Tôi chưa chuyển, thanh toán"` trước khi kiểm form POST sang cổng.
  - `frontend/e2e/shop_payment_choice.py` (`ac2_ac4`, quanh dòng `124`): giữ nguyên toàn bộ assert cũ (và giữ nguyên `ac3` nơi mở cổng lần đầu lỗi 503 chưa có `payment_pending_since` nên bấm `"Thanh toán"` vẫn đi thẳng cổng), thêm assert hộp hỏi chắc Lớp 2 S7 và bấm `"Tôi chưa chuyển, thanh toán"`.
- **Tách hằng `THEME_COLOR` để khớp luật G7 (điều phối giao bổ sung sau khi FE-A gộp):**
  - `frontend/features/pwa/config.ts`: thêm `export const THEME_COLOR = "#1F66D1"` (không đổi chữ ký cũ).
  - `frontend/app/layout.tsx`: dùng `THEME_COLOR` cho `viewport.themeColor` thay vì mã hex trực tiếp trong `app/`.
  - `frontend/e2e/shop_general_rules.py` (luật G7): miễn trừ đúng một tệp `features/pwa/config.ts` (ngoài `app/globals.css`) kèm chú thích lý do thẻ `<meta name="theme-color">` và tệp mô tả app bắt buộc mã màu chữ, không nhận biến CSS.

## 3. Lệch thiết kế so với `02b-tech-design.md`

- **Không có lệch kỹ thuật so với `02b`.**
- Về câu chữ trong `AppReturnHint`: điều kiện kích hoạt lấy nguyên hợp đồng `02b` §6.2 (`result !== null && !isStandalone() && (hasLaunchedAsApp() || isIOS())`), còn nội dung chữ dùng bảng câu chữ đã chuẩn hoá `C-15`, `C-16`, `C-17` của `02a-ux-flow.md` §4 (đều chứa cụm `"Bạn có thể quay lại app Cá Về trên màn hình chính"` khớp `02-stories.md` `S7-AC3`).

## 4. API ngoài đã đối chiếu nguồn (`file:line`)

- Backend trong repo (chỉ đọc để đối chiếu hợp đồng, không sửa):
  - `backend/apps/sales/payments/checkout.py:63-76` (`_return_urls`), `checkout.py:125-130` (`_order_invoice_number` thêm hậu tố `-<attempt>` từ lần mở cổng thứ 2).
  - `backend/apps/sales/payments/services.py:335-347` (`start_checkout` cập nhật `payment_started_at`).
  - `backend/apps/sales/orders/shop_api.py:247-277` (`_lookup_payload`, dòng `268-270` trả `payment_pending_since` khi đơn còn `BOOKED`).
- Next.js 15.5.29 (`frontend/node_modules/next/`):
  - `useSearchParams`: `dist/client/components/navigation.d.ts:24`.
  - `useRouter`: `dist/client/components/navigation.d.ts:62`.
- TypeScript 5 (`frontend/node_modules/typescript/lib/`):
  - `ts.transpileModule`: `typescript.d.ts:11397`.
  - `Document.visibilityState`: `lib.dom.d.ts:10061`.
  - `PageTransitionEvent.persisted`: `lib.dom.d.ts:22541-22547`.
- Python 3.11 stdlib & Playwright Python (`/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/`):
  - `SimpleHTTPRequestHandler.extensions_map` / `send_head`: `http/server.py` (kiểm bằng `inspect.getsource`).
  - `BrowserContext.clock` & `Clock.set_fixed_time`: `site-packages/playwright/sync_api/_generated.py:12816` và `:7055`.
  - `BrowserContext.set_offline`: `site-packages/playwright/sync_api/_generated.py:13070`.
  - `BrowserContext.add_init_script`: `site-packages/playwright/sync_api/_generated.py:13083`.
  - `Browser.new_context(..., service_workers=...)`: `site-packages/playwright/sync_api/_generated.py:14117`.

## 5. Kết quả kiểm chứng và ảnh chụp giao diện

- Trước khi gộp FE-A và FE-B:
  - `node scripts/test-gateway-return.mjs`: `41/41 đạt`.
  - `node scripts/test-order-state.mjs`: `101/101 đạt`.
  - `npx tsc --noEmit` & `NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build` (với bản tạm đúng chữ ký hợp đồng `displayMode.ts` và `ShopFrame.installPrompt`, không commit): xanh.
  - `python3 scripts/check_naming.py`: `OK - không phát sinh mới`.
- Sau khi gộp FE-A và FE-B (cập nhật ở lượt chạy e2e cuối):
  - Chờ điều phối báo FE-A và FE-B đã gộp để chạy `python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow --suite install_app` và xuất bộ ảnh `360 + 1280` vào `frontend/e2e/shots/install-app-c/`.
