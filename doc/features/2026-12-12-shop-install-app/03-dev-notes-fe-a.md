# Ghi chú phát triển FE-A — Cài Shop Cá Về lên màn hình điện thoại (S1, S2, S3 + Bước 0)

```mermaid
flowchart TD
  A["Bước 0: tạo cờ môi trường và hàm nhận diện chế độ app"] --> B["Commit riêng và báo điều phối gộp vào nhánh lô"]
  B --> C["Tạo hai tệp mô tả app, lớp chạy nền và màn mất mạng tĩnh"]
  C --> D["Gắn vào khung trang gốc, cấu hình bộ nhớ đệm và viết tài liệu gỡ khẩn"]
  D --> E{"Cổng kiểm chứng và trình duyệt đạt?"}
  E -- "chưa" --> C
  E -- "đạt" --> F["Commit theo từng tệp và bàn giao cho điều phối"]
```

> Worker `fe-dev` (FE-A) · 2026-12-12 · Hồ sơ: `doc/features/2026-12-12-shop-install-app/` · Hợp đồng: `02b-tech-design.md` (§2, §3, §4, §5.1, §9 và mục **Điều phối chốt 12/12**).

## 1. Hạng mục đã thực hiện

### Bước 0 (commit riêng `09be2ba`, đã báo điều phối)
- `frontend/features/pwa/config.ts` — đọc biến `process.env.NEXT_PUBLIC_PWA_MODE` ở một chỗ duy nhất lúc build (`off` mặc định · `staging` · `production`), xuất đúng chữ ký `PwaMode`, `PWA_MODE`, `PWA_ENABLED`, `MANIFEST_HREF`, `APP_SHORT_NAME` (`02b` §2.1).
- `frontend/features/pwa/displayMode.ts` — xuất đúng chữ ký `isStandalone()`, `isIOS(ua?, maxTouchPoints?)`, `rememberStandaloneLaunch()`, `hasLaunchedAsApp()` với khoá cờ kỹ thuật `shop_app_launched_v1` (`02b` §5.1).

### Phần còn lại của FE-A (S1, S2, S3; S8 không làm theo `02b` §7)
- `frontend/public/manifest.webmanifest` (production: `"Cá Về"` / `"Cá Về — Hải sản cấp đông"`) và `frontend/public/manifest.staging.webmanifest` (staging: `"Cá Về (thử)"` — 11 ký tự ≤ 12 / `"Cá Về (thử) — Hải sản cấp đông"`): `start_url: "/"`, `scope: "/"`, `display: "standalone"`, `background_color: "#FFFFFF"`, `theme_color: "#1F66D1"`, 3 biểu tượng trỏ `/brand/icon-192.png`, `/brand/icon-512.png`, `/brand/icon-maskable-512.png` (`purpose: "maskable"`). Không chứa chuỗi `cangca`, `"Lộc"`, `"LOGO"`.
- `frontend/features/pwa/registerServiceWorker.ts`, `frontend/features/pwa/PwaRegister.tsx`, `frontend/features/pwa/README.md`:
  - Khi `PWA_ENABLED === true`: đăng ký `/sw.js` ở `scope: "/"`, `updateViaCache: "none"`, bắt mọi lỗi đồng bộ lẫn bất đồng bộ im lặng (`S1-AC8`).
  - Khi `PWA_ENABLED === false` (mặc định production và bản gỡ khẩn lớp a): huỷ toàn bộ đăng ký lớp chạy nền và xoá mọi kho đệm có tiền tố `shop-` (`S3-AC4`).
  - Khi `isStandalone()` là `true`: gọi `rememberStandaloneLaunch()`.
