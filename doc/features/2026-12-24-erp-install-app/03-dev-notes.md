# Ghi chú phát triển — cài trang quản lý (ERP) thành app (EI-1, Lô E1)

```mermaid
flowchart TD
  A["Viết 6 bộ kiểm thử đỏ cho cấu hình, lớp chạy nền, xoá đệm và luật hiện thanh"] --> B["Hiện thực tệp mô tả app, lớp chạy nền và trang mất mạng tĩnh"]
  B --> C["Gắn thanh Cài đặt vào màn đăng nhập và khung quản lý, thêm trang hướng dẫn 2 thẻ"]
  C --> D["Gắn xoá sạch bộ nhớ đệm khi kết thúc phiên đăng nhập"]
  D --> E["Chạy kiểm kiểu, 129 bộ test đơn vị và kiểm bản build 4 chế độ"]
  E --> F["Chạy kịch bản trình duyệt 17 ca ở 360 và 1280 trên cổng ngẫu nhiên"]
```

- **Lô:** E1 · **Story:** `EI-1` (AC1–AC8) · **Vai:** `fe-dev` (`gemini-4-carbon`, mức `high`) · **Ngày:** 24/12/2026
- **Hồ sơ thiết kế:** `02-stories.md` (ĐÃ DUYỆT), `02b-tech-design.md`, `02c-giao-viec.md`
- **Lệch thiết kế:** Không có lệch thiết kế. Ba lựa chọn 🟡 ở `02b-tech-design.md` §8 được giữ nguyên (bấm X nhớ mãi theo máy; dùng chung bộ biểu tượng logo Cá Về `/brand/icon-*.png`, phân biệt bằng tên `"CV Quản lý"` / `"CV QL thử"`; bản thật mặc định tắt cờ cho tới khi Duy duyệt lên thật).

## 1. Tóm tắt phần FE đã làm (`erp-console/`)

1. **Manifest & cờ môi trường (`EI-1 AC1`, `AC2`, `02b` §2):**
   - `erp-console/features/pwa/config.ts`: đọc `process.env.NEXT_PUBLIC_PWA_MODE` (`off` | `staging` | `production`) ở một chỗ duy nhất lúc build.
   - `erp-console/public/manifest.webmanifest` (bản thật: `"Cá Về Quản lý"`, tên ngắn `"CV Quản lý"`, nền & màu chủ đề `#FBFBFC`) và `erp-console/public/manifest.staging.webmanifest` (bản thử: `"Cá Về Quản lý (thử)"`, tên ngắn `"CV QL thử"`, màu cam đất `#B45309`).
   - `erp-console/public/brand/{icon-192.png, icon-512.png, icon-maskable-512.png}`: chép nguyên tệp từ `frontend/public/brand/`.
   - `erp-console/app/layout.tsx`: khi `PWA_ENABLED` gắn `metadata.manifest`, `metadata.appleWebApp` và `<PwaRegister />` trong `<body>`; giữ nguyên `THEME_INIT_SCRIPT` và `RootRedirect`.
2. **Lớp chạy nền, trang mất mạng & xoá cache khi đăng xuất (`EI-1 AC6`, `02b` §3):**
   - `erp-console/public/sw.js`: viết tay, chỉ `PRECACHE = ["/offline/", "/brand/icon-192.png"]` trong kho `erp-offline-v1`. Trình xử lý `fetch` chỉ bắt `GET` điều hướng (`mode === "navigate"`) cùng origin ngoài `/api/*` với `cache: "no-cache"`; mọi cuộc gọi API khác origin (có `Authorization`), `POST`, gói JS `/_next/`, ảnh, font đều `return` sớm, không `respondWith`, không đọc/sửa header, không `.put(`. Khi mất mạng trả `/offline/` từ kho hoặc chuỗi HTML dự phòng 503 `"Mất kết nối"` khi kho vừa bị xoá. Nhánh `message` chỉ nhận `erp-reprecache` và nạp lại đúng 2 URL cố định trong `sw.js`.
   - `erp-console/scripts/sw-kill.js`: bản gỡ khẩn xoá mọi kho `erp-*`, gọi `self.registration.unregister()`, không có `fetch` listener.
   - `erp-console/public/offline/index.html`: trang tĩnh tự chứa (CSS inline theo token sáng/tối ERP, không `<script>`, không thuộc tính sự kiện JS nội tuyến, `noindex`), tiêu đề `"Mất kết nối"`, câu `"Kiểm tra mạng rồi mở lại app."` và liên kết `"Thử lại"` về `"/"`.
   - `erp-console/features/pwa/registerServiceWorker.ts` + `erp-console/features/auth/session.ts`: thêm `clearAppCaches()` xoá sạch mọi kho `caches.keys()` trên origin ERP rồi gửi `{ type: "erp-reprecache" }` cho lớp chạy nền; gắn vào `endSession()` (đường ra duy nhất của nút Đăng xuất, 401 hết phiên và lỗi đăng nhập giữa chừng).
