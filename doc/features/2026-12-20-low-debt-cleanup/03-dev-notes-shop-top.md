# Ghi chú triển khai FE — Thanh cài app trên cùng, nút quay lại và 2 thẻ hướng dẫn cài app (LD-1, LD-2, LD-6, LD-7)

```mermaid
flowchart TD
  A["Khách mở trang Shop"] --> B{"Điện thoại, cờ cài bật, chưa cài, ngoài 7 ngày ẩn và không ở trang cấm?"}
  B -- "có" --> C["Đoạn mã sớm chừa sẵn chiều cao thanh trên cùng trước khi giao diện tải xong"]
  B -- "không" --> D["Không chừa khoảng trống phía trên đầu trang"]
  C --> E["Giao diện tải xong: thanh hiện nút Cài đặt một dòng, khớp đúng chỗ đã chừa"]
  E -- "bấm đóng hoặc sang giỏ, thanh toán" --> F["Gỡ ngay chỗ chừa và ẩn thanh"]
  E -- "bấm Cài đặt mở màn hướng dẫn" --> J["Hiện 2 thẻ iPhone (Safari) và Android (Chrome), mở sẵn thẻ đúng máy"]
  J -- "bấm quay lại ở đầu trang" --> G{"Đã đi qua trang khác trong Shop?"}
  G -- "rồi" --> H["Lùi về đúng trang vừa xem trong Shop"]
  G -- "chưa, mở thẳng từ link chia sẻ" --> I["Về trang dự phòng trong Shop, không rời Shop"]
```

> Vai: `fe-dev` (Gemini 4 Carbon) · Ngày: 2026-12-20 · Story: **LD-1 (AC1–AC3), LD-2 (AC1–AC2), LD-6 (AC1–AC2), LD-7 (AC1–AC3)** (`doc/features/2026-12-20-low-debt-cleanup/02-stories.md`).

## 1. Những gì đã thực hiện

### LD-1 — Chừa chỗ thanh cài app trước khi JS React chạy
- **`frontend/features/install-prompt/reserveScript.ts`** (mới):
  - Tách hàm thuần `shouldReserveInstallPrompt(input)` và bộ sinh script inline `buildInstallPromptReserveScript(pwaEnabled)` đặt `data-install-prompt="reserve"` trên `<html>` trước khi gói JS React nạp.
  - Điều kiện khớp 1-1 với `shouldShow` (`frontend/features/install-prompt/promptRules.ts:71`) ở ngữ cảnh mặc định: cờ `PWA_ENABLED` bật; không ở chế độ `display-mode: standalone` / `navigator.standalone`; chưa ghi nhận đã cài (`shop_install_prompt_v1.installed` hoặc `shop_app_launched_v1 === "1"`); không nằm trong 7 ngày ẩn (`DISMISS_MS` = `7 * 24 * 60 * 60 * 1000`); đường dẫn chuẩn hoá không thuộc `FORBIDDEN_PATHS` (`/shop/cart/`, `/shop/checkout/`, `/shop/orders/`, `/install-app/`); nền tảng điện thoại/máy tính bảng khớp `detectPlatform` (`browserDetect.ts:24`). Toàn bộ thao tác `matchMedia` và `localStorage` bọc `try/catch`.
- **`frontend/app/layout.tsx`**:
  - Gắn `suppressHydrationWarning` trên `<html>` và chỉ chèn `<script dangerouslySetInnerHTML={{ __html: INSTALL_PROMPT_RESERVE_SCRIPT }} />` ở đầu `<body>` khi `PWA_ENABLED` bật (CSP của Shop trong `frontend/firebase.json` và `frontend/firebase.staging.json` cho phép `script-src 'self' 'unsafe-inline'`; bản build `--mode off` không chèn script).
