# features/pwa

```mermaid
flowchart TD
  A["Mở bất kỳ trang nào trên Shop"] --> B{"Cờ cài app đang bật?"}
  B -- "tắt (mặc định bản thật)" --> C["Gỡ lớp chạy nền cũ và xoá bộ nhớ đệm nếu có"]
  B -- "bật (bản thử hoặc khi Duy mở)" --> D["Đăng ký lớp chạy nền ở phạm vi gốc"]
  D --> E{"Đang mở từ biểu tượng trên màn hình chính?"}
  E -- "có" --> F["Ghi cờ kỹ thuật đã từng mở app"]
  E -- "không" --> G["Chạy như web bình thường"]
```

Nền tảng cài Shop Cá Về lên màn hình điện thoại, màn mất mạng và cơ chế cập nhật/gỡ khẩn
(`doc/features/2026-12-12-shop-install-app/02b-tech-design.md` §2–§5, story S1, S2, S3).

## Nội dung

- `config.ts` — đọc biến môi trường `NEXT_PUBLIC_PWA_MODE` (`off` | `staging` | `production`) ở một chỗ duy nhất lúc build; xuất `PWA_MODE`, `PWA_ENABLED`, `MANIFEST_HREF`, `APP_SHORT_NAME`.
- `displayMode.ts` — nhận diện chế độ toàn màn hình từ biểu tượng (`isStandalone`), nhận diện iPhone/iPad (`isIOS`), và cờ kỹ thuật `shop_app_launched_v1` (`rememberStandaloneLaunch`, `hasLaunchedAsApp`) cho `install-prompt` và `checkout`.
- `registerServiceWorker.ts` — đăng ký `/sw.js` (`scope: "/"`, `updateViaCache: "none"`) khi cờ bật, hoặc gỡ toàn bộ lớp chạy nền và xoá kho đệm `shop-*` khi cờ tắt; nuốt lỗi im lặng (S1-AC8).
- `PwaRegister.tsx` — client component không giao diện gắn ở `app/layout.tsx`.

## Quy tắc bất biến

- Bộ nhớ đệm của lớp chạy nền (`public/sw.js`) chỉ chứa đúng 2 mục tĩnh: `/offline/` và `/brand/icon-192.png` (BR-BH-33). Không lưu HTML trang, chunk JS, phản hồi `/api/*` hay dữ liệu đơn hàng.
- Khoá lưu trình duyệt (`shop_app_launched_v1`) chỉ giữ cờ `"1"`, không bao giờ chứa tên, số điện thoại, địa chỉ hay mã đơn (bất biến 9).
- Gỡ khẩn làm theo runbook `doc/ops/shop-app-go-khan.md` (cờ `off` kết hợp `scripts/sw-kill.js`).
