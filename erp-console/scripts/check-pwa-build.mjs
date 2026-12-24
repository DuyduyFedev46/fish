#!/usr/bin/env node
// Kiểm bản build tĩnh của ERP console theo cờ cài app (EI-1 AC1–AC8, 02b §3.4).
//
// Cách dùng (sau `npm run build`):
//   node scripts/check-pwa-build.mjs --mode off|staging|production [--kill-switch] [--dir out]
// (Nếu không truyền --mode, script đọc NEXT_PUBLIC_PWA_MODE hoặc suy ra từ out/index.html.)

import { existsSync, readFileSync, statSync } from "node:fs";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const rootDir = resolve(fileURLToPath(import.meta.url), "..", "..");

function parseArgs(argv) {
  let mode = "";
  let modeExplicit = false;
  let dir = "out";
  let killSwitch = false;
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--mode" && argv[i + 1]) {
      mode = argv[i + 1];
      modeExplicit = true;
      i += 1;
    } else if (arg.startsWith("--mode=")) {
      mode = arg.slice("--mode=".length);
      modeExplicit = true;
    } else if (arg === "--dir" && argv[i + 1]) {
      dir = argv[i + 1];
      i += 1;
    } else if (arg.startsWith("--dir=")) {
      dir = arg.slice("--dir=".length);
    } else if (arg === "--kill-switch") {
      killSwitch = true;
    }
  }
  return { mode, modeExplicit, outDir: resolve(rootDir, dir), killSwitch };
}

const parsedArgs = parseArgs(process.argv.slice(2));
const { modeExplicit, outDir, killSwitch } = parsedArgs;
const validModes = new Set(["off", "staging", "production"]);

if (!existsSync(outDir) || !statSync(outDir).isDirectory()) {
  console.error(`check-pwa-build: không thấy thư mục build ${outDir} (chạy npm run build trước)`);
  process.exit(2);
}

let mode = parsedArgs.mode;
if (!modeExplicit) {
  const envMode = process.env.NEXT_PUBLIC_PWA_MODE;
  if (envMode && validModes.has(envMode)) {
    mode = envMode;
  } else {
    const idxPath = join(outDir, "index.html");
    const idxHtml = existsSync(idxPath) ? readFileSync(idxPath, "utf8") : "";
    if (idxHtml.includes("/manifest.staging.webmanifest")) {
      mode = "staging";
    } else if (idxHtml.includes("/manifest.webmanifest")) {
      mode = "production";
    } else {
      mode = "off";
    }
  }
}

if (!validModes.has(mode)) {
  console.error("check-pwa-build: cần truyền --mode off|staging|production");
  process.exit(2);
}

const errors = [];
function fail(msg) {
  errors.push(msg);
}

function readRequiredOutText(relPath) {
  const fullPath = join(outDir, relPath);
  if (!existsSync(fullPath) || !statSync(fullPath).isFile()) {
    fail(`thiếu tệp bắt buộc trong out/: ${relPath}`);
    return null;
  }
  return readFileSync(fullPath, "utf8");
}