- **`frontend/app/globals.css`, `frontend/features/install-prompt/InstallPrompt.module.css`, `frontend/features/install-prompt/InstallPrompt.tsx`**:
  - Khai báo biến chiều cao `--h-install-bar: calc(var(--h-btn-md) + 2 * var(--space-1) + 1px)` (53 px = 44 px vùng bấm + 2×4 px đệm dọc + 1 px viền dưới) và quy tắc `html[data-install-prompt="reserve"] [data-install-slot]:empty` chừa sẵn đúng chiều cao + màu nền `--surface-tint` + viền `--accent-border`.
  - Khi `InstallPrompt` render `<aside>` bên trong `[data-install-slot]`, bộ chọn `:empty` tự ngừng khớp ngay trong cùng lượt cập nhật DOM nên không bao giờ nhân đôi chiều cao.
  - Dùng `useLayoutEffect` trên trình duyệt để đồng bộ/gỡ `data-install-prompt` ngay trước khi vẽ khung hình khi `InstallPrompt` quyết định không hiện, khi khách bấm nút đóng `X`, khi khách cài xong (`accepted` / `appinstalled`), hoặc khi chuyển trang phía client sang `/shop/cart/`, `/shop/checkout/`, `/install-app/`.
  - Sửa B1 (QA vòng 1, `LD-1-AC3`): tách `focusMainContent()` sang `frontend/features/install-prompt/focusMain.ts` gọi `focus({ preventScroll: true })` (có dự phòng `focus()`) để bấm `X` vẫn chuyển tiêu điểm về `#main-content` mà không làm trang cuộn xuống 125 px; nâng `test-install-prompt.mjs` lên 217/217 đạt.

### LD-2 — Nút quay lại ở header phụ (`useGoBack`) không phụ thuộc `document.referrer`
- **`frontend/components/ShopHeader.tsx`, `frontend/components/ShopFrame.tsx`**:
  - Thêm bộ đếm bước điều hướng nội bộ `recordShopNavigation(normalizedPath, headerVariant)` gọi từ `ShopFrame` mỗi khi chuyển màn trong Shop, kết hợp lắng nghe `popstate` (bỏ qua nhảy neo `#hash` trong cùng trang như mục lục chính sách).
  - Cập nhật `useGoBack(backHref)` (`ShopHeader.tsx:136`): nếu đã có bước điều hướng trong phiên Shop (`shopNavDepth > 0`) hoặc trang đầu phiên được mở từ cùng origin (`document.referrer` cùng origin) và `window.history.length > 1` thì gọi `router.back()`; ngược lại (mở thẳng `/install-app/` từ tab mới hoặc link chia sẻ ngoài Shop kể cả khi `history.length > 1`) thì gọi `router.push(backHref)` để không rời Shop.

### LD-6 — Đổi nhãn nút trên thanh cài app sang "Cài đặt" và đồng bộ câu hướng dẫn
- **`frontend/features/install-prompt/promptRules.ts`, `frontend/features/install-prompt/InstallPrompt.tsx`, `frontend/features/install-prompt/InstallPrompt.module.css`**:
  - Khai báo hằng `INSTALL_PROMPT_BUTTON_LABEL = "Cài đặt"` (`promptRules.ts:9`) và dùng cho nút hành động chính trên `InstallPrompt` (`InstallPrompt.tsx:207`, áp dụng cho cả hai biến thể `native_install` và `guide_link` — `LD-6-AC1`).
  - Thêm `white-space: nowrap` trên `.installBtn` và ngưỡng mobile-first `< 360 px` (`font-size: 12px; line-height: 1.3` cho `.mainLine`, `padding-left: var(--space-2)`, `gap: 6px`, `padding-inline: var(--space-3)` cho `.installBtn`; từ `360 px` giữ nguyên `13px / 1.35`, `padding-left: var(--space-3)`, `padding-inline: 14px`) để ở cả `320 px`, `360 px`, `390 px` (iPhone 13) và `1280 px` nút `"Cài đặt"` luôn nằm trên 1 dòng, câu giới thiệu tối đa 2 dòng trong khung `44 px`, thanh luôn một hàng, chiều cao giữ đúng `53 px` (`--h-install-bar`, khớp 1-1 chỗ chừa `LD-1`).
