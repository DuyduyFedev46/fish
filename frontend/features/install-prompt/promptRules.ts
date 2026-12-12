import type { BrowserPlatform } from "./browserDetect";

/**
 * Luật hiển thị dải gợi ý cài app Cá Về (shop-install-app S4–S6, BR-BH-34, 02b §5.3).
 * Hàm thuần không phụ thuộc DOM/storage.
 */
export const DISMISS_DAYS = 30;
export const DISMISS_MS = DISMISS_DAYS * 24 * 60 * 60 * 1000;

/** Danh sách đường dẫn cho phép hiện gợi ý ở chế độ mặc định (02b §5.3). */
export const ALLOWED_PATHS = ["/", "/shop/", "/blog/", "/about/"] as const;

export type InstallPromptContext = "default" | "order_paid" | "off";

export type PromptVariant =
  | "android_install"
  | "ios_guide"
  | "ios_open_safari"
  | "in_app_hint";

export interface PromptRuleInput {
  platform: BrowserPlatform;
  standalone: boolean;
  pwaEnabled: boolean;
  hasInstallEvent: boolean;
  visits: number;
  dismissedAt: number | null;
  installed: boolean;
  context: InstallPromptContext;
  pathname: string;
  now: number;
  /** Đang có thanh giỏ/mua dính đáy trên điện thoại (vd CartBar ở /shop/) -> nhường chỗ, tránh che nút mua (S4-AC1). */
  hasBottomOverlay?: boolean;
}

/** Chuẩn hoá đường dẫn về dạng có dấu `/` đầu và `/` cuối để so khớp ALLOWED_PATHS. */
export function normalizePathname(pathname: string): string {
  const clean = (pathname || "/").split(/[?#]/)[0].trim();
  if (!clean || clean === "/") return "/";
  const withLeading = clean.startsWith("/") ? clean : `/${clean}`;
  const trimmed = withLeading.replace(/\/+$/, "");
  return trimmed ? `${trimmed}/` : "/";
}

export function isAllowedPath(pathname: string): boolean {
  const normalized = normalizePathname(pathname);
  return (ALLOWED_PATHS as readonly string[]).includes(normalized);
}

export function isWithinDismissCooldown(dismissedAt: number | null | undefined, now: number): boolean {
  if (typeof dismissedAt !== "number" || !Number.isFinite(dismissedAt)) return false;
  return now - dismissedAt < DISMISS_MS;
}

export function shouldShow(input: PromptRuleInput): PromptVariant | null {
  // 1. Cờ môi trường tắt, đang chạy trong app đã cài, hoặc máy đã cài xong.
  if (!input.pwaEnabled || input.standalone || input.installed) return null;

  // 2. Đang trong 30 ngày ẩn sau khi bấm "Để sau" / "Đã thêm" / huỷ hộp hệ điều hành.
  if (isWithinDismissCooldown(input.dismissedAt, input.now)) return null;

  // 3. Ngữ cảnh trang và thời điểm gợi ý.
  if (input.context === "off") return null;
  if (input.hasBottomOverlay) return null;

  if (input.context === "default") {
    if (input.visits < 2) return null;
    if (!isAllowedPath(input.pathname)) return null;
  }

  // 4. Chọn biến thể theo nền tảng trình duyệt.
  switch (input.platform) {
    case "in_app":
      return "in_app_hint";
    case "android":
      return input.hasInstallEvent ? "android_install" : null;
    case "ios_safari":
      return "ios_guide";
    case "ios_other":
      return "ios_open_safari";
    case "desktop":
    case "unknown":
    default:
      return null;
  }
}