- `frontend/app/layout.tsx`: chỉ bổ sung `manifest: MANIFEST_HREF`, `appleWebApp: { capable: true, title: APP_SHORT_NAME, statusBarStyle: "default" }` khi `PWA_ENABLED` bật, `export const viewport: Viewport = { themeColor: "#1F66D1" }` và `<PwaRegister />` trong `<body>`. Không viết `metadata.icons` hay `openGraph` để tách bạch hoàn toàn với nhánh `logo-that`.
- `frontend/public/sw.js`: viết tay không thư viện; `PRECACHE` chỉ gồm đúng 2 mục `["/offline/", "/brand/icon-192.png"]` trong kho `shop-offline-v1`; chỉ bắt `GET` có `req.mode === "navigate"` cùng nguồn, bỏ qua mọi `/api/*`; hỏi mạng với `fetch(new Request(req, { cache: "no-cache" }))` (giữ `redirect: "manual"` để không vỡ chuyển hướng thêm dấu `/` cuối) và rơi về `/offline/` khi mất mạng (`BR-BH-33`, bất biến 9). Không tự gọi reload trang đang mở (`S3-AC3`).
- `frontend/public/offline/index.html`: trang HTML tĩnh tự đủ (`lang="vi"`, `noindex`, phông hệ thống, CSS biến token từ `DESIGN.md`), đầu trang tĩnh có `/brand/icon-192.png` + chữ `"Cá Về"`, khung `ErrorState` câu chữ `C-13` (`"Bạn đang không có mạng"` / `"Kiểm tra kết nối mạng rồi thử lại."` / nút `"Thử lại"` tải lại đúng URL hiện tại + tự tải lại khi có sự kiện `online`). Không chứa giá, tên món, mức tồn, mã đơn hay dữ liệu cá nhân.
- `frontend/firebase.json`, `frontend/firebase.staging.json`: thêm 4 khối `Cache-Control` cho `/sw.js`, `/*.webmanifest` (kèm `Content-Type: application/manifest+json; charset=utf-8`), `/offline/**` (`no-cache, max-age=0`) và `/brand/**` (`public, max-age=86400`), giữ nguyên CSP và `X-Robots-Tag: noindex, nofollow` trên staging (`S1-AC9`, `S3-AC1`).
- `frontend/scripts/sw-kill.js`: bản lớp chạy nền tự huỷ (xoá toàn bộ kho `shop-*` rồi gọi `self.registration.unregister()`, không có `fetch` handler).
- `frontend/scripts/check-pwa-build.mjs`: kiểm tự động `out/` cho `--mode off|staging|production` (thẻ `<head>`, JSON tệp mô tả, độ dài `short_name` ≤ 12, sự tồn tại của `sw.js`, `offline/index.html`, bộ biểu tượng `/brand/*`, và quét từ cấm `cangca`, `Lộc`, `LOGO`).
- `doc/ops/shop-app-go-khan.md` (runbook gỡ khẩn 2 lớp có sơ đồ Mermaid đầu tệp, `S3-AC6`) và `doc/ops/moi-truong.md` (cập nhật mục Deploy Shop với cờ `NEXT_PUBLIC_PWA_MODE` và liên kết runbook).

## 2. Đối chiếu thiết kế `02b` (Lệch thiết kế: Không có)

- **Không có lệch thiết kế.**
- Ghi chú đồng bộ theo chỉ đạo của điều phối viên: **theo Điều phối chốt 12/12, khối 4 đổi `/icons/**` → `/brand/**`** trong `frontend/firebase.json` và `frontend/firebase.staging.json` (giữ `Cache-Control: public, max-age=86400`, không `immutable` vì thư mục `public/icons/` đã bỏ và toàn bộ logo/biểu tượng nằm ở `public/brand/`).
- Tương tự mục **Điều phối chốt 12/12** (TQ1): ở `--mode off`, `check-pwa-build.mjs` kiểm không có `rel="manifest"` và không có thẻ `appleWebApp`, đồng thời không cấm `apple-touch-icon` để tương thích ngay khi điều phối gộp nhánh `logo-that` (vốn bật cố định favicon và `apple-touch-icon` ở mọi môi trường).

## 3. API ngoài và mã nguồn đã đối chiếu (`file:line`)

- Next.js `15.5.29` (`frontend/node_modules/next/`):
  - `Metadata.manifest`: `dist/lib/metadata/types/metadata-interface.d.ts:253`, sinh `<link rel="manifest">` tại `dist/lib/metadata/generate/basic.js:119-125`.
  - `Metadata.appleWebApp` (`AppleWebApp`: `capable`, `title`, `statusBarStyle`): `dist/lib/metadata/types/metadata-interface.d.ts:341`, `dist/lib/metadata/types/extra-types.d.ts:55-60`, sinh `mobile-web-app-capable`, `apple-mobile-web-app-title`, `apple-mobile-web-app-status-bar-style` tại `dist/lib/metadata/generate/basic.js:258-280`.
  - `Viewport.themeColor`: `dist/lib/metadata/types/metadata-interface.d.ts:591-611`.
- Web API chuẩn của trình duyệt: `navigator.serviceWorker.register(url, { scope, updateViaCache })`, `navigator.serviceWorker.getRegistrations()`, `ServiceWorkerRegistration.unregister()`, `caches.open/keys/match/delete`, `Cache.addAll`, `self.skipWaiting()`, `self.clients.claim()`, `FetchEvent.respondWith`, `new Request(input, init)`, `window.matchMedia("(display-mode: standalone)")`, `navigator.standalone`.
- Mã nguồn trong repo đã đọc: `frontend/app/layout.tsx:1-39`, `frontend/app/globals.css:1-223`, `frontend/components/ui/ErrorState.tsx:1-61`, `frontend/components/ui/ErrorState.module.css:1-60`, `frontend/components/ui/Icon.tsx:108-128`, `frontend/firebase.json:1-49`, `frontend/firebase.staging.json:1-53`, `frontend/scripts/check-no-mock.mjs:1-89`.

## 4. Kết quả kiểm chứng trình duyệt Chromium & ảnh chụp 360 + 1280

