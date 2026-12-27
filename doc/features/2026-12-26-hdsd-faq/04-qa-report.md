# QA — HD-3 Câu hỏi thường gặp trong HDSD · lần 1 · 27/12/2026

```mermaid
flowchart TD
  A["Đọc 24 câu trong bản dựng"] --> B["Đối chiếu từng nguồn BR, hồ sơ, mã"]
  B --> C["Thử ca ngoài đường thuận của câu 1 bằng test tạm"]
  C --> D["Mở HTML ở 360 và 1280 px"]
  D --> E["Quét chuỗi cấm và dữ liệu thật"]
  E --> F{"Có câu sai hoặc nguồn sai?"}
  F -- "Có" --> G["REJECTED, giao lại FE sửa chữ và nguồn"]
  F -- "Không" --> H["APPROVED"]
```

## Kết luận: REJECTED — nội dung nghiệp vụ gần như đúng, nhưng 1 câu sai một phần (câu 15), nhiều câu ghi nguồn sai chỗ (BR không có trong spec), vài nhãn nút lệch màn thật

Phạm vi: nhánh dev `DuyduyFedev46/claude-hdsd-faq-fe` (87d565e, gộp vào worktree để đọc, không commit), bản dựng `/tmp/cave-hdsd-hd3/HDSD-Ca-Ve.html`. Ảnh chụp để ở `/tmp/hd3-qa/` (ngoài git).

## 1. AC1 — số câu, nhóm, 8 câu cũ: ✅
- 24 câu (`grep -c 'question=' scripts/guide_doc/chapters.py` = 24; Playwright đếm 24 `.faq-item`). Yêu cầu ≥ 20.
- 7 nhóm đúng tên và đúng thứ tự như AC1 (`FAQ_GROUPS`, `chapters.py:65-73`; trang hiển thị "Nhóm 1…7").
- 8 câu cũ còn nguyên chữ câu hỏi (so `git show origin/main:scripts/guide_doc/chapters.py`): cũ 1→9, 2→5, 3→6, 4→17, 5→13, 6→2, 7→20, 8→19.

## 2. Bảng 24 câu × kết luận (AC2, AC3)

Ký hiệu: ✅ đúng · ⚠️ nội dung đúng nhưng nguồn ghi sai (phải sửa) · ❌ sai một phần (phải sửa).
"Spec" = `doc/business-process-spec.md`. Spec chỉ có BR-DM-01…08, 17…25, 27…33 (`grep -o 'BR-DM-[0-9]*'`); các BR-DM-09/34/35/36/38/40/44 chỉ nằm trong hồ sơ tính năng.

