#!/usr/bin/env node
// Ghi tệp phiên bản tĩnh out/version.json cho Shop sau khi build (watch-portal S10-AC3, 02b §3.6).
// Cách dùng: SHOP_RELEASE_VERSION=<phiên-bản> node scripts/write-version.mjs

import { statSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";

const rawVersion = process.env.SHOP_RELEASE_VERSION;
const version = typeof rawVersion === "string" ? rawVersion.trim() : "";
if (!version) {
  console.error("write-version: thiếu hoặc rỗng biến môi trường SHOP_RELEASE_VERSION.");
  process.exit(1);
}

const outDir = resolve(process.cwd(), "out");
let hasOutDirectory = false;
try {
  hasOutDirectory = statSync(outDir).isDirectory();
} catch {
  hasOutDirectory = false;
}
if (!hasOutDirectory) {
  console.error(`write-version: không thấy thư mục build ${outDir} (cần chạy npm run build trước).`);
  process.exit(1);
}

const versionFilePath = join(outDir, "version.json");
writeFileSync(versionFilePath, `${JSON.stringify({ version })}\n`, "utf8");
