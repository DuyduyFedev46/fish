import { detectPlatform } from "./browserDetect";
import { INSTALL_PROMPT_STORAGE_KEY, parsePromptState } from "./installStorage";
import {
  DISMISS_MS,
  FORBIDDEN_PATHS,
  isForbiddenPath,
  isWithinDismissCooldown,
  normalizePathname,
} from "./promptRules";

/**
 * Chừa chỗ thanh cài app trước khi gói JS React nạp (low-debt-cleanup LD-1).
 *
 * Điều kiện trong `shouldReserveInstallPrompt` và script inline sinh bởi `buildInstallPromptReserveScript`
 * phải khớp 1-1 với `shouldShow` (`promptRules.ts:71`) ở ngữ cảnh mặc định (`context = "default"`):
 *   1. `pwaEnabled` bật, chưa chạy trong app đã cài (`display-mode: standalone` / `navigator.standalone`),
 *      và chưa ghi nhận đã cài (`shop_install_prompt_v1.installed` hoặc `shop_app_launched_v1 === "1"`).
 *   2. Không nằm trong `DISMISS_DAYS` (7 ngày = `DISMISS_MS`) kể từ `dismissed_at` trong `shop_install_prompt_v1`.
 *   3. Đường dẫn chuẩn hoá không thuộc `FORBIDDEN_PATHS` (`/shop/cart/`, `/shop/checkout/`, `/shop/orders/`, `/install-app/`).
 *   4. Nền tảng thuộc nhóm điện thoại/máy tính bảng của `detectPlatform` (`browserDetect.ts:24`):
 *      `in_app` (Zalo/Facebook/Messenger/Instagram), `ios_safari`/`ios_other` (`iPhone|iPad|iPod` hoặc `Macintosh` có `maxTouchPoints > 1`),
 *      hoặc `android` (`Android|SamsungBrowser`). Máy tính và UA lạ không chừa chỗ.
 */
export const INSTALL_PROMPT_RESERVE_ATTR = "data-install-prompt";
export const INSTALL_PROMPT_RESERVE_VALUE = "reserve";
export const APP_LAUNCHED_STORAGE_KEY = "shop_app_launched_v1";

export interface ReserveCheckInput {
  pwaEnabled: boolean;
  userAgent: string;
  maxTouchPoints: number;
  standalone: boolean;
  pathname: string;
  rawPromptStorage: string | null;
  rawAppLaunchedStorage: string | null;
  now: number;
}

export function shouldReserveInstallPrompt(input: ReserveCheckInput): boolean {
  if (!input.pwaEnabled || input.standalone) return false;

  const state = parsePromptState(input.rawPromptStorage);
  const launchedAsApp = input.rawAppLaunchedStorage === "1";
  if (state.installed || launchedAsApp) return false;

  if (isWithinDismissCooldown(state.dismissed_at, input.now)) return false;

  const normalized = normalizePathname(input.pathname);
  if (isForbiddenPath(normalized)) return false;

  const platform = detectPlatform(input.userAgent, input.maxTouchPoints);
  return (
    platform === "android" ||
    platform === "in_app" ||
    platform === "ios_safari" ||
    platform === "ios_other"
  );
}

/**
 * Sinh script IIFE nhỏ gắn đầu `<body>` trong `app/layout.tsx` (CSP cho phép `script-src 'self' 'unsafe-inline'`).
 * Mọi thao tác đọc `matchMedia` và `localStorage` đều bọc `try/catch` để chịu được trình duyệt chặn bộ nhớ.
 */
export function buildInstallPromptReserveScript(pwaEnabled: boolean): string {
  if (!pwaEnabled) return "";

  const attr = JSON.stringify(INSTALL_PROMPT_RESERVE_ATTR);
  const val = JSON.stringify(INSTALL_PROMPT_RESERVE_VALUE);
  const forbiddenJson = JSON.stringify(FORBIDDEN_PATHS);
  const promptKey = JSON.stringify(INSTALL_PROMPT_STORAGE_KEY);
  const launchedKey = JSON.stringify(APP_LAUNCHED_STORAGE_KEY);

  return [
    "(function(){",
    "try{",
    "var d=document.documentElement;",
    "if(!d)return;",
    `var A=${attr},V=${val};`,
    "var sa=false;",
    'try{if(window.matchMedia&&window.matchMedia("(display-mode: standalone)").matches)sa=true;}catch(e){}',
    "if(!sa&&window.navigator&&window.navigator.standalone===true)sa=true;",
    "if(sa){d.removeAttribute(A);return;}",
    // Khớp detectPlatform() trong browserDetect.ts: in_app -> isIOS -> android; desktop và unknown trả false.
    'var ua=((window.navigator&&window.navigator.userAgent)||"").trim();',
    "var tp=(window.navigator&&window.navigator.maxTouchPoints)||0;",
    "var mob=!!ua&&(/Zalo|FBAN|FBAV|FB_IAB|FBIOS|Messenger|Instagram/i.test(ua)||/iPhone|iPad|iPod/i.test(ua)||(/Macintosh/i.test(ua)&&tp>1)||/Android|SamsungBrowser/i.test(ua));",
    "if(!mob){d.removeAttribute(A);return;}",
    // Khớp normalizePathname() và isForbiddenPath() trong promptRules.ts.
    'var rp=((window.location&&window.location.pathname)||"/").split(/[?#]/)[0].trim();',
    'var np="/";',
    'if(rp&&rp!=="/"){var ld=rp.charAt(0)==="/"?rp:"/"+rp;var tr=ld.replace(/\\/+$/,"");np=tr?tr+"/":"/";}',
    `var fb=${forbiddenJson};`,
    "for(var i=0;i<fb.length;i++){var p=fb[i];if(np===p||np.indexOf(p)===0){d.removeAttribute(A);return;}}",
    // Khớp readPromptState() (installStorage.ts), hasLaunchedAsApp() (displayMode.ts) và isWithinDismissCooldown() (promptRules.ts).
    "var inst=false,dis=null;",
    "try{",
    "var ls=window.localStorage;",
    "if(ls){",
    `if(ls.getItem(${launchedKey})==="1")inst=true;`,
    `var raw=ls.getItem(${promptKey});`,
    "if(raw){var o=JSON.parse(raw);if(o&&typeof o===\"object\"&&!Array.isArray(o)){if(o.installed===true)inst=true;if(typeof o.dismissed_at===\"number\"&&isFinite(o.dismissed_at))dis=o.dismissed_at;}}",
    "}",
    "}catch(e){}",
    "if(inst){d.removeAttribute(A);return;}",
    `if(dis!==null&&(Date.now()-dis<${DISMISS_MS})){d.removeAttribute(A);return;}`,
    "d.setAttribute(A,V);",
    "}catch(e){}",
    "})();",
  ].join("");
}

export function setInstallPromptReserve(): void {
  if (typeof document === "undefined") return;
  document.documentElement?.setAttribute(
    INSTALL_PROMPT_RESERVE_ATTR,
    INSTALL_PROMPT_RESERVE_VALUE
  );
}

export function clearInstallPromptReserve(): void {
  if (typeof document === "undefined") return;
  document.documentElement?.removeAttribute(INSTALL_PROMPT_RESERVE_ATTR);
}
