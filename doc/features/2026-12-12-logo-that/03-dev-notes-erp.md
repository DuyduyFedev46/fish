# 03 Dev notes FE ERP — Thay logo thật của Cá Về (LOGO-AC4, LOGO-AC5, LOGO-AC6)

```mermaid
flowchart TD
  A["Mở các màn xác thực hoặc khung vận hành"] --> B{"Ảnh logo tải được?"}
  B -- "được" --> C["Hiện hình cô bán cá trên ô nền sáng cạnh chữ Cá Về"]
  B -- "lỗi tải" --> D["Ẩn ô ảnh lỗi, giữ nguyên chữ Cá Về và bố cục"]
  C --> E["Tab trình duyệt và màn hình chính dùng biểu tượng mới"]
  D --> E
```

**Lệch thiết kế:** không có. Tem in nhiệt `erp-console/app/print/label/page.tsx` giữ nguyên chữ `"CÁ VỀ"`; biểu tượng con cá chờ ở `ItemThumb.tsx` và `ItemListTab.tsx` giữ nguyên cho mặt hàng chưa có ảnh.

## File đã sửa / thêm
- `erp-console/shared/ui/BrandMark.tsx` (mới): component dùng chung hiển thị `/brand/logo-mark.png` (`decoding="async"`, mặc định `44×44` cho nhóm màn xác thực, tuỳ biến `size`/`alt`/`title` cho thanh bên) trong ô `.mark.mark-logo`; xử lý lỗi tải ảnh bằng cả `onError` lẫn kiểm tra `complete && naturalWidth === 0` sau khi gắn DOM để tự ẩn gọn khi `/brand/*` bị chặn trước lúc hydrate.
- `erp-console/shared/ui/shell/Sidebar.tsx`: dùng `<BrandMark size={32} alt={collapsed ? "Cá Về" : ""} title={collapsed ? "Cá Về · Vận hành" : undefined} />` thay cho `<Icon name="set_meal" />` trong khối `.brand`.
- `erp-console/features/auth/components/LoginScreen.tsx`, `SetPasswordScreen.tsx`, `NoRoleScreen.tsx`: dùng `<BrandMark />` thay cho `<Icon name="set_meal" />` ở khối thương hiệu `.lg`, giữ nguyên chữ `"Cá Về"` / `"Vận hành"`.
- `erp-console/shared/ui/globals.css`: thêm `.mark.mark-logo` (`32×32`, nền sáng `var(--on-accent)`, viền `1px solid var(--border)`, đệm `var(--space-0-5)`) và `.lg .mark.mark-logo` (`44×44`, bo góc `var(--radius-lg)`), chỉ dùng token có sẵn trong `tokens.css` để hình xanh `#00709E` hiển thị rõ trên cả giao diện sáng và tối.
- `erp-console/app/layout.tsx`: khai báo `metadata.icons` trỏ tới `/brand/favicon.ico`, `/brand/favicon-64.png` (`64x64`, `image/png`) và `apple` `/brand/apple-touch-icon.png` (`180x180`, `image/png`).
- `erp-console/shared/ui/BrandMark.test.ts` (mới), `erp-console/shared/ui/shell/Sidebar.test.ts` (mới), `erp-console/features/auth/components/LoginScreen.test.ts` (mới): kiểm thử `BrandMark`, thanh bên (mở + thu gọn), cả 3 màn `LoginScreen` / `SetPasswordScreen` / `NoRoleScreen` không còn `set_meal` và `metadata.icons` khai báo đủ bộ biểu tượng.

## Kiểm chứng đã chạy
- `cd erp-console && npm ci && npx tsc --noEmit && npm test && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build`: sạch (121 tệp test, 1399 ca test xanh; build static export thành công).
- `ls erp-console/out/brand/`: có đủ 6 tệp (`apple-touch-icon.png`, `favicon-64.png`, `favicon.ico`, `logo-mark.png`, `logo-wordmark-white.png`, `logo-wordmark.png`).
- `python3 scripts/check_naming.py`: exit 0, không phát sinh vi phạm đặt tên.
- Quét mã màu hex rời trong các tệp đã sửa: 0 kết quả.

## Ảnh chụp kiểm thử (lưu máy tại `erp-console/shots/logo-that/`, không commit)
Đã bật ERP mock (`NEXT_PUBLIC_USE_MOCK=1`) trên cổng riêng `3220` và tự tắt tiến trình ngay sau khi chụp bằng Playwright Chromium:
- Đường thuận (360 và 1280, sáng và tối, không tràn ngang, không lỗi console): `login-360.png`, `login-1280.png`, `login-1280-dark.png`, `set-password-360.png`, `no-role-360.png`, `sidebar-drawer-360.png`, `sidebar-open-1280.png`, `sidebar-open-1280-dark.png`, `sidebar-collapsed-1280.png`.
- Ngoài đường thuận (`LOGO-AC5`, chặn `**/brand/**`): `fallback-login-360.png`, `fallback-login-1280.png`, `fallback-set-password-360.png`, `fallback-no-role-360.png`, `fallback-sidebar-drawer-360.png`, `fallback-sidebar-open-1280.png`, `fallback-sidebar-collapsed-1280.png` — ô ảnh lỗi tự ẩn, chữ `"Cá Về / Vận hành"` giữ nguyên, bố cục không vỡ, không lỗi JS/console ngoài yêu cầu mạng đã chặn.

## Việc còn lại
- Chờ ghép chung với phần Shop và chạy bộ e2e tổng (`general_rules`, `full_flow`) ở bước điều phối / QA.

## Sửa sau QA (B2 giảm dung lượng ảnh logo, kiểm lại B1 25 lượt)
- **B2 (`erp-console/public/brand/logo-mark-160.png` + `erp-console/shared/ui/BrandMark.tsx`):**
  - Thêm tệp ảnh mới `erp-console/public/brand/logo-mark-160.png` (`160×160` px, **14 331 byte ≈ 14,0 KB**, nền trong suốt) sinh từ `scripts/build_logo_assets.py`; toàn bộ 6 tệp cũ trong `erp-console/public/brand/` giữ nguyên tuyệt đối (`cmp -s` khớp 100%).
  - Cập nhật `BrandMark.tsx` xuất hằng `BRAND_MARK_SRC = "/brand/logo-mark-160.png"` và dùng làm `src` của thẻ `<img>`.
  - Cập nhật `BrandMark.test.ts` cùng 2 tệp test `erp-console/shared/ui/shell/Sidebar.test.ts` và `erp-console/features/auth/components/LoginScreen.test.ts` (điều phối đã duyệt qua Orca): import trực tiếp `BRAND_MARK_SRC` thay cho chuỗi ghi cứng để các lần đổi tệp ảnh về sau không phải sửa lặp ở 3 test, giữ nguyên toàn bộ các assert còn lại (`121/121` tệp test, `1399/1399` ca test xanh).
- **B1 — Kiểm chứng lặp 25 lượt trên ERP `/login/`:**
  - Chạy kiểm chứng chặn `route("**/brand/**", abort)` trên bản build tĩnh `erp-console/out` (cổng `3301`) lặp 25 lượt ở `1280` px và `360` px: cả hai cỡ màn đều đạt **25/25** (`0` ảnh vỡ, giữ chữ `"Cá Về"`, `0` lỗi JS), nên giữ nguyên cơ chế xử lý lỗi hiện có của `BrandMark.tsx`.
