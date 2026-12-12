// Lớp chạy nền Shop Cá Về (shop-install-app S1–S3). Viết tay, không thư viện.
// Chỉ lưu 2 tệp trong PRECACHE. Không lưu HTML, JS, API, dữ liệu khách (BR-BH-33, bất biến 9).
// Đổi offline/index.html hoặc icon-192.png thì PHẢI tăng SW_VERSION, nếu không máy đã cài giữ bản cũ của 2 tệp đó.
const SW_VERSION = "1";
const OFFLINE_CACHE = `shop-offline-v${SW_VERSION}`;
const OFFLINE_URL = "/offline/";
const PRECACHE = [OFFLINE_URL, "/brand/icon-192.png"];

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
      .then((keys) =>
        Promise.all(keys.filter((k) => k.startsWith("shop-") && k !== OFFLINE_CACHE).map((k) => caches.delete(k)))
      )
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET" || req.mode !== "navigate") return; // chỉ điều hướng trang
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith("/api/")) return; // dành cho rewrites của lô tối ưu chi phí
  event.respondWith(
    // no-cache: luôn hỏi lại máy chủ (ETag), không lấy HTML cũ trong cache trình duyệt -> bản mới ngay lần mở này.
    // new Request(req, {...}) đổi mode navigate -> same-origin nhưng GIỮ redirect "manual", nên chuyển hướng
    // /shop/orders?code= -> /shop/orders/?code= của Firebase vẫn đi đúng.
    fetch(new Request(req, { cache: "no-cache" })).catch(() =>
      caches.match(OFFLINE_URL).then((res) => res || Response.error())
    )
  );
});
