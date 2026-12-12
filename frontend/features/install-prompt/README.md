# features/install-prompt

```mermaid
flowchart TD
  A["Khách mở trang Shop"] --> B{"Bật cờ cài app, chưa cài, ngoài 30 ngày ẩn?"}
  B -- "không" --> Z["Không hiện gợi ý"]
  B -- "có" --> C{"Đủ điều kiện trang và số lần mở?"}
  C -- "chưa đủ" --> Z
  C -- "đủ (từ lần mở thứ 2 hoặc đơn đã trả xong)" --> D{"Đang mở ở trình duyệt nào?"}
  D -- "Zalo, Facebook, Messenger" --> E["Hiện dòng nhắc mở bằng trình duyệt"]
  D -- "Chrome Android có sự kiện cài" --> F["Hiện thanh dưới: Để sau và Cài"]
  D -- "Safari trên iPhone hoặc iPad" --> G["Hiện thanh dưới: Để sau và Xem cách"]
  D -- "Trình duyệt khác trên iPhone" --> H["Hiện dòng nhắc mở bằng Safari"]
  D -- "Máy tính hoặc trình duyệt lạ" --> Z
  G -- "Bấm Xem cách" --> I["Tấm trượt 3 bước thêm vào màn hình chính"]
```

Gợi ý khách thêm Shop Cá Về vào màn hình chính điện thoại (`shop-install-app` S4, S5, S6 — `BR-BH-32`, `BR-BH-34`,
`doc/features/2026-12-12-shop-install-app/02a-ux-flow.md` và `02b-tech-design.md` §5).

## Nội dung

- `browserDetect.ts` — `detectPlatform(ua, maxTouchPoints)`: phân loại `in_app` (Zalo/Facebook/Messenger/Instagram, ưu tiên xét trước), `ios_safari`, `ios_other`, `android`, `desktop`, `unknown`.
- `promptRules.ts` — `shouldShow(input)`: luật hiển thị theo cờ môi trường `PWA_ENABLED`, chế độ `standalone`, trạng thái đã cài, thời gian ẩn `DISMISS_DAYS = 30`, ngữ cảnh trang (`"default" | "order_paid" | "off"`), và danh sách trang cho phép `ALLOWED_PATHS = ["/", "/shop/", "/blog/", "/about/"]`.
- `installStorage.ts` — đọc/ghi cờ kỹ thuật `shop_install_prompt_v1` (`localStorage`: `visits`, `dismissed_at`, `installed`) và `shop_install_visit_v1` (`sessionStorage`: đếm mỗi phiên 1 lần).
- `installEvent.ts` — bắt `beforeinstallprompt` và `appinstalled` ở cấp module ngay khi gói JS của `ShopFrame` nạp; gọi `prompt()` khi khách bấm `"Cài"`.
- `InstallPrompt.tsx` (+ `.module.css`) — thanh gợi ý dưới đáy (trên `BottomNav`), không hộp giữa màn, không cướp tiêu điểm, tự báo chiều cao để khung trang cộng đệm đáy và dời `ZaloFloatingButton` / `Toast`.
- `IosInstallGuide.tsx` (+ `.module.css`) — hướng dẫn 3 bước trên Safari iPhone/iPad tái dùng `BottomSheet`, minh hoạ bằng SVG nội bộ, có nút đóng `44×44` ở cả màn `< 768 px`, nút `"Đã thêm"` và `"Để sau"`.

## Quy tắc

- Tuyệt đối không lưu tên, SĐT, địa chỉ, mã đơn vào `localStorage`/`sessionStorage` (bất biến 9).
- Không gửi bất kỳ yêu cầu mạng nào khi hiện hoặc tắt dải gợi ý; không dùng thư viện hay ảnh bên thứ ba.
