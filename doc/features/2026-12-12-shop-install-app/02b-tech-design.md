# Cài Shop Cá Về lên màn hình điện thoại — Thiết kế kỹ thuật

```mermaid
flowchart TD
  A["Khách mở Shop trên điện thoại"] --> B{"Bản build có bật cài app?"}
  B -- "chưa bật (production mặc định)" --> W["Shop chạy như web thường, gỡ lớp chạy nền cũ nếu có"]
  B -- "bật (staging)" --> C["Trang có tệp mô tả app, biểu tượng, đăng ký lớp chạy nền"]
  C --> D{"Khách mở trang khi nào?"}
  D -- "có mạng" --> E["Luôn lấy trang mới từ máy chủ, không giữ trang cũ"]
  D -- "mất mạng" --> F["Hiện trang mất mạng, không hiện giá hay hàng cũ"]
  E --> G{"Đang dùng trình duyệt gì?"}
  G -- "Chrome Android" --> H["Dải gợi ý: Cài"]
  G -- "Safari iPhone" --> I["Dải gợi ý: Xem cách, hướng dẫn 3 bước"]
  G -- "Trong Zalo hoặc Facebook" --> J["Nhắc mở bằng trình duyệt"]
  G -- "máy tính hoặc không rõ" --> K["Không gợi ý"]
  E --> L["Khách đặt hàng và trả tiền ở cổng"]
  L --> M{"Quay về đâu?"}
  M -- "về app" --> N["Trang đơn tự kiểm lại trạng thái"]
  M -- "về trình duyệt khác" --> O["Tra đơn bằng mã đơn và SĐT, nhắc quay lại app"]
  N --> P{"Còn chờ tiền mà khách đã mở cổng?"}
  P -- "có" --> Q["Cảnh báo đừng trả lại, hỏi chắc trước khi mở cổng lần nữa"]
  P -- "không" --> R["Hiện đơn như web"]
  R --> S{"Duy duyệt bật trên production?"}
  S -- "có tên miền thật và logo Lộc" --> T["Build production với cờ bật"]
```

> Tech Lead · 2026-12-12 · Nguồn: `01-analysis.md` và `02-stories.md` (**ĐÃ DUYỆT**, Duy 12/12) · Trạng thái: **CHỜ ĐIỀU PHỐI DUYỆT**
>
> Phạm vi: chỉ `frontend/` (Shop). Không backend, không API mới, không migration, không thư viện mới, không bên thứ ba.
> Mọi API của Next.js và trình duyệt nêu dưới đây đã đối chiếu nguồn `frontend/node_modules/next` bản **15.5.29**
> (`npm ci` sạch trong worktree), ghi ở mục 12.

## 0. Tóm tắt quyết định kỹ thuật

| # | Chốt | Lý do ngắn |
|---|---|---|
| T1 | Một cờ build **`NEXT_PUBLIC_PWA_MODE`** = `off` (mặc định, vắng cờ hay giá trị lạ đều là `off`) · `staging` · `production` | Một chỗ bật/tắt, production không truyền cờ là tắt (S1-AC6, Q1/Q2) |
| T2 | Tệp mô tả app là **2 tệp tĩnh** trong `frontend/public/`: `manifest.webmanifest` (production) và `manifest.staging.webmanifest` (staging). Layout chọn tệp theo cờ qua `metadata.manifest` | Static export phục vụ thẳng `public/`; **không dùng `app/manifest.ts`** vì quy ước đó luôn tự chèn `<link rel="manifest">`, không tắt được theo cờ |
| T3 | Lớp chạy nền **viết tay** ở `frontend/public/sw.js`, không thư viện | Việc của nó rất nhỏ (1 trang mất mạng + 1 ảnh). Thêm Workbox/next-pwa là thêm package, thêm bề mặt rủi ro kẹt bản cũ |
| T4 | Lớp chạy nền **chỉ xử lý điều hướng trang** (mở trang), lấy mạng trước với `cache: "no-cache"`, lỗi mạng mới trả trang mất mạng. **Không giữ HTML, không giữ JS, không giữ API.** Danh sách được lưu đúng 2 mục: `/offline/` và `/icons/icon-192.png` | Đáp BR-BH-33 bằng cách gần như không lưu gì; bản mới tự có ngay lần mở kế tiếp (S3) vì HTML luôn từ mạng; chunk JS đã có cache trình duyệt 1 năm `immutable` |
| T5 | Trang mất mạng là **HTML tĩnh tự đủ** `public/offline/index.html` (CSS và một dòng JS nội tuyến), không dùng chunk Next | Chunk Next không được lưu nên trang React không chạy được khi mất mạng; tên thư mục để tránh `cleanUrls` chuyển hướng `/offline.html` |
| T6 | **Gỡ khẩn 2 lớp**: (a) build với cờ `off` → trang tự huỷ đăng ký lớp chạy nền và xoá bộ nhớ đệm; (b) thay `public/sw.js` bằng bản tự huỷ `frontend/scripts/sw-kill.js` | (b) chạy được cả khi JS trang hỏng (trình duyệt tự kiểm `sw.js` mới mỗi lần mở trang) |
| T7 | Gợi ý cài: component trong `frontend/features/install-prompt/`, gắn vào `ShopFrame`, **chỉ hiện ở danh sách trang cho phép** (`/`, `/shop/`, `/blog/`, `/about/`) hoặc khi trang đơn báo "đã trả xong" | Cách "danh sách cho phép" tự đáp luật nơi cấm của BR-BH-34 |
| T8 | S7: thêm 3 lớp chống trả hai lần ở trang đơn, **chỉ dùng dữ liệu máy chủ đã có** (`payment_pending_since`): kiểm lại khi khách quay về app; cảnh báo + hỏi chắc trước khi mở cổng lần nữa; nhắc "quay lại app" khi đang ở trình duyệt | Không đổi API, không đổi chỗ lưu mã tra đơn (giữ quyết định sessionStorage ở 02b cũ §1.7) |
| T9 | S8 (ảnh, Could): **không làm đợt này** | Ảnh nằm ở `storage.googleapis.com` (khác nguồn) → lưu vào bộ nhớ đệm là phản hồi "mờ", Chrome tính mỗi ảnh ~7 MB hạn mức, không giới hạn 100 ảnh được; ảnh đã có cache trình duyệt dài hạn lúc tải lên. Xem mục 7 |
| T10 | Chia 3 worker FE theo bộ file không trùng; có **bước 0** để FE-A làm trước 2 tệp hợp đồng dùng chung | Mục 9 |

## 1. Hiện trạng đã đọc (không suy từ tài liệu)

