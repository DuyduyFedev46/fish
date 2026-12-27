# Đồng bộ business-process-spec với các quyết định đã duyệt — Phân tích nghiệp vụ

```mermaid
flowchart TD
  A["QA hướng dẫn sử dụng thấy mã luật chưa có trong spec"] --> B["Tìm hồ sơ gốc của từng mã"]
  B --> C{"Duy đã duyệt và code đã làm?"}
  C -- "rồi" --> D["Chép vào spec đúng khuôn, ghi nguồn"]
  C -- "chưa" --> E["Để ngoài, ghi lý do"]
  D --> F["Sửa câu cũ lệch quyết định: đuôi lô 0,5 kg"]
  F --> G{"Duy xem lại bản chép?"}
  E --> G
  G -- "đồng ý" --> H["Spec khớp quyết định"]
  G -- "sửa" --> B
```

> BA · 2026-12-28 (làm ngày 27/12) · Trạng thái: **CHỜ DUYỆT** (chỉ chép lại cái đã duyệt, không đặt luật mới)
> Việc của điều phối viên: task `task_6c1297b13fa0`. Nguồn yêu cầu: `doc/features/2026-12-26-hdsd-faq/04-qa-report.md:100, 141`.

## 1. Phạm vi

- Chép BR-DM-34…44 (danh mục Shop, Hot deal, Ngâm tương), BR-GH-07 (huỷ đơn theo phiếu giao) vào
  `doc/business-process-spec.md`; sửa BR-DM-01 theo BR-DM-43; sửa BR-BH-23 "đuôi lô" từ 1 kg thành 0,5 kg.
- Không sửa `doc/decisions.md`, không đụng code. Câu chữ lấy theo bản đã duyệt, chỗ nào bản phân tích ghi "chờ" thì lấy theo
  câu Duy chốt và theo code đã lên production (`api:v34`, 24/12).

## 2. Mã đã chép

Nguồn chung của BR-DM-34…44: `doc/features/2026-12-12-shop-category-rename/01-analysis.md` mục 6 (dòng 211–231) và mục
"Duy chốt 20/12" (dòng 356–366); `02-stories.md` "Luật chốt" L1–L9 (dòng 86–98); `doc/decisions.md:319-328` (2026-12-20).