| # | Kết luận | Đối chiếu (file:line) và ghi chú |
|---|---|---|
| 1 | ⚠️ | Hành vi **đúng**, đã chạy thật (mục 3). Khớp `shop_api.py:168-182` (lọc `is_active`, `selling is None and not is_coming_soon` thì bỏ), `shop_api.py:120-159` (cha hiện khi tổng con > 0), `selling.py:32-37,93,97-101,118`, `services.py` `stock_level` (hết tồn vẫn hiện, nhãn out), BR-BH-23 (spec:390, "Món hết vẫn hiện"). Nhãn ERP khớp `messages.ts:36,42,86,99,101,128,172,176`; ô "Áp dụng từ" mặc định ngày mai `SetPriceModal.tsx:48`, cho chọn từ hôm nay `catalogModel.ts:112`. **Nguồn sai chỗ:** ghi "BR-DM-09, BR-DM-34, BR-DM-35 (doc/business-process-spec.md)" nhưng 3 mã này không có trong spec: BR-DM-09 ở `2026-09-26-anh-mat-hang/01-analysis.md:99`, BR-DM-34/35 ở `2026-12-12-shop-category-rename/01-analysis.md:215,216`. |
| 2 | ✅ | `services.py` `stock_level` (< `SHOP_MIN_QTY_KG` 0,5 → out; combo < 1 → out), `settings.py:411`; BR-BH-22 (spec:389), `decisions.md:281` (Duy 14/11 đổi 1 kg → 0,5 kg). Lưu ý: BR-BH-23 (spec:390) vẫn ghi "đuôi lô dưới 1 kg", lỗi thời so với decisions; câu 2 đã theo đúng decisions. |
| 3 | ⚠️ | Danh sách chữ cấm khớp `public_text.py` (`ALWAYS_BANNED_CLAIMS`, `COMING_SOON_BANNED_CLAIMS`, `_PRICE`, `_VESSEL_NUMBER`, `has_long_digit_run`), BR-DM-25 (spec:252). **Nguồn sai chỗ:** BR-DM-36 không có trong spec, nằm ở `shop-category-rename/01-analysis.md` (nhắc ở dòng 136, 155). |
| 4 | ✅ | BR-DM-27, 29, 31, 32 (spec:253,255,257,258): nhập không đụng kho, dòng không có trong file giữ nguyên, một dòng lỗi thì không ghi dòng nào. Cảnh báo giá lệch: `plan.py:308` (`ITEM_IMPORT_PRICE_ALERT_PERCENT`), `plan.py:723`. |
| 5 | ⚠️ | Quy tắc 7 ngày và làm tròn xuống đúng `selling.py:48-83` (`PROMOTION_COMPARE_AT_DAYS`=7 ở `settings.py:431`), hồ sơ `02-stories.md` L4, L5. **Nguồn sai chỗ:** "BR-DM-38 (doc/business-process-spec.md)"; BR-DM-38 chỉ có ở `shop-category-rename/01-analysis.md:219`. |
| 6 | ⚠️ | Sửa kỳ đang chạy chỉ theo hướng có lợi: `promotions/services.py:360-379`; "Kết thúc khuyến mãi" ghi `ended_at` (`services.py:521-567`) nên kỳ đã kết thúc vẫn tính vào cửa sổ 7 ngày của kỳ mới (`selling.py` `effective_end_date`) — đúng như câu trả lời. Nhãn khớp `promotions/messages.ts:6,11,12,20`. **Nguồn sai chỗ:** BR-DM-44 không có trong spec (`01-analysis.md:225`). |
| 7 | ⚠️ | BR-DM-18 (spec:245) không cộng dồn; trần tổng giảm 50%: `settings.py:433`, `sales/orders/discount_cap.py:19-28`, hồ sơ CR-9-AC1. **Nguồn sai chỗ:** BR-DM-40 không có trong spec (`01-analysis.md:221`). |
| 8 | ✅ | Mã không có API xoá (`vouchers/api.py:43` chỉ get/post/patch); BR-DM-20, 22, 23 (spec:247,249,250); BR-PQ-10 (spec:197). Chi tiết "đơn đang giữ chỗ vẫn hưởng mức đã chốt" không có câu riêng trong spec, nhưng không mâu thuẫn BR-DM-20/22; xếp ĐÚNG theo suy ra. |
| 9 | ✅ (có lưu ý) | 30 phút: `settings.py:279`, `orders/services.py:577`; BR-TT-04, 05, 07, 18 (spec:407,408,410,411). Nhãn "Gắn vào đơn", "Hàng chờ thanh toán" có trong `orders/messages.ts`. **Lưu ý:** BR-BH-03 (spec:380) vừa được sửa 27/12 theo OS-2 (đơn chuyển thiếu không tự huỷ), mà OS-2 chưa lên. Ai mở nguồn BR-BH-03 sẽ thấy khác câu trả lời. Câu trả lời đúng với code hiện tại. Khi OS-2 lên phải sửa câu 9. |
| 10 | ✅ | BR-PQ-11 (spec:198), BR-BH-22 (spec:389), BR-BH-31 (spec:398: 20 kg, 10 combo, 10.000.000 đ, 2 đơn/SĐT) khớp `settings.py:417-420`. |
| 11 | ⚠️ | BR-BH-25, 26, 27 (spec:392-394) đúng cho phần tra đơn và ẩn người nhận. **Nhãn sai:** câu ghi nút "Thanh toán tiếp", màn thật là "Thanh toán" / "Thanh toán lại" (`frontend/features/checkout/components/PaymentView.tsx:132`). |
| 12 | ✅ | BR-HT-01, 02, 03, 05, 06, 07, 08, 10 (spec:479-487): tách Quản lý lập phiếu, chỉ Chủ xác nhận, bắt mã giao dịch, đảo doanh thu lúc huỷ. Nhãn "Hoàn tiền chờ chuyển" có ở `nav.ts` / `orders/types.ts`. |
| 13 | ⚠️ | Hành vi **đúng**: `orders/services.py:795-799` chặn huỷ khi phiếu Đang giao ("báo giao thất bại trước khi huỷ", code BR-GH-07); BR-GH-24, BR-HT-05, BR-HV-01/02 đúng. **Nguồn sai:** BR-GH-04 (spec:445) nói về nhắc sau 2 lần giao thất bại, không phải quy tắc chặn huỷ; BR-GH-07 chỉ có trong code, chưa có trong spec. Hồ sơ `2026-10-01-huy-don-dang-giao/01-analysis.md` đang **CHỜ DUYỆT** (dòng 2) và đề xuất cho huỷ khi đang giao, ngược câu trả lời; không dùng làm nguồn. |
| 14 | ✅ | `confirmation/services.py:215-262` (ít nhất 10 phút giữa 2 lần, 3 lần hoặc hết cửa sổ 30 phút thì ESCALATED), `settings.py:348-355`. Nhãn "Không nghe máy", "Cần quyết định", "Giao không xác nhận", "Gia hạn thêm" có trong `confirmation/`. Nguồn `doc/thuat-ngu-va-trang-thai.md` mục 2.2, 2.11 có thật (dòng 236, 489). |
| 15 | ❌ | Tem chỉ 4 số cuối đúng (`labels/services.py:5`); ẩn sau 7 ngày đúng (`pii_scope.py:6-10`, SR-PII-02 `pham-vi-du-lieu-khach/02-stories.md:29`). **Sai:** câu nói "SĐT và nút Gọi khách ẩn khi phiếu Chờ lấy hàng" chỉ đúng ở thẻ danh sách "Việc giao của tôi" (`MyDeliveriesScreen.tsx:52`, `serializers.py:223-229`). Màn chi tiết phiếu vẫn hiện SĐT mọi trạng thái còn trong cửa sổ (`DeliveryDetailScreen.tsx:390-397`, `serializers.py:231-236`, `pii_scope.py:5`). Sửa: ghi rõ "trên thẻ ở Việc giao của tôi" hoặc bỏ vế Chờ lấy hàng. |
| 16 | ✅ | BR-MH-05 (spec:277, lô Nháp không hiện), BR-BH-05, BR-BH-11 (spec:382,388). |
| 17 | ✅ | BR-KK-01, 02, 04 (spec:520-523). |
| 18 | ⚠️ | BR-LO-01, 02, 03, 06 (spec:337-339,342), BR-HV-01/02/03, `settings.py:276,281` (14 ngày, 6 giờ). **Nhãn lệch:** "Tái nhập kho" / "Huỷ bỏ ghi lỗ"; màn thật là "Tái nhập vào lô" (`returns/messages.ts:53`) và "Huỷ hàng, ghi lỗ" (`returns/mock.ts:302`). |
| 19 | ✅ | BR-LO-04, 05 (spec:340,341), BR-MH-04 (spec:276). Câu thêm "phiếu hàng hoàn đang mở" so với BR-LO-04 ("đơn đang mở") — không mâu thuẫn, chấp nhận. |
| 20 | ⚠️ | BR-PQ-01, 02 (spec:176,177); đổi mật khẩu tạm lần đầu `staff/services.py:174,306-318`; chặn cho nghỉ khi còn phiếu Đang giao `staff/services.py:272`; nhãn "Cho nghỉ" `staff/messages.ts:60`. **Nguồn sai chỗ:** BR-PQ-19 không có trong spec (chỉ gọi tên ở `settings.py:81`, `authentication.py`). **Nhãn lệch:** nút là "Đặt lại mật khẩu" (`staff/messages.ts:59`), không phải "Đặt lại mật khẩu tạm". |
| 21 | ✅ | Một phiên/tài khoản: `auth/api.py` `issue_token` thu token cũ ("M-3"); hạn 12 giờ `settings.py:205`; chặn tài khoản chưa xếp nhóm `authentication.py:45` (`AUTH_NO_ROLE`), `decisions.md:219` (D-3). |
| 22 | ✅ | `nav.ts:575-595` (`ACTIVE_NAV_KEYS` không có stocktake, returns, content, reports, audit-logs), EM-1-AC1, AC4 (`erp-simple-menu/02-stories.md:27,30`), BR-PQ-12 (spec:199). Ghi chú: BR-PQ-12 nói về phạm vi ở queryset, chỉ gián tiếp cho phần "Quản lý không thấy giá vốn"; không sai. |
| 23 | ⚠️ | `/install-app/` có ở cả Shop và ERP; Shop ẩn 7 ngày (`decisions.md:309-310`); service worker chỉ lưu trang offline và icon (`erp-console/public/sw.js`, EI-1 AC6 ở `erp-install-app/02-stories.md:27`). **Nhãn lệch:** "Thêm vào MH chính", màn thật là "Thêm vào màn hình chính" (`InstallAppScreen.tsx:274`). |
| 24 | ✅ | AC1-AC4 ở `erp-guide-menu/02-stories.md:17-24` (mục cuối menu, mở thẻ mới `target="_blank"` ở `AvatarMenu.tsx:131`, `Sidebar.tsx:88`); PDF đăng ở `/guide/HDSD-Ca-Ve.pdf` theo `publish_guide.py:54`. |

