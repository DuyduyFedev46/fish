// Bản gỡ khẩn lớp chạy nền trang quản lý Cá Về (02b §2, §3.4).
// Chép đè lên public/sw.js và build với cờ off khi cần gỡ lớp chạy nền trên máy đã cài.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith("erp-")).map((k) => caches.delete(k))))
      .then(() => self.registration.unregister())
  );
});
// Không có trình xử lý fetch: mọi yêu cầu đi thẳng mạng ngay khi bản này kích hoạt.
