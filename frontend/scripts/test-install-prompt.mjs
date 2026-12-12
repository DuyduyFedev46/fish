#!/usr/bin/env node
// Test thuần cho features/install-prompt (nhận diện UA, luật lần mở, 29/31 ngày, order_paid, danh sách trang, storage).
//   node scripts/test-install-prompt.mjs
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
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

// Dùng features/pwa/displayMode.ts của FE-A khi đã có; khi kiểm độc lập nhánh FE-B thì dùng chữ ký hợp đồng 02b §5.1.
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

const detect = await import(browserDetectUrl);
const rules = await import(promptRulesUrl);
const storage = await import(installStorageUrl);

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

// ---------------- 2. Luật hiển thị shouldShow (promptRules.ts) ----------------
const T0 = Date.UTC(2026, 11, 12, 10, 0, 0);
const DAY = 24 * 60 * 60 * 1000;

const baseInput = {
  platform: "android",
  standalone: false,
  pwaEnabled: true,
  hasInstallEvent: true,
  visits: 2,
  dismissedAt: null,
  installed: false,
  context: "default",
  pathname: "/",
  now: T0,
};

eq("Hằng DISMISS_DAYS = 30", rules.DISMISS_DAYS, 30);

// Lần mở (S4-AC1, S4-AC2, S4-AC3)
eq("Lần mở 1 ở /: không hiện", rules.shouldShow({ ...baseInput, visits: 1 }), null);
eq("Lần mở 2 ở /: hiện android_install", rules.shouldShow({ ...baseInput, visits: 2 }), "android_install");
eq("Lần mở 5 ở /: hiện android_install", rules.shouldShow({ ...baseInput, visits: 5 }), "android_install");
eq(
  "Đơn đã thanh toán (order_paid) ở lần mở 1 trên /shop/orders/: vẫn hiện",
  rules.shouldShow({ ...baseInput, visits: 1, context: "order_paid", pathname: "/shop/orders/" }),
  "android_install"
);
eq("Ngữ cảnh off: không hiện", rules.shouldShow({ ...baseInput, context: "off" }), null);

// Ẩn 30 ngày: ngày 29 ẩn, ngày 30/31 hiện lại (S4-AC5, S5-AC3, S6-AC3)
eq("Vừa bấm Để sau: ẩn", rules.shouldShow({ ...baseInput, dismissedAt: T0, now: T0 }), null);
eq("Ngày thứ 29: vẫn ẩn", rules.shouldShow({ ...baseInput, dismissedAt: T0, now: T0 + 29 * DAY }), null);
eq(
  "Ngày thứ 29 ở trang order_paid: vẫn ẩn",
  rules.shouldShow({ ...baseInput, context: "order_paid", pathname: "/shop/orders/", dismissedAt: T0, now: T0 + 29 * DAY }),
  null
);
eq("Sát mốc 30 ngày thiếu 1 giây: vẫn ẩn", rules.shouldShow({ ...baseInput, dismissedAt: T0, now: T0 + 30 * DAY - 1000 }), null);
eq("Đúng đủ 30 ngày: hiện lại", rules.shouldShow({ ...baseInput, dismissedAt: T0, now: T0 + 30 * DAY }), "android_install");
eq("Ngày thứ 31: hiện lại", rules.shouldShow({ ...baseInput, dismissedAt: T0, now: T0 + 31 * DAY }), "android_install");

// Cờ môi trường, standalone, đã cài, thanh đè đáy (S4-AC4, S4-AC7, S4-AC8, S5-AC5)
eq("Cờ PWA tắt (production mặc định): không hiện", rules.shouldShow({ ...baseInput, pwaEnabled: false }), null);
eq(
  "Cờ PWA tắt ở order_paid: vẫn không hiện",
  rules.shouldShow({ ...baseInput, pwaEnabled: false, context: "order_paid", pathname: "/shop/orders/" }),
  null
);
eq("Đang mở trong app standalone: không hiện", rules.shouldShow({ ...baseInput, standalone: true }), null);
eq("Máy đã ghi cờ installed: không hiện", rules.shouldShow({ ...baseInput, installed: true }), null);
eq("Đang có CartBar dính đáy (hasBottomOverlay): tạm ẩn", rules.shouldShow({ ...baseInput, pathname: "/shop/", hasBottomOverlay: true }), null);

// Danh sách trang cho phép và trang cấm (S4-AC6, S5-AC7, S6-AC4)
for (const allowed of ["/", "/shop/", "/shop", "/blog/", "/blog", "/about/", "/about", "/blog/?slug=recipe"]) {
  eq(`Trang cho phép ${allowed}`, rules.shouldShow({ ...baseInput, pathname: allowed }), "android_install");
}
for (const forbidden of [
  "/shop/cart/",
  "/shop/cart",
  "/shop/checkout/",
  "/shop/checkout",
  "/shop/orders/",
  "/shop/orders/?code=SO26121201",
  "/shop/item/",
  "/shop/item/?code=CA01",
  "/pages/",
  "/pages/?slug=terms",
]) {
  eq(`Trang không cho phép ${forbidden}`, rules.shouldShow({ ...baseInput, pathname: forbidden }), null);
}

// Theo từng nền tảng trình duyệt
eq("Android không có beforeinstallprompt: không hiện", rules.shouldShow({ ...baseInput, platform: "android", hasInstallEvent: false }), null);
eq("Safari iPhone: hiện ios_guide (không cần beforeinstallprompt)", rules.shouldShow({ ...baseInput, platform: "ios_safari", hasInstallEvent: false }), "ios_guide");
eq("Chrome iPhone: hiện ios_open_safari", rules.shouldShow({ ...baseInput, platform: "ios_other", hasInstallEvent: false }), "ios_open_safari");
eq("Zalo/Facebook: hiện in_app_hint (kể cả có sự kiện cài)", rules.shouldShow({ ...baseInput, platform: "in_app", hasInstallEvent: true }), "in_app_hint");
eq("Máy tính: không hiện (kể cả có sự kiện cài)", rules.shouldShow({ ...baseInput, platform: "desktop", hasInstallEvent: true }), null);
eq("Trình duyệt lạ: im lặng không hiện", rules.shouldShow({ ...baseInput, platform: "unknown", hasInstallEvent: false }), null);

// ---------------- 3. Lưu trữ cờ kỹ thuật (installStorage.ts) ----------------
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
eq("Ghi mốc Để sau", afterDismiss, { visits: 2, dismissed_at: T0, installed: false });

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

console.log(`test-install-prompt: ${total - failed}/${total} đạt`);
process.exit(failed ? 1 : 0);
