// Bản gỡ khẩn lớp chạy nền Shop. Chép đè lên public/sw.js khi cần gỡ (runbook doc/ops/shop-app-go-khan.md).
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith("shop-")).map((k) => caches.delete(k))))
      .then(() => self.registration.unregister())
  );
});
// Không có fetch handler: mọi yêu cầu đi thẳng mạng ngay khi bản này chạy.