3. **Thanh `"Cài đặt"` & trang hướng dẫn `/install-app/` (`EI-1 AC3`, `AC4`, `AC5`, `AC8`, `02b` §4):**
   - `erp-console/features/install-prompt/`: `browserDetect.ts`, `promptRules.ts` (`native_install` cho Chrome/Edge Android & máy tính có `beforeinstallprompt`; `guide_link` cho iPhone và Android không sự kiện; `guide_text` hiện liên kết `"Xem cách cài"` cho Firefox/Safari máy tính; ẩn trên `/install-app/`, `/print/*`, `standalone`, `installed`, hoặc khi đã bấm X), `installStorage.ts` (`erp_install_prompt_v1` chỉ lưu `dismissed_at` và `installed`), `installEvent.ts`, `focusMain.ts` (trả tiêu điểm về `#main` hoặc `.login` với `preventScroll: true`), `InstallPrompt.tsx` (+ `.module.css`), `IosInstallGuide.tsx`, `AndroidInstallGuide.tsx`, `InstallAppScreen.tsx` (+ `.module.css`).
   - Gắn `<InstallPrompt />` ở đầu `LoginScreen.tsx` (trên khối thương hiệu) và đầu `.center` trong `Shell.tsx` (trên `Topbar`, không đè `Sidebar` trái). Thêm `--h-install-bar: 44px` và `@media print { .install-bar { display: none !important } }` vào `shared/ui/globals.css`.
   - `erp-console/app/install-app/page.tsx`: đặt ở gốc `app/` (ngoài `(console)`), mở được khi chưa đăng nhập, có 2 thẻ WAI-ARIA `"iPhone (Safari)"` và `"Android (Chrome)"` chọn sẵn theo máy, dòng hướng dẫn máy tính và nút `"Về trang quản lý"`.
4. **CSP Firebase, kiểm bản build, tài liệu & kịch bản e2e (`EI-1 AC7`, `AC8`, `02b` §2, §3.4, §5):**
   - `erp-console/firebase.json` và `erp-console/firebase.staging.json`: chỉ chèn thêm `manifest-src 'self';` ngay sau `font-src 'self' data:;`, giữ nguyên toàn bộ các chỉ thị CSP còn lại; thêm `Cache-Control: no-cache, max-age=0` cho `/sw.js`, `/offline/**`, `/*.webmanifest` (kèm `Content-Type: application/manifest+json; charset=utf-8`).
   - `erp-console/scripts/check-pwa-build.mjs`: kiểm tự động hợp đồng `out/sw.js`, `out/offline/index.html`, hai manifest, biểu tượng, thẻ `<head>` của `out/index.html` + `out/login/index.html`, `out/install-app/index.html` và so khớp nguyên văn CSP trong cả hai tệp `firebase*.json` cho 4 chế độ (`staging`, `production`, `off`, `off --kill-switch`).
   - `erp-console/e2e/erp_install_app.py`: 17 ca kiểm Playwright ở 360 px và 1280 px (cả sáng và tối, kiểm CDP `Page.getInstallabilityErrors`, kiểm Cache Storage trước/sau Đăng xuất, cắt mạng vào `/orders/` hiện `"Mất kết nối"`, kiểm in ấn ẩn thanh, vùng bấm ≥ 44 px, không cuộn ngang).
   - Cập nhật `erp-console/README.md` và đoạn `Shop / ERP` trong `doc/ops/moi-truong.md`.

