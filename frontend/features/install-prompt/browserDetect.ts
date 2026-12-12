import { isIOS } from "@/features/pwa/displayMode";

/**
 * Nhận diện nền tảng trình duyệt để chọn biến thể gợi ý cài app (shop-install-app S4–S6, 02b §5.3).
 * Hàm thuần, nhận User-Agent và maxTouchPoints để kiểm thử độc lập không cần trình duyệt.
 */
export type BrowserPlatform =
  | "in_app"
  | "ios_safari"
  | "ios_other"
  | "android"
  | "desktop"
  | "unknown";

const IN_APP_PATTERN = /Zalo|FBAN|FBAV|FB_IAB|FBIOS|Messenger|Instagram/i;
const IOS_OTHER_BROWSER_PATTERN = /CriOS|FxiOS|EdgiOS|OPiOS|GSA|YaBrowser|CocCoc|coc_coc_browser|DuckDuckGo/i;
const DESKTOP_OS_PATTERN = /Windows NT|Macintosh|X11|CrOS|Linux/i;

export function detectPlatform(
  ua: string = typeof navigator === "undefined" ? "" : navigator.userAgent,
  maxTouchPoints: number = typeof navigator === "undefined" ? 0 : navigator.maxTouchPoints
): BrowserPlatform {
  const raw = (ua ?? "").trim();
  if (!raw) return "unknown";

  // 1. Trình duyệt nhúng (Zalo, Facebook, Messenger, Instagram) xét trước cả Android lẫn iOS (02a §2.1, 02b §5.3).
  if (IN_APP_PATTERN.test(raw)) return "in_app";

  // 2. iPhone / iPad (gồm iPadOS 13+ báo Macintosh có cảm ứng đa điểm).
  if (isIOS(raw, maxTouchPoints)) {
    return IOS_OTHER_BROWSER_PATTERN.test(raw) ? "ios_other" : "ios_safari";
  }

  // 3. Điện thoại / máy tính bảng Android.
  if (/Android/i.test(raw)) return "android";

  // 4. Máy tính để bàn (Windows, macOS, Linux, ChromeOS không có Mobi).
  if (DESKTOP_OS_PATTERN.test(raw) && !/Mobi/i.test(raw)) return "desktop";

  // 5. Chuỗi lạ không chắc chắn: im lặng, không gợi ý sai (S6-AC2).
  return "unknown";
}
