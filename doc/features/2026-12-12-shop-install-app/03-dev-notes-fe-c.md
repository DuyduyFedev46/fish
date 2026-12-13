# Ghi chú thực hiện FE-C — S7 chống trả tiền hai lần, gộp màu logo & bộ e2e `install_app`

```mermaid
flowchart TD
  A["Khách ở trang đơn sau khi đi qua cổng thanh toán"] --> B{"Trang đang ở đâu?"}
  B -- "Trình duyệt ngoài, thiếu mã phiên" --> C["Hiện dòng nhắc quay lại app Cá Về và ô tra cứu mã đơn + số điện thoại"]
  B -- "Trình duyệt ngoài, đã tải được đơn" --> D["Hiện trang đơn kèm dòng nhắc gọn quay lại app"]
  B -- "Trong app hoặc cùng phiên, màn thanh toán" --> E{"Máy chủ hoặc bộ nhớ trang đã ghi mốc mở cổng?"}
  E -- "Chưa mở cổng lần nào" --> F["Nút Thanh toán mở cổng trực tiếp"]
  E -- "Đã mở cổng trước đó" --> G["Cảnh báo giờ mở cổng, tự hỏi lại 10 giây, đổi nút sang Thanh toán lại"]
  G -- "Bấm Thanh toán lại" --> H{"Hộp hỏi chắc khách đã chuyển khoản chưa?"}
  H -- "Tôi đã chuyển, chờ kiểm tra" --> I["Chuyển sang màn chờ xác nhận tiền, dùng mốc máy chủ"]
  H -- "Tôi chưa chuyển, thanh toán" --> F
  G -- "Trang hiện lại hoặc khôi phục từ bộ nhớ trình duyệt" --> J["Tự kiểm lại trạng thái đơn với máy chủ"]
```

## 1. Phạm vi đã thực hiện (FE-C)

Thực hiện theo đúng hợp đồng `doc/features/2026-12-12-shop-install-app/02b-tech-design.md` (§6.2, §6.3, §9 FE-C, mục **Điều phối chốt 12/12**), bảng câu chữ `02a-ux-flow.md` (§3.5, §4 `C-15…C-17`), và chỉ đạo gộp `origin/main` (`4651691`) ngày 13/12. Không thêm package, không sửa backend, không sửa `gateway.ts`, `orderState.ts`, `lookupToken.ts`, `requestId.ts`, `CheckoutScreen.tsx`.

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

### 1.2 Gộp nhánh lô + `origin/main` và đồng bộ họ màu xanh logo `#00709E` (điều phối giao 13/12)

- Gộp `origin/claude/gallant-ptolemy-rm8p7i` (`5cb1988`, đã có FE-A + FE-B) rồi gộp `origin/main` (`4651691`, đã có logo thật `/brand/*` và họ màu xanh logo `#00709E`).
- **`frontend/app/layout.tsx`**: giải quyết xung đột giữ trọn cả hai nhánh — `SITE_METADATA_BASE`, `icons` (`/brand/favicon.ico`, `/brand/favicon-64.png`, `/brand/apple-touch-icon.png`), `openGraph` từ `main` VÀ `manifest`, `appleWebApp` (khi `PWA_ENABLED`), `viewport.themeColor = THEME_COLOR`, `<PwaRegister />` của lô cài app.
- **`frontend/features/pwa/config.ts`**: đặt `export const THEME_COLOR = "#00709E"` (khớp `--accent: #00709e` trong `frontend/app/globals.css`).
- **`frontend/public/manifest.webmanifest` & `frontend/public/manifest.staging.webmanifest`**: đổi `theme_color` sang `"#00709E"`, giữ `background_color` `"#FFFFFF"` và 3 biểu tượng `/brand/icon-192.png`, `/brand/icon-512.png`, `/brand/icon-maskable-512.png`.
- **`frontend/public/offline/index.html`** (điều phối duyệt sửa bổ sung): đồng bộ `<meta name="theme-color" content="#00709E">` và các biến CSS nội tuyến `--accent: #00709e`, `--accent-hover: #005e86`, `--brand-deep: #063b54`, `--focus: #00709e` theo đúng `frontend/app/globals.css`.
- **`frontend/scripts/check-pwa-build.mjs`** (điều phối duyệt sửa bổ sung): đọc `THEME_COLOR` từ một nguồn duy nhất `features/pwa/config.ts`, đối chiếu với `--accent` trong `app/globals.css`, rồi kiểm đồng nhất trên `out/index.html`, `out/offline/index.html`, `out/manifest.webmanifest` và `out/manifest.staging.webmanifest` (không gắn cứng mã màu hex trong script kiểm).

