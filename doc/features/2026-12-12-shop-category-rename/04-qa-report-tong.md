# QA tổng — Danh mục Shop mới (CR-1…CR-13) + Cài trang quản lý thành app (EI-1) · trên staging · 24/12/2026

```mermaid
flowchart TD
  A["Kiểm Shop staging trên 4 máy: 360, iPhone 13, Pixel 7, máy tính"] --> B["Gọi thẳng API công khai: khoá, món Sắp có, số hũ lẻ"]
  B --> C["Kiểm ERP staging bằng tài khoản Chủ thử"]
  C --> D["Chạy lại e2e Shop và ERP, test backend trên máy"]
  D --> E["Quét rò giá vốn theo từng nhóm người dùng"]
  E --> F{"Có lỗi chặn?"}
  F -- "không" --> G["APPROVED, điều phối xin lên thật"]
  F -- "có" --> H["REJECTED, giao lại dev"]
```

## Kết luận: APPROVED — không lỗi chặn; Shop và ERP staging đúng ở cả 4 máy, không rò giá vốn hay dữ liệu khách.

Có 2 điều kiện lên thật (không phải lỗi code, xem mục "Lưu ý trước production"): câu chữ CMS của CR-12 chưa nạp vào staging,
và khi lên thật phải dựng lại cây, món, kỳ khuyến mãi bằng tài khoản Chủ (CR-13-AC9, AC10).

Vai: `qa-tester` chế độ QA tổng (`claude-opus-5-5`). Nền: main `ec8f998`, nhánh worktree `DuyduyFedev46/claude-cr-qa-tong`.
Staging: Shop `cangca-loc-staging.web.app`, ERP `cangca-erp-staging.web.app` (bật cờ cài app bản thử), API image `api:v34`.
Ảnh lưu ở thư mục tạm `/tmp/qa-tong-cr/shots/{shop,erp}/`, không commit. Script tạm để ở `/tmp/qa-tong-cr/`.
Dữ liệu khách trong mọi ca đều là dữ liệu giả ("Khách QA Giả", SĐT `09000000xx`, "Đường Thử QA").

## Tổng

| Nhóm ca | Số ca | ✅ | ❌ | ⏸ |
|---|---|---|---|---|
| Shop staging, Playwright (360 · iPhone 13 · Pixel 7 · 1280) | 141 | 141 | 0 | — |
| ERP staging, Playwright (1280 · 360 · iPhone 13 · Pixel 7), tài khoản `qa_owner_staging` | 87 | 85 | 0 | 2 |
| API staging gọi thẳng (khoá công khai, 405, Sắp có, số hũ lẻ, `PRICE_CHANGED`, kiểm mã) | 12 | 12 | 0 | — |
| Quét rò giá vốn và phân quyền theo token từng Group (backend thật trên máy) | 86 | 86 | 0 | — |
| e2e `general_rules` (local, backend thật) | 225 | 224 | 0 | 1 |
| e2e `full_flow` (local, backend thật) | 192 | 192 | 0 | 0 |
| Test backend `manage.py test --parallel 1` | 4342 | 4342 | 0 | (19 skip sẵn có) |

Trên ERP có 4 ca "cảnh báo dưới giá vốn" lần đầu đỏ **vì script của QA** chưa điền ngày, nên form chưa gọi xem trước. Sửa
script rồi chạy lại ở 1280 và 360 thì đạt. Không phải lỗi sản phẩm. Ca này ở iPhone 13 và Pixel 7 không chạy lại (để tránh thêm lượt
đăng nhập, xem N3) nên ghi ⏸; màn này giống nhau theo bề rộng, 360 đã đạt.

## Kết quả theo thiết bị (staging)

| Thiết bị | Shop | ERP |
|---|---|---|
| 360 px (Android giả lập) | 28/28 | 20/20 + 1 ca chạy lại đạt |
| iPhone 13 (390 px, Safari giả lập) | 28/28 | 20/20 + 1 ⏸ |
| Pixel 7 (412 px) | 28/28 | 21/21 (gồm Đăng xuất) + 1 ⏸ |
| Máy tính 1280 px | 27/27 + 30/30 (lần có đặt đơn thử) | 19/19 + 1 ca chạy lại đạt |
| Lần chạy lại ERP: xem trước khuyến mãi (1280, 360), chỉ gọi preview, Đăng xuất | — | 5/5 |

