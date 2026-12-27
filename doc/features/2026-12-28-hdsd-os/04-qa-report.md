# HD-4 — Báo cáo QA tài liệu tạm ngưng nhận đơn và đơn chuyển thiếu được giữ

```mermaid
flowchart TD
  A["Dựng lại tài liệu riêng từ nhánh đã push"] --> B["Đối chiếu từng câu mới hoặc sửa với luật và mã nguồn"]
  B --> C["Kiểm số mục, số câu, dẫn chéo, neo faq"]
  C --> D["Mở HTML ở 360 và 1280 px, xem ảnh bước mới"]
  D --> E["Quét địa chỉ máy chủ, token, dữ liệu cá nhân"]
  E --> F{"Kết luận"}
  F -- "đạt" --> G["APPROVED"]
```

**Kết luận: APPROVED** (không có lỗi chặn; 3 ghi chú nhỏ ở mục 6, không bắt sửa).

Người kiểm: `qa-tester` (Sonnet 5.5), 28/12/2026. Mã kiểm: nhánh `DuyduyFedev46/osin-hdsd-os`, commit `f7dab78e` (ff-only từ origin).
Bản dựng riêng: `python3 scripts/guide_doc/render_doc.py --ports 84 --output-dir /tmp/cave-hdsd-hd4-qa` (cổng rảnh, hoàn tất 317,8 giây, 8 chương, 398 ảnh bước, PDF 62,9 MB). Ảnh QA để ở `/tmp/hd4-qa-shots/`, ngoài git.

## 1. Bảng câu × kết luận

Nguồn luật: `doc/business-process-spec.md` BR-BH-03 (dòng 391), BR-BH-28 (406), BR-BH-37 (410), BR-TT-04 (418), BR-HT (491–498), quyền (124–133); `doc/features/2026-12-27-shop-pause-underpaid-hold/02-stories.md` OS-1-AC1…AC9, OS-2-AC1…AC7; `doc/decisions.md:330`.

