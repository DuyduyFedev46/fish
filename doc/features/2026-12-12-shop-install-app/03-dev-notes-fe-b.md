# Ghi chú thực hiện FE-B — Gợi ý cài app, hướng dẫn iPhone, nhắc trong Zalo (S4, S5, S6)

```mermaid
flowchart TD
  A["Khách mở trang trên điện thoại"] --> B{"Cờ cài app đang bật, chưa cài, ngoài 30 ngày ẩn?"}
  B -- "không" --> Z["Ẩn gợi ý, mua hàng bình thường"]
  B -- "có" --> C{"Từ lần mở thứ 2 ở trang cho phép, hoặc đơn đã trả tiền?"}
  C -- "chưa" --> Z
  C -- "đủ điều kiện" --> D{"Loại trình duyệt khách đang dùng?"}
  D -- "Zalo, Facebook, Messenger" --> E["Hiện dòng nhắc mở bằng trình duyệt và nút Để sau"]
  D -- "Chrome trên Android có sự kiện cài" --> F["Hiện thanh dưới: Để sau và Cài"]
  D -- "Safari trên iPhone hoặc iPad" --> G["Hiện thanh dưới: Để sau và Xem cách"]
  D -- "Trình duyệt khác trên iPhone" --> H["Hiện dòng nhắc mở bằng Safari và nút Để sau"]
  D -- "Máy tính hoặc trình duyệt lạ" --> Z
  G -- "Bấm Xem cách" --> I["Tấm trượt 3 bước thêm vào màn hình chính"]
  I -- "Bấm Đã thêm hoặc Để sau" --> K["Ẩn gợi ý trong 30 ngày"]
  F -- "Bấm Để sau hoặc huỷ hộp cài" --> K
  F -- "Đồng ý cài" --> L["Ghi nhận đã cài, không hiện lại"]
```

## 1. Phạm vi đã thực hiện (Stories S4, S5, S6)

- **Module mới `frontend/features/install-prompt/`:**
  - `browserDetect.ts`: hàm thuần `detectPlatform(ua, maxTouchPoints)` nhận diện theo thứ tự ưu tiên: trình duyệt nhúng `in_app` (`Zalo`, `FBAN`, `FBAV`, `FB_IAB`, `FBIOS`, `Messenger`, `Instagram` — xét trước cả Android lẫn iOS), `ios_safari` (gồm iPadOS 13+ báo `Macintosh` kèm `maxTouchPoints > 1`), `ios_other` (Chrome/Firefox/Edge/Opera/Google/Yandex/Cốc Cốc/DuckDuckGo trên iOS), `android`, `desktop`, `unknown`.
  - `promptRules.ts`: hàm thuần `shouldShow(input)` với `DISMISS_DAYS = 30`, danh sách đường dẫn cho phép `ALLOWED_PATHS = ["/", "/shop/", "/blog/", "/about/"]` (chuẩn hoá `/` cuối), ngữ cảnh `"default" | "order_paid" | "off"`, và tự nhường chỗ khi `/shop/` đang hiện `CartBar` (`hasBottomOverlay`).
  - `installStorage.ts`: lưu/đọc cờ kỹ thuật tiếng Anh `shop_install_prompt_v1` (`localStorage`: `visits`, `dismissed_at`, `installed`) và `shop_install_visit_v1` (`sessionStorage`: mỗi phiên chỉ cộng `visits` tối đa 1 lần); có dự phòng RAM khi trình duyệt chặn storage, tuyệt đối không chứa tên, SĐT, địa chỉ, mã đơn (bất biến 9).
  - `installEvent.ts`: gắn `beforeinstallprompt` và `appinstalled` ở cấp module khi `PWA_ENABLED` bật (ngay lúc gói JS của `ShopFrame` nạp), không dùng `instanceof BeforeInstallPromptEvent`; hỗ trợ gọi `prompt()` và đọc `userChoice`.
  - `InstallPrompt.tsx` + `InstallPrompt.module.css`: thanh gợi ý dưới đáy (`<aside role="region" aria-label="Gợi ý thêm Cá Về vào màn hình chính">`), dùng biểu tượng `/brand/icon-192.png` (tự rơi về chữ `"Cá Về"` nền `--brand-deep` khi chưa có ảnh), câu chữ khớp nguyên văn `C-03…C-07` trong `02a-ux-flow.md`, không hộp giữa màn, không cướp tiêu điểm, đo chiều cao thực tế qua `ResizeObserver` (`--install-prompt-h`).
  - `IosInstallGuide.tsx` + `IosInstallGuide.module.css`: tấm trượt đáy hướng dẫn 3 bước trên Safari iPhone/iPad tái dùng `BottomSheet` (`components/ui/Sheet.tsx`), 3 hình minh hoạ vẽ bằng SVG nội bộ (nút Chia sẻ iOS, dấu cộng `"Thêm vào MH chính"`, viên nhãn `"Thêm"`), câu chữ khớp `C-08…C-12`, bổ sung nút đóng `IconButton` `44×44 px` trên màn `< 768 px` ngay trong component (không sửa `components/ui/**`).
  - `README.md`: sơ đồ Mermaid và mô tả module.
