// Chỉ chạy trên trình duyệt; mọi lỗi đăng ký hoặc truy cập bộ nhớ đệm đều nuốt im lặng (shop-install-app S1-AC8).
const CACHE_PREFIX = "shop-"; // khớp tiền tố tên cache trong public/sw.js

export function registerServiceWorker(): void {
  if (typeof window === "undefined" || !("serviceWorker" in navigator)) return;
  const run = () => {
    try {
      navigator.serviceWorker.register("/sw.js", { scope: "/", updateViaCache: "none" }).catch(() => {});
    } catch {
      // bỏ qua (chế độ ẩn danh hoặc trình duyệt chặn lớp chạy nền)
    }
  };
  if (document.readyState === "complete") run();
  else window.addEventListener("load", run, { once: true });
}

/** Cờ tắt: gỡ mọi lớp chạy nền của Shop và xoá bộ nhớ đệm của nó (gỡ khẩn lớp a, S3-AC4). */
export function removeServiceWorkers(): void {
  if (typeof window === "undefined" || !("serviceWorker" in navigator)) return;
  try {
    navigator.serviceWorker
      .getRegistrations()
      .then((regs) => Promise.all(regs.map((r) => r.unregister())))
      .catch(() => {});
  } catch {
    // bỏ qua
  }
  if ("caches" in window) {
    try {
      caches
        .keys()
        .then((keys) => Promise.all(keys.filter((k) => k.startsWith(CACHE_PREFIX)).map((k) => caches.delete(k))))
        .catch(() => {});
    } catch {
      // bỏ qua
    }
  }
}