Shop máy tính: lần chạy 4 máy dừng ở bước đặt đơn vì script đọc phản hồi sai (27 ca đã đạt trước đó); chạy lại riêng máy tính với bước
đặt đơn thử được 30/30.

## Theo AC

Ký hiệu nguồn: **STG** = Playwright/API trên staging (lần này) · **E2E** = `run_shop_e2e.py` local (lần này) · **BE** = test backend
(lần này, `Ran 4342 … OK`) · **SCAN** = quét token từng Group trên backend local (lần này) · **ERP-UT** = test đơn vị ERP (điều phối viên
chạy 1490 test, QA lô EI-1 chạy lại).

### CR-1 — Cây danh mục hai cấp trong ERP

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| AC1, AC2, AC4 | ✅ | BE (`test_item_group_tree`); STG API: `tuoi-song` cấp 1 thứ tự 1, `ca` giữ slug dưới Tươi sống, mô tả Tươi sống đúng câu |
| AC3 | ✅ | STG ERP 4 máy: Tươi sống › Combo, Cá, Hải sản thụt lề, rồi Cấp đông, Ngâm tương; ảnh `erp/04-groups-*.png` |
| AC5…AC11 | ✅ | BE + ERP-UT (cấp 3, cấp 3 ngược, vòng, trùng tên, "Hot deal", chữ công khai, thứ tự/độ dài) |
| AC12 | ✅ | BE (AuditLog `update_itemgroup` chỉ trường đổi; không đổi thì không ghi) |
| AC13 | ✅ | SCAN: Quản lý, NV kho, NV giao, NV gọi xác nhận, không nhóm → tạo nhóm 403, sửa nhóm 403 |
| AC14 | ✅ | BE (`test_shop_category_migrations`); STG: nhóm cũ Tôm, Mực bạch tuộc, Cua ghẹ `sort_order` 0 |
| AC15 | ✅ | STG API `item-groups` (Chủ): đúng 9 khoá, không khoá giá, giá vốn, lô, tồn; SCAN cả 6 tài khoản |

### CR-2 — Shop: bấm mục cha thấy mục con

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| AC1 📷 | ✅ | STG 4 máy: trang chủ Hot deal · Tươi sống · Cấp đông · Ngâm tương, Cá/Hải sản không thành ô; ảnh `shop/01-home-*`, `02-shop-*` |
| AC2 📷 | ✅ | STG: `?group=tuoi-song` 5 món, mô tả mục, chip Cá trước Hải sản; ảnh `shop/04-tuoi-song-*` |
| AC3 | ✅ | STG: `?group=ca` chỉ Cá thu |
| AC4 | ✅ | STG API: `tuoi-song` 5 = 1 + 4, `ca` 1, `hai-san` 4 (staging không có món gắn thẳng vào Tươi sống; ca 6 món ở BE) |
| AC5 | ✅ | STG: Combo rỗng không có chip và không có trong `groups` |
| AC6 | ✅ | STG: `?group=tom` trang trống có gợi ý mục cấp 1 và "Liên hệ" |
| AC7, AC8, AC10, AC11 | ✅ | E2E (mất mạng có "Thử lại", hết hàng cuối danh sách, biểu tượng slug lạ); STG: POST/PATCH/DELETE `/api/shop/catalog/` → 405 |
| AC9, AC13 | ✅ | STG API: `groups[]` đúng 6 khoá, `items[]` đúng 17 khoá contract 02b; không khoá giá vốn, lô, hạn dùng, số kg, tên/SĐT/địa chỉ |
| AC12 📷 | ✅ | STG 360/iPhone 13/Pixel 7: Tươi sống không cuộn ngang |