## 2. API trong repo và thư viện ngoài đã dùng (`file:line`)

- `erp-console/shared/ui/BrandMark.tsx:14` — `BrandMark` (hiện logo Cá Về trên trang `/install-app/`).
- `erp-console/shared/ui/Icon.tsx:2` — `Icon` (icon Material Symbols tự host `close`, `check_circle`, `info`, `progress_activity`).
- `erp-console/shared/lib/token.ts:18` — `setToken` (gọi sẵn trong `endSession()`).
- `erp-console/features/auth/signedInAt.ts:15` — `forgetSignedIn` (gọi sẵn trong `endSession()`).
- `erp-console/features/auth/session.ts:32` — `endSession` (gắn `void clearAppCaches()`).
- `erp-console/e2e/e2e_support.py:23` — `finish` (tổng kết mã thoát cho kịch bản e2e `erp_install_app.py`).
- `erp-console/node_modules/next/dist/lib/metadata/types/metadata-interface.d.ts:55` — kiểu `Metadata` (`manifest`, `appleWebApp`, `robots`, `title`).
- `erp-console/node_modules/next/dist/client/components/navigation.d.ts:61` — `useRouter` (`next/navigation`).
- `erp-console/node_modules/next/link.d.ts:1` — `Link` (`next/link`).

## 3. Bằng chứng cổng kiểm chứng (20 dòng cuối mỗi lệnh)

### 3.1 `cd erp-console && npm ci && npx tsc --noEmit && npm test`

```text
 ✓ features/ai/settings/settingsPayload.test.ts (27 tests) 8072ms
   ✓ SR-AIS-02: limits phẳng (5)
     ✓ BE trả limits phẳng {kg, vnd} (chuỗi); ô hiện đúng giá trị của người dùng 469ms
     ✓ lưu qua API với kg để trống: 200, ngưỡng kg biến mất, vnd giữ 520ms
     ✓ BE từ chối chuỗi rỗng ở ngưỡng (mock giống BE: số không hợp lệ -> 400) 504ms
   ✓ SR-AIS-03: lưu không làm mất cấu hình nhóm (6)
     ✓ nền: nhóm Thu mua OFF làm mọi lệnh của nhóm OFF 758ms
     ✓ đổi 1 lệnh rồi lưu bằng buildMyConfigPayload: mọi lệnh khác giữ nguyên mức, nhóm vẫn OFF 1260ms
     ✓ không đổi gì rồi lưu: không lệnh nào đổi mức (đặc biệt không OFF -> C/A) 1257ms
     ✓ ghi lại đủ cả nhóm chưa cấu hình: giá trị gửi bằng đúng giá trị mặc định nên mức không đổi 757ms
     ✓ tái hiện lỗi cũ: lưu KHÔNG kèm groups thì BE đặt lại group_levels = {} và lệnh OFF thành C 1259ms
   ✓ B1: ô ngưỡng theo cờ supports_limits, không theo việc limits đang có khoá (5)
     ✓ xoá cả hai ô rồi lưu qua mock: BE trả limits null nhưng supports_limits vẫn true nên ô còn để nhập lại 506ms
   ✓ B2: thông báo lỗi lưu nêu rõ lệnh nào (5)
     ✓ qua mock thật: lệnh ngoài quyền gửi lên -> 400 BR-AI-19, thông báo nêu id lệnh sai (mock trải errors như BE) 504ms

 Test Files  129 passed (129)
      Tests  1489 passed (1489)
   Start at  19:54:00
   Duration  8.34s (tests 57%, transform 25%, import 15%, worker 2%)
```

### 3.2 Bản thử (`NEXT_PUBLIC_PWA_MODE=staging`, `NEXT_PUBLIC_USE_MOCK=0`)

