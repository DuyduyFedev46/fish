# HD-3 — Nhật ký phát triển mục Câu hỏi thường gặp trong tài liệu HDSD

```mermaid
flowchart TD
  A["Đọc code danh mục Shop, bảng giá bán và hồ sơ nghiệp vụ"] --> B["Mở rộng lớp câu hỏi thường gặp theo 7 nhóm và nguồn đối chiếu"]
  B --> C["Soạn 24 câu hỏi: câu 1 có danh sách kiểm, ví dụ Ngâm tương và 2 ảnh ERP"]
  C --> D["Gắn neo #faq, thêm mục 7.3 vào Mục lục và thanh nhảy nhóm"]
  D --> E["Dựng trọn bộ HTML và PDF ra thư mục tạm, kiểm 360 px và 1280 px"]
  E --> F{"Cổng kiểm chứng và QA đạt?"}
  F -- "Vòng 1 góp ý câu 15, nguồn BR và nhãn nút" --> H["Sửa hành vi câu 15, tách đúng nguồn hồ sơ/code và nhãn màn hình"]
  H --> E
  F -- "Đạt" --> G["Commit trên nhánh worker, bàn giao điều phối viên và QA"]
```

## 1. Đã thực hiện (`fe-dev` — HD-3)

### 1.1. Mở rộng mô hình dữ liệu và 24 câu hỏi thường gặp theo 7 nhóm (`scripts/guide_doc/chapters.py`)
- Bổ sung lớp `FaqFigure` (`rel_image`, `alt`, `caption`) và mở rộng `FaqItem` (`question`, `answer`, `group`, `checklist`, `example`, `source`, `figures`) cùng hằng `FAQ_GROUPS` gồm đúng **7 nhóm chủ đề** theo `HD-3-AC1`:
  1. **Mặt hàng và hiện trên web** (Câu 1 – Câu 4)
  2. **Giá, khuyến mãi, Hot deal, mã giảm giá** (Câu 5 – Câu 8)
  3. **Đơn và thanh toán** (Câu 9 – Câu 12)
  4. **Gọi xác nhận và giao hàng** (Câu 13 – Câu 15)
  5. **Kho, lô, kiểm kê, hàng hoàn** (Câu 16 – Câu 19)
  6. **Nhân sự, đăng nhập, phân quyền** (Câu 20 – Câu 22)
  7. **Cài app và tài liệu** (Câu 23 – Câu 24)
- **Giữ đủ 8 câu cũ** và đánh số lại theo nhóm tương ứng:
  - Câu cũ #1 (tiền chuyển quên mã / sau 30 phút giữ chỗ) → **Câu 9** (Đơn và thanh toán)
  - Câu cũ #2 (Hot deal ẩn giá gạch và `%` giảm do quy tắc 7 ngày) → **Câu 5** (Giá, khuyến mãi, Hot deal, mã giảm giá)
  - Câu cũ #3 (gia hạn kỳ Hot deal đang chạy không mất giá gạch) → **Câu 6** (Giá, khuyến mãi, Hot deal, mã giảm giá)
  - Câu cũ #4 (nhân viên kho không tự duyệt phiếu kiểm kê của mình) → **Câu 17** (Kho, lô, kiểm kê, hàng hoàn)
  - Câu cũ #5 (khách báo huỷ đơn khi phiếu đang trên đường giao) → **Câu 13** (Gọi xác nhận và giao hàng)
  - Câu cũ #6 (kho còn 0,4 kg cá thu mà Shop báo Hết hàng) → **Câu 2** (Mặt hàng và hiện trên web)
  - Câu cũ #7 (nhân viên quên mật khẩu / nghỉ việc) → **Câu 20** (Nhân sự, đăng nhập, phân quyền)
  - Câu cũ #8 (ba điều kiện bắt buộc để Chốt lô) → **Câu 19** (Kho, lô, kiểm kê, hàng hoàn)