### CR-3 — ERP nhắc khi gắn món vào mục cha

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| AC1 | ✅ | STG ERP form món: ô nhóm có "Tươi sống › Cá"; ảnh `erp/09-item-form-group-*` |
| AC2 | ✅ | STG ERP: chọn "Tươi sống" hiện "Món này chỉ hiện khi khách bấm Tươi sống…" (không lưu) |
| AC3 | ✅ | ERP-UT |
| AC4…AC6 | ✅ | BE (`test_group_tree_import`: Excel đổi nhóm, nhóm chưa có, combo bị chặn) |
| AC7 | ✅ | SCAN: Quản lý PATCH món → 403 |

### CR-4 — Combo lọc theo mục "Combo"

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| AC1, AC2, AC4, AC5 📷 | ✅ | E2E (2 combo, hũ không lọt, `?type=combo` → `?group=combo`, combo nằm sai nhóm, ảnh 360/1280) |
| AC3 | ✅ | STG: staging chưa có combo nên Shop không có mục `combo`; `?type=combo` → 0 thẻ, không hũ, "Không tìm thấy nhóm hàng này" + gợi ý + Liên hệ; ảnh `shop/13-type-combo-*` |

### CR-5 — Đặt, lên lịch, sửa, kết thúc sớm giá khuyến mãi

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| AC1…AC9, AC11…AC15, AC17, AC22 | ✅ | BE (`promotions/tests/*`, 27 test) + ERP-UT |
| AC10 | ✅ | STG ERP 1280 + 360: nhập 1.000 đ cho Cá thu → hiện "Mức giảm trên 50% giá niêm yết…", chỉ gọi `preview/`, bấm Huỷ, không tạo kỳ; ảnh `erp/08-promo-preview-below-cost-*` |
| AC16 | ✅ | SCAN: Chủ `DELETE /api/catalog/item-promotions/<id>/` → 405 |
| AC18 | ✅ | STG ERP: danh sách món có lọc/cột "Khuyến mãi", nhãn "Đang khuyến mãi"; chi tiết hũ mực có kỳ 160.000 "Đang chạy"; STG API `?on_promotion=1` = CA-THU, HU-MUC-NGAM-MAU |
| AC19 | ✅ | BE + SCAN: AuditLog `create_itempromotion` chỉ có mã món, giá, ngày; không có giá vốn hay cờ dưới giá vốn |
| AC20 | ✅ | SCAN: Quản lý chưa uỷ, NV kho, NV giao, NV gọi xác nhận → tạo, xem trước, kết thúc kỳ đều 403 |
| AC21 | ✅ | SCAN: uỷ `add/change_itempromotion` cho Quản lý → tạo kỳ 201, `created_by_name` = Quản lý |

### CR-6 — Cảnh báo dưới giá vốn chỉ cho người có quyền

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| AC1 | ✅ | STG ERP Chủ: "Giá khuyến mãi thấp hơn giá vốn bình quân lô đang bán." ở 1280 và 360 (xem trước, không lưu); SCAN `preview` Chủ → `below_cost_warning: true` |
| AC2, AC5 | ✅ | BE (`test_cost_warning`); STG API: 2 kỳ đang chạy `below_cost_warning: false` |
| AC3, AC4 | ✅ | SCAN: Quản lý được uỷ, không `view_cost`: xem trước giá 1.000 / 50.000 / 150.000 → cùng mã 200, cùng tập khoá, **không** có khoá `below_cost_warning`; tạo kỳ 201 không có khoá; so tập khoá Chủ/Quản lý khác đúng 1 khoá |
| AC6 | ✅ | SCAN: AuditLog và log máy chủ không có "cost"; STG `/api/shop/catalog/` không khoá giá vốn hay cờ |

