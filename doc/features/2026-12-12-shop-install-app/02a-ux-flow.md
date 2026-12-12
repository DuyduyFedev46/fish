# Cài Shop Cá Về lên màn hình điện thoại — Luồng màn hình và trạng thái (02a)

```mermaid
flowchart TD
  MO["Khách mở link Shop trên điện thoại"] --> MOI{"Đang mở ở đâu?"}
  MOI -- "App đã cài trên màn hình chính" --> SPL["Màn mở app nền trắng, vào Trang chủ"]
  MOI -- "Zalo, Facebook, Messenger" --> ZAL["Thanh dưới nhắc mở bằng trình duyệt"]
  MOI -- "Chrome trên Android, từ lần mở thứ 2" --> ADR["Thanh dưới mời Cài app Cá Về"]
  MOI -- "Safari trên iPhone, từ lần mở thứ 2" --> IOS["Thanh dưới mời Xem cách thêm"]
  MOI -- "Trình duyệt khác trên iPhone" --> SAF["Thanh dưới nhắc mở bằng Safari"]
  MOI -- "Máy tính hoặc trình duyệt lạ" --> IM["Im lặng, mua hàng như cũ"]

  ADR --> B1{"Khách chọn gì?"}
  B1 -- "Cài và đồng ý" --> ICON["Có biểu tượng Cá Về trên màn hình chính"]
  B1 -- "Để sau hoặc huỷ" --> AN30["Ẩn gợi ý 30 ngày"]

  IOS --> SHEET["Tấm trượt đáy hướng dẫn 3 bước"]
  SHEET --> B2{"Khách bấm gì?"}
  B2 -- "Đã thêm hoặc Để sau" --> AN30
  B2 -- "Đóng hoặc chạm nền mờ" --> IOS

  ZAL -- "Để sau" --> AN30
  SAF -- "Để sau" --> AN30

  ICON --> SPL
  SPL --> MANG{"Có mạng không?"}
  MANG -- "Mất mạng" --> OFF["Màn Bạn đang không có mạng, không hiện giá cũ"]
  OFF -- "Thử lại khi có mạng" --> MUA["Xem hàng mới, đặt đơn, chuyển khoản quét mã"]
  MANG -- "Có mạng" --> MUA

  MUA --> CONG{"Sau khi trả tiền, cổng đưa về đâu?"}
  CONG -- "Trong app hoặc còn mã phiên" --> DON["Trang đơn tự hiện trạng thái, nhắc quay lại app nếu ở trình duyệt"]
  CONG -- "Trình duyệt tách bộ nhớ trên iPhone" --> TRA["Điền sẵn mã đơn, giải thích nhập lại số điện thoại, nhắc quay lại app"]
  TRA -- "Nhập số điện thoại đặt hàng" --> DON
  DON --> DUY{"Duy duyệt luồng màn hình?"}
```

> `ux-designer` · 2026-12-12 · Nguồn: `01-analysis.md` (**ĐÃ DUYỆT** 12/12) + `02-stories.md` (**ĐÃ DUYỆT** 12/12) ·
> Luật giao diện: `DESIGN.md`, `doc/design/shop/UI-RULES.md`, `doc/design/shop/COMPONENTS.md`, `doc/design/shop/SO-CHUAN.md` ·
> Trạng thái: **CHỜ DUYỆT**

Phạm vi và các chốt cố định (Duy chốt 12/12, không lật):
- **Chỉ Shop (`frontend/`)**, cài từ link lên màn hình chính điện thoại; không lên CH Play / App Store, không TWA, không app gốc, không đụng `erp-console/`, không đổi backend hay API.
- **Staging thử trước**: dùng biểu tượng tạm chữ **"Cá Về"** trắng trên nền `#0E3A73`, tên dưới biểu tượng **"Cá Về (thử)"**. **Production mặc định tắt cờ cài** cho tới khi có tên miền thật và logo Lộc duyệt.
- **Không lưu dữ liệu cá nhân hay dữ liệu bán hàng cũ**: bộ nhớ đệm không giữ danh mục, giá, mức tồn, đơn hàng, tra đơn, thanh toán, mã giảm giá, gợi ý địa chỉ (`BR-BH-33`, bất biến 9). Không gắn bên thứ ba (analytics, thông báo đẩy, CDN phông/ảnh ngoài).
- Dữ liệu minh hoạ trong tài liệu này (mã đơn `SO26121201`, số điện thoại `0900 123 456`) hoàn toàn là **dữ liệu giả**.

---

## 1. Danh mục bề mặt giao diện và dạng hiển thị

Shop chỉ có giao diện sáng (`color-scheme: light`, `frontend/app/globals.css:7`). Tính năng này không mở route nghiệp vụ mới cho khách bấm trong menu, chỉ thêm các bề mặt hỗ trợ cài, mất mạng và quay về sau thanh toán:

| Mã | Bề mặt / Thành phần | Dạng hiển thị | Nơi xuất hiện | Ai thấy | Story |
|---|---|---|---|---|---|
| **U1** | Biểu tượng màn hình chính, màu thanh trạng thái & màn mở app (splash) | **Màn hệ điều hành** + thẻ `<head>` | Màn hình chính điện thoại, lúc khởi động app từ biểu tượng, tab máy tính (favicon) | Khách đã cài (staging; production khi bật cờ) | S1 |
| **U2** | Dải gợi ý **"Cài app"** trên Android | **Thanh dưới** (dính trên `BottomNav`, không modal) | Các trang cho phép (mục 2.2) từ lần mở thứ 2, hoặc trang đơn đã thanh toán xong | Điện thoại Android có sự kiện cho phép cài, chưa cài, chưa ẩn 30 ngày | S4 |
| **U3a** | Dải gợi ý thêm vào màn hình chính trên iPhone (Safari & ngoài Safari) | **Thanh dưới** (cùng khung với U2) | Như U2 | iPhone / iPad mở bằng Safari (`Xem cách`) hoặc trình duyệt khác (`Mở bằng Safari…`), chưa mở từ biểu tượng, chưa ẩn 30 ngày | S5 |
| **U3b** | Hướng dẫn iPhone **3 bước** | **Bottom sheet** (`BottomSheet` trên `<dialog>` gốc; ≥ 768 px tự thành hộp thoại giữa màn 480 px) | Mở khi khách bấm **"Xem cách"** trên U3a | Khách dùng Safari trên iPhone / iPad | S5 |
| **U4** | Dải nhắc mở bằng trình duyệt khi ở trong Zalo / Facebook / Messenger | **Thanh dưới** (cùng khung với U2, không có nút `Cài`) | Như U2 | Khách mở link từ trình duyệt nhúng Zalo, Facebook, Messenger nhận diện được | S6 |
| **U5** | Màn **"Bạn đang không có mạng"** & hộp thoại mất mạng lúc đặt đơn | **Trang** (tái dùng `ErrorState`, thiết kế `A6-Offline`) · Lúc bấm Đặt hàng: **Popup (dialog)** `C4-NetworkError` hiện có | Mọi đường dẫn Shop khi tải trang lúc mất mạng; `/shop/checkout/` khi gửi đơn mất mạng | Mọi khách mất kết nối mạng | S2, S8 |
| **U6** | Khối nhắc quay lại app & giải thích nhập lại SĐT sau thanh toán | **Inline banner** (`Banner tone="info"`) ngay đầu thân trang đơn / form tra đơn | `/shop/orders/?code=…&result=…` khi cổng thanh toán đưa khách về trình duyệt ngoài app | Khách đặt hàng từ app đã cài rồi thanh toán qua cổng | S7 |
| **U7** | Cập nhật bản Shop mới, gỡ khẩn lớp chạy nền, lưu đệm ảnh sản phẩm | **Ngầm — không giao diện** (không toast, không popup hỏi tải lại) | Hậu trường lần mở kế tiếp | Khách đã cài app | S3, S8 |

---

## 2. Thứ tự nhận diện và luật hiển thị thanh dưới (S4, S5, S6)

### 2.1 Thác quyết định 9 bước (chỉ tối đa 1 biến thể xuất hiện, không chồng chéo)

Để khách mở Zalo trên iPhone không bị hiện nhầm hướng dẫn của Safari, FE xét theo đúng thứ tự ưu tiên từ trên xuống:

1. **Cờ môi trường tắt cài** (`S1-AC6`, `S4-AC8`, mặc định trên production khi chưa có tên miền thật + logo): **không hiện gì**.
2. **Đang chạy trong app đã cài** (`display-mode: standalone` / `navigator.standalone === true`, `S4-AC7`, `S5-AC5`) **hoặc đã ghi nhận cài xong trên trình duyệt đó** (`S4-AC4`): **không bao giờ hiện**.
3. **Máy tính để bàn** (màn ≥ 1024 px và thiết bị con trỏ chuột `pointer: fine`, `S4-AC7`, `BR-BH-34`): **không hiện**.
4. **Đang trong thời gian ẩn 30 ngày** sau khi khách bấm `"Để sau"`, `"Đã thêm"` hoặc huỷ hộp cài hệ điều hành (`S4-AC5`, `S5-AC3`, `S6-AC3`): **không hiện**.
5. **Đang ở vùng cấm hoặc đang có thanh mua dính đáy** (mục 2.2, `S4-AC1`, `S4-AC6`, `S5-AC7`, `S6-AC4`): **không hiện**.
6. **Chưa tới thời điểm gợi ý**: chỉ hiện khi **(a) đây là lần mở Shop thứ 2 trở đi** (đếm theo phiên mở Shop), **hoặc (b) khách đang ở trang đơn hàng đã thanh toán xong** (kể cả ngay trong lần mở đầu tiên, `S4-AC1…AC3`). Chưa đạt cả hai → **không hiện**.
7. **Trình duyệt nhúng nhận diện được** (Zalo, Facebook, Messenger — xét trước cả Android lẫn iOS, `S6-AC1`): hiện **U4** (nhắc mở bằng trình duyệt, không có nút `"Cài"` hay `"Xem cách"`).
8. **Trình duyệt phát sự kiện cho phép cài tự động** (Chrome / trình duyệt Android hỗ trợ, `S4-AC1`): hiện **U2** (`"Cài"` + `"Để sau"`).
9. **iPhone / iPad**:
   - Đang mở bằng **Safari thật** (`S5-AC1`): hiện **U3a — Safari** (`"Xem cách"` + `"Để sau"`).
   - Đang mở bằng **trình duyệt khác trên iPhone/iPad nhận diện rõ** (Chrome iOS, Firefox iOS, Cốc Cốc iOS…, `S5-AC4`): hiện **U3a — Ngoài Safari** (`"Mở bằng Safari để thêm Cá Về vào màn hình chính"` + `"Để sau"`).
   - **Mọi trường hợp còn lại / chuỗi trình duyệt không nhận ra / Android cũ hoặc chế độ ẩn danh không phát sự kiện cài** (`S4-AC7`, `S6-AC2`): **im lặng hoàn toàn**, không hiện dải nào.