- **Câu 1 (`HD-3-AC2` & `HD-3-AC4`):** *"1. Vì sao món hoặc nhóm hàng không hiện trên web?"*
  - Trình bày bằng danh sách kiểm 4 điều kiện khớp chính xác code `ShopCatalogView` và `selling_prices` / `_list_rate_on`, mỗi điều kiện kèm hướng dẫn thao tác sửa từng bước theo đúng nhãn màn hình ERP (`Danh mục & giá` → `Mặt hàng` / `Nhóm hàng`, nút `…` → `Hiện lại trên Shop`, `Đặt giá mới` với lưu ý ô `Áp dụng từ` mặc định là ngày mai, `Đổi trạng thái bán` → `Sắp có`).
  - Có hộp **Ví dụ thực tế** cho nhóm **Ngâm tương**: món chưa hoàn tất hồ sơ tự công bố nên để trạng thái **Sắp có** để món hiện nhãn `Sắp có` (ẩn giá, ẩn nút giỏ, chặn đặt đơn) và giữ nhóm `Ngâm tương` hiển thị trên Shop.
  - Đính kèm **2 ảnh chụp màn hình ERP** tái sử dụng từ kịch bản `e4_catalog_prices` (`img/ch1/1_4-step-08.png` — chi tiết mặt hàng và `img/ch1/1_4-step-09.png` — hộp thoại `Đặt giá mới` với ô `Áp dụng từ`), không cần thêm bước chụp mới vào `scripts/guide_video/sessions/`.
- **Nguồn đối chiếu (`HD-3-AC3`):** cả 24/24 câu đều có trường `source` ghi rõ mã `BR-*` / `SR-*` trong `doc/business-process-spec.md`, mục chốt trong `doc/decisions.md`, hồ sơ tính năng đã duyệt trong `doc/features/` hoặc đường dẫn tệp mã nguồn hệ thống.

### 1.2. Đổi tên mục 7.3, gắn neo `id="faq"`, bổ sung vào Mục lục và chống tràn ngang 360 px (`scripts/guide_doc/render_doc.py`)
- Đổi tiêu đề mục 7.3 thành **`7.3. Câu hỏi thường gặp`** và gắn neo duy nhất `id="faq"` trên thẻ `<section class="faq-section" id="faq">` để mở thẳng `/guide/#faq`.
- Cập nhật phần dựng **Mục lục** (`#toc`) cho Chương 7 (Phụ lục): liệt kê các tiểu mục `7.1a`, `7.1b`, `7.2` và `7.3 Câu hỏi thường gặp` (`href="#faq"`, hiển thị `24 câu · 7 nhóm`), kèm thanh chip nhảy nhanh tới 7 nhóm (`#faq-group-1` .. `#faq-group-7`) ngay đầu mục 7.3.
- Tuân thủ thứ bậc thẻ tiêu đề a11y không nhảy cấp (`h2` Phụ lục → `h3` 7.3. Câu hỏi thường gặp → `h4` Nhóm 1..7 → `h5` từng câu hỏi), thêm `:focus-visible` cho liên kết và đặt `scroll-behavior: auto` để mở `/guide/#faq` nhảy tức thời tới đúng vị trí (`rectTop = 16 px`) trên trang tài liệu dài mà không nháy vùng trắng.
- Thêm `min-width: 0; overflow-wrap: anywhere;` cho `.faq-item` để các đường dẫn tệp nguồn dài tự xuống dòng gọn trên khung điện thoại `360 px` (`scrollWidth == 360 == innerWidth`), đồng thời tách `break-inside: auto` khi in PDF A4 cho thẻ có danh sách kiểm/ảnh minh hoạ (`.faq-item.has-detail`) để không để trống nửa trang A4 trước Câu 1.

## 2. Giả định & tuân thủ ràng buộc

- Không có giả định nghiệp vụ tự suy diễn: mọi điều kiện và con số đều đọc trực tiếp từ code hiện hành và hồ sơ đã duyệt.
- **Không** đề cập tới tính năng tạm ngưng nhận đơn hay giữ đơn chuyển thiếu quá giờ (`OS-1`/`OS-2` đang phát triển, chưa lên); giữ nguyên quy tắc giữ chỗ **30 phút** (`SALES_ORDER_TTL_MINUTES = 30`) và luồng đưa khoản tiền lệch/về muộn vào `Hàng chờ thanh toán` như code hiện tại.
- Chỉ xuất bản dựng kiểm thử ra `/tmp/cave-hdsd-hd3` (`HDSD-Ca-Ve.html`, `HDSD-Ca-Ve.pdf`, `img/**`); **không** ghi đè `~/Documents/CaVe-HDSD` và **không** commit ảnh/HTML/PDF xuất vào git.
- Toàn bộ nội dung chữ và ảnh chụp chỉ dùng dữ liệu giả; đã quét sạch cả danh sách chuỗi cấm của cổng kiểm chứng lẫn danh sách mở rộng (`run.app`, `web.app`, `staging`, `production`, `localhost`, `127.0.0.1`, `[QA]`, `legal-vn`, `Lộc xác nhận`, `TODO`, `FIXME`, `FIRST_ORDER`, `GENERAL`, `password`, `Bearer`, `api_key`, `secret`, `cave_erp_token`, `QaVideoPass`, URL ngoài).

