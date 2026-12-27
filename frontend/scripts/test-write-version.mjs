#!/usr/bin/env node
// Kiểm thử đơn vị cho scripts/write-version.mjs và cấu hình header /version.json (S10-AC3).
// Chạy: node scripts/test-write-version.mjs

import { spawnSync } from "node:child_process";
import {
  existsSync,
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const frontendRoot = resolve(fileURLToPath(import.meta.url), "..", "..");
const scriptPath = join(frontendRoot, "scripts", "write-version.mjs");

let totalCount = 0;
let failedCount = 0;

function check(caseName, condition, detail = "") {
  totalCount += 1;
  if (!condition) {
    failedCount += 1;
    const suffix = detail ? ` (${detail})` : "";
    console.error(`SAI  ${caseName}${suffix}`);
  }
}

function runWriteVersion(cwd, envOverrides = {}) {
  const childEnv = {
    PATH: process.env.PATH || "",
    ...envOverrides,
  };
  return spawnSync(process.execPath, [scriptPath], {
    cwd,
    env: childEnv,
    encoding: "utf8",
  });
}

check("tồn tại scripts/write-version.mjs", existsSync(scriptPath), scriptPath);

const tempRoot = mkdtempSync(join(tmpdir(), "shop-write-version-"));
try {
  // 1. Có biến SHOP_RELEASE_VERSION và có thư mục out/ -> ghi đúng {"version": "<giá trị>"}, không ghi gì khác.
  {
    const caseDir = join(tempRoot, "valid");
    const outDir = join(caseDir, "out");
    mkdirSync(outDir, { recursive: true });
    writeFileSync(join(outDir, "index.html"), "<!doctype html><title>Shop</title>\n", "utf8");

    const res = runWriteVersion(caseDir, { SHOP_RELEASE_VERSION: "api:v36-shop" });
    check("có biến hợp lệ -> exit 0", res.status === 0, `status=${res.status}, stderr=${res.stderr}`);

    const versionPath = join(outDir, "version.json");
    check("có biến hợp lệ -> tạo out/version.json", existsSync(versionPath));
    if (existsSync(versionPath)) {
      const raw = readFileSync(versionPath, "utf8");
      let parsed = null;
      try {
        parsed = JSON.parse(raw);
      } catch (err) {
        check("out/version.json là JSON hợp lệ", false, String(err));
      }
      if (parsed && typeof parsed === "object") {
        const keys = Object.keys(parsed);
        check(
          "out/version.json chỉ có đúng một khoá version",
          keys.length === 1 && keys[0] === "version",
          `keys=${JSON.stringify(keys)}`
        );
        check(
          "out/version.json khớp giá trị SHOP_RELEASE_VERSION",
          parsed.version === "api:v36-shop",
          `got=${JSON.stringify(parsed.version)}`
        );
      }
    }
    check(
      "không tạo thêm tệp khác trong out/",
      JSON.stringify(readdirSync(outDir).sort()) === JSON.stringify(["index.html", "version.json"])
    );
    check(
      "không tạo thêm tệp ngoài out/",
      JSON.stringify(readdirSync(caseDir)) === JSON.stringify(["out"])
    );
  }

  // 2. Giá trị có khoảng trắng đầu/cuối được cắt gọn, ký tự đặc biệt vẫn thành JSON hợp lệ.
  {
    const caseDir = join(tempRoot, "trimmed");
    const outDir = join(caseDir, "out");
    mkdirSync(outDir, { recursive: true });

    const res = runWriteVersion(caseDir, { SHOP_RELEASE_VERSION: "  2026.12.28+build.1  " });
    check("biến có khoảng trắng bao quanh -> exit 0", res.status === 0, `status=${res.status}`);
    const versionPath = join(outDir, "version.json");
    if (existsSync(versionPath)) {
      const parsed = JSON.parse(readFileSync(versionPath, "utf8"));
      check(
        "biến có khoảng trắng bao quanh -> cắt gọn đúng giá trị",
        parsed.version === "2026.12.28+build.1",
        `got=${JSON.stringify(parsed.version)}`
      );
    } else {
      check("biến có khoảng trắng bao quanh -> có out/version.json", false);
    }
  }

  // 3. Thiếu SHOP_RELEASE_VERSION (kể cả khi có biến khác như APP_VERSION) -> exit 1, không đọc biến khác.
  {
    const caseDir = join(tempRoot, "missing-env");
    const outDir = join(caseDir, "out");
    mkdirSync(outDir, { recursive: true });

    const res = runWriteVersion(caseDir, {
      APP_VERSION: "api:v36",
      SHOP_EXPECTED_VERSION: "api:v36",
      NEXT_PUBLIC_VERSION: "api:v36",
    });
    check("thiếu biến SHOP_RELEASE_VERSION -> exit 1", res.status === 1, `status=${res.status}`);
    check(
      "thiếu biến SHOP_RELEASE_VERSION -> có thông điệp lỗi rõ ràng",
      Boolean(res.stderr && res.stderr.includes("write-version:") && res.stderr.includes("SHOP_RELEASE_VERSION")),
      `stderr=${JSON.stringify(res.stderr)}`
    );
    check(
      "thiếu biến SHOP_RELEASE_VERSION -> không tạo out/version.json",
      !existsSync(join(outDir, "version.json"))
    );
  }

  // 4. Biến SHOP_RELEASE_VERSION rỗng hoặc chỉ có khoảng trắng -> exit 1.
  for (const [label, emptyValue] of [
    ["chuỗi rỗng", ""],
    ["chỉ khoảng trắng", "   \t  "],
  ]) {
    const caseDir = join(tempRoot, `empty-${label.length}`);
    const outDir = join(caseDir, "out");
    mkdirSync(outDir, { recursive: true });

    const res = runWriteVersion(caseDir, { SHOP_RELEASE_VERSION: emptyValue });
    check(`SHOP_RELEASE_VERSION ${label} -> exit 1`, res.status === 1, `status=${res.status}`);
    check(
      `SHOP_RELEASE_VERSION ${label} -> có thông điệp lỗi rõ ràng`,
      Boolean(res.stderr && res.stderr.includes("write-version:") && res.stderr.includes("SHOP_RELEASE_VERSION")),
      `stderr=${JSON.stringify(res.stderr)}`
    );
    check(
      `SHOP_RELEASE_VERSION ${label} -> không tạo out/version.json`,
      !existsSync(join(outDir, "version.json"))
    );
  }

  // 5. Không có thư mục out/ -> exit 1, không tự tạo out/.
  {
    const caseDir = join(tempRoot, "missing-out");
    mkdirSync(caseDir, { recursive: true });

    const res = runWriteVersion(caseDir, { SHOP_RELEASE_VERSION: "test-1" });
    check("thiếu thư mục out/ -> exit 1", res.status === 1, `status=${res.status}`);
    check(
      "thiếu thư mục out/ -> có thông điệp lỗi rõ ràng",
      Boolean(res.stderr && res.stderr.includes("write-version:")),
      `stderr=${JSON.stringify(res.stderr)}`
    );
    check("thiếu thư mục out/ -> không tự tạo out/", !existsSync(join(caseDir, "out")));
  }

  // 6. out là tệp thường chứ không phải thư mục -> exit 1.
  {
    const caseDir = join(tempRoot, "file-out");
    mkdirSync(caseDir, { recursive: true });
    writeFileSync(join(caseDir, "out"), "not a directory\n", "utf8");

    const res = runWriteVersion(caseDir, { SHOP_RELEASE_VERSION: "test-1" });
    check("out là tệp thường -> exit 1", res.status === 1, `status=${res.status}`);
    check(
      "out là tệp thường -> có thông điệp lỗi rõ ràng",
      Boolean(res.stderr && res.stderr.includes("write-version:")),
      `stderr=${JSON.stringify(res.stderr)}`
    );
  }
} finally {
  rmSync(tempRoot, { recursive: true, force: true });
}

// 7. Kiểm cấu hình Cache-Control của /version.json trong firebase.json và firebase.staging.json.
for (const configName of ["firebase.json", "firebase.staging.json"]) {
  const configPath = join(frontendRoot, configName);
  const parsed = JSON.parse(readFileSync(configPath, "utf8"));
  const headerBlocks = Array.isArray(parsed?.hosting?.headers) ? parsed.hosting.headers : [];
  const versionBlock = headerBlocks.find((block) => block.source === "/version.json");
  check(`${configName} có khối header cho /version.json`, Boolean(versionBlock));
  const cacheHeader = Array.isArray(versionBlock?.headers)
    ? versionBlock.headers.find((h) => String(h.key || "").toLowerCase() === "cache-control")
    : null;
  check(
    `${configName} đặt Cache-Control: no-cache, max-age=0 cho /version.json`,
    cacheHeader?.value === "no-cache, max-age=0",
    `got=${JSON.stringify(cacheHeader?.value)}`
  );
}

console.log(
  failedCount === 0
    ? `test-write-version: OK ${totalCount}/${totalCount} ca đạt`
    : `test-write-version: ĐỎ — ${failedCount}/${totalCount} ca sai`
);
process.exit(failedCount === 0 ? 0 : 1);