### CR-7 — Giá khuyến mãi mọi chỗ, mục Hot deal

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| AC1 📷 | ✅ | STG 4 máy: ô Hot deal đứng đầu, câu đầu mục đúng; API `hot_deal_count` = 2 |
| AC2 📷 | ✅ | STG: 2 món, Cá thu (−15%) trước Hũ mực; Cá thu 140.000đ, gạch 165.000đ, "−15%", "Đến 23:59 31/12"; ảnh `shop/03-hot-deal-*` |
| AC3 📷 | ✅ | STG: Cá thu ở Hot deal, Tươi sống, trang món cùng 140.000đ / gạch 165.000đ; trang món có "Giá Hot deal áp dụng tới 23:59 31/12. Giá cũ 165.000đ là giá bán ngay trước đợt giảm."; ảnh `shop/06-item-ca-thu-*` |
| AC4 | ✅ | STG: Hũ mực (kỳ không đủ 7 ngày giá cũ) nhãn "Hot deal", 160.000đ, không gạch, không %; API `compare_at_price` = null, `discount_percent` = null |
| AC5…AC9, AC12, AC13 | ✅ | BE (`test_selling_price`: 7 ngày, kỳ liền trước, giá gạch cố định, niêm yết hạ thấp, biên 23:59/00:00, kết thúc sớm, kỳ sắp chạy, không suy từ lô) |
| AC10, AC11, AC17 | ✅ | E2E (không có kỳ thì ẩn ô; hết hàng cuối; mất mạng có "Thử lại") |
| AC14 | ✅ | STG API: `items[]` 17 khoá, chi tiết món không có giá vốn, lô, `below_cost_warning`, người tạo kỳ, lý do kết thúc |
| AC15 | ✅ | STG: quét chữ trang chủ, Hot deal, Ngâm tương ở 4 máy: không "rẻ nhất", "giá sốc nhất thị trường", "giá gốc", "xả kho", "cận hạn" |
| AC16 📷 | ✅ | STG 360/iPhone 13/Pixel 7/1280: thẻ Hot deal không tràn, không cuộn ngang |

### CR-8 — Giỏ và đơn dùng giá khuyến mãi, báo khi giá đổi

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| AC1 | ✅ | STG 4 máy: giỏ Cá thu 140.000đ gạch 165.000đ; màn đặt hàng (máy tính) gạch 165.000đ, tổng 460.000đ. Đơn thử `SO261224-1A69A2`: dòng CA-THU `rate` 140000 |
| AC2, AC3, AC11 📷 | ✅ | E2E 360 + 1280 (kết thúc sớm giữa lúc ở màn đặt hàng → hộp "Giá món Cá thu đã đổi vì Hot deal kết thúc lúc 23:59.", không tạo đơn, giữ form) |
| AC2 (API) | ✅ | STG gọi thẳng tạo đơn với `expected_rate` 165000 → 400 `PRICE_CHANGED`, `new_price` 140000, `new_total` 140000; không tạo đơn |
| AC4…AC8 | ✅ | BE (`test_price_changed`, `test_promotion_pnl`) |
| AC9 | ✅ | STG ERP 4 máy, đơn thử: dòng Cá thu 140.000, giá niêm yết 165.000, khuyến mãi −25.000; ảnh `erp/10-order-*` |
| AC10 | ✅ | STG: phản hồi tạo đơn và `PRICE_CHANGED` không có tên, SĐT, địa chỉ, giá vốn, lô |

### CR-9 — Mã giảm giá trên giá khuyến mãi, trần 50%

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| AC1, AC5…AC9 | ✅ | BE (`test_discount_cap`, `test_shop_check`, lãi lỗ có mã) |
| AC2, AC3, AC4 | ✅ | E2E 360: mã 50% bị cắt, câu "Mã giảm còn …", khuyến mãi > 50% cắt mã về 0đ, số khớp giỏ/đặt hàng/đơn |
| AC10 | ✅ | E2E `general_rules`: phản hồi kiểm mã có `cap_applied`, `cap_note`, không lượt còn lại, không giá vốn |

### CR-10 — Hũ bán theo "hũ"

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| AC1 | ✅ | STG API `unit` = "hũ" cho 4 hũ, các món khác "kg"; ERP chi tiết hũ có đơn vị "hũ" |
| AC2 📷 | ✅ | STG: thẻ và trang món "160.000đ / hũ", nút "Thêm 1 hũ", giỏ "2 hũ", màn đặt hàng (máy tính) "2 hũ", đơn ERP "2 hũ" ở 4 máy; ảnh `shop/08-item-hu-muc-*`, `09-cart-*`, `erp/10-order-*` |
| AC3 | ✅ | STG gọi thẳng: 1,5 hũ và 0 hũ → 400 `INVALID_QTY` (`min_qty` 1, `qty_step` 1) |
| AC4, AC6, AC8 | ✅ | BE (kho trừ 0,5 kg/hũ theo FEFO, lỗi đơn vị, quyền) |
| AC5 | ✅ | STG: mục Ngâm tương chỉ 4 hũ, không có món thành phẩm `NT-MUC-TP`; `item_count` = 4 |
| AC7 | ✅ | E2E (chip Combo không có hũ); STG `?type=combo` không có hũ |