## 3. API ngoài và mã nguồn đã đọc / đối chiếu (`file:line`)

### 3.1. Mã nguồn bắt buộc đọc cho Câu 1 (`HD-3-AC2`)
- `backend/apps/catalog/items/shop_api.py:162-206` — `ShopCatalogView.get`: lọc `Item.objects.filter(is_active=True)` (dòng `168-172`), tính giá bán qua `selling_prices(active_items, now=now)` (dòng `173`), điều kiện hiển thị món `is_coming_soon = item.sale_status == Item.SaleStatus.COMING_SOON` và `if selling is None and not is_coming_soon: continue` (dòng `179-182`), tính `stock_level(item)` không loại món hết tồn khỏi danh sách (dòng `183`), cộng đếm `direct_counts[group.pk]` cho nhóm có món hiện (dòng `188`).
- `backend/apps/catalog/items/shop_api.py:34-55` — `_resolve_root_group`: gom nhóm con cấp 2 về nhóm cha cấp 1.
- `backend/apps/catalog/items/shop_api.py:85-113` — `_item_public`: trả `price=None`, `availability="coming_soon"` cho món `Sắp có`; `image=None` khi chưa tải ảnh (không ẩn món, `BR-DM-09`).
- `backend/apps/catalog/items/shop_api.py:120-159` — `_build_group_tree`: bỏ qua nhóm có `count <= 0` (dòng `128-129`), nhóm cha hiện khi `root_total = direct_counts.get(root.pk, 0) + sum(direct_counts[child.pk] ...) > 0` (dòng `137-149`), nhóm con hiện khi `direct_counts[child.pk] > 0` (dòng `150-158`).
- `backend/apps/catalog/pricing/selling.py:32-37` — `_list_rate_on`: lấy dòng `ItemPrice` thoả `row.valid_from <= on_date and (row.valid_upto is None or row.valid_upto >= on_date)`.
- `backend/apps/catalog/pricing/selling.py:86-148` — `selling_prices`: lấy ngày hiệu lực theo giờ Việt Nam `today = timezone.localdate(current_now)` (dòng `93`), bỏ qua món `COMING_SOON` (dòng `97-101`), gọi `_list_rate_on(price_rows, today)` (dòng `118`), trả `None` nếu chưa có giá hoặc giá chưa tới ngày `valid_from`.
- `backend/apps/catalog/pricing/selling.py:48-83` — `_compare_at_for` và `_discount_percent_for`: điều kiện hiện giá gạch 7 ngày (`PROMOTION_COMPARE_AT_DAYS`) và làm tròn xuống `%` giảm (`ROUND_DOWN`) dùng cho Câu 5.

