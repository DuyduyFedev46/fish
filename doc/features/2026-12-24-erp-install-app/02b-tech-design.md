# Thiết kế kỹ thuật — cài trang quản lý (ERP) thành app (EI-1)

```mermaid
flowchart TD
  B["Build ERP kèm cờ cài app theo môi trường"] --> M{"Cờ đang bật?"}
  M -- "tắt" --> OFF["Không có tệp mô tả app, gỡ lớp chạy nền cũ"]
  M -- "thử hoặc thật" --> ON["Gắn tệp mô tả app, đăng ký lớp chạy nền"]
  ON --> SW["Lớp chạy nền chỉ giữ trang mất mạng và icon"]
  SW --> REQ{"Yêu cầu là mở trang cùng địa chỉ?"}
  REQ -- "không: gọi máy chủ, tải mã, ảnh" --> NET["Đi thẳng mạng, lớp nền không chạm"]
  REQ -- "có" --> NAV["Lấy trang mới từ mạng"]
  NAV -- "mất mạng" --> OL["Hiện trang Mất kết nối"]
  ON --> BAR["Thanh Cài đặt ở đầu trang đăng nhập và khung quản lý"]
  BAR --> G["Trang hướng dẫn 2 thẻ, mở được khi chưa đăng nhập"]
  LO["Đăng xuất hoặc hết phiên"] --> CLR["Xoá sạch bộ nhớ đệm của app"]
```

> Claude (Tech Lead, `claude-opus-5-5`) · 24/12/2026 · Trạng thái: **NHÁP** chờ điều phối duyệt.
> Story: `02-stories.md` EI-1 AC1–AC8 (ĐÃ DUYỆT 24/12). Chỉ FE `erp-console/`, **không có BE, không có migration, không đổi API**.

## 1. Dùng lại phần Shop

Chép rồi chỉnh vào `erp-console/` (không package chung, không import chéo `frontend/` ↔ `erp-console/`, mỗi app một
bản riêng để gỡ khẩn độc lập). Nguồn chép và việc chỉnh:

| Nguồn Shop (`frontend/`) | Đích ERP (`erp-console/`) | Chỉnh |
|---|---|---|
| `features/pwa/config.ts` | `features/pwa/config.ts` | tên app ERP (§2), `THEME_COLOR` theo mode |
| `features/pwa/displayMode.ts` | `features/pwa/displayMode.ts` | khoá `erp_app_launched_v1` |
| `features/pwa/registerServiceWorker.ts` | `features/pwa/registerServiceWorker.ts` | tiền tố cache `erp-`; thêm `clearAppCaches()` (§3.3) |
| `features/pwa/PwaRegister.tsx` | `features/pwa/PwaRegister.tsx` | giữ nguyên logic |
| `features/install-prompt/browserDetect.ts` | cùng tên | giữ nguyên |
| `features/install-prompt/promptRules.ts` | cùng tên | luật ERP (§4.2): hiện cả máy tính, trang cấm khác, nút X nhớ mãi |
| `features/install-prompt/installStorage.ts` | cùng tên | khoá `erp_install_prompt_v1`, chỉ `dismissed_at` + `installed`, bỏ `visits`/sessionStorage |
| `features/install-prompt/installEvent.ts` | cùng tên | giữ nguyên |
| `features/install-prompt/InstallPrompt.tsx` (+css) | cùng tên | dùng token `erp-console/shared/ui/tokens.css`, biến thể "Xem cách cài" cho máy tính |
| `features/install-prompt/InstallAppScreen.tsx`, `IosInstallGuide.tsx`, `AndroidInstallGuide.tsx` (+css) | cùng tên | chữ "Cá Về Quản lý", bỏ nhánh Zalo/Facebook (nhân viên mở bằng trình duyệt, giữ `in_app` dùng chung thẻ hướng dẫn), thêm dòng cho máy tính (§4.3) |
| `features/install-prompt/focusMain.ts` | cùng tên | tiêu điểm về `#main` (Shell) hoặc `.login` |
| `public/sw.js`, `scripts/sw-kill.js` | cùng tên | tiền tố `erp-`, thêm nhánh `message` (§3) |
| `public/manifest*.webmanifest` | cùng tên | §2 |
| `public/offline/index.html` | cùng tên | chữ "Mất kết nối", màu ERP |
| `public/brand/icon-192.png`, `icon-512.png`, `icon-maskable-512.png` | cùng tên | chép nguyên tệp (logo Cá Về) |
| `scripts/check-pwa-build.mjs` | cùng tên | hợp đồng ERP (§3.4) |
| `app/install-app/page.tsx` | cùng tên | metadata ERP, `robots` noindex |