| Câu / mục | Điều khẳng định chính | Nguồn đối chiếu (file:line) | Kết luận |
|---|---|---|---|
| 5.2 ai bấm được | Chỉ Chủ và Quản lý; vai khác không thấy nút, gọi API bị 403 | `backend/apps/sales/migrations/0027_grant_pause_shop_ordering.py:8` (owner, manager); `backend/apps/sales/shop_ordering/api.py:49-67` (`require_perm`); `erp-console/.../ShopOrderingBanner.tsx:220-222` (dải nhận đơn chỉ hiện khi `can_toggle`); spec dòng 133 | ĐÚNG |
| 5.2 vị trí nút | Đầu màn Tổng quan, trên dải 5 thẻ | `OverviewScreen.tsx:176` | ĐÚNG |
| 5.2 hộp thoại, 5 lý do, nút | `Tạm ngưng nhận đơn Shop?`, `Lý do tạm ngưng *`, 5 lý do, `Thôi`, `Tạm ngưng`, không ô chữ tự do | `ShopOrderingBanner.tsx:60,98-121,244-246`; `view.ts:12-18`; `backend/apps/sales/models/shop_ordering.py:12-16` | ĐÚNG |
| 5.2 Nhật ký hoạt động | Bấm là ghi nhật ký, mở lại ghi số phút đã ngưng | `shop_ordering/services.py:90-96,119-127` (`record_audit`, `paused_minutes`); màn `audit-logs` có nhãn "Nhật ký hoạt động" | ĐÚNG |
| 5.2 dải báo | Ai vào Tổng quan cũng thấy dải vàng, giờ VN, lý do; Chủ/Quản lý thấy thêm người bấm và nút `Mở lại nhận đơn` | `ShopOrderingBanner.tsx:226-237`; `view.ts:38-52`; `shop_ordering/serializers.py:38-47` (`paused_by` chỉ cho người có quyền); `api.py:30-39` (GET cho mọi người đã đăng nhập) | ĐÚNG |
| 5.2 Shop thấy gì | Khách xem hàng, giỏ giữ; màn `Cá Về tạm ngưng nhận đơn online`, câu kèm số gọi lấy từ cấu hình, 3 nút `Gọi…`/`Liên hệ chúng tôi`, `Thử lại`, `Xem giỏ` | `frontend/.../CheckoutScreen.tsx:209-211` (`pickHotline` từ cấu hình), `847-893`; BR-BH-37; AC1 | ĐÚNG |
| 5.2 phân biệt lỗi 5xx | Lỗi khác 5xx hiện dải `Hệ thống đang bận nên chưa đặt được hàng…`, không báo "tạm ngưng" | `CheckoutScreen.tsx:720-723,946-962`; OS-1-AC8 | ĐÚNG |
| 5.2 đơn cũ chạy như thường | Đơn đã đặt vẫn thanh toán, gọi xác nhận, giao | BR-BH-37; chỉ `create_order` gọi `ensure_ordering_open` (`orders/services.py:526`) | ĐÚNG |
| 5.2 mở lại | `Mở lại nhận đơn?` → `Mở lại`, có hiệu lực ngay, không chờ bộ nhớ đệm | `ShopOrderingBanner.tsx:157,188`; `services.py:36-40` đọc thẳng DB, `NoStoreMixin` ở `api.py:70` | ĐÚNG |
| 5.3 không tự huỷ khi có tiền | Hết 30 phút chỉ tự huỷ đơn chưa có khoản tiền nào; đơn chuyển thiếu vẫn `Giữ chỗ`, giữ hàng | `orders/services.py:696-729`; `payments/services.py:229-262` (khoản khớp hoặc thiếu, trừ khoản đã hoàn hoặc có phiếu hoàn Chờ hoàn tiền/Đã hoàn tiền); `settings.py:282`; BR-BH-03 | ĐÚNG |
| 5.3 Cần chú ý, 24 giờ | Dòng đỏ `<N> đơn chuyển thiếu đang chờ xử lý`, tối đa 10 đơn, mã đơn · thiếu · quá giờ; từ 24 giờ báo khẩn, không tự huỷ; không lộ tên/SĐT/giá vốn | `attention_api.py:106-133` (`[:10]`, chỉ mã đơn và tiền), `settings.py:325`; `view.ts:75,101-146`; `AttentionBlock.tsx:75-103` | ĐÚNG |
| 5.3 chỉ Chủ thấy khối | "Màn Tổng quan của Chủ vựa" | `attention_api.py:39` (cần `sales.confirm_payment_manual`, chỉ Chủ theo spec dòng 129) | ĐÚNG |
| 5.3 Hàng chờ thanh toán | Chip vàng `Đơn quá giờ, đang giữ` và `Thiếu <số tiền>`; Chi tiết đơn `Còn giữ chỗ` = `Quá giờ, đang chờ xử lý tiền thiếu` | `PaymentQueueScreen.tsx:83-90`; `orders/messages.ts:63,65,211-212`; ảnh bước 3, 5 | ĐÚNG |
| 5.3 khách bù đủ | `Xác nhận đơn đủ tiền` → hộp `Xác nhận đơn đã đủ tiền`, nút `Xác nhận đơn đủ <tổng>`; chỉ Chủ | `orderDetailModel.ts:~205-215` (`confirm_order`); `messages.ts:262-265`; BR-TT-07 | ĐÚNG |
| 5.3 huỷ và hoàn | Nút `…` (`Thao tác khác`) → `Huỷ và hoàn phần đã trả`; 4 lý do; ghi chú tối đa 200 ký tự, không SĐT/số tài khoản; nút `Huỷ và lập phiếu hoàn tiền`; nhả hàng, `Đã huỷ`, phiếu `Chờ hoàn tiền`; làm được ngay không đợi hết 30 phút; Chủ hoặc Quản lý | `CancelUnderpaidModal.tsx:73-126`; `orderDetailModel.ts:41-46,121-122`; `messages.ts:154-168`; `orders/api.py:295-320` (đòi `cancel_paid_order` + `create_refund`); `orders/services.py:779-874`, đòi `BOOKED` và có tiền, không kiểm hết giờ; `next_steps.py:74-91` (`who: Quản lý, Chủ`); spec 124-125 | ĐÚNG |
| 5.3 cảnh báo nghi trùng | Giao dịch nghi trùng thì nhắc đối chiếu sao kê trước | `messages.ts:162-163`; `CancelUnderpaidModal.tsx:7` | ĐÚNG |
| 5.3 khách thấy gì | Không có nút tự huỷ, không tự báo đã trả (BR-BH-28); quá 30 phút: nhãn `Đã nhận một phần tiền`, tiêu đề `Cá Về đã nhận một phần tiền`, câu thiếu tiền, bảng `Tổng tiền đơn`/`Đã nhận`/`Còn thiếu`, nút `Gọi…`, `Tiếp tục mua`; không đồng hồ, QR, thông tin người nhận | `PaymentShortView.tsx:50-123` (không có đồng hồ, QR, người nhận, nút tự huỷ); `shop_state.py:39-45`; `shop_labels.py:20`; BR-BH-28 | ĐÚNG |
| 5.3 không hứa điều chưa làm | Không "khách tự báo đã trả", không "tự huỷ đơn thiếu sau N giờ" | Đọc hết 5 ghi chú và 10 lời thoại ảnh: chỉ nói nhắc khẩn trên màn hình, "hệ thống không tự huỷ đơn" | ĐÚNG |
| Câu 9 (sửa) | Quá 30 phút chưa có khoản nào khớp mã (kể cả quên/sai mã) → tự huỷ `Hết giờ giữ chỗ`; đã có khoản thiếu thì không tự huỷ (xem Câu 14); tiền về sau khi tự huỷ vào Hàng chờ; `Gắn vào đơn` đủ thì đi tiếp, thiếu thì giữ | `orders/services.py:696-729`; `payments/services.py:848-880` (`_attach_to_order`, đủ thì xuất hoá đơn, thiếu thì vẫn chờ); BR-BH-03, BR-TT-04/05/07/18 | ĐÚNG |
| Câu 13 (mới) | Cách tạm ngưng và mở lại | Như 5.2; dẫn nguồn `spec:133,410` đúng dòng | ĐÚNG |
| Câu 14 (mới) | Đơn chuyển thiếu không tự huỷ; hai cách khép đơn | Như 5.3; dẫn nguồn `spec:391,406,418,491-498` đúng dòng | ĐÚNG |
| Câu 12 (sửa nhẹ) | "Chờ hoàn" → "Chờ hoàn tiền"; "mục Hoàn tiền chờ chuyển" → "thẻ Phiếu hoàn tiền" | `enums.ts:71`; `OrdersSectionTabs.tsx:20`, `messages.ts:17`; trang vẫn ghi tiêu đề "Hoàn tiền chờ chuyển" (ảnh 5.3 bước 10) nhưng thẻ gọi là Phiếu hoàn tiền | ĐÚNG |
| Bảng 7.1a, 7.2, chương 4/5 (BR-BH-03, BR-BH-06, BR-BH-37, BR-TT-04), sơ đồ | Nhãn trạng thái `Giữ chỗ`, `Hết giờ giữ chỗ`, `Đã huỷ`, `Đã huỷ vì quá giờ thanh toán`; dòng quyền tạm ngưng; NV kho xem Tổng quan | `enums.ts:21-27`; `shop_labels.py:13-20`; `accounts/migrations/0003_grant_view_dashboard.py:2` (owner, manager, kho); `reports/dashboard_api.py:39` | ĐÚNG |