| Điểm | Ở đâu | Ý nghĩa |
|---|---|---|
| Next **15.5.29**, `output: "export"`, `trailingSlash: true`, `images.unoptimized` | `frontend/package.json`, `frontend/next.config.mjs:5-7` | Mọi tệp app là tệp tĩnh; route `/x/` xuất ra `out/x/index.html` |
| Không có `frontend/public/` | `ls frontend` | Worker biểu tượng đang tạo `public/icons/`; các tệp khác của việc này đặt cạnh |
| Layout chỉ có `title`, `description`, chưa `viewport` | `frontend/app/layout.tsx:18-25` | Thêm `manifest`, `icons`, `appleWebApp`, `viewport.themeColor` |
| CSP: `default-src 'self'`, `script-src 'self' 'unsafe-inline'`, `img-src 'self' data: blob: https://storage.googleapis.com`, `worker-src 'self' blob:`, không có `manifest-src` | `frontend/firebase.json:18`, `firebase.staging.json:18` | `manifest-src` rơi về `default-src 'self'` → tệp mô tả cùng nguồn đủ; `worker-src 'self'` đủ cho `/sw.js`; JS nội tuyến của trang mất mạng được phép. **Không cần nới CSP** |
| `cleanUrls: true`, `trailingSlash: true` | `firebase.json:10-11` | `/offline.html` sẽ bị chuyển hướng 301 → không dùng tên đó (T5). URL quay về từ cổng không có `/` cuối (`/shop/orders?code=…`) → Firebase chuyển hướng sang `/shop/orders/?code=…`, lớp chạy nền phải để chuyển hướng đi đúng (mục 3.3) |
| Cache: chỉ `/_next/static/**` có `max-age=31536000, immutable` | `firebase.json:41-48` | Chunk JS đã được trình duyệt giữ, lớp chạy nền không cần giữ lại |
| API gọi khác nguồn tới `cangca-api-*.run.app`, `cache: "no-store"` | `frontend/lib/api.ts:29-39` | Lớp chạy nền bỏ qua mọi yêu cầu khác nguồn. **Lưu ý lô 2 `toi-uu-chi-phi`** dự tính đưa một số GET công khai về cùng nguồn qua `rewrites` `/api/...` → lớp chạy nền phải bỏ qua cả `/api/` cùng nguồn (mục 3.3) |
| Thanh toán: dựng form ẩn POST sang `session.checkout_url` của SePay | `frontend/features/checkout/gateway.ts:9-27` | Trong app đã cài, trang cổng khác nguồn mở ở khung trình duyệt riêng (mục 6) |
| URL quay về: `SHOP_BASE_URL/shop/orders?code=<mã>&result=success|cancel|error` | `backend/apps/sales/payments/checkout.py:63-76` | Quay về trang đơn trong phạm vi app `/` |
| Mỗi lần mở cổng là một hoá đơn mới: lần 2 trở đi thêm hậu tố `-<n>` | `checkout.py:125-130`, `services.py:335-347` | **Có thể trả hai lần** cho cùng đơn nếu khách mở cổng lần nữa trước khi tiền lần 1 về; máy chủ ghi tiền thừa theo BR-TT-10 để hoàn tay. Đây là rủi ro S7 cần chặn ở FE |
| Máy chủ ghi `payment_started_at` khi mở cổng, tra đơn trả `payment_pending_since` | `services.py:335-347`, `backend/apps/sales/orders/shop_api.py:268`, `frontend/lib/types.ts:222` | Mốc "khách đã mở cổng" có sẵn ở máy chủ, đọc được **cả khi bộ nhớ trình duyệt khác** → nền của T8 |
| Mã tra đơn ở `sessionStorage` khoá `cangcaloc_order_tokens_v1`, tối đa 5, không lên URL, cố ý **không** có "đơn gần đây" ở `localStorage` | `frontend/features/checkout/lookupToken.ts:1-8` | Quyết định cũ, **không lật**: app đã cài không chuyển mã tra đơn sang `localStorage` |
| Trang đơn: `pay()` mở cổng, `refresh()` tra lại bằng mã tra đơn, bảng màn `screenFor` | `frontend/features/checkout/components/OrderScreen.tsx:232-299`, `frontend/features/checkout/orderState.ts:60-90` | S7 chỉ thêm vào đây, không đổi bảng màn |
| e2e build Shop một lần với `NEXT_PUBLIC_API_BASE` + `USE_MOCK=0`, server tĩnh Python | `frontend/e2e/run_shop_e2e.py:45,161-165` | Thêm cờ `NEXT_PUBLIC_PWA_MODE=staging` để mọi bộ e2e chạy **có** lớp chạy nền (bắt hồi quy) |
| Test thuần TS chạy bằng `node scripts/test-*.mjs` (transpile bằng `typescript`) | `frontend/scripts/test-order-state.mjs:1-20` | Logic gợi ý cài và chống trả hai lần viết thành hàm thuần để test kiểu này |
| `tsconfig` chỉ gồm `**/*.ts`, `**/*.tsx` | `frontend/tsconfig.json:25` | `public/sw.js`, `scripts/sw-kill.js` không bị `tsc` kiểm; tự kiểm bằng `node --check` |

## 2. Tệp mô tả app (S1)

### 2.1 Cờ môi trường

Tệp hợp đồng `frontend/features/pwa/config.ts` (FE-A, **bước 0**), đọc cờ ở **một chỗ duy nhất**:

```ts
// Cờ cài app (shop-install-app S1-AC6). Đọc lúc build; vắng cờ hoặc giá trị lạ đều là "off".
export type PwaMode = "off" | "staging" | "production";

function readMode(): PwaMode {
  const v = process.env.NEXT_PUBLIC_PWA_MODE; // phải viết nguyên văn để Next thay giá trị lúc build
  return v === "staging" || v === "production" ? v : "off";
}

export const PWA_MODE: PwaMode = readMode();
export const PWA_ENABLED = PWA_MODE !== "off";
export const MANIFEST_HREF: string | null =
  PWA_MODE === "staging" ? "/manifest.staging.webmanifest" : PWA_MODE === "production" ? "/manifest.webmanifest" : null;
export const APP_SHORT_NAME = PWA_MODE === "staging" ? "Cá Về (thử)" : "Cá Về";
```

Lệnh build (FE-A cập nhật `doc/ops/moi-truong.md` mục Deploy Shop):

```bash
# staging: bật cài app
NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=https://cangca-api-staging-675411800433.asia-southeast1.run.app NEXT_PUBLIC_PWA_MODE=staging npm run build
# production: KHÔNG truyền cờ cho tới khi Duy duyệt (có tên miền thật + logo Lộc). Khi duyệt: thêm NEXT_PUBLIC_PWA_MODE=production
NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=https://cangca-api-675411800433.asia-southeast1.run.app npm run build
```

### 2.2 Nội dung tệp

`frontend/public/manifest.webmanifest` (production):

```json
{
  "id": "/",
  "name": "Cá Về — Hải sản cấp đông",
  "short_name": "Cá Về",
  "description": "Đặt hải sản cấp đông theo kg, thanh toán quét mã QR, giao tận nhà.",
  "lang": "vi",
  "dir": "ltr",
  "start_url": "/",
  "scope": "/",
  "display": "standalone",
  "background_color": "#FFFFFF",
  "theme_color": "#1F66D1",
  "icons": [
    { "src": "/icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any" },
    { "src": "/icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any" },
    { "src": "/icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable" }
  ]
}
```

`frontend/public/manifest.staging.webmanifest`: giống hệt, chỉ khác `"name": "Cá Về (thử) — Hải sản cấp đông"` và
`"short_name": "Cá Về (thử)"` (11 ký tự, ≤ 12, S1-AC5). Hai tệp **không** chứa chữ `cangca`, "Lộc".

Không đặt `orientation` (để iPad xoay được), không `screenshots`, không `shortcuts`, không `related_applications`
(không có app gốc). `start_url` là `/` trơn, **không** gắn tham số đếm lượt (không đo lượt cài, Q13).

### 2.3 Khai trong layout (`frontend/app/layout.tsx`, FE-A)

```ts
import type { Metadata, Viewport } from "next";
import { APP_SHORT_NAME, MANIFEST_HREF, PWA_ENABLED } from "@/features/pwa/config";
import PwaRegister from "@/features/pwa/PwaRegister";

export const metadata: Metadata = {
  title: { /* giữ nguyên */ },
  description: "…giữ nguyên…",
  ...(PWA_ENABLED
    ? {
        manifest: MANIFEST_HREF,
        icons: {
          icon: [
            { url: "/icons/favicon.ico", sizes: "any" },
            { url: "/icons/favicon.svg", type: "image/svg+xml" },
          ],
          apple: [{ url: "/icons/apple-touch-icon.png", sizes: "180x180" }],
        },
        appleWebApp: { capable: true, title: APP_SHORT_NAME, statusBarStyle: "default" },
      }
    : {}),
};

export const viewport: Viewport = { themeColor: "#1F66D1" };
// <body> … thêm <PwaRegister /> cạnh {children}, trong CartProvider hay ngoài đều được (không dùng context).
```

- `viewport.themeColor` luôn bật (vô hại, có lợi cho thanh trình duyệt), các mục còn lại chỉ khi cờ bật.
- Next 15.5 xuất `appleWebApp.capable` thành `<meta name="mobile-web-app-capable">`, **không** còn
  `apple-mobile-web-app-capable` (đã đọc nguồn, mục 12). iPhone đọc `display: standalone` từ tệp mô tả. Nếu spike (mục 6.4)
  thấy iPhone mở từ biểu tượng vẫn có thanh Safari, FE-A thêm
  `other: { "apple-mobile-web-app-capable": "yes" }` vào cùng khối có cờ.
- **Favicon khi cờ tắt**: production chưa có favicon như hiện nay (không đổi hành vi). Xem câu hỏi 🟡 TQ1.
- `statusBarStyle: "default"` (chữ đen nền trắng): `black-translucent` làm nội dung tràn dưới tai thỏ, phải sửa
  khoảng cách header, không đáng cho V1.

## 3. Lớp chạy nền (S1, S2, S3)

### 3.1 Đăng ký (`frontend/features/pwa/PwaRegister.tsx` + `registerServiceWorker.ts`, FE-A)

```ts
// registerServiceWorker.ts — chỉ chạy trên trình duyệt, mọi lỗi nuốt im lặng (S1-AC8).
const CACHE_PREFIX = "shop-"; // khớp tên cache trong public/sw.js

export function registerServiceWorker(): void {
  if (typeof window === "undefined" || !("serviceWorker" in navigator)) return;
  const run = () => {
    navigator.serviceWorker.register("/sw.js", { scope: "/", updateViaCache: "none" }).catch(() => {});
  };
  if (document.readyState === "complete") run();
  else window.addEventListener("load", run, { once: true });
}

/** Cờ tắt: gỡ mọi lớp chạy nền của Shop và xoá cache của nó (gỡ khẩn lớp a, S3-AC4). */
export function removeServiceWorkers(): void {
  if (typeof window === "undefined" || !("serviceWorker" in navigator)) return;
  navigator.serviceWorker.getRegistrations()
    .then((regs) => Promise.all(regs.map((r) => r.unregister())))
    .catch(() => {});
  if ("caches" in window) {
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith(CACHE_PREFIX)).map((k) => caches.delete(k))))
      .catch(() => {});
  }
}
```