Không có câu nào KHÔNG CÓ NGUỒN về nội dung. Không có chỗ nào nhắc tạm ngưng nhận đơn hay giữ đơn chuyển thiếu (quét `chapters.py` phần FAQ: không có "tạm ngưng", "pause", "OS-1", "OS-2"; "chuyển thiếu" ở câu 9 là hành vi hiện tại đưa tiền vào Hàng chờ thanh toán). Giữ chỗ 30 phút đúng.

## 3. Câu 1 — ca ngoài đường thuận (test Django tạm, đã xoá, không commit)
Chạy bằng `manage.py test` trên DB test (3 test, "Ran 3 tests … OK"), gọi `GET /api/shop/catalog/`:

| Ca | Kết quả thật | Khớp câu 1? |
|---|---|---|
| Món đang kinh doanh, giá bắt đầu **ngày mai**, có tồn | không có trong `items`; nhóm con của nó không hiện | ✅ |
| Cùng món sau khi đổi `valid_from` về hôm nay | hiện món, hiện nhóm con và nhóm cha | ✅ (cách sửa đúng) |
| Món có giá đã **hết hạn** (`valid_upto` hôm qua) | không hiện | ✅ |
| Món đang bán **không có giá** | không hiện | ✅ |
| Món **Sắp có**, không giá, không tồn | hiện, `price=None`, `availability="coming_soon"`; nhóm "Ngâm tương" hiện (`item_count`=1) | ✅ (ví dụ Ngâm tương đúng) |
| Món `is_active=False` có giá | không hiện | ✅ |
| Món có giá hôm nay, **không có lô** | hiện, `stock_level="out"` | ✅ |
| Nhóm cha chỉ có món ở nhóm con | cha hiện, `item_count` = tổng con | ✅ |
| Nhóm không có món | không hiện | ✅ |