- **`frontend/features/install-prompt/InstallAppScreen.tsx`, `frontend/features/install-prompt/README.md`**:
  - Cập nhật câu hướng dẫn trên `/install-app/` (`InstallAppScreen.tsx:139`) nhắc đúng `nút “Cài đặt” trên thanh đầu trang Shop` (`LD-6-AC2`), đồng bộ mô tả và sơ đồ Mermaid trong `README.md`.
- **Số đo Playwright thực tế** (bản build tĩnh `NEXT_PUBLIC_PWA_MODE=staging`, phục vụ ở cổng ngẫu nhiên `56568`, không đụng `8000/3000/3100`):
  - **Viewport `320 × 680` (iPhone 13 `guide_link` & Pixel 7 `native_install`)**: nhãn nút `"Cài đặt"` `1` dòng (`73.5 × 44 px`, `white-space: nowrap`), nút đóng `44 × 44 px`, câu giới thiệu `2` dòng (`12px`, cao `31.19 px`), cùng một hàng (`sameRow = true`), chiều cao thanh `53 px` = chỗ chừa trước JS `53 px` (lệch `0 px`), `scrollWidth = clientWidth = 320` (không cuộn ngang), `0` lỗi console.
  - **Viewport `360 × 780` (iPhone 13 `guide_link` & Pixel 7 `native_install`)**: nhãn nút `"Cài đặt"` `1` dòng (`77.5 × 44 px`), nút đóng `44 × 44 px`, câu giới thiệu `2` dòng (`13px`, cao `35.09 px`), chiều cao thanh `53 px` = chỗ chừa `53 px` (lệch `0 px`), `scrollWidth = clientWidth = 360`, `0` lỗi console.
  - **iPhone 13 chuẩn `390 × 664` (`guide_link`)**: nhãn nút `"Cài đặt"` `1` dòng (`77.5 × 44 px`), chiều cao thanh `53 px` = chỗ chừa `53 px` (lệch `0 px`), `scrollWidth = clientWidth = 390`, `0` lỗi console.
  - **Viewport `1280 × 800`**: máy tính để bàn ẩn thanh (`slotHeight = 0 px`); UA cảm ứng iPad/mobile rộng `1280 px` hiện thanh `1` hàng cao `53 px`, nút `"Cài đặt"` `1` dòng, câu giới thiệu `1` dòng (`14px`), không cuộn ngang.

### LD-7 — Hai thẻ hướng dẫn "iPhone (Safari)" và "Android (Chrome)" trên `/install-app/`
- **`frontend/features/install-prompt/promptRules.ts`**:
  - Giữ nguyên `resolveInstallGuideBranch(input)` cho các trạng thái `pwa_disabled`, `already_in_app`, `in_app`, `android_native`, `desktop`…
  - Bổ sung kiểu `InstallGuideTab = "ios" | "android"`, hằng `INSTALL_TAB_LABELS` (`"iPhone (Safari)"`, `"Android (Chrome)"`) và hàm thuần `resolveDefaultInstallTab(input)` (`promptRules.ts:135`): mở sẵn `"android"` khi thiết bị là Android (kể cả WebView nhúng `in_app` có `inAppHostOs === "android"`), và mở sẵn `"ios"` cho iPhone/iPad, máy tính hoặc thiết bị lạ (`LD-7-AC1`).
- **`frontend/features/install-prompt/AndroidInstallGuide.tsx`, `frontend/features/install-prompt/AndroidInstallGuide.module.css`** (mới) & **`IosInstallGuide.tsx`**:
  - Dựng `AndroidInstallGuide` gồm 3 bước Chrome (`1. Bấm menu ⋮ của trình duyệt` → `2. Chọn “Cài đặt ứng dụng” hoặc “Thêm vào màn hình chính”` → `3. Bấm “Cài đặt” để hoàn tất`) kèm 3 hình SVG đồng bộ với `IosInstallGuide` (`MoreVerticalGraphic`, `PlusSquareGraphic`, `InstallConfirmPillGraphic` ghi `"Cài đặt"` — `LD-7-AC2`).
