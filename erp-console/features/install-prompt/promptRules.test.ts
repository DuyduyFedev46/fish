// EI-1 AC3, AC4, AC5: kiểm bảng luật hiển thị thanh Cài đặt và màn hướng dẫn /install-app/ cho ERP (02b §4.2, §4.3).
import { describe, expect, it } from "vitest";
import { detectAndroidBrowser, detectInAppHostOs, detectPlatform } from "./browserDetect";
import { focusMainContent } from "./focusMain";
import {
  INSTALL_PROMPT_BUTTON_LABEL,
  INSTALL_PROMPT_GUIDE_TEXT_LABEL,
  INSTALL_TAB_LABELS,
  resolveDefaultInstallTab,
  resolveInstallGuideBranch,
  shouldShow,
  type PromptRuleInput,
} from "./promptRules";

const BASE_INPUT: PromptRuleInput = {
  platform: "android",
  standalone: false,
  pwaEnabled: true,
  hasInstallEvent: true,
  dismissedAt: null,
  installed: false,
  pathname: "/login/",
};

describe("promptRules.shouldShow (EI-1 AC3, AC5, 02b §4.2)", () => {
  it("nhãn nút cài đặt và liên kết hướng dẫn đúng hợp đồng", () => {
    expect(INSTALL_PROMPT_BUTTON_LABEL).toBe("Cài đặt");
    expect(INSTALL_PROMPT_GUIDE_TEXT_LABEL).toBe("Xem cách cài");
    expect(INSTALL_TAB_LABELS).toEqual({
      ios: "iPhone (Safari)",
      android: "Android (Chrome)",
    });
  });

  it("ẩn khi cờ tắt, đang mở trong app standalone hoặc máy đã cài", () => {
    expect(shouldShow({ ...BASE_INPUT, pwaEnabled: false })).toBeNull();
    expect(shouldShow({ ...BASE_INPUT, standalone: true })).toBeNull();
    expect(shouldShow({ ...BASE_INPUT, installed: true })).toBeNull();
  });

  it("đã bấm X (dismissedAt có giá trị) -> ẩn vĩnh viễn theo máy (không hiện lại sau 7 ngày)", () => {
    const t0 = Date.UTC(2026, 11, 24, 9, 0, 0);
    expect(shouldShow({ ...BASE_INPUT, dismissedAt: t0 })).toBeNull();
    expect(shouldShow({ ...BASE_INPUT, dismissedAt: 1 })).toBeNull();
  });

  it("ẩn trên /install-app/ và các trang in /print/*; hiện trên /login/ và các trang console", () => {
    for (const forbidden of [
      "/install-app/",
      "/install-app",
      "/print/",
      "/print/label/",
      "/print/label/?note=10",
      "/print/pick-sheet/",
    ]) {
      expect(shouldShow({ ...BASE_INPUT, pathname: forbidden }), forbidden).toBeNull();
    }

    for (const allowed of ["/", "/login/", "/overview/", "/orders/", "/inventory/"]) {
      expect(shouldShow({ ...BASE_INPUT, pathname: allowed }), allowed).toBe("native_install");
    }
  });

  it("theo nền tảng: Android/máy tính có sự kiện -> native_install; iPhone/Android không sự kiện -> guide_link; máy tính không sự kiện -> guide_text", () => {
    expect(shouldShow({ ...BASE_INPUT, platform: "android", hasInstallEvent: true })).toBe("native_install");
    expect(shouldShow({ ...BASE_INPUT, platform: "android", hasInstallEvent: false })).toBe("guide_link");

    expect(shouldShow({ ...BASE_INPUT, platform: "ios_safari", hasInstallEvent: false })).toBe("guide_link");
    expect(shouldShow({ ...BASE_INPUT, platform: "ios_other", hasInstallEvent: true })).toBe("guide_link");
    expect(shouldShow({ ...BASE_INPUT, platform: "in_app", hasInstallEvent: true })).toBe("guide_link");

    expect(shouldShow({ ...BASE_INPUT, platform: "desktop", hasInstallEvent: true })).toBe("native_install");
    expect(shouldShow({ ...BASE_INPUT, platform: "desktop", hasInstallEvent: false })).toBe("guide_text");

    expect(shouldShow({ ...BASE_INPUT, platform: "unknown", hasInstallEvent: false })).toBeNull();
  });
});

