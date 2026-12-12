# 03 Dev notes FE ERP — Thay logo thật của Cá Về (LOGO-AC4, LOGO-AC5, LOGO-AC6)

```mermaid
flowchart TD
  A["Mở màn đăng nhập hoặc khung vận hành"] --> B{"Ảnh logo tải được?"}
  B -- "được" --> C["Hiện hình cô bán cá trên ô nền sáng cạnh chữ Cá Về"]
  B -- "lỗi tải" --> D["Ẩn ô ảnh lỗi, giữ nguyên chữ Cá Về và bố cục"]
  C --> E["Tab trình duyệt và màn hình chính dùng biểu tượng mới"]
  D --> E
```

**Lệch thiết kế:** không có. Tem in nhiệt `erp-console/app/print/label/page.tsx` giữ nguyên chữ `"CÁ VỀ"` theo tiêu chí.

## File đã sửa / thêm
- `erp-console/shared/ui/shell/Sidebar.tsx`: thay `<Icon name="set_meal" />` trong khối `.brand` bằng ảnh `/brand/logo-mark.png` (`32×32`, `decoding="async"`) đặt trong `.mark.mark-logo`; khi thanh bên thu gọn gắn `alt="Cá Về"` và `title="Cá Về · Vận hành"`, khi mở để `alt=""` tránh đọc trùng với chữ `"Cá Về / Vận hành"` kế bên; xử lý lỗi tải ảnh bằng cả `onError` lẫn kiểm tra `complete && naturalWidth === 0` sau khi gắn DOM để ẩn gọn ô ảnh nếu `/brand/*` bị chặn trước lúc hydrate.
- `erp-console/features/auth/components/LoginScreen.tsx`: thay `<Icon name="set_meal" />` ở đầu thẻ đăng nhập (`.lg`) bằng `/brand/logo-mark.png` (`44×44`, `decoding="async"`) trong `.mark.mark-logo`, giữ nguyên chữ `"Cá Về"` / `"Vận hành"` và cơ chế ẩn gọn khi lỗi tải ảnh.
- `erp-console/shared/ui/globals.css`: thêm `.mark.mark-logo` (`32×32`, nền sáng `var(--on-accent)`, viền `1px solid var(--border)`, đệm `var(--space-0-5)`) và `.lg .mark.mark-logo` (`44×44`, bo góc `var(--radius-lg)`). Chỉ dùng token sẵn có trong `tokens.css` để hình xanh `#00709E` hiển thị rõ trên cả giao diện sáng và tối, đồng thời giữ nguyên `.mark` cũ cho các màn ngoài phạm vi sửa.
- `erp-console/app/layout.tsx`: khai báo `metadata.icons` trỏ tới `/brand/favicon.ico`, `/brand/favicon-64.png` (`64x64`, `image/png`) và `apple` `/brand/apple-touch-icon.png` (`180x180`, `image/png`).
- `erp-console/shared/ui/shell/Sidebar.test.ts` (mới): kiểm thử thanh bên mở và thu gọn hiện `/brand/logo-mark.png` kèm kích thước, `alt`, `title` và không còn `set_meal`.
- `erp-console/features/auth/components/LoginScreen.test.ts` (mới): kiểm thử màn đăng nhập hiện `/brand/logo-mark.png` và `metadata.icons` khai báo đủ bộ biểu tượng tab/Apple.

## Kiểm chứng đã chạy
- `cd erp-console && npm ci && npx tsc --noEmit && npm test && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build`: sạch (120 tệp test, 1395 ca test xanh; build static export thành công).
- `ls erp-console/out/brand/`: có đủ 6 tệp (`apple-touch-icon.png`, `favicon-64.png`, `favicon.ico`, `logo-mark.png`, `logo-wordmark-white.png`, `logo-wordmark.png`).
- `python3 scripts/check_naming.py`: exit 0, không phát sinh vi phạm đặt tên.
- Quét mã màu hex rời trong các tệp đã sửa: 0 kết quả.

## Ảnh chụp kiểm thử (lưu máy tại `erp-console/shots/logo-that/`, không commit)
Đã bật ERP mock (`NEXT_PUBLIC_USE_MOCK=1`) trên cổng riêng `3220` và tự tắt tiến trình ngay sau khi chụp bằng Playwright Chromium:
- Đường thuận (360 và 1280, sáng và tối, không tràn ngang, không lỗi console): `login-360.png`, `login-1280.png`, `login-1280-dark.png`, `sidebar-drawer-360.png`, `sidebar-open-1280.png`, `sidebar-open-1280-dark.png`, `sidebar-collapsed-1280.png`.
- Ngoài đường thuận (`LOGO-AC5`, chặn `**/brand/**` ở cả 360 và 1280): `fallback-login-360.png`, `fallback-login-1280.png`, `fallback-sidebar-drawer-360.png`, `fallback-sidebar-open-1280.png`, `fallback-sidebar-collapsed-1280.png` — ô ảnh lỗi tự ẩn, chữ `"Cá Về / Vận hành"` giữ nguyên, bố cục không vỡ, không phát sinh lỗi JS/console ngoài yêu cầu mạng đã chặn.

## Việc còn lại
- Chờ ghép chung với phần Shop và chạy bộ e2e tổng (`general_rules`, `full_flow`) ở bước điều phối / QA (worker ERP không đụng `frontend/**` và không dùng cổng `8000/3000/3100`).