`PwaRegister` là client component trả `null`, trong `useEffect([])`: `PWA_ENABLED ? registerServiceWorker() :
removeServiceWorkers()`; nếu `isStandalone()` thì gọi `rememberStandaloneLaunch()` (mục 5.1). Không in console, không
gửi mạng nào ngoài `GET /sw.js` của chính trình duyệt.

`updateViaCache: "none"` cộng header `Cache-Control: no-cache` (mục 4) bảo đảm trình duyệt luôn hỏi lại `/sw.js`.

### 3.2 Danh sách cho phép lưu (BR-BH-33)

| Được lưu (đúng 2 mục, nạp lúc cài lớp chạy nền) | Lý do |
|---|---|
| `/offline/` (HTML tĩnh tự đủ, không dữ liệu) | Màn mất mạng S2 |
| `/icons/icon-192.png` | Logo trên màn mất mạng |

**Mọi thứ khác không qua bộ nhớ đệm của lớp chạy nền**: HTML các trang, `/_next/static/**`, phông, ảnh sản phẩm,
mọi `/api/` (cùng nguồn hay khác nguồn), trang đơn, checkout, tra đơn, mã giảm giá, gợi ý địa chỉ, tệp mô tả app,
`/sw.js`. Không có "lưu tất rồi loại trừ". Không có hàng đợi gửi lại (không Background Sync).

### 3.3 Nội dung `frontend/public/sw.js` (FE-A viết theo đúng khung này)

```js
// Lớp chạy nền Shop Cá Về (shop-install-app S1–S3). Viết tay, không thư viện.
// Chỉ lưu 2 tệp trong PRECACHE. Không lưu HTML, JS, API, dữ liệu khách (BR-BH-33, bất biến 9).
// Đổi offline/index.html hoặc icon-192.png thì PHẢI tăng SW_VERSION, nếu không máy đã cài giữ bản cũ của 2 tệp đó.
const SW_VERSION = "1";
const OFFLINE_CACHE = `shop-offline-v${SW_VERSION}`;
const OFFLINE_URL = "/offline/";
const PRECACHE = [OFFLINE_URL, "/icons/icon-192.png"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(OFFLINE_CACHE)
      .then((cache) => cache.addAll(PRECACHE.map((url) => new Request(url, { cache: "reload" }))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith("shop-") && k !== OFFLINE_CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET" || req.mode !== "navigate") return; // chỉ điều hướng trang
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith("/api/")) return; // dành cho rewrites của lô toi-uu-chi-phi
  event.respondWith(
    // no-cache: luôn hỏi lại máy chủ (ETag), không lấy HTML cũ trong cache trình duyệt -> bản mới ngay lần mở này.
    // new Request(req, {...}) đổi mode navigate -> same-origin nhưng GIỮ redirect "manual", nên chuyển hướng
    // /shop/orders?code= -> /shop/orders/?code= của Firebase vẫn đi đúng.
    fetch(new Request(req, { cache: "no-cache" })).catch(() =>
      caches.match(OFFLINE_URL).then((res) => res || Response.error())
    )
  );
});
```

Ghi chú bắt buộc cho FE-A:
- **Không** gọi `clients.navigate`/`location.reload` từ lớp chạy nền, **không** gửi `postMessage` "có bản mới". Vì HTML
  luôn lấy từ mạng, khách có bản mới ngay lần mở kế tiếp (S3-AC2 đạt ở lần 1), và không bao giờ bị tải lại giữa checkout
  hay trang đơn (S3-AC3 đạt theo thiết kế). `skipWaiting` + `clients.claim` an toàn vì lớp chạy nền không giữ trạng thái trang.
- `cache.addAll` lỗi (thiếu `icon-192.png`) thì lớp chạy nền không cài được → Shop chạy như web thường. Đây là kiểu hỏng an
  toàn, nhưng FE-A phải kiểm build có đủ tệp (`check-pwa-build.mjs`, mục 3.6).
- Kiểm bắt buộc: điều hướng tới URL **không có `/` cuối** khi lớp chạy nền đang điều khiển (trên staging:
  `https://cangca-loc-staging.web.app/shop/orders?code=TEST`) phải vào đúng `/shop/orders/?code=TEST`, không lỗi
  "redirected response". Nếu trình duyệt nào lỗi, đổi dòng fetch thành `fetch(req)` (mất `no-cache`, chấp nhận cache HTML
  mặc định của Firebase) và ghi "Lệch thiết kế" ở 03-dev-notes.
- Kiểm cú pháp: `node --check public/sw.js` và `node --check scripts/sw-kill.js`.

### 3.4 Màn mất mạng (`frontend/public/offline/index.html`, FE-A)

- Một tệp HTML `lang="vi"`, `<meta name="viewport" content="width=device-width, initial-scale=1">`,
  `<meta name="robots" content="noindex">`, `<title>Không có mạng | Cá Về</title>`, CSS nội tuyến dùng token
  `DESIGN.md` (nền `#FFFFFF`, chữ, nút `accent #1F66D1`), bố cục theo `A6-Offline`/`ErrorState`
  (`doc/design/shop/COMPONENTS.md:2122`) và 02a của UX nếu có.
- Nội dung: logo `/icons/icon-192.png`, tiêu đề "Bạn đang không có mạng", câu "Kiểm tra wifi hoặc 4G rồi thử lại. Giá và
  hàng còn sẽ hiện khi có mạng.", nút "Thử lại" (`<button type="button">`, `onclick="location.reload()"`), và tự tải lại khi
  sự kiện `online` bắn (`addEventListener("online", …)`). Phông hệ thống (không tải Inter).
- **Không** có tên hàng, giá, mức tồn, ảnh danh mục, mã đơn. Không gọi API.
- Vì lớp chạy nền trả tệp này **tại URL khách đang mở**, "Thử lại" tải lại đúng trang đó (S2-AC2).
- Không có trang Next nào ở `app/offline/` (tránh trùng đường).

### 3.5 Hành vi theo AC

| AC | Cơ chế |
|---|---|
| S2-AC1, S2-AC4 | Mất mạng → điều hướng lỗi → `/offline/`. Kể cả bấm link trong trang: router Next tải `index.txt` thất bại thì tự điều hướng cứng → vào lớp chạy nền → `/offline/` |
| S2-AC3 | Cache Storage chỉ có `shop-offline-v1` với 2 mục |
| S2-AC5 | Không động vào: lỗi `fetch` API vẫn ra Dialog lỗi mạng hiện có, mã chống đặt trùng `requestId.ts` giữ nguyên, không Background Sync |
| S2-AC6, S2-AC7 | Khoá lưu máy mới chỉ là cờ kỹ thuật (mục 5.2); không yêu cầu nào ra ngoài nguồn Shop + API |
| S3-AC2, S3-AC3, S3-AC5 | HTML luôn từ mạng; chunk JS cũ vẫn trong cache trình duyệt; không tự tải lại |
| S3-AC4 | Gỡ khẩn, mục 3.7 |

### 3.6 Kiểm bản build (`frontend/scripts/check-pwa-build.mjs`, FE-A)

`node scripts/check-pwa-build.mjs --mode off|staging|production` đọc `out/`:
- `off`: `out/index.html` **không** có `rel="manifest"`, không `apple-touch-icon`; có `theme-color`.
- `staging`/`production`: `out/index.html` có `<link rel="manifest" href="/manifest.staging.webmanifest">` (hoặc bản
  production); tệp mô tả đọc được JSON, đúng `start_url`/`scope` `/`, `display` `standalone`, `short_name` đúng môi
  trường ≤ 12 ký tự; tồn tại `out/sw.js`, `out/offline/index.html`, 4 tệp biểu tượng trong mục 8.
- Mọi mode: `out/sw.js` và `out/offline/index.html` không chứa `cangca`; tệp mô tả không chứa `cangca`, `Lộc`.

### 3.7 Gỡ khẩn (BR-BH-35, S3-AC4, S3-AC6)

Bản tự huỷ `frontend/scripts/sw-kill.js` (FE-A viết sẵn, **không** nằm trong `public/` cho tới khi cần):

```js
// Bản gỡ khẩn lớp chạy nền Shop. Chép đè lên public/sw.js khi cần gỡ (runbook doc/ops/shop-app-go-khan.md).
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith("shop-")).map((k) => caches.delete(k))))
      .then(() => self.registration.unregister())
  );
});
// Không có fetch handler: mọi yêu cầu đi thẳng mạng ngay khi bản này chạy.
```

Runbook mới `doc/ops/shop-app-go-khan.md` (FE-A viết, có sơ đồ Mermaid đầu tệp):
1. Khi nào gỡ: Shop trắng trang hoặc lỗi chỉ xảy ra ở máy đã cài, nghi do lớp chạy nền.
2. Lệnh (từ worktree của lô sửa, trên nhánh tách `origin/main`):
   `cp frontend/scripts/sw-kill.js frontend/public/sw.js`, rồi build **không** truyền `NEXT_PUBLIC_PWA_MODE`
   (= `off`, lớp a), rồi `firebase deploy --only hosting --config firebase.staging.json --project keolai-63ec1`
   (staging trước; production theo luật deploy, cần Duy duyệt).
