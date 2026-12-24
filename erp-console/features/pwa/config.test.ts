// EI-1 AC1, AC2: kiểm cấu hình cờ NEXT_PUBLIC_PWA_MODE cho ERP console (02b §2, §3.4).
import { readFileSync } from "node:fs";
import { afterEach, describe, expect, it, vi } from "vitest";
import { resolvePwaConfig } from "./config";

describe("resolvePwaConfig (EI-1 AC1)", () => {
  it("vắng cờ, rỗng, 'off' hoặc giá trị lạ đều trả về chế độ off", () => {
    for (const raw of [undefined, "", "off", "dev", "STAGING", "true", "1"]) {
      const cfg = resolvePwaConfig(raw);
      expect(cfg.mode, String(raw)).toBe("off");
      expect(cfg.enabled).toBe(false);
      expect(cfg.manifestHref).toBeNull();
      expect(cfg.appName).toBe("Cá Về Quản lý");
      expect(cfg.appShortName).toBe("CV Quản lý");
      expect(cfg.themeColor).toBe("#FBFBFC");
    }
  });

  it("staging: trỏ manifest bản thử, tên ngắn 'CV QL thử' <= 12 ký tự, màu cam đất #B45309", () => {
    const cfg = resolvePwaConfig("staging");
    expect(cfg.mode).toBe("staging");
    expect(cfg.enabled).toBe(true);
    expect(cfg.manifestHref).toBe("/manifest.staging.webmanifest");
    expect(cfg.appName).toBe("Cá Về Quản lý (thử)");
    expect(cfg.appShortName).toBe("CV QL thử");
    expect([...cfg.appShortName].length).toBeLessThanOrEqual(12);
    expect(cfg.themeColor).toBe("#B45309");
  });

  it("production: trỏ manifest bản thật, tên ngắn 'CV Quản lý' <= 12 ký tự, màu nền sáng #FBFBFC", () => {
    const cfg = resolvePwaConfig("production");
    expect(cfg.mode).toBe("production");
    expect(cfg.enabled).toBe(true);
    expect(cfg.manifestHref).toBe("/manifest.webmanifest");
    expect(cfg.appName).toBe("Cá Về Quản lý");
    expect(cfg.appShortName).toBe("CV Quản lý");
    expect([...cfg.appShortName].length).toBeLessThanOrEqual(12);
    expect(cfg.themeColor).toBe("#FBFBFC");
  });
});

describe("hằng xuất cấp module theo process.env.NEXT_PUBLIC_PWA_MODE", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.resetModules();
  });

  it("viết nguyên văn process.env.NEXT_PUBLIC_PWA_MODE để Next thay lúc build", () => {
    const src = readFileSync(new URL("./config.ts", import.meta.url), "utf8");
    expect(src).toContain("process.env.NEXT_PUBLIC_PWA_MODE");
  });

  it("đọc lại module theo từng giá trị NEXT_PUBLIC_PWA_MODE", async () => {
    vi.stubEnv("NEXT_PUBLIC_PWA_MODE", "staging");
    vi.resetModules();
    const stagingMod = await import("./config");
    expect(stagingMod.PWA_MODE).toBe("staging");
    expect(stagingMod.PWA_ENABLED).toBe(true);
    expect(stagingMod.MANIFEST_HREF).toBe("/manifest.staging.webmanifest");
    expect(stagingMod.APP_SHORT_NAME).toBe("CV QL thử");
    expect(stagingMod.THEME_COLOR).toBe("#B45309");

    vi.stubEnv("NEXT_PUBLIC_PWA_MODE", "production");
    vi.resetModules();
    const prodMod = await import("./config");
    expect(prodMod.PWA_MODE).toBe("production");
    expect(prodMod.PWA_ENABLED).toBe(true);
    expect(prodMod.MANIFEST_HREF).toBe("/manifest.webmanifest");
    expect(prodMod.APP_SHORT_NAME).toBe("CV Quản lý");
    expect(prodMod.THEME_COLOR).toBe("#FBFBFC");

    vi.stubEnv("NEXT_PUBLIC_PWA_MODE", "");
    vi.resetModules();
    const offMod = await import("./config");
    expect(offMod.PWA_MODE).toBe("off");
    expect(offMod.PWA_ENABLED).toBe(false);
    expect(offMod.MANIFEST_HREF).toBeNull();
  });
});