## 4. AC4 — Playwright `file://…/HDSD-Ca-Ve.html#faq` (ảnh `/tmp/hd3-qa/faq-360.png`, `faq-1280.png`, `q1-360.png`, `q1-1280.png`)

| Kiểm | 360 px | 1280 px |
|---|---|---|
| `#faq` nhảy tới đúng mục (đỉnh mục cách mép trên 16 px) | ✅ | ✅ |
| Có trong mục lục (`#toc` có "7.3 Câu hỏi thường gặp") | ✅ | ✅ |
| 24 thẻ câu hỏi, 7 nhóm | ✅ | ✅ |
| Câu 1 có 2 ảnh, tải được (1440 px gốc) | ✅ | ✅ |
| Không cuộn ngang (`scrollWidth` = `innerWidth`) | ✅ 360 = 360 | ✅ 1280 = 1280 |
| Lỗi console | không | không |

Ảnh minh hoạ chỉ có dữ liệu giả (món "Cá thu", mã CA-THU, nguồn "Cảng cá Phan Thiết"), không có tên/SĐT/địa chỉ khách.

## 5. AC5
- `grep -cE 'run\.app|web\.app|cave_erp_token|QaVideoPass' /tmp/cave-hdsd-hd3/HDSD-Ca-Ve.html` = 0.
- Không thấy tên, SĐT, địa chỉ thật trong phần FAQ (đọc toàn bộ 24 câu; chỉ có ví dụ giả như `xxxxxx4567`).
- Việc `render_doc.py --ports 84` exit 0: tin theo `03-dev-notes.md` §4.1, QA không dựng lại (bản dựng sẵn đã đủ 240 trang theo dev); `HDSD-Ca-Ve.html` có mặt và mở được.