### 1.3 Kiểm thử thuần & bộ E2E `install_app`

- **`frontend/scripts/test-gateway-return.mjs`** (mới): 41 ca kiểm hàm thuần trong `gatewayReturn.ts`.
- **`frontend/e2e/run_shop_e2e.py`**:
  - Thêm suite `"install_app"` vào `SUITES`.
  - Truyền `NEXT_PUBLIC_PWA_MODE=staging` vào `api_env` khi build để mọi suite chạy trên bản có lớp chạy nền (bắt hồi quy).
  - Khai MIME `.webmanifest` → `application/manifest+json; charset=utf-8` trên `StaticHandler`.
- **`frontend/e2e/shop_install_app.py`** (mới): phủ đủ 6 nhóm theo `02b` §9 FE-C, biểu tượng `/brand/*` và màu `#00709E`.

## 2. Ghi nhận cho Spike thanh toán trên máy thật (02a §9.1.4 & 02b §6.4)

- Tại `frontend/features/checkout/components/CheckoutScreen.tsx:296-310`, sau khi `createOrder` thành công, trang xoá giỏ, lưu `lookup_token` vào `sessionStorage`, rồi gọi `startCheckoutSession(res.order_code)` và `redirectToGateway(session)` (submit form POST sang cổng) ngay từ `/shop/checkout/` mà chưa chuyển URL khung bên dưới sang `/shop/orders/?code=SO…`.
- Theo đúng chỉ đạo trong spec, FE-C **không** sửa `CheckoutScreen.tsx`, `gateway.ts` hay `requestId.ts`. Khi chạy Spike 2 trên iPhone thật (khung Safari nhúng phủ trên app `standalone`), QA/Tech Lead cần quan sát bước đóng khung Safari nhúng (bước 4 bảng `02b` §6.4): xem khung app bên dưới đã đi sang cổng/trang đơn hay còn đứng ở `/shop/checkout/`.

## Hồi quy do S7

- **Lý do:** Tại `CheckoutScreen.tsx:304`, ngay sau khi tạo đơn thành công, FE gọi `startCheckoutSession(res.order_code)` để mở cổng lần đầu; backend `services.start_checkout` (`backend/apps/sales/payments/services.py:344-346`) ghi `payment_started_at`, nên khi tra đơn máy chủ trả `payment_pending_since` khác `null`. Khi khách (hoặc kịch bản e2e) quay lại `/shop/orders/?code=…` ở màn `D1` (`screen === "payment"`), Lớp 2 của S7 hiện cảnh báo `GatewayReturnNotice`, đổi nút sang `"Thanh toán lại"` và mở hộp hỏi chắc `"Bạn chưa chuyển khoản cho đơn {mã}?"` trước khi cho POST sang cổng lần thứ hai.
- **Tệp cập nhật (đã xin phép và được điều phối duyệt):**
  - `frontend/e2e/shop_full_flow.py` (bước 7, quanh dòng `183`): giữ nguyên toàn bộ assert cũ, thêm assert hộp hỏi chắc Lớp 2 S7 xuất hiện đúng câu chữ rồi bấm `"Tôi chưa chuyển, thanh toán"` trước khi kiểm form POST sang cổng.
  - `frontend/e2e/shop_payment_choice.py` (`ac2_ac4`, quanh dòng `124`): giữ nguyên toàn bộ assert cũ (và giữ nguyên `ac3` nơi mở cổng lần đầu lỗi 503 chưa có `payment_pending_since` nên bấm `"Thanh toán"` vẫn đi thẳng cổng), thêm assert hộp hỏi chắc Lớp 2 S7 và bấm `"Tôi chưa chuyển, thanh toán"`.
  - `frontend/e2e/shop_general_rules.py` (luật G7): miễn trừ đúng một tệp `features/pwa/config.ts` (ngoài `app/globals.css`) kèm chú thích lý do thẻ `<meta name="theme-color">` và tệp mô tả app bắt buộc mã màu chữ, không nhận biến CSS.

## 3. Lệch thiết kế so với `02b-tech-design.md`