**Không chép:** `reserveScript.ts` (Shop chừa chỗ trước khi React nạp để chống giật trang; ERP vẽ thanh sau khi kiểm
đăng nhập nên không cần), mọi phần Zalo/Facebook "Chép link", `visits`.

**File sửa:** `app/layout.tsx`, `shared/ui/shell/Shell.tsx`, `shared/ui/globals.css`,
`features/auth/components/LoginScreen.tsx`, `features/auth/session.ts`, `firebase.json`, `firebase.staging.json`,
`README.md` (ERP), `doc/ops/moi-truong.md`. Danh sách đầy đủ ở `02c-giao-viec.md`.

## 2. Manifest và cờ môi trường

Cờ build **`NEXT_PUBLIC_PWA_MODE`** = `off` (vắng cờ hoặc giá trị lạ) · `staging` · `production`, đọc một chỗ ở
`erp-console/features/pwa/config.ts` (viết nguyên văn `process.env.NEXT_PUBLIC_PWA_MODE` để Next thay lúc build, như Shop).

| Trường | `manifest.webmanifest` (thật) | `manifest.staging.webmanifest` (thử) |
|---|---|---|
| `id` / `start_url` / `scope` | `"/"` / `"/"` / `"/"` | như bên trái |
| `name` | `Cá Về Quản lý` | `Cá Về Quản lý (thử)` |
| `short_name` (≤ 12 ký tự) | `CV Quản lý` | `CV QL thử` |
| `display` | `standalone` | `standalone` |
| `theme_color` / `background_color` | `#FBFBFC` / `#FBFBFC` (token `--canvas` sáng) | `#B45309` / `#B45309` (cam đất, khác hẳn) |
| `icons` | 192 any, 512 any, 512 maskable ở `/brand/` | như bên trái |
| `lang` / `description` | `vi` / "Trang quản lý nội bộ Cá Về: đơn, giao hàng, kho theo lô." | như bên trái |

- `start_url: "/"` đi qua `RootRedirect` có sẵn: chưa đăng nhập → `/login/`, đã đăng nhập → `homePath(me)` (Tổng quan
  với chủ/quản lý, trang mặc định theo vai với nhân viên). **Không đổi luồng này** (AC2 + AC7).
- `app/layout.tsx`: khi `PWA_ENABLED` thì thêm `metadata.manifest = MANIFEST_HREF` và
  `appleWebApp: { capable: true, title: APP_SHORT_NAME, statusBarStyle: "default" }`, gắn `<PwaRegister />` trong `<body>`.
  Khi `off`: không có hai thẻ đó, `PwaRegister` gỡ lớp nền cũ và xoá cache `erp-*`.
- Màu thanh trình duyệt khi trang đã nạp vẫn do `THEME_INIT_SCRIPT` đặt theo `--canvas` (sáng/tối) — **không sửa**.
  Màu cam của staging hiện ở màn chờ mở app và cửa sổ app trên máy tính trước khi trang nạp; tên "(thử)" là dấu hiệu
  chính để không nhầm (AC1).
- `firebase.json` + `firebase.staging.json` thêm 3 khối header như Shop: `/sw.js`, `/offline/**` →
  `Cache-Control: no-cache, max-age=0`; `/*.webmanifest` → thêm `Content-Type: application/manifest+json; charset=utf-8`.

**Lệnh build trong `doc/ops/moi-truong.md`** (sửa đoạn "Shop / ERP", bỏ câu "ERP không có cờ này"):

```bash
# ERP staging: luôn bật cài app bản thử
cd erp-console && rm -rf out .next && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_PWA_MODE=staging \
  NEXT_PUBLIC_API_BASE=https://cangca-api-staging-675411800433.asia-southeast1.run.app npm run build \
  && node scripts/check-no-mock.mjs && node scripts/check-pwa-build.mjs --mode staging
# ERP production: chỉ truyền NEXT_PUBLIC_PWA_MODE=production sau khi Duy duyệt lên thật EI-1; trước đó để vắng cờ
# và kiểm --mode off
cd erp-console && rm -rf out .next && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_PWA_MODE=production \
  NEXT_PUBLIC_API_BASE=https://cangca-api-675411800433.asia-southeast1.run.app npm run build \
  && node scripts/check-no-mock.mjs && node scripts/check-pwa-build.mjs --mode production
```
Thêm một gạch đầu dòng "ERP, cờ cài app" cạnh dòng Shop, và cách gỡ khẩn ERP (chép `scripts/sw-kill.js` đè
`public/sw.js`, build `--mode off --kill-switch`) ngay trong mục đó (không viết runbook riêng).

