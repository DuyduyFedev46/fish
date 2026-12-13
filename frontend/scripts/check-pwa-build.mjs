#!/usr/bin/env node
// Kiểm bản build tĩnh của Shop theo cờ cài app (shop-install-app S1–S3, 02b §3.6 + Điều phối chốt 12/12).
//
// Cách dùng (sau `npm run build`):
//   node scripts/check-pwa-build.mjs --mode off|staging|production [--kill-switch] [--dir out]

import { existsSync, readFileSync, statSync } from "node:fs";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const rootDir = resolve(fileURLToPath(import.meta.url), "..", "..");

function parseArgs(argv) {
  let mode = "";
  let dir = "out";
  let killSwitch = false;
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--mode" && argv[i + 1]) {
      mode = argv[i + 1];
      i += 1;
    } else if (arg.startsWith("--mode=")) {
      mode = arg.slice("--mode=".length);
    } else if (arg === "--dir" && argv[i + 1]) {
      dir = argv[i + 1];
      i += 1;
    } else if (arg.startsWith("--dir=")) {
      dir = arg.slice("--dir=".length);
    } else if (arg === "--kill-switch") {
      killSwitch = true;
    }
  }
  return { mode, outDir: resolve(rootDir, dir), killSwitch };
}

const { mode, outDir, killSwitch } = parseArgs(process.argv.slice(2));
const validModes = new Set(["off", "staging", "production"]);
if (!validModes.has(mode)) {
  console.error("check-pwa-build: cần truyền --mode off|staging|production");
  process.exit(2);
}

if (!existsSync(outDir) || !statSync(outDir).isDirectory()) {
  console.error(`check-pwa-build: không thấy thư mục build ${outDir} (chạy npm run build trước)`);
  process.exit(2);
}

const errors = [];
function fail(msg) {
  errors.push(msg);
}

function readRequiredText(relPath) {
  const fullPath = join(outDir, relPath);
  if (!existsSync(fullPath) || !statSync(fullPath).isFile()) {
    fail(`thiếu tệp bắt buộc: ${relPath}`);
    return null;
  }
  return readFileSync(fullPath, "utf8");
}