### 3.2. Các tệp mã nguồn & giao diện ERP khác đã đọc để đối chiếu câu trả lời FAQ
- `backend/apps/catalog/items/services.py:35-46, 67-71, 88-103` — `sellable_qty`, `qty_rule`, `stock_level` (ngưỡng tối thiểu `0,5 kg`, đuôi lô `< 0,5 kg` hoặc combo `< 1` trả `"out"`).
- `backend/apps/catalog/items/public_text.py:28-39, 43-83` — `public_text_error`, `ALWAYS_BANNED_CLAIMS`, `COMING_SOON_BANNED_CLAIMS`, `public_claim_error`.
- `backend/apps/catalog/models/items.py:12-107` — `ItemGroup`, `Item`, `Item.SaleStatus` (`ON_SALE` / `COMING_SOON`).
- `backend/apps/catalog/models/pricing.py:28-135` — `ItemPrice`, `PricingRule`.
- `backend/apps/sales/orders/services.py:94-139` — `_best_pricing_rule` (chọn duy nhất 1 ưu đãi có lợi nhất).
- `backend/apps/delivery/confirmation/services.py:64-97` — `claim_task` (giữ đơn 5 phút chống gọi trùng).
- `backend/apps/accounts/auth/authentication.py:31-36, 54-67, 91-94` — chặn bắt đổi mật khẩu tạm lần đầu, chặn tài khoản chưa xếp nhóm (`AUTH_NO_ROLE`), hết hạn token `AUTH_TOKEN_TTL_HOURS`.
- `backend/apps/accounts/auth/api.py:33-81` — `LoginTokenView` (cấp token mới, thu hồi phiên cũ — mỗi tài khoản giữ 1 phiên), `LogoutView`.
- `backend/config/settings.py:205, 276, 279, 281, 348, 354, 355, 411-433` — các tham số `AUTH_TOKEN_TTL_HOURS=12`, `BATCH_NEAR_EXPIRY_DAYS=14`, `SALES_ORDER_TTL_MINUTES=30`, `COLD_CHAIN_MAX_HOURS=6`, `CONFIRMATION_MAX_UNREACHABLE_ATTEMPTS=3`, `DELIVERY_PII_RECENT_DAYS=7`, `CONFIRMATION_CLAIM_MINUTES=5`, `SHOP_MIN_QTY_KG=0.5`, trần đặt đơn trực tuyến và trần giảm giá `50%`.
- `erp-console/features/catalog/components/ItemDetailScreen.tsx:149-176, 297-309, 487-603` — menu `…` (`Ẩn khỏi Shop` / `Hiện lại trên Shop`), nút `Đổi trạng thái bán` / `Mở bán mặt hàng` và hộp thoại `SaleStatusModal`.
- `erp-console/features/catalog/components/ItemForm.tsx:170-243` — form `Thêm mặt hàng` / `Thêm combo` (công tắc `Đang kinh doanh`, ô `Trạng thái bán`, chưa có ô giá bán trên form tạo).
- `erp-console/features/catalog/components/SetPriceModal.tsx:43-50, 168-171` & `erp-console/features/catalog/catalogModel.ts:105-117` — hộp `Đặt giá mới` mặc định `validFrom: tomorrowOf(today)` và cho phép chọn từ `today` trở đi.
- `erp-console/shared/lib/nav.ts:563-595` — hằng `GUIDE_URL = "/guide/"`, `GUIDE_LABEL = "Hướng dẫn sử dụng"` và danh sách menu gọn `ACTIVE_NAV_KEYS`.
- `scripts/guide_video/sessions/e4_catalog_prices.py:44-53` — bước 8 và bước 9 sinh hai ảnh `img/ch1/1_4-step-08.png` và `img/ch1/1_4-step-09.png`.

### 3.3. API thư viện chuẩn Python gọi trong phần code sửa đổi
- `dataclasses.dataclass` — `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/dataclasses.py:1202`
- `dataclasses.field` — `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/dataclasses.py:368`
- `html.escape` — `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/html/__init__.py:12`
- `re.match` — `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/re/__init__.py:163`
- `pathlib.Path.is_file` — `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/pathlib.py:1261`

## 4. Kết quả Cổng kiểm chứng (20 dòng cuối từng lệnh)

### 4.1. `python3 scripts/guide_doc/render_doc.py --ports 84 --output-dir /tmp/cave-hdsd-hd3` (exit `0`)
```text
[capture] Đang chụp E14 — Cài ứng dụng Cá Về Quản lý (ERP) (1440x900)...
[capture] Đang chụp E2 — Nhập lô tại cảng (Mua hàng) (1440x900)...
[capture] Đang chụp E3 — Kho & lô, kiểm kê, hàng hoàn (1440x900)...
[capture] Đang chụp E12 — Đặt giá khuyến mãi và Hot deal (1440x900)...
[capture] Đang chụp S6 — Xem mục Hot deal và giá khuyến mãi (390x844)...
[capture] Đang chụp S1 — Xem hàng và tìm món (390x844)...
[capture] Đang chụp S2 — Đặt hàng và thanh toán (390x844)...
[capture] Đang chụp S3 — Tra cứu đơn (390x844)...
[capture] Đang chụp S4 — Cài app Cá Về lên điện thoại (390x844)...
[capture] Đang chụp S5 — Chính sách, Góc bếp, liên hệ (390x844)...
[capture] Đang chụp E6 — Đơn & tiền (1440x900)...
[capture] Đang chụp E7 — Gọi xác nhận đơn (1440x900)...
[capture] Đang chụp E8 — Giao hàng: phân việc, in tem, quét mã tem (1440x900)...
[capture] Đang chụp E8B — Việc giao của tôi trên điện thoại (390x844)...
[capture] Đang chụp E9 — Hoàn tiền chờ chuyển (1440x900)...
[capture] Đang chụp E10 — Khách hàng (1440x900)...
[capture] Đang chụp E15 — Báo cáo giá vốn và lãi lỗ (1440x900)...
[mermaid] Đang dựng 9 sơ đồ luồng sang inline SVG...
[doc] Đã ghi HTML offline: /private/tmp/cave-hdsd-hd3/HDSD-Ca-Ve.html
[doc] Đang xuất PDF khổ A4: /private/tmp/cave-hdsd-hd3/HDSD-Ca-Ve.pdf...
[done] Hoàn tất trong 325.8s · Số chương: 8 · Số ảnh: 381 · HTML: /private/tmp/cave-hdsd-hd3/HDSD-Ca-Ve.html · PDF: /private/tmp/cave-hdsd-hd3/HDSD-Ca-Ve.pdf (59.9 MB)
```

