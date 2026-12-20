# Ghi chú triển khai FE — Thanh cài app trên cùng và màn `/install-app/` (IT-1, IT-2)

```mermaid
flowchart TD
  A["Khách mở Shop trên điện thoại"] --> B{"Đang trong app, ở giỏ hoặc thanh toán, cờ tắt, hoặc bấm X chưa quá 7 ngày?"}
  B -- "có" --> Z["Ẩn thanh cài"]
  B -- "không" --> T["Hiện thanh mỏng trên cùng, phía trên đầu trang Shop"]
  T -- "bấm X" --> X["Ẩn ngay trong 7 ngày, đưa tiêu điểm về nội dung chính"]
  T -- "bấm Cài" --> C{"Trình duyệt Android có sự kiện cài?"}
  C -- "có" --> P["Gọi hộp cài của máy"]
  P -- "đồng ý" --> OK["Ghi cờ đã cài, ẩn thanh"]
  P -- "huỷ" --> KEEP["Giữ thanh; bấm lại không còn sự kiện thì mở màn hướng dẫn"]
  C -- "không" --> G["Mở màn /install-app/"]
  G --> M["Hiện hướng dẫn theo đúng trình duyệt đang dùng"]
```

> Vai: `fe-dev` (Gemini 4 Carbon) · Ngày: 2026-12-20 · Story: **IT-1, IT-2** (`02-stories.md`, Duy duyệt 20/12).

## 1. Những gì đã thực hiện

### IT-1 — Thanh mỏng gợi ý cài app trên cùng
- **`frontend/components/ShopFrame.tsx`, `frontend/components/ShopFrame.module.css`**:
  - Đưa `<InstallPrompt context={installPrompt} />` lên trên `<ShopHeader />` (ngay sau liên kết `"Bỏ qua tới nội dung chính"`), nằm trong luồng tài liệu bình thường nên không che logo, nút giỏ hàng hay ô tìm kiếm ở mọi biến thể header (`home`, `sticky`, `sub`).
  - Xoá hoàn toàn thuộc tính `data-install-prompt` và toàn bộ CSS cộng đệm đáy, dời `ZaloFloatingButton` và `Toast` của dải đáy cũ (IT-1-AC8).
- **`frontend/features/install-prompt/promptRules.ts`**:
  - Đổi `DISMISS_DAYS = 7` (ẩn 7 ngày thay 30 ngày; dữ liệu cũ đã lưu trong `shop_install_prompt_v1` tự tính lại theo mốc 7 ngày — IT-1-AC2, IT-1-AC8).
  - Bỏ điều kiện `visits < 2` và danh sách đóng `ALLOWED_PATHS`; thay bằng danh sách nơi cấm `FORBIDDEN_PATHS = ["/shop/cart/", "/shop/checkout/", "/shop/orders/", "/install-app/"]` ở ngữ cảnh mặc định (trang đơn đã trả xong vẫn hiện qua `context = "order_paid"`). Nhờ đó thanh hiện ngay từ lần mở đầu tiên ở `/`, `/shop/`, trang chi tiết món `/shop/item/`, `/blog/`, `/about/`, `/pages/` (IT-1-AC1, IT-1-AC6).
  - Mọi trình duyệt điện thoại (`android` có hoặc chưa có sự kiện cài, `ios_safari`, `ios_other`, `in_app`) đều hiện thanh; máy tính (`desktop`) và chuỗi lạ (`unknown`), chế độ `standalone`, máy đã cài hoặc cờ `PWA_ENABLED = false` không hiện (IT-1-AC1, IT-1-AC5, IT-1-AC7).