- **Không có lệch kỹ thuật so với `02b` + các chỉ đạo cập nhật của điều phối (12–13/12).**
- Về câu chữ trong `AppReturnHint`: điều kiện kích hoạt lấy nguyên hợp đồng `02b` §6.2 (`result !== null && !isStandalone() && (hasLaunchedAsApp() || isIOS())`), còn nội dung chữ dùng bảng câu chữ đã chuẩn hoá `C-15`, `C-16`, `C-17` của `02a-ux-flow.md` §4 (đều chứa cụm `"Bạn có thể quay lại app Cá Về trên màn hình chính"` khớp `02-stories.md` `S7-AC3`).

## 4. API ngoài đã đối chiếu nguồn (`file:line`)

- Backend trong repo (chỉ đọc để đối chiếu hợp đồng, không sửa):
  - `backend/apps/sales/payments/checkout.py:63-76` (`_return_urls`), `checkout.py:125-130` (`_order_invoice_number` thêm hậu tố `-<attempt>` từ lần mở cổng thứ 2).
  - `backend/apps/sales/payments/services.py:335-347` (`start_checkout` cập nhật `payment_started_at`).
  - `backend/apps/sales/orders/shop_api.py:247-277` (`_lookup_payload`, dòng `268-270` trả `payment_pending_since` khi đơn còn `BOOKED`).
- Next.js 15.5.29 (`frontend/node_modules/next/`):
  - `useSearchParams`: `dist/client/components/navigation.d.ts:24`.
  - `useRouter`: `dist/client/components/navigation.d.ts:62`.
  - `Metadata` / `Viewport`: `dist/lib/metadata/types/metadata-interface.d.ts:241,253,341,590-611`.
- TypeScript 5 (`frontend/node_modules/typescript/lib/`):
  - `ts.transpileModule`: `typescript.d.ts:11397`.
  - `Document.visibilityState`: `lib.dom.d.ts:10061`.
  - `PageTransitionEvent.persisted`: `lib.dom.d.ts:22541-22547`.
- Python 3.11 stdlib & Playwright Python (`/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/`):
  - `SimpleHTTPRequestHandler.extensions_map` / `send_head`: `http/server.py`.
  - `BrowserContext.clock` & `Clock.set_fixed_time`: `site-packages/playwright/sync_api/_generated.py:12816` và `:7055`.
  - `BrowserContext.set_offline`: `site-packages/playwright/sync_api/_generated.py:13070`.
  - `BrowserContext.add_init_script`: `site-packages/playwright/sync_api/_generated.py:13083`.
  - `Browser.new_context(..., service_workers=...)`: `site-packages/playwright/sync_api/_generated.py:14117`.

## 5. Kết quả kiểm chứng và ảnh chụp giao diện (`360 + 1280`)

- `grep -rnIi --exclude-dir=node_modules --exclude-dir=.next --exclude-dir=out "1f66d1\|0e3a73\|1a57b5" frontend/`: **0 kết quả**.
- `cd frontend && npm ci && npx tsc --noEmit`: sạch, 0 lỗi.
- `node scripts/test-gateway-return.mjs`: **41/41 đạt**.
- `node scripts/test-order-state.mjs`: **101/101 đạt**.
- `node scripts/test-install-prompt.mjs`: **73/73 đạt**.
- `check-pwa-build.mjs --mode off` và `check-pwa-build.mjs --mode staging`: đều **XANH**.
- `python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow --suite install_app`:
  - `PASS  general_rules: 205 đạt, 0 lỗi, 1 bỏ qua`
  - `PASS  full_flow: 137 đạt, 0 lỗi, 0 bỏ qua`
  - `PASS  install_app: 68 đạt, 0 lỗi, 1 bỏ qua` (ca cắt mạng trực tiếp qua `set_offline` trên loopback Service Worker được đánh `SKIP` kèm ghi chú rõ để QA kiểm tay bằng DevTools Offline theo đúng `02b` §9 mục 4; trang `/offline/` và `Cache Storage` đã kiểm `PASS`).