### 4.2. `grep -c 'id="faq"' /tmp/cave-hdsd-hd3/HDSD-Ca-Ve.html` (exit `0`)
```text
1
```

### 4.3. `! grep -nE 'run\.app|web\.app|cave_erp_token|QaVideoPass' /tmp/cave-hdsd-hd3/HDSD-Ca-Ve.html` (exit `0`)
```text
(0 dòng khớp — exit 0)
```

### 4.4. `python3 scripts/check_naming.py` (exit `0`)
```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemGroupModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
```

### 4.5. Kiểm bổ sung bằng Playwright trên `/tmp/cave-hdsd-hd3/HDSD-Ca-Ve.html#faq` và PDF
- Mở thẳng `HDSD-Ca-Ve.html#faq` ở `1280×900` và `360×800`: nhảy tức thời tới `#faq` (`rectTop = 16 px`), tiêu đề `7.3. Câu hỏi thường gặp`, mục lục `#toc` có liên kết `7.3 Câu hỏi thường gặp` (`24 câu · 7 nhóm`), đủ `24` thẻ `.faq-item` trong `7` `.faq-group`, cả `2` ảnh ERP của Câu 1 nạp hoàn tất (`1440×900`), không lỗi console, không cuộn ngang ở `360 px` (`scrollWidth = 360 = innerWidth`).
- Tệp PDF `/tmp/cave-hdsd-hd3/HDSD-Ca-Ve.pdf`: **240 trang A4** (`59,9 MB`), `0` ảnh gãy.

## 5. Việc còn lại & câu hỏi mở

- **Việc còn lại (của điều phối viên sau khi QA đạt, theo `HD-3-AC5`):** dựng/chép bản xuất chính thức vào `~/Documents/CaVe-HDSD/` và đăng lại `/guide/` bằng `scripts/guide_doc/publish_guide.py` (lên staging trước, Duy duyệt rồi mới lên production).
- **Câu hỏi 🔴:** Không có.

---

## 6. Sửa theo phản hồi QA — Vòng 2 (`scripts/guide_doc/chapters.py`)