- **`frontend/features/install-prompt/InstallAppScreen.tsx`, `frontend/features/install-prompt/InstallAppScreen.module.css`, `frontend/features/install-prompt/README.md`**:
  - Dựng bộ thẻ chọn theo mẫu tab chuẩn WAI-ARIA (`role="tablist"`, `role="tab"`, `role="tabpanel"`, `aria-selected`, `aria-controls`, roving `tabIndex`, phím `ArrowLeft`/`ArrowRight`/`Home`/`End` chuyển thẻ kèm dời tiêu điểm, đổi nội dung tại chỗ không tải lại trang — `LD-7-AC1`; trước đó đã đọc `frontend/components/ui/SegmentedControl.tsx` dùng `<fieldset>` + `<input type="radio">` cho bộ sắp xếp danh mục, không mang ngữ nghĩa `tablist`/`tabpanel` nên giữ nguyên `components/ui` và dựng tab chuẩn trong `InstallAppScreen`).
  - Thẻ `"iPhone (Safari)"`: `<IosInstallGuide />` + dòng hướng dẫn cho Chrome trên iPhone qua nút Chia sẻ (`LD-7-AC2`).
  - Thẻ `"Android (Chrome)"`: khi trình duyệt Android có sự kiện `beforeinstallprompt` (`branch === "android_native"`) thì hiện nút `"Cài đặt"` một chạm ở ngay đầu thẻ, phía dưới là `<AndroidInstallGuide />` kèm dòng nhắc nút `"Cài đặt"` trên thanh đầu trang Shop (`LD-6-AC2`, `LD-7-AC2`).
  - Mở trong Zalo/Facebook/Messenger (`branch === "in_app"`): hộp nhắc mở bằng Safari/Chrome + nút `"Chép link"` vẫn nằm trên cùng, 2 thẻ nằm ngay bên dưới (`LD-7-AC3`). Trạng thái `already_in_app` và `pwa_disabled` giữ nguyên như cũ, không hiện thanh tab (`LD-7-AC3`).
- **Số đo Playwright thực tế** (bản build tĩnh `NEXT_PUBLIC_PWA_MODE=staging`, cổng ngẫu nhiên `65089`, ảnh tạm lưu ngoài repo):
  - **iPhone 13 (`390 px`, `360 px`, `320 px`)**: mở sẵn `"iPhone (Safari)"` (`aria-selected="true"`), cả 2 nút tab cao `44 px` và chữ `1` dòng ở mọi cỡ (rộng `137 px`/thẻ ở `320 px`, `172 px`/thẻ ở `390 px`), bấm thẻ và nhấn `ArrowLeft`/`ArrowRight`/`Home`/`End` đổi nội dung tại chỗ không tải lại trang, `scrollWidth === clientWidth`, `0` lỗi console.
  - **Pixel 7 (`412 px`, `360 px`, `320 px`)**: mở sẵn `"Android (Chrome)"`, khi có `beforeinstallprompt` hiện nút `"Cài đặt"` một chạm ở đầu thẻ phía trên 3 bước Chrome SVG, `0` cuộn ngang, `0` lỗi console.
  - **Máy tính `1280 × 800`**: nhắc mở trên điện thoại, mở sẵn `"iPhone (Safari)"` (`229 × 44 px`/thẻ), bấm xem được `"Android (Chrome)"`, không hiện nút cài một chạm kể cả khi bắn sự kiện giả, `0` cuộn ngang, `0` lỗi console.
  - **Zalo Android & Facebook iOS (`360 px` & `320 px`)**: hộp nhắc mở bằng Safari/Chrome nằm phía trên 2 thẻ (`callout.bottom <= tabs.top`), Zalo Android mở sẵn `"Android (Chrome)"`, Facebook iOS mở sẵn `"iPhone (Safari)"`, `0` cuộn ngang, `0` lỗi console.
  - **Standalone (`already_in_app`) & `--mode off` (`pwa_disabled`)**: giữ nguyên màn cũ, `tablist` = `0`.