### 2.2 Nơi được hiện, nơi cấm và cách nhường chỗ trên màn 360 px

| Đường dẫn / Trạng thái màn | Thanh gợi ý cài (U2 / U3a / U4) | Lý do UX & mã AC |
|---|---|---|
| `/` (Trang chủ), `/about/`, `/blog/`, `/pages/` | **Được hiện** (từ lần mở thứ 2) | Không có thanh mua dính đáy; khách đang lướt xem (`S4-AC1`, `S5-AC1`, `S6-AC1`) |
| `/shop/` (Danh mục) khi **giỏ đang trống** (`cart.lineCount === 0`) | **Được hiện** (từ lần mở thứ 2) | Chỉ có `BottomNav`, không chồng hai thanh đáy |
| `/shop/` (Danh mục) khi **đang hiện `CartBar`** (`cart.lineCount > 0`) | **Tạm ẩn** | Nhường chỗ cho `CartBar` (`"N món · … · Xem giỏ"`), không xếp chồng 3 tầng đáy làm che nút `"Chọn mua"` (`S4-AC1`) |
| `/shop/item/` (Chi tiết món / combo) | **Tạm ẩn** | Màn đang có thanh mua dính đáy (`data-buy-bar`, cao 72 px), tránh đè nút `"Thêm vào giỏ"` (`S4-AC1`) |
| `/shop/cart/` (Giỏ hàng) | **Cấm hiện** | Khách đang chốt giỏ (`S4-AC6`, `S5-AC7`, `S6-AC4`, `BR-BH-34`) |
| `/shop/checkout/` (Thông tin nhận hàng & bản đồ) | **Cấm hiện** | Khách đang điền đơn (`S4-AC6`, `S5-AC7`, `S6-AC4`) |
| `/shop/orders/` khi đang tải, đang ở form tra cứu, hoặc đơn **chưa thanh toán xong** (`payment`, `payment_retry`, `pending`, `pending_slow`, `expired_dialog`, `expired_page`) | **Cấm hiện** | Tuyệt đối không làm xao nhãng lúc chờ/quét QR thanh toán (`S4-AC6`, `S5-AC7`, `S6-AC4`) |
| `/shop/orders/?code=…` khi đơn **đã thanh toán xong** (`order`, `order_partial_cancel`, `delivered`, `delivery_failed`) và khách **chưa cài app** | **Được hiện** (kể cả lần mở thứ 1) | Điểm khách hài lòng nhất, mời cài để lần sau theo dõi/đặt lại nhanh (`S4-AC3`, `S5-AC1`) |

**Phối hợp chiều cao đáy với các phần tử nổi hiện có (`ShopFrame.tsx`, `ZaloFloatingButton.module.css`, `Toast.module.css`):**
- Khi trang có `BottomNav` (`64 px + env(safe-area-inset-bottom)`), thanh gợi ý cài nằm **ngay sát trên mép `BottomNav`** (`bottom: calc(var(--h-bottom-nav) + env(safe-area-inset-bottom))`), `z-index: var(--z-bottom-bar)` (`20`). Trang không có `BottomNav` (vd. `/about/`, `/pages/`) thì nằm sát đáy màn hình + `env(safe-area-inset-bottom)`.
- Khi thanh gợi ý đang hiện, gắn thuộc tính kỹ thuật trên `document.body` (tương tự `data-bottom-nav` ở `ShopFrame.tsx:105` và `data-cart-bar` ở `CatalogScreen.tsx:76`) để:
  1. `ShopFooter` cộng thêm đệm đáy bằng chiều cao thanh gợi ý (`~112 px` ở 360 px) — khách cuộn tới cuối trang không bị che bất kỳ nút hay dòng pháp lý nào.
  2. Nút tròn `ZaloFloatingButton` (`ZaloFloatingButton.module.css:34-46`) và `Toast` (`Toast.module.css:13-25`) tự dời lên cao hơn thanh gợi ý `12 px` (`--space-3`), không bao giờ đè lên nút `"Cài"` / `"Xem cách"` / `"Để sau"`.

---

## 3. Đặc tả chi tiết từng bề mặt và token

Mọi màu, chữ, bo góc, bóng và chuyển động lấy từ `DESIGN.md` và `frontend/app/globals.css`, không viết mã hex rời trong component.

### 3.1 Nhận diện app, biểu tượng tạm & màn mở app (Splash — U1, S1)

| Hạng mục | Giá trị trên Staging | Giá trị trên Production (khi bật cờ) | Nguồn token & ràng buộc |
|---|---|---|---|
| Tên ngắn dưới biểu tượng (`short_name`, `apple-mobile-web-app-title`) | **`Cá Về (thử)`** (11 ký tự) | **`Cá Về`** (5 ký tự) | ≤ 12 ký tự để Android/iOS không cắt `…` (`S1-AC5`, `BR-BH-36`) |
| Tên đầy đủ (`name`) | **`Cá Về (thử) — Hải sản cấp đông`** | **`Cá Về — Hải sản cấp đông`** | `S1-AC5` |
| Trang mở đầu & phạm vi | `start_url: "/"`, `scope: "/"`, `display: "standalone"` | Như staging | Mở thẳng trang chủ Shop toàn màn hình, không thanh địa chỉ (`S1-AC1`, `S1-AC4`) |
| Màu thanh trạng thái (`theme_color`, `<meta name="theme-color">`) | **`#1F66D1`** (`--accent`) | **`#1F66D1`** (`--accent`) | Khớp hoàn toàn nền header trang chủ điện thoại H1 (`S1-AC3`, Q9) |
| Màn mở app (Splash — `background_color` của hệ điều hành) | Nền trắng **`#FFFFFF`** (`--surface`) + biểu tượng ở tâm + tên app bên dưới | Nền trắng **`#FFFFFF`** (`--surface`) + logo chính thức ở tâm + tên **`Cá Về`** | Hệ điều hành tự dựng từ tệp mô tả app; **không** chèn màn chờ JS giả làm chậm tải trang (`S1-AC3`, `S1-AC9`) |
| Biểu tượng `192×192`, `512×512` (`any`), `180×180` (`apple-touch-icon`) | Nền đặc **`#0E3A73`** (`--brand-deep`), chữ **`Cá Về`** màu trắng **`#FFFFFF`** (`--on-accent`), font Inter 600–700 cân giữa | File logo chính thức Lộc duyệt (PNG nền đặc, không trong suốt trên `apple-touch-icon`) | Không gradient, không glow, **cấm** chữ `cangca`, `"Lộc"`, hay ô nét đứt `"LOGO"` (`S1-AC2`, `COMPONENTS.md` §37) |
| Biểu tượng `512×512` an toàn cắt viền (`maskable`) | Nền đặc **`#0E3A73`** phủ kín 100% khung vuông `512×512` (không bo góc sẵn); toàn bộ chữ **`Cá Về`** trắng nằm gọn trong **vòng tròn tâm đường kính 80%** (`409 px`, chừa biên an toàn ≥ `52 px` mỗi cạnh) | Logo Lộc duyệt đặt gọn trong vòng tròn tâm 80% trên nền đặc | Đảm bảo Android cắt tròn / squircle / giọt nước không mất dấu tiếng Việt `á`, `ề` và không hở viền trắng (`S1-AC2`, `01-analysis.md` §11.1) |
| `favicon` tab trình duyệt | Ô vuông bo góc nền `#0E3A73` chữ trắng gọn (`Cá Về` hoặc ký hiệu từ cùng bộ) | Theo bộ logo Lộc duyệt | Hiện rõ trên tab trình duyệt máy tính (`S1-AC2`, `S1-AC3`) |

### 3.2 Thanh dưới gợi ý cài app (U2, U3a, U4 — S4, S5, S6)

- **Giải phẫu trên điện thoại (`< 480 px`, chuẩn 360 px):** bố cục **2 hàng gọn** để chữ tiếng Việt có đủ bề rộng `280 px`, không bị ép thành cột hẹp 4–5 dòng và 100% không cuộn ngang:
  - **Hàng 1:** Ô biểu tượng app thu nhỏ `36×36 px` (bo `--radius-md` `8px`, nền `--brand-deep`, chữ `"Cá Về"` trắng `11px/600` hoặc ảnh logo khi có, `aria-hidden="true"`) + khoảng cách `12 px` (`--space-3`) + Khối chữ (`flex: 1; min-width: 0`):
    - Câu chính: `14px/1.45`, weight `600` (khi có dòng hướng dẫn phụ bên dưới) hoặc `500` (khi chỉ có 1 câu), màu `--ink`.
    - Câu hướng dẫn phụ (chỉ có ở biến thể **U4 Zalo/Facebook**): `13px/1.4`, weight `400`, màu `--ink-2`, cách câu chính `2 px`; ký hiệu ba chấm vẽ bằng icon SVG nội bộ `more-horizontal` `16×16` (`aria-hidden="true"`) đi kèm chữ `•••` hoặc chữ `"nút ba chấm (•••)"`.
  - **Hàng 2:** Hàng nút căn phải (`display: flex; justify-content: flex-end; gap: var(--space-2); margin-top: 10px`):
    - Nút phụ trái: **`Để sau`** — `Button` `variant="ghost"` `size="md"` (cao **`44 px`**, bo `8px`, chữ `14px/600` `--ink-2`).
    - Nút chính phải (chỉ có ở **U2 Android** và **U3a Safari iPhone**):
      - Android (**U2**): **`Cài`** — `Button` `variant="primary"` `size="md"` (cao **`44 px`**, đệm ngang `20 px`, `min-width: 84px`, nền `--accent`, chữ trắng `--on-accent`).
      - iPhone Safari (**U3a**): **`Xem cách`** — `Button` `variant="primary"` `size="md"` (cao **`44 px`**, đệm ngang `16 px`, nền `--accent`, chữ trắng `--on-accent`).
    - Ở **U3a Ngoài Safari** và **U4 Zalo/Facebook**: không có nút chính; chỉ có một nút **`Để sau`** (`Button` `variant="secondary"` `size="md"`, cao **`44 px`**) để khách đóng gợi ý rõ ràng bằng 1 chạm.
