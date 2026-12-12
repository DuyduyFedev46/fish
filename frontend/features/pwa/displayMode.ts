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