- **`frontend/features/install-prompt/InstallPrompt.tsx`, `frontend/features/install-prompt/InstallPrompt.module.css`**:
  - Thanh mỏng một dải trên nền `--surface-tint`, viền dưới `--accent-border`: biểu tượng Cá Về (`/brand/icon-192.png`, dự phòng chữ `"Cá Về"`), câu `"Cài app Cá Về để lần sau đặt nhanh"`, nút `"Cài"` (vùng bấm `≥ 44×44 px`) và nút đóng `X` (`IconButton` `44×44 px`, `aria-label="Đóng gợi ý cài app"`), vùng `<aside role="region" aria-label="Gợi ý cài app">` (IT-1-AC1, IT-1-AC10).
  - Bấm `"Cài"` khi có `beforeinstallprompt` trên Android: gọi hộp cài của máy; đồng ý (`accepted`) thì ghi `installed = true` và ẩn vĩnh viễn trên trình duyệt đó (IT-1-AC3); huỷ (`dismissed`) thì giữ nguyên thanh không ghi `dismissed_at`, lần bấm kế tiếp khi sự kiện đã dùng hết sẽ điều hướng sang `/install-app/` (IT-1-AC4).
  - Bấm `"Cài"` khi không có sự kiện cài: điều hướng tới `/install-app/` bằng `router.push` (không dùng `<Link>` tự prefetch để giữ 0 yêu cầu mạng phát sinh từ thanh — IT-1-AC5, IT-1-AC9).
  - Bấm `X`: ghi `dismissed_at`, ẩn ngay và chuyển tiêu điểm về `#main-content` (IT-1-AC2, IT-1-AC10).

### IT-2 — Màn hướng dẫn cài `/install-app/`
- **`frontend/app/install-app/page.tsx`** (mới):
  - Route tĩnh Server Component xuất `metadata` có tiêu đề trang `"Cài app Cá Về"` (`<title>Cài app Cá Về</title>`, IT-2-AC8), bọc client component `InstallAppScreen`.
- **`frontend/features/install-prompt/IosInstallGuide.tsx`, `frontend/features/install-prompt/IosInstallGuide.module.css`**:
  - Chuyển từ `BottomSheet` cũ sang khối danh sách 3 bước dùng chung trên trang, xuất các minh hoạ SVG nội bộ (`IosShareGraphic`, `PlusSquareGraphic`, `AddPillGraphic`, `MoreVerticalGraphic`, `MoreHorizontalGraphic`) và `AndroidMenuSteps`.
- **`frontend/features/install-prompt/browserDetect.ts` & `InstallAppScreen.tsx` (+ `.module.css`)**:
  - Bổ sung nhận diện Samsung Internet (kể cả khi bật chế độ trang máy tính), Firefox Android, Edge Android và hệ điều hành chủ của trình duyệt nhúng (`detectAndroidBrowser`, `detectInAppHostOs`).
  - Triển khai hàm thuần `resolveInstallGuideBranch` và giao diện đầy đủ các nhánh:
    1. Cờ `PWA_ENABLED` tắt (`pwa_disabled`): hiện `"Sắp có app Cá Về"` và nút `"Về trang chủ"`, không có nút cài (IT-2-AC9).
    2. Đang chạy trong app đã cài (`already_in_app`): hiện `"Bạn đang dùng app Cá Về rồi"` và nút `"Về trang chủ"` (IT-1-AC7).
    3. Safari iPhone/iPad (`ios_safari`): hướng dẫn 3 bước có hình SVG (`Chia sẻ` → `"Thêm vào MH chính"` → `"Thêm"`) và nút `"Về trang chủ"` (IT-2-AC1).
    4. Trình duyệt khác Safari trên iPhone (`ios_other`): dòng `"Mở bằng Safari để thêm Cá Về vào màn hình chính"`, nút `"Chép link"` (chép địa chỉ gốc Shop kèm phản hồi `role="status"` + Toast), và hướng dẫn 3 bước Safari ngay bên dưới (IT-2-AC2).
    5. Zalo, Facebook, Messenger, Instagram (`in_app`, gồm cả khi khách mở thẳng link `<shop>/install-app/` chưa từng vào Shop): hướng dẫn bấm `•••` / `⋮` → `"Mở bằng trình duyệt"`, nút `"Chép link"`, tách hai mục riêng `"Trên iPhone / iPad"` và `"Trên Android"` (mục Android bước 2 ghi rõ bấm `"Cài app Cá Về"` trên màn `/install-app/` hoặc mở menu `⋮` → `"Cài đặt ứng dụng"` / bấm nút `"Cài"` trên thanh đầu trang chủ Shop nếu vào từ trang chủ, theo góp ý QA L2) (IT-2-AC3, IT-2-AC7).
    6. Android không có sự kiện cài (`android_manual` — Firefox, trình duyệt lạ): hướng dẫn 3 bước `menu ⋮` → `"Cài đặt ứng dụng"` hoặc `"Thêm vào màn hình chính"` → `"Thêm"` (IT-2-AC4).
    7. Chrome/Edge/Samsung Android có sự kiện cài (`android_native`): nút lớn `"Cài app Cá Về"` gọi hộp cài của máy, bên dưới vẫn có hướng dẫn `menu ⋮` phòng hờ (IT-2-AC5).
    8. Máy tính (`desktop`): câu ngắn `"Mở trang này trên điện thoại để cài app Cá Về."` và nút `"Về trang chủ"` (IT-2-AC6).