Không có câu nào KHÔNG CÓ NGUỒN hay SAI.

## 2. Đánh số, dẫn chéo, neo (AC theo việc 2)

Đọc từ HTML dựng ở cả 360 và 1280 px:
- Mục chương 5: `5.1` … `5.6` liền mạch, id `sec-ch5-5-1` … `sec-ch5-5-6`; 5.2, 5.3 mới; Gọi xác nhận thành 5.4, Điều phối giao hàng 5.5, Việc giao của tôi 5.6.
- Câu hỏi: 26 câu, số 1 → 26 liền mạch, 7 nhóm; Câu 13, 14 mới; các câu sau dời đúng thành 15 → 26.
- Dẫn chéo: "xem Câu 14" (ở Câu 9) trỏ đúng câu chuyển thiếu; "Mục 5.2" (Câu 13) và "Mục 5.3" (Câu 14) trỏ đúng; không còn chỗ nào trong `chapters.py`, `render_doc.py`, mã ERP/Shop, `doc/ops` trỏ tới số mục 5.x hay số câu cũ.
- Mục lục: mọi liên kết `#…` đều có đích (0 đích thiếu); neo `#faq` còn, mở `…html#faq` cuộn tới đầu mục (`top` = 15,7 px ở 360, 16,1 px ở 1280).

