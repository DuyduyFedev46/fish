# features/install-prompt

```mermaid
flowchart TD
  A["Nhân viên mở trang quản lý ERP"] --> B{"Cờ cài bật, chưa cài, chưa bấm X và không ở trang cấm?"}
  B -- "không" --> Z["Ẩn thanh Cài đặt"]
  B -- "có" --> T{"Trình duyệt có sự kiện cài trực tiếp?"}
  T -- "Chrome, Edge (Android, máy tính)" --> N["Nút Cài đặt mở hộp cài của trình duyệt"]
  T -- "iPhone, Android không sự kiện" --> L["Nút Cài đặt mở trang /install-app/"]
  T -- "Firefox, Safari máy tính" --> G["Liên kết Xem cách cài mở trang /install-app/"]
  N -- "bấm X" --> X["Ẩn vĩnh viễn trên máy, trả tiêu điểm về nội dung"]
  L -- "bấm X" --> X
  G -- "bấm X" --> X
```

Thanh mỏng gợi ý cài app Cá Về Quản lý ở đầu trang đăng nhập / khung quản lý và trang hướng dẫn `/install-app/` (`doc/features/2026-12-24-erp-install-app/02b-tech-design.md` §4, story EI-1).

## Nội dung

- `browserDetect.ts` — `detectPlatform`, `detectAndroidBrowser`, `detectInAppHostOs` phân loại nền tảng từ User-Agent.
- `promptRules.ts` — `shouldShow(input)` áp dụng luật hiện thanh Cài đặt trên cả điện thoại lẫn máy tính, nhớ nút X vĩnh viễn theo máy, ẩn trên `/install-app/` và `/print/*`, trả biến thể `native_install` | `guide_link` | `guide_text`; `resolveInstallGuideBranch` và `resolveDefaultInstallTab` cho màn hướng dẫn.
- `installStorage.ts` — đọc/ghi cờ kỹ thuật `erp_install_prompt_v1` trong `localStorage` (chỉ 2 trường `dismissed_at` và `installed`).
- `installEvent.ts` — bắt `beforeinstallprompt` và `appinstalled` ở cấp module; gọi `prompt()` khi nhân viên bấm `"Cài đặt"`.
- `focusMain.ts` — `focusMainContent()` trả tiêu điểm về `#main` (Shell) hoặc `.login` (LoginScreen) với `{ preventScroll: true }`.
- `InstallPrompt.tsx` (+ `.module.css`) — thanh mỏng cao `--h-install-bar` (44 px), lớp `.install-bar` tự ẩn khi in (`@media print`).
- `IosInstallGuide.tsx`, `AndroidInstallGuide.tsx`, `InstallAppScreen.tsx` (+ `.module.css`) — trang `/install-app/` mở được khi chưa đăng nhập, có 2 thẻ WAI-ARIA `"iPhone (Safari)"` và `"Android (Chrome)"` cùng hướng dẫn cho máy tính.

## Quy tắc bất biến

- Tuyệt đối không lưu tên, số điện thoại, địa chỉ hay dữ liệu phiên của nhân viên vào `erp_install_prompt_v1` (bất biến 9).
- Chỉ dùng token trong `shared/ui/tokens.css`, hỗ trợ cả chế độ sáng và tối.