## 3. Lớp chạy nền (service worker) — điểm rủi ro giá vốn/PII chính

### 3.1 Hợp đồng `erp-console/public/sw.js` (viết tay, không thư viện)

```js
const SW_VERSION = "1";
const OFFLINE_CACHE = `erp-offline-v${SW_VERSION}`;
const OFFLINE_URL = "/offline/";
const PRECACHE = [OFFLINE_URL, "/brand/icon-192.png"];   // ĐÚNG 2 mục, không thêm
```
- `install`: `caches.open(OFFLINE_CACHE)` → `addAll(PRECACHE, cache: "reload")` → `skipWaiting()`.
- `activate`: xoá mọi kho `erp-*` khác `OFFLINE_CACHE` → `clients.claim()`.
- `fetch`: **chỉ** xử lý `method === "GET" && mode === "navigate"` cùng origin, pathname không bắt đầu `/api/`.
  Mọi thứ khác `return` sớm (không `respondWith`) → gọi API Cloud Run (khác origin, có `Authorization`), JS `/_next/`,
  ảnh, font, `POST` đều đi thẳng mạng, lớp nền **không đọc, không sửa, không chép header**.
  Nhánh điều hướng: `respondWith(fetch(new Request(req, { cache: "no-cache" })).catch(() => caches.match(OFFLINE_URL)
  .then(r => r || new Response(OFFLINE_FALLBACK_HTML, { status: 503, headers: { "Content-Type": "text/html; charset=utf-8" } }))))`.
  `OFFLINE_FALLBACK_HTML` là chuỗi HTML tĩnh ngắn "Mất kết nối" viết cứng trong `sw.js` (dùng khi kho offline vừa bị
  xoá lúc đăng xuất).
- `message`: chỉ nhận `event.data?.type === "erp-reprecache"` → mở `OFFLINE_CACHE`, `addAll(PRECACHE)` (danh sách cố
  định trong `sw.js`, **không** lấy URL từ tin nhắn). Loại tin khác bỏ qua.
- **Cấm** trong `sw.js`: `cache.put`, `caches.open` với tên khác `OFFLINE_CACHE`, chữ `Authorization`, `headers.get`/`set`,
  `clone()` phản hồi mạng, `importScripts`, URL `http(s)://`.
- HTML trang ERP vốn là vỏ tĩnh (dữ liệu nạp bằng API sau khi đăng nhập), nhưng vẫn **không cache** để không giữ bản cũ
  và để AC6 đúng theo chữ.

### 3.2 Trang `public/offline/index.html`
Tĩnh, tự chứa (CSS inline, không JS, không gọi mạng): tiêu đề "Mất kết nối", câu "Kiểm tra mạng rồi mở lại app",
`<meta name="robots" content="noindex">`, `<meta name="theme-color" content="#FBFBFC">`. Không tên người, không số liệu.

### 3.3 Đăng xuất xoá cache (AC6)
- Thêm `clearAppCaches()` ở `features/pwa/registerServiceWorker.ts`: `caches.keys()` → xoá **mọi** kho của origin ERP
  (origin này không có kho nào khác hợp lệ), rồi `navigator.serviceWorker.controller?.postMessage({ type: "erp-reprecache" })`
  để lấy lại 2 tệp tĩnh. Nuốt mọi lỗi, không chờ (không làm chậm đăng xuất), không chạy khi `caches` không có.
- Gọi trong **`endSession()`** (`features/auth/session.ts`) — đây là đường ra duy nhất của mọi kiểu kết thúc phiên
  (nút Đăng xuất, 401 hết hạn, đăng nhập lỗi giữa chừng), nên không sót nhánh nào. Không sửa `AuthProvider.logout`.
- Khoá `erp_install_prompt_v1` (nút X) và `erp_app_launched_v1` **giữ lại** sau đăng xuất (cờ kỹ thuật theo máy, không
  dữ liệu người dùng); `clearAllDrafts()` chỉ xoá tiền tố nháp nên không đụng.