- **Màn rộng hơn (`480 px – 767 px`):** chuyển thành **1 hàng ngang** (ô biểu tượng + khối chữ bên trái, cụm nút bên phải, `align-items: center`). Từ `≥ 1024 px` (máy tính): không render (`S4-AC7`).
- **Token khung:** nền `--surface`, viền trên `1px solid var(--border)`, đệm `12px 16px` (`--space-3 var(--space-4)`), bóng `--shadow-bar`. Hiệu ứng xuất hiện: trượt nhẹ `translateY(100%) → 0` trong `240ms` (`--dur-sheet`) `--ease-drawer`; khi `prefers-reduced-motion: reduce` thì hiện tức thì không trượt.

### 3.3 Bottom sheet Hướng dẫn iPhone 3 bước (U3b — S5-AC2, S5-AC3)

- **Component nền:** Tái dùng `BottomSheet` (`frontend/components/ui/Sheet.tsx`, chạy trên thẻ `<dialog>` gốc + `useModalDialog.ts`).
- **Lưu ý bắt buộc từ code hiện có cho `fe-dev`:** Trong `frontend/components/ui/Sheet.module.css:58-60`, lớp `.closeBtn` (nút đóng `×`) hiện đang `display: none` ở `< 768 px` (chỉ bật từ `768 px`). Vì `S5-AC2` yêu cầu **trên màn 360 px có cả nút `"Đã thêm"` và nút đóng**, sheet hướng dẫn iPhone phải hiển thị nút đóng `IconButton` `44×44 px` (`icon="close"`, `label="Đóng hướng dẫn thêm vào màn hình chính"`) ở góc trên phải ngay cả trên điện thoại `< 768 px` (qua prop tuỳ chọn `showCloseOnMobile` của `BottomSheet` hoặc đặt trong đầu sheet).
- **Giải phẫu từ trên xuống (vừa gọn màn 360×640 px không cần cuộn dài):**
  1. Thanh kéo trang trí `36×4 px` (`--border-strong`, `aria-hidden="true"`) + Nút đóng `×` `44×44 px` góc trên phải.
  2. Tiêu đề `h2` (`17px/600` `--ink`, nhận tiêu điểm đầu `tabIndex={-1}`): **`Thêm Cá Về vào màn hình chính`**
  3. Câu dẫn (`14px/1.5` `--ink-2`): **`Làm 3 bước trong Safari để lần sau mở nhanh từ màn hình điện thoại:`**
  4. Danh sách có thứ tự `<ol>` gồm **3 dòng bước** (ngăn bằng đường kẻ mảnh `1px solid var(--border)` hoặc nền `--surface-2` bo `--radius-lg` `10px`, đệm `12px`, `gap: 12px`, không tải bất kỳ file ảnh ngoài nào):
     - **Bước 1:** Ô minh hoạ `40×40 px` (bo `10px`, nền `--accent-soft`, viền mảnh `1px solid var(--accent-border)`, vẽ **biểu tượng Chia sẻ chuẩn iOS** bằng SVG nội bộ: khung vuông hở cạnh trên + mũi tên thẳng hướng lên từ tâm, nét `1.8`, màu `--accent-text`, `aria-hidden="true"`) · Chữ: **`1. Bấm nút Chia sẻ`** (`14px/600` `--ink`) + dòng phụ **`Ở thanh dưới hoặc góc trên của Safari.`** (`13px/400` `--ink-2`).
     - **Bước 2:** Ô minh hoạ `40×40 px` (nền `--accent-soft`, vẽ **biểu tượng dấu cộng trong khung vuông bo góc** `plus-square` bằng SVG nội bộ, màu `--accent-text`, `aria-hidden="true"`) · Chữ: **`2. Chọn “Thêm vào MH chính”`** (`14px/600` `--ink`) + dòng phụ **`Kéo danh sách lên nếu chưa thấy dòng này.`** (`13px/400` `--ink-2`).
     - **Bước 3:** Ô minh hoạ `40×40 px` (nền `--accent-soft`, bên trong vẽ viên nhãn chữ **`Thêm`** `12px/600` màu `--accent-text`, `aria-hidden="true"`) · Chữ: **`3. Bấm “Thêm” ở góc trên phải`** (`14px/600` `--ink`) + dòng phụ **`Biểu tượng Cá Về sẽ hiện trên màn hình chính.`** (`13px/400` `--ink-2`).
  5. Cụm nút chân sheet (`display: flex; flex-direction: column; gap: 8px; margin-top: 16px`):
     - Nút chính: **`Đã thêm`** (`Button` `variant="primary"` `size="lg"` `fullWidth`, cao **`48 px`**, pill).
     - Nút phụ: **`Để sau`** (`Button` `variant="secondary"` `size="lg"` `fullWidth`, cao **`48 px`**, bo `8px` hoặc pill đồng bộ `Dialog`).
- **Tách rõ hành vi đóng sheet:**
  - Bấm **`Đã thêm`** hoặc **`Để sau`** (`S5-AC3`): đóng sheet, **ghi cờ ẩn gợi ý 30 ngày**, ẩn luôn thanh dưới U3a, đưa tiêu điểm về `#main-content`.
  - Bấm nút đóng **`×`**, nhấn phím **`Escape`**, hoặc chạm **lớp phủ mờ** (`S5-AC2`): chỉ đóng sheet (không ghi cờ 30 ngày), giữ thanh dưới U3a và trả tiêu điểm về đúng nút **`Xem cách`** (`useReturnFocus`).

### 3.4 Màn mất mạng tái dùng `ErrorState` (U5 — S2, S8-AC3)

- **Tái dùng đúng component có sẵn:** `frontend/components/ui/ErrorState.tsx` (thiết kế `A6-Offline.dc.html`):
  - Ô tròn `64×64 px` nền `--surface-2`, icon `wifi-off` `30 px` màu `--ink-3`.
  - Tiêu đề `h2` (`17px/600` `--ink`): **`Bạn đang không có mạng`** (dùng chung cho mọi trang khi mở lúc mất mạng theo `S2-AC1`; khi trang đã mở có mạng nhưng riêng API danh mục lỗi máy chủ thì giữ câu hiện hành `"Chưa tải được hàng"` của `HomeScreen`/`CatalogScreen`).
  - Mô tả (`14px/400` `--ink-2`): **`Kiểm tra kết nối mạng rồi thử lại.`**
  - Nút chính: **`Thử lại`** (`Button` `variant="primary"` `shape="pill"` cao `44 px`, icon `refresh` `18 px`).
  - Nút gọi hotline: `ErrorState` đã hỗ trợ ẩn tự động khi `hotline` chưa có (`ErrorState.tsx:48`). Khi mở lạnh từ bộ nhớ đệm lúc mất mạng, không có phản hồi `site-info` → `hotline={undefined}` → ẩn nút gọi, không hard-code số điện thoại.
  - Khung xương mờ tĩnh phía dưới (`ProductCardSkeleton count={4} animated={false}`, `opacity: 0.5`, `aria-hidden="true"`):
    - Bật (`showGhostGrid={true}`) khi khách đang ở `/` hoặc `/shop/` (gợi bố cục lưới hàng theo đúng `A6-Offline`, hoàn toàn là vạch xám vô danh, **không tên món, không giá, không mức tồn, không ảnh sản phẩm đã lưu ở S8** — `S2-AC1`, `S8-AC3`).
    - Tắt (`showGhostGrid={false}`) trên trang dự phòng `/offline/` dùng chung hoặc khi đường dẫn là `/shop/orders/`, `/shop/checkout/`, `/shop/cart/`, `/blog/`, `/about/`, `/pages/` để màn gọn sạch và khẳng định tuyệt đối không còn mảnh dữ liệu đơn hay thông tin khách nào (`S2-AC4`).
- **Khung trang khi mất mạng:** Vẫn hiện `ShopHeader` rút gọn/tĩnh (logo chữ `"Cá Về"` từ `LogoSlot`) và `BottomNav` trên điện thoại để khách không thấy màn trắng trơ trọi; không hiện bất kỳ số liệu đơn, giỏ có giá hay thông tin người nhận nào.
- **Mất mạng giữa lúc bấm "Đặt hàng" ở `/shop/checkout/` (`S2-AC5`):** Giữ nguyên `Dialog` `C4-NetworkError` hiện có (`"Chưa gửi được đơn"` / `"Đơn chưa được tạo. Kiểm tra mạng rồi thử lại."` / nút `"Thử lại"` + `"Để sau"`). Form giữ chữ khách vừa gõ trên RAM, **không lưu xuống bộ nhớ máy, không tự gửi ngầm khi có mạng lại**.

### 3.5 Trang đơn sau khi trả tiền trong app đã cài (U6 — S7)

Cổng thanh toán nhận form POST sang tên miền ngoài (`frontend/features/checkout/gateway.ts:9-27`) rồi chuyển hướng về `/shop/orders/?code=SO…&result=success|cancel|error`. Có **4 tình huống** cần giao diện rõ ràng để khách yên tâm và **không bao giờ chuyển khoản lần hai**:

| Tình huống thực tế | Bộ nhớ tại nơi mở trang đơn | Giao diện hiển thị trên `/shop/orders/` | Mã AC |
|---|---|---|---|
| **T1 — Cổng quay về ngay trong app đã cài** (`standalone`) | Có `lookup_token` trong `sessionStorage` của app | Tự gọi `lookupOrder` (`BR-TT-19`), vào thẳng `D3` (`PendingView`: `"Đang chờ xác nhận thanh toán"` + `"Bạn không cần chuyển khoản lại."`) hoặc `E1` (`OrderView`: `SuccessBanner` `"Thanh toán thành công"`). **Không** hiện banner nhắc quay lại app (vì khách đã ở trong app). | S7-AC1, S7-AC2 |
| **T2 — Cổng mở trang đơn ở trình duyệt ngoài** (Chrome Custom Tab / Safari) **và còn `lookup_token` hoặc biết máy đã cài app** (`!standalone`, có cờ `installed` hoặc vừa tra xong đơn có `result` trên URL) | Có `lookup_token` → tải được đơn ngay | Hiện trang đơn `D3` hoặc `E1` như thường, kèm một `Banner` `tone="info"` `live="polite"` đặt ngay dưới `SuccessBanner` (ở `E1`) hoặc đầu trang (ở `D3`/`D2`): **`Bạn có thể quay lại app Cá Về trên màn hình chính để theo dõi đơn này.`** Thanh gợi ý "Cài app" bị chặn vì máy đã có cờ `installed`. | S7-AC1, S7-AC2, S7-AC3 |
| **T3 — Cổng đưa về trình duyệt khác bộ nhớ với app** (điển hình: đặt trong app iPhone → cổng trả về Safari, `sessionStorage` của Safari không có `lookup_token`, URL có `?code=SO…&result=…`) | **Không** có `lookup_token` → rơi vào nhánh `phase === "form"` (`OrderScreen.tsx:169-171`) | 1. **Không lộ** tên, SĐT, địa chỉ khi chưa tra đúng (`bất biến 9`).<br>2. Ô **Mã đơn** điền sẵn `SO…` từ URL; tiêu điểm sẵn sàng cho ô **Số điện thoại đặt hàng**.<br>3. Ngay trên `LookupForm`, hiện `Banner` `tone="info"` `live="polite"` giải thích ngắn lý do phải nhập lại SĐT, nhắc không trả tiền lại và nhắc quay lại app:<br>— Nếu `result=success`: tiêu đề **`Nhập số điện thoại để xem trạng thái đơn`**, nội dung **`Trình duyệt này tách riêng với app nên cần xác nhận lại số điện thoại đặt hàng. Bạn không cần thanh toán lại. Bạn có thể quay lại app Cá Về trên màn hình chính để xem đơn ngay.`**<br>— Nếu `result=cancel` hoặc `result=error`: tiêu đề **`Nhập số điện thoại để mở lại đơn`**, nội dung **`Trình duyệt này tách riêng với app nên cần xác nhận lại số điện thoại đặt hàng. Bạn có thể quay lại app Cá Về trên màn hình chính để thanh toán tiếp.`**<br>4. Sau khi khách nhập đúng SĐT và bấm `"Tra cứu"` → vào `E1`/`D3`/`D2` và giữ dòng nhắc gọn **`Bạn có thể quay lại app Cá Về trên màn hình chính.`** | S7-AC3, S7-AC7 |
| **T4 — Khách chuyển sang app ngân hàng quét QR rồi quay lại app, hoặc mở lại app từ biểu tượng khi cổng báo chậm** | Trong app đã cài (`standalone`), `sessionStorage` của app giữ `lookup_token` (`cangcaloc_order_tokens_v1`) | - Nếu đang ở `/shop/orders/?code=SO…` và hệ điều hành tải lại trang: tự dựng lại đúng trạng thái đơn từ `lookup_token`, **không tạo đơn mới** (`S7-AC4`).<br>- Ở trạng thái `"Đang chờ xác nhận thanh toán"` (`D3` / `PendingView`), **không có nút nào tạo đơn mới hay thanh toán lại**; câu `"Bạn không cần chuyển khoản lại."` luôn hiện rõ (`S7-AC5`). Ở `D1`/`D2` (`PaymentView`), nút `"Thanh toán"` / `"Thanh toán lại"` chỉ mở lại phiên thanh toán cho đúng mã đơn cũ `order.order_code`.<br>- Nếu khách mở lại app từ biểu tượng (vào `/` hoặc `/shop/orders/` không kèm `?code=`) khi trong phiên `sessionStorage` vẫn còn mã đơn vừa đặt: trên đầu trang `/shop/orders/` (nhánh form trống) hiện hộp thông tin nhẹ **`Đơn vừa đặt trong phiên này: SO…`** kèm nút phụ **`Xem trạng thái đơn`** (trỏ `/shop/orders/?code=SO…`, tự tra bằng `lookup_token` sẵn có, không lộ thông tin cá nhân) để khách không tưởng mất đơn mà đặt lại lần hai (`S7-AC5` — Tech Lead chốt chi tiết ở `02b` sau spike).<br>- Nếu quá hạn giữ chỗ 30 phút: hiện `D4` (`ExpiredView` / `Dialog` hết giờ giữ hàng) giống hệt web (`S7-AC6`). | S7-AC4, S7-AC5, S7-AC6 |

---

## 4. Bảng câu chữ tiếng Việt chính xác (chốt ở code — `BR-ND-21`)

Toàn bộ là chữ giao diện chức năng, xưng **"bạn"**, không viết tắt tuỳ tiện (riêng `"Thêm vào MH chính"` ở bước 2 iPhone giữ đúng nguyên văn nhãn tiếng Việt của hệ điều hành iOS để khách đối chiếu mắt nhìn trên máy), không dùng từ kỹ thuật (`PWA`, `cache`, `offline`, `service worker`, `token`, `session`).

| Mã chữ | Bề mặt | Thành phần | Câu chữ tiếng Việt chính xác | Mã AC |
|---|---|---|---|---|
| **C-01** | U1 Biểu tượng & `<head>` | Tên ngắn dưới biểu tượng (staging / production) | Staging: **`Cá Về (thử)`** · Production: **`Cá Về`** | S1-AC3, S1-AC5 |
| **C-02** | U1 Tệp mô tả app | Tên đầy đủ (staging / production) | Staging: **`Cá Về (thử) — Hải sản cấp đông`** · Production: **`Cá Về — Hải sản cấp đông`** | S1-AC5 |
| **C-03** | U2 Thanh dưới Android & U3a Safari iPhone | Câu chính trên thanh gợi ý | **`Thêm Cá Về vào màn hình chính để lần sau đặt nhanh`** | S4-AC1, S5-AC1 |
| **C-04** | U2 Thanh dưới Android | Hai nút hành động | Nút phụ: **`Để sau`** · Nút chính: **`Cài`** | S4-AC1, S4-AC4, S4-AC5 |
| **C-05** | U3a Thanh dưới Safari iPhone | Hai nút hành động | Nút phụ: **`Để sau`** · Nút chính: **`Xem cách`** | S5-AC1 |
| **C-06** | U3a Thanh dưới iPhone ngoài Safari | Câu chính + nút | **`Mở bằng Safari để thêm Cá Về vào màn hình chính`** · Nút: **`Để sau`** | S5-AC4 |
| **C-07** | U4 Thanh dưới Zalo / Facebook / Messenger | Câu chính + hướng dẫn phụ + nút | Dòng 1: **`Mở bằng trình duyệt để thêm Cá Về vào màn hình chính`**<br>Dòng 2: **`Bấm ••• ở góc trên, chọn Mở bằng trình duyệt.`**<br>Nút: **`Để sau`** | S6-AC1, S6-AC3 |
| **C-08** | U3b Bottom sheet iPhone | Tiêu đề & câu dẫn | Tiêu đề: **`Thêm Cá Về vào màn hình chính`**<br>Câu dẫn: **`Làm 3 bước trong Safari để lần sau mở nhanh từ màn hình điện thoại:`** | S5-AC2 |
| **C-09** | U3b Bottom sheet iPhone | Bước 1 | Dòng chính: **`1. Bấm nút Chia sẻ`**<br>Dòng phụ: **`Ở thanh dưới hoặc góc trên của Safari.`** | S5-AC2 |
| **C-10** | U3b Bottom sheet iPhone | Bước 2 | Dòng chính: **`2. Chọn “Thêm vào MH chính”`**<br>Dòng phụ: **`Kéo danh sách lên nếu chưa thấy dòng này.`** | S5-AC2 |
| **C-11** | U3b Bottom sheet iPhone | Bước 3 | Dòng chính: **`3. Bấm “Thêm” ở góc trên phải`**<br>Dòng phụ: **`Biểu tượng Cá Về sẽ hiện trên màn hình chính.`** | S5-AC2 |
| **C-12** | U3b Bottom sheet iPhone | Các nút & nhãn đọc màn hình | Nút chính: **`Đã thêm`** · Nút phụ: **`Để sau`** · Nút đóng `×` (`aria-label`): **`Đóng hướng dẫn thêm vào màn hình chính`** | S5-AC2, S5-AC3 |
| **C-13** | U5 Màn mất mạng (`ErrorState`) | Tiêu đề, mô tả & nút | Tiêu đề: **`Bạn đang không có mạng`**<br>Mô tả: **`Kiểm tra kết nối mạng rồi thử lại.`**<br>Nút chính: **`Thử lại`** | S2-AC1, S2-AC2, S2-AC4, S8-AC3 |
| **C-14** | U5 Mất mạng lúc gửi đơn (`Dialog` C4 hiện có) | Giữ nguyên câu chữ đã duyệt | Tiêu đề: **`Chưa gửi được đơn`**<br>Mô tả: **`Đơn chưa được tạo. Kiểm tra mạng rồi thử lại.`**<br>Nút: **`Thử lại`** · **`Để sau`** | S2-AC5 |
| **C-15** | U6 Trang đơn ở trình duyệt ngoài (`result=success`, thiếu mã phiên — iPhone) | `Banner tone="info"` trên `LookupForm` | Tiêu đề: **`Nhập số điện thoại để xem trạng thái đơn`**<br>Nội dung: **`Trình duyệt này tách riêng với app nên cần xác nhận lại số điện thoại đặt hàng. Bạn không cần thanh toán lại. Bạn có thể quay lại app Cá Về trên màn hình chính để xem đơn ngay.`** | S7-AC3 |
| **C-16** | U6 Trang đơn ở trình duyệt ngoài (`result=cancel\|error`, thiếu mã phiên — iPhone) | `Banner tone="info"` trên `LookupForm` | Tiêu đề: **`Nhập số điện thoại để mở lại đơn`**<br>Nội dung: **`Trình duyệt này tách riêng với app nên cần xác nhận lại số điện thoại đặt hàng. Bạn có thể quay lại app Cá Về trên màn hình chính để thanh toán tiếp.`** | S7-AC3 |
| **C-17** | U6 Trang đơn ở trình duyệt ngoài (đã tải được đơn) | `Banner tone="info"` gọn trên trang đơn | **`Bạn có thể quay lại app Cá Về trên màn hình chính để theo dõi đơn này.`** | S7-AC1, S7-AC2, S7-AC3 |
| **C-18** | U6 Trang tra đơn trong app khi còn mã phiên vừa đặt | Hộp gợi mở lại đơn vừa đặt (trên `LookupForm` trống) | **`Đơn vừa đặt trong phiên này: {SO…}`** · Nút: **`Xem trạng thái đơn`** | S7-AC4, S7-AC5 |

---

## 5. Bảng luồng × trạng thái