function stripJsComments(source) {
  return source.replace(/\/\*[\s\S]*?\*\//g, "").replace(/^\s*\/\/.*$/gm, "");
}

// 1. Kiểm out/sw.js (bản thường hoặc bản gỡ khẩn sw-kill.js).
if (killSwitch && mode !== "off") {
  fail(`cờ --kill-switch chỉ được phép dùng cùng --mode off (hiện truyền --mode ${mode})`);
}

let isKillSwitchBuild = killSwitch;
const swText = readRequiredOutText("sw.js");
if (swText !== null) {
  if (/cangca/i.test(swText)) fail("out/sw.js chứa chuỗi cấm 'cangca'");
  if (/\.put\s*\(/.test(swText)) fail("out/sw.js chứa lệnh cấm '.put('");
  if (/Authorization/i.test(swText)) fail("out/sw.js chứa từ khoá cấm 'Authorization'");
  if (/importScripts/.test(swText)) fail("out/sw.js chứa lệnh cấm 'importScripts'");
  if (/https?:\/\//i.test(swText)) fail("out/sw.js chứa URL tuyệt đối http(s)://");
  if (/headers\s*\.\s*(get|set)\b/.test(swText)) fail("out/sw.js đọc/sửa headers mạng");
  if (/\.clone\s*\(/.test(swText)) fail("out/sw.js nhân bản phản hồi mạng (.clone)");

  const swCode = stripJsComments(swText);
  const hasUnregister = /registration\s*\.\s*unregister\s*\(\s*\)/.test(swCode);
  const hasFetchListener = /addEventListener\s*\(\s*["']fetch["']/.test(swCode);

  if (killSwitch || hasUnregister) {
    isKillSwitchBuild = true;
    if (!killSwitch && mode !== "off") {
      fail(`chế độ ${mode}: out/sw.js đang là bản gỡ khẩn (có registration.unregister()); cần khôi phục public/sw.js bản thường`);
    }
    if (!hasUnregister) {
      fail("bản gỡ khẩn out/sw.js thiếu lệnh registration.unregister()");
    }
    if (hasFetchListener) {
      fail("bản gỡ khẩn out/sw.js không được đăng ký sự kiện fetch");
    }
    if (!/skipWaiting\s*\(\s*\)/.test(swCode)) {
      fail("bản gỡ khẩn out/sw.js thiếu self.skipWaiting() khi install");
    }
    if (
      !/caches\s*\.\s*keys\s*\(\s*\)/.test(swCode) ||
      !/startsWith\s*\(\s*["']erp-["']\s*\)/.test(swCode) ||
      !/caches\s*\.\s*delete\s*\(/.test(swCode)
    ) {
      fail("bản gỡ khẩn out/sw.js thiếu bước xoá các kho bộ nhớ đệm 'erp-*'");
    }
  } else {
    const precacheExactRe = /PRECACHE\s*=\s*\[\s*["']\/offline\/["']\s*,\s*["']\/brand\/icon-192\.png["']\s*\]/;
    if (!precacheExactRe.test(swCode)) {
      fail('out/sw.js phải khai báo PRECACHE đúng mảng 2 mục ["/offline/", "/brand/icon-192.png"]');
    }
    if (!/erp-offline-v/.test(swCode) || !/startsWith\s*\(\s*["']erp-["']\s*\)/.test(swCode)) {
      fail("out/sw.js thiếu tiền tố kho bộ nhớ đệm 'erp-'");
    }
    if (!hasFetchListener) {
      fail("out/sw.js bản thường thiếu trình xử lý sự kiện fetch");
    }
    if (!/addEventListener\s*\(\s*["']message["']/.test(swCode) || !swCode.includes('"erp-reprecache"')) {
      fail("out/sw.js bản thường thiếu nhánh message 'erp-reprecache'");
    }
  }
}

// 2. Kiểm out/offline/index.html: có "Mất kết nối", noindex, không <script, không cangca / Lộc.
const offlineHtml = readRequiredOutText("offline/index.html");
if (offlineHtml !== null) {
  if (/cangca/i.test(offlineHtml)) fail("out/offline/index.html chứa chuỗi cấm 'cangca'");
  if (offlineHtml.includes("Lộc")) fail("out/offline/index.html chứa tên riêng 'Lộc'");
  if (!offlineHtml.includes("Mất kết nối")) {
    fail("out/offline/index.html thiếu tiêu đề 'Mất kết nối'");
  }
  if (/<script\b/i.test(offlineHtml)) {
    fail("out/offline/index.html không được chứa thẻ <script>");
  }
  if (/\son[a-z]+\s*=/i.test(offlineHtml)) {
    fail("out/offline/index.html không được chứa thuộc tính sự kiện JS nội tuyến");
  }
  if (!/name=["']robots["'][^>]*content=["']noindex["']|content=["']noindex["'][^>]*name=["']robots["']/i.test(offlineHtml)) {
    fail("out/offline/index.html thiếu thẻ meta robots noindex");
  }
  if (!/<meta[^>]+(?:name=["']theme-color["'][^>]+content=["']#FBFBFC["']|content=["']#FBFBFC["'][^>]+name=["']theme-color["'])/i.test(offlineHtml)) {
    fail('out/offline/index.html thiếu <meta name="theme-color" content="#FBFBFC">');
  }
}

// 3. Kiểm hai tệp manifest (bảng 02b §2) và biểu tượng trong out/brand/.
const MANIFEST_SPECS = {
  "manifest.webmanifest": {
    name: "Cá Về Quản lý",
    shortName: "CV Quản lý",
    color: "#FBFBFC",
  },
  "manifest.staging.webmanifest": {
    name: "Cá Về Quản lý (thử)",
    shortName: "CV QL thử",
    color: "#B45309",
  },
};

const parsedManifests = {};
for (const [relPath, spec] of Object.entries(MANIFEST_SPECS)) {
  const rawText = readRequiredOutText(relPath);
  if (rawText === null) continue;
  if (/cangca/i.test(rawText)) fail(`out/${relPath} chứa chuỗi cấm 'cangca'`);
  if (rawText.includes("Lộc")) fail(`out/${relPath} chứa tên riêng 'Lộc'`);
  if (/\bLOGO\b/.test(rawText)) fail(`out/${relPath} chứa chữ giữ chỗ 'LOGO'`);

  let manifest = null;
  try {
    manifest = JSON.parse(rawText);
    parsedManifests[relPath] = manifest;
  } catch (err) {
    fail(`out/${relPath} không phải JSON hợp lệ: ${err instanceof Error ? err.message : String(err)}`);
    continue;
  }

  if (manifest.id !== "/") fail(`${relPath}: id phải là "/" (hiện là ${manifest.id})`);
  if (manifest.start_url !== "/") fail(`${relPath}: start_url phải là "/" (hiện là ${manifest.start_url})`);
  if (manifest.scope !== "/") fail(`${relPath}: scope phải là "/" (hiện là ${manifest.scope})`);
  if (manifest.display !== "standalone") fail(`${relPath}: display phải là "standalone" (hiện là ${manifest.display})`);
  if (manifest.lang !== "vi") fail(`${relPath}: lang phải là "vi" (hiện là ${manifest.lang})`);
  if (manifest.name !== spec.name) fail(`${relPath}: name phải là "${spec.name}" (hiện là "${manifest.name}")`);
  if (manifest.short_name !== spec.shortName) {
    fail(`${relPath}: short_name phải là "${spec.shortName}" (hiện là "${manifest.short_name}")`);
  }
  const shortLen = [...String(manifest.short_name || "")].length;
  if (shortLen === 0 || shortLen > 12) {
    fail(`${relPath}: short_name phải dài 1..12 ký tự (hiện ${shortLen})`);
  }
  if (String(manifest.theme_color || "").toUpperCase() !== spec.color) {
    fail(`${relPath}: theme_color phải là "${spec.color}" (hiện là "${manifest.theme_color}")`);
  }
  if (String(manifest.background_color || "").toUpperCase() !== spec.color) {
    fail(`${relPath}: background_color phải là "${spec.color}" (hiện là "${manifest.background_color}")`);
  }

  const icons = Array.isArray(manifest.icons) ? manifest.icons : [];
  const has192 = icons.some(
    (ic) => ic.src === "/brand/icon-192.png" && ic.sizes === "192x192" && ic.type === "image/png" && ic.purpose === "any"
  );
  const has512 = icons.some(
    (ic) => ic.src === "/brand/icon-512.png" && ic.sizes === "512x512" && ic.type === "image/png" && ic.purpose === "any"
  );
  const hasMaskable512 = icons.some(
    (ic) =>
      ic.src === "/brand/icon-maskable-512.png" &&
      ic.sizes === "512x512" &&
      ic.type === "image/png" &&
      ic.purpose === "maskable"
  );
  if (!has192) fail(`${relPath}: thiếu icon 192x192 purpose "any" tại /brand/icon-192.png`);
  if (!has512) fail(`${relPath}: thiếu icon 512x512 purpose "any" tại /brand/icon-512.png`);
  if (!hasMaskable512) fail(`${relPath}: thiếu icon 512x512 purpose "maskable" tại /brand/icon-maskable-512.png`);
}

if (
  parsedManifests["manifest.webmanifest"] &&
  parsedManifests["manifest.staging.webmanifest"] &&
  String(parsedManifests["manifest.webmanifest"].theme_color).toUpperCase() ===
    String(parsedManifests["manifest.staging.webmanifest"].theme_color).toUpperCase()
) {
  fail("manifest bản thử và bản thật phải có theme_color khác nhau (EI-1 AC1)");
}

const requiredBrandIcons = [
  "brand/icon-192.png",
  "brand/icon-512.png",
  "brand/icon-maskable-512.png",
  "brand/apple-touch-icon.png",
];
for (const iconRel of requiredBrandIcons) {
  const iconPath = join(outDir, iconRel);
  if (!existsSync(iconPath) || !statSync(iconPath).isFile() || statSync(iconPath).size === 0) {
    fail(`thiếu tệp biểu tượng ${iconRel} trong out/`);
  }
}

// 4. Kiểm out/index.html, out/login/index.html và out/install-app/index.html theo chế độ.
for (const htmlRel of ["index.html", "login/index.html"]) {
  const html = readRequiredOutText(htmlRel);
  if (html === null) continue;

  if (mode === "off") {
    if (/rel=["']manifest["']/i.test(html)) {
      fail(`chế độ off: out/${htmlRel} không được có <link rel="manifest">`);
    }
    if (/apple-mobile-web-app-title|mobile-web-app-capable/i.test(html)) {
      fail(`chế độ off: out/${htmlRel} không được có thẻ appleWebApp`);
    }
  } else {
    const expectedHref = mode === "staging" ? "/manifest.staging.webmanifest" : "/manifest.webmanifest";
    const expectedShortName = mode === "staging" ? "CV QL thử" : "CV Quản lý";
    const escapedHref = expectedHref.replace(/\./g, "\\.");
    const manifestLinkRe = new RegExp(
      `<link[^>]+(?:rel=["']manifest["'][^>]+href=["']${escapedHref}["']|href=["']${escapedHref}["'][^>]+rel=["']manifest["'])`,
      "i"
    );
    if (!manifestLinkRe.test(html)) {
      fail(`chế độ ${mode}: out/${htmlRel} thiếu <link rel="manifest" href="${expectedHref}">`);
    }
    if (!/name=["'](?:apple-)?mobile-web-app-capable["']/i.test(html)) {
      fail(`chế độ ${mode}: out/${htmlRel} thiếu thẻ mobile-web-app-capable`);
    }
    if (!html.includes(`content="${expectedShortName}"`)) {
      fail(`chế độ ${mode}: out/${htmlRel} thiếu tên ngắn '${expectedShortName}' trong thẻ apple-mobile-web-app-title`);
    }
  }
}

const installAppHtml = readRequiredOutText("install-app/index.html");
if (installAppHtml !== null) {
  if (!/name=["']robots["'][^>]*content=["'][^"']*noindex/i.test(installAppHtml)) {
    fail("out/install-app/index.html thiếu thẻ meta robots noindex");
  }
  if (!installAppHtml.includes("Cài app Cá Về Quản lý")) {
    fail("out/install-app/index.html thiếu tiêu đề 'Cài app Cá Về Quản lý'");
  }
}

// 5. Kiểm nguyên văn CSP và header Cache-Control trong firebase.json và firebase.staging.json (EI-1 AC7, 02b §3.4, §5).
const FIREBASE_EXPECTED_CSP = {
  "firebase.json":
    "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob: https://storage.googleapis.com; font-src 'self' data:; manifest-src 'self'; connect-src 'self' https://cangca-api-675411800433.asia-southeast1.run.app; worker-src 'self' blob:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'",
  "firebase.staging.json":
    "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob: https://storage.googleapis.com; font-src 'self' data:; manifest-src 'self'; connect-src 'self' https://cangca-api-staging-675411800433.asia-southeast1.run.app; worker-src 'self' blob:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'",
};

for (const [fbFile, expectedCsp] of Object.entries(FIREBASE_EXPECTED_CSP)) {
  const fbPath = join(rootDir, fbFile);
  if (!existsSync(fbPath)) {
    fail(`thiếu tệp cấu hình ${fbFile}`);
    continue;
  }
  let fbJson = null;
  try {
    fbJson = JSON.parse(readFileSync(fbPath, "utf8"));
  } catch (err) {
    fail(`${fbFile} không phải JSON hợp lệ: ${err instanceof Error ? err.message : String(err)}`);
    continue;
  }
  const headerBlocks = Array.isArray(fbJson?.hosting?.headers) ? fbJson.hosting.headers : [];
  const findHeader = (source, key) => {
    const block = headerBlocks.find((b) => b.source === source);
    if (!block || !Array.isArray(block.headers)) return null;
    const h = block.headers.find((item) => String(item.key).toLowerCase() === key.toLowerCase());
    return h ? h.value : null;
  };

  const csp = findHeader("**", "Content-Security-Policy");
  if (csp !== expectedCsp) {
    fail(`${fbFile}: Content-Security-Policy lệch hợp đồng bảo mật (không được nới thêm ngoài manifest-src 'self')`);
  }
  for (const noCacheSource of ["/sw.js", "/offline/**", "/*.webmanifest"]) {
    const cc = findHeader(noCacheSource, "Cache-Control");
    if (cc !== "no-cache, max-age=0") {
      fail(`${fbFile}: thiếu Cache-Control 'no-cache, max-age=0' cho '${noCacheSource}'`);
    }
  }
  const manifestMime = findHeader("/*.webmanifest", "Content-Type");
  if (manifestMime !== "application/manifest+json; charset=utf-8") {
    fail(`${fbFile}: thiếu Content-Type 'application/manifest+json; charset=utf-8' cho '/*.webmanifest'`);
  }
}

const runLabel = isKillSwitchBuild ? `--mode ${mode} --kill-switch` : `--mode ${mode}`;
if (errors.length > 0) {
  console.error(`check-pwa-build (${runLabel}): ĐỎ — ${errors.length} lỗi:`);
  for (const err of errors) console.error(`  - ${err}`);
  process.exit(1);
}

console.log(
  isKillSwitchBuild
    ? `check-pwa-build (${runLabel}): XANH — bản build gỡ khẩn ERP (sw-kill) đạt hợp đồng.`
    : `check-pwa-build (--mode ${mode}): XANH — bản build ERP đạt hợp đồng PWA & bảo mật.`
);
