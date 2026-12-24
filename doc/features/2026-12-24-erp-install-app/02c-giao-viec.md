# Giao việc — cài trang quản lý (ERP) thành app (EI-1)

```mermaid
flowchart TD
    A["Duy duyệt story, điều phối duyệt thiết kế"] --> L1["Lô E1: cài app cho trang quản lý"]
    L1 --> K1["Điều phối chạy lại kiểm chứng"]
    K1 --> T1["Soát lớp chạy nền, đăng xuất, bảo mật"]
    T1 --> R1{"QA kiểm thật 360 và 1280, đạt?"}
    R1 -->|"Chưa"| L1
    R1 -->|"Đạt"| S["Gộp main, lên bản thử cho Duy"]
    S --> D{"Duy duyệt lên thật?"}
    D -->|"Duyệt"| X["Build bản thật bật cài app, đánh dấu xong"]
```

> Claude (Tech Lead, `claude-opus-5-5`) · 24/12/2026 · Trạng thái: **NHÁP** chờ điều phối duyệt.
> Người hiện thực: worker `fe-dev` (Orca) → điều phối tự chạy lại kiểm chứng + soát diff → `qa-tester` (Sonnet), theo
> quy trình lô trong `AGENTS.md`.
> Nhánh: worktree của worker tách từ `origin/main`; QA APPROVED thì điều phối commit theo pathspec, gộp `main`, push.

## Điều kiện đầu vào
- `02-stories.md`: ĐÃ DUYỆT (24/12) · `02b-tech-design.md`: chờ điều phối duyệt.
- Không có việc phải xong trước. Không có BE, migration hay đổi API.
- Bảng việc: không lô nào khác đang sửa `erp-console/shared/ui/shell/`, `erp-console/features/auth/`, `erp-console/app/layout.tsx`,
  `erp-console/firebase*.json` (điều phối kiểm `doc/ops/bang-viec.md` trước khi giao).

## Lô
| ☐/☑ | Lô | Story | BE / FE | Được sửa (thư mục/file) | Không được đụng | Commit |
|---|---|---|---|---|---|---|
| ☐ | E1 | EI-1 (AC1–AC8) | FE | xem danh sách dưới | `frontend/`, `backend/`, `adapter/`, `doc/decisions.md`, `02-stories.md`, `02b-tech-design.md`, `shared/ui/themeScript.ts`, `shared/lib/nav.ts`, `Sidebar.tsx`, `AvatarMenu.tsx`, `features/auth/components/AuthProvider.tsx`, `package.json`/`package-lock.json` | — |

**Lô E1 — được tạo mới** (trong `erp-console/`):
- `features/pwa/{config.ts, displayMode.ts, registerServiceWorker.ts, PwaRegister.tsx, README.md}` + test
  `features/pwa/{config.test.ts, serviceWorker.test.ts, appCache.test.ts}`
- `features/install-prompt/{browserDetect.ts, promptRules.ts, installStorage.ts, installEvent.ts, focusMain.ts,
  InstallPrompt.tsx, InstallPrompt.module.css, InstallAppScreen.tsx, InstallAppScreen.module.css, IosInstallGuide.tsx,
  IosInstallGuide.module.css, AndroidInstallGuide.tsx, AndroidInstallGuide.module.css, README.md}` + test
  `features/install-prompt/{promptRules.test.ts, installStorage.test.ts}`
- `app/install-app/page.tsx`
- `public/{sw.js, manifest.webmanifest, manifest.staging.webmanifest, offline/index.html}`,
  `public/brand/{icon-192.png, icon-512.png, icon-maskable-512.png}` (chép nguyên tệp từ `frontend/public/brand/`)
- `scripts/{check-pwa-build.mjs, sw-kill.js}`
- `e2e/erp_install_app.py`

**Lô E1 — được sửa:** `erp-console/app/layout.tsx`, `erp-console/shared/ui/shell/Shell.tsx`,
`erp-console/shared/ui/globals.css`, `erp-console/features/auth/components/LoginScreen.tsx`,
`erp-console/features/auth/session.ts`, `erp-console/features/auth/session.test.ts`, `erp-console/firebase.json`,
`erp-console/firebase.staging.json`, `erp-console/README.md`, `doc/ops/moi-truong.md` (chỉ đoạn "Shop / ERP" theo 02b §2),
`doc/features/2026-12-24-erp-install-app/03-dev-notes.md` (mới).

**Được thêm:** không thêm package. Chép code từ `frontend/` sang, không `import` từ `frontend/`.