### Test
- **`frontend/scripts/test-install-prompt.mjs`**: nâng lên **258/258** ca đạt — thực thi trực tiếp chuỗi script inline trong `node:vm` và hàm thuần `shouldReserveInstallPrompt`, đối chiếu 1-1 với `shouldShow` trên toàn bộ 26 cấu hình User-Agent/điểm chạm, 19 đường dẫn cho phép & nơi cấm, chế độ standalone, cờ `installed`/`shop_app_launched_v1`, các mốc 7 ngày bấm `X`, JSON hỏng, `localStorage`/`matchMedia` ném lỗi bảo mật, `focusMainContent({ preventScroll: true })`, hợp đồng nhãn nút `"Cài đặt"` (`LD-6`), và `resolveDefaultInstallTab` trên toàn bộ tổ hợp nền tảng/User-Agent cùng hợp đồng tab WAI-ARIA + `AndroidInstallGuide` (`LD-7`).
- **`frontend/e2e/shop_install_app.py`, `frontend/e2e/shop_install_app_qa.py`**: cập nhật toàn bộ bộ chọn sang `name="Cài đặt"`, kiểm chứng 2 thẻ `"iPhone (Safari)"` và `"Android (Chrome)"` (mở sẵn theo máy, đổi thẻ tại chỗ, điều hướng phím mũi tên, nút `"Cài đặt"` một chạm ở đầu thẻ Android khi có sự kiện cài, dòng Chrome trên iPhone, Zalo/Facebook có hộp nhắc ở trên + 2 thẻ bên dưới, standalone giữ nguyên, `320 / 360 / 1280 px` không cuộn ngang), giữ nguyên kiểm chứng `LD-1` và `LD-2`:
  - `LD-1-AC1`: điện thoại 360 px giữ các gói `/_next/static/**/*.js` chậm 1,5 giây bằng `page.route` trên `/`, `/shop/`, `/about/`, đo vị trí đầu header trước và sau khi JS chạy lệch `<= 1 px`.
  - `LD-1-AC2`: máy tính 1280 px, điện thoại đã bấm `X` trong 7 ngày, `/shop/cart/`, `/shop/checkout/`, chế độ `standalone` giữ JS 1,5 giây đều không có khoảng trống phía trên header ở mọi thời điểm.
  - `LD-1-AC3`: chuyển trang phía client sang `/shop/cart/` và bấm `X` trên `/` gỡ ngay thuộc tính cùng chỗ chừa (`height = 0`, đầu header `= 0`).
  - `LD-2-AC1`: từ `/shop/` bấm `"Cài đặt"` sang `/install-app/` rồi bấm `"Quay lại"` về `/shop/`; từ `/blog/` sang `/shop/cart/` bấm `"Quay lại"` về `/blog/`.
  - `LD-2-AC2`: mở thẳng `/install-app/` ở tab mới hoặc từ link chia sẻ khác origin (`history.length >= 2`) rồi bấm `"Quay lại"` đều về `/` trong Shop.

## 2. Giả định & đối chiếu hợp đồng

- Không sửa bất kỳ file nào ngoài danh sách "File được sửa"; không thêm thư viện, không mã màu hex rời, không `transition: all`, không lưu thông tin cá nhân (bất biến 9).
- Trên `/shop/orders/`, đường dẫn thuộc `FORBIDDEN_PATHS` nên trước khi JS chạy không chừa chỗ (tránh khoảng trống ở màn tra cứu và đơn chờ thanh toán — IT-1-AC6, LD-1-AC2); khi API xác nhận đơn đã thanh toán xong thì `OrderScreen` truyền `context="order_paid"` để hiện thanh như cũ.