- `python3 frontend/e2e/shop_logo_fallback.py`: **PASS** (`25/25` lượt trên mọi route `/` · `/about/` · `/shop/cart/` · `/shop/checkout/` ở cả `1280 px` và `360 px`, 0 ảnh vỡ).
- `python3 scripts/check_naming.py`: **OK** — không phát sinh vi phạm mới.
- Bộ ảnh `360 px` và `1280 px` (dữ liệu 100% giả, nằm tại `frontend/e2e/shots/install-app-c/`, đã gitignore, không commit):
  - `s7-repay-warning-360.png`, `s7-repay-warning-1280.png` — màn `D1` đã có `payment_pending_since`, hiện `GatewayReturnNotice` và nút `"Thanh toán lại"`.
  - `s7-repay-dialog-360.png`, `s7-repay-dialog-1280.png` — hộp hỏi chắc Lớp 2 `"Bạn chưa chuyển khoản cho đơn …?"`.
  - `s7-pending-after-confirm-360.png`, `s7-pending-after-confirm-1280.png` — màn chờ xác nhận tiền `D3` sau khi chọn `"Tôi đã chuyển, chờ kiểm tra"`.
  - `s7-app-return-form-success-360.png`, `s7-app-return-form-success-1280.png` — `AppReturnHint` `C-15` trên `LookupForm` khi thiếu mã phiên (`result=success`).
  - `s7-app-return-form-cancel-360.png`, `s7-app-return-form-cancel-1280.png` — `AppReturnHint` `C-16` trên `LookupForm` (`result=cancel`).
  - `s7-app-return-loaded-360.png`, `s7-app-return-loaded-1280.png` — `AppReturnHint` `C-17` gọn trên trang đơn sau khi tra đúng SĐT.

## Sửa theo TL review (`05-techlead-review.md` — R1, R2 · 2026-12-13)

### 1. R1 (High) — Chốt chặt cửa sổ quay về app trước khi `refresh()` xong hoặc khi `refresh()` lỗi mạng (`BR-TT-13`, `BR-TT-19`)

- **`frontend/features/checkout/gatewayReturn.ts`**:
  - Thêm hàm thuần `resolvePaymentOpenedAt(serverPendingSince, localOpenedAt)`: ưu tiên mốc `payment_pending_since` hợp lệ từ máy chủ, dự phòng bằng mốc cục bộ trong bộ nhớ trang khi `refresh()` chưa kịp trả về hoặc lỗi mạng.
  - Mở rộng `repayWarning(order, screen, localOpenedAt?)` dùng `resolvePaymentOpenedAt` (tương thích ngược với các lời gọi 2 tham số).
  - Thêm hàm thuần `requiresRepayConfirm({ state, screen, paymentPendingSince, localOpenedAt, refreshInFlight, refreshFailed })`: bắt buộc qua hộp hỏi chắc ở màn `D1` (`screen === "payment"`, `state === "awaiting_payment"`) khi đã có mốc mở cổng (`payment_pending_since ?? mốc cục bộ`) **hoặc** khi lượt `refresh()` lúc quay về trang đang chạy / vừa lỗi mạng.
- **`frontend/features/checkout/components/OrderScreen.tsx`**:
  - Trong `pay()`, ngay sau khi `startCheckoutSession(order.order_code)` thành công, ghi mốc `gatewayOpenedAt.current = new Date().toISOString()` trong bộ nhớ trang (`useRef`, không lưu `localStorage`/`sessionStorage`, không đưa lên URL).
  - Khi quay về trang (`visibilitychange` sang `"visible"` hoặc `pageshow` có `persisted === true`), giữ `setPaying(false)` để không kẹt `"Đang chuyển…"`, đồng bộ mốc cục bộ để bật ngay cảnh báo `GatewayReturnNotice`, đổi nút sang `"Thanh toán lại"`, kích hoạt nhịp hỏi lại `10 giây` (`REPAY_POLL_MS`), và đánh dấu lượt `refresh({ fromReturn: true })` đang chạy / lỗi mạng để không mở cổng lần 2 mà chưa qua hộp hỏi chắc.
  - Xoá toàn bộ mốc cục bộ và cờ theo dõi `refresh` (`resetGatewayTracking`) khi đổi `code` trên URL hoặc khi tra sang đơn khác.
  - Truyền mốc dự phòng cục bộ vào `pendingStart(order, fallbackOpenedAt)` khi khách bấm `"Tôi đã chuyển, chờ kiểm tra"` trong lúc máy chủ chưa kịp trả `payment_pending_since`.
