#!/usr/bin/env node
// Test thuần cho features/install-prompt (IT-1 thanh trên cùng & IT-2 màn /install-app/: nhận diện UA, lần mở 1, ẩn 7 ngày, nơi cấm, nhánh hướng dẫn, storage).
//   node scripts/test-install-prompt.mjs
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import vm from "node:vm";
import ts from "typescript";

const root = resolve(fileURLToPath(import.meta.url), "..", "..");

function transpile(relPath) {
  return ts.transpileModule(readFileSync(`${root}/${relPath}`, "utf8"), {
    compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2020 },
  }).outputText;
}

function toDataUrl(jsSource) {
  return `data:text/javascript;base64,${Buffer.from(jsSource).toString("base64")}`;
}

const displayModeJs = existsSync(`${root}/features/pwa/displayMode.ts`)
  ? transpile("features/pwa/displayMode.ts")
  : `
export function isIOS(ua = "", maxTouchPoints = 0) {
  return /iPhone|iPad|iPod/i.test(ua) || (/Macintosh/i.test(ua) && maxTouchPoints > 1);
}
`;
const displayModeUrl = toDataUrl(displayModeJs);

const browserDetectJs = transpile("features/install-prompt/browserDetect.ts").replace(
  /["']@\/features\/pwa\/displayMode["']/g,
  `"${displayModeUrl}"`
);
const browserDetectUrl = toDataUrl(browserDetectJs);

const promptRulesJs = transpile("features/install-prompt/promptRules.ts").replace(
  /["']\.\/browserDetect["']/g,
  `"${browserDetectUrl}"`
);
const promptRulesUrl = toDataUrl(promptRulesJs);

const installStorageUrl = toDataUrl(transpile("features/install-prompt/installStorage.ts"));

const reserveScriptJs = transpile("features/install-prompt/reserveScript.ts")
  .replace(/["']\.\/browserDetect["']/g, `"${browserDetectUrl}"`)
  .replace(/["']\.\/installStorage["']/g, `"${installStorageUrl}"`)
  .replace(/["']\.\/promptRules["']/g, `"${promptRulesUrl}"`);
const reserveScriptUrl = toDataUrl(reserveScriptJs);
const focusMainUrl = toDataUrl(transpile("features/install-prompt/focusMain.ts"));

const detect = await import(browserDetectUrl);
const rules = await import(promptRulesUrl);
const storage = await import(installStorageUrl);
const reserve = await import(reserveScriptUrl);
const focusMain = await import(focusMainUrl);

let total = 0;
let failed = 0;

function eq(name, got, want) {
  total++;
  const g = JSON.stringify(got);
  const w = JSON.stringify(want);
  if (g !== w) {
    failed++;
    console.log(`SAI  ${name}: được ${g}, cần ${w}`);
  }
}

// ---------------- 1. Nhận diện User-Agent (browserDetect.ts) ----------------
const UA = {
  chromeAndroid:
    "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.6478.122 Mobile Safari/537.36",
  edgeAndroid:
    "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36 EdgA/126.0.2592.68",
  samsungAndroid:
    "Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/25.0 Chrome/121.0.0.0 Mobile Safari/537.36",
  samsungDesktopMode:
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/25.0 Chrome/121.0.0.0 Safari/537.36",
  firefoxAndroid:
    "Mozilla/5.0 (Android 14; Mobile; rv:127.0) Gecko/127.0 Firefox/127.0",
  androidTablet:
    "Mozilla/5.0 (Linux; Android 14; Pixel Tablet) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
  safariIphone:
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1",
  chromeIphone:
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/126.0.6478.108 Mobile/15E148 Safari/604.1",
  firefoxIphone:
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) FxiOS/127.0 Mobile/15E148 Safari/605.1.15",
  coccocIphone:
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) coc_coc_browser/110.0 Mobile/15E148 Safari/604.1",
  ipadClassic:
    "Mozilla/5.0 (iPad; CPU OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1",
  ipadDesktopUa:
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
  zaloAndroid:
    "Mozilla/5.0 (Linux; Android 14; SM-S918B Build/UP1A.231005.007; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/125.0.6422.165 Mobile Safari/537.36 Zalo/24.06.01",
  zaloIos:
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 Zalo iOS/562",
  facebookIos:
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/21F79 [FBAN/FBIOS;FBAV/468.0.0.42.109;]",
  facebookAndroid:
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/126.0.0.0 Mobile Safari/537.36 [FB_IAB/FB4A;FBAV/468.0.0.45.108;]",
  messengerAndroid:
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36 [FBAN/MessengerLite;Messenger]",
  instagramIos:
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 Instagram 335.0.0.21.95",
  chromeDesktopMac:
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
  chromeDesktopWin:
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
  firefoxDesktopLinux:
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:127.0) Gecko/20100101 Firefox/127.0",
  unknownMobile: "Mozilla/5.0 (Mobile; KaiOS/2.5; rv:48.0) Gecko/48.0 Firefox/48.0",
  unknownBot: "MysteryDevice/1.0",
};

eq("UA Chrome Android", detect.detectPlatform(UA.chromeAndroid, 5), "android");
eq("UA Edge Android", detect.detectPlatform(UA.edgeAndroid, 5), "android");
eq("UA Samsung Internet Android", detect.detectPlatform(UA.samsungAndroid, 5), "android");
eq("UA Samsung Internet bật chế độ trang máy tính", detect.detectPlatform(UA.samsungDesktopMode, 5), "android");
eq("UA Firefox Android", detect.detectPlatform(UA.firefoxAndroid, 5), "android");
eq("UA Android máy tính bảng", detect.detectPlatform(UA.androidTablet, 5), "android");
eq("UA Safari iPhone", detect.detectPlatform(UA.safariIphone, 5), "ios_safari");
eq("UA Chrome iPhone", detect.detectPlatform(UA.chromeIphone, 5), "ios_other");
eq("UA Firefox iPhone", detect.detectPlatform(UA.firefoxIphone, 5), "ios_other");
eq("UA Cốc Cốc iPhone", detect.detectPlatform(UA.coccocIphone, 5), "ios_other");
eq("UA iPad cổ điển", detect.detectPlatform(UA.ipadClassic, 5), "ios_safari");
eq("UA iPad báo Macintosh (cảm ứng đa điểm)", detect.detectPlatform(UA.ipadDesktopUa, 5), "ios_safari");
eq("UA Mac để bàn (0 điểm chạm)", detect.detectPlatform(UA.ipadDesktopUa, 0), "desktop");
eq("UA Zalo Android (ưu tiên trước Android)", detect.detectPlatform(UA.zaloAndroid, 5), "in_app");
eq("UA Zalo iOS (ưu tiên trước iPhone)", detect.detectPlatform(UA.zaloIos, 5), "in_app");
eq("UA Facebook iOS", detect.detectPlatform(UA.facebookIos, 5), "in_app");
eq("UA Facebook Android", detect.detectPlatform(UA.facebookAndroid, 5), "in_app");
eq("UA Messenger", detect.detectPlatform(UA.messengerAndroid, 5), "in_app");
eq("UA Instagram", detect.detectPlatform(UA.instagramIos, 5), "in_app");
eq("UA Chrome máy tính Mac", detect.detectPlatform(UA.chromeDesktopMac, 0), "desktop");
eq("UA Chrome máy tính Windows", detect.detectPlatform(UA.chromeDesktopWin, 0), "desktop");
eq("UA Firefox máy tính Linux", detect.detectPlatform(UA.firefoxDesktopLinux, 0), "desktop");
eq("UA điện thoại lạ (KaiOS)", detect.detectPlatform(UA.unknownMobile, 1), "unknown");
eq("UA chuỗi lạ", detect.detectPlatform(UA.unknownBot, 0), "unknown");
eq("UA rỗng", detect.detectPlatform("", 0), "unknown");

eq("Nhánh trình duyệt Android: Samsung", detect.detectAndroidBrowser(UA.samsungAndroid), "samsung");
eq("Nhánh trình duyệt Android: Firefox", detect.detectAndroidBrowser(UA.firefoxAndroid), "firefox");
eq("Nhánh trình duyệt Android: Edge Chromium", detect.detectAndroidBrowser(UA.edgeAndroid), "chromium");
eq("Nhánh trình duyệt Android: Chrome", detect.detectAndroidBrowser(UA.chromeAndroid), "chromium");
eq("Hệ điều hành chủ của Zalo iOS", detect.detectInAppHostOs(UA.zaloIos, 5), "ios");
eq("Hệ điều hành chủ của Zalo Android", detect.detectInAppHostOs(UA.zaloAndroid, 5), "android");

// ---------------- 2. Luật hiển thị thanh trên cùng shouldShow (IT-1) ----------------
const T0 = Date.UTC(2026, 11, 20, 10, 0, 0);
const DAY = 24 * 60 * 60 * 1000;

const baseInput = {
  platform: "android",
  standalone: false,
  pwaEnabled: true,
  hasInstallEvent: true,
  visits: 1,
  dismissedAt: null,
  installed: false,
  context: "default",
  pathname: "/",
  now: T0,
};

eq("Hằng DISMISS_DAYS = 7", rules.DISMISS_DAYS, 7);

// Hiện ngay từ lần mở đầu tiên (IT-1-AC1)
eq("Lần mở đầu tiên (visits = 1) ở /: hiện native_install", rules.shouldShow({ ...baseInput, visits: 1 }), "native_install");
eq("visits = 0 (chưa kịp đếm) ở /: vẫn hiện native_install", rules.shouldShow({ ...baseInput, visits: 0 }), "native_install");
eq("Lần mở thứ 5 ở /: hiện native_install", rules.shouldShow({ ...baseInput, visits: 5 }), "native_install");
eq(
  "Đơn đã thanh toán (order_paid) ở lần mở 1 trên /shop/orders/: hiện native_install",
  rules.shouldShow({ ...baseInput, visits: 1, context: "order_paid", pathname: "/shop/orders/" }),
  "native_install"
);
eq("Ngữ cảnh off: không hiện", rules.shouldShow({ ...baseInput, context: "off" }), null);

// Ẩn 7 ngày sau khi bấm X (IT-1-AC2, IT-1-AC8)
eq("Vừa bấm X: ẩn ngay", rules.shouldShow({ ...baseInput, dismissedAt: T0, now: T0 }), null);
eq("Ngày thứ 6: vẫn ẩn", rules.shouldShow({ ...baseInput, dismissedAt: T0, now: T0 + 6 * DAY }), null);
eq(
  "Ngày thứ 6 ở trang order_paid: vẫn ẩn",
  rules.shouldShow({ ...baseInput, context: "order_paid", pathname: "/shop/orders/", dismissedAt: T0, now: T0 + 6 * DAY }),
  null
);
eq("Sát mốc 7 ngày thiếu 1 giây: vẫn ẩn", rules.shouldShow({ ...baseInput, dismissedAt: T0, now: T0 + 7 * DAY - 1000 }), null);
eq("Đúng đủ 7 ngày: hiện lại", rules.shouldShow({ ...baseInput, dismissedAt: T0, now: T0 + 7 * DAY }), "native_install");
eq("Ngày thứ 8: hiện lại", rules.shouldShow({ ...baseInput, dismissedAt: T0, now: T0 + 8 * DAY }), "native_install");
eq(
  "Khách cũ bấm Để sau cách đây 10 ngày (luật cũ 30 ngày): tính lại theo 7 ngày -> hiện lại (IT-1-AC8)",
  rules.shouldShow({ ...baseInput, dismissedAt: T0 - 10 * DAY, now: T0 }),
  "native_install"
);

// Cờ môi trường, standalone, đã cài (IT-1-AC3, IT-1-AC7)
eq("Cờ PWA tắt (production mặc định): không hiện", rules.shouldShow({ ...baseInput, pwaEnabled: false }), null);
eq(
  "Cờ PWA tắt ở order_paid: vẫn không hiện",
  rules.shouldShow({ ...baseInput, pwaEnabled: false, context: "order_paid", pathname: "/shop/orders/" }),
  null
);
eq("Đang mở trong app standalone: không hiện", rules.shouldShow({ ...baseInput, standalone: true }), null);
eq("Máy đã ghi cờ installed: không hiện", rules.shouldShow({ ...baseInput, installed: true }), null);

// Trang cho phép (gồm cả trang món /shop/item/ và /pages/) & nơi cấm (IT-1-AC1, IT-1-AC6)
for (const allowed of [
  "/",
  "/shop/",
  "/shop",
  "/shop/item/",
  "/shop/item/?code=CA01",
  "/blog/",
  "/blog",
  "/blog/?slug=recipe",
  "/about/",
  "/about",
  "/pages/",
  "/pages/?slug=terms",
]) {
  eq(`Trang được hiện ${allowed}`, rules.shouldShow({ ...baseInput, pathname: allowed }), "native_install");
}

for (const forbidden of [
  "/shop/cart/",
  "/shop/cart",
  "/shop/checkout/",
  "/shop/checkout",
  "/shop/orders/",
  "/shop/orders/?code=SO26122001",
  "/install-app/",
  "/install-app",
]) {
  eq(`Nơi cấm hiện ${forbidden}`, rules.shouldShow({ ...baseInput, pathname: forbidden }), null);
}
eq(
  "Chính trang /install-app/ luôn ẩn thanh kể cả khi truyền order_paid",
  rules.shouldShow({ ...baseInput, pathname: "/install-app/", context: "order_paid" }),
  null
);

// Mọi trình duyệt điện thoại đều hiện thanh; không sự kiện cài -> guide_link mở /install-app/ (IT-1-AC1, IT-1-AC5, IT-1-AC7)
eq(
  "Android chưa có / không có beforeinstallprompt (Firefox, ẩn danh, vừa huỷ hộp cài): vẫn hiện guide_link",
  rules.shouldShow({ ...baseInput, platform: "android", hasInstallEvent: false }),
  "guide_link"
);
eq(
  "Safari iPhone: hiện guide_link",
  rules.shouldShow({ ...baseInput, platform: "ios_safari", hasInstallEvent: false }),
  "guide_link"
);
eq(
  "Chrome iPhone: hiện guide_link",
  rules.shouldShow({ ...baseInput, platform: "ios_other", hasInstallEvent: false }),
  "guide_link"
);
eq(
  "Zalo/Facebook: hiện guide_link (kể cả có sự kiện cài giả trong WebView)",
  rules.shouldShow({ ...baseInput, platform: "in_app", hasInstallEvent: true }),
  "guide_link"
);
eq(
  "Máy tính: không hiện (kể cả có sự kiện cài)",
  rules.shouldShow({ ...baseInput, platform: "desktop", hasInstallEvent: true }),
  null
);
eq(
  "Chuỗi trình duyệt lạ: không hiện",
  rules.shouldShow({ ...baseInput, platform: "unknown", hasInstallEvent: false }),
  null
);

// ---------------- 3. Chọn nhánh màn /install-app/ resolveInstallGuideBranch (IT-2) ----------------
eq(
  "IT-2-AC9 cờ PWA tắt -> pwa_disabled",
  rules.resolveInstallGuideBranch({ pwaEnabled: false, standalone: false, platform: "ios_safari", hasInstallEvent: false }),
  "pwa_disabled"
);
eq(
  "IT-2-AC9 cờ PWA tắt thắng cả standalone -> pwa_disabled",
  rules.resolveInstallGuideBranch({ pwaEnabled: false, standalone: true, platform: "android", hasInstallEvent: true }),
  "pwa_disabled"
);
eq(
  "IT-1-AC7 đang mở trong app đã cài (standalone) -> already_in_app",
  rules.resolveInstallGuideBranch({ pwaEnabled: true, standalone: true, platform: "ios_safari", hasInstallEvent: false }),
  "already_in_app"
);
eq(
  "IT-2-AC1 Safari iPhone/iPad -> ios_safari",
  rules.resolveInstallGuideBranch({ pwaEnabled: true, standalone: false, platform: "ios_safari", hasInstallEvent: false }),
  "ios_safari"
);
eq(
  "IT-2-AC2 Chrome/Cốc Cốc trên iPhone -> ios_other",
  rules.resolveInstallGuideBranch({ pwaEnabled: true, standalone: false, platform: "ios_other", hasInstallEvent: false }),
  "ios_other"
);
eq(
  "IT-2-AC3/AC7 Zalo/Facebook/Messenger/Instagram -> in_app (kể cả có sự kiện cài)",
  rules.resolveInstallGuideBranch({ pwaEnabled: true, standalone: false, platform: "in_app", hasInstallEvent: true }),
  "in_app"
);
eq(
  "IT-2-AC4 Android không có sự kiện cài (Firefox, trình duyệt lạ) -> android_manual",
  rules.resolveInstallGuideBranch({ pwaEnabled: true, standalone: false, platform: "android", hasInstallEvent: false }),
  "android_manual"
);
eq(
  "IT-2-AC5 Chrome/Edge/Samsung Android có sự kiện cài -> android_native",
  rules.resolveInstallGuideBranch({ pwaEnabled: true, standalone: false, platform: "android", hasInstallEvent: true }),
  "android_native"
);
eq(
  "IT-2-AC6 Máy tính -> desktop (kể cả có sự kiện cài)",
  rules.resolveInstallGuideBranch({ pwaEnabled: true, standalone: false, platform: "desktop", hasInstallEvent: true }),
  "desktop"
);
eq(
  "Chuỗi lạ mở /install-app/ -> desktop",
  rules.resolveInstallGuideBranch({ pwaEnabled: true, standalone: false, platform: "unknown", hasInstallEvent: false }),
  "desktop"
);

// ---------------- 4. Lưu trữ cờ kỹ thuật (installStorage.ts) ----------------
function createMemoryStorage(initial = {}) {
  const map = new Map(Object.entries(initial));
  return {
    map,
    getItem(k) {
      return map.has(k) ? map.get(k) : null;
    },
    setItem(k, v) {
      map.set(k, String(v));
    },
  };
}

const local = createMemoryStorage();
const session1 = createMemoryStorage();

eq("Đọc kho rỗng", storage.readPromptState(local), { visits: 0, dismissed_at: null, installed: false });
eq("Phiên 1 mở lần đầu -> visits = 1", storage.recordVisitOnce(local, session1).visits, 1);
eq("Phiên 1 chuyển trang -> giữ visits = 1", storage.recordVisitOnce(local, session1).visits, 1);
eq("Khoá phiên đánh dấu '1'", session1.getItem("shop_install_visit_v1"), "1");

const session2 = createMemoryStorage();
eq("Phiên 2 mới -> visits = 2", storage.recordVisitOnce(local, session2).visits, 2);

const afterDismiss = storage.recordPromptDismissed(T0, local);
eq("Ghi mốc bấm X ẩn 7 ngày", afterDismiss, { visits: 2, dismissed_at: T0, installed: false });

const afterInstall = storage.recordPromptInstalled(local);
eq("Ghi cờ đã cài", afterInstall, { visits: 2, dismissed_at: T0, installed: true });

// Chỉ tồn tại đúng khoá kỹ thuật tiếng Anh, không có thông tin cá nhân
eq("Chỉ có 1 khoá localStorage đúng tên hợp đồng", Array.from(local.map.keys()), ["shop_install_prompt_v1"]);
eq("Chỉ có 1 khoá sessionStorage đúng tên hợp đồng", Array.from(session2.map.keys()), ["shop_install_visit_v1"]);

// Chịu lỗi dữ liệu hỏng hoặc trình duyệt chặn storage
const brokenLocal = createMemoryStorage({ shop_install_prompt_v1: "{không phải json" });
eq("JSON hỏng không văng lỗi", storage.readPromptState(brokenLocal), { visits: 0, dismissed_at: null, installed: false });

const throwingStorage = {
  getItem() {
    throw new Error("SecurityError");
  },
  setItem() {
    throw new Error("QuotaExceededError");
  },
};
eq("Storage bị khoá không văng lỗi", storage.recordVisitOnce(throwingStorage, throwingStorage).visits >= 1, true);

// ---------------- 5. Chừa chỗ trước khi JS chạy & so khớp script inline với shouldShow (LD-1) ----------------
function runInlineReserveScript({
  pwaEnabled = true,
  ua = UA.chromeAndroid,
  maxTouchPoints = 5,
  standaloneMedia = false,
  navigatorStandalone = false,
  pathname = "/",
  localStorageMap = {},
  localStorageThrows = false,
  matchMediaThrows = false,
  now = T0,
  presetAttr = null,
} = {}) {
  const scriptSource = reserve.buildInstallPromptReserveScript(pwaEnabled);
  const attrs = new Map();
  if (presetAttr !== null) {
    attrs.set(reserve.INSTALL_PROMPT_RESERVE_ATTR, presetAttr);
  }

  const documentElement = {
    setAttribute(k, v) {
      attrs.set(String(k), String(v));
    },
    removeAttribute(k) {
      attrs.delete(String(k));
    },
    getAttribute(k) {
      return attrs.has(String(k)) ? attrs.get(String(k)) : null;
    },
  };

  const localStorage = {
    getItem(k) {
      if (localStorageThrows) throw new Error("SecurityError");
      return Object.prototype.hasOwnProperty.call(localStorageMap, k) ? localStorageMap[k] : null;
    },
  };

  const windowObj = {
    navigator: {
      userAgent: ua,
      maxTouchPoints,
      ...(navigatorStandalone ? { standalone: true } : {}),
    },
    location: { pathname },
    localStorage,
    matchMedia(query) {
      if (matchMediaThrows) throw new Error("NotSupportedError");
      return {
        matches: Boolean(standaloneMedia && String(query).includes("standalone")),
      };
    },
  };

  const sandbox = {
    window: windowObj,
    document: { documentElement },
    Date: { now: () => now },
    JSON,
    Array,
    isFinite,
  };
  if (scriptSource) {
    vm.runInNewContext(scriptSource, sandbox);
  }
  return documentElement.getAttribute(reserve.INSTALL_PROMPT_RESERVE_ATTR) === reserve.INSTALL_PROMPT_RESERVE_VALUE;
}

function checkReserveMatchesShouldShow(label, opts) {
  const {
    pwaEnabled = true,
    ua = UA.chromeAndroid,
    maxTouchPoints = 5,
    standaloneMedia = false,
    navigatorStandalone = false,
    pathname = "/",
    promptStateRaw = null,
    appLaunchedRaw = null,
    now = T0,
    hasInstallEvent = false,
  } = opts;

  const standalone = Boolean(standaloneMedia || navigatorStandalone);
  const parsed = storage.parsePromptState(promptStateRaw);
  const installed = parsed.installed || appLaunchedRaw === "1";
  const platform = detect.detectPlatform(ua, maxTouchPoints);

  const expectedShow =
    rules.shouldShow({
      platform,
      standalone,
      pwaEnabled,
      hasInstallEvent,
      visits: parsed.visits,
      dismissedAt: parsed.dismissed_at,
      installed,
      context: "default",
      pathname,
      now,
    }) !== null;

  const gotPure = reserve.shouldReserveInstallPrompt({
    pwaEnabled,
    userAgent: ua,
    maxTouchPoints,
    standalone,
    pathname,
    rawPromptStorage: promptStateRaw,
    rawAppLaunchedStorage: appLaunchedRaw,
    now,
  });

  const localStorageMap = {};
  if (promptStateRaw !== null) localStorageMap[storage.INSTALL_PROMPT_STORAGE_KEY] = promptStateRaw;
  if (appLaunchedRaw !== null) localStorageMap[reserve.APP_LAUNCHED_STORAGE_KEY] = appLaunchedRaw;

  const gotInline = runInlineReserveScript({
    pwaEnabled,
    ua,
    maxTouchPoints,
    standaloneMedia,
    navigatorStandalone,
    pathname,
    localStorageMap,
    now,
    // Đặt sẵn thuộc tính từ trang trước để kiểm cả nhánh gỡ thuộc tính khi không đủ điều kiện.
    presetAttr: reserve.INSTALL_PROMPT_RESERVE_VALUE,
  });

  eq(`LD-1 hàm thuần khớp shouldShow (${label})`, gotPure, expectedShow);
  if (pwaEnabled) {
    eq(`LD-1 script inline khớp shouldShow (${label})`, gotInline, expectedShow);
  }
}

eq("LD-1 tắt cờ PWA -> không sinh script inline", reserve.buildInstallPromptReserveScript(false), "");
checkReserveMatchesShouldShow("tắt cờ PWA", { pwaEnabled: false });

// Đối chiếu toàn bộ bảng User-Agent với shouldShow (có và không có sự kiện cài)
const uaCases = [
  ["Chrome Android (có sự kiện)", UA.chromeAndroid, 5, true],
  ["Chrome Android (chưa có sự kiện)", UA.chromeAndroid, 5, false],
  ["Edge Android", UA.edgeAndroid, 5, true],
  ["Samsung Internet", UA.samsungAndroid, 5, true],
  ["Samsung chế độ máy tính", UA.samsungDesktopMode, 5, false],
  ["Firefox Android", UA.firefoxAndroid, 5, false],
  ["Android tablet", UA.androidTablet, 5, false],
  ["Safari iPhone", UA.safariIphone, 5, false],
  ["Chrome iPhone", UA.chromeIphone, 5, false],
  ["Firefox iPhone", UA.firefoxIphone, 5, false],
  ["Cốc Cốc iPhone", UA.coccocIphone, 5, false],
  ["iPad cổ điển", UA.ipadClassic, 5, false],
  ["iPad báo Macintosh có cảm ứng", UA.ipadDesktopUa, 5, false],
  ["Mac để bàn 0 điểm chạm", UA.ipadDesktopUa, 0, true],
  ["Zalo Android", UA.zaloAndroid, 5, false],
  ["Zalo iOS", UA.zaloIos, 5, false],
  ["Facebook iOS", UA.facebookIos, 5, false],
  ["Facebook Android", UA.facebookAndroid, 5, false],
  ["Messenger Android", UA.messengerAndroid, 5, false],
  ["Instagram iOS", UA.instagramIos, 5, false],
  ["Chrome Mac", UA.chromeDesktopMac, 0, true],
  ["Chrome Windows", UA.chromeDesktopWin, 0, true],
  ["Firefox Linux", UA.firefoxDesktopLinux, 0, false],
  ["KaiOS lạ", UA.unknownMobile, 1, false],
  ["Bot lạ", UA.unknownBot, 0, false],
  ["UA rỗng", "", 0, false],
];
for (const [label, ua, tp, hasEv] of uaCases) {
  checkReserveMatchesShouldShow(`UA ${label}`, { ua, maxTouchPoints: tp, hasInstallEvent: hasEv });
}

// Đối chiếu mọi đường dẫn cho phép & nơi cấm
for (const pathname of [
  "/",
  "/shop/",
  "/shop",
  "/shop/item/",
  "/shop/item/?code=CA01",
  "/blog/",
  "/blog",
  "/about/",
  "/about",
  "/pages/",
  "/pages/?slug=terms",
  "/shop/cart/",
  "/shop/cart",
  "/shop/checkout/",
  "/shop/checkout",
  "/shop/orders/",
  "/shop/orders/?code=SO26122001",
  "/install-app/",
  "/install-app",
]) {
  checkReserveMatchesShouldShow(`path ${pathname}`, { pathname });
}

// Đối chiếu standalone, đã cài, từng mở như app và các mốc 7 ngày bấm X
checkReserveMatchesShouldShow("display-mode standalone", { standaloneMedia: true });
checkReserveMatchesShouldShow("iOS navigator.standalone", { ua: UA.safariIphone, navigatorStandalone: true });
checkReserveMatchesShouldShow("installed=true trong storage", {
  promptStateRaw: JSON.stringify({ visits: 2, dismissed_at: null, installed: true }),
});
checkReserveMatchesShouldShow("từng mở app shop_app_launched_v1=1", { appLaunchedRaw: "1" });
checkReserveMatchesShouldShow("vừa bấm X", {
  promptStateRaw: JSON.stringify({ visits: 1, dismissed_at: T0, installed: false }),
  now: T0,
});
checkReserveMatchesShouldShow("bấm X ngày thứ 6", {
  promptStateRaw: JSON.stringify({ visits: 1, dismissed_at: T0, installed: false }),
  now: T0 + 6 * DAY,
});
checkReserveMatchesShouldShow("bấm X sát 7 ngày thiếu 1 giây", {
  promptStateRaw: JSON.stringify({ visits: 1, dismissed_at: T0, installed: false }),
  now: T0 + 7 * DAY - 1000,
});
checkReserveMatchesShouldShow("bấm X đủ 7 ngày", {
  promptStateRaw: JSON.stringify({ visits: 1, dismissed_at: T0, installed: false }),
  now: T0 + 7 * DAY,
});
checkReserveMatchesShouldShow("bấm X ngày thứ 8", {
  promptStateRaw: JSON.stringify({ visits: 1, dismissed_at: T0, installed: false }),
  now: T0 + 8 * DAY,
});
checkReserveMatchesShouldShow("JSON hỏng trong storage", {
  promptStateRaw: "{hỏng",
});
checkReserveMatchesShouldShow("mảng JSON lạ trong storage", {
  promptStateRaw: "[1,2,3]",
});

eq(
  "LD-1 script inline chịu được localStorage bị khoá (SecurityError) và matchMedia lỗi",
  runInlineReserveScript({ localStorageThrows: true, matchMediaThrows: true, ua: UA.safariIphone, pathname: "/" }),
  true
);
eq(
  "LD-1 script inline gỡ thuộc tính đặt sẵn khi localStorage khoá nhưng đang ở trang cấm /shop/cart/",
  runInlineReserveScript({
    localStorageThrows: true,
    ua: UA.safariIphone,
    pathname: "/shop/cart/",
    presetAttr: reserve.INSTALL_PROMPT_RESERVE_VALUE,
  }),
  false
);

// ---------------- 6. Chuyển tiêu điểm về #main-content không làm cuộn trang (LD-1-AC3 / B1) ----------------
{
  const focusCalls = [];
  const scheduled = [];
  const fakeDoc = {
    getElementById(id) {
      return id === "main-content"
        ? {
            focus(opts) {
              focusCalls.push(opts);
            },
          }
        : null;
    },
  };
  focusMain.focusMainContent(fakeDoc, (cb) => scheduled.push(cb));
  eq("LD-1-AC3 focusMainContent xếp lịch qua requestAnimationFrame", scheduled.length, 1);
  eq("LD-1-AC3 chưa chạy callback trước khung hình kế tiếp", focusCalls.length, 0);
  scheduled[0]();
  eq("LD-1-AC3 gọi focus({ preventScroll: true }) trên #main-content để không cuộn trang", focusCalls, [
    { preventScroll: true },
  ]);

  let legacyFocused = 0;
  const legacyDoc = {
    getElementById(id) {
      return id === "main-content"
        ? {
            focus(opts) {
              if (opts !== undefined) throw new TypeError("FocusOptions unsupported");
              legacyFocused += 1;
            },
          }
        : null;
    },
  };
  focusMain.focusMainContent(legacyDoc, (cb) => cb());
  eq("LD-1-AC3 trình duyệt cũ không hỗ trợ FocusOptions vẫn chuyển tiêu điểm an toàn", legacyFocused, 1);

  let noThrowMissing = true;
  try {
    focusMain.focusMainContent(null, (cb) => cb());
    focusMain.focusMainContent({ getElementById: () => null }, (cb) => cb());
  } catch {
    noThrowMissing = false;
  }
  eq("LD-1-AC3 thiếu document hoặc #main-content không văng lỗi", noThrowMissing, true);
}

// ---------------- 7. Nhãn nút "Cài đặt" trên thanh trên cùng và câu hướng dẫn /install-app/ (LD-6) ----------------
{
  const promptTsx = readFileSync(`${root}/features/install-prompt/InstallPrompt.tsx`, "utf8");
  const promptCss = readFileSync(`${root}/features/install-prompt/InstallPrompt.module.css`, "utf8");
  const screenTsx = readFileSync(`${root}/features/install-prompt/InstallAppScreen.tsx`, "utf8");

  eq("LD-6-AC1 hằng INSTALL_PROMPT_BUTTON_LABEL là 'Cài đặt'", rules.INSTALL_PROMPT_BUTTON_LABEL, "Cài đặt");
  eq(
    "LD-6-AC1 InstallPrompt.tsx render nhãn nút qua INSTALL_PROMPT_BUTTON_LABEL và không còn chữ nút 'Cài' cụt",
    promptTsx.includes("{INSTALL_PROMPT_BUTTON_LABEL}") && !/>\s*Cài\s*<\//.test(promptTsx),
    true
  );
  eq(
    "LD-6-AC1 InstallPrompt.module.css khoá white-space: nowrap cho .installBtn",
    /\.installBtn\s*\{[^}]*white-space:\s*nowrap;/s.test(promptCss),
    true
  );
  eq(
    "LD-6-AC2 InstallAppScreen.tsx nhắc đúng nút “Cài đặt” và không còn nhắc nút “Cài”",
    screenTsx.includes("nút “Cài đặt”") && !screenTsx.includes("nút “Cài”"),
    true
  );
}

// ---------------- 8. Hai thẻ hướng dẫn "iPhone (Safari)" và "Android (Chrome)" trên /install-app/ (LD-7) ----------------
{
  eq("LD-7-AC1 nhãn 2 thẻ hướng dẫn đúng hợp đồng", rules.INSTALL_TAB_LABELS, {
    ios: "iPhone (Safari)",
    android: "Android (Chrome)",
  });

  // Kiểm hàm thuần resolveDefaultInstallTab theo từng tổ hợp platform + inAppHostOs
  eq("LD-7-AC1 Safari iPhone -> thẻ ios", rules.resolveDefaultInstallTab({ platform: "ios_safari" }), "ios");
  eq("LD-7-AC1 Chrome/Cốc Cốc iPhone -> thẻ ios", rules.resolveDefaultInstallTab({ platform: "ios_other" }), "ios");
  eq("LD-7-AC1 Android -> thẻ android", rules.resolveDefaultInstallTab({ platform: "android" }), "android");
  eq("LD-7-AC1 Máy tính -> thẻ ios", rules.resolveDefaultInstallTab({ platform: "desktop" }), "ios");
  eq("LD-7-AC1 Máy lạ -> thẻ ios", rules.resolveDefaultInstallTab({ platform: "unknown" }), "ios");
  eq(
    "LD-7-AC1/AC3 Zalo/Facebook trên iPhone (in_app + ios) -> thẻ ios",
    rules.resolveDefaultInstallTab({ platform: "in_app", inAppHostOs: "ios" }),
    "ios"
  );
  eq(
    "LD-7-AC1/AC3 Zalo/Facebook/Messenger trên Android (in_app + android) -> thẻ android",
    rules.resolveDefaultInstallTab({ platform: "in_app", inAppHostOs: "android" }),
    "android"
  );
  eq(
    "LD-7-AC1 in_app trên thiết bị không rõ hệ điều hành (in_app + other / thiếu inAppHostOs) -> thẻ ios",
    [
      rules.resolveDefaultInstallTab({ platform: "in_app", inAppHostOs: "other" }),
      rules.resolveDefaultInstallTab({ platform: "in_app" }),
    ],
    ["ios", "ios"]
  );

  // Nối chuỗi thực tế detectPlatform + detectInAppHostOs -> resolveDefaultInstallTab trên toàn bộ User-Agent mẫu
  const expectedDefaultTabByUa = [
    ["Chrome Android", UA.chromeAndroid, 5, "android"],
    ["Edge Android", UA.edgeAndroid, 5, "android"],
    ["Samsung Internet", UA.samsungAndroid, 5, "android"],
    ["Samsung chế độ máy tính", UA.samsungDesktopMode, 5, "android"],
    ["Firefox Android", UA.firefoxAndroid, 5, "android"],
    ["Android tablet", UA.androidTablet, 5, "android"],
    ["Zalo Android", UA.zaloAndroid, 5, "android"],
    ["Facebook Android", UA.facebookAndroid, 5, "android"],
    ["Messenger Android", UA.messengerAndroid, 5, "android"],
    ["Safari iPhone", UA.safariIphone, 5, "ios"],
    ["Chrome iPhone", UA.chromeIphone, 5, "ios"],
    ["Firefox iPhone", UA.firefoxIphone, 5, "ios"],
    ["Cốc Cốc iPhone", UA.coccocIphone, 5, "ios"],
    ["iPad cổ điển", UA.ipadClassic, 5, "ios"],
    ["iPad báo Macintosh có cảm ứng", UA.ipadDesktopUa, 5, "ios"],
    ["Zalo iOS", UA.zaloIos, 5, "ios"],
    ["Facebook iOS", UA.facebookIos, 5, "ios"],
    ["Instagram iOS", UA.instagramIos, 5, "ios"],
    ["Mac để bàn 0 điểm chạm", UA.ipadDesktopUa, 0, "ios"],
    ["Chrome Mac", UA.chromeDesktopMac, 0, "ios"],
    ["Chrome Windows", UA.chromeDesktopWin, 0, "ios"],
    ["Firefox Linux", UA.firefoxDesktopLinux, 0, "ios"],
    ["KaiOS lạ", UA.unknownMobile, 1, "ios"],
    ["Bot lạ", UA.unknownBot, 0, "ios"],
    ["UA rỗng", "", 0, "ios"],
  ];
  for (const [label, ua, tp, wantTab] of expectedDefaultTabByUa) {
    const gotTab = rules.resolveDefaultInstallTab({
      platform: detect.detectPlatform(ua, tp),
      inAppHostOs: detect.detectInAppHostOs(ua, tp),
    });
    eq(`LD-7-AC1 thẻ mặc định theo UA (${label})`, gotTab, wantTab);
  }

  // Kiểm hợp đồng nguồn của AndroidInstallGuide.tsx và InstallAppScreen.tsx
  const screenTsx = readFileSync(`${root}/features/install-prompt/InstallAppScreen.tsx`, "utf8");
  const androidGuideTsx = readFileSync(`${root}/features/install-prompt/AndroidInstallGuide.tsx`, "utf8");

  eq(
    "LD-7-AC1 InstallAppScreen.tsx dùng mẫu tab chuẩn WAI-ARIA (tablist, tab, tabpanel, aria-selected, aria-controls, ArrowRight/ArrowLeft)",
    screenTsx.includes('role="tablist"') &&
      screenTsx.includes('role="tab"') &&
      screenTsx.includes('role="tabpanel"') &&
      screenTsx.includes("aria-selected=") &&
      screenTsx.includes("aria-controls=") &&
      screenTsx.includes("ArrowRight") &&
      screenTsx.includes("ArrowLeft"),
    true
  );
  eq(
    "LD-7-AC2 thẻ iPhone có IosInstallGuide kèm dòng hướng dẫn Chrome trên iPhone qua nút Chia sẻ",
    screenTsx.includes("<IosInstallGuide />") &&
      screenTsx.includes("Chrome trên iPhone") &&
      screenTsx.includes("nút Chia sẻ"),
    true
  );
  eq(
    "LD-7-AC2 AndroidInstallGuide.tsx có 3 bước Chrome (menu ⋮ -> Cài đặt ứng dụng / Thêm vào màn hình chính -> Cài đặt) kèm SVG",
    androidGuideTsx.includes('data-testid="android-install-guide"') &&
      androidGuideTsx.includes("menu ⋮") &&
      androidGuideTsx.includes("Cài đặt ứng dụng") &&
      androidGuideTsx.includes("Thêm vào màn hình chính") &&
      androidGuideTsx.includes("Bấm “Cài đặt”") &&
      androidGuideTsx.includes("<svg"),
    true
  );
}

console.log(`test-install-prompt: ${total - failed}/${total} đạt`);
process.exit(failed ? 1 : 0);
