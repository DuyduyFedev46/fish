# Đổi màu web Shop theo màu xanh logo — Ghi chú dev (LOGO-2, COLOR-AC1..AC6)

```mermaid
flowchart LR
  A["Đo màu gốc từ ảnh logo Lộc gửi"] --> B["Dựng bảng màu nhấn, nền đậm và nền nhạt cùng họ"]
  B --> C["Cập nhật bảng màu dùng chung và lớp phủ banner"]
  C --> D{"Đo tương phản chữ và chụp ảnh điện thoại, máy tính?"}
  D -- "đạt" --> E["Chạy kiểm thử tự động toàn luồng Shop"]
```

## 1. Đo màu gốc từ logo và lý do chọn sắc độ (`COLOR-AC1`)

- **Nguồn đo:** `doc/brand/logo-source.jpg` (`1254×1254`, RGB). Khi lọc các điểm ảnh lõi nét mực đậm để loại rìa khử răng cưa nền trắng của JPEG (`R < 30`, `B > 100`, `B - R > 100`, tổng `382.484` điểm ảnh):
  - Giá trị xuất hiện nhiều nhất (mode #1): **`#00709E`** (`RGB(0, 112, 158)`, `48.352` điểm ảnh; trùng khớp hằng `BLUE = (0, 112, 158)` mà `scripts/build_logo_assets.py` đã dùng để xuất toàn bộ PNG trong `frontend/public/brand/`).
  - Các giá trị lân cận do nén JPEG đều xoay quanh cùng một màu: `#006F9D` (`29.472` px), `#086797` (`25.672` px), `#00719D` (`18.659` px); trung vị `#016D9B`, trung bình `#046C9A`.
- **Giá trị màu gốc chốt:** **`#00709E`** (`RGB(0, 112, 158)`, `HSL(197.5°, 100%, 31.0%)` — xanh biển sâu hơi ngả lam biển).
- **Giải thích lựa chọn các bậc sắc độ:**
  - **`--accent` và `--focus` dùng đúng `#00709E`:** độ sáng tương đối của `#00709E` cho tương phản với chữ trắng `#FFFFFF` đạt **`5,51:1`** (cao hơn mức `4,5:1` của WCAG AA cho chữ thường và cao hơn cả mã `#1F66D1` cũ vốn đạt `5,41:1`), đồng thời đạt `4,91:1 – 5,51:1` khi làm viền nút, biểu tượng hoặc vòng tiêu điểm trên các nền sáng (vượt xa ngưỡng `3,0:1` của WCAG 1.4.11). Nhờ vậy nút hành động chính trên web đồng nhất tuyệt đối với màu mực của hình cô bán cá trong logo.
  - **`--accent-text` tách nhẹ xuống `#00628B` (`HSL 197.7°, 100%, 27.3%`):** chữ xanh không chỉ nằm trên nền trắng mà còn nằm trên `--accent-soft` (`#E7F4FA`), `--surface-tint` (`#F1F8FB`) và `--surface-3` (`#EBEBEF`). Hạ nhẹ độ sáng giúp chữ xanh đạt **`6,00:1`** trên `--accent-soft` và **`6,73:1`** trên nền trắng, đọc rõ ngoài nắng.
  - **Nhóm nền thương hiệu đậm (`--brand-deep` `#063B54`, `--brand-deep-hover` `#042C3E`, `--brand-mid` `#0A5070`):** giữ cùng góc màu `Hue ≈ 198°–199°` của logo thay vì xanh dương tím (`Hue ≈ 214°–217°`) cũ, giúp ô logo nền trắng ở đầu trang/chân trang ăn nhập hoàn toàn với dải nền xung quanh.
  - **Nhóm nền nhạt và viền dịu (`--accent-soft` `#E7F4FA`, `--surface-tint` `#F1F8FB`, `--surface-warm` `#F7FBFD`, `--border-subtle` `#E2EDF2`, `--accent-border` `#B5DCF0`, `--on-brand-muted` `#D0EAF6`):** pha từ chính họ `Hue ≈ 198°–200°` với độ bão hoà tiết chế để nền trang vẫn sáng sạch kiểu bán lẻ.
  - **Nhóm tối (`dark-*` trong `DESIGN.md`):** quy đổi đồng bộ sang cùng họ `Hue ≈ 197°–199°` (`dark-accent` `#0879A8` đạt `4,87:1` với chữ trắng; `dark-accent-text` `#6CC7EC` đạt `7,38:1 – 9,90:1` trên mọi nền tối).
  - **Giữ nguyên không đổi:** nhóm màu ngữ nghĩa (`--good*`, `--warn*`, `--crit*`), nhóm nút Zalo (`--zalo-*`), và thang xám trung tính (`--canvas`, `--surface*`, `--border`, `--ink*`).

## 2. Bảng ánh xạ token cũ → mới (`COLOR-AC2`)

### 2.1. Token giao diện sáng (`frontend/app/globals.css` & `DESIGN.md`)

| Token | Giá trị cũ | Giá trị mới | Vai trò chính |
|---|---|---|---|
| `--accent` | `#1f66d1` | `#00709e` | Nền nút chính, bước đang chọn, huy hiệu, viền nhấn |
| `--accent-hover` | `#1a57b5` | `#005e86` | Hover nút chính và liên kết chân trang rút gọn |
| `--accent-text` | `#1a5bc0` | `#00628b` | Liên kết, giá chi tiết/tổng tiền, chữ trên nền `accent-soft` |
| `--accent-soft` | `#ebf2fe` | `#e7f4fa` | Nền chip đang chọn, trạng thái đơn đang giao/chuẩn bị |
| `--focus` | `#1f66d1` | `#00709e` | Vòng tiêu điểm bàn phím `:focus-visible` |
| `--brand-deep` | `#0e3a73` | `#063b54` | Nền đầu trang H1, banner trang chủ, hero giới thiệu, chân trang F1, nút "Tìm" |
| `--brand-deep-rgb` | *(chưa tách)* | `6, 59, 84` | Kênh RGB của `--brand-deep` cho lớp phủ banner và bóng đổ |
| `--brand-deep-hover` | `#0a2c59` | `#042c3e` | Dải trên đầu trang máy tính, hộp giới thiệu & dải pháp lý chân trang, hover trên nền đậm |
| `--brand-deep-hover-rgb` | *(chưa tách)* | `4, 44, 62` | Kênh RGB của `--brand-deep-hover` cho lớp phủ ảnh banner CMS |
| `--brand-mid` | `#154d96` | `#0a5070` | Điểm sáng của `--brand-gradient`, đường kẻ trên nền đậm, nút giỏ hàng đầu trang |
| `--on-brand-muted` | `#d6e4fa` | `#d0eaf6` | Chữ phụ, khẩu hiệu, đường viền mảnh trên nền `brand-deep`/`brand-mid` và liên kết trên toast |
| `--surface-tint` | `#f3f7fd` | `#f1f8fb` | Nền hộp thông báo dịu, dải xen kẽ trang giới thiệu, hover menu |
| `--surface-warm` | `#f8fafd` | `#f7fbfd` | Nền chân trang rút gọn F2, mục điều hướng đang chọn |
| `--border-subtle` | `#e6ecf5` | `#e2edf2` | Viền mảnh chia vùng thẻ, đầu trang nền trắng, bảng tóm tắt |
| `--accent-border` | `#bfd6fa` | `#b5dcf0` | Viền hộp thông tin có nền `surface-tint` / `accent-soft` |
| `--accent-glow` | `rgba(31, 102, 209, 0.12)` | `rgba(0, 112, 158, 0.12)` | Vầng sáng dịu góc phải banner và viền chọn chip danh mục |
| `--brand-gradient` | `linear-gradient(135deg, #0b2f5e 0%, #0e3a73 55%, #154d96 100%)` | `linear-gradient(135deg, #053044 0%, #063b54 55%, #0a5070 100%)` | Nền chuyển sắc đầu trang, banner trang chủ, hero giới thiệu, chân trang F1 |
| `--surface-gradient` | `linear-gradient(180deg, #f3f7fd 0%, #fbfbfc 100%)` | `linear-gradient(180deg, #f1f8fb 0%, #fbfbfc 100%)` | Nền chuyển sắc nhẹ khung tóm tắt giỏ hàng |
| `--card-gradient` | `linear-gradient(180deg, #ffffff 0%, #fafcff 100%)` | `linear-gradient(180deg, #ffffff 0%, #f9fcfe 100%)` | Nền chuyển sắc nhẹ thẻ đơn hàng / trang 404 |
| `--shadow-xs` | `0 1px 2px rgba(14, 58, 115, 0.05)` | `0 1px 2px rgba(var(--brand-deep-rgb), 0.05)` | Bóng mảnh thanh đầu trang, ô logo trên nền đậm |
| `--shadow-card` | `0 2px 10px rgba(14, 58, 115, 0.06), 0 1px 2px rgba(23, 23, 28, 0.04)` | `0 2px 10px rgba(var(--brand-deep-rgb), 0.06), 0 1px 2px rgba(23, 23, 28, 0.04)` | Bóng thẻ sản phẩm và khung nội dung |
| `--shadow-elevated` | `0 10px 28px rgba(14, 58, 115, 0.1), 0 2px 6px rgba(23, 23, 28, 0.05)` | `0 10px 28px rgba(var(--brand-deep-rgb), 0.1), 0 2px 6px rgba(23, 23, 28, 0.05)` | Bóng thẻ nổi trên hero trang giới thiệu |

### 2.2. Token giao diện tối trong `DESIGN.md`

| Token (`DESIGN.md`) | Giá trị cũ | Giá trị mới | Tương phản chính |
|---|---|---|---|
| `dark-accent` | `#2F6FDB` | `#0879A8` | Chữ trắng `#FFFFFF` trên `dark-accent` đạt **`4,87:1`** (AA) |
| `dark-accent-hover` | `#285FC4` | `#066790` | Chữ trắng `#FFFFFF` trên `dark-accent-hover` đạt **`6,27:1`** |
| `dark-accent-text` | `#7FB0FA` | `#6CC7EC` | Đạt **`7,38:1 – 9,90:1`** trên `dark-canvas`..`dark-surface-3` và **`8,01:1`** trên `dark-accent-soft` |
| `dark-accent-soft` | `#1A2740` | `#112833` | Nền mục đang chọn bản tối; chữ `dark-ink` `#EDEDF0` đạt **`13,07:1`** |
| `dark-focus` | `#5B95F2` | `#3BB2E2` | Vòng tiêu điểm bản tối đạt **`5,80:1 – 7,77:1`** trên mọi nền tối (≥ 3:1) |

## 3. Xử lý mã xanh cũ còn sót ngoài `globals.css` (`COLOR-AC4`)

- Quét toàn bộ `frontend/` (cả dạng hex lẫn `rgb`/`rgba` của các sắc xanh cũ `14,58,115` · `10,44,89` · `31,102,209` · `26,87,181` · `26,91,192` · `21,77,150` · `11,47,94`) phát hiện duy nhất tệp `frontend/features/home/components/HomeScreen.module.css` (dòng 124–125, 146–148, 539–540) còn ghi cứng `rgba(14, 58, 115, …)` và `rgba(10, 44, 89, …)` ở lớp phủ `.bannerTextScrim` và `.bannerScrim`.
- Sau khi hỏi và được điều phối duyệt: đã chuyển toàn bộ 7 dòng này sang dùng token `rgba(var(--brand-deep-rgb), …)` và `rgba(var(--brand-deep-hover-rgb), …)` khai tại `globals.css`, không còn bất kỳ số RGB hay mã hex rời nào trong CSS Module; kiểm tra e2e `G7` vẫn xanh tuyệt đối.

## 4. Bảng đo tương phản WCAG 2.1 (`COLOR-AC3`)

| Cặp hiển thị thực tế | Màu chữ / viền | Màu nền | Tỉ lệ đo | Ngưỡng WCAG AA | Kết quả |
|---|---|---|---|---|---|
| Nút chính (`Button primary`), chip đang chọn | `#FFFFFF` (`--on-accent`) | `#00709E` (`--accent`) | **5,51 : 1** | ≥ 4,5 : 1 | Đạt |
| Nút chính khi hover | `#FFFFFF` (`--on-accent`) | `#005E86` (`--accent-hover`) | **7,13 : 1** | ≥ 4,5 : 1 | Đạt (AAA) |
| Liên kết, giá chi tiết, tổng tiền trên nền thẻ | `#00628B` (`--accent-text`) | `#FFFFFF` (`--surface`) | **6,73 : 1** | ≥ 4,5 : 1 | Đạt |
| Liên kết trên nền trang `--canvas` | `#00628B` (`--accent-text`) | `#FBFBFC` (`--canvas`) | **6,51 : 1** | ≥ 4,5 : 1 | Đạt |
| Mục menu / thanh điều hướng đáy đang chọn | `#00628B` (`--accent-text`) | `#F7FBFD` (`--surface-warm`) | **6,47 : 1** | ≥ 4,5 : 1 | Đạt |
| Chữ nhấn trên hộp thông tin `--surface-tint` | `#00628B` (`--accent-text`) | `#F1F8FB` (`--surface-tint`) | **6,27 : 1** | ≥ 4,5 : 1 | Đạt |
| Chữ nhấn trên nền phụ `--surface-2` / `--surface-3` | `#00628B` (`--accent-text`) | `#F4F4F6` / `#EBEBEF` | **6,13 / 5,66 : 1** | ≥ 4,5 : 1 | Đạt |
| Chip trạng thái đơn / mục lọc đang chọn | `#00628B` (`--accent-text`) | `#E7F4FA` (`--accent-soft`) | **6,00 : 1** | ≥ 4,5 : 1 | Đạt |
| Vòng focus, viền nút `outline`, icon trên nền trắng | `#00709E` (`--accent`/`--focus`) | `#FFFFFF` (`--surface`) | **5,51 : 1** | ≥ 3,0 : 1 | Đạt |
| Icon đang chọn ở thanh đáy (`BottomNav`) | `#00709E` (`--accent`) | `#F7FBFD` (`--surface-warm`) | **5,29 : 1** | ≥ 3,0 : 1 | Đạt |
| Viền chọn trên nền `--accent-soft` | `#00709E` (`--accent`) | `#E7F4FA` (`--accent-soft`) | **4,91 : 1** | ≥ 3,0 : 1 | Đạt |
| Chữ trắng trên đầu trang, banner, chân trang | `#FFFFFF` (`--on-accent`) | `#063B54` (`--brand-deep`) | **11,92 : 1** | ≥ 4,5 : 1 | Đạt (AAA) |
| Chữ trắng trên dải đầu trang & dải pháp lý | `#FFFFFF` (`--on-accent`) | `#042C3E` (`--brand-deep-hover`) | **14,63 : 1** | ≥ 4,5 : 1 | Đạt (AAA) |
| Chữ trắng trên nút giỏ đầu trang & cuối dải gradient | `#FFFFFF` (`--on-accent`) | `#0A5070` (`--brand-mid`) | **8,77 : 1** | ≥ 4,5 : 1 | Đạt (AAA) |
| Chữ phụ `--on-brand-muted` trên `--brand-deep` | `#D0EAF6` (`--on-brand-muted`) | `#063B54` (`--brand-deep`) | **9,53 : 1** | ≥ 4,5 : 1 | Đạt (AAA) |
| Chữ phụ `--on-brand-muted` trên `--brand-deep-hover` | `#D0EAF6` (`--on-brand-muted`) | `#042C3E` (`--brand-deep-hover`) | **11,69 : 1** | ≥ 4,5 : 1 | Đạt (AAA) |
| Chữ phụ `--on-brand-muted` tại góc sáng nhất `--brand-mid` | `#D0EAF6` (`--on-brand-muted`) | `#0A5070` (`--brand-mid`) | **7,01 : 1** | ≥ 4,5 : 1 | Đạt (AAA) |
| Hành động trên thông báo nổi (`Toast`) | `#D0EAF6` (`--on-brand-muted`) | `#17171C` (`--ink`) | **14,27 : 1** | ≥ 4,5 : 1 | Đạt (AAA) |
| Lớp phủ ảnh banner `.bannerScrim` (0% → 52%) chồng lên ảnh trắng `#FFFFFF` | `#FFFFFF` / `#D0EAF6` | `RGB(24,61,77)` → `RGB(51,94,115)` | **11,58 → 7,02 : 1** (trắng) · **9,25 → 5,61 : 1** (phụ) | ≥ 4,5 : 1 | Đạt |
| Chữ thương hiệu `LogoSlot` sáng, nút `on-brand`, giá danh mục | `#063B54` (`--brand-deep`) | `#FFFFFF` / `#F1F8FB` / `#E7F4FA` | **11,92 / 11,11 / 10,63 : 1** | ≥ 4,5 : 1 | Đạt (AAA) |
| Chữ `ink-2` / `ink-3` trên `--surface-tint` & `--surface-warm` | `#4E4E58` / `#686874` | `#F1F8FB` / `#F7FBFD` | **7,66–7,90 : 1** / **5,12–5,28 : 1** | ≥ 4,5 : 1 | Đạt |
| Bản tối (`DESIGN.md`): chữ trắng trên `dark-accent` / `hover` | `#FFFFFF` | `#0879A8` / `#066790` | **4,87 : 1** / **6,27 : 1** | ≥ 4,5 : 1 | Đạt |
| Bản tối (`DESIGN.md`): `dark-accent-text` trên mọi nền tối | `#6CC7EC` | `#111113`..`#2B2B31`, `#112833` | **7,38 – 9,90 : 1** | ≥ 4,5 : 1 | Đạt (AAA) |
| Bản tối (`DESIGN.md`): `dark-focus` trên mọi nền tối | `#3BB2E2` | `#111113`..`#2B2B31` | **5,80 – 7,77 : 1** | ≥ 3,0 : 1 | Đạt |

## 5. Ảnh chụp đối chiếu trước / sau (`COLOR-AC5`)

Lưu tại `frontend/e2e/shots/web-logo-color/` (không commit, dữ liệu 100% giả — giỏ hàng mẫu và đơn mẫu `SO000000-MOCKA9` tra bằng SĐT giả `0900000001`):

- **360 px (`before-*-360.png` và `after-*-360.png`):**
  - `01-home-360` (`/`): đầu trang H1, ô logo, banner trang chủ + lớp phủ chuyển sắc mới, danh mục, thẻ món, chân trang F1, thanh điều hướng đáy.
  - `02-shop-360` (`/shop/`): thanh dính H2, chip lọc nhóm hàng, chip sắp xếp, bộ tăng giảm số lượng, nhãn "Sắp hết" / "Hết hàng".
  - `03-item-360` (`/shop/item/?code=CA-THU-KHUC`): giá món, chip chọn kg, nút viền "Thêm vào giỏ" + nút đặc "Chọn mua".
  - `04-cart-360` (`/shop/cart/`): thanh tiến trình bước 1, dòng giỏ, hộp tóm tắt, tổng tiền, nút "Tiếp tục".
  - `05-checkout-360` (`/shop/checkout/`): thanh tiến trình bước 2, chọn kiểu địa chỉ, thẻ phương thức thanh toán QR đang chọn, thanh dính đáy "Đặt hàng".
  - `06-orders-lookup-360` & `06b-order-detail-360` (`/shop/orders/`): biểu mẫu tra cứu và màn chi tiết đơn đang giao (chip trạng thái `accent-soft`, tiến trình đơn, tổng đã thanh toán).
  - `07-about-360` (`/about/`): hero nền `brand-gradient`, huy hiệu số thứ tự `01..03`, thẻ nổi, liên kết chính sách, chân trang.
  - `08-blog-360` (`/blog/`): chip chuyên mục Góc bếp, nhãn chuyên mục trên thẻ bài viết.
- **1280 px (`before-*-1280.png` và `after-*-1280.png`):** đủ 9 cặp màn tương ứng (`01-home-1280` .. `08-blog-1280`), tổng cộng **36 ảnh** (18 trước + 18 sau). Đối chiếu trực quan xác nhận logo, đầu trang, banner, nút, liên kết và chân trang đồng bộ một họ màu biển của logo, không có chỗ chìm chữ hay lệch sang xanh dương cũ.

## 6. Giá trị `theme-color` đề xuất cho lô "app cài từ link" (`shop-install-app`)

Theo yêu cầu của điều phối, lô này **không đụng** `frontend/features/pwa/**` hay `frontend/public/*.webmanifest`. Giá trị đề xuất để điều phối chuyển sang lô `shop-install-app` thay cho `#1F66D1` cũ:

- **Đề xuất thay thế trực tiếp 1-1 (`THEME_COLOR` và `theme_color` trong manifest):** **`#00709E`** (đúng mã xanh logo gốc và cũng là `--accent` mới, thay trực tiếp vai trò của `#1F66D1` cũ).
- **Ghi chú tuỳ chọn nếu muốn tiệp liền dải đầu trang điện thoại:** nếu lô PWA muốn thanh trạng thái điện thoại nối liền không gờ với dải trên cùng của đầu trang H1 (`--brand-deep`), có thể cân nhắc `#063B54`; còn nếu giữ đồng nhất với màu thương hiệu nhận diện của biểu tượng app (`icon-192.png`, `icon-512.png` trên nền trắng có logo `#00709E`) thì dùng **`#00709E`**.

## 7. Kết quả cổng kiểm chứng (`COLOR-AC6`)

- `cd frontend && npm ci && npx tsc --noEmit && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build && node scripts/check-no-mock.mjs`: **XANH** (`12/12` trang tĩnh, `check-no-mock: XANH`).
- `grep -rniE "1f66d1|0e3a73|154d96|0b2f5e|1a57b5|1a5bc0|0a2c59" frontend/app frontend/components frontend/features frontend/lib`: **0 kết quả** (kể cả khi quét mở rộng mọi dạng `rgb`/`rgba` xanh cũ).
- `python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow`: **XANH** (`general_rules`: `205` đạt, `0` lỗi, `1` bỏ qua; `full_flow`: `135` đạt, `0` lỗi, `0` bỏ qua).
- `python3 scripts/check_naming.py`: **OK** (không phát sinh vi phạm mới).