### 6.1. Các hạng mục đã chỉnh
1. **Câu 15 (hành vi ẩn/hiện SĐT trên màn giao hàng):** nói rõ trên thẻ danh sách ở màn **Việc giao của tôi** (`erp-console/features/deliveries/components/MyDeliveriesScreen.tsx:52`, `backend/apps/delivery/serializers.py:223-227`) số điện thoại và nút `Gọi khách` ẩn khi phiếu còn ở `Chờ lấy hàng` (chỉ hiện ngay trên thẻ khi `Đang giao` hoặc `Giao thất bại`), còn khi mở **màn chi tiết phiếu giao** (`erp-console/features/deliveries/components/DeliveryDetailScreen.tsx:388-400`, `backend/apps/delivery/serializers.py:229-241`, `backend/apps/delivery/pii_scope.py:5-10`) thì người có quyền trong phạm vi vẫn thấy số điện thoại trong suốt thời gian phiếu chưa kết thúc và trong cửa sổ `7` ngày kể từ ngày hoàn tất/huỷ (`SR-PII-02` tại `doc/features/2026-10-01-pham-vi-du-lieu-khach/02-stories.md:29`, `DELIVERY_PII_RECENT_DAYS` tại `backend/config/settings.py:354`); tem giấy vẫn chỉ in 4 số cuối (`backend/apps/delivery/labels/services.py:5`).
2. **Tách đúng nguồn các mã `BR-*` chưa nằm trong `doc/business-process-spec.md` (Câu 1, 3, 5, 6, 7, 20):**
   - **Câu 1:** giữ `BR-DM-02, BR-BH-23 (doc/business-process-spec.md)`; tách `BR-DM-09` về `doc/features/2026-09-26-anh-mat-hang/01-analysis.md:99,128` và `BR-DM-34, BR-DM-35` về `doc/features/2026-12-12-shop-category-rename/01-analysis.md:215-216` (kèm `02-stories.md` CR-2, CR-11).
   - **Câu 3:** giữ `BR-DM-25 (doc/business-process-spec.md)`; tách `BR-DM-36` về `doc/features/2026-12-12-shop-category-rename/01-analysis.md:136,155,217` (kèm `02-stories.md` L9, CR-1-AC10, CR-11-AC8 và `backend/apps/catalog/items/public_text.py:28-83`).
   - **Câu 5:** dẫn `BR-DM-38` về `doc/features/2026-12-12-shop-category-rename/01-analysis.md:219` và `02-stories.md` (L4, L5, CR-7-AC4, CR-7-AC5), kèm `backend/apps/catalog/pricing/selling.py:48-83` và `backend/config/settings.py:431`.
   - **Câu 6:** dẫn `BR-DM-44` về `doc/features/2026-12-12-shop-category-rename/01-analysis.md:225` và `02-stories.md` (L7, CR-5-AC11, CR-5-AC12, CR-5-AC14), kèm `backend/apps/catalog/promotions/services.py:360-379,521-567`.
   - **Câu 7:** giữ `BR-DM-08, BR-DM-17, BR-DM-18, BR-DM-21 (doc/business-process-spec.md)`; tách `BR-DM-40` về `doc/features/2026-12-12-shop-category-rename/01-analysis.md:221` và `02-stories.md` (L6, CR-9), kèm `backend/apps/sales/orders/discount_cap.py:19-28` (`cap_order_discount`) và `backend/config/settings.py:433`.
   - **Câu 20:** giữ `BR-PQ-01, BR-PQ-02 (doc/business-process-spec.md)`; tách quy tắc `BR-PQ-19` về `backend/apps/accounts/auth/authentication.py:1-36`, `backend/config/settings.py:81`, `backend/apps/accounts/staff/services.py:174,272,306-318` và `erp-console/features/staff/messages.ts:59-60`.
3. **Câu 13:** bỏ `BR-GH-04` và hồ sơ `doc/features/2026-10-01-huy-don-dang-giao/` (còn ở trạng thái chờ duyệt); dẫn đúng hành vi chặn huỷ đơn khi phiếu đang `Đang giao` (mã lỗi `BR-GH-07`) tại `backend/apps/sales/orders/services.py:795-799` cùng `BR-GH-24, BR-HT-05, BR-HV-01, BR-HV-02 (doc/business-process-spec.md)`.
4. **Câu 9:** bỏ `BR-BH-03` khỏi nguồn (do `doc/business-process-spec.md` vừa cập nhật theo OS-2 chưa lên); dẫn trực tiếp `SALES_ORDER_TTL_MINUTES` tại `backend/config/settings.py:279` và `cancel_unpaid_expired` tại `backend/apps/sales/orders/services.py:576-577,686-712` cùng `BR-BH-04, BR-TT-04, BR-TT-05, BR-TT-07, BR-TT-18 (doc/business-process-spec.md)`. Nội dung giữ đúng 30 phút giữ hàng và tự huỷ khi hết giờ.
5. **Chuẩn hoá nhãn giao diện thực tế (Câu 11, 13, 18, 20, 23):**
   - **Câu 11:** `"Thanh toán tiếp"` → `"Thanh toán (hoặc Thanh toán lại)"` (`frontend/features/checkout/components/PaymentView.tsx:132`).
   - **Câu 13 & Câu 18:** `"Tái nhập kho"` / `"Huỷ bỏ ghi lỗ"` → `"Tái nhập vào lô"` / `"Huỷ hàng, ghi lỗ"` (`erp-console/features/returns/messages.ts:53-54`, `erp-console/shared/lib/enums.ts:173-174`, `erp-console/features/returns/mock.ts:302`).
   - **Câu 20:** `"Đặt lại mật khẩu tạm"` → `"bấm nút … (Thao tác khác) → Đặt lại mật khẩu"` (`erp-console/features/staff/messages.ts:59-60`, `erp-console/features/staff/components/StaffDetailScreen.tsx:101-112`).
   - **Câu 23:** `"Thêm vào MH chính"` → `"Thêm vào màn hình chính"` (`erp-console/features/install-prompt/InstallAppScreen.tsx:274`, `erp-console/features/install-prompt/IosInstallGuide.tsx:99`).