## 6. Việc phải sửa trước khi APPROVED (giao lại `fe-dev`, chỉ sửa `scripts/guide_doc/chapters.py`)
Mức Medium (chặn), sửa chữ, không đổi nghiệp vụ:
1. **Câu 15:** sửa vế "ẩn khi Chờ lấy hàng" thành chỉ đúng cho thẻ ở "Việc giao của tôi" (hoặc bỏ vế đó); màn chi tiết phiếu vẫn hiện SĐT trong cửa sổ 7 ngày.
2. **Nguồn sai file (AC3):** bỏ chữ "(doc/business-process-spec.md)" đứng sau các mã không có trong spec, ghi đúng chỗ:
   - Câu 1: BR-DM-09 → `2026-09-26-anh-mat-hang/01-analysis.md`; BR-DM-34, 35 → `2026-12-12-shop-category-rename/01-analysis.md`.
   - Câu 3: BR-DM-36; câu 5: BR-DM-38; câu 6: BR-DM-44; câu 7: BR-DM-40 → cùng `shop-category-rename/01-analysis.md`.
   - Câu 20: BR-PQ-19 → dẫn `backend/apps/accounts/auth/authentication.py` và `backend/config/settings.py:81`.
   - Câu 13: bỏ BR-GH-04 và hồ sơ `huy-don-dang-giao` (CHỜ DUYỆT, ngược hướng); dẫn mã `backend/apps/sales/orders/services.py` (chặn huỷ khi phiếu Đang giao, BR-GH-07) và BR-GH-24, BR-HT-05.
3. **Câu 9:** bỏ hoặc chú thích BR-BH-03 trong nguồn (spec đã nêu luật OS-2 chưa lên), dẫn BR-TT-04, 05 và `settings.py:279`.
Mức Low (nên sửa cùng lượt): nhãn câu 11 ("Thanh toán lại"), câu 18 ("Tái nhập vào lô", "Huỷ hàng, ghi lỗ"), câu 20 ("Đặt lại mật khẩu"), câu 23 ("Thêm vào màn hình chính").
Việc cho điều phối viên/Duy (ngoài phạm vi FE): BR-BH-23 trong spec còn ghi "dưới 1 kg" (lỗi thời so với `decisions.md:281`); BR-GH-07, BR-DM-09/34-44 chưa nằm trong spec — cân nhắc đưa vào spec; khi OS-2 lên phải sửa câu 9.

Sau khi sửa, QA chỉ cần kiểm lại: câu 15, các nguồn ở mục 6.2, và dựng lại HTML để quét chuỗi cấm. Không cần chạy lại mục 3, 4.

---

# Vòng 2 · 27/12/2026

## Kết luận vòng 2: APPROVED — mọi điểm REJECTED ở vòng 1 đã sửa đúng, các câu còn lại không bị đổi, #faq đạt ở 360 và 1280 px

Phạm vi: nhánh dev `DuyduyFedev46/claude-hdsd-faq-fe` commit 5189491 (diff `87d565e..5189491` chỉ sửa `chapters.py` và `03-dev-notes.md`), bản dựng `/tmp/cave-hdsd-hd3/HDSD-Ca-Ve.html` (dựng lại 27/12 22:16). Ảnh chụp ở `/tmp/hd3-qa/r2-*.png` (ngoài git).

