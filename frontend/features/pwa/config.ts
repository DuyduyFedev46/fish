// Cờ cài app (shop-install-app S1-AC6). Đọc lúc build; vắng cờ hoặc giá trị lạ đều là "off".
export type PwaMode = "off" | "staging" | "production";

function readMode(): PwaMode {
  const v = process.env.NEXT_PUBLIC_PWA_MODE; // phải viết nguyên văn để Next thay giá trị lúc build
  return v === "staging" || v === "production" ? v : "off";
}

export const PWA_MODE: PwaMode = readMode();
export const PWA_ENABLED = PWA_MODE !== "off";
export const MANIFEST_HREF: string | null =
  PWA_MODE === "staging" ? "/manifest.staging.webmanifest" : PWA_MODE === "production" ? "/manifest.webmanifest" : null;
export const APP_SHORT_NAME = PWA_MODE === "staging" ? "Cá Về (thử)" : "Cá Về";