- **Khung trang `frontend/components/ShopFrame.tsx` + `ShopFrame.module.css`:**
  - Thêm prop `installPrompt?: "default" | "order_paid" | "off"` (mặc định `"default"`), đặt `<InstallPrompt />` ngay trước `BottomNav`.
  - Khi thanh gợi ý hiển thị (`data-install-prompt="1"`), tự cộng thêm đệm đáy `--install-prompt-h` cho khung trang và dời `ZaloFloatingButton` + `Toast` lên cao hơn thanh gợi ý ở cả màn điện thoại `< 768 px` lẫn màn máy tính bảng `≥ 768 px`.
- **Kiểm thử đơn vị `frontend/scripts/test-install-prompt.mjs`:**
  - 73 ca kiểm thử thuần (bảng 21 chuỗi User-Agent, luật lần mở 1/2, trang `order_paid`, mốc 29/30/31 ngày, danh sách trang cho phép và trang cấm, cờ `PWA_ENABLED`, `standalone`, `installed`, `hasBottomOverlay`, lưu trữ storage và chịu lỗi JSON hỏng/khoá storage).

## 2. Lệch thiết kế so với `02b-tech-design.md`

- **Không có lệch thiết kế.** Toàn bộ tên tệp, chữ ký prop `ShopFrame.installPrompt`, tên khoá `localStorage`/`sessionStorage`, hằng `DISMISS_DAYS = 30`, `ALLOWED_PATHS`, luồng sự kiện `beforeinstallprompt`, đường dẫn biểu tượng `/brand/icon-192.png` (theo mục "Điều phối chốt 12/12") và câu chữ `C-03…C-12` bám đúng hợp đồng `02b` và `02a`.

## 3. API trong repo và chuẩn trình duyệt đã đối chiếu (`file:line`)

- Hợp đồng FE-A (`02b-tech-design.md`):
  - `PWA_ENABLED`: `doc/features/2026-12-12-shop-install-app/02b-tech-design.md:75-89` (`@/features/pwa/config`).
  - `isStandalone`, `isIOS`, `hasLaunchedAsApp`: `doc/features/2026-12-12-shop-install-app/02b-tech-design.md:375-414` (`@/features/pwa/displayMode`).
- Component & context có sẵn trong `frontend/`:
  - `ShopFrame`, `ShopFrameProps`: `frontend/components/ShopFrame.tsx:20-65,103-110,144-191`.
  - `useCart` (`lineCount`): `frontend/components/CartContext.tsx:30-46,170-176`.
  - `Button`, `ButtonProps`: `frontend/components/ui/Button.tsx:17-31,44-118`.
  - `IconButton`, `IconButtonProps`: `frontend/components/ui/IconButton.tsx:18-31,40-75` (`icon="close"`, `variant="close"` từ `frontend/components/ui/Icon.tsx:14,67`).
  - `BottomSheet`, `BottomSheetProps`: `frontend/components/ui/Sheet.tsx:11-39` và `frontend/components/ui/Sheet.module.css:36-60,103-132` (ẩn `.closeBtn` dưới `768 px`, hộp `.box` có `position: relative`).
  - `useModalDialog` (lọc phần tử nhận `Tab` theo `getClientRects().length > 0`, khoá cuộn và trả tiêu điểm): `frontend/components/ui/useModalDialog.ts:47-154`.
  - `ZaloFloatingButton` (`data-testid="floating-zalo"`): `frontend/components/ZaloFloatingButton.tsx:99-108` và `frontend/components/ZaloFloatingButton.module.css:1-68`.
  - `ToastProvider` (`div[role="status"][aria-live="polite"]`): `frontend/components/ui/Toast.tsx:91-116` và `frontend/components/ui/Toast.module.css:1-26,89-102`.
  - Token CSS: `frontend/app/globals.css:6-133` và `DESIGN.md:4-134,399-420`.