Đã chạy kiểm chứng trực tiếp bản build `NEXT_PUBLIC_PWA_MODE=staging` (`frontend/out`) trên Chromium thật qua máy chủ tĩnh giả lập quy tắc header & chuyển hướng `trailingSlash: true` của Firebase Hosting (dữ liệu mã đơn hoàn toàn giả `SO26121201`):

1. **Manifest & Installability (`S1-AC1`, `S1-AC2`, `S1-AC3`, `S1-AC5`):**
   - CDP `Page.getAppManifest()`: nạp đúng `/manifest.staging.webmanifest`, `errors: []`.
   - CDP `Page.getInstallabilityErrors()`: `installabilityErrors: []` (0 lỗi cài đặt).
2. **Service Worker & Cache Storage (`S1-AC1`, `S2-AC3`):**
   - `navigator.serviceWorker.ready.scope` đạt phạm vi gốc `/`, `navigator.serviceWorker.controller` hoạt động sau lần tải lại.
   - `caches.keys()` chỉ có duy nhất `["shop-offline-v1"]` chứa đúng 2 mục `["/brand/icon-192.png", "/offline/"]`.
   - Gọi `fetch("/api/shop/catalog/")` cùng nguồn đi thẳng mạng, không bị lưu vào `shop-offline-v1`.
3. **Chuyển hướng 301 không dấu `/` cuối dưới sự điều khiển của SW (`02b` §3.3):**
   - Điều hướng tới `/shop/orders?code=SO26121201&result=success` (máy chủ trả `301` sang `/shop/orders/?code=SO26121201&result=success`): trình duyệt đi tới đích `/shop/orders/?code=SO26121201&result=success` với mã `200`, 0 lỗi `"redirected response"`.
4. **Mất mạng & phục hồi (`S2-AC1`, `S2-AC2`, `S2-AC4`):**
   - Ngắt kết nối mạng rồi mở `/`, `/shop/`, `/shop/orders/?code=SO26121201`, `/shop/checkout/`: đều hiển thị trang mất mạng `"Bạn đang không có mạng"` + nút `"Thử lại"`, 0 tên món/giá/tồn, không lộ mã đơn `SO26121201`, 0 lỗi console, 0 yêu cầu ra tên miền ngoài.
   - Kiểm kích thước `360×640` và `1280×800`: `scrollWidth <= innerWidth` (`offline_overflow_360: false`, `offline_overflow_1280: false`).
   - Mở mạng lại và bấm `"Thử lại"`: tải lại đúng địa chỉ `/shop/orders/?code=SO26121201`.
5. **Chặn lớp chạy nền (`S1-AC8`) & Gỡ khẩn (`S3-AC4`):**
   - Mở trang với `service_workers="block"`: 0 lỗi console.
   - Phát hành `scripts/sw-kill.js` lên `/sw.js`: lần mở thứ 2 `getRegistrations()` còn `0` và `caches.keys()` còn `[]`.

### Ảnh chụp giao diện (lưu tại máy, không commit)
- `frontend/e2e/shots/install-app-a/offline-360.png` — màn mất mạng `/offline/` ở `360×640`
- `frontend/e2e/shots/install-app-a/offline-1280.png` — màn mất mạng `/offline/` ở `1280×800`
- `frontend/e2e/shots/install-app-a/pwa-home-360.png` — trang chủ khi bật cờ `staging` ở `360×640`
- `frontend/e2e/shots/install-app-a/pwa-home-1280.png` — trang chủ khi bật cờ `staging` ở `1280×800`

## 5. Kết quả cổng kiểm chứng CLI

Tất cả các lệnh trong spec đều thoát với mã `0`:
- `cd frontend && npm ci && npx tsc --noEmit && node --check public/sw.js && node --check scripts/sw-kill.js` → XANH.
- `NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build && node scripts/check-pwa-build.mjs --mode off` → `check-pwa-build (--mode off): XANH — bản build đạt hợp đồng PWA.`
- `NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 NEXT_PUBLIC_PWA_MODE=staging npm run build && node scripts/check-pwa-build.mjs --mode staging` → `check-pwa-build (--mode staging): XANH — bản build đạt hợp đồng PWA.`
- `node scripts/check-no-mock.mjs` → `check-no-mock: XANH — không thấy seed mock nào trong bản build.`
- `python3 scripts/check_naming.py` → `check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.`

## 6. Việc còn lại (bàn giao điều phối / QA)

- Điều phối gộp nhánh `claude/logo-that` (để có sẵn `frontend/public/brand/*` và `metadata.icons` trên nhánh lô) cùng FE-A, FE-B, FE-C; FE-C chạy bộ e2e đầy đủ (`general_rules`, `full_flow`, `install_app`).
- Sau khi deploy lên staging (`NEXT_PUBLIC_PWA_MODE=staging`), kiểm header thật bằng `curl -sI` cho `/sw.js`, `/manifest.staging.webmanifest`, `/offline/`, `/brand/icon-192.png` và chạy Spike 1/2 trên điện thoại Android + iPhone thật theo `02b` §6.4.
- Không có câu hỏi 🔴 tồn đọng.