### Test & Tài liệu
- **`frontend/scripts/test-install-prompt.mjs`**: nâng lên **96/96** ca kiểm thử hàm thuần (nhận diện UA gồm Firefox/Samsung/Edge, lần mở 1, ẩn 7 ngày + tương thích dữ liệu cũ 30 ngày, nơi cấm, toàn bộ nhánh `resolveInstallGuideBranch`, storage).
- **`frontend/e2e/shop_install_app.py`, `frontend/e2e/shop_install_app_qa.py`**: cập nhật nhóm kiểm thử gợi ý cài sang luật IT-1 & IT-2 mới, giữ nguyên các nhóm kiểm thử S1/S2/S3/S7 và quét PII.
- **`frontend/features/install-prompt/README.md`**: cập nhật sơ đồ Mermaid và mô tả module.

## 2. Giả định & đối chiếu hợp đồng

- Không có lệch thiết kế hay hợp đồng. Không sửa bất kỳ file nào ngoài danh sách được giao; không thêm thư viện, không mã màu hex rời, không `transition: all`, không lưu dữ liệu cá nhân.
- Nút `"Chép link"` ở IT-2-AC2 và IT-2-AC3 chép địa chỉ trang chủ Shop (`${window.location.origin}/`) theo đúng ghi chú `(chép địa chỉ Shop)` trong `02-stories.md` (có nhánh dự phòng `document.execCommand("copy")` khi WebView nhúng chặn Clipboard API).

## 3. API ngoài và module dùng tới (`file:line`)

- Next.js 15.5.29:
  - `usePathname`: `frontend/node_modules/next/dist/client/components/navigation.d.ts:42`
  - `useRouter`: `frontend/node_modules/next/dist/client/components/navigation.d.ts:62`
  - `AppRouterInstance.push`: `frontend/node_modules/next/dist/shared/lib/app-router-context.shared-runtime.d.ts:113`
  - `Metadata`: `frontend/node_modules/next/dist/lib/metadata/types/metadata-interface.d.ts:55`
- React 18:
  - `useState`: `frontend/node_modules/@types/react/index.d.ts:1883`
  - `useEffect`: `frontend/node_modules/@types/react/index.d.ts:2045`
  - `useCallback`: `frontend/node_modules/@types/react/index.d.ts:2069`
- Nội bộ Shop (`frontend/`):
  - `PWA_ENABLED`: `frontend/features/pwa/config.ts:10`
  - `isStandalone`, `isIOS`, `hasLaunchedAsApp`: `frontend/features/pwa/displayMode.ts:4`, `:14`, `:32`
  - `Button`: `frontend/components/ui/Button.tsx:44`
  - `IconButton`: `frontend/components/ui/IconButton.tsx:40`
  - `Icon`: `frontend/components/ui/Icon.tsx:130`
  - `Banner`: `frontend/components/ui/Banner.tsx:26`
  - `Skeleton`: `frontend/components/ui/Skeleton.tsx:13`
  - `useToast`: `frontend/components/ui/Toast.tsx:119`
  - `DEFAULT_OPEN_GRAPH_IMAGES`: `frontend/lib/siteUrl.ts:23`

## 4. Ảnh chụp giao diện 360 px và 1280 px (lưu cục bộ, không commit)

Thư mục: `doc/features/2026-12-20-shop-install-topbar/shots/` (đã nằm trong `.gitignore`):