### 6.2. Kết quả Cổng kiểm chứng Vòng 2 (20 dòng cuối từng lệnh)

#### `python3 scripts/guide_doc/render_doc.py --ports 84 --output-dir /tmp/cave-hdsd-hd3` (exit `0`)
```text
[capture] Đang chụp E14 — Cài ứng dụng Cá Về Quản lý (ERP) (1440x900)...
[capture] Đang chụp E2 — Nhập lô tại cảng (Mua hàng) (1440x900)...
[capture] Đang chụp E3 — Kho & lô, kiểm kê, hàng hoàn (1440x900)...
[capture] Đang chụp E12 — Đặt giá khuyến mãi và Hot deal (1440x900)...
[capture] Đang chụp S6 — Xem mục Hot deal và giá khuyến mãi (390x844)...
[capture] Đang chụp S1 — Xem hàng và tìm món (390x844)...
[capture] Đang chụp S2 — Đặt hàng và thanh toán (390x844)...
[capture] Đang chụp S3 — Tra cứu đơn (390x844)...
[capture] Đang chụp S4 — Cài app Cá Về lên điện thoại (390x844)...
[capture] Đang chụp S5 — Chính sách, Góc bếp, liên hệ (390x844)...
[capture] Đang chụp E6 — Đơn & tiền (1440x900)...
[capture] Đang chụp E7 — Gọi xác nhận đơn (1440x900)...
[capture] Đang chụp E8 — Giao hàng: phân việc, in tem, quét mã tem (1440x900)...
[capture] Đang chụp E8B — Việc giao của tôi trên điện thoại (390x844)...
[capture] Đang chụp E9 — Hoàn tiền chờ chuyển (1440x900)...
[capture] Đang chụp E10 — Khách hàng (1440x900)...
[capture] Đang chụp E15 — Báo cáo giá vốn và lãi lỗ (1440x900)...
[mermaid] Đang dựng 9 sơ đồ luồng sang inline SVG...
[doc] Đã ghi HTML offline: /private/tmp/cave-hdsd-hd3/HDSD-Ca-Ve.html
[doc] Đang xuất PDF khổ A4: /private/tmp/cave-hdsd-hd3/HDSD-Ca-Ve.pdf...
[done] Hoàn tất trong 304.2s · Số chương: 8 · Số ảnh: 381 · HTML: /private/tmp/cave-hdsd-hd3/HDSD-Ca-Ve.html · PDF: /private/tmp/cave-hdsd-hd3/HDSD-Ca-Ve.pdf (59.86 MB)
```

#### `grep -c 'id="faq"' /tmp/cave-hdsd-hd3/HDSD-Ca-Ve.html` (exit `0`)
```text
1
```

#### `! grep -nE 'run\.app|web\.app|cave_erp_token|QaVideoPass' /tmp/cave-hdsd-hd3/HDSD-Ca-Ve.html` (exit `0`)
```text
(0 dòng khớp — exit 0; quét mở rộng không có chuỗi môi trường/nháp/khoá bí mật)
```

#### `python3 scripts/check_naming.py` (exit `0`)
```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemGroupModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
```

#### Kiểm lại Playwright `360×800` & `1280×900` và PDF Vòng 2
- `1280×900`: `rectTop = 16`, `scrollWidth = 1280 = innerWidth`, `24` câu / `7` nhóm, `2` ảnh ERP nạp đủ (`imgsOk = True`).
- `360×800`: `rectTop = 16`, `scrollWidth = 360 = innerWidth`, không cuộn ngang, `imgsOk = True`.
- PDF `/tmp/cave-hdsd-hd3/HDSD-Ca-Ve.pdf`: **240 trang A4** (`59,86 MB`).
