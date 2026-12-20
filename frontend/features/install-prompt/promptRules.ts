import type { BrowserPlatform, InAppHostOs } from "./browserDetect";

/**
 * Luật hiển thị thanh cài app trên cùng và chọn nhánh màn `/install-app/` (shop-install-topbar IT-1, IT-2).
 * Hàm thuần không phụ thuộc DOM/storage.
 */
export const DISMISS_DAYS = 7;
export const DISMISS_MS = DISMISS_DAYS * 24 * 60 * 60 * 1000;
export const INSTALL_PROMPT_BUTTON_LABEL = "Cài đặt";

/**
 * Các đường dẫn cấm hiện thanh cài ở chế độ mặc định (IT-1-AC6, cộng chính màn hướng dẫn `/install-app/`).
 * Riêng `/shop/orders/` khi đơn đã thanh toán xong thì `OrderScreen` truyền `context = "order_paid"`.
 */
export const FORBIDDEN_PATHS = ["/shop/cart/", "/shop/checkout/", "/shop/orders/", "/install-app/"] as const;

export type InstallPromptContext = "default" | "order_paid" | "off";

export type PromptVariant = "native_install" | "guide_link";

export type InstallGuideBranch =
  | "pwa_disabled"
  | "already_in_app"
  | "in_app"
  | "ios_safari"
  | "ios_other"
  | "android_native"
  | "android_manual"
  | "desktop";

export type InstallGuideTab = "ios" | "android";

export const INSTALL_TAB_LABELS: Record<InstallGuideTab, string> = {
  ios: "iPhone (Safari)",
  android: "Android (Chrome)",
};

export interface DefaultInstallTabInput {
  platform: BrowserPlatform;
  inAppHostOs?: InAppHostOs;
}

export interface PromptRuleInput {
  platform: BrowserPlatform;
  standalone: boolean;
  pwaEnabled: boolean;
  hasInstallEvent: boolean;
  visits?: number;
  dismissedAt: number | null;
  installed: boolean;
  context: InstallPromptContext;
  pathname: string;
  now: number;
}

export interface InstallGuideInput {
  pwaEnabled: boolean;
  standalone: boolean;
  platform: BrowserPlatform;
  hasInstallEvent: boolean;
}

/** Chuẩn hoá đường dẫn về dạng có dấu `/` đầu và `/` cuối để so khớp đường dẫn. */
export function normalizePathname(pathname: string): string {
  const clean = (pathname || "/").split(/[?#]/)[0].trim();
  if (!clean || clean === "/") return "/";
  const withLeading = clean.startsWith("/") ? clean : `/${clean}`;
  const trimmed = withLeading.replace(/\/+$/, "");
  return trimmed ? `${trimmed}/` : "/";
}

export function isForbiddenPath(pathname: string): boolean {
  const normalized = normalizePathname(pathname);
  return (FORBIDDEN_PATHS as readonly string[]).some(
    (prefix) => normalized === prefix || normalized.startsWith(prefix)
  );
}

export function isWithinDismissCooldown(dismissedAt: number | null | undefined, now: number): boolean {
  if (typeof dismissedAt !== "number" || !Number.isFinite(dismissedAt)) return false;
  return now - dismissedAt < DISMISS_MS;
}

export function shouldShow(input: PromptRuleInput): PromptVariant | null {
  // 1. Cờ môi trường tắt, đang chạy trong app đã cài, hoặc máy đã cài xong (IT-1-AC3, IT-1-AC7).
  if (!input.pwaEnabled || input.standalone || input.installed) return null;

  // 2. Đang trong 7 ngày ẩn sau khi bấm nút X (IT-1-AC2, IT-1-AC8).
  if (isWithinDismissCooldown(input.dismissedAt, input.now)) return null;

  // 3. Ngữ cảnh trang và nơi cấm (IT-1-AC1, IT-1-AC6). Hiện ngay từ lần mở đầu tiên.
  if (input.context === "off") return null;
  const normalized = normalizePathname(input.pathname);
  if (normalized === "/install-app/" || normalized.startsWith("/install-app/")) return null;
  if (input.context === "default" && isForbiddenPath(normalized)) return null;

  // 4. Mọi trình duyệt điện thoại đều hiện thanh; máy tính và chuỗi lạ không hiện (IT-1-AC1, IT-1-AC5, IT-1-AC7).
  switch (input.platform) {
    case "android":
      return input.hasInstallEvent ? "native_install" : "guide_link";
    case "in_app":
    case "ios_safari":
    case "ios_other":
      return "guide_link";
    case "desktop":
    case "unknown":
    default:
      return null;
  }
}

export function resolveInstallGuideBranch(input: InstallGuideInput): InstallGuideBranch {
  if (!input.pwaEnabled) return "pwa_disabled";
  if (input.standalone) return "already_in_app";

  switch (input.platform) {
    case "in_app":
      return "in_app";
    case "ios_safari":
      return "ios_safari";
    case "ios_other":
      return "ios_other";
    case "android":
      return input.hasInstallEvent ? "android_native" : "android_manual";
    case "desktop":
    case "unknown":
    default:
      return "desktop";
  }
}

/**
 * Chọn thẻ hướng dẫn mở sẵn trên `/install-app/` theo thiết bị (low-debt-cleanup LD-7-AC1):
 * - Android (kể cả trình duyệt nhúng Zalo/Facebook/Messenger chạy trên Android) -> `"android"`.
 * - iPhone / iPad, máy tính hoặc thiết bị lạ -> `"ios"`.
 */
export function resolveDefaultInstallTab(input: DefaultInstallTabInput): InstallGuideTab {
  if (input.platform === "android") return "android";
  if (input.platform === "in_app" && input.inAppHostOs === "android") return "android";
  return "ios";
}
