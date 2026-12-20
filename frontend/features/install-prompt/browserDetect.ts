import { isIOS } from "@/features/pwa/displayMode";

/**
 * Nhận diện nền tảng trình duyệt cho thanh gợi ý cài trên cùng và màn `/install-app/` (IT-1, IT-2).
 * Hàm thuần, nhận User-Agent và maxTouchPoints để kiểm thử độc lập không cần trình duyệt.
 */
export type BrowserPlatform =
  | "in_app"
  | "ios_safari"
  | "ios_other"
  | "android"
  | "desktop"
  | "unknown";

export type AndroidBrowser = "samsung" | "firefox" | "chromium" | "other";

export type InAppHostOs = "ios" | "android" | "other";

const IN_APP_PATTERN = /Zalo|FBAN|FBAV|FB_IAB|FBIOS|Messenger|Instagram/i;
const IOS_OTHER_BROWSER_PATTERN = /CriOS|FxiOS|EdgiOS|OPiOS|OPT\/|GSA|YaBrowser|CocCoc|coc_coc_browser|DuckDuckGo|Brave/i;
const ANDROID_PATTERN = /Android|SamsungBrowser/i;
const DESKTOP_OS_PATTERN = /Windows NT|Macintosh|X11|CrOS|Linux/i;

export function detectPlatform(
  ua: string = typeof navigator === "undefined" ? "" : navigator.userAgent,
  maxTouchPoints: number = typeof navigator === "undefined" ? 0 : navigator.maxTouchPoints
): BrowserPlatform {
  const raw = (ua ?? "").trim();
  if (!raw) return "unknown";

  // 1. Trình duyệt nhúng (Zalo, Facebook, Messenger, Instagram) xét trước cả Android lẫn iOS.
  if (IN_APP_PATTERN.test(raw)) return "in_app";

  // 2. iPhone / iPad (gồm iPadOS 13+ báo Macintosh có cảm ứng đa điểm).
  if (isIOS(raw, maxTouchPoints)) {
    return IOS_OTHER_BROWSER_PATTERN.test(raw) ? "ios_other" : "ios_safari";
  }

  // 3. Điện thoại / máy tính bảng Android (gồm Samsung Internet kể cả khi bật chế độ trang máy tính).
  if (ANDROID_PATTERN.test(raw)) return "android";

  // 4. Máy tính để bàn (Windows, macOS, Linux, ChromeOS không có Mobi).
  if (DESKTOP_OS_PATTERN.test(raw) && !/Mobi/i.test(raw)) return "desktop";

  // 5. Chuỗi lạ không chắc chắn: không hiện thanh tự động để tránh gợi ý sai.
  return "unknown";
}

export function detectAndroidBrowser(
  ua: string = typeof navigator === "undefined" ? "" : navigator.userAgent
): AndroidBrowser {
  const raw = (ua ?? "").trim();
  if (/SamsungBrowser/i.test(raw)) return "samsung";
  if (/Firefox|Fenix/i.test(raw)) return "firefox";
  if (/Chrome|EdgA/i.test(raw)) return "chromium";
  return "other";
}

export function detectInAppHostOs(
  ua: string = typeof navigator === "undefined" ? "" : navigator.userAgent,
  maxTouchPoints: number = typeof navigator === "undefined" ? 0 : navigator.maxTouchPoints
): InAppHostOs {
  const raw = (ua ?? "").trim();
  if (isIOS(raw, maxTouchPoints)) return "ios";
  if (ANDROID_PATTERN.test(raw)) return "android";
  return "other";
}
