// Cờ cài app ERP (EI-1 AC1, 02b §2). Đọc một chỗ duy nhất lúc build; vắng cờ hoặc giá trị lạ đều là "off".
export type PwaMode = "off" | "staging" | "production";

export interface PwaConfig {
  mode: PwaMode;
  enabled: boolean;
  manifestHref: string | null;
  appName: string;
  appShortName: string;
  themeColor: string;
}

const PROD_THEME_COLOR = "#FBFBFC";
const STAGING_THEME_COLOR = "#B45309";

export function resolvePwaConfig(rawMode: string | undefined): PwaConfig {
  const mode: PwaMode = rawMode === "staging" || rawMode === "production" ? rawMode : "off";
  if (mode === "staging") {
    return {
      mode,
      enabled: true,
      manifestHref: "/manifest.staging.webmanifest",
      appName: "Cá Về Quản lý (thử)",
      appShortName: "CV QL thử",
      themeColor: STAGING_THEME_COLOR,
    };
  }
  if (mode === "production") {
    return {
      mode,
      enabled: true,
      manifestHref: "/manifest.webmanifest",
      appName: "Cá Về Quản lý",
      appShortName: "CV Quản lý",
      themeColor: PROD_THEME_COLOR,
    };
  }
  return {
    mode: "off",
    enabled: false,
    manifestHref: null,
    appName: "Cá Về Quản lý",
    appShortName: "CV Quản lý",
    themeColor: PROD_THEME_COLOR,
  };
}

// Phải viết nguyên văn process.env.NEXT_PUBLIC_PWA_MODE để Next thay giá trị lúc đóng gói tĩnh.
const current = resolvePwaConfig(process.env.NEXT_PUBLIC_PWA_MODE);

export const PWA_MODE: PwaMode = current.mode;
export const PWA_ENABLED: boolean = current.enabled;
export const MANIFEST_HREF: string | null = current.manifestHref;
export const APP_NAME: string = current.appName;
export const APP_SHORT_NAME: string = current.appShortName;
export const THEME_COLOR: string = current.themeColor;
