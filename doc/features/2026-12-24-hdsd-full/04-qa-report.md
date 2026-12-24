# QA — HD-1 Tài liệu HDSD đầy đủ · lần 1 · 24/12/2026

```mermaid
flowchart TD
  A["Chạy lại lệnh sinh tài liệu và video nháp"] --> B["Soát mục lục, 50 ảnh mẫu, 66 rule, sơ đồ, dữ liệu giả"]
  B --> C{"Mọi tiêu chí đạt?"}
  C -- "Chưa: 3 ảnh sai khung, 2 chỗ lộ chữ nháp, 2 rule gán sai nguồn" --> D["Trả dev sửa rồi sinh lại"]
  C -- "Đạt" --> E["Gộp main, gửi Duy HTML và PDF"]
```

## Kết luận: REJECTED — AC2 (ảnh) chưa đạt: 3/50 ảnh mẫu khoanh đỏ sai chỗ hoặc nút bị cắt, 2 ảnh lộ chữ nháp; AC3 có 2 rule gán sai nguồn. Các AC còn lại đạt.

Phạm vi kiểm: nhánh `DuyduyFedev46/claude-hdsd-dev` @ ade4fce, đầu ra sinh 24/12 23:24 (bản sao kiểm ở `/tmp/hdsd-qa/orig/`, không commit). Không sửa code sản phẩm.

## Bảng AC × kết quả

| AC | Kết quả | Bằng chứng |
|---|---|---|
| AC1 thứ tự chương | ✅ | Đọc `<h3>` trong HTML: 1.1–1.7, 2.1, 3.1, 4.1–4.7, 5.1–5.4, 6.1–6.3, 7.1a/b, 7.2, 7.3 đúng thứ tự story. Gộp "mặt hàng + giá niêm yết" vào 1.4; 6.3 (báo cáo lãi lỗ) là mục thêm, không trái story. |
| AC2 ảnh từng bước | ❌ | 50 ảnh mẫu rải 6 chương có ảnh (ch0, ch7 không có ảnh theo thiết kế, chỉ `manifest.json`), xem bằng công cụ đọc ảnh. Lỗi ở mục "Lỗi AC2" bên dưới. Tự động: 381 `<img>` đều trỏ file có thật; 0 ảnh trắng; 7 ảnh trùng hệt (2 cặp liền nhau: `4_4-step-09/10`, `4_4-step-18/19`). |
| AC3 rule | ⚠️ | Đối chiếu 66 rule (63 mã duy nhất): 61 khớp; 2 gán sai nguồn, 3 mã không nằm trong 3 tài liệu được nêu. Chi tiết mục "AC3". |
| AC4 sơ đồ | ✅ (ghi nhận chữ nhỏ) | HTML: 9 thẻ `<svg>` inline, 0 tham chiếu `http(s)` ngoài (mở được khi chặn mạng). PDF 227 trang A4: sơ đồ tổng ở trang 2 hiện thành hình, chữ trích được. Chữ nhãn rất nhỏ khi in A4 (sơ đồ chiếm ~40% bề rộng trang, nhãn cỡ ~4 pt) — Low. |
| AC5 dữ liệu giả | ✅ (có lưu ý) | Quét chữ HTML: 0 SĐT, 0 email, 0 URL, 0 token/mật khẩu; không có `run.app`, `web.app`, `cave_erp_token`. Đọc mắt 50 ảnh: chỉ thấy `Lê Thị Mẫu`, `Khách QA Giả NN`, `0900000xxx`, `gia@example.test`, MST `0000000000` (bộ seed giả). Không có OCR (máy không có tesseract) nên 331 ảnh còn lại chưa soát từng ảnh. Lưu ý chữ nháp ở mục Lỗi AC2. |
| AC6 đầu ra | ✅ | `render_doc.py --ports 84 --chapter 4` exit 0, "Hoàn tất trong 109.2s · Số chương: 8 · Số ảnh: 381 · PDF 58.48 MB"; bìa ghi "TÀI LIỆU NỘI BỘ", ngày 24/12/2026 23:24, commit 83b21b0d; PDF 227 trang. |
| AC7 chạy lại | ✅ | Chạy riêng chương 4 chạy lại được, vẫn đủ 381 ảnh. Ca ngoài đường thuận: `--chapter 99` → exit 1, báo "Không tìm thấy chương '99'. Các mã hợp lệ: 0 (ch0) … 7 (ch7)". Low: hiện in cả traceback Python, nên bắt lỗi in một dòng. |
| AC8 video | ✅ | `render.py --session e4b_category_tree --ports 84 --draft` exit 0, xuất `E4B-category_tree.mp4` (130,7 s). |