- Next.js 15.5.29 (`frontend/node_modules/next/`):
  - `usePathname`: `frontend/node_modules/next/navigation.d.ts:1`, `frontend/node_modules/next/dist/client/components/navigation.d.ts:42`.
- Chuẩn Web API trình duyệt: `window.addEventListener("beforeinstallprompt" | "appinstalled")`, `window.matchMedia("(display-mode: standalone)")`, `ResizeObserver`, `window.localStorage`, `window.sessionStorage`.

## 4. Ảnh kiểm chứng giao diện (360 px & 1280 px — cổng 3300, dữ liệu giả, không commit)

Lưu tại `frontend/e2e/shots/install-app-b/`:
- `01-android-360.png` — Chrome Android `360×800`, lần mở thứ 2: dải gợi ý có biểu tượng `/brand/icon-192.png`, câu `C-03`, nút `"Để sau"` + `"Cài"`, nút Zalo nổi tự dời lên trên dải gợi ý, không cuộn ngang.
- `02-iphone-safari-bar-360.png` — Safari iPhone `360×800`, lần mở thứ 2: dải gợi ý có nút `"Để sau"` + `"Xem cách"`.
- `03-iphone-safari-guide-360.png` — Safari iPhone `360×800`: `BottomSheet` hướng dẫn 3 bước bằng SVG nội bộ, có nút đóng `×` `44×44` góc trên phải, nút `"Đã thêm"` và `"Để sau"`, vừa gọn màn hình.
- `04-iphone-other-360.png` — Chrome trên iPhone `360×800`: dòng nhắc `"Mở bằng Safari để thêm Cá Về vào màn hình chính"` + nút `"Để sau"`.
- `05-zalo-360.png` — Trình duyệt nhúng Zalo `360×800`: 2 dòng nhắc mở bằng trình duyệt (`C-07`) + nút `"Để sau"`, không hiện nút `"Cài"`.
- `06-desktop-1280.png` — Chrome máy tính `1280×800`, lần mở thứ 2: không hiện thanh gợi ý cài, bố cục trang chủ giữ nguyên.
- `07-ipad-guide-1280.png` — Safari iPad `1280×800` (`maxTouchPoints = 5`): thanh gợi ý 1 hàng ngang dưới đáy (nút Zalo tự dời lên trên) và hộp thoại hướng dẫn 3 bước rộng `480 px` giữa màn hình (1 nút đóng `×`).

## 5. Kết quả cổng kiểm chứng & Việc còn lại cho lô gộp

- `cd frontend && npm ci && npx tsc --noEmit && node scripts/test-install-prompt.mjs`: **XANH** (`73/73 đạt`, `0 vulnerabilities`).
- `NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build`: **XANH** (`Generating static pages (12/12)`, `check-no-mock` xanh).
- `python3 scripts/check_naming.py`: **XANH** (0 vi phạm mới).
- Grep mã màu hex rời trong `frontend/features/install-prompt/**` và `ShopFrame.*`: **0 kết quả** (100% dùng token `var(--…)`).
- **Việc còn lại khi gộp lô:**
  1. Gộp theo thứ tự `FE-A → FE-B → FE-C` (bản tạm `features/pwa/{config,displayMode}.ts` và `public/brand/` chỉ dùng lúc kiểm cục bộ, không commit trong nhánh FE-B).
  2. `FE-C` truyền `installPrompt="order_paid" | "off"` từ `OrderScreen.tsx` vào `ShopFrame` và chạy bộ e2e `install_app`.
  3. QA kiểm chứng thêm trên điện thoại thật (iPhone Safari, Android Chrome, mở link thật trong Zalo).