`—` = không áp dụng. Shop công khai không có trạng thái `403` (`COMPONENTS.md` #45); các ca bị chặn theo môi trường / trình duyệt / giới hạn tần suất đặt ở cột **Lỗi nghiệp vụ / Ngoại lệ**.

| Bề mặt (Dạng hiển thị) | Đang tải | Có dữ liệu / Đủ điều kiện | Rỗng / Không hiển thị | Lỗi mạng | Lỗi nghiệp vụ / Ngoại lệ | 403 | Đang gửi / Đang xử lý | Thành công | Mã AC |
|---|---|---|---|---|---|---|---|---|---|
| **U1** Khởi động từ biểu tượng & `<head>` (**Màn hệ điều hành** + **Trang**) | Màn mở app nền trắng `#FFFFFF` + biểu tượng tâm + thanh trạng thái `#1F66D1`; vào `/` hiện khung xương `HomeScreen` như web | Mở `/` toàn màn hình không thanh địa chỉ; danh mục, giá, mức tồn lấy mới từ máy chủ; tab máy tính có favicon | Production tắt cờ cài: `<head>` không gắn tệp mô tả app, không đăng ký lớp chạy nền, mua như web thường | Tắt mạng khi mở app → chuyển ngay sang **U5** (`"Bạn đang không có mạng"`) | Trình duyệt cũ / ẩn danh không hỗ trợ lớp chạy nền → bắt lỗi im lặng, không đỏ console, mua bình thường; máy tìm kiếm (`curl`) nhận nguyên HTML tĩnh | — | — | Biểu tượng `"Cá Về (thử)"` (staging) / `"Cá Về"` (production) nằm trên màn hình chính | S1-AC1…AC9, S8-AC1…AC4 |
| **U2** Gợi ý cài trên Android (**Thanh dưới**) | Chờ sự kiện cho phép cài của trình duyệt; chưa có sự kiện thì chưa render (không chớp khung rỗng) | Thanh dưới hiện `C-03` + `[Để sau]` `[Cài]`; dời nút Zalo & Toast lên trên; không che nút mua | Lần mở thứ 1 (trừ trang đơn đã trả), đã cài, đang mở `standalone`, máy tính, đang trong 30 ngày ẩn, cờ môi trường tắt, hoặc trang cấm / có `CartBar` / `BuyBar` → ẩn hoàn toàn | Mất mạng → đang ở U5, không hiện thanh gợi ý cài | Khách huỷ ở hộp xác nhận của hệ điều hành Android → coi như bấm `"Để sau"`, ẩn thanh 30 ngày | — | Khách vừa bấm `"Cài"` đang mở hộp hệ điều hành: nút `"Cài"` tạm khoá chống bấm đúp | Khách đồng ý cài → biểu tượng lên màn hình chính, thanh biến mất vĩnh viễn trên trình duyệt đó; bấm `"Để sau"` → ẩn 30 ngày | S4-AC1…AC9 |
| **U3a** Gợi ý thêm vào màn hình chính trên iPhone (**Thanh dưới**) | — (nhận diện ở máy khách, không gọi mạng) | Safari: hiện `C-03` + `[Để sau]` `[Xem cách]`. Trình duyệt khác trên iPhone: hiện `C-06` + `[Để sau]` | Như U2 (lần mở 1 trừ đơn đã trả, đang mở từ biểu tượng `standalone`, trong 30 ngày ẩn, trang cấm / có `CartBar` / `BuyBar`, cờ tắt) | Mất mạng → đang ở U5, không hiện | Chuỗi trình duyệt iOS lạ không chắc chắn → im lặng không hiện | — | — | Bấm `"Xem cách"` → mở **U3b**; bấm `"Để sau"` → ẩn 30 ngày, chỉ ghi cờ kỹ thuật trên máy | S5-AC1, S5-AC4, S5-AC5, S5-AC7 |
| **U3b** Hướng dẫn iPhone 3 bước (**Bottom sheet** / ≥ 768 px là **Dialog**) | — (toàn bộ icon SVG nội bộ có sẵn trong gói JS, không tải ảnh mạng) | Hiện tiêu đề `C-08`, 3 bước `C-09…C-11` bằng SVG nội bộ, nút `×` `44×44`, `[Đã thêm]` và `[Để sau]`; vừa khít 360 px không cuộn ngang | Đóng (chưa bấm `"Xem cách"`) | Không ảnh hưởng khi rớt mạng giữa lúc đang đọc (không phụ thuộc tài nguyên ngoài) | Giỏ hàng đang có trên Safari không tự chuyển sang app mới cài trên iPhone (`BR-BH-32`: hành vi đúng của iOS) | — | Hiệu ứng trượt đóng `240ms` (`useModalDialog`) | Bấm `"Đã thêm"` / `"Để sau"` → đóng sheet + ẩn gợi ý 30 ngày + tiêu điểm về `#main-content`. Bấm `×` / `Esc` / nền mờ → chỉ đóng sheet + trả tiêu điểm về `"Xem cách"` | S5-AC2, S5-AC3, S5-AC6 |
| **U4** Nhắc mở bằng trình duyệt trong Zalo / Facebook (**Thanh dưới**) | — | Hiện 2 dòng `C-07` + nút `[Để sau]`; **không** có nút `"Cài"` hay `"Xem cách"`; khách vẫn đặt mua ngay trong Zalo bình thường | Chuỗi trình duyệt không nhận ra (`S6-AC2`), lần mở 1 (trừ đơn đã trả), trong 30 ngày ẩn, hoặc ở giỏ / checkout / đơn chờ tiền → không hiện | Mất mạng → U5 | Không tự ép bật ra khỏi Zalo; khách muốn mua luôn trong Zalo vẫn đi trọn luồng mua | — | — | Bấm `"Để sau"` → ẩn 30 ngày | S6-AC1…AC4 |
| **U5** Màn mất mạng (**Trang** `ErrorState` `A6-Offline` & **Popup** `C4`) | Bấm `"Thử lại"`: nút hiện `Spinner` 18 px, giữ chữ `"Thử lại"`, `aria-busy="true"` | Hiện `ErrorState` `C-13` (`"Bạn đang không có mạng"` + `"Thử lại"`), khung xương tĩnh mờ ở `/` và `/shop/`, không khung xương ở `/shop/orders/` và `/shop/checkout/`. **0 tên món, 0 giá, 0 tồn, 0 dữ liệu đơn** | Khi có mạng bình thường → không hiện | Bấm `"Thử lại"` khi vẫn mất mạng: tắt `Spinner`, giữ nguyên màn U5, không trắng trang | Mất mạng lúc bấm `"Đặt hàng"` ở `/shop/checkout/` → mở **Popup** `Dialog` `C4-NetworkError` (`C-14`), giữ chữ đã gõ trên form, **không** xếp hàng tự gửi đơn khi có mạng lại | — | Nút `"Thử lại"` khoá trong lúc kiểm tra lại mạng | Có mạng lại + bấm `"Thử lại"` → tải dữ liệu mới từ máy chủ cho đúng đường dẫn đang mở, tiêu điểm về `h1`; ở C4 gửi cùng `client_request_id` không tạo đơn đôi | S2-AC1…AC7, S8-AC3 |
| **U6** Trang đơn sau thanh toán từ app (**Trang** + **Inline banner**) | `OrderSkeleton` (`"Đang tải đơn hàng"`) khi có `lookup_token`; hoặc `PendingView` `Spinner` 36 (`"Đang chờ xác nhận thanh toán"`), tự hỏi lại mỗi 5s / 30s | - Trong app (`standalone`): hiện thẳng `D3` / `E1` như web.<br>- Ngoài trình duyệt còn `lookup_token`: hiện `D3` / `E1` + Banner `C-17` nhắc quay lại app.<br>- Ngoài trình duyệt mất `lookup_token` (iPhone): hiện Banner `C-15` / `C-16` + `LookupForm` điền sẵn mã `SO…` | Mở `/shop/orders/` trống trong app: nếu phiên có đơn vừa đặt thì gợi `C-18`, không có thì chỉ hiện `LookupForm` trống | Tra lại định kỳ ở `D3` gặp lỗi mạng tạm: giữ màn chờ, không báo đỏ; tra form lỗi mạng: Banner đỏ `"Chưa tải được đơn. Thử lại."` | - Tra sai mã/SĐT: 1 câu chung `"Không tìm thấy đơn khớp mã và số điện thoại…"`, không chỉ ô sai.<br>- `429`: `"Bạn thử lại sau ít phút."`<br>- Hết 30 phút giữ hàng: `D4` đơn tự huỷ như web.<br>- Ở `D3`: không có nút tạo đơn mới, chống trả tiền 2 lần | — | Nút `"Tra cứu"` hiện `"Đang tra cứu…"` + khoá ô `readOnly` | Tiền về → `E1` có `SuccessBanner` `"Thanh toán thành công"`, dòng thời gian GMT+7; Cache Storage / URL / console 0 dữ liệu cá nhân | S7-AC1…AC7 |
| **U7** Cập nhật bản mới & gỡ khẩn (**Ngầm — không giao diện**) | Tải bản mới ngầm ở hậu trường khi mở app | Áp dụng bản mới muộn nhất ở **lần mở thứ 2**, không bật hộp hỏi khách | Khách đang ở `/shop/cart/`, `/shop/checkout/`, trang đơn chờ tiền: **cấm tự tải lại trang** giữ nguyên form | Tải tệp mới lỗi: giữ bản vỏ hiện tại, API vẫn đi thẳng mạng | Bản gỡ khẩn từ Cá Về: tự huỷ lớp chạy nền + xoá bộ nhớ đệm ngầm ở lần mở kế tiếp, trở về web thường không cần khách thao tác | — | — | Khách luôn dùng giao diện mới nhất, không kẹt trang trắng | S3-AC1…AC6 |

8 dòng bề mặt × 8 cột trạng thái = **64 ô** (50 ô có quy tắc cụ thể, 14 ô `—`).

---

## 6. Đối chiếu đầy đủ từng tiêu chí nghiệm thu (S1–S7 và S8)

Mọi AC trong `02-stories.md` đều có bề mặt và điểm kiểm giao diện tương ứng:

| Mã AC | Bề mặt | Điểm thiết kế & kiểm chứng giao diện |
|---|---|---|
| **S1-AC1** | U1 | Tệp mô tả app `start_url: "/"`, `scope: "/"`, `display: "standalone"`; Chrome Installability sạch lỗi trên staging. |
| **S1-AC2** | U1 | Đủ biểu tượng `192×192`, `512×512`, `512×512` maskable (vùng chữ 80% tâm), `apple-touch-icon` `180×180`, `favicon`. Staging: chữ `"Cá Về"` trắng `#FFFFFF` trên nền `#0E3A73`; không có chữ `cangca`, `"Lộc"`, `"LOGO"`. |
| **S1-AC3** | U1 | `<head>` có màu chủ đề `#1F66D1` (`--accent`), thẻ toàn màn hình iPhone tên `"Cá Về"` (staging `"Cá Về (thử)"`), tab máy tính hiện `favicon`. |
| **S1-AC4** | U1 | Mở từ biểu tượng trên Android thật & iPhone thật vào `/` toàn màn hình không thanh địa chỉ; danh mục, giá, mức tồn khớp trình duyệt cùng thời điểm. |
| **S1-AC5** | U1 (`C-01`, `C-02`) | Tên dưới biểu tượng staging `"Cá Về (thử)"` (11 ký tự), production `"Cá Về"` (5 ký tự, ≤ 12); tên đầy đủ `"Cá Về — Hải sản cấp đông"`. |
| **S1-AC6** | U1 | Cờ build production mặc định tắt: không gắn tệp mô tả app, không lớp chạy nền, Shop mua bình thường. |
| **S1-AC7** | Toàn Shop | Không có màn đăng nhập hay tính năng riêng; `erp-console` không có tệp mô tả app / lớp chạy nền. |
| **S1-AC8** | U1 | Trình duyệt không hỗ trợ / ẩn danh: bắt lỗi im lặng, 0 lỗi console, mua bình thường. |
| **S1-AC9** | U1 | Yêu cầu không qua lớp chạy nền (`curl`) nhận nguyên HTML tĩnh như cũ; staging giữ `noindex`. |
| **S2-AC1** | U5 (`C-13`) | Tắt mạng mở lại app hoặc mở trang bất kỳ: hiện `ErrorState` `"Bạn đang không có mạng"` + nút `"Thử lại"`; **không** hiện tên hàng, giá, mức tồn, ảnh danh mục cũ. |
| **S2-AC2** | U5 | Bật mạng lại, bấm `"Thử lại"` → tải lại đúng trang đang mở với dữ liệu mới từ máy chủ, tiêu điểm về `h1`. |
| **S2-AC3** | U5, U6 | Đặt đơn giả, tra đơn, nhập voucher, tìm địa chỉ → Cache Storage 0 mục `/api/…`, 0 trang đơn kèm mã đơn. |
| **S2-AC4** | U5 | Sau khi đặt/tra đơn, tắt mạng vào `/shop/orders/` và `/shop/checkout/` → chỉ thấy màn mất mạng `ErrorState` (`showGhostGrid={false}`), 0 mã đơn, 0 tên/SĐT/địa chỉ. |
| **S2-AC5** | U5 (`C-14`) | Đang điền `/shop/checkout/` mất mạng bấm `"Đặt hàng"` → mở `Dialog` `C4-NetworkError` hiện có; không xếp hàng tự gửi đơn ngầm; bấm `"Thử lại"` gửi cùng `client_request_id`. |
| **S2-AC6** | U2–U4 | `localStorage` / `sessionStorage` không có tên, SĐT, địa chỉ; khoá cờ mới hoàn toàn tiếng Anh. |
| **S2-AC7** | Toàn Shop | Tab Network không phát sinh gọi tên miền ngoài Shop và API. |
| **S3-AC1** | U7 | Header `Cache-Control` cho tệp lớp chạy nền & tệp mô tả app không giữ lâu (`no-cache` / `max-age=0`). |
| **S3-AC2** | U7 | Bản Shop mới tự áp dụng muộn nhất ở lần mở thứ 2, không hộp thoại bắt khách gỡ cài lại. |
| **S3-AC3** | U7 | Đang ở `/shop/checkout/` hoặc trang đơn chờ thanh toán khi có bản mới: **cấm tự reload**, giữ nguyên chữ đã nhập và đồng hồ đơn. |
| **S3-AC4** | U7 | Bản gỡ khẩn tự huỷ lớp chạy nền + xoá bộ nhớ đệm ngầm muộn nhất lần mở thứ 2, không làm trắng trang. |
| **S3-AC5** | U7 | Lần mở đầu ngay sau deploy khi chưa sang bản mới: API vẫn đi mạng, không gãy trang do thiếu chunk cũ. |
| **S3-AC6** | Tài liệu vận hành | Runbook gỡ khẩn (do Tech Lead / FE ghi ở `02b` / `03-dev-notes.md`). |
| **S4-AC1** | U2 (`C-03`, `C-04`) | Chrome Android lần mở thứ 2 ở `/`: hiện thanh dưới `"Thêm Cá Về vào màn hình chính để lần sau đặt nhanh"` + `"Cài"` + `"Để sau"`; không hộp giữa màn, không che nút mua, 360 px không cuộn ngang. |
| **S4-AC2** | U2 | Lần mở đầu tiên vào `/`: không hiện thanh dưới. |
| **S4-AC3** | U2 | Trang đơn `/shop/orders/` sau khi **đã thanh toán xong**: hiện thanh dưới kể cả lần mở đầu tiên (khi khách chưa cài). |
| **S4-AC4** | U2 | Bấm `"Cài"` → đồng ý ở hộp Android → có biểu tượng, thanh biến mất và không hiện lại. |
| **S4-AC5** | U2 | Bấm `"Để sau"` hoặc huỷ hộp Android → ẩn 30 ngày (ngày 29 ẩn, ngày 31 hiện lại), chỉ lưu cờ + mốc ngày trên máy. |
| **S4-AC6** | U2 (mục 2.2) | Ở `/shop/cart/`, `/shop/checkout/`, trang đơn đang chờ thanh toán → không hiện thanh dưới. |
| **S4-AC7** | U2 (mục 2.1) | Đang mở trong app đã cài (`standalone`), trình duyệt không có sự kiện cài, hoặc máy tính → không bao giờ hiện. |
| **S4-AC8** | U2 | Build production tắt cờ cài → lần mở thứ 2 trên Chrome Android không hiện thanh dưới. |
| **S4-AC9** | U2 | Bấm `"Để sau"` → không phát sinh request mạng, chỉ có cờ kỹ thuật tiếng Anh trong storage. |
| **S5-AC1** | U3a (`C-03`, `C-05`) | Safari iPhone đủ điều kiện gợi ý → hiện thanh dưới `"Thêm Cá Về vào màn hình chính để lần sau đặt nhanh"` + `"Xem cách"` + `"Để sau"`. |
| **S5-AC2** | U3b (`C-08…C-12`) | Bấm `"Xem cách"` → mở `BottomSheet` 3 bước bằng SVG nội bộ (Chia sẻ → `"Thêm vào MH chính"` → `"Thêm"`), có nút `"Đã thêm"`, `"Để sau"` và nút đóng `×` `44×44`; vừa màn 360 px, đóng được bằng phím `Esc`/nút, đủ nhãn ARIA. |
| **S5-AC3** | U3b | Bấm `"Đã thêm"` hoặc `"Để sau"` trong sheet → đóng sheet và ẩn gợi ý 30 ngày. |
| **S5-AC4** | U3a (`C-06`) | iPhone mở bằng Chrome / trình duyệt khác Safari → thanh dưới hiện `"Mở bằng Safari để thêm Cá Về vào màn hình chính"` + `"Để sau"`. |
| **S5-AC5** | U3a | Đang mở Shop từ biểu tượng trên màn hình chính iPhone → không bao giờ hiện gợi ý. |
| **S5-AC6** | U1, U3b | Làm theo 3 bước trên iPhone thật (staging) → có biểu tượng `"Cá Về (thử)"`, mở toàn màn hình (giỏ Safari không tự chuyển sang app là đúng `BR-BH-32`). |
| **S5-AC7** | U3a, U3b | Ở giỏ, checkout, trang đơn chờ thanh toán → không hiện thanh dưới hay sheet. |
| **S6-AC1** | U4 (`C-07`) | Trong Zalo / Facebook / Messenger đủ điều kiện gợi ý → hiện thanh dưới `"Mở bằng trình duyệt để thêm Cá Về vào màn hình chính"` + `"Bấm ••• ở góc trên, chọn Mở bằng trình duyệt."` + `"Để sau"`, không có nút `"Cài"`. |
| **S6-AC2** | U4 (mục 2.1) | Chuỗi trình duyệt không nhận ra → im lặng không hiện gì, mua bình thường. |
| **S6-AC3** | U4 | Bấm `"Để sau"` → ẩn 30 ngày như `S4-AC5`. |
| **S6-AC4** | U4 | Trong Zalo vẫn thêm giỏ, đặt, thanh toán bình thường; không hiện dòng nhắc ở giỏ / checkout / đơn chờ tiền. |
| **S7-AC1** | U6 | App đã cài trên Android thật, trả SePay sandbox xong → về `/shop/orders/` tự hiện `"Đang chờ xác nhận thanh toán"` (`D3`) hoặc `"Thanh toán thành công"` (`E1`) không cần bấm gì. |
| **S7-AC2** | U6 (`C-17`) | Như AC1 trên iPhone thật; nếu về Safari còn mã tra đơn vẫn tự hiện trạng thái + dòng nhắc quay lại app. |
| **S7-AC3** | U6 (`C-15`, `C-16`) | Về trình duyệt khác bộ nhớ app (thiếu `lookup_token`) → điền sẵn mã đơn, hiện `Banner` giải thích ngắn + câu `"Bạn có thể quay lại app Cá Về…"` + ô nhập SĐT; chưa tra đúng thì 0 thông tin đơn/người nhận lộ ra. |
| **S7-AC4** | U6 | Đang ở trang đơn chờ tiền trong app, qua app ngân hàng quét QR rồi quay lại bị tải lại → tự dựng lại trạng thái từ `lookup_token` trong phiên, không tạo đơn mới. |
| **S7-AC5** | U6 (`C-18`) | Cổng báo chậm (`D3` đang kiểm tra), mở lại app từ biểu tượng → không có nút tạo đơn mới cho cùng giỏ; `D3` hiện rõ `"Bạn không cần chuyển khoản lại."`; nút thanh toán lại ở `D2` chỉ mở lại đúng đơn cũ; `/shop/orders/` gợi mở lại đơn vừa đặt trong phiên. |
| **S7-AC6** | U6 | Rời app quá 30 phút giữ chỗ → hiện `D4` đơn tự huỷ do hết giờ giống hệt web. |
| **S7-AC7** | U6 | Sau thanh toán kiểm Cache Storage, URL, console → 0 phản hồi trang đơn/thanh toán trong cache, URL không chứa tên/SĐT/địa chỉ, console sạch. |
| **S8-AC1…AC4** | U5, U7 | (Could) Ảnh công khai đã xem lấy nhanh từ cache (≤ 100 ảnh, ≤ 7 ngày); **khi mất mạng (`S8-AC3`) vẫn chỉ hiện U5 `ErrorState`**, không lấy ảnh đệm dựng lại danh mục/giá/tồn. |

---

## 7. Ảnh khung (Wireframe ASCII) chuẩn 360 px

Tất cả khung bên dưới thiết kế ở bề rộng **360 px** (vùng nội dung trừ lề `16 px × 2` còn **`328 px`**), không cuộn ngang, mọi nút bấm cao **`44–48 px`**.

### W1 — Biểu tượng màn hình chính & Màn mở app (Splash — S1)

```text
Biểu tượng tạm (Staging)              Màn mở app (360 × 640 px)
┌────────────────────┐        ┌────────────────────────────────────┐
│                    │        │ 09:41        Thanh trạng thái      │ ← nền #1F66D1 (--accent), chữ trắng
│      #0E3A73       │        ├────────────────────────────────────┤
│   (--brand-deep)   │        │                                    │
│    ╭──────────╮    │        │                                    │
│    │  Cá Về   │←80%│        │             #FFFFFF                │
│    ╰──────────╯ tâm│        │           (--surface)              │
│   chữ trắng 600    │        │                                    │
└────────────────────┘        │           ┌──────────┐             │
    Cá Về (thử)               │           │  Cá Về   │ 96×96 bo 20 │ ← biểu tượng trên nền trắng
  (Production: Cá Về)         │           └──────────┘             │
                              │                                    │
                              │         Cá Về (thử)                │ ← tên do HĐH vẽ (#17171C)
                              │                                    │
                              └────────────────────────────────────┘
```

### W2 — Thanh dưới gợi ý "Cài app" trên Android (360 px — S4)

```text
┌────────────────────────────────────┐ 360 px
│ [Cá Về]         📞  🧾  🛒(0)      │ ShopHeader H1 (#1F66D1)
│ [ 🔍 Tìm cá, tôm, mực…           ] │
├────────────────────────────────────┤
│ Hải sản cấp đông theo lô           │ Nội dung Trang chủ / Trang đơn đã trả
│ ┌──────────────┐  ┌──────────────┐ │
│ │ [Ảnh cá thu] │  │ [Ảnh mực lá] │ │
│ │ Cá thu khúc  │  │ Mực lá một   │ │
│ │ 185.000đ/ kg │  │ 240.000đ/ kg │ │
│ │ [ Chọn mua ] │  │ [ Chọn mua ] │ │ ← đệm đáy chừa đủ, không bị thanh dưới che
│ └──────────────┘  └──────────────┘ │
│                             (Zalo) │ ← ZaloFloatingButton (48×48) tự nổi trên thanh cài 12px
├────────────────────────────────────┤ ← border-top: 1px solid --border, shadow-bar
│ ┌──────┐ Thêm Cá Về vào màn hình   │ đệm 12×16; icon 36×36 nền #0E3A73
│ │Cá Về │ chính để lần sau đặt      │ chữ 14/500 --ink (rộng 280px, 2 dòng thoáng)
│ └──────┘ nhanh                     │
│                [ Để sau ] [  Cài ] │ ← 2 nút cao 44px, gap 8px, căn phải
├────────────────────────────────────┤
│  🏠 Trang chủ  ▦ Danh mục  🛒  🧾  │ BottomNav (64px + safe-area-inset-bottom)
└────────────────────────────────────┘
```

### W3 — Thanh dưới Safari iPhone & Bottom sheet Hướng dẫn 3 bước (360 px — S5)

```text
Thanh dưới trên Safari iPhone (U3a):
├────────────────────────────────────┤
│ ┌──────┐ Thêm Cá Về vào màn hình   │
│ │Cá Về │ chính để lần sau đặt      │
│ └──────┘ nhanh                     │
│           [ Để sau ]  [ Xem cách ] │ ← bấm "Xem cách" mở Bottom sheet dưới đây
├────────────────────────────────────┤

Bottom sheet Hướng dẫn 3 bước (U3b — 360 px):
┌────────────────────────────────────┐
│░░░░░░░░░░ Lớp phủ mờ 48% ░░░░░░░░░░│ ← chạm nền mờ hoặc phím Esc = đóng sheet
├────────────────────────────────────┤ ← bo trên 16px (--radius-sheet), nền --surface
│               ══════          [ ✕ ]│ ← thanh kéo 36×4; nút ✕ 44×44 (aria-label rõ)
│ Thêm Cá Về vào màn hình chính      │ ← h2 17/600 --ink (nhận focus đầu tiên)
│ Làm 3 bước trong Safari để lần sau │ ← 14/400 --ink-2
│ mở nhanh từ màn hình điện thoại:   │
│                                    │
│ ┌────────────────────────────────┐ │
│ │ ┌────┐ 1. Bấm nút Chia sẻ      │ │ ← ô 40×40 --accent-soft, SVG [↑] --accent-text
│ │ │ ⍐  │ Ở thanh dưới hoặc góc   │ │
│ │ └────┘ trên của Safari.        │ │
│ ├────────────────────────────────┤ │
│ │ ┌────┐ 2. Chọn “Thêm vào MH    │ │ ← ô 40×40 --accent-soft, SVG [+] trong ô vuông
│ │ │ ⊞  │ chính”                  │ │
│ │ └────┘ Kéo danh sách lên nếu   │ │
│ │        chưa thấy dòng này.     │ │
│ ├────────────────────────────────┤ │
│ │ ┌────┐ 3. Bấm “Thêm” ở góc     │ │ ← ô 40×40 --accent-soft, chữ "Thêm" 12/600
│ │ │Thêm│ trên phải               │ │
│ │ └────┘ Biểu tượng Cá Về sẽ     │ │
│ │        hiện trên màn hình chính│ │
│ └────────────────────────────────┘ │
│                                    │
│ (            Đã thêm             ) │ ← Button primary lg (48px, pill) → ẩn 30 ngày
│ [             Để sau             ] │ ← Button secondary lg (48px) → ẩn 30 ngày
└────────────────────────────────────┘ + safe-area-inset-bottom
```

### W4 — Thanh dưới trong Zalo / Facebook (S6) & Trình duyệt khác trên iPhone (S5-AC4)

```text
Biến thể U4 — Đang mở trong Zalo / Facebook / Messenger (360 px):
├────────────────────────────────────┤
│ ┌──────┐ Mở bằng trình duyệt để    │ 14/600 --ink
│ │Cá Về │ thêm Cá Về vào màn hình   │
│ └──────┘ chính                     │
│          Bấm ••• ở góc trên, chọn  │ 13/400 --ink-2 (không có nút "Cài")
│          Mở bằng trình duyệt.      │
│                         [ Để sau ] │ ← Button secondary md (44px)
├────────────────────────────────────┤

Biến thể U3a-ngoài-Safari — Chrome / trình duyệt khác trên iPhone (360 px):
├────────────────────────────────────┤
│ ┌──────┐ Mở bằng Safari để thêm    │ 14/500 --ink
│ │Cá Về │ Cá Về vào màn hình chính  │
│ └──────┘                           │
│                         [ Để sau ] │ ← Button secondary md (44px)
├────────────────────────────────────┤
```

### W5 — Màn mất mạng tái dùng `ErrorState` (360 px — S2)

```text
┌────────────────────────────────────┐ 360 px
│ ←  Cá Về                       🛒  │ ShopHeader tĩnh (56px, không lộ dữ liệu cũ)
├────────────────────────────────────┤
│ ┌────────────────────────────────┐ │ lề 16px, bo 12px (--radius-card), nền --surface
│ │            ╭──────╮            │ │
│ │            │  📵  │ 64×64      │ │ ← icon "wifi-off" 30px trên nền --surface-2
│ │            ╰──────╯            │ │
│ │     Bạn đang không có mạng     │ │ ← h2 17/600 --ink (role="alert" trên section)
│ │   Kiểm tra kết nối mạng rồi    │ │ ← 14/400 --ink-2
│ │            thử lại.            │ │
│ │         ( ↻  Thử lại )         │ │ ← Button primary pill 44px (loading khi bấm)
│ └────────────────────────────────┘ │
│                                    │
│ ┌──────────────┐  ┌──────────────┐ │ ← CHỈ hiện ở / và /shop/ (showGhostGrid=true):
│ │ ░░░░░░░░░░░░ │  │ ░░░░░░░░░░░░ │ │   ProductCardSkeleton tĩnh opacity 0.5,
│ │ ░░░░░░░░░    │  │ ░░░░░░░      │ │   aria-hidden="true", 0 tên, 0 giá, 0 tồn.
│ │ ░░░░░░       │  │ ░░░░░░       │ │   Ở /shop/orders/ và /shop/checkout/:
│ └──────────────┘  └──────────────┘ │   showGhostGrid=false (trống sạch hoàn toàn).
├────────────────────────────────────┤
│  🏠 Trang chủ  ▦ Danh mục  🛒  🧾  │ BottomNav (64px + safe-area-inset-bottom)
└────────────────────────────────────┘
```

### W6 — Trang đơn sau thanh toán trên iPhone khi rơi ra Safari mất mã phiên (360 px — S7-AC3)

```text
┌────────────────────────────────────┐ 360 px
│ ←  Tra cứu đơn hàng            🛒  │ ShopHeader H3 (56px)
├────────────────────────────────────┤
│ Tra cứu đơn hàng                   │ h1 20–24/600 --ink
│                                    │
│ ┌────────────────────────────────┐ │ Banner tone="info" live="polite" (--accent-soft)
│ │ ℹ Nhập số điện thoại để xem    │ │ ← 14/600 --accent-text
│ │   trạng thái đơn               │ │
│ │   Trình duyệt này tách riêng   │ │ ← 13/400 --ink-2
│ │   với app nên cần xác nhận lại │ │
│ │   số điện thoại đặt hàng. Bạn  │ │
│ │   không cần thanh toán lại.    │ │
│ │   Bạn có thể quay lại app Cá   │ │
│ │   Về trên màn hình chính để    │ │
│ │   xem đơn ngay.                │ │
│ └────────────────────────────────┘ │
│                                    │
│ Mã đơn                             │ 13/500 --ink-2
│ ┌────────────────────────────────┐ │
│ │ SO26121201                     │ │ ← cao 44px, font 16px, điền sẵn từ ?code=
│ └────────────────────────────────┘ │
│ Mã đơn hiện ngay sau khi bạn đặt   │ 12/500 --ink-3
│ hàng, bắt đầu bằng SO              │
│                                    │
│ Số điện thoại đặt hàng             │ 13/500 --ink-2
│ ┌────────────────────────────────┐ │
│ │ 09xx xxx xxx                   │ │ ← cao 44px, font 16px (không zoom iOS), tel
│ └────────────────────────────────┘ │
│                                    │
│ (            Tra cứu             ) │ ← Button primary lg 48px fullWidth
├────────────────────────────────────┤
│  🏠 Trang chủ  ▦ Danh mục  🛒 [🧾] │ BottomNav (tab Đơn hàng đang chọn)
└────────────────────────────────────┘
```

---

## 8. Tiêu chí truy cập (Accessibility), tương phản và chuyển động

### 8.1 Độ tương phản màu (đo theo WCAG 2.1 AA — chữ thường ≥ 4,5:1, đồ hoạ/viền ≥ 3:1)

| Thành phần | Màu chữ / icon | Màu nền | Tỉ lệ tương phản | Kết quả |
|---|---|---|---|---|
| Biểu tượng tạm `"Cá Về"` (U1, U2) | `#FFFFFF` (`--on-accent`) | `#0E3A73` (`--brand-deep`) | **11,3 : 1** | Đạt AAA |
| Thanh trạng thái & nút chính (`"Cài"`, `"Xem cách"`, `"Đã thêm"`, `"Thử lại"`) | `#FFFFFF` (`--on-accent`) | `#1F66D1` (`--accent`) | **5,4 : 1** | Đạt AA |
| Câu chính trên thanh dưới, tiêu đề sheet, tiêu đề mất mạng | `#17171C` (`--ink`) | `#FFFFFF` (`--surface`) | **17,9 : 1** | Đạt AAA |
| Câu phụ Zalo/FB, mô tả bước iPhone, nút `"Để sau"` (`ghost`) | `#4E4E58` (`--ink-2`) | `#FFFFFF` (`--surface`) | **8,2 : 1** | Đạt AAA |
| Icon SVG minh hoạ 3 bước iPhone & tiêu đề `Banner` `info` (U3b, U6) | `#1A5BC0` (`--accent-text`) | `#EBF2FE` (`--accent-soft`) | **5,5 : 1** | Đạt AA |
| Nội dung thân `Banner` `info` trên trang đơn (U6) | `#4E4E58` (`--ink-2`) | `#EBF2FE` (`--accent-soft`) | **7,2 : 1** | Đạt AAA |
| Icon `wifi-off` trong ô tròn màn mất mạng (U5) | `#686874` (`--ink-3`) | `#F4F4F6` (`--surface-2`) | **4,9 : 1** | Đạt AA (đồ hoạ ≥ 3:1) |
| Viền ô nhập mã đơn & SĐT trên `LookupForm` (U6) | `#8C8C98` (`--border-input`) | `#FFFFFF` (`--surface`) | **3,4 : 1** | Đạt AA (WCAG 1.4.11 ≥ 3:1) |

### 8.2 Tiêu điểm (Focus), bàn phím, nút đóng và trình đọc màn hình

1. **Thanh gợi ý dưới đáy (U2, U3a, U4):**
   - Dùng `<aside aria-label="Gợi ý thêm Cá Về vào màn hình chính">` — **không dùng `role="dialog"` và không cướp focus** khi xuất hiện.
   - Mọi nút (`"Để sau"`, `"Cài"`, `"Xem cách"`) là `<button type="button">` gốc, cao `44 px`, nhận `Tab` theo thứ tự DOM cuối `<main>` (trước `BottomNav`), có `:focus-visible` viền `2px solid var(--focus)` offset `2px`.
   - Khi khách bấm `"Để sau"` bằng bàn phím/VoiceOver khiến thanh biến mất: nếu `document.activeElement` đang nằm trong thanh, chuyển focus về `#main-content` để không rơi tiêu điểm.
2. **Bottom sheet Hướng dẫn iPhone 3 bước (U3b):**
   - Dùng `<dialog>` gốc + `showModal()` qua `BottomSheet` (`frontend/components/ui/Sheet.tsx:44-55`): nền trang tự `inert`, bẫy `Tab`/`Shift+Tab` bên trong, khoá cuộn nền.
   - Mở sheet: tiêu điểm đặt vào tiêu đề `h2` (`"Thêm Cá Về vào màn hình chính"`, `tabIndex={-1}`).
   - 3 bước dùng `<ol>` + `<li>` ngữ nghĩa thật; các SVG minh hoạ (`ios-share`, `plus-square`, viên chữ `"Thêm"`) và thanh kéo có `aria-hidden="true"`.
   - Nút đóng `×` hiển thị ở cả `< 768 px`, kích thước vùng chạm **`44×44 px`**, `aria-label="Đóng hướng dẫn thêm vào màn hình chính"`.
   - Hỗ trợ đủ 4 cách đóng không cần thao tác vuốt: nút `×`, phím `Escape`, chạm lớp phủ mờ (trả tiêu điểm về nút `"Xem cách"`), hoặc bấm `"Đã thêm"` / `"Để sau"` (ẩn 30 ngày, trả tiêu điểm về `#main-content`).
3. **Màn mất mạng (U5) & Trang đơn (U6):**
   - `ErrorState` có sẵn `<section role="alert">` (`ErrorState.tsx:33`); nút `"Thử lại"` khi đang kiểm tra lại mạng bật `aria-busy="true"` + `disabled`; khi tải lại thành công, tiêu điểm đặt vào `h1` của trang.
   - `Banner` nhắc quay lại app trên trang đơn dùng `live="polite"` (`role="status"`), không cướp tiêu điểm khỏi ô nhập **Số điện thoại đặt hàng** (`16 px`, `inputMode="numeric"`).
4. **Khung màn hình & chuyển động:**
   - Dùng `100dvh` (không dùng `100vh`), cộng `env(safe-area-inset-bottom)` cho thanh dưới và sheet trên iPhone tai thỏ / thanh gạt đáy.
   - Tôn trọng `prefers-reduced-motion: reduce`: tắt trượt `translateY` của thanh dưới và sheet, giữ hiện/ẩn tức thì.

---

## 9. Bàn giao cho các vai tiếp theo và Tự soát

### 9.1 Điểm cần `techlead` chốt kỹ thuật trong `02b-tech-design.md`

Không có API backend mới. UI chỉ cần `techlead` khoá tên hằng/cờ phía `frontend/` trong `02b`:
1. **Cờ môi trường lúc build** bật/tắt khả năng cài (`S1-AC6`, `S4-AC8`) và biến phân biệt tên/biểu tượng staging (`"Cá Về (thử)"`) với production (`"Cá Về"`).
2. **Tên khoá `localStorage` / `sessionStorage` tiếng Anh** cho: số phiên mở Shop, mốc giờ bấm `"Để sau"` / `"Đã thêm"` (tham số mặc định `30` ngày), và cờ `installed` (để ẩn thanh gợi ý + biết khi nào hiện `Banner` `C-17` trên Android).
3. **Danh sách mẫu chuỗi trình duyệt (User-Agent)** cho Zalo, Facebook, Messenger (`S6-AC1`) và Safari vs trình duyệt khác trên iOS (`S5-AC1`, `S5-AC4`) theo đúng thứ tự thác 9 bước ở mục 2.1.
4. **Điểm lưu ý từ code thật cho spike thanh toán (`S7`, `CheckoutScreen.tsx:296-310`):** Hiện sau khi `createOrder` thành công, `CheckoutScreen` xoá giỏ, lưu `lookup_token` vào `sessionStorage`, rồi gọi `redirectToGateway(session)` (POST sang cổng) ngay trên `/shop/checkout/` mà chưa chuyển URL của khung app sang `/shop/orders/?code=SO…`. Nếu trên điện thoại thật cổng mở trong khung trình duyệt phủ lên trên (Custom Tab / SFSafariViewController) và khách đóng khung đó quay về khung app bên dưới, cần kiểm trong spike để khung app tự chuyển sang `/shop/orders/?code=SO…` (hoặc hiện rõ nút mở đơn vừa tạo `C-18`), không kẹt ở nút `"Đang đặt…"` hay màn `"Giỏ hàng đang trống"`.
5. **Icon nội bộ cần thêm vào `frontend/components/ui/Icon.tsx`** (hoặc SVG riêng trong component hướng dẫn): `ios-share`, `plus-square`, `more-horizontal`; và mở hiển thị nút đóng `.closeBtn` trên điện thoại (`< 768 px`) cho `BottomSheet` hướng dẫn iPhone (`Sheet.module.css:58-60`).

### 9.2 Chỗ cho `mkt-brand`

- **Không chặn đợt này.** Toàn bộ câu chữ `C-01…C-18` ở mục 4 là chữ giao diện chức năng ở code (`BR-ND-21`), ngắn gọn theo `UI-RULES.md` §6.
- Việc tuỳ chọn ngoài luồng (khi Lộc chuẩn bị xong logo và tên miền thật, `01-analysis.md` §11.4–11.5): `mkt-brand` có thể soạn giúp Lộc 2–3 câu mô tả ngắn trong tệp mô tả app và câu in kèm mã QR tại vựa.

### 9.3 Câu hỏi cho Duy

- **Không có câu hỏi 🔴 chặn code.** Duy đã chốt đủ Q1–Q4 và các mặc định Q5–Q10 ngày 12/12. Riêng `S7` giữ nguyên điều kiện Duy đã chốt: nếu spike trên điện thoại thật của Tech Lead phát hiện nguy cơ khách dễ chuyển khoản hai lần mà banner/luồng ở mục 3.5 chưa chặn hết thì dừng S7, báo Duy trước khi lên thật.

### 9.4 Tự soát trước khi trình duyệt

- **Sơ đồ quy trình:** Có khối ` ```mermaid ` ngay dưới tiêu đề chính (dòng 3), nhãn tiếng Việt đời thường đặt trong ngoặc kép, không mã kỹ thuật, điểm quyết định hình thoi.
- **`UI-RULES.md` & `DESIGN.md`:** Chỉ bản sáng; dùng đúng token (`--accent` `#1F66D1`, `--brand-deep` `#0E3A73`, `--surface` `#FFFFFF`, `--accent-soft`, `--accent-text`, `--ink`, `--ink-2`); không gradient, không glow; không chữ `cangca` / `"Lộc"` / `"LOGO"`; câu chữ gọn, xưng "bạn", lỗi nói cách sửa.
- **`fixing-accessibility` & `baseline-ui` & `web-design-guidelines`:** Mọi cặp màu ≥ 4,5:1 (đồ hoạ ≥ 3:1); vùng chạm ≥ 44 px; nút icon `×` có `aria-label` rõ đối tượng; `<dialog>` gốc bẫy và trả focus; thanh dưới không cướp focus; danh sách 3 bước dùng `<ol>`; ô nhập SĐT 16 px không chặn dán; dùng `100dvh` và `safe-area-inset-bottom`; tôn trọng `prefers-reduced-motion`; 360 px không cuộn ngang.
- **Bất biến 1 & 9 (`caveve-domain`):** Không đụng giá vốn; màn mất mạng không hiện giá/tồn/tên món cũ và không hiện dữ liệu đơn; trang đơn khi thiếu mã phiên không lộ tên, SĐT, địa chỉ; không bên thứ ba, không ảnh ngoài; toàn bộ ví dụ dùng dữ liệu giả.