| Mã | Dòng spec | Nguồn bản gốc | Duyệt ở đâu | Khác bản gốc chỗ nào |
|---|---|---|---|---|
| BR-DM-01 (sửa) | 236 | 01-analysis:224 (BR-DM-43 sửa BR-DM-01) | Duy chốt N5 (01-analysis:362) | Chỉ đổi vế "combo bán theo combo" thành "chữ đơn vị mặc định combo, Chủ đặt được tên khác"; giữ ghi chú sửa 10/10, thêm ghi chú sửa 20/12 |
| BR-DM-34 | 260 | 01-analysis:215 | Lộc trả lời câu 6 (01-analysis:33), Duy chốt N1 (01-analysis:359) | **Thêm "Cấp đông"** vào cấp 1 (sau Tươi sống, trước Ngâm tương, mặc định) theo Duy chốt N1; ghi rõ Hot deal ẩn khi không có món (CR-7-AC10) |
| BR-DM-35 | 261 | 01-analysis:216 | Cả bản phân tích ĐÃ DUYỆT 20/12 (01-analysis:22) | Thêm câu báo lỗi cấp 3 theo CR-1-AC5; nghĩa không đổi |
| BR-DM-36 | 262 | 01-analysis:217 | Lộc câu 1, Duy chốt N1 | Bản gốc ghi "Hàng cấp đông vào mục Cấp đông **khi có**"; nay Duy đã cho tạo nhóm "Cấp đông" nên ghi thẳng, kèm ví dụ cá hồi Na Uy |
| BR-DM-37 | 263 | 01-analysis:218 | Lộc câu 2, 3; Duy chốt N4, N8 | Thêm "tới ngày bắt buộc", giờ 00:00–23:59 (L2), áp cả combo (CR-5-AC3), món ngừng bán/"Sắp có" không đặt được (CR-5-AC22). Câu cũ "Hot deal là nhãn, không đổi giá" chỉ có ở bản nháp 12/12 của hồ sơ (`git show 73d972c1`), **chưa từng vào spec**, nên không có câu nào trong spec để thay |
| BR-DM-38 | 264 | 01-analysis:219 | Lộc câu 2; Duy chốt Q-L4 (01-analysis:366), L4, L5 | Bản gốc ghi "Shop hiện giá niêm yết gạch ngang"; nay theo Q-L4: giá gạch là giá niêm yết ngày ngay trước đợt và chỉ hiện khi đủ **7 ngày liền** cùng giá, không đủ thì không gạch, không %. Thứ tự: theo code `backend/apps/catalog/items/shop_api.py:72-75` (hết hàng cuối, rồi mức giảm so với giá niêm yết). Thêm "không tạo được nhóm tên Hot deal" (CR-1-AC9). Câu cũ "v1 không hiện giá gạch" cũng chỉ ở bản nháp 12/12, chưa vào spec |
| BR-DM-39 | 265 | 01-analysis:220 | Duy chốt N10/Q-L3 (01-analysis:366), L3 | **Đổi vế trần**: bản gốc "mức giảm không quá 50%" (chờ 05-phap-ly); Duy chốt "nhắc, không chặn" (code `settings.py:434` `PROMOTION_WARN_DISCOUNT_PERCENT`, CR-5-AC10). Thêm các kiểm có trong code: đủ giá niêm yết cả kỳ, từ ngày ≥ hôm nay (`backend/apps/catalog/promotions/services.py:275-339`); kỳ chưa chạy thì huỷ, đang chạy thì kết thúc sớm (`backend/apps/catalog/models/promotions.py:1-6`) |
| BR-DM-40 | 266 | 01-analysis:221 | Duy chốt N3/Q-L2 (01-analysis:360) | Bỏ chữ "PA, chờ N3"; thêm "không cắt khuyến mãi" và "tính trên cả đơn" theo CR-9-AC3, AC4 và `backend/apps/sales/orders/discount_cap.py:1-6` |
| BR-DM-41 | 267 | 01-analysis:222 | Bản phân tích ĐÃ DUYỆT 20/12 | Thêm "kể cả khi có lợi cho khách" (CR-8-AC4); code `PRICE_CHANGED` ở `backend/apps/sales/orders/services.py:427` |
| BR-DM-42 | 268 | 01-analysis:223 | Bản phân tích ĐÃ DUYỆT 20/12 | Viết "quyền xem giá vốn" thay tên kỹ thuật `view_cost`; nghĩa không đổi |
| BR-DM-43 | 269 | 01-analysis:224 | Duy chốt N5 | Bỏ "chờ N5"; thêm giới hạn 10 chữ cái và luật chữ công khai theo code `backend/apps/catalog/items/serializers.py:238-250`; SIMPLE không đặt được tên đơn vị (`serializers.py:276-281`) |
| BR-DM-44 | 270 | 01-analysis:225 | Duy chốt N9; L7 | Thêm "huỷ" và "kết thúc sớm phải chọn lý do" (L7, `models/promotions.py` `EndReason`) |
| BR-GH-07 | 459 | `doc/features/2026-09-24-erp-console-noi-that/01-analysis.md:411`; story S14 (`02-stories.md:494-516`) | Hai file đều **ĐÃ DUYỆT** (Duy 2026-09-24, dòng 2 mỗi file) | Thêm chi tiết đã làm trong code: chưa có phiếu hoặc phiếu Chờ gọi xác nhận cũng huỷ được; huỷ từ Giao thất bại không hoàn kho (Q8b) — `backend/apps/sales/orders/services.py:747-750, 905-924`. Ghi chú rằng đề xuất đổi luật ở `2026-10-01-huy-don-dang-giao/` vẫn CHỜ DUYỆT nên không chép |
| BR-BH-23 (sửa) | 401 | spec cũ "đuôi lô dưới 1 kg" | `doc/decisions.md:281` (0,5 kg, thay ngưỡng "đuôi lô dưới 1 kg") và `:285` (0,5 kg áp mọi nơi), Duy 14/11 | Đổi 1 kg → 0,5 kg, thêm ghi chú "sửa, (D) 2026-11-14". Quét cả spec: không còn chỗ nào ghi tối thiểu 1 kg cho món theo kg (BR-BH-22 đã đúng; dòng 227 chỉ là ví dụ thành phần combo "1kg tôm") |

## 3. Chưa chép, vì sao

Không có mã nào trong danh sách giao bị để lại: mọi chỗ "chờ N3", "chờ N5", "chờ 05-phap-ly" đã được Duy chốt ngày 20/12
và code đã lên production.

Ngoài phạm vi, chỉ ghi để điều phối viên biết (không chép):

| Mã | Vì sao chưa chép |
|---|---|
| BR-DM-09 | QA HD-3 nhắc (`04-qa-report.md:100`) nhưng không có trong danh sách giao việc này. Cần giao riêng nếu muốn |
| BR-GH-08 | Cùng hồ sơ 24/09 với BR-GH-07, đã duyệt, nhưng không nằm trong việc này |
| Luật "Sắp có" của món ngâm tương (L8) | Duy chốt N6 nhưng chưa có mã BR trong hồ sơ; không tự đặt mã |

## 4. Giả định và câu hỏi

- 🟡 **Việc ghi spec đã được Duy cho phép.** `02-stories.md:84` dặn "hỏi Duy trước khi ghi" BR-DM-34…44; em coi việc điều phối
  viên giao task này là đã có lệnh đó. Nếu chưa, Duy xem bảng mục 2 rồi duyệt hoặc cho bỏ.
- 🟡 Nhãn nguồn: rule Lộc nói và Duy chốt ghi "(L + D)"; rule do BA đề xuất nằm trong bản phân tích đã duyệt ghi
  "(PA, Duy duyệt 2026-12-20)", giống cách BR-BH-20, BR-GH-24 đang ghi.
- Không có câu hỏi 🔴.