### 3.4 Test chứng minh (bắt buộc trong lô)
**Unit (vitest, `environment: node`):**
- `features/pwa/serviceWorker.test.ts`: đọc `public/sw.js` bằng `fs`, chạy trong `new Function(...)` với `self`, `caches`,
  `fetch`, `Request`, `Response` giả. Ca:
  1. `install` gọi `addAll` đúng 2 URL `PRECACHE`, tên kho `erp-offline-v1`.
  2. `fetch` không gọi `respondWith` với: GET `mode: "cors"` tới `https://cangca-api…run.app/api/inventory/batches/` có
     header `Authorization: Token test`; `POST` cùng origin; GET `/_next/static/x.js` (`mode: "no-cors"`); điều hướng
     `/api/x`; điều hướng khác origin.
  3. Điều hướng `/orders/` có mạng → trả phản hồi mạng; không kho nào bị ghi (`put`/`add` không được gọi ngoài `install`).
  4. Mạng lỗi → trả `/offline/` trong kho; kho rỗng → 503 HTML có "Mất kết nối".
  5. `message` `erp-reprecache` chỉ `addAll(PRECACHE)`; tin `{ type: "erp-reprecache", urls: ["/orders/"] }` vẫn chỉ 2 URL
     cố định; tin loại khác không làm gì.
  6. Quét nguồn: không có `.put(`, `Authorization`, `importScripts`, `http://`, `https://`.
- `features/pwa/appCache.test.ts` (hoặc trong file test của `registerServiceWorker`): `clearAppCaches` xoá mọi khoá trả
  về từ `caches.keys()` và gửi `erp-reprecache`; không ném lỗi khi thiếu `caches`/`serviceWorker`.
- `features/auth/session.test.ts` (đã có): thêm ca `endSession()` gọi `clearAppCaches` (mock module).
- `features/pwa/config.test.ts`: `off`/`staging`/`production`/giá trị lạ → đúng `MANIFEST_HREF`, `APP_SHORT_NAME`.
- `features/install-prompt/promptRules.test.ts`: bảng luật §4.2.

**Kiểm bản build `scripts/check-pwa-build.mjs --mode off|staging|production [--kill-switch]`** (chép Shop, đổi hợp đồng):
- `out/sw.js` có `PRECACHE` đúng `["/offline/", "/brand/icon-192.png"]` (so chuỗi mảng), tiền tố `erp-`, không có
  `.put(`, `Authorization`, `importScripts`, `cangca`; bản gỡ khẩn: có `unregister()`, không `fetch` listener, xoá `erp-*`.
- `out/offline/index.html`: có "Mất kết nối", noindex, không `<script`.
- Hai manifest: JSON hợp lệ, đúng bảng §2 (tên, `short_name` ≤ 12, màu từng bản khác nhau, `start_url`/`scope`/`display`,
  3 icon có tệp thật trong `out/brand/`).
- `out/index.html` và `out/login/index.html`: mode bật có `<link rel="manifest">` đúng bản + `apple-mobile-web-app-title`;
  `off` thì không có.
- `out/install-app/index.html` tồn tại, có noindex.
- `firebase.json` và `firebase.staging.json`: CSP chứa `manifest-src 'self'` và `worker-src 'self' blob:`, các chỉ thị
  còn lại **khớp nguyên văn** chuỗi CSP hiện tại (chống nới thêm, AC7); có header no-cache cho `/sw.js`.
- Không chứa `cangca` trong `sw.js`, `offline/`, manifest (giữ luật Shop).

## 4. Thanh "Cài đặt" và trang `/install-app/`

### 4.1 Vị trí
- **Khung quản lý:** trong `Shell.tsx`, phần tử đầu của `.center`, **trên `Topbar`** (cột phải, không đè menu trái).
  `.center` đã là cột flex `min-height:0` trong `.app` cao `100dvh`, thanh chiếm chiều cao cố định `--h-install-bar`
  (44 px), `main.content` co lại — không cần sửa chiều cao `.app`.
- **Trước đăng nhập:** đầu `LoginScreen` (trên logo), cùng component. Không thêm vào `/set-password/`, `/no-role/`.
- **Trang in** `/print/label/`, `/print/pick-sheet/` nằm ngoài `Shell` nên không có thanh; `promptRules` vẫn chặn
  `"/print/"` phòng khi gắn nhầm, và `globals.css` thêm `@media print { .install-bar { display: none } }`.
- Không thêm mục menu, không đổi `nav.ts`, `Sidebar`, `AvatarMenu` (AC7).

### 4.2 Luật hiện (`promptRules.shouldShow`, hàm thuần)
1. `!pwaEnabled || standalone || installed` → ẩn.
2. `dismissed_at` có giá trị → ẩn (**nhớ mãi theo máy**, `localStorage` `erp_install_prompt_v1`; bấm X ghi
   `dismissed_at = Date.now()`; đưa tiêu điểm về `#main`).