## Lỗi AC2 (ảnh)

| # | Mức | Ảnh | Lỗi |
|---|---|---|---|
| A1 | High | `ch4/4_1-step-11.png` | Câu hướng dẫn "bấm nút Kết thúc khuyến mãi" nhưng nút bị thẻ cắt mất bên phải, khung đỏ chỉ bao một mẩu nút có chữ "K". Khách đọc không thấy nút cần bấm. Tái hiện: phóng vùng (600,420)–(1440,760) của ảnh. Cần sửa bố cục chụp (cuộn ngang, chụp vùng rộng hơn) hoặc là lỗi giao diện cần báo riêng. |
| A2 | High | `ch1/1_4-step-16.png` | Câu "Chọn giảm theo mặt hàng hoặc tổng đơn" nhưng khung đỏ nằm ở ô "Tên ưu đãi" (đang tô hồng), không phải nhóm nút chọn "Áp dụng cho". |
| A3 | High | `ch4/4_4-step-18.png` | Câu "Gõ nhanh tên phường rồi chọn Phan Thiết" nhưng ảnh là form đã cuộn tới ô tên/SĐT, nền mờ, không có khung đỏ, không thấy ô phường. |
| A4 | Medium | `ch4/4_7-step-07.png` | Ảnh trang chính sách lộ chữ nháp "[Do legal-vn soạn. Lộc xác nhận các trường hợp như hàng đã rã đông, bảo quản sai.]". Cần thay bằng nội dung giả hoàn chỉnh hoặc cuộn đoạn khác. |
| A5 | Medium | `ch5/5_2-step-09.png` | Lộ chữ nháp "[QA] Kịch bản giả cho tình huống FIRST_ORDER / GENERAL" (mã kỹ thuật thô, không phải chữ thật). Nên seed kịch bản gọi bằng câu tiếng Việt đời thường. |
| A6 | Low | `ch4/4_5-step-07.png`, `ch6/6_2-step-06.png` | Khung đỏ không khớp câu: câu nói "trang ẩn tên, SĐT, địa chỉ" / "trợ lý AI không đọc dữ liệu cá nhân" nhưng khung chỉ nút "Sao chép mã đơn" / cả trang khách. |
| A7 | Low | `ch1/1_4-step-06.png` | Câu nhắc công tắc "Ảnh minh hoạ" nhưng khung bao cả hộp thoại. |
| A8 | Low | 46/381 ảnh không có pixel khoanh đỏ | Phần lớn là bước mở trang (`step-01`) hoặc cuộn, chấp nhận được; nhưng có bước bấm đổi thẻ không khoanh: `ch5/5_1-step-07` (thẻ Hàng chờ thanh toán), `ch1/1_4-step-11` (thẻ Nhóm hàng). Danh sách đầy đủ tái tạo bằng quét màu `#DC2626` < 200 điểm ảnh. |

Số liệu mẫu: 50 ảnh = ch1 14, ch2 5, ch3 5, ch4 12, ch5 8, ch6 6. Ảnh khớp màn và câu, không trắng/không toast lỗi/không đang tải: 41 ảnh; lỗi A1–A5: 5 ảnh (10%). Toast thành công ("Đã tạo nhóm hàng", "Đã giao xong…") xuất hiện ở vài ảnh, đúng ngữ cảnh, không tính lỗi.

## AC3 — đối chiếu 66 rule

Nguồn: `doc/business-process-spec.md`, `doc/decisions.md`, `doc/features/2026-12-12-shop-category-rename/{01-analysis,02-stories}.md` (BR-DM-34…44 định nghĩa ở 01-analysis, story sửa lại: Cấp đông, nhắc >50% không chặn, 7 ngày giá gạch).