```text
├ ○ /purchasing/new                      12.9 kB         137 kB
├ ○ /reports                             11.7 kB         132 kB
├ ○ /returns                             2.73 kB         139 kB
├ ○ /returns/detail                      7.12 kB         150 kB
├ ○ /set-password                        2.84 kB         117 kB
├ ○ /staff                               8.96 kB         144 kB
├ ○ /staff/detail                        7.09 kB         148 kB
├ ○ /stocktake                           9.62 kB         130 kB
├ ○ /stocktake/detail                    9.81 kB         147 kB
├ ○ /stocktake/edit                        142 B         132 kB
├ ○ /stocktake/new                         142 B         132 kB
├ ○ /suppliers                           9.67 kB         135 kB
├ ○ /suppliers/detail                    5.29 kB         151 kB
├ ○ /vouchers                            7.63 kB         152 kB
├ ○ /vouchers/edit                         208 B         152 kB
└ ○ /vouchers/new                          208 B         152 kB
+ First Load JS shared by all             103 kB
  ├ chunks/1255-1886d13c927fe969.js      46.4 kB
  ├ chunks/4bd1b696-100b9d70ed4e49c1.js  54.2 kB
  └ other shared chunks (total)          2.83 kB

○  (Static)  prerendered as static content

check-pwa-build (--mode staging): XANH — bản build ERP đạt hợp đồng PWA & bảo mật.
```

*(Ghi chú `check-no-mock.mjs`: hiện báo 45 chỗ cũ ở chunk dùng chung của `features/orders/mock.ts`, `features/auth/mock.ts`, `features/deliveries/mock.ts`, `features/catalog/mock.ts` như điều phối đã lưu ý; lô E1 không có file mock mới và không phát sinh bất kỳ chỗ lọt nào ở `install-app`, `pwa`, `install-prompt`, `sw.js`, `offline/`.)*

### 3.3 Bản thật (`NEXT_PUBLIC_PWA_MODE=production`, `NEXT_PUBLIC_USE_MOCK=0`)

```text
├ ○ /purchasing/new                      12.9 kB         137 kB
├ ○ /reports                             11.7 kB         132 kB
├ ○ /returns                             2.73 kB         139 kB
├ ○ /returns/detail                      7.12 kB         150 kB
├ ○ /set-password                        2.84 kB         117 kB
├ ○ /staff                               8.96 kB         144 kB
├ ○ /staff/detail                        7.09 kB         148 kB
├ ○ /stocktake                           9.62 kB         130 kB
├ ○ /stocktake/detail                    9.81 kB         147 kB
├ ○ /stocktake/edit                        142 B         132 kB
├ ○ /stocktake/new                         142 B         132 kB
├ ○ /suppliers                           9.67 kB         135 kB
├ ○ /suppliers/detail                    5.29 kB         151 kB
├ ○ /vouchers                            7.63 kB         152 kB
├ ○ /vouchers/edit                         208 B         152 kB
└ ○ /vouchers/new                          208 B         152 kB
+ First Load JS shared by all             103 kB
  ├ chunks/1255-1886d13c927fe969.js      46.4 kB
  ├ chunks/4bd1b696-100b9d70ed4e49c1.js  54.2 kB
  └ other shared chunks (total)          2.83 kB

○  (Static)  prerendered as static content

check-pwa-build (--mode production): XANH — bản build ERP đạt hợp đồng PWA & bảo mật.
```

### 3.4 Tắt cờ mặc định (`--mode off`) và bản gỡ khẩn (`--mode off --kill-switch`)

```text
├ ○ /reports                             11.7 kB         132 kB
├ ○ /returns                             2.73 kB         139 kB
├ ○ /returns/detail                      7.12 kB         150 kB
├ ○ /set-password                        2.84 kB         117 kB
├ ○ /staff                               8.96 kB         144 kB
├ ○ /staff/detail                        7.09 kB         148 kB
├ ○ /stocktake                           9.62 kB         130 kB
├ ○ /stocktake/detail                    9.81 kB         147 kB
├ ○ /stocktake/edit                        142 B         132 kB
├ ○ /stocktake/new                         142 B         132 kB
├ ○ /suppliers                           9.67 kB         135 kB
├ ○ /suppliers/detail                    5.29 kB         151 kB
├ ○ /vouchers                            7.63 kB         152 kB
├ ○ /vouchers/edit                         208 B         152 kB
└ ○ /vouchers/new                          208 B         152 kB
+ First Load JS shared by all             103 kB
  ├ chunks/1255-1886d13c927fe969.js      46.4 kB
  ├ chunks/4bd1b696-100b9d70ed4e49c1.js  54.2 kB
  └ other shared chunks (total)          2.83 kB

○  (Static)  prerendered as static content

check-pwa-build (--mode off): XANH — bản build ERP đạt hợp đồng PWA & bảo mật.
check-pwa-build (--mode off --kill-switch): XANH — bản build gỡ khẩn ERP (sw-kill) đạt hợp đồng.
```

