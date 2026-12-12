# Thay logo thật của Cá Về trên Shop và ERP — tiêu chí (luồng NHANH)

```mermaid
flowchart TD
  L["Lộc gửi logo thật"] --> A["Điều phối tách bộ ảnh: logo đầy đủ, hình, chữ, biểu tượng"]
  A --> S["Shop: đầu trang, chân trang, biểu tượng tab, ảnh chia sẻ"]
  A --> E["ERP: thanh bên, màn đăng nhập, biểu tượng tab"]
  S --> Q{"QA kiểm ảnh 360 và 1280, đạt?"}
  E --> Q
  Q -- "chưa" --> S
  Q -- "đạt" --> STG["Lên staging"]
  STG --> PRD["Lên bản thật: chỉ ghép phần logo lên bản đang chạy"]
```

> Điều phối · 2026-12-12 · Duy: "logo nè, Lộc mới gửi, thay toàn bộ vào staging và live đi, bất cứ chỗ nào cần".
> Luồng NHANH (đổi giao diện, không đổi nghiệp vụ, không đụng backend).

## Bộ ảnh (điều phối đã tách, dùng chung, không tự vẽ lại)

Nguồn: `doc/brand/logo-source.jpg` (1254×1254, xanh `#00709E` trên nền trắng). Tạo lại bằng
`python3 -I scripts/build_logo_assets.py doc/brand/logo-source.jpg <thư mục ra>`.

| Tệp (`frontend/public/brand/`, một phần có ở `erp-console/public/brand/`) | Dùng cho |
|---|---|
| `logo-full.png` | Logo đầy đủ (hình + CÁ VỀ SEAFOOD), nền trong suốt, 1024 vuông |
| `logo-mark.png` | Chỉ hình cô bán cá, nền trong suốt — ô logo nhỏ cạnh chữ |
| `logo-wordmark.png` / `logo-wordmark-white.png` | Chỉ chữ CÁ VỀ SEAFOOD, xanh / trắng (trắng dùng trên nền xanh) |
| `favicon.ico`, `favicon-64.png` | Biểu tượng tab trình duyệt (hình cô bán cá) |
| `apple-touch-icon.png` | Biểu tượng khi thêm vào màn hình chính iPhone (180, nền trắng) |
| `icon-192.png`, `icon-512.png`, `icon-maskable-512.png` | Biểu tượng app cài từ link (việc `shop-install-app` dùng) |
| `og-image.png` | Ảnh khi chia sẻ link Shop lên Zalo/Facebook (1200×630) |

Hình minh hoạ **không có bản trắng** (đảo màu thành âm bản). Trên nền xanh: dùng chữ trắng, hoặc đặt hình xanh trong ô tròn/bo góc nền trắng.
Màu token của web (`--brand-deep` …) giữ nguyên, đợt này không đổi bảng màu.

## Tiêu chí

| Mã | Given | When | Then |
|---|---|---|---|
| LOGO-AC1 Shop đầu trang | Mọi trang Shop, 360 và 1280 | mở trang | Ô logo ở đầu trang (mọi biến thể `ShopHeader`) hiện logo thật, rõ, không méo, không bị cắt; trên nền xanh hình nằm trong ô nền trắng hoặc dùng chữ trắng; bấm vẫn về trang chủ; `aria-label` giữ "Cá Về — trang chủ" |
| LOGO-AC2 Shop chân trang | Chân trang | mở trang | Logo thật hiện đúng trên nền xanh của chân trang |
| LOGO-AC3 biểu tượng, chia sẻ | Shop | xem tab trình duyệt; thêm vào màn hình chính iPhone; chia sẻ link `/` và `/about/` | Tab hiện favicon mới; iPhone dùng `apple-touch-icon.png`; thẻ `og:image` trỏ `og-image.png` bằng URL tuyệt đối đúng môi trường |
| LOGO-AC4 ERP | ERP, 360 và 1280 | mở màn đăng nhập, thanh bên (mở và thu gọn) | Thay biểu tượng con cá chung bằng logo thật, chữ "Cá Về / Vận hành" giữ đọc được; favicon ERP mới |
| LOGO-AC5 ngoài đường thuận | Ảnh logo lỗi tải (chặn `/brand/*`) | mở trang | Shop vẫn hiện chữ "Cá Về" (LogoSlot đã có cơ chế về chữ), ERP không vỡ bố cục; không lỗi console khác |
| LOGO-AC6 hồi quy | — | chạy lệnh kiểm chứng FE + e2e `general_rules` + `full_flow` | Xanh; không thêm package; không tải gì từ tên miền ngoài; ảnh không làm chậm trang đầu (ảnh đầu trang có `width`/`height`, cỡ tệp hợp lý) |

Tem in nhiệt ở ERP (`erp-console/app/print/label/`) giữ chữ "CÁ VỀ", không đổi đợt này (máy in đen trắng).

## Triển khai

- Staging: build lại Shop + ERP từ `main` sau khi gộp.
- Production (Duy đã cho "live"): Shop/ERP bản thật đang build từ `bbb26f0`. **Chỉ ghép commit logo** lên `bbb26f0`
  (nhánh `claude/logo-prod`), build trỏ API production, không kéo các tính năng main chưa duyệt.