- **Khớp (61 dòng)**: toàn bộ BR-PQ, BR-DM-01…44, BR-MH, BR-GV, BR-LO, BR-KK, BR-HV, BR-BH, BR-TT, BR-GH-01/04/05, BR-HT, BR-BC, BR-ND-20; nội dung không trái, mã phụ trong ngoặc (BR-DM-03/05/06/07/08/18/22/23, BR-LO-03/05/07, BR-HV-03/04, BR-TT-03/05/06/07/18, BR-BH-02/07/10/11/21/24/26/27/28/31…) đều có thật.
- **R1 (Medium) — #64, Phụ lục BR-PQ-12**: viết "Giá vốn chỉ dành cho Chủ vựa; dữ liệu cá nhân… tuyệt đối không xuất hiện trên trang công khai…". Trong spec (dòng 198) BR-PQ-12 chỉ nói phạm vi phải kiểm ở queryset/serializer, không phải giao diện. Ý giá vốn/PII là bất biến 1 và 9 trong AGENTS.md, BR-BH-26, BR-DM-25. Cần đổi mã hoặc ghi nguồn đúng.
- **R2 (Medium) — #53, BR-GH-06**: thêm "số điện thoại khách ẩn lúc chờ lấy và tự ẩn lại sau 7 ngày kể từ khi giao xong". Spec BR-GH-06 không có ý này; nó có thật ở `doc/features/2026-10-01-pham-vi-du-lieu-khach/03-dev-notes.md` (yêu cầu Duy) nhưng chưa vào spec/decisions. Cần gán nguồn đúng hoặc bỏ, vì AC3 cấm thêm điều chưa có ở các tài liệu trên.
- **R3 (Low) — #20, BR-ND-13** (kèm BR-ND-03/15/16): không nằm trong 3 tài liệu quy định; định nghĩa ở `doc/features/2026-09-28-cms-viet-bai/01-analysis.md:267`. Nội dung đúng (5 mục tự kiểm, máy quét SĐT/giá vốn). Ghi nguồn hoặc xin Duy xác nhận mở rộng danh sách nguồn.
- **R4 (Low) — #52, BR-GH-01**: ghép thêm ý tem in 4 số cuối SĐT (decisions.md:232) và khối lượng soạn (BR-GH-03) dưới mã BR-GH-01 (spec chỉ nói người giao là nhân viên nội bộ). Nội dung đúng, mã ghép hơi rộng. Tương tự #50 BR-TT-02 gộp ý BR-TT-03/06.
- **R5 (Low)**: 3 mã lặp giữa chương (BR-PQ-10, BR-PQ-12, BR-BH-05 ở Chương 0/4 và Phụ lục) nên "66 quy tắc" thực là 63 mã duy nhất; bìa nên ghi "66 mục".

Kiểm chéo thêm: BR-DM-34 trong tài liệu ghi thứ tự Hot deal, Tươi sống, Cấp đông, Ngâm tương (theo 02-stories sau N2) khác 01-analysis (không có Cấp đông). Dùng bản story là đúng, không tính lỗi.

## Lệnh đã chạy (20 dòng cuối)

`python3 scripts/guide_doc/render_doc.py --ports 84 --chapter 99` → **exit 1**
```
  File ".../chapters.py", line 786, in resolve_chapters
    raise ValueError(f"Không tìm thấy chương {selector!r}. Các mã hợp lệ: {valid}")
ValueError: Không tìm thấy chương '99'. Các mã hợp lệ: 0 (ch0), 1 (ch1), 2 (ch2), 3 (ch3), 4 (ch4), 5 (ch5), 6 (ch6), 7 (ch7)
EXIT=1
```

`python3 scripts/guide_doc/render_doc.py --ports 84 --chapter 4` → **exit 0**
```
[capture] Đang chụp S5 — Chính sách, Góc bếp, liên hệ (390x844)...
[doc] Đã ghi HTML offline: /Users/dangthiduyen/Documents/CaVe-HDSD/HDSD-Ca-Ve.html
[doc] Đang xuất PDF khổ A4: /Users/dangthiduyen/Documents/CaVe-HDSD/HDSD-Ca-Ve.pdf...
[done] Hoàn tất trong 109.2s · Số chương: 8 · Số ảnh: 381 · HTML: …/HDSD-Ca-Ve.html · PDF: …/HDSD-Ca-Ve.pdf (58.48 MB)
EXIT=0
```

`python3 scripts/guide_video/render.py --session e4b_category_tree --ports 84 --draft` → **exit 0**
```
[recorder] Đang quay E4B — Cây nhóm hàng hai cấp (1440x900)...
[compose] Đang dựng E4B-category_tree.mp4 (1920x1080, 130.7s)...
[done] Đã xuất: /Users/dangthiduyen/Movies/CaVe-HDSD/E4B-category_tree.mp4
[index] Mục lục (1 vừa xuất): /Users/dangthiduyen/Movies/CaVe-HDSD/index.html
EXIT=0
```

## Việc trả dev (vòng 1)

1. Sửa A1, A2, A3 (chụp lại đúng phần tử, nút không bị cắt), A4, A5 (nội dung seed giả hoàn chỉnh); nên rà A6–A8.
2. Sửa R1, R2 (gán mã/nguồn đúng hoặc bỏ phần thêm), ghi nguồn R3.
3. Tuỳ chọn: bắt lỗi `--chapter` sai thành một dòng, phóng sơ đồ tổng cho dễ đọc khi in A4.
4. Sau khi sinh lại, QA kiểm lại các ảnh A1–A5 và hai rule R1–R2 (vòng 2).