3. Kiểm đã gỡ: `curl -s https://<site>/sw.js | grep -c unregister` ra `1`; trên Chrome máy tính đã từng mở Shop:
   DevTools > Application > Service workers sau lần mở 1 thấy "deleted"/trống, lần mở 2 không còn; Cache Storage trống.
4. Khi sửa xong: `git checkout` lại `public/sw.js` bản thường, **tăng `SW_VERSION`**, build với cờ bật như cũ.
5. Không cần khách làm gì. Ghi nhật ký vào `doc/ops/moi-truong.md` như mọi lần deploy.

## 4. Header Firebase (`frontend/firebase.json`, `frontend/firebase.staging.json`)

Thêm **4 khối** sau khối `/_next/static/**` hiện có, giống hệt ở cả hai tệp. **4 khối này thuộc `shop-install-app`**;
lô 2 của `toi-uu-chi-phi` (cache CDN, `rewrites` `/api/...`) khi gộp sau phải giữ nguyên 4 khối và không đặt
`Cache-Control` dài cho các `source` này:

```json
{
  "source": "/sw.js",
  "headers": [{ "key": "Cache-Control", "value": "no-cache, max-age=0" }]
},
{
  "source": "/*.webmanifest",
  "headers": [
    { "key": "Cache-Control", "value": "no-cache, max-age=0" },
    { "key": "Content-Type", "value": "application/manifest+json; charset=utf-8" }
  ]
},
{
  "source": "/offline/**",
  "headers": [{ "key": "Cache-Control", "value": "no-cache, max-age=0" }]
},
{
  "source": "/icons/**",
  "headers": [{ "key": "Cache-Control", "value": "public, max-age=86400" }]
}
```

- Biểu tượng giữ 1 ngày (không `immutable`): khi thay logo Lộc cùng tên tệp, sau tối đa 1 ngày trình duyệt lấy bản mới.
- **CSP giữ nguyên** (mục 1). Không thêm `Service-Worker-Allowed` (phạm vi `/` trùng thư mục của `sw.js`).
- Không chạm khối `**` (CSP, `X-Robots-Tag` staging) → S1-AC9 giữ `noindex` trên staging.
- Sau deploy staging, điều phối kiểm: `curl -sI https://cangca-loc-staging.web.app/sw.js | grep -i cache-control`,
  tương tự `/manifest.staging.webmanifest`, `/offline/`, `/icons/icon-192.png`. Nếu glob `/offline/**` không khớp
  `/offline/` thì đổi thành `/offline{,/**}` (ghi "Lệch thiết kế").

## 5. Gợi ý cài, hướng dẫn iPhone, nhắc mở trình duyệt (S4, S5, S6)

### 5.1 Tệp hợp đồng nhận diện chế độ app (`frontend/features/pwa/displayMode.ts`, FE-A, **bước 0**)

```ts
// Nhận diện app đã cài (shop-install-app S4–S7). Chỉ đọc trình duyệt; khoá lưu là cờ kỹ thuật, không dữ liệu khách.
const APP_LAUNCHED_KEY = "shop_app_launched_v1";

export function isStandalone(): boolean {
  if (typeof window === "undefined") return false;
  try {
    if (window.matchMedia?.("(display-mode: standalone)").matches) return true;
  } catch {
    // bỏ qua
  }
  return (window.navigator as Navigator & { standalone?: boolean }).standalone === true;
}

export function isIOS(
  ua: string = typeof navigator === "undefined" ? "" : navigator.userAgent,
  maxTouchPoints: number = typeof navigator === "undefined" ? 0 : navigator.maxTouchPoints
): boolean {
  // iPadOS 13+ báo "Macintosh" nhưng có cảm ứng.
  return /iPhone|iPad|iPod/i.test(ua) || (/Macintosh/i.test(ua) && maxTouchPoints > 1);
}

/** Gọi khi trang đang chạy trong app đã cài (PwaRegister). */
export function rememberStandaloneLaunch(): void {
  try {
    window.localStorage.setItem(APP_LAUNCHED_KEY, "1");
  } catch {
    // bỏ qua
  }
}

/** Máy này (cùng bộ nhớ trình duyệt) từng mở Shop từ biểu tượng. iPhone: app và Safari khác bộ nhớ nên thường là false ở Safari. */
export function hasLaunchedAsApp(): boolean {
  try {
    return window.localStorage.getItem(APP_LAUNCHED_KEY) === "1";
  } catch {
    return false;
  }
}
```

### 5.2 Khoá lưu máy (chỉ cờ kỹ thuật, tiếng Anh)

| Khoá | Nơi | Giá trị | Chủ |
|---|---|---|---|
| `shop_app_launched_v1` | localStorage | `"1"` | FE-A (`displayMode.ts`) |
| `shop_install_prompt_v1` | localStorage | `{"visits": 2, "dismissed_at": 1765500000000, "installed": false}` (`dismissed_at` là epoch ms hoặc `null`) | FE-B |
| `shop_install_visit_v1` | sessionStorage | `"1"` (đánh dấu phiên này đã được đếm) | FE-B |

Không gửi server, không có tên, SĐT, địa chỉ, mã đơn (S2-AC6, S4-AC9).

### 5.3 Luật hiện (hàm thuần `frontend/features/install-prompt/promptRules.ts`, FE-B)

- **Lần mở**: mỗi phiên trình duyệt mới (chưa có `shop_install_visit_v1`) tăng `visits` một lần. "Lần mở thứ 2" là
  `visits >= 2`.
- **Nền tảng** (`browserDetect.ts`, hàm thuần nhận `ua`, `maxTouchPoints`):
  - `in_app`: chuỗi có `Zalo` · `FBAN` · `FBAV` · `FB_IAB` · `FBIOS` · `Messenger` · `Instagram` (không phân biệt hoa thường).
    Kiểm **trước** các loại khác.
  - `ios_safari`: `isIOS()` và không có `CriOS` · `FxiOS` · `EdgiOS` · `OPiOS` · `GSA` · `YaBrowser`.
  - `ios_other`: `isIOS()` còn lại.
  - `android`: có `Android`.
  - `desktop`: còn lại mà không có `Mobi`; `unknown`: mọi trường hợp khác.
- **Nút "Cài" Android** chỉ khi đã bắt được sự kiện `beforeinstallprompt` (`installEvent.ts`). Không có sự kiện (trình duyệt
  không hỗ trợ, ẩn danh, cờ tắt, đã cài) → không hiện (S4-AC7, UC-1 E1).
- `shouldShow(input)` trả `"android_install" | "ios_guide" | "ios_open_safari" | "in_app_hint" | null`, với
  `input = { platform, standalone, pwaEnabled, hasInstallEvent, visits, dismissedAt, installed, context, pathname, now }`:
  1. `!pwaEnabled` hoặc `standalone` hoặc `installed` → `null` (S4-AC7, S4-AC8, S5-AC5).
  2. `dismissedAt` và `now − dismissedAt < 30 ngày` → `null` (S4-AC5; ngày 29 ẩn, ngày 31 hiện). Hằng `DISMISS_DAYS = 30`.
  3. `context === "off"` → `null`. `context === "order_paid"` → bỏ qua luật lần mở và danh sách trang (S4-AC3).
     `context === "default"` → cần `visits >= 2` **và** `pathname` thuộc `ALLOWED_PATHS = ["/", "/shop/", "/blog/", "/about/"]`
     (so sau khi chuẩn hoá `/` cuối). Giỏ, checkout, trang đơn, trang hàng không nằm trong danh sách (S4-AC6, S5-AC7, S6-AC4).
  4. Theo nền tảng: `android` + `hasInstallEvent` → `android_install`; `ios_safari` → `ios_guide`; `ios_other` →
     `ios_open_safari` (Q7 mặc định); `in_app` → `in_app_hint`; `desktop`/`unknown` → `null` (S6-AC2).
- **Kết quả bấm**: "Để sau", huỷ ở hộp hệ điều hành (`userChoice.outcome === "dismissed"`), "Đã thêm" (iPhone) → ghi
  `dismissed_at = now`. Đồng ý cài (`outcome === "accepted"`) hoặc sự kiện `appinstalled` → `installed = true`.
- `installEvent.ts` gắn `window.addEventListener("beforeinstallprompt", …)` **ở cấp module** (chạy ngay khi chunk của
  `ShopFrame` nạp), gọi `event.preventDefault()`, giữ sự kiện trong biến module, phát thay đổi cho component qua một
  hàm đăng ký đơn giản. **Không** dùng `instanceof BeforeInstallPromptEvent` (kiểu này không có trong `lib.dom` và e2e
  phát sự kiện giả); chỉ cần đối tượng có `prompt()` và `userChoice`.

### 5.4 Component và nơi gắn (FE-B)

- `frontend/features/install-prompt/InstallPrompt.tsx` (+ `.module.css`): dải không chặn (không phải hộp giữa màn),
  đặt trên thanh điều hướng đáy, không che nút mua; 360 px không cuộn ngang; `role="region"` có nhãn; nút "Cài"/"Xem
  cách"/"Để sau". Chữ giao diện ở code (BR-ND-21). Hình thức theo 02a của `ux-designer` (đang làm song song).