function readSourceThemeColor() {
  const configPath = join(rootDir, "features/pwa/config.ts");
  if (!existsSync(configPath)) {
    fail("thiếu tệp nguồn features/pwa/config.ts để đọc THEME_COLOR");
    return null;
  }
  const configText = readFileSync(configPath, "utf8");
  const match = /export\s+const\s+THEME_COLOR\s*=\s*["'](#[0-9A-Fa-f]{6})["']/.exec(configText);
  if (!match) {
    fail("features/pwa/config.ts thiếu hằng THEME_COLOR dạng mã màu 6 ký tự");
    return null;
  }
  const themeColor = match[1].toUpperCase();
  const globalsPath = join(rootDir, "app/globals.css");
  if (existsSync(globalsPath)) {
    const globalsText = readFileSync(globalsPath, "utf8");
    const accentMatch = /--accent:\s*(#[0-9A-Fa-f]{6})\s*;/.exec(globalsText);
    if (accentMatch && accentMatch[1].toUpperCase() !== themeColor) {
      fail(`THEME_COLOR (${themeColor}) lệch với --accent (${accentMatch[1].toUpperCase()}) trong app/globals.css`);
    }
  }
  return themeColor;
}

const expectedThemeColor = readSourceThemeColor();

function stripJsComments(source) {
  return source.replace(/\/\*[\s\S]*?\*\//g, "").replace(/^\s*\/\/.*$/gm, "");
}

// 1. Kiểm mọi chế độ: sw.js, offline/index.html, và hai tệp mô tả không chứa từ cấm.
//    Chế độ gỡ khẩn (doc/ops/shop-app-go-khan.md): được bật bằng `--kill-switch` hoặc tự nhận diện khi `out/sw.js`
//    là bản tự huỷ (`registration.unregister()`), chỉ hợp lệ với `--mode off`.
if (killSwitch && mode !== "off") {
  fail(`cờ --kill-switch chỉ được phép dùng cùng --mode off (hiện truyền --mode ${mode})`);
}

let isKillSwitchBuild = killSwitch;
const swText = readRequiredText("sw.js");
if (swText !== null) {
  if (/cangca/i.test(swText)) fail("out/sw.js chứa chuỗi cấm 'cangca'");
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
      !/startsWith\s*\(\s*["']shop-["']\s*\)/.test(swCode) ||
      !/caches\s*\.\s*delete\s*\(/.test(swCode)
    ) {
      fail("bản gỡ khẩn out/sw.js thiếu bước xoá các kho bộ nhớ đệm 'shop-*'");
    }
  } else {
    if (!swText.includes('"/offline/"')) fail('out/sw.js thiếu đường dẫn "/offline/"');
    if (!swText.includes('"/brand/icon-192.png"')) fail('out/sw.js thiếu biểu tượng "/brand/icon-192.png"');
    if (!hasFetchListener) fail("out/sw.js bản thường thiếu trình xử lý sự kiện fetch");
  }
}

const offlineHtml = readRequiredText("offline/index.html");
if (offlineHtml !== null) {
  if (/cangca/i.test(offlineHtml)) fail("out/offline/index.html chứa chuỗi cấm 'cangca'");
  if (offlineHtml.includes("Lộc")) fail("out/offline/index.html chứa tên riêng 'Lộc'");
  if (!offlineHtml.includes("Bạn đang không có mạng")) {
    fail("out/offline/index.html thiếu tiêu đề 'Bạn đang không có mạng'");
  }
  if (!/name=["']robots["'][^>]*content=["']noindex["']|content=["']noindex["'][^>]*name=["']robots["']/i.test(offlineHtml)) {
    fail("out/offline/index.html thiếu thẻ meta robots noindex");
  }
  if (expectedThemeColor) {
    const offlineThemeRe = new RegExp(
      `<meta[^>]+(?:name=["']theme-color["'][^>]+content=["']${expectedThemeColor}["']|content=["']${expectedThemeColor}["'][^>]+name=["']theme-color["'])`,
      "i"
    );
    if (!offlineThemeRe.test(offlineHtml)) {
      fail(`out/offline/index.html thiếu <meta name="theme-color" content="${expectedThemeColor}">`);
    }
  }
}

const allManifestFiles = ["manifest.webmanifest", "manifest.staging.webmanifest"];
for (const relPath of allManifestFiles) {
  const rawText = readRequiredText(relPath);
  if (rawText === null) continue;
  if (/cangca/i.test(rawText)) fail(`out/${relPath} chứa chuỗi cấm 'cangca'`);
  if (rawText.includes("Lộc")) fail(`out/${relPath} chứa tên riêng 'Lộc'`);
  if (/\bLOGO\b/.test(rawText)) fail(`out/${relPath} chứa chữ giữ chỗ 'LOGO'`);
  try {
    const parsed = JSON.parse(rawText);
    if (expectedThemeColor && String(parsed.theme_color || "").toUpperCase() !== expectedThemeColor) {
      fail(`out/${relPath}: theme_color (${parsed.theme_color}) phải khớp THEME_COLOR (${expectedThemeColor})`);
    }
  } catch (err) {
    fail(`out/${relPath} không phải JSON hợp lệ: ${err instanceof Error ? err.message : String(err)}`);
  }
}

// 2. Kiểm out/index.html theo từng chế độ.
const indexHtml = readRequiredText("index.html");
if (indexHtml !== null) {
  if (expectedThemeColor) {
    const themeColorRe = new RegExp(
      `<meta[^>]+(?:name=["']theme-color["'][^>]+content=["']${expectedThemeColor}["']|content=["']${expectedThemeColor}["'][^>]+name=["']theme-color["'])`,
      "i"
    );
    if (!themeColorRe.test(indexHtml)) {
      fail(`out/index.html thiếu <meta name="theme-color" content="${expectedThemeColor}">`);
    }
  }

  if (mode === "off") {
    if (/rel=["']manifest["']/i.test(indexHtml)) {
      fail("chế độ off: out/index.html không được có <link rel=\"manifest\">");
    }
    if (/apple-mobile-web-app-title|mobile-web-app-capable/i.test(indexHtml)) {
      fail("chế độ off: out/index.html không được có thẻ appleWebApp");
    }
    // Lưu ý TQ1 (Điều phối chốt 12/12): favicon và apple-touch-icon do việc logo-that gắn cố định ở mọi môi trường,
    // nên chế độ off không cấm apple-touch-icon.
  } else {
    const expectedHref = mode === "staging" ? "/manifest.staging.webmanifest" : "/manifest.webmanifest";
    const expectedShortName = mode === "staging" ? "Cá Về (thử)" : "Cá Về";
    const expectedName = mode === "staging" ? "Cá Về (thử) — Hải sản cấp đông" : "Cá Về — Hải sản cấp đông";

    const escapedHref = expectedHref.replace(/\./g, "\\.");
    const manifestLinkRe = new RegExp(
      `<link[^>]+(?:rel=["']manifest["'][^>]+href=["']${escapedHref}["']|href=["']${escapedHref}["'][^>]+rel=["']manifest["'])`,
      "i"
    );
    if (!manifestLinkRe.test(indexHtml)) {
      fail(`chế độ ${mode}: out/index.html thiếu <link rel="manifest" href="${expectedHref}">`);
    }

    if (!/name=["']mobile-web-app-capable["']/i.test(indexHtml)) {
      fail(`chế độ ${mode}: out/index.html thiếu thẻ mobile-web-app-capable`);
    }
    if (!indexHtml.includes(`content="${expectedShortName}"`)) {
      fail(`chế độ ${mode}: out/index.html thiếu tên ngắn '${expectedShortName}' trong thẻ apple-mobile-web-app-title`);
    }

    const activeManifestRel = expectedHref.replace(/^\//, "");
    const activeManifestText = readRequiredText(activeManifestRel);
    if (activeManifestText !== null) {
      let manifest = null;
      try {
        manifest = JSON.parse(activeManifestText);
      } catch {
        // đã báo lỗi JSON ở vòng lặp trên
      }
      if (manifest) {
        if (manifest.start_url !== "/") fail(`${activeManifestRel}: start_url phải là "/" (hiện là ${manifest.start_url})`);
        if (manifest.scope !== "/") fail(`${activeManifestRel}: scope phải là "/" (hiện là ${manifest.scope})`);
        if (manifest.display !== "standalone") {
          fail(`${activeManifestRel}: display phải là "standalone" (hiện là ${manifest.display})`);
        }
        if (expectedThemeColor && String(manifest.theme_color || "").toUpperCase() !== expectedThemeColor) {
          fail(`${activeManifestRel}: theme_color phải khớp THEME_COLOR "${expectedThemeColor}"`);
        }
        if (String(manifest.background_color || "").toUpperCase() !== "#FFFFFF") {
          fail(`${activeManifestRel}: background_color phải là "#FFFFFF"`);
        }
        if (manifest.short_name !== expectedShortName) {
          fail(`${activeManifestRel}: short_name phải là "${expectedShortName}" (hiện là "${manifest.short_name}")`);
        }
        const shortNameLength = [...String(manifest.short_name || "")].length;
        if (shortNameLength === 0 || shortNameLength > 12) {
          fail(`${activeManifestRel}: short_name phải dài 1..12 ký tự (hiện ${shortNameLength})`);
        }
        if (manifest.name !== expectedName) {
          fail(`${activeManifestRel}: name phải là "${expectedName}" (hiện là "${manifest.name}")`);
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
        if (!has192) fail(`${activeManifestRel}: thiếu icon 192x192 purpose "any" tại /brand/icon-192.png`);
        if (!has512) fail(`${activeManifestRel}: thiếu icon 512x512 purpose "any" tại /brand/icon-512.png`);
        if (!hasMaskable512) {
          fail(`${activeManifestRel}: thiếu icon 512x512 purpose "maskable" tại /brand/icon-maskable-512.png`);
        }
      }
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
        fail(`chế độ ${mode}: thiếu tệp biểu tượng ${iconRel} trong bản build`);
      }
    }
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
    ? `check-pwa-build (${runLabel}): XANH — bản build gỡ khẩn (sw-kill) đạt hợp đồng.`
    : `check-pwa-build (--mode ${mode}): XANH — bản build đạt hợp đồng PWA.`
);