### CR-11 — Món "Sắp có"

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| AC1 | ✅ | STG API: 3 hũ `availability` = `coming_soon`, `price` null, `compare_at_price` null, `is_hot_deal` false |
| AC2 📷 | ✅ | STG 4 máy: thẻ "Sắp có" không giá, không nút; trang món không giá, không "Thêm vào giỏ", không chọn số lượng, không ô SĐT; mô tả mục Ngâm tương đúng; ảnh `shop/05-ngam-tuong-*`, `07-item-sap-co-*` |
| AC3 | ✅ | STG gọi thẳng `POST /api/shop/orders/` với HU-GHE, HU-TOM + HU-CA-HOI, và có `expected_rate` "0" → cả 3 lần 400 `OUT_OF_STOCK`, `stock_level` = `out`; không tạo đơn, không tạo khách |
| AC4 | ✅ | STG `vouchers/check/` có HU-GHE → 400 "Có món không còn bán…"; đơn ERP bị chặn: BE |
| AC5 | ✅ | E2E 360 + 1280 (giỏ cũ: "Sắp có, chưa nhận đặt", không tính tạm tính, không qua được đặt hàng) |
| AC6 | ✅ | STG ERP: chi tiết hũ mực có "Trạng thái bán", "Số bản tự công bố" `MAU-STAGING-01` và ngày; AuditLog: BE |
| AC7, AC8, AC9 | ✅ | BE + ERP-UT; STG: chữ Ngâm tương không có "an toàn", "sạch", "đạt chuẩn", "đã kiểm nghiệm", câu sức khoẻ; SCAN: các vai khác PATCH `sale_status` → 403 |
| AC10 | ✅ | STG API: Ngâm tương có trong `groups`, `hot_deal_count` không đếm 3 món Sắp có |
| AC11 | ✅ | STG API: món Sắp có không có khoá giá vốn, lô, số bản tự công bố |

### CR-12 — Chữ "cấp đông", mục Hot deal ở Chính sách thanh toán

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| AC1 | ⏸ | Chờ Lộc xác nhận câu chữ (06-marketing.md); không phải việc QA |
| AC2 📷 | ✅ code · ⏸ staging | Chữ cứng FE: STG trang chủ đã là "Hải sản tươi và cấp đông" (footer), không còn "cất ngay vào ngăn đá" trên trang chủ. Phần CMS: STG `/about/` vẫn còn "ngăn đá", dải tin trên cùng vẫn "Hải sản cấp đông theo lô" — **CMS E2 chưa nạp staging** (spec ghi nhận, không tính lỗi). E2E + BE có ca chữ mới |
| AC3 | ✅ code · ⏸ staging | STG `/trang/thanh-toan/` chưa có mục "Hot deal" (bản đăng 15/11). Lệnh nạp có câu mới: BE |
| AC4 | ✅ | BE (lệnh nạp bỏ qua bài đã có, không ghi đè) |
| AC5, AC6 | ✅ | BE + E2E (`shop_content_pages`) |

### CR-13 — Dữ liệu staging

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| AC1 📷 | ✅ | STG 4 máy: Hot deal · Tươi sống · Cấp đông · Ngâm tương; ERP cây đúng thứ tự |
| AC2 | ✅ | STG: Cá = CA-THU; Hải sản = TOM-SU-1, MUC-ONG, BACH-TUOC, GHE-XANH; Cấp đông = CA-HOI-NU; ERP nhóm cũ 0 món |
| AC3 | ✅ | STG: 3 hũ "Sắp có" không đặt được (API chặn), hũ mực đặt được theo hũ (đơn thử 2 hũ = 320.000) |
| AC4 | ✅ | STG: CA-THU có giá gạch, hũ mực không (đúng 1 kỳ đủ 7 ngày, 1 kỳ không) |
| AC5 | ⏸ | Ảnh số trước/sau chuyển món là việc của điều phối viên lúc dựng lô F; QA không có bản chụp "trước" |
| AC6 | ✅ | STG ERP: Tôm, Mực bạch tuộc, Cua ghẹ còn, 0 món; không hiện trên Shop |
| AC7 | ✅ | BE `test_shop_category_migrations` + soát `migrations/`: không có data migration chứa tên nhóm/mã món |
| AC8 | ✅ | Production chưa đụng (QA tổng không deploy) |
| AC9, AC10 | ⏸ | Làm khi Duy duyệt lên thật, bằng tài khoản Chủ |