- `frontend/features/install-prompt/IosInstallGuide.tsx` (+ css): hướng dẫn 3 bước dùng `components/ui/Sheet` sẵn có,
  hình minh hoạ là SVG nội tuyến (nút Chia sẻ, "Thêm vào MH chính", "Thêm"), nút "Đã thêm" và nút đóng; Esc đóng; nhãn
  cho trình đọc màn hình (S5-AC2).
- Gắn vào `frontend/components/ShopFrame.tsx`: thêm prop
  `installPrompt?: "default" | "order_paid" | "off"` (mặc định `"default"`), render `<InstallPrompt context={installPrompt} />`.
  Trang đơn (FE-C) truyền giá trị này (mục 6.3).
- Test thuần `frontend/scripts/test-install-prompt.mjs` (kiểu `test-order-state.mjs`): bảng nhận diện UA (Chrome Android,
  Safari iPhone, Chrome iPhone, iPad báo Macintosh, Zalo Android/iOS, Facebook, Messenger, chuỗi lạ, Chrome máy tính),
  luật lần mở, 29/31 ngày, `order_paid`, danh sách trang.

## 6. S7 — Thanh toán trong app đã cài

### 6.1 Điều gì xảy ra (dự đoán, spike xác nhận)

| Bước | Android Chrome (app đã cài) | iPhone Safari (app đã cài) |
|---|---|---|
| Bấm "Thanh toán" → form POST sang SePay (khác nguồn, ngoài phạm vi `/`) | Mở trong **cùng cửa sổ app**, hiện thanh nhỏ có địa chỉ cổng | Mở trong **khung Safari nhúng** trên app (có nút "Xong") |
| Cổng đưa về `/shop/orders?code=…&result=…` (trong phạm vi) | Về lại giao diện app, **cùng `sessionStorage`** → còn mã tra đơn → tự tra | Có thể ở lại trong khung Safari nhúng, **bộ nhớ khác** → không có mã tra đơn → hiện ô tra đơn |
| Khách đóng khung Safari nhúng | — | Thấy lại trang D1 "Thanh toán" cũ trong app (trang chưa biết đã trả) |
| Chuyển sang app ngân hàng rồi quay lại | Thường giữ nguyên; nếu bị hệ điều hành đóng, Chrome khôi phục tab | Nếu bị đóng, app mở lại ở `start_url` `/`, `sessionStorage` mất |

**Điểm nguy hiểm**: iPhone, khách trả xong ở khung nhúng, đóng khung, thấy lại nút "Thanh toán" trong app khi tiền chưa
về → bấm → máy chủ cho mở hoá đơn thứ 2 (`-2`) → **có thể trả hai lần**. Ba lớp dưới đây chặn điều đó mà không đổi
API và không đổi chỗ lưu mã tra đơn.

### 6.2 Thiết kế (FE-C)

**Lớp 1 — Kiểm lại khi quay về.** Trong `OrderScreen.tsx`: khi `document.visibilityState` chuyển `"visible"` hoặc
sự kiện `pageshow` có `persisted === true`, nếu đang có đơn và mã tra đơn → gọi `refresh()` hiện có; với `pageshow`
persisted thì đặt `setPaying(false)` (trang khôi phục từ bfcache đang kẹt "Đang chuyển…"). Áp cho mọi chế độ (web
cũng hưởng). Đáp S7-AC1, S7-AC4 (khi còn mã), S7-AC5.

**Lớp 2 — Cảnh báo trước khi mở cổng lần nữa.** Hàm thuần `frontend/features/checkout/gatewayReturn.ts`:

```ts
export type RepayWarning = { openedAt: string } | null;
/** Màn D1 ("payment", không có result trên URL) mà máy chủ đã ghi mốc mở cổng -> khách có thể đã trả. */
export function repayWarning(
  order: { state: string; payment_pending_since?: string | null },
  screen: string
): RepayWarning {
  if (screen !== "payment" || order.state !== "awaiting_payment") return null;
  const t = order.payment_pending_since ? Date.parse(order.payment_pending_since) : NaN;
  return Number.isFinite(t) ? { openedAt: order.payment_pending_since as string } : null;
}
```

Khi `repayWarning` khác `null`:
- `PaymentView` hiện `Banner tone="warn"` (component `GatewayReturnNotice.tsx` mới): tiêu đề "Bạn đã mở trang thanh toán
  lúc {giờ Việt Nam, `formatTime`}", nội dung "Nếu đã chuyển khoản, đừng thanh toán lại. Cá Về đang kiểm tra, trang tự cập
  nhật.", nút "Kiểm tra lại" (gọi `refresh()`).
- Trang tự hỏi lại máy chủ **10 giây/lần** khi trang đang hiện (dừng khi ẩn, khi đơn rời `awaiting_payment`).
- Nút chính đổi chữ thành "Thanh toán lại"; bấm thì mở `Dialog` (component sẵn có) "Bạn chưa chuyển khoản cho đơn
  {mã}?" với hai nút: "Tôi chưa chuyển, thanh toán" (gọi `pay()` như cũ) và "Tôi đã chuyển, chờ kiểm tra" (gọi
  `router.replace("/shop/orders/?code=<mã>&result=success")` → vào màn D3 chờ tiền sẵn có, dùng đúng mốc
  `payment_pending_since` của máy chủ, quá ngưỡng thì câu "Cá Về sẽ kiểm tra giao dịch và gọi cho bạn").
- Không thêm trạng thái đơn, không đổi `orderState.ts` (bảng màn giữ nguyên).

**Lớp 3 — Nhắc quay lại app (S7-AC3).** Component `AppReturnHint.tsx` mới: hiện một dòng thông tin "Đặt từ app Cá Về
trên màn hình chính? Bạn có thể đóng trang này và mở lại app để xem đơn." khi **cả ba**: URL có `result`, `!isStandalone()`,
và `hasLaunchedAsApp() || isIOS()` (iPhone không biết chắc vì khác bộ nhớ). Hiện cả ở phase ô tra đơn (không có mã tra
đơn) lẫn khi đã có đơn. Ô tra đơn bằng mã đơn + SĐT giữ nguyên `LookupForm`, không lộ gì trước khi tra đúng.

**Không làm** (giữ quyết định cũ): không chuyển mã tra đơn sang `localStorage`, không lưu "đơn đang chờ" để hiện ở trang
chủ. Khi hệ điều hành đóng app và `sessionStorage` mất (S7-AC4 xấu nhất), khách tra bằng mã đơn + SĐT; đây là mức Duy
đã chấp nhận ("iPhone phải nhập lại SĐT để xem đơn").

### 6.3 Gợi ý cài trên trang đơn

`OrderScreen.tsx` truyền cho `ShopFrame`: `installPrompt = screen ∈ {"order", "order_partial_cancel", "delivered"} ?
"order_paid" : "off"` (S4-AC3; trang chờ tiền, thanh toán, hết giờ, huỷ, ô tra đơn đều `"off"`, S4-AC6).

### 6.4 Kịch bản thử thật (spike) cho Duy/QA

**Chuẩn bị**: staging đã deploy bản có FE-A (cờ `staging`). Spike 1 chạy **trước** khi gộp FE-C (đo hành vi gốc);
spike 2 chạy **sau** FE-C (nghiệm thu S7). Máy: 1 iPhone (ghi model, iOS), 1 Android (ghi model, phiên bản Android và
Chrome). SePay sandbox. Dữ liệu giả (tên "Khách Thử", SĐT `0900000001`, địa chỉ giả). Quay màn hình mọi bước.

| # | Bước | Ghi lại |
|---|---|---|
| 0 | Android: mở `https://cangca-loc-staging.web.app/` bằng Chrome, menu ⋮ → "Cài đặt ứng dụng"/"Thêm vào MH chính". iPhone: Safari → Chia sẻ → "Thêm vào MH chính". Mở bằng biểu tượng "Cá Về (thử)" | Tên, biểu tượng, có thanh địa chỉ không (S1-AC4, S5-AC6) |
| 1 | Trong app: thêm 1 món vào giỏ, đặt đơn, tới trang thanh toán | Mã đơn |
| 2 | Bấm "Thanh toán" | Cổng mở ở đâu: cùng cửa sổ có thanh nhỏ / khung Safari nhúng / bật sang trình duyệt ngoài |
| 3 | Trên cổng sandbox, trả thành công | Sau khi trả, khách đứng ở đâu (app hay trình duyệt), thấy màn nào (D3 chờ, đơn đã nhận, ô tra đơn) |
| 4 | Nếu đang ở khung nhúng/trình duyệt: đóng nó, quay lại app | App hiện gì; có còn nút "Thanh toán" không; sau bao lâu tự đổi sang "đã nhận" |
| 5 | Đơn mới, lần này ở cổng bấm **Huỷ** | Về đâu, thấy D2 "Thanh toán chưa thành công" không |
| 6 | Đơn mới, ở trang thanh toán chuyển sang app ngân hàng (hoặc app bất kỳ) 2 phút rồi quay lại | App có tải lại không; còn đúng trang đơn không; phải nhập SĐT không |
| 7 | Như 6 nhưng vuốt tắt hẳn app rồi mở lại từ biểu tượng | Mở ở đâu (`/`); tìm lại đơn bằng "Tra cứu đơn" mã + SĐT được không |
| 8 | Đơn mới, trả ở cổng, **ngay sau** khi trả (trước khi tiền về) quay lại app và thử bấm "Thanh toán"/"Thanh toán lại" | Có mở được hoá đơn thứ 2 không; (spike 2) có thấy cảnh báo và hộp hỏi chắc không |
| 9 | Kiểm trên Chrome máy tính nối USB (Android, `chrome://inspect`): Application > Cache Storage, URL các trang | Chỉ `shop-offline-v1` với 2 mục; URL không có SĐT, tên, địa chỉ (S7-AC7) |

