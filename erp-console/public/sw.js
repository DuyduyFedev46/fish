// Lớp chạy nền trang quản lý Cá Về (EI-1 AC6, 02b §3.1). Viết tay, không thư viện ngoài.
// Chỉ giữ đúng 2 tệp tĩnh trong PRECACHE (trang mất mạng và biểu tượng).
// Không lưu trang HTML, mã JS hay phản hồi máy chủ; không đọc hoặc sửa tiêu đề yêu cầu mạng.
const SW_VERSION = "1";
const OFFLINE_CACHE = `erp-offline-v${SW_VERSION}`;
const OFFLINE_URL = "/offline/";
const PRECACHE = ["/offline/", "/brand/icon-192.png"];

const OFFLINE_FALLBACK_HTML =
  '<!doctype html><html lang="vi"><head><meta charset="utf-8">' +
  '<meta name="viewport" content="width=device-width,initial-scale=1">' +
  '<meta name="robots" content="noindex"><title>Mất kết nối | Cá Về Quản lý</title>' +
  "<style>body{margin:0;min-height:100dvh;display:grid;place-items:center;padding:24px;" +
  "background:#FBFBFC;color:#17171C;font-family:system-ui,-apple-system,sans-serif;text-align:center}" +
  "main{max-width:360px;padding:24px;border:1px solid #E4E4E9;border-radius:12px;background:#FFFFFF}" +
  "h1{margin:0 0 8px;font-size:18px}p{margin:0 0 16px;color:#4E4E58;font-size:14px;line-height:1.5}" +
  "a{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 16px;" +
  "border-radius:8px;background:#1F66D1;color:#FFFFFF;font-weight:600;font-size:14px;text-decoration:none}</style>" +
  '</head><body><main role="alert"><h1>Mất kết nối</h1>' +
  "<p>Kiểm tra mạng rồi mở lại app.</p>" +
  '<a href="/">Thử lại</a></main></body></html>';

function precacheFixedAssets() {
  return caches
    .open(OFFLINE_CACHE)
    .then((cache) => cache.addAll(PRECACHE.map((url) => new Request(url, { cache: "reload" }))));
}

self.addEventListener("install", (event) => {
  event.waitUntil(precacheFixedAssets().then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(keys.filter((k) => k.startsWith("erp-") && k !== OFFLINE_CACHE).map((k) => caches.delete(k)))
      )
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET" || req.mode !== "navigate") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith("/api/")) return;

  event.respondWith(
    fetch(new Request(req, { cache: "no-cache" })).catch(() =>
      caches.match(OFFLINE_URL).then(
        (res) =>
          res ||
          new Response(OFFLINE_FALLBACK_HTML, {
            status: 503,
            headers: { "Content-Type": "text/html; charset=utf-8" },
          })
      )
    )
  );
});

self.addEventListener("message", (event) => {
  if (!event.data || event.data.type !== "erp-reprecache") return;
  const job = precacheFixedAssets().catch(() => {});
  if (typeof event.waitUntil === "function") {
    event.waitUntil(job);
  }
});