### EI-1 — Cài trang quản lý (ERP) thành app (staging thật)

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| AC1 | ✅ | STG 4 máy: manifest `name` = "Cá Về Quản lý (thử)", `display` = `standalone`, có icon |
| AC2 | ✅ | STG: đăng nhập xong vào `/overview/` (chế độ app đã cài: QA lô EI-1) |
| AC3 | ✅ | STG: thanh cài ở màn đăng nhập và trong Shell ở 4 máy; điện thoại có nút "Cài đặt", máy tính headless không có sự kiện cài nên hiện "Xem cách cài"; có nút đóng; ảnh `erp/01-login-*`, `03-shell-*` |
| AC4 | ✅ | STG: `/install-app/` mở khi chưa đăng nhập, 2 thẻ "iPhone (Safari)" · "Android (Chrome)"; iPhone 13 chọn sẵn thẻ iPhone, Pixel 7 và 360 chọn sẵn thẻ Android; không cuộn ngang; ảnh `erp/02-install-app-*` |
| AC5, AC7 | ✅ | QA lô EI-1 (`04-qa-report.md` của EI-1); STG đăng nhập, menu, phân quyền không đổi |
| AC6 | ✅ | STG 4 máy: sau đăng nhập, mở nhóm hàng, món, form khuyến mãi, chi tiết đơn có dữ liệu khách giả → Cache Storage chỉ `/offline/` + icon `/brand/…`, không `/api/`; Đăng xuất → về `/login/`, cache chỉ `/offline/` + icon, `cave_erp_token` đã xoá |
| AC8 📷 | ✅ | Ảnh 360 + 1280 ở staging (`erp/01-login-*`, `02-install-app-*`, `03-shell-*`); "Installable": QA lô EI-1 (CDP) |
| Ngoài đường thuận | ✅ | QA lô EI-1 (Firefox, mất mạng); STG máy tính không có sự kiện cài → liên kết "Xem cách cài" thay vì nút |

## Phân quyền (backend thật trên máy, token từng Group)

GET 8 đường: `item-promotions/` · `?item=` · `<id>/` · `items/` · `items/?on_promotion=1` · `items/<id>/` · `item-groups/` · `item-groups/<id>/`.

| Group | 8 GET | Khoá giá vốn trong phản hồi | Tạo kỳ / xem trước / kết thúc kỳ | Tạo / sửa nhóm | Đổi trạng thái bán |
|---|---|---|---|---|---|
| `owner` (`qa_owner`) | 200 × 8 | chỉ `below_cost_warning` (đúng: có `view_cost`) | được | được | được |
| `manager` (`qa_manager`) | 200 × 8 | không có | 403 / 403 / 403 | 403 / 403 | 403 |
| `manager` được uỷ `set_price` | — | không có (preview 3 mức giá cùng tập khoá) | 201 | — | — |
| `warehouse_staff` (`qa_warehouse`) | 403 × 3 (kỳ) · 200 × 5 (món, nhóm) | không có | 403 × 3 | 403 / 403 | 403 |
| `delivery_staff` (`qa_courier1`) | 403 × 8 | — | 403 × 3 | 403 / 403 | 403 |
| `customer_service` (`qa_cs1`) | 403 × 8 | — | 403 × 3 | 403 / 403 | 403 |
| Không nhóm (`qa_nogroup`) | 403 × 8 | — | 403 × 3 | 403 / 403 | 403 |
| Chưa đăng nhập | 401 (kỳ, món, nhóm) | — | — | — | — |