**Tiêu chí dừng (báo Duy, không chốt S7)**:
- Spike 2: ở bước 4 hoặc 8, khách thấy nút mở cổng **mà không có** cảnh báo "Bạn đã mở trang thanh toán…" trong khi đơn
  vẫn chờ tiền, **hoặc** cảnh báo có nhưng bấm "Tôi chưa chuyển" mở được hoá đơn thứ 2 khi tiền lần 1 đã trừ ở sandbox
  mà trang không kịp đổi (tức là khách thật dễ trả hai lần) → **dừng S7, báo Duy**.
- Bất kỳ bước nào làm **mất đơn** (không tra lại được bằng mã + SĐT) hoặc trang trắng → dừng, cân nhắc gỡ khẩn.
- Spike 1 thấy bước 8 mở được hoá đơn thứ 2 không cảnh báo: **đúng dự đoán**, là lý do có FE-C; không dừng, ghi lại để
  so với spike 2.

Kết quả spike ghi vào `04-qa-report.md` (QA) và PO chốt lại AC S7 theo bảng "Đề xuất sửa story" (mục 11).

## 7. S8 ảnh (Could) — đề xuất không làm đợt này

- Ảnh sản phẩm ở `https://storage.googleapis.com/...` (khác nguồn, `img-src` CSP). Thẻ `<img>` không `crossorigin` →
  lớp chạy nền nhận phản hồi "mờ" (opaque): không đọc được trạng thái, Chrome tính mỗi mục khoảng 7 MB vào hạn mức, nên
  "tối đa 100 ảnh" thực tế là ~700 MB hạn mức ảo và dễ bị trình duyệt xoá cả kho.
- Ảnh tải lên đã có `Cache-Control` dài hạn (code tải ảnh đặt sẵn, `doc/ops/moi-truong.md` mục Bucket ảnh) → cache trình
  duyệt đã cho đúng lợi ích "ảnh đã xem hiện nhanh", kể cả khi không cài app.
- Thêm lưu ảnh làm lớp chạy nền phức tạp hơn (giới hạn, hết hạn, dọn) đúng chỗ ta muốn tối giản (T4).
- Nếu sau này muốn: chỉ khi ảnh đi qua cùng nguồn (rewrites) hoặc bucket bật CORS + `<img crossorigin>`; làm đợt riêng.

## 8. Biểu tượng (worker khác đang làm)

Dùng đúng các tệp trong `frontend/public/icons/` do worker biểu tượng tạo: `icon-192.png`, `icon-512.png`,
`icon-maskable-512.png`, `apple-touch-icon.png` (180×180), `favicon.ico`, `favicon.svg` (+ `icon-source.svg`, không
tham chiếu). **Ba worker FE không tạo, không sửa thư mục `public/icons/`.** Nếu worker biểu tượng chưa gộp khi FE-A build,
FE-A chép tạm 4 tệp PNG bất kỳ đúng kích thước vào worktree để thử, **không commit**.

## 9. Chia việc FE cho 3 worker Gemini (không trùng file)

```mermaid
flowchart TD
  Z["Bước 0: FE-A viết 2 tệp dùng chung (cờ và nhận diện app)"] --> G0["Điều phối gộp vào nhánh lô"]
  G0 --> A["FE-A: tệp mô tả, lớp chạy nền, màn mất mạng, header, gỡ khẩn"]
  G0 --> B["FE-B: dải gợi ý Android, hướng dẫn iPhone, nhắc trong Zalo"]
  G0 --> C["FE-C: trang đơn chống trả hai lần, e2e"]
  A --> M1["Gộp FE-A"]
  B --> M2["Gộp FE-B"]
  M1 --> M2
  M2 --> M3["Gộp FE-C, chạy e2e đủ bộ"]
  C --> M3
  M3 --> S["Staging, spike trên máy thật"]
```

### Bước 0 (FE-A, ~30 phút, commit riêng)
Tạo đúng nội dung mục 2.1 và 5.1: `frontend/features/pwa/config.ts`, `frontend/features/pwa/displayMode.ts`. `npx tsc --noEmit`
xanh. Điều phối gộp vào nhánh lô, **rồi mới** tạo worktree cho FE-B, FE-C (hoặc FE-B, FE-C rebase lên nhánh lô
trước khi chạy `tsc`). Sau bước 0, hai tệp này **khoá chữ ký**: đổi phải hỏi điều phối.

### FE-A — S1, S2, S3 (và S8 = không làm)

| Được sửa / tạo | Không được đụng |
|---|---|
| `frontend/features/pwa/config.ts`, `displayMode.ts` (bước 0), `PwaRegister.tsx`, `registerServiceWorker.ts`, `README.md` | `frontend/public/icons/**` |
| `frontend/public/sw.js`, `frontend/public/offline/index.html`, `frontend/public/manifest.webmanifest`, `frontend/public/manifest.staging.webmanifest` | `frontend/components/**`, `frontend/features/install-prompt/**`, `frontend/features/checkout/**` |
| `frontend/app/layout.tsx` | `frontend/e2e/**`, `frontend/package.json`, `package-lock.json`, `next.config.mjs` |
| `frontend/firebase.json`, `frontend/firebase.staging.json` (chỉ thêm 4 khối mục 4) | `erp-console/**`, `backend/**` |
| `frontend/scripts/sw-kill.js`, `frontend/scripts/check-pwa-build.mjs` | |
| `doc/ops/shop-app-go-khan.md` (mới), `doc/ops/moi-truong.md` (chỉ mục Deploy Shop: thêm cờ, link runbook) | |
| `doc/features/2026-12-12-shop-install-app/03-dev-notes-fe-a.md` | |

Cổng: `cd frontend && npm ci && npx tsc --noEmit && node --check public/sw.js && node --check scripts/sw-kill.js`;
build 2 lần và kiểm: `NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build && node scripts/check-pwa-build.mjs --mode off`,
rồi `… NEXT_PUBLIC_PWA_MODE=staging npm run build && node scripts/check-pwa-build.mjs --mode staging`; `node scripts/check-no-mock.mjs`;
`python3 scripts/check_naming.py`. Kiểm tay bằng Chrome máy tính (DevTools > Application > Manifest không lỗi installability,
Service workers scope `/`, Offline → `/offline/`) và ghi lại trong 03-dev-notes.

### FE-B — S4, S5, S6

| Được sửa / tạo | Không được đụng |
|---|---|
| `frontend/features/install-prompt/` (mới): `browserDetect.ts`, `promptRules.ts`, `installStorage.ts`, `installEvent.ts`, `InstallPrompt.tsx` + `.module.css`, `IosInstallGuide.tsx` + `.module.css`, `README.md` | `frontend/features/pwa/**` (chỉ import) |
| `frontend/components/ShopFrame.tsx`, `frontend/components/ShopFrame.module.css` (thêm prop `installPrompt`, chỗ đặt dải) | `frontend/features/checkout/**`, `frontend/app/**`, `frontend/public/**` |
| `frontend/scripts/test-install-prompt.mjs` | `frontend/e2e/**`, `firebase*.json`, `package*.json` |
| `doc/features/2026-12-12-shop-install-app/03-dev-notes-fe-b.md` | |

Contract FE-B đọc: `PWA_ENABLED` (`features/pwa/config.ts`), `isStandalone`, `isIOS` (`features/pwa/displayMode.ts`).
Contract FE-B cung cấp: prop `ShopFrame.installPrompt?: "default" | "order_paid" | "off"` (mặc định `"default"`). Mọi trang
hiện có không truyền prop → dùng luật `"default"`.
Cổng: `npm ci`, `npx tsc --noEmit`, `node scripts/test-install-prompt.mjs`, build (`USE_MOCK=0`), `check_naming.py`.

### FE-C — S7 + e2e