3. Đường dẫn bắt đầu `/install-app/` hoặc `/print/` → ẩn.
4. Theo nền tảng: có sự kiện `beforeinstallprompt` (Chrome/Edge Android **và máy tính**) → `native_install` (nút "Cài đặt"
   gọi `prompt()`; đồng ý → `installed = true`); iPhone/iPad, Android không có sự kiện → `guide_link` (nút "Cài đặt" đi
   `/install-app/`); **máy tính không có sự kiện** (Firefox, Safari Mac) → `guide_text` (không có nút "Cài đặt", chỉ liên kết
   "Xem cách cài" tới `/install-app/`).

Khác Shop: Shop ẩn trên máy tính và ẩn 7 ngày; ERP hiện trên máy tính (AC3) và nhớ X mãi (AC5).

### 4.3 Trang `/install-app/`
- `app/install-app/page.tsx` ở **gốc `app/`**, ngoài nhóm `(console)` → không qua `ConsoleGate`, mở được khi chưa đăng
  nhập (AC4). Không gọi `useAuth` để chặn; có nút "Về trang quản lý" trỏ `/`.
- 2 thẻ WAI-ARIA "iPhone (Safari)" và "Android (Chrome)", mở sẵn theo `resolveDefaultInstallTab` (Android → android,
  còn lại → ios). Thẻ Android có nút "Cài đặt" một chạm khi có sự kiện cài.
- Máy tính: thêm một dòng trên 2 thẻ: "Trên máy tính: mở bằng Chrome hoặc Edge, bấm biểu tượng cài ở thanh địa chỉ."
- Đang chạy trong app (`standalone`) → báo "Bạn đang mở trong app"; cờ `off` → báo "Chưa bật cài app ở bản này".
- Metadata: `title` "Cài app Cá Về Quản lý", `robots` noindex (layout gốc đã noindex).

## 5. CSP Firebase ERP

CSP hiện tại đã có `default-src 'self'` (manifest đã được phép ngầm) và `worker-src 'self' blob:` (cho Web Worker AI).
Đổi tối thiểu, cả `firebase.json` và `firebase.staging.json`: **chèn đúng một chỉ thị `manifest-src 'self'`** ngay sau
`font-src 'self' data:;`. `worker-src` giữ nguyên, `connect-src` giữ nguyên (lớp nền không gọi thêm origin nào). Không
thêm gì khác. Header Cache-Control cho `/sw.js`, `/offline/**`, `/*.webmanifest` như §2.

## 6. Rủi ro và cơ chế chặn

| Rủi ro | Chặn bằng | Test bắt lỗi |
|---|---|---|
| Lớp nền giữ phản hồi API có giá vốn / SĐT khách | `fetch` chỉ nhận điều hướng cùng origin; không `put` | unit §3.4 ca 2, 3, 6; `check-pwa-build` |
| Lớp nền đọc hoặc chép token | không chạm header, API khác origin đi thẳng | unit ca 2, quét nguồn `Authorization` |
| Người sau đăng nhập cùng máy thấy dữ liệu người trước | `endSession()` xoá mọi kho | `session.test.ts`, e2e kiểm `caches.keys()` |
| Cache HTML/JS cũ làm kẹt bản lỗi | không cache HTML/JS; `/sw.js` no-cache; `sw-kill.js` gỡ khẩn | `check-pwa-build --kill-switch` |
| Nới CSP | so nguyên văn CSP trong `check-pwa-build` | `check-pwa-build` |
| Lưu dữ liệu người dùng vào localStorage | chỉ `dismissed_at`, `installed`, cờ đã mở app | unit `installStorage` |
| Bản thử bị nhầm bản thật | tên "(thử)", màu cam, `check-pwa-build --mode staging` | `check-pwa-build` |

## 7. Lô giao việc

Một lô **E1** cho `fe-dev` (chi tiết, phạm vi file, lệnh kiểm chứng, ca e2e ở `02c-giao-viec.md`). Không có BE.

## 8. Câu hỏi kỹ thuật

- 🟡 (em đã chọn, Duy đổi được bằng một hằng số) Bấm X **nhớ mãi** trên máy, vì nhân viên mở ERP hằng ngày, 7 ngày như
  Shop sẽ hiện lại phiền. Muốn hiện lại thì mở `/install-app/` trực tiếp.
- 🟡 Icon app ERP dùng chung logo Cá Về với Shop; trên màn hình chính phân biệt bằng tên "CV Quản lý". Muốn icon riêng
  (ví dụ nền tối) thì là việc `mkt-brand` sau, không chặn lô.
- 🟡 Production ERP chỉ bật `NEXT_PUBLIC_PWA_MODE=production` khi Duy duyệt lên thật; nếu cần lên production một thay
  đổi ERP khác trước đó thì build vắng cờ (`--mode off`) như cũ.
- Không có câu 🔴.