describe("resolveDefaultInstallTab & resolveInstallGuideBranch (EI-1 AC4, 02b §4.3)", () => {
  it("chọn thẻ mặc định: Android -> android, còn lại (iPhone, máy tính, lạ) -> ios", () => {
    expect(resolveDefaultInstallTab({ platform: "android" })).toBe("android");
    expect(resolveDefaultInstallTab({ platform: "in_app", inAppHostOs: "android" })).toBe("android");
    expect(resolveDefaultInstallTab({ platform: "in_app", inAppHostOs: "ios" })).toBe("ios");
    expect(resolveDefaultInstallTab({ platform: "ios_safari" })).toBe("ios");
    expect(resolveDefaultInstallTab({ platform: "ios_other" })).toBe("ios");
    expect(resolveDefaultInstallTab({ platform: "desktop" })).toBe("ios");
    expect(resolveDefaultInstallTab({ platform: "unknown" })).toBe("ios");
  });

  it("chọn nhánh hướng dẫn trên /install-app/", () => {
    expect(
      resolveInstallGuideBranch({ pwaEnabled: false, standalone: true, platform: "android", hasInstallEvent: true })
    ).toBe("pwa_disabled");
    expect(
      resolveInstallGuideBranch({ pwaEnabled: true, standalone: true, platform: "ios_safari", hasInstallEvent: false })
    ).toBe("already_in_app");
    expect(
      resolveInstallGuideBranch({ pwaEnabled: true, standalone: false, platform: "android", hasInstallEvent: true })
    ).toBe("android_native");
    expect(
      resolveInstallGuideBranch({ pwaEnabled: true, standalone: false, platform: "android", hasInstallEvent: false })
    ).toBe("android_manual");
    expect(
      resolveInstallGuideBranch({ pwaEnabled: true, standalone: false, platform: "desktop", hasInstallEvent: false })
    ).toBe("desktop");
    expect(
      resolveInstallGuideBranch({ pwaEnabled: true, standalone: false, platform: "ios_safari", hasInstallEvent: false })
    ).toBe("ios_safari");
  });
});

describe("browserDetect & focusMain", () => {
  it("nhận diện đúng UA iPhone, Android, Chrome/Firefox máy tính", () => {
    expect(
      detectPlatform(
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 Version/17.5 Mobile/15E148 Safari/604.1",
        5
      )
    ).toBe("ios_safari");
    expect(
      detectPlatform(
        "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 Chrome/126.0.0.0 Mobile Safari/537.36",
        5
      )
    ).toBe("android");
    expect(
      detectPlatform("Mozilla/5.0 (X11; Linux x86_64; rv:127.0) Gecko/20100101 Firefox/127.0", 0)
    ).toBe("desktop");
    expect(detectAndroidBrowser("SamsungBrowser/25.0")).toBe("samsung");
    expect(detectInAppHostOs("Android 14 Zalo/24.06", 5)).toBe("android");
  });

  it("focusMainContent ưu tiên #main (Shell), lùi về .login (LoginScreen) với preventScroll", () => {
    const focused: Array<{ target: string; opts: unknown }> = [];
    const shellDoc = {
      getElementById: (id: string) =>
        id === "main" ? { focus: (opts?: FocusOptions) => focused.push({ target: "#main", opts }) } : null,
      querySelector: () => ({ focus: (opts?: FocusOptions) => focused.push({ target: ".login", opts }) }),
    };
    focusMainContent(shellDoc, (cb) => cb());
    expect(focused).toEqual([{ target: "#main", opts: { preventScroll: true } }]);

    focused.length = 0;
    const loginDoc = {
      getElementById: () => null,
      querySelector: (sel: string) =>
        sel === ".login" ? { focus: (opts?: FocusOptions) => focused.push({ target: ".login", opts }) } : null,
    };
    focusMainContent(loginDoc, (cb) => cb());
    expect(focused).toEqual([{ target: ".login", opts: { preventScroll: true } }]);
  });
});