| Được sửa / tạo | Không được đụng |
|---|---|
| `frontend/features/checkout/components/OrderScreen.tsx`, `PaymentView.tsx`, `PaymentView.module.css` | `frontend/features/checkout/gateway.ts`, `orderState.ts`, `lookupToken.ts`, `requestId.ts` (không đổi hành vi) |
| `frontend/features/checkout/components/GatewayReturnNotice.tsx` (+ css), `AppReturnHint.tsx` (+ css) (mới) | `frontend/components/**`, `frontend/features/install-prompt/**`, `frontend/features/pwa/**` |
| `frontend/features/checkout/gatewayReturn.ts` (mới), `frontend/features/checkout/README.md` | `frontend/public/**`, `frontend/app/**`, `firebase*.json` |
| `frontend/scripts/test-gateway-return.mjs` (mới) | `backend/**` |
| `frontend/e2e/shop_install_app.py` (mới), `frontend/e2e/run_shop_e2e.py` (thêm suite `install_app`; thêm `NEXT_PUBLIC_PWA_MODE=staging` vào `api_env`; khai MIME `.webmanifest` cho server tĩnh nếu cần) | các bộ e2e khác (chỉ sửa nếu hồi quy do chính thay đổi S7, ghi lý do) |
| `doc/features/2026-12-12-shop-install-app/03-dev-notes-fe-c.md` | |

Contract FE-C đọc: `isStandalone`, `isIOS`, `hasLaunchedAsApp` (`features/pwa/displayMode.ts`); prop
`ShopFrame.installPrompt` (FE-B). Trước khi FE-B gộp, FE-C có thể truyền prop và `tsc` báo lỗi; thứ tự gộp **A → B → C**
nên FE-C rebase lên nhánh lô sau khi B gộp rồi mới chạy cổng cuối.

Bộ e2e `install_app` (Playwright Python, xem skill `e2e-playwright`; **kiểm API Playwright trong bản đã cài trước khi
dùng**, đặc biệt mất mạng với lớp chạy nền và đồng hồ giả):
1. `/` có `<link rel="manifest" href="/manifest.staging.webmanifest">`, `theme-color` `#1F66D1`, `apple-touch-icon`; tệp mô tả đúng trường (S1-AC1/2/3/5).
2. `navigator.serviceWorker.ready` có `scope` `http://localhost:3000/` (S1-AC1).
3. Đi hết luồng đặt đơn + tra đơn (dữ liệu giả), rồi `caches.keys()` và nội dung chỉ có `shop-offline-v1` gồm `/offline/`, `/icons/icon-192.png` (S2-AC3).
4. Mất mạng → mở `/shop/`, `/shop/orders/?code=…`, `/shop/checkout/` thấy "Bạn đang không có mạng", không có giá/mã đơn (S2-AC1/4). Nếu Playwright không cắt mạng của lớp chạy nền được thì ghi rõ, để QA kiểm tay bằng DevTools.
5. Gợi ý cài: ngữ cảnh di động 360 px với UA Chrome Android, phát sự kiện `beforeinstallprompt` giả có `prompt()`/`userChoice`; phiên 1 không hiện, phiên 2 hiện, "Để sau" ẩn; giỏ/checkout không hiện (S4). UA Safari iPhone → "Xem cách" mở hướng dẫn (S5). UA Zalo → dòng nhắc, không nút "Cài" (S6). UA lạ → không gì. Giả `matchMedia("(display-mode: standalone)")` bằng `add_init_script` → không gợi ý (S4-AC7, S5-AC5).
6. S7: đơn còn chờ tiền đã mở cổng (gọi API checkout trong e2e để có `payment_pending_since`) → mở `/shop/orders/?code=` thấy cảnh báo, bấm "Thanh toán lại" ra hộp hỏi chắc, chọn "Tôi đã chuyển" vào màn chờ; xoá `sessionStorage` + UA iPhone + `?result=success` → ô tra đơn có dòng nhắc quay lại app (S7-AC3, AC5).

Cổng FE-C: `npm ci`, `npx tsc --noEmit`, `node scripts/test-gateway-return.mjs`, `node scripts/test-order-state.mjs`, build,
`python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow --suite install_app` (sau khi A, B đã
gộp; mỗi lúc chỉ một worker chạy e2e, cổng 8000/3000/3100 bận thì báo), `check_naming.py`.

### Ma trận file (kiểm không trùng)

| Thư mục/tệp | FE-A | FE-B | FE-C | Worker biểu tượng |
|---|---|---|---|---|
| `features/pwa/**` | ✍ | đọc | đọc | |
| `features/install-prompt/**` | | ✍ | | |
| `features/checkout/**` | | | ✍ | |
| `components/ShopFrame.*` | | ✍ | | |
| `app/layout.tsx` | ✍ | | | |
| `public/sw.js`, `public/offline/**`, `public/*.webmanifest` | ✍ | | | |
| `public/icons/**` | đọc | | | ✍ |
| `firebase*.json` | ✍ | | | |
| `scripts/sw-kill.js`, `check-pwa-build.mjs` | ✍ | | | |
| `scripts/test-install-prompt.mjs` | | ✍ | | |
| `scripts/test-gateway-return.mjs` | | | ✍ | |
| `e2e/**` | | | ✍ | |
| `doc/ops/**` | ✍ | | | |
| `03-dev-notes-fe-<x>.md` | ✍ a | ✍ b | ✍ c | |

## 10. Rủi ro và cách QA kiểm từng AC

### 10.1 Rủi ro

| Rủi ro | Cơ chế chặn | Bắt bằng |
|---|---|---|
| Lộ dữ liệu cá nhân qua bộ nhớ đệm (bất biến 9) | Lớp chạy nền chỉ lưu 2 tệp tĩnh; không xử lý API; không đổi chỗ lưu mã tra đơn | e2e #3, #4; spike #9; QA DevTools |
| Lộ dữ liệu qua khoá lưu máy | 3 khoá mới chỉ là cờ/số đếm/ngày | e2e đọc `localStorage`/`sessionStorage`; review |
| Kẹt bản cũ | HTML luôn từ mạng `no-cache`; `sw.js`, tệp mô tả, `/offline/` header `no-cache`; `updateViaCache: "none"`; gỡ khẩn 2 lớp | S3-AC1 `curl -sI`; S3-AC2 thử deploy 2 bản trên staging; S3-AC4 diễn tập gỡ trên staging |
| Lớp chạy nền làm hỏng chuyển hướng về từ cổng | Giữ redirect "manual" (mục 3.3); kiểm URL không `/` cuối | QA staging bắt buộc; e2e full_flow chạy có lớp chạy nền |
| Trả hai lần (S7) | 3 lớp mục 6.2; tiêu chí dừng mục 6.4 | e2e #6; spike 1 và 2 trên máy thật |
| SEO (S1-AC9) | Lớp chạy nền không đụng yêu cầu không phải trình duyệt; HTML xuất ra chỉ thêm thẻ `<link>`, `<meta>`; `/offline/` có `noindex`; staging giữ `X-Robots-Tag` | QA `curl` `/`, `/blog/`, `/shop/item/?…` so trước/sau; `curl -sI` staging thấy `x-robots-tag` |
| CSP chặn | Đã đối chiếu: không cần nới | QA console không có lỗi CSP khi đăng ký lớp chạy nền, tải tệp mô tả, mở `/offline/` |
| Lô 2 `toi-uu-chi-phi` đưa `/api/` về cùng nguồn | Lớp chạy nền bỏ qua `/api/`; 4 khối header ghi chủ ở mục 4 | Review khi gộp lô 2 |
| Bật nhầm trên production | Cờ mặc định `off`; lệnh build production trong `moi-truong.md` không có cờ | `check-pwa-build.mjs --mode off` trên bản production trước deploy |
| Đổi tên miền sau khi bật production (01 §8.5) | Chỉ bật khi có tên miền thật (quyết định Duy) | Gate Duy |

### 10.2 Ai kiểm AC nào

| AC | Máy (Playwright/script/curl) | Máy thật |
|---|---|---|
| S1-AC1, AC2, AC3, AC5 | e2e #1, #2; `check-pwa-build.mjs`; Chrome DevTools Installability | Android: hộp cài hiện tên, biểu tượng |
| S1-AC4 | — | **Android + iPhone**: mở từ biểu tượng, toàn màn hình, giá giống trình duyệt |
| S1-AC6 | `check-pwa-build.mjs --mode off`; Chrome DevTools không installable | — |
| S1-AC7 | `grep` build `erp-console/out` không có `.webmanifest`, `sw.js` | — |
| S1-AC8 | e2e chạy Chromium tắt lớp chạy nền (`service_workers="block"`) không lỗi console | — |
| S1-AC9 | `curl` + `curl -sI` staging | — |
| S2-AC1…AC4 | e2e #3, #4 (hoặc DevTools Offline nếu Playwright không cắt được) | Android: bật chế độ máy bay, mở app |
| S2-AC5 | e2e lỗi mạng ở checkout (bộ cũ C4) chạy có lớp chạy nền | — |
| S2-AC6, AC7 | e2e đọc storage + ghi mọi request ngoài nguồn | — |
| S3-AC1 | `curl -sI` staging | — |
| S3-AC2, AC3, AC5 | Deploy 2 bản staging liên tiếp, Chrome máy tính | Android đã cài: mở app sau deploy |
| S3-AC4, AC6 | Diễn tập runbook trên staging | 1 máy đã cài, kiểm đã gỡ |
| S4-AC1…AC9 | e2e #5 + `test-install-prompt.mjs` (29/31 ngày, lần mở) | Android: bấm "Cài" thật, hộp hệ điều hành |
| S5-AC1…AC5, AC7 | e2e #5 (UA giả) | — |
| S5-AC6 | — | **iPhone**: làm theo hướng dẫn |
| S6-AC1…AC4 | e2e #5 (UA giả) | Mở link thật trong Zalo một lần |
| S7-AC1, AC2, AC4, AC5 | e2e #6 phần giả lập được | **Spike 2** trên iPhone + Android (bắt buộc) |
| S7-AC3 | e2e #6 | iPhone spike bước 3–4 |
| S7-AC6 | bộ e2e hết giờ hiện có | — |
| S7-AC7 | e2e #3 | spike #9 |
| S8 | — (không làm) | — |

