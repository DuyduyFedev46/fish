# features/install-prompt

```mermaid
flowchart TD
  A["Khách mở Shop trên điện thoại"] --> B{"Cờ cài bật, chưa cài, ngoài 7 ngày ẩn và không ở trang cấm?"}
  B -- "không" --> Z["Không hiện thanh"]
  B -- "có" --> T["Thanh mỏng trên cùng: Cài app Cá Về, nút Cài đặt và nút X"]
  T -- "bấm X" --> X["Ẩn ngay trong 7 ngày, đưa tiêu điểm về nội dung chính"]
  T -- "bấm Cài đặt" --> C{"Trình duyệt Android có sự kiện cài?"}
  C -- "có" --> P["Mở hộp cài của máy"]
  P -- "đồng ý" --> OK["Ghi cờ đã cài, ẩn thanh"]
  P -- "huỷ" --> KEEP["Giữ thanh; bấm lại không còn sự kiện thì mở màn hướng dẫn"]
  C -- "không (Safari, Chrome iPhone, Zalo, Firefox...)" --> G["Điều hướng tới màn /install-app/"]
  G --> M["Hiện 2 thẻ hướng dẫn iPhone (Safari) và Android (Chrome), mở sẵn thẻ đúng máy (Zalo/Facebook kèm lời nhắc ở trên)"]
```

Thanh mỏng gợi ý cài app Cá Về trên cùng trang Shop và màn hướng dẫn cài `/install-app/`
(`doc/features/2026-12-20-shop-install-topbar/02-stories.md` — IT-1, IT-2; `doc/features/2026-12-20-low-debt-cleanup/02-stories.md` — LD-1, LD-6, LD-7; quyết định `doc/decisions.md` mục 2026-12-20).

## Nội dung

- `browserDetect.ts` — `detectPlatform(ua, maxTouchPoints)` phân loại `in_app` (Zalo/Facebook/Messenger/Instagram, ưu tiên xét trước), `ios_safari`, `ios_other`, `android`, `desktop`, `unknown`; kèm `detectAndroidBrowser` (Samsung/Firefox/Chromium) và `detectInAppHostOs` (iOS/Android).
- `promptRules.ts` — `shouldShow(input)` áp dụng luật hiện thanh trên cùng từ lần mở đầu tiên trên mọi trình duyệt điện thoại, ẩn `DISMISS_DAYS = 7` ngày sau khi bấm nút X, chặn nơi cấm `FORBIDDEN_PATHS = ["/shop/cart/", "/shop/checkout/", "/shop/orders/", "/install-app/"]` (riêng đơn đã thanh toán truyền `context = "order_paid"`), ẩn trên máy tính / app đã cài / khi tắt cờ `PWA_ENABLED`; `resolveInstallGuideBranch(input)` chọn nhánh trạng thái màn `/install-app/`; `resolveDefaultInstallTab(input)` chọn thẻ mở sẵn (`"ios"` cho iPhone/iPad/máy tính/máy lạ, `"android"` cho Android kể cả WebView nhúng trên Android — LD-7-AC1).
- `installStorage.ts` — đọc/ghi cờ kỹ thuật `shop_install_prompt_v1` (`localStorage`: `visits`, `dismissed_at`, `installed`) và `shop_install_visit_v1` (`sessionStorage`).
- `reserveScript.ts` — `shouldReserveInstallPrompt(input)` và `buildInstallPromptReserveScript(pwaEnabled)` sinh script inline trong `app/layout.tsx` đặt `data-install-prompt="reserve"` trên `<html>` trước khi JS React nạp để chừa sẵn đúng chiều cao thanh (`--h-install-bar`), khớp 1-1 với `shouldShow` (LD-1).
- `focusMain.ts` — `focusMainContent()` đưa tiêu điểm bàn phím / trình đọc màn hình về `#main-content` với `{ preventScroll: true }` để bấm `X` không cuộn trang (IT-1-AC10, LD-1-AC3).
- `installEvent.ts` — bắt `beforeinstallprompt` và `appinstalled` ở cấp module; gọi `prompt()` khi khách bấm `"Cài đặt"` trên thanh đầu trang hoặc nút `"Cài đặt"` một chạm ở đầu thẻ Android trên `/install-app/`.
- `InstallPrompt.tsx` (+ `.module.css`) — thanh mỏng nằm trên cùng (phía trên `ShopHeader` trong `ShopFrame`), vùng `role="region"` nhãn `"Gợi ý cài app"`, nút `"Cài đặt"` (`white-space: nowrap`, một dòng ở cả 320/360 px, giữ chiều cao `--h-install-bar`) và nút đóng X `44×44` nhãn `"Đóng gợi ý cài app"`.
- `IosInstallGuide.tsx` (+ `.module.css`) — danh sách 3 bước thêm vào màn hình chính trên Safari iPhone/iPad bằng minh hoạ SVG nội bộ (`IosShareGraphic`, `PlusSquareGraphic`, `AddPillGraphic`).
- `AndroidInstallGuide.tsx` (+ `.module.css`) — danh sách 3 bước cài từ menu `⋮` trên Chrome/Android bằng minh hoạ SVG đồng bộ (`MoreVerticalGraphic`, `PlusSquareGraphic`, `InstallConfirmPillGraphic` ghi `"Cài đặt"` — LD-7-AC2).
- `InstallAppScreen.tsx` (+ `.module.css`) — màn hướng dẫn `/install-app/` với 2 thẻ tab chuẩn WAI-ARIA (`role="tablist"`, `role="tab"`, `role="tabpanel"`, `aria-selected`, điều hướng phím mũi tên / `Home` / `End`) cho `"iPhone (Safari)"` (kèm dòng hướng dẫn Chrome trên iPhone) và `"Android (Chrome)"` (kèm nút `"Cài đặt"` một chạm khi có sự kiện cài), giữ hộp nhắc mở trình duyệt + nút `"Chép link"` phía trên khi mở trong Zalo/Facebook/Messenger và giữ nguyên trạng thái `already_in_app` / `pwa_disabled` (LD-7-AC1…AC3).

## Quy tắc

- Tuyệt đối không lưu tên, SĐT, địa chỉ, mã đơn vào `localStorage`/`sessionStorage` (bất biến 9).
- Không gửi bất kỳ yêu cầu mạng nào khi hiện hoặc đóng thanh gợi ý; không thêm thư viện hay ảnh bên thứ ba.
