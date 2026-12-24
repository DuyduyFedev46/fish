// Nhận diện app ERP đã cài (EI-1 AC2, AC5, 02b §1, §3.3). Khoá lưu chỉ là cờ kỹ thuật theo máy, không chứa dữ liệu cá nhân.
export const APP_LAUNCHED_KEY = "erp_app_launched_v1";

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
  // iPadOS 13+ báo "Macintosh" nhưng có màn hình cảm ứng đa điểm.
  return /iPhone|iPad|iPod/i.test(ua) || (/Macintosh/i.test(ua) && maxTouchPoints > 1);
}

/** Ghi nhận máy từng mở trang quản lý từ biểu tượng app đã cài. */
export function rememberStandaloneLaunch(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(APP_LAUNCHED_KEY, "1");
  } catch {
    // bỏ qua
  }
}

/** Kiểm tra máy này (cùng bộ nhớ trình duyệt) đã từng mở ERP ở chế độ standalone chưa. */
export function hasLaunchedAsApp(): boolean {
  if (typeof window === "undefined") return false;
  try {
    return window.localStorage.getItem(APP_LAUNCHED_KEY) === "1";
  } catch {
    return false;
  }
}