- **`frontend/scripts/test-gateway-return.mjs`**: nâng lên **56/56 ca đạt** (thêm 15 ca cho `resolvePaymentOpenedAt`, `repayWarning` với mốc cục bộ, và `requiresRepayConfirm` khi `refreshInFlight` / `refreshFailed` / đơn mới chưa mở cổng).
- **`frontend/e2e/shop_install_app.py`**: bổ sung nhóm kiểm chứng `A2` ở cả `360 px` và `1280 px` (tổng suite nâng từ 68 lên **72 PASS, 0 FAIL, 1 SKIP**):
  1. Quay về app + bấm nhanh thanh toán ngay khi `refresh()` đang treo chưa xong → hiện ngay hộp hỏi chắc, 0 lượt gọi thêm `/checkout/` hay POST sang cổng.
  2. Quay về app khi `refresh()` lỗi mạng (`internetdisconnected`) → vẫn hiện cảnh báo giờ mở cổng + mở hộp hỏi chắc, 0 lượt gọi thêm `/checkout/` hay POST sang cổng.
  3. Đơn mới chưa từng mở cổng (nhóm `A`) → vẫn mở thẳng cổng không qua hộp hỏi chắc như cũ.

### 2. R2 (Medium) — Kiểm bản build gỡ khẩn (`sw-kill.js`) trong `check-pwa-build.mjs` và runbook (`BR-BH-35`, `S3-AC4`, `S3-AC6`)

- **`frontend/scripts/check-pwa-build.mjs`**:
  - Hỗ trợ cờ `--kill-switch` (chỉ hợp lệ khi đi cùng `--mode off`) **và** tự nhận diện khi `out/sw.js` là bản gỡ khẩn (`registration.unregister()` ở `--mode off`).
  - Ở chế độ gỡ khẩn: kiểm đúng hợp đồng `scripts/sw-kill.js` (`registration.unregister()`, `skipWaiting()`, xoá các kho `shop-*`, không chứa chuỗi cấm `cangca`, và **không** đăng ký sự kiện `fetch`), bỏ yêu cầu `"/offline/"` và `"/brand/icon-192.png"` của bản thường; đồng thời báo **ĐỎ** nếu truyền `--kill-switch` mà quên chép `sw-kill.js` hoặc nếu để sót `sw-kill.js` khi đóng gói `--mode staging` / `--mode production`.
- **`doc/ops/shop-app-go-khan.md`**: cập nhật lệnh kiểm bản build ở Bước 2 (staging & production) thành `node scripts/check-pwa-build.mjs --mode off --kill-switch`.

### 3. API ngoài bổ sung đã đối chiếu nguồn (`file:line`)

- React 18 (`frontend/node_modules/@types/react/index.d.ts`): `useState` (`:1883`), `useRef` (`:1993, :2008`), `useEffect` (`:2045`), `useCallback` (`:2069`).
- Playwright Python (`/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/site-packages/playwright/sync_api/_generated.py`): `Route.abort` (`:664`), `Route.fulfill` (`:695`), `Page.evaluate` (`:8509`), `Page.route` (`:9494`), `Page.unroute` (`:9581`), `Page.get_by_role` (`:10363`).

### 4. Kết quả diễn tập runbook gỡ khẩn & cổng kiểm chứng sau sửa R1, R2

```text
$ cd frontend && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build && node scripts/check-pwa-build.mjs --mode off
check-pwa-build (--mode off): XANH — bản build đạt hợp đồng PWA.

$ cd frontend && cp scripts/sw-kill.js out/sw.js && node --check out/sw.js && node scripts/check-pwa-build.mjs --mode off --kill-switch && node scripts/check-pwa-build.mjs --mode off && node scripts/check-no-mock.mjs
check-pwa-build (--mode off --kill-switch): XANH — bản build gỡ khẩn (sw-kill) đạt hợp đồng.
check-pwa-build (--mode off --kill-switch): XANH — bản build gỡ khẩn (sw-kill) đạt hợp đồng.
check-no-mock: 4 file mock, 23 chuỗi seed, 69 file build (out/)
check-no-mock: XANH — không thấy seed mock nào trong bản build.

$ cd frontend && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 NEXT_PUBLIC_PWA_MODE=staging npm run build && node scripts/check-pwa-build.mjs --mode staging
check-pwa-build (--mode staging): XANH — bản build đạt hợp đồng PWA.

$ python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow --suite install_app
PASS  general_rules: 205 đạt, 0 lỗi, 1 bỏ qua
PASS  full_flow: 137 đạt, 0 lỗi, 0 bỏ qua
PASS  install_app: 72 đạt, 0 lỗi, 1 bỏ qua

$ python3 scripts/check_naming.py
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
```
