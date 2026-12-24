# features/pwa

```mermaid
flowchart TD
  A["Mở trang quản lý ERP"] --> B{"Cờ cài app đang bật?"}
  B -- "tắt (mặc định bản thật)" --> C["Gỡ lớp chạy nền cũ và xoá kho đệm nếu có"]
  B -- "bật (bản thử hoặc khi Duy duyệt)" --> D["Đăng ký lớp chạy nền ở phạm vi gốc"]
  D --> E{"Đang mở từ biểu tượng app?"}
  E -- "có" --> F["Ghi cờ kỹ thuật đã từng mở app"]
  E -- "không" --> G["Chạy như trình duyệt bình thường"]
  H["Đăng xuất hoặc hết phiên"] --> I["Xoá sạch mọi kho đệm, nạp lại trang mất mạng và icon"]
```

Nền tảng cài trang quản lý ERP thành ứng dụng toàn màn hình, trang mất kết nối và cơ chế dọn sạch bộ nhớ đệm khi kết thúc phiên (`doc/features/2026-12-24-erp-install-app/02b-tech-design.md` §2–§3, story EI-1).

## Nội dung

- `config.ts` — đọc biến môi trường `NEXT_PUBLIC_PWA_MODE` (`off` | `staging` | `production`) ở một chỗ duy nhất lúc build; xuất `PWA_MODE`, `PWA_ENABLED`, `MANIFEST_HREF`, `APP_NAME`, `APP_SHORT_NAME`, `THEME_COLOR`.
- `displayMode.ts` — nhận diện chế độ toàn màn hình (`isStandalone`), nhận diện iPhone/iPad (`isIOS`), và cờ kỹ thuật `erp_app_launched_v1` (`rememberStandaloneLaunch`, `hasLaunchedAsApp`).
- `registerServiceWorker.ts` — đăng ký `/sw.js` (`scope: "/"`, `updateViaCache: "none"`) khi cờ bật, gỡ lớp chạy nền và xoá kho `erp-*` khi cờ tắt, cùng `clearAppCaches()` gọi từ `endSession()` khi đăng xuất hoặc hết phiên.
- `PwaRegister.tsx` — client component không giao diện gắn ở `app/layout.tsx`.

## Quy tắc bất biến

- Bộ nhớ đệm của lớp chạy nền (`public/sw.js`) chỉ chứa đúng 2 mục tĩnh: `/offline/` và `/brand/icon-192.png` (EI-1 AC6). Tuyệt đối không lưu HTML trang, gói JS, phản hồi API hay bất kỳ dữ liệu nào có giá vốn hoặc thông tin cá nhân khách.
- `endSession()` gọi `clearAppCaches()` xoá toàn bộ kho đệm trên origin ERP rồi gửi tin `erp-reprecache` để chỉ giữ lại 2 mục tĩnh.
- Khoá `erp_app_launched_v1` chỉ giữ cờ `"1"`, giữ lại sau đăng xuất (cờ kỹ thuật theo máy, không phải dữ liệu người dùng).