## 3. API ngoài và module dùng tới (`file:line`)

- Next.js `15.5.29`:
  - `usePathname`: `frontend/node_modules/next/dist/client/components/navigation.d.ts:42`
  - `useRouter`: `frontend/node_modules/next/dist/client/components/navigation.d.ts:62`
  - `AppRouterInstance.back`: `frontend/node_modules/next/dist/shared/lib/app-router-context.shared-runtime.d.ts:100`
  - `AppRouterInstance.push`: `frontend/node_modules/next/dist/shared/lib/app-router-context.shared-runtime.d.ts:113`
- React `18.3.1`:
  - `useLayoutEffect`: `frontend/node_modules/@types/react/index.d.ts:2035`
  - `useEffect`: `frontend/node_modules/@types/react/index.d.ts:2045`
  - `dangerouslySetInnerHTML`: `frontend/node_modules/@types/react/index.d.ts:2399`
  - `suppressHydrationWarning`: `frontend/node_modules/@types/react/index.d.ts:2909`
- Node.js / TypeScript (trong script test thuần):
  - `vm.runInNewContext`: `frontend/node_modules/@types/node/vm.d.ts:523`
  - `ts.transpileModule`: `frontend/node_modules/typescript/lib/typescript.d.ts:11397`
- Nội bộ Shop (`frontend/`):
  - `PWA_ENABLED`: `frontend/features/pwa/config.ts:10`
  - `isStandalone`, `hasLaunchedAsApp`: `frontend/features/pwa/displayMode.ts:4`, `:32`
  - `detectPlatform`: `frontend/features/install-prompt/browserDetect.ts:24`
  - `INSTALL_PROMPT_STORAGE_KEY`, `parsePromptState`: `frontend/features/install-prompt/installStorage.ts:5`, `:48`
  - `DISMISS_MS`, `FORBIDDEN_PATHS`, `shouldShow`: `frontend/features/install-prompt/promptRules.ts:8`, `:14`, `:71`

## 4. Kết quả cổng kiểm chứng

### Lệnh 1: `cd frontend && npm ci && npx tsc --noEmit && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build`
```text
Route (app)                                 Size  First Load JS
┌ ○ /                                    7.36 kB         141 kB
├ ○ /_not-found                            575 B         104 kB
├ ○ /about                               4.29 kB         138 kB
├ ○ /blog                                 9.3 kB         146 kB
├ ○ /install-app                         5.58 kB         135 kB
├ ○ /pages                               5.38 kB         138 kB
├ ○ /shop                                10.1 kB         143 kB
├ ○ /shop/cart                           10.5 kB         148 kB
├ ○ /shop/checkout                       22.1 kB         156 kB
├ ○ /shop/item                           6.12 kB         140 kB
└ ○ /shop/orders                         15.8 kB         149 kB
+ First Load JS shared by all             103 kB
  ├ chunks/255-0e5ac6cd71b0e266.js       46.7 kB
  ├ chunks/4bd1b696-c023c6e3521b1417.js  54.2 kB
  └ other shared chunks (total)          2.06 kB


○  (Static)  prerendered as static content
```

### Lệnh 2: `cd frontend && node scripts/check-pwa-build.mjs --mode off`
```text
check-pwa-build (--mode off): XANH — bản build đạt hợp đồng PWA.
```

### Lệnh 3: `cd frontend && node scripts/test-install-prompt.mjs`
```text
test-install-prompt: 258/258 đạt
```

### Lệnh 4: `python3 scripts/check_naming.py`
```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
```

## 5. Việc còn lại

- QA chạy bộ e2e `python3 frontend/e2e/run_shop_e2e.py --suite install_app --suite general_rules --suite full_flow` trên cổng cố định 8000/3000/3100.
- Câu hỏi 🔴: Không có.
