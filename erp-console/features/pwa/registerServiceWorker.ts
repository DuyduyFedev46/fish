// Đăng ký, gỡ và dọn bộ nhớ đệm của lớp chạy nền ERP (EI-1 AC6, 02b §3.3). Mọi lỗi đều được nuốt im lặng.
const CACHE_PREFIX = "erp-";

function getCacheStorage(): CacheStorage | undefined {
  if (typeof caches !== "undefined" && caches) return caches;
  if (typeof window !== "undefined" && "caches" in window && window.caches) return window.caches;
  return undefined;
}

function getNavigator(): Navigator | undefined {
  if (typeof navigator !== "undefined" && navigator) return navigator;
  if (typeof window !== "undefined" && window.navigator) return window.navigator;
  return undefined;
}

export function registerServiceWorker(): void {
  if (typeof window === "undefined") return;
  const nav = getNavigator();
  if (!nav || !("serviceWorker" in nav)) return;
  const run = () => {
    try {
      nav.serviceWorker.register("/sw.js", { scope: "/", updateViaCache: "none" }).catch(() => {});
    } catch {
      // bỏ qua khi chế độ riêng tư hoặc trình duyệt chặn lớp chạy nền
    }
  };
  if (typeof document !== "undefined" && document.readyState === "complete") run();
  else window.addEventListener("load", run, { once: true });
}

/** Chế độ off: gỡ mọi lớp chạy nền và xoá kho đệm erp-* trên máy. */
export function removeServiceWorkers(): void {
  if (typeof window === "undefined") return;
  const nav = getNavigator();
  if (nav && "serviceWorker" in nav) {
    try {
      nav.serviceWorker
        .getRegistrations()
        .then((regs) => Promise.all(regs.map((r) => r.unregister())))
        .catch(() => {});
    } catch {
      // bỏ qua
    }
  }
  const store = getCacheStorage();
  if (store && typeof store.keys === "function") {
    try {
      store
        .keys()
        .then((keys) => Promise.all(keys.filter((k) => k.startsWith(CACHE_PREFIX)).map((k) => store.delete(k))))
        .catch(() => {});
    } catch {
      // bỏ qua
    }
  }
}

/**
 * Kết thúc phiên (endSession): xoá sạch mọi kho Cache Storage trên origin ERP, sau đó báo lớp chạy nền
 * nạp lại 2 tệp tĩnh cố định (trang mất mạng + biểu tượng). Không ném lỗi, không chặn luồng đăng xuất (EI-1 AC6).
 */
export function clearAppCaches(): Promise<void> {
  const store = getCacheStorage();
  if (!store || typeof store.keys !== "function") {
    return Promise.resolve();
  }
  return Promise.resolve()
    .then(() => store.keys())
    .then((keys) => Promise.all(keys.map((k) => store.delete(k))))
    .then(() => {
      const nav = getNavigator();
      nav?.serviceWorker?.controller?.postMessage({ type: "erp-reprecache" });
    })
    .catch(() => {
      // Nuốt mọi lỗi truy cập Cache Storage hoặc gửi tin
    });
}