Khoá cấm đã quét (tên khoá ở mọi cấp): `cost`, `landed_unit_cost`, `unit_cost`, `avg_cost`, `cost_price`, `below_cost_warning`,
`purchase_rate`, `batch*`, `expiry_date`, `received_at`, `valuation_rate`, `margin`, `profit` và mọi khoá chứa "cost".

## Rò giá vốn

- `/api/shop/catalog/` và `/api/shop/catalog/<mã>/` trên staging: gốc 3 khoá, `groups[]` 6 khoá, `items[]` 17 khoá (khớp 02b §3),
  chi tiết món thêm mô tả, nguồn gốc, quy cách, bảo quản, `bundle_components` (mã, tên, kg mỗi hũ). Không khoá giá vốn, lô, hạn dùng,
  ngày nhập, số kg tồn, người tạo kỳ, lý do kết thúc, cờ dưới giá vốn.
- `hot_deal_rank` thay cho giá niêm yết khi không đủ điều kiện gạch giá: hũ mực không lộ 180.000 ra Shop (đúng TL-7).
- ERP: cảnh báo dưới giá vốn chỉ hiện với Chủ; người không `view_cost` không có khoá, không có kênh suy ngược (CR-6-AC4).
- AuditLog kỳ khuyến mãi không có giá vốn.

## Rò dữ liệu cá nhân

- API công khai không trả tên, SĐT, địa chỉ khách. Phản hồi tạo đơn chỉ có mã đơn, dòng hàng, tổng, `lookup_token`.
- Shop 4 máy: URL, `localStorage`, `sessionStorage`, console không chứa tên/SĐT/địa chỉ giả đã nhập.
- ERP: Cache Storage không giữ trang hay API có dữ liệu khách (EI-1-AC6).
- Ảnh chụp chỉ có dữ liệu giả.

## Hồi quy

| Lệnh | Kết quả |
|---|---|
| `python3 frontend/e2e/run_shop_e2e.py --suite general_rules` | ✅ 224 PASS, 0 FAIL, 1 SKIP (axe-core không có sẵn, không cài thêm) |
| `python3 frontend/e2e/run_shop_e2e.py --suite full_flow` (chạy riêng) | ✅ 192 PASS, 0 FAIL, 0 SKIP |
| `cd backend && manage.py test --parallel 1` | ✅ `Ran 4342 tests in 241.184s` · `OK (skipped=19)` |
| `manage.py makemigrations --check --dry-run` | ✅ `No changes detected` |

Môi trường: worktree không có `backend/.venv`, em dựng venv mới từ `backend/requirements.txt` (Django 5.2.18) và chạy `npm ci` sạch ở
`frontend/`, `erp-console/` (`found 0 vulnerabilities`, không `--legacy-peer-deps`). Hai suite e2e đều build Shop và ERP bằng chính runner
(không `--skip-build`), không gặp lỗi `next/font`.

## Lỗi

Không có lỗi chặn. Ghi nhận:

### N1 — Câu chữ CMS của CR-12 chưa có trên staging · Low (đã biết) · CR-12-AC2, AC3
Bước: mở `https://cangca-loc-staging.web.app/about/` và `/trang/thanh-toan/`. Thực tế: `/about/` còn "ngăn đá"; Chính sách thanh toán chưa có
mục "Hot deal"; dải tin trên cùng còn "Hải sản cấp đông theo lô · mua từ 0,5 kg · giao tận nhà". Mong đợi (sau khi Lộc duyệt): theo
`06-marketing.md`. Spec QA tổng ghi "chờ Lộc xác nhận, không tính lỗi". **Trước khi bán Hot deal thật trên production nên có mục "Hot deal"
ở Chính sách thanh toán** (05-phap-ly §1.5, Q-L2), sửa bằng màn CMS ERP, không chạy lệnh nạp đè.

### N2 — Câu lỗi số lượng của hũ còn nói "Combo" · Low · CR-10-AC3
Bước: gọi `POST /api/shop/orders/` với HU-MUC-NGAM-MAU 1,5 hũ. Thực tế: 400 `INVALID_QTY` đúng, nhưng `detail` là "Món theo kg đặt từ 0,5 kg, mỗi
lần thêm 0,5 kg. Combo đặt số nguyên từ 1." Ảnh hưởng: chỉ thấy khi gọi thẳng API (Shop không cho chọn số hũ lẻ). Không chặn.