## Mỗi lô: điều kiện xong
Lệnh kiểm chứng (dán 20 dòng cuối từng lệnh vào `03-dev-notes.md`):
```bash
cd erp-console && npm ci && npx tsc --noEmit && npm test
# bản thử
rm -rf out .next && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_PWA_MODE=staging NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build \
  && node scripts/check-no-mock.mjs && node scripts/check-pwa-build.mjs --mode staging
# bản thật
rm -rf out .next && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_PWA_MODE=production NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build \
  && node scripts/check-no-mock.mjs && node scripts/check-pwa-build.mjs --mode production
# tắt cờ (mặc định) và gỡ khẩn
rm -rf out .next && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build && node scripts/check-pwa-build.mjs --mode off
cp scripts/sw-kill.js out/sw.js && node scripts/check-pwa-build.mjs --mode off --kill-switch   # chỉ thử trên out/, không đè public/sw.js
cd .. && python3 scripts/check_naming.py && python3 scripts/sync_ai_workspace.py --check
```

Test bắt buộc (02b §3.4):
- Lớp chạy nền: không `respondWith` cho API khác origin có `Authorization`, `POST`, JS `/_next/`, điều hướng `/api/`;
  không ghi kho ngoài `install`/`erp-reprecache`; mất mạng ra trang "Mất kết nối" (cả khi kho rỗng); quét nguồn không có
  `.put(`, `Authorization`, `importScripts`, URL tuyệt đối.
- `endSession()` gọi `clearAppCaches()`; `clearAppCaches` xoá mọi kho và không ném lỗi khi trình duyệt thiếu API.
- `promptRules`: đủ bảng 02b §4.2 (đã cài, `standalone`, đã bấm X, `/install-app/`, `/print/label/`, Android có/không sự
  kiện, iPhone, máy tính có/không sự kiện, cờ `off`).
- `installStorage`: chỉ lưu `dismissed_at`, `installed`; giá trị hỏng trả mặc định.

E2e Playwright `e2e/erp_install_app.py` (bản build **mock** `NEXT_PUBLIC_USE_MOCK=1 NEXT_PUBLIC_PWA_MODE=staging`, phục vụ
tĩnh `out/` ở cổng 3101 như `e2e/s7_shell.py`; cổng bận thì dừng, không kill), chụp ảnh **360 px và 1280 px**:
1. 360 px, UA iPhone Safari: `/login/` có thanh, nút đúng chữ "Cài đặt"; bấm → `/install-app/`, thẻ "iPhone (Safari)"
   đang chọn; trang mở được khi chưa đăng nhập.
2. 360 px, UA Android Chrome, giả sự kiện `beforeinstallprompt` (`addInitScript` phát `Event` có `prompt()` ghi cờ):
   bấm "Cài đặt" → `prompt()` được gọi; `/install-app/` mở thẻ "Android (Chrome)".
3. 1280 px, UA Chrome máy tính + sự kiện giả: đăng nhập `chu_vua` → thanh nằm trên `Topbar`, không đè menu trái; bấm
   "Cài đặt" → `prompt()`.
4. 1280 px, UA Firefox máy tính, không sự kiện: không có nút "Cài đặt", có liên kết "Xem cách cài" tới `/install-app/`.
5. Bấm X → thanh mất, tải lại và đăng nhập lại vẫn mất (nhớ theo máy).
6. Giả `display-mode: standalone` (`addInitScript` đè `matchMedia`) → không có thanh; `/install-app/` báo đang trong app.
7. `/print/label/?note=…` (sau đăng nhập) → không có thanh; `page.emulate_media(media="print")` ở trang console → thanh ẩn.
8. Lớp chạy nền: sau khi duyệt 3 trang (Tổng quan, Đơn, Kho) `caches.keys()` chỉ có `erp-offline-v1` và kho đó chỉ chứa
   đúng `/offline/` + `/brand/icon-192.png`; bấm Đăng xuất → không còn URL nào khác 2 URL trên (chờ reprecache), không có
   kho lạ.
9. Mất mạng (`context.set_offline(True)`) rồi điều hướng `/orders/` → thấy "Mất kết nối", không trắng trang.
10. Installable: CDP `Page.getInstallabilityErrors` trả rỗng ở `/login/` (thay Lighthouse, AC8).
11. Cờ tắt: build vắng `NEXT_PUBLIC_PWA_MODE` → không có `<link rel="manifest">`, không thanh (có thể chạy bằng
    `check-pwa-build --mode off` thay e2e).

Sau đó `qa-tester` kiểm lại trên **staging** thật `https://cangca-erp-staging.web.app` (Chrome Android thật hoặc
emulation, Safari iPhone nếu có), ghi `04-qa-report.md`; không PASS bằng đọc code. Điều phối tự soát diff ở các điểm:
`sw.js`, `session.ts`, CSP hai tệp firebase, không có `fetch`/`localStorage` mới ngoài 02b.

## Điểm dừng hỏi Duy
- Code lệch thiết kế (ví dụ cần cache thêm tệp nào ngoài 2 tệp, cần sửa `AuthProvider`, cần nới CSP khác `manifest-src`)
  → ghi "Lệch thiết kế" trong `03-dev-notes.md`, dừng lô.
- Bật `NEXT_PUBLIC_PWA_MODE=production` cho ERP thật: chỉ khi Duy duyệt lên thật (sau QA tổng).
- Bất kỳ việc nào đụng tiền, giá vốn, phân quyền, menu ngoài phạm vi story.