| Điểm vòng 1 | Kết quả vòng 2 |
|---|---|
| Câu 15 sai một phần | ✅ Viết lại: "trên thẻ danh sách ở màn Việc giao của tôi" SĐT và nút Gọi khách ẩn khi Chờ lấy hàng; màn chi tiết phiếu vẫn thấy SĐT khi phiếu chưa kết thúc và 7 ngày sau khi hoàn tất hoặc huỷ. Khớp `MyDeliveriesScreen.tsx:52`, `serializers.py:223-236`, `pii_scope.py:5-10`. Nguồn dẫn thêm file:line đúng. |
| Nguồn câu 1 (BR-DM-09, 34, 35) | ✅ Tách khỏi spec: BR-DM-09 → `anh-mat-hang/01-analysis.md:99,128` (đã mở, đúng); BR-DM-34, 35 → `shop-category-rename/01-analysis.md:215-216`. Còn BR-DM-02, BR-BH-23 ghi spec (có thật). |
| Nguồn câu 3 (BR-DM-36) | ✅ Dẫn `shop-category-rename/01-analysis.md:136,155,217` (dòng 217 là BR-DM-36); BR-DM-25 vẫn ghi spec (đúng). |
| Nguồn câu 5 (BR-DM-38) | ✅ → `01-analysis.md:219` + `selling.py:48-83`, `settings.py:431`. |
| Nguồn câu 6 (BR-DM-44) | ✅ → `01-analysis.md:225` + `promotions/services.py:360-379,521-567`. |
| Nguồn câu 7 (BR-DM-40) | ✅ → `01-analysis.md:221` + `discount_cap.py:19-28`, `settings.py:433`; BR-DM-08, 17, 18, 21 vẫn ghi spec (có thật). |
| Nguồn câu 20 (BR-PQ-19) | ✅ Bỏ khỏi danh sách spec, dẫn `authentication.py:1-36` (đầu file nêu BR-PQ-19 S48), `settings.py:81`, `staff/services.py:174,272,306-318`. |
| Câu 13 | ✅ Bỏ BR-GH-04 và hồ sơ `huy-don-dang-giao`; dẫn `orders/services.py:795-799` (mã lỗi BR-GH-07), giữ BR-GH-24, BR-HT-05, BR-HV-01/02. Câu trả lời không đổi. |
| Câu 9 | ✅ Bỏ BR-BH-03 khỏi nguồn; dẫn BR-BH-04, BR-TT-04/05/07/18 và `settings.py:279`, `orders/services.py:576-577,686-712` (`cancel_unpaid_expired`, đã mở, đúng). Nội dung câu không đổi, không nhắc OS-1/OS-2. |
| Nhãn câu 11, 18, 20, 23 | ✅ Câu 11 "Thanh toán (hoặc Thanh toán lại)"; câu 18 "Tái nhập vào lô" / "Huỷ hàng, ghi lỗ" (khớp `enums.ts:173-174`: "Huỷ hàng, ghi lỗ"); câu 20 "Đặt lại mật khẩu"; câu 23 "Thêm vào màn hình chính" (khớp `IosInstallGuide.tsx:99`). |

Soát nhanh các câu không bị sửa: diff chỉ đụng các câu trên; câu 2, 4, 8, 10, 12, 14, 16, 17, 19, 21, 22, 24 giữ nguyên chữ, kết luận vòng 1 (✅) còn hiệu lực.

Playwright `file://…/HDSD-Ca-Ve.html#faq`:

| Kiểm | 360 px | 1280 px |
|---|---|---|
| `#faq` nhảy đúng (đỉnh mục cách mép 16 px) | ✅ | ✅ |
| Mục lục có "7.3 Câu hỏi thường gặp" | ✅ | ✅ |
| 24 thẻ, 7 nhóm | ✅ | ✅ |
| 2 ảnh câu 1 tải được | ✅ | ✅ |
| Không cuộn ngang | ✅ 360 = 360 | ✅ 1280 = 1280 |
| Lỗi console | không | không |
| Chữ cũ trong `#faq` ("Thanh toán tiếp", "Thêm vào MH chính", "Tái nhập kho", "Huỷ bỏ ghi lỗ", "Đặt lại mật khẩu tạm", "BR-GH-04", "BR-xx (doc/business-process-spec.md)" cho mã không có trong spec) | không còn | không còn |

`grep -cE 'run\.app|web\.app|cave_erp_token|QaVideoPass'` trên HTML = 0.

Ghi chú ngoài phạm vi HD-3 (không chặn): vài chương khác trong HDSD còn chữ "Thanh toán tiếp", "Tái nhập kho", "Thêm vào MH chính" (ngoài mục 7.3). Việc cho điều phối viên vẫn như vòng 1: BR-GH-07 và BR-DM-34…44 chưa vào spec, BR-BH-23 còn ghi "dưới 1 kg", câu 9 phải sửa khi OS-2 lên. Còn lại: điều phối viên đăng lại `/guide/` (staging rồi production) theo AC5.
