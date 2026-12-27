# Ghi chú phát triển FE Shop — Tệp phiên bản công khai cho đội trực (S10, Lô 2)

```mermaid
flowchart TD
  A["Dựng xong bộ tệp tĩnh của trang mua hàng"] --> B{"Có truyền tên phiên bản khi lên bản?"}
  B -- "thiếu hoặc để trống" --> C["Dừng lại và báo lỗi, không cho đăng bản thiếu tên"]
  B -- "đã truyền đủ" --> D{"Thư mục bản dựng đã có sẵn?"}
  D -- "chưa có" --> C
  D -- "đã có" --> E["Ghi tệp phiên bản vào thư mục bản dựng"]
  E --> F["Máy chủ phát tệp luôn trả bản mới, không lưu đệm cũ"]
  F --> G["Đội trực đọc từ ngoài để so khớp sau mỗi lần lên bản"]
```

- **Lô:** 2 · **Story:** `S10` (`S10-AC3`) · **Vai:** `fe-dev` (`gemini-4-carbon`, mức `high`) · **Ngày:** 28/12/2026
- **Hồ sơ thiết kế:** `00-yeu-cau.md`, `02b-tech-design.md` §3.6, `02c-giao-viec.md` (mục Lô 2)
- **Lệch thiết kế:** Không có.

## 1. Đã làm gì

- **Tạo mới `frontend/scripts/write-version.mjs` (`S10-AC3`, `02b` §3.6):**
  - Chỉ đọc duy nhất biến môi trường `SHOP_RELEASE_VERSION`; khi biến thiếu, rỗng hoặc chỉ gồm khoảng trắng thì in thông điệp lỗi tiếng Việt ra `stderr` và thoát với mã `1`.
  - Kiểm tra thư mục `out/` tồn tại và là thư mục trước khi ghi; thiếu `out/` (hoặc `out` không phải thư mục) thì in thông điệp lỗi tiếng Việt ra `stderr` và thoát với mã `1`, không tự tạo `out/`.
  - Ghi duy nhất tệp `out/version.json` với nội dung JSON `{"version":"<giá trị>"}` (mã hoá UTF-8, kết thúc bằng dòng mới), không đọc biến nào khác và không ghi thêm tệp hay khoá nào khác.
  - Không sửa `frontend/package.json` (quá trình `npm run dev` và `e2e` không cần biến `SHOP_RELEASE_VERSION`); không sửa `frontend/public/sw.js` (lớp chạy nền chỉ bắt yêu cầu điều hướng trang nên không giữ bản cũ của `/version.json`).
  - Không đưa `out/version.json` vào git (`out/` đã nằm trong `.gitignore` và chỉ commit theo pathspec).
- **Tạo mới `frontend/scripts/test-write-version.mjs`:**
  - 27 kiểm định đơn vị chạy trực tiếp bằng `node` theo quy trình Đỏ → Xanh trên thư mục tạm độc lập (tự dọn sạch sau khi chạy):
    - Có `SHOP_RELEASE_VERSION` hợp lệ và có `out/` → mã thoát `0`, `out/version.json` là JSON hợp lệ, chỉ có đúng một khoá `version` khớp giá trị truyền vào, không đụng tệp sẵn có trong `out/` và không sinh tệp lạ.
    - Giá trị có khoảng trắng đầu/cuối được cắt gọn đúng.
    - Thiếu `SHOP_RELEASE_VERSION` (kể cả khi môi trường có các biến khác như `APP_VERSION`, `SHOP_EXPECTED_VERSION`, `NEXT_PUBLIC_VERSION`) → mã thoát `1`, có thông điệp lỗi trên `stderr`, không tạo `out/version.json`.
    - `SHOP_RELEASE_VERSION` rỗng `""` hoặc toàn khoảng trắng → mã thoát `1`, có thông điệp lỗi, không tạo `out/version.json`.
    - Không có thư mục `out/` hoặc `out` là tệp thường → mã thoát `1`, có thông điệp lỗi, không tự tạo `out/`.
    - Kiểm tra cả `frontend/firebase.json` và `frontend/firebase.staging.json` đều là JSON hợp lệ và có khối header `/version.json` đặt `Cache-Control: no-cache, max-age=0`.
- **Cập nhật `frontend/firebase.json` và `frontend/firebase.staging.json`:**
  - Chỉ thêm khối header `"source": "/version.json"` với `Cache-Control: no-cache, max-age=0` ngay cạnh khối `"/sw.js"`. Giữ nguyên toàn bộ CSP và các khối cấu hình khác.

## 2. Giả định

- Không có giả định mới. Tài liệu vận hành `doc/ops/moi-truong.md` thuộc phạm vi Lô 1 theo `02c-giao-viec.md` nên Lô 2 không chạm tới.