## 3. Ảnh bước mới (việc 3)

- 400 thẻ `<img>` nạp đủ ở cả hai khung (0 ảnh hỏng), 0 lỗi console, không cuộn ngang (`scrollWidth` = `innerWidth` = 360 và 1280).
- 5.2 (7 ảnh): dải `Shop đang nhận đơn` → nút `Tạm ngưng nhận đơn` → hộp thoại chọn lý do → nút đỏ `Tạm ngưng` → dải vàng `Shop đang tạm ngưng nhận đơn từ 02:50 28/12…` → nút `Mở lại nhận đơn` → hộp `Mở lại nhận đơn?`. Đúng màn hình đang mô tả, khoanh đỏ đúng chỗ.
- 5.3 (10 ảnh): Cần chú ý (2 đơn thiếu, 1 đơn quá 24 giờ) → bấm dòng → Hàng chờ thanh toán (chip `Đơn quá giờ, đang giữ`, `Thiếu 120.000 đ`) → quay Tổng quan → chọn đơn → Chi tiết đơn `Quá giờ, đang chờ xử lý tiền thiếu` → menu `…` → mục đỏ `Huỷ và hoàn phần đã trả` → hộp thoại có lý do → nút `Huỷ và lập phiếu hoàn tiền` → thẻ `Phiếu hoàn tiền` thấy phiếu `#4 QA-SO-13 80.000 đ Chờ hoàn tiền`. Đúng màn hình.
- Ảnh QA: `/tmp/hd4-qa-shots/sec-ch5-5-2-360.png`, `…-1280.png`, `sec-ch5-5-3-*.png`, `faq-*.png`, `sheet-5_2.png`, `sheet-5_3.png` (ngoài git).

## 4. AC5 — dữ liệu (việc 4)

- `grep -cE 'run\.app|web\.app|cave_erp_token|QaVideoPass'` trên HTML dựng: **0**; trên `chapters.py` và `e6_orders_payments.py`: **0**.
- Quét chữ trong HTML: 0 số điện thoại, 0 email, 0 ảnh nhúng base64, 0 `localhost`.
- Ảnh chỉ dùng dữ liệu giả: `Khách QA Giả 13`, SĐT `0900000013`, địa chỉ `QA-Địa chỉ giả số 13, đường Thử Nghiệm`, tên người bấm `Anh Lộc (Chủ vựa - giả)`, mã đơn `QA-SO-13`.

## 5. Kết quả cổng

- Giá vốn: không có ảnh hay câu nào hiện giá vốn (ảnh Tổng quan chỉ có thẻ doanh thu và giá trị tồn kho theo giá vốn là thẻ có sẵn của màn, không thuộc phần mới).
- Không có câu hứa điều chưa làm (AC4 đạt).
- AC1, AC2, AC3, AC4, AC5: ĐẠT.

## 6. Ghi chú nhỏ (không chặn, không bắt sửa)

1. **Câu 8** (mã giảm giá, không nằm trong diff): nói đơn "quá 30 phút khách không chuyển khoản" thì nhả lượt mã. Vẫn đúng, nhưng đơn đã chuyển thiếu thì giữ cả lượt mã (nhả khi huỷ qua `cancel_underpaid_order`, `orders/services.py:~815`). Có thể thêm một vế ở lần sửa sau.
2. Ảnh 5.3 bước 3–7 hiện SĐT giả `0900000013` và địa chỉ giả trên Chi tiết đơn. Hợp lệ theo luật dữ liệu giả, nhưng nếu muốn "không số điện thoại nào" tuyệt đối thì che ô đó khi chụp lại.
3. Ảnh 5.2 bước 5 ghi tên hiển thị `Anh Lộc (Chủ vựa - giả)`. Là tên tài khoản demo, có ghi "giả"; đổi thành tên trung tính nếu Duy muốn.

Còn lại cho điều phối: đăng bản dựng lên ERP staging `/guide/`; chưa đăng production (chờ Duy duyệt OS-1, OS-2); không chép vào `~/Documents/CaVe-HDSD`. Em không chạy `check_naming` hay PDF lại (dev đã chạy; QA chỉ dựng HTML/PDF mới và đối chiếu).
