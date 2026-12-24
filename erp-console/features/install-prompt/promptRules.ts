import type { BrowserPlatform, InAppHostOs } from "./browserDetect";

/**
 * Luật hiển thị thanh Cài đặt ở đầu trang quản lý và chọn nhánh màn `/install-app/` (EI-1 AC3, AC4, AC5, 02b §4.2, §4.3).
 * Hàm thuần không phụ thuộc DOM/storage.
 */
export const INSTALL_PROMPT_BUTTON_LABEL = "Cài đặt";
export const INSTALL_PROMPT_GUIDE_TEXT_LABEL = "Xem cách cài";

/** Đường dẫn không hiện thanh gợi ý cài: trang hướng dẫn cài và các trang in tem / in phiếu. */
export const FORBIDDEN_PATHS = ["/install-app/", "/print/"] as const;

export type PromptVariant = "native_install" | "guide_link" | "guide_text";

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
  dismissedAt: number | null;
  installed: boolean;
  pathname: string;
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

export function shouldShow(input: PromptRuleInput): PromptVariant | null {
  // 1. Cờ tắt, đang chạy trong app đã cài, hoặc máy đã cài xong (EI-1 AC5).
  if (!input.pwaEnabled || input.standalone || input.installed) return null;

  // 2. Đã bấm nút X -> ẩn vĩnh viễn theo máy (02b §4.2, §8).
  if (typeof input.dismissedAt === "number" && Number.isFinite(input.dismissedAt)) return null;

  // 3. Đường dẫn bắt đầu /install-app/ hoặc /print/ -> ẩn (EI-1 AC5, 02b §4.2).
  if (isForbiddenPath(input.pathname)) return null;

  // 4. Theo nền tảng (EI-1 AC3, ngoài đường thuận, 02b §4.2).
  switch (input.platform) {
    case "android":
      return input.hasInstallEvent ? "native_install" : "guide_link";
    case "desktop":
      return input.hasInstallEvent ? "native_install" : "guide_text";
    case "ios_safari":
    case "ios_other":
    case "in_app":
      return "guide_link";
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
 * Chọn thẻ hướng dẫn mở sẵn trên `/install-app/` theo thiết bị (EI-1 AC4, 02b §4.3):
 * - Android (kể cả trình duyệt nhúng trên Android) -> `"android"`.
 * - iPhone / iPad, máy tính hoặc thiết bị lạ -> `"ios"`.
 */
export function resolveDefaultInstallTab(input: DefaultInstallTabInput): InstallGuideTab {
  if (input.platform === "android") return "android";
  if (input.platform === "in_app" && input.inAppHostOs === "android") return "android";
  return "ios";
}