## 11. Đề xuất sửa story (PO quyết, không tự sửa 02)

| Story | Đề xuất | Lý do |
|---|---|---|
| S3-AC2 | Giữ "muộn nhất lần mở thứ 2"; thiết kế thực tế đạt ở **lần mở thứ 1** | HTML luôn từ mạng |
| S3-AC4 | Ghi rõ gỡ khẩn = build cờ `off` **và** thay `sw.js` bằng bản tự huỷ (runbook `doc/ops/shop-app-go-khan.md`) | Để QA diễn tập đúng |
| S4-AC1, S5-AC1, S6-AC1 | Nói rõ nơi được hiện: `/`, `/shop/`, `/blog/`, `/about/` (danh sách cho phép), cộng trang đơn đã trả xong | Thay "không hiện ở giỏ, checkout…" bằng danh sách cho phép, khớp tinh thần BR-BH-33 |
| S7-AC5 | Viết lại: "Đơn còn chờ tiền mà máy chủ đã ghi mốc mở cổng → trang thanh toán hiện cảnh báo 'Bạn đã mở trang thanh toán lúc …', nút 'Thanh toán lại' phải qua hộp hỏi chắc; chọn 'Tôi đã chuyển' vào màn chờ tiền" | Chuyển ý "không có nút tạo đơn mới" thành hành vi kiểm được, đúng rủi ro thật (hoá đơn thứ 2 cho cùng đơn) |
| S7 (thêm AC) | "Quay lại app (hoặc trang hiện lại) thì trang đơn tự kiểm lại trạng thái với máy chủ" | Lớp 1, mục 6.2 |
| S7-AC4 | Ghi rõ ca xấu nhất: hệ điều hành đóng hẳn app → mở lại ở trang chủ, tra đơn bằng mã + SĐT (không lưu mã tra đơn lâu dài) | Giữ quyết định sessionStorage; đúng mức Duy chấp nhận |
| S8 | Chuyển **Won't (đợt này)** | Mục 7 |
| DoD | `03-dev-notes.md` tách 3 tệp `03-dev-notes-fe-a/b/c.md` (điều phối gộp khi đóng lô) | 3 worker không sửa chung tệp |

## 12. API ngoài đã đối chiếu (file:line)

Next.js 15.5.29 (`frontend/node_modules/next/`):
- `metadata.manifest` → `<link rel="manifest">`: `dist/lib/metadata/types/metadata-interface.d.ts:253`, `dist/lib/metadata/generate/basic.js:119-121`.
- `metadata.icons` (`icon`, `apple`): `dist/lib/metadata/types/metadata-interface.d.ts:241`, `dist/lib/metadata/types/metadata-types.d.ts:78-87`, `dist/lib/metadata/generate/icons.js:53-54` (`rel="apple-touch-icon"`).
- `metadata.appleWebApp` (`capable`, `title`, `statusBarStyle`): `metadata-interface.d.ts:341`, `dist/lib/metadata/types/extra-types.d.ts:55-60`; xuất `mobile-web-app-capable`, `apple-mobile-web-app-title`, `apple-mobile-web-app-status-bar-style`: `generate/basic.js:258-279`.
- `metadata.other` (dự phòng thẻ `apple-mobile-web-app-capable`): `metadata-interface.d.ts:481`.
- `export const viewport: Viewport` với `themeColor` (thay `metadata.themeColor` đã lỗi thời): `metadata-interface.d.ts:155-157` (deprecated), `:590-611`; viewport mặc định `width=device-width, initialScale 1` vẫn giữ: `dist/lib/metadata/default-metadata.js:20-30`.
- Lý do không dùng `app/manifest.ts`: tệp tên `manifest.*` ở gốc `app/` là route metadata tự động: `dist/lib/metadata/is-metadata-route.js:116`.

Web API trình duyệt (chuẩn, không phải thư viện): `navigator.serviceWorker.register(url, { scope, updateViaCache })`,
`getRegistrations()`, `ServiceWorkerRegistration.unregister()`, `caches.open/keys/match/delete`, `Cache.addAll`,
sự kiện `install`/`activate`/`fetch`, `FetchEvent.respondWith`, `self.skipWaiting()`, `clients.claim()`,
`new Request(input, init)`, `matchMedia("(display-mode: standalone)")`, `navigator.standalone` (iOS),
sự kiện `beforeinstallprompt`/`appinstalled`, `visibilitychange`, `pageshow.persisted`. Worker FE dùng đúng các tên này;
`BeforeInstallPromptEvent` không có trong `lib.dom` của TypeScript nên khai kiểu cục bộ.

Repo (đã đọc): `frontend/next.config.mjs:5-7`, `frontend/app/layout.tsx:18-25`, `frontend/firebase.json:10-11,18,41-48`,
`frontend/lib/api.ts:29-39`, `frontend/features/checkout/gateway.ts:9-27`, `frontend/features/checkout/lookupToken.ts:1-8`,
`frontend/features/checkout/components/OrderScreen.tsx:41-44,232-299`, `frontend/features/checkout/orderState.ts:60-95`,
`frontend/lib/types.ts:218-222`, `backend/apps/sales/payments/checkout.py:63-76,113-130`,
`backend/apps/sales/payments/services.py:335-347`, `backend/apps/sales/orders/shop_api.py:268`,
`frontend/e2e/run_shop_e2e.py:45,161-165`, `frontend/scripts/test-order-state.mjs:1-20`, `frontend/tsconfig.json:25`.

## 13. Câu hỏi kỹ thuật

| # | Mức | Câu hỏi | Mặc định nếu không trả lời |
|---|---|---|---|
| TQ1 | 🟡 | Production khi cờ `off` có hiện favicon (biểu tượng tạm chữ "Cá Về") không, hay chờ logo Lộc như phần cài app? | Chờ logo: favicon chỉ khi cờ bật (giữ đúng quyết định Q2, production không đổi gì) |
| TQ2 | 🟡 | Spike 1 (trước FE-C) cần staging có FE-A; điều phối deploy staging ngay sau khi gộp FE-A, hay đợi gộp cả 3? | Deploy ngay sau FE-A để Duy/QA làm spike 1 song song lúc FE-B, FE-C đang làm |
| TQ3 | 🟢 | Lớp 2 S7 (cảnh báo + hỏi chắc) áp cho cả khách web, không riêng app đã cài | Áp chung: rủi ro trả hai lần trên web (bấm quay lại từ cổng) cũng có; không thêm trạng thái mới |

Không có câu 🔴: mọi quyết định cần Duy đã chốt 12/12.

### Điều phối chốt (12/12, sau khi Lộc gửi logo thật)

- **TQ1:** Lộc đã gửi logo thật (`doc/brand/logo-source.jpg`, việc `2026-12-12-logo-that`). Favicon và `apple-touch-icon`
  hiện **luôn** ở mọi môi trường, do việc logo khai trong `frontend/app/layout.tsx` (`metadata.icons` trỏ `/brand/…`).
  FE-A **không** viết khối `icons` trong layout; chỉ thêm `manifest`, `appleWebApp`, `viewport.themeColor`, `<PwaRegister />`.
- **Biểu tượng app dùng bộ `/brand/`**, bỏ thư mục `public/icons/` (mục 8): tệp mô tả trỏ `/brand/icon-192.png`,
  `/brand/icon-512.png`, `/brand/icon-maskable-512.png` (`purpose: "maskable"`); lớp chạy nền lưu `/brand/icon-192.png`
  thay cho `/icons/icon-192.png`; `check-pwa-build.mjs` và e2e kiểm theo đường mới. Staging vẫn tên "Cá Về (thử)".
  Production vẫn tắt cài tới khi có **tên miền thật** (điều kiện logo đã đạt).
- **TQ2:** deploy staging ngay sau khi gộp FE-A để làm spike 1.
- **TQ3:** theo mặc định (áp chung cho web).
- Ba worker FE chạy **song song** từ đầu: FE-B, FE-C đọc chữ ký `config.ts`/`displayMode.ts` ở mục 2.1/5.1; cần cho `tsc`
  thì tạo bản tạm đúng chữ ký, **không commit** hai tệp đó; rebase lên nhánh lô khi FE-A gộp rồi chạy cổng cuối.

## Review code

(Chưa có — điền khi lô QA APPROVED.)