### 3.5 Cổng đặt tên, đồng bộ workspace và chốt chặn lệnh

```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemGroupModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
sync_ai_workspace: OK - 0 file, 21 liên kết khớp .claude/.
48/48 ca đúng, định dạng Claude và Antigravity đúng
```

### 3.6 Kịch bản trình duyệt `PORT=0 python3 e2e/erp_install_app.py` (360 px & 1280 px, bản tĩnh mock + staging)

```text
PASS Ca 1a: 360px iPhone Safari /login/ hiện thanh Cài đặt, vùng bấm >= 44px, không cuộn ngang
PASS Ca 1b: bấm Cài đặt trên iPhone mở /install-app/ khi chưa đăng nhập, thẻ 'iPhone (Safari)' đang chọn, không cuộn ngang
PASS Ca 2a: 360px Android Chrome bấm Cài đặt gọi prompt()
PASS Ca 2b: 360px Android Chrome mở /install-app/ chọn sẵn thẻ 'Android (Chrome)'
PASS Ca 3a: 1280px Chrome máy tính sau đăng nhập: thanh nằm trên Topbar, bên phải Sidebar (không đè menu trái), không cuộn ngang
PASS Ca 3b: 1280px Chrome máy tính bấm Cài đặt gọi prompt()
PASS Ca 4a: 1280px Firefox máy tính không hiện nút 'Cài đặt', hiện liên kết 'Xem cách cài' tới /install-app/
PASS Ca 4b: 1280px /install-app/ hiện ghi chú máy tính và đủ 2 thẻ hướng dẫn, không cuộn ngang
PASS Ca 7: /print/label/?note=32 không có thanh Cài đặt; emulate_media('print') ở trang console ẩn thanh
PASS Ca 5: bấm X ẩn thanh ngay, tải lại / đăng xuất / đăng nhập lại vẫn ẩn, khoá lưu chỉ có dismissed_at & installed
PASS Ca 6: display-mode standalone ẩn thanh Cài đặt, ghi erp_app_launched_v1='1' và /install-app/ báo 'Bạn đang mở trong app'
PASS Ca 6b: chế độ tối (dark mode) 360px hiển thị thanh Cài đặt đúng token dark, không cuộn ngang
PASS Ca 10: CDP Page.getInstallabilityErrors trả rỗng ở /login/ (Installable, AC8)
PASS Ca 8a: sau khi duyệt Tổng quan, Đơn, Kho: Cache Storage chỉ có erp-offline-v1 với đúng /offline/ và /brand/icon-192.png
PASS Ca 8b: sau khi Đăng xuất: Cache Storage được xoá và chỉ nạp lại đúng 2 tệp tĩnh, không còn dữ liệu phiên
PASS Ca 9: mất mạng điều hướng /orders/ hiện trang 'Mất kết nối', không trắng trang
PASS Không có lỗi console/pageerror ngoài ca cắt mạng cố ý
17/17 PASS
```

## 4. Việc còn lại

- Điều phối viên chạy lại cổng kiểm chứng, soát diff bảo mật (`public/sw.js`, `features/auth/session.ts`, CSP hai tệp `firebase*.json`), gộp nhánh cùng lô sửa `check-no-mock` của `features/orders` và deploy lên `https://cangca-erp-staging.web.app`.
- `qa-tester` kiểm thật trên staging (`https://cangca-erp-staging.web.app`) ở 360 px / 1280 px và thiết bị di động thật, ghi `04-qa-report.md`.
- Chỉ bật `NEXT_PUBLIC_PWA_MODE=production` trên bản thật sau khi QA tổng APPROVED và Duy duyệt lên thật.