## 3. API ngoài và mã nguồn trong kho đã đối chiếu (`file:line`)

- **Đối chiếu trong kho (chỉ đọc):**
  - `frontend/public/sw.js:31` — `if (req.method !== "GET" || req.mode !== "navigate") return;` xác nhận lớp chạy nền không chặn yêu cầu tải `/version.json`.
  - `frontend/firebase.json:48` và `frontend/firebase.staging.json:51` — mẫu cấu hình `Cache-Control: no-cache, max-age=0` của `/sw.js`.
  - `frontend/scripts/check-no-mock.mjs:12` — mẫu cấu trúc script kiểm tra thư mục `out/` bằng ESM Node chuẩn.
- **API chuẩn Node.js (đối chiếu khai báo trong `frontend/node_modules/@types/node/`):**
  - `node:fs` — `statSync`: `frontend/node_modules/@types/node/fs.d.ts:1027`
  - `node:fs` — `rmSync`: `frontend/node_modules/@types/node/fs.d.ts:1665`
  - `node:fs` — `mkdirSync`: `frontend/node_modules/@types/node/fs.d.ts:1801`
  - `node:fs` — `mkdtempSync`: `frontend/node_modules/@types/node/fs.d.ts:1951`
  - `node:fs` — `readdirSync`: `frontend/node_modules/@types/node/fs.d.ts:2144`
  - `node:fs` — `readFileSync`: `frontend/node_modules/@types/node/fs.d.ts:2912`
  - `node:fs` — `writeFileSync`: `frontend/node_modules/@types/node/fs.d.ts:3056`
  - `node:fs` — `existsSync`: `frontend/node_modules/@types/node/fs.d.ts:3556`
  - `node:path` — `join`: `frontend/node_modules/@types/node/path.d.ts:82`
  - `node:path` — `resolve`: `frontend/node_modules/@types/node/path.d.ts:96`
  - `node:child_process` — `spawnSync`: `frontend/node_modules/@types/node/child_process.d.ts:1363`
  - `node:os` — `tmpdir`: `frontend/node_modules/@types/node/os.d.ts:471`
  - `node:url` — `fileURLToPath`: `frontend/node_modules/@types/node/url.d.ts:309`
  - `process` — `execPath`: `frontend/node_modules/@types/node/process.d.ts:666`, `cwd`: `frontend/node_modules/@types/node/process.d.ts:707`, `env`: `frontend/node_modules/@types/node/process.d.ts:901`, `exit`: `frontend/node_modules/@types/node/process.d.ts:967`

## 4. Bằng chứng cổng kiểm chứng (20 dòng cuối mỗi lệnh)

### 4.1 `cd frontend && npm ci && npx tsc --noEmit && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build`

```text
Route (app)                                 Size  First Load JS
┌ ○ /                                    7.95 kB         144 kB
├ ○ /_not-found                            574 B         104 kB
├ ○ /about                               4.57 kB         141 kB
├ ○ /blog                                6.16 kB         150 kB
├ ○ /install-app                         5.58 kB         138 kB
├ ○ /pages                               5.39 kB         141 kB
├ ○ /shop                                7.86 kB         148 kB
├ ○ /shop/cart                           11.3 kB         152 kB
├ ○ /shop/checkout                       22.2 kB         161 kB
├ ○ /shop/item                           6.62 kB         143 kB
└ ○ /shop/orders                         13.8 kB         153 kB
+ First Load JS shared by all             103 kB
  ├ chunks/255-0e5ac6cd71b0e266.js       46.7 kB
  ├ chunks/4bd1b696-c023c6e3521b1417.js  54.2 kB
  └ other shared chunks (total)          2.06 kB


○  (Static)  prerendered as static content
```

### 4.2 `cd frontend && SHOP_RELEASE_VERSION=test-1 node scripts/write-version.mjs && cat out/version.json && node scripts/test-write-version.mjs`

```text
{"version":"test-1"}
test-write-version: OK 27/27 ca đạt
```

### 4.3 `python3 scripts/check_naming.py`

```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemGroupModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
```

## 5. Việc còn lại & câu hỏi mở

- **Câu hỏi 🔴:** Không có.
- **Việc còn lại (ngoài phạm vi Lô 2):** Sau khi Lô 1 (BE + runbook `doc/ops/moi-truong.md`) và Lô 2 được điều phối viên gộp và đăng lên staging kèm `SHOP_RELEASE_VERSION`, QA kiểm thật `https://cangca-loc-staging.web.app/version.json` (giá trị phiên bản, header `Cache-Control: no-cache, max-age=0`, so khớp `release.frontend_version_expected`).