- Thanh trên cùng & trang Shop:
  - `doc/features/2026-12-20-shop-install-topbar/shots/it1-topbar-home-360.png` (Trang chủ `/` điện thoại 360 px, lần mở đầu)
  - `doc/features/2026-12-20-shop-install-topbar/shots/it1-topbar-shop-360.png` (Danh mục `/shop/` điện thoại 360 px)
  - `doc/features/2026-12-20-shop-install-topbar/shots/it1-topbar-item-360.png` (Trang chi tiết món `/shop/item/` điện thoại 360 px)
  - `doc/features/2026-12-20-shop-install-topbar/shots/it1-home-desktop-1280.png` (Trang chủ `/` máy tính 1280 px — không hiện thanh)
- Từng nhánh màn `/install-app/` (360 px & 1280 px):
  - Safari iPhone (IT-2-AC1): `it2-ios-safari-360.png`, `it2-ios-safari-1280.png`
  - Chrome iPhone ngoài Safari (IT-2-AC2): `it2-ios-chrome-360.png`, `it2-ios-chrome-1280.png`
  - Zalo in-app (IT-2-AC3, IT-2-AC7): `it2-zalo-360.png`, `it2-zalo-1280.png`
  - Chrome Android có sự kiện cài (IT-2-AC5): `it2-chrome-android-event-360.png`, `it2-chrome-android-event-1280.png`
  - Chrome Android chưa có sự kiện cài (IT-1-AC5, IT-2-AC4): `it2-chrome-android-no-event-360.png`, `it2-chrome-android-no-event-1280.png`
  - Firefox Android (IT-2-AC4): `it2-firefox-android-360.png`, `it2-firefox-android-1280.png`
  - Máy tính (IT-2-AC6): `it2-desktop-1280.png`
  - Đang mở trong app đã cài `standalone` (IT-1-AC7): `it2-standalone-360.png`, `it2-standalone-1280.png`
  - Bản build tắt cờ `PWA_MODE=off` (IT-2-AC9): `it2-pwa-off-360.png`, `it2-pwa-off-1280.png`

## 5. Kết quả cổng kiểm chứng

### Lệnh 1: `cd frontend && npm ci && npx tsc --noEmit && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build`
```text
Route (app)                                 Size  First Load JS
┌ ○ /                                    7.36 kB         140 kB
├ ○ /_not-found                            574 B         104 kB
├ ○ /about                               4.29 kB         137 kB
├ ○ /blog                                6.08 kB         147 kB
├ ○ /install-app                         5.26 kB         134 kB
├ ○ /pages                               5.39 kB         138 kB
├ ○ /shop                                7.08 kB         144 kB
├ ○ /shop/cart                           10.9 kB         148 kB
├ ○ /shop/checkout                       17.5 kB         153 kB
├ ○ /shop/item                           6.12 kB         139 kB
└ ○ /shop/orders                         13.6 kB         149 kB
+ First Load JS shared by all             103 kB
  ├ chunks/255-0e5ac6cd71b0e266.js       46.7 kB
  ├ chunks/4bd1b696-c023c6e3521b1417.js  54.2 kB
  └ other shared chunks (total)          2.04 kB


○  (Static)  prerendered as static content
```

### Lệnh 2: `python3 scripts/check_naming.py && python3 scripts/sync_ai_workspace.py --check`
```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
sync_ai_workspace: OK - 0 file, 21 liên kết khớp .claude/.
```

### Lệnh 3: `cd frontend && node scripts/test-install-prompt.mjs`
```text
test-install-prompt: 96/96 đạt
```

### Kiểm tra bổ sung (`check-pwa-build.mjs` & `check-no-mock.mjs`)
```text
check-pwa-build (--mode staging): XANH — bản build đạt hợp đồng PWA.
check-pwa-build (--mode off): XANH — bản build đạt hợp đồng PWA.
check-no-mock: 4 file mock, 23 chuỗi seed, 73 file build (out/)
check-no-mock: XANH — không thấy seed mock nào trong bản build.
```

## 6. Việc còn lại

- QA chạy bộ e2e đầy đủ (`python3 frontend/e2e/run_shop_e2e.py --suite install_app --suite general_rules`) trên cổng 8000/3000/3100.
- Câu hỏi 🔴: Không có.