### N3 — Giới hạn đăng nhập staging bị chạm · Low · vận hành
`/api/auth/token/` của `qa_owner_staging` trả 429 ("thử lại sau 2017 giây") ngay lần đăng nhập thứ hai của QA, do giới hạn 10 lần/giờ cho mỗi
tài khoản đã bị dùng gần hết trước đó. QA chờ hết hạn rồi đăng nhập 1 lần, dùng lại token cho các máy. Đúng thiết kế bảo mật, chỉ ghi để
điều phối xếp lịch QA trên staging.

### N4 — Hai đơn thử trên staging · thông tin
Đơn từ lần chạy QA ở 1280 (SĐT giả `0900000077`, `0900000078`; `SO261224-1A69A2` = CA-THU 1 kg + 2 hũ mực, 460.000 đ) dừng ở bước chọn
thanh toán. Cổng SePay bị chặn bằng route, không trả tiền, không gọi IPN. Đơn tự huỷ theo TTL 30 phút. Ngoài ra không sửa dữ liệu staging:
màn khuyến mãi chỉ dùng "xem trước" rồi Huỷ (request ghi nhận chỉ có `item-promotions/preview/`).

## Lưu ý trước production

1. Chạy 5 migration (`catalog 0011–0014`, `sales 0025`) → API → Shop → ERP, theo `02c` mục Deploy.
2. Lô F trên production bằng tài khoản Chủ (CR-13-AC9, AC10): dựng cây, chuyển món; món ngâm tương chỉ "Sắp có", không dùng dữ liệu giả staging.
3. Sửa CMS theo `06-marketing.md` khi Lộc đã xác nhận (N1), nhất là mục "Hot deal" của Chính sách thanh toán trước khi đặt kỳ khuyến mãi thật.
4. ERP app: production chỉ bật `NEXT_PUBLIC_PWA_MODE=production` khi Duy muốn; nên thử một lần trên iPhone và Android thật (QA lô EI-1 N3).

## Lệnh đã chạy (output tóm tắt)

```text
python3 -m venv backend/.venv && pip install -r backend/requirements.txt          → Django 5.2.18
cd frontend && npm ci ; cd erp-console && npm ci                                  → found 0 vulnerabilities (cả hai)
python3 frontend/e2e/run_shop_e2e.py --suite general_rules                       → PASS general_rules: 224 đạt, 0 lỗi, 1 bỏ qua · EXIT 0
python3 frontend/e2e/run_shop_e2e.py --suite full_flow                           → PASS full_flow: 192 đạt, 0 lỗi, 0 bỏ qua · EXIT 0
cd backend && DJANGO_SECRET_KEY=test manage.py test --parallel 1                 → Ran 4342 tests in 241.184s · OK (skipped=19)
DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 manage.py makemigrations --check --dry-run → No changes detected
(script tạm) staging_shop.py 360 iphone13 pixel7 1280                           → 111/111 PASS
(script tạm) QA_FAKE_PHONE=… PLACE=1 staging_shop.py 1280                       → 30/30 PASS (đơn thử SO261224-1A69A2, cổng chặn)
(script tạm) post.py  [API staging gọi thẳng]                                    → OUT_OF_STOCK × 3, INVALID_QTY × 2, PRICE_CHANGED, VALIDATION kiểm mã
(script tạm) staging_erp.py 1280 360 iphone13 pixel7                            → 80 PASS, 4 FAIL do script chưa điền ngày
(script tạm) erp_preview.py (chạy lại 4 ca trên + Đăng xuất)                    → 5/5 PASS
(script tạm) backend local seed_demo + seed_qa + shop_seed.py, leak_scan.py, cr6.py → 86/86 PASS
```

Mật khẩu `qa_owner_staging` đọc thẳng vào biến môi trường bằng `gcloud secrets versions access` cho từng lệnh, không in, không ghi file.
Backend local do QA bật ở cổng 8000 đã tắt sau khi quét.
