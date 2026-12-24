# HD-1 — Nhật ký phát triển tài liệu hướng dẫn sử dụng đầy đủ Cá Về (HDSD)

```mermaid
flowchart TD
  A["Thêm chế độ chụp ảnh khoanh đỏ vào công cụ quay"] --> B["Viết các kịch bản thiếu: cây nhóm hàng, Hot deal, nội dung, cài app, lãi lỗ"]
  B --> C["Soạn nội dung 8 chương, sơ đồ luồng và 74 mục quy tắc nghiệp vụ"]
  C --> D["Dựng bộ máy chủ thử dữ liệu giả ở cổng 8400/8401/8402"]
  D --> E["Xuất tệp HTML mở không cần mạng và tệp PDF khổ A4"]
  E --> F{"Cổng kiểm chứng và QA đạt?"}
  F -- "Vòng 1 góp ý ảnh và nguồn quy tắc" --> G["Sửa khung khoanh Top Layer, cuộn bảng ngang, làm sạch câu chữ mẫu, tách nguồn quy tắc"]
  G --> D
  F -- "Đạt" --> H["Bàn giao điều phối viên và QA nghiệm thu"]
```

## 1. Đã thực hiện (`fe-dev` — HD-1)

### 1.1. Chế độ chụp ảnh khoanh đỏ cho kịch bản (`scripts/guide_video/recorder.py`)
- Bổ sung `CaptureStepRunner` (kế thừa `LiveStepRunner`), `CapturedStep`, `CaptureResult`, hàm `capture_session(...)` và tham số tuỳ chọn `capture_dir` trên `record_session(...)`.
- Khi chạy ở chế độ chụp:
  - Không gọi tổng hợp giọng đọc (`gTTS` / `edge-tts`), không quay screencast video, không chờ theo độ dài âm thanh; dùng chung một phiên trình duyệt Chromium cho cả đợt chụp.
  - Chờ mạng đứng yên (`networkidle`) và hết trạng thái đang tải (`[aria-busy="true"]`, `.sk`) trước khi chụp để không dính khung xương tải trang.
  - Khung khoanh đỏ (`#DC2626`) và huy hiệu số bước dùng `popover="manual"` (`showPopover()`) để luôn nổi trên cùng của Top Layer trình duyệt, hiển thị rõ ràng cả bên trên các tấm trượt/hộp thoại `<dialog open>` của HTML5.
  - Tự phát hiện và cuộn ngang/dọc mọi khung cuộn cha (`overflow: auto | scroll`, ví dụ `.lt-scroll` của bảng ERP) trước khi đo toạ độ, đảm bảo nút ở cột cuối không bao giờ bị cắt mất.
  - Hỗ trợ điền chuẩn các ô `<input type="date">` trong `LiveStepRunner.type()` cho cả chế độ quay video lẫn chụp ảnh.
  - Quét chặn rò trường giá vốn (`landed_unit_cost`, `purchase_rate`) trên mọi kịch bản công khai của Shop (`internal=False`), đồng thời quét `document.body.innerText` ở từng bức ảnh chụp để chặn tuyệt đối các chuỗi nháp (`[QA]`, `legal-vn`, `Lộc xác nhận`, `TODO`).

### 1.2. Bật cờ cài app staging cho bản build tĩnh ERP (`scripts/guide_video/stack.py`)
- Theo cho phép của điều phối viên, thêm `"NEXT_PUBLIC_PWA_MODE": "staging"` vào `erp_env` và khoá `"erp_pwa_mode": "staging"` vào `expected_meta` trong `ensure_static_builds` (`scripts/guide_video/stack.py:523-556`) để kịch bản `e14_install_erp_app` hiển thị đúng thanh gợi ý cài đặt và trang `/install-app/` của ERP (giống cấu hình sẵn có của Shop). Không sửa logic nào khác của `stack.py`.

### 1.3. Kịch bản mới, làm sạch câu chữ mẫu qua API và chỉnh kịch bản dùng chung (`scripts/guide_video/sessions/`)
- `e4b_category_tree.py` (`E4B`, ERP 1440 px): mở thẻ Nhóm hàng, tạo nhóm cấp 1 "Tươi sống" có thứ tự và câu mô tả mục, tạo nhóm con cấp 2, sửa nhóm cũ ("Cá", "Hải sản") gắn vào nhóm cha mà vẫn giữ nguyên đường dẫn cũ, xem bảng cây 2 cấp và quy tắc ẩn nhóm rỗng trên Shop.
- `e12_hot_deal.py` (`E12`, ERP 1440 px — gộp việc video V4): mở trang chi tiết món, bấm "Đặt giá khuyến mãi", nhập giá giảm, từ ngày, tới ngày, xem khối tóm tắt mức giảm + điều kiện hiện giá gạch 7 ngày, lưu kỳ "Đang chạy", xem bảng lịch sử kỳ và bấm "Kết thúc khuyến mãi" bắt buộc chọn lý do.
- `s6_hot_deal.py` (`S6`, Shop 390 px — gộp việc video V4): xem ô "Hot deal" đứng đầu trang chủ và dải món giảm giá, mở `/shop/?deal=hot` đối chiếu thẻ món đủ điều kiện 7 ngày (hiện giá gạch, `%` làm tròn xuống, hạn kết thúc) với thẻ món mới đổi giá niêm yết trong 7 ngày gần đây (chỉ hiện nhãn Hot deal, không gạch giá) và trang chi tiết sản phẩm.
- `e13_cms_content.py` (`E13`, ERP 1440 px): lọc và mở trang chính sách bắt buộc ("Chính sách thanh toán", khoá vai trò trang pháp lý), trang "Banner trang chủ" (`home-banner`), màn "Quản lý chuyên mục" (`/content/categories/`) và bài viết Góc bếp gắn thẻ mặt hàng trực tiếp.
- `e14_install_erp_app.py` (`E14`, ERP 1440 px): thanh gợi ý "Cài app Cá Về Quản lý" đầu trang và trang `/install-app/` (hướng dẫn máy tính Chrome/Edge, iPhone Safari, Android Chrome).
- `e15_profit_report.py` (`E15`, ERP 1440 px): màn Báo cáo lãi lỗ (`/reports/`) khoá riêng cho Chủ vựa — chọn tháng, xem Cấu thành lãi, bảng Lãi lỗ theo lô và hộp chi tiết từng lô tách riêng hao hụt/hàng hỏng tham khảo.
- `_demo_polish.py`: tiện ích gọi API local (`runner.api` tới `/api/content/entries/` và `/api/confirmation/scripts/`) trên DB tạm trước khi quay/chụp để thay các đoạn ngoặc nháp trong trang chính sách CMS và kịch bản gọi bằng câu chữ tiếng Việt đời thường hoàn chỉnh mà không đụng vào `backend/` hay dữ liệu seed gốc.
- Cập nhật `s1_browse.py`, `s2_checkout.py`, `s3_lookup.py`, `s5_policies_kitchen.py`, `e4_catalog_prices.py`, `e6_orders_payments.py`, `e7_confirmation.py`, `e10_customers.py` để mọi bước bấm/đổi thẻ/hộp thoại đều khoanh đỏ đúng phần tử nhắc trong câu hướng dẫn.

### 1.4. Công cụ ghép tài liệu HTML offline + PDF (`scripts/guide_doc/`)
- `chapters.py`: khai báo trọn bộ 8 chương đúng thứ tự vận hành của `HD-1-AC1` (Chương 0 Tổng quan và vai trò · Chương 1 Cài đặt ban đầu · Chương 2 Mua hàng và nhập lô · Chương 3 Kho, lô, kiểm kê, hàng hoàn · Chương 4 Bán hàng · Chương 5 Xử lý đơn · Chương 6 Sau bán · Chương 7 Phụ lục), gồm 1 sơ đồ tổng + 8 sơ đồ đầu chương, đoạn "Ai làm, khi nào", 23 tiểu mục chụp ảnh từ kịch bản, **74 mục quy tắc (71 mã duy nhất)** kèm trích dẫn nguồn rõ ràng, bảng trạng thái chứng từ, bảng ma trận vai trò × việc chính và 8 câu hỏi thường gặp.
- `render_doc.py`:
  - Tải một lần gói `mermaid@11.17.2` (`https://cdn.jsdelivr.net/npm/mermaid@11.17.2/dist/mermaid.min.js`) lưu đệm tại `/tmp/cave-guide-doc-cache/mermaid-11.17.2.min.js` (không commit vào repo), dựng toàn bộ 9 sơ đồ Mermaid thành thẻ `<svg>` tĩnh bằng Playwright và nhúng inline vào HTML. Tệp HTML và PDF đầu ra hoàn toàn không tham chiếu CDN; nếu chạy khi mất mạng và chưa có cache thì in cảnh báo và hiện khối chữ sơ đồ, không làm gãy lệnh.
  - Sơ đồ quy trình tổng thể (`#master-flow`) được trình bày trên trang A4 riêng với cỡ chữ in thực tế ~12,1 pt (lớn hơn ngưỡng tối thiểu 11 pt).
  - Hỗ trợ dựng toàn bộ (`--ports 84`) hoặc chụp lại riêng từng chương (`--ports 84 --chapter <mã>`); bắt gọn lỗi `--chapter` không hợp lệ thành một dòng thông báo tiếng Việt, exit 1 không in traceback.
  - Tự quét chặn nếu HTML có chứa chuỗi môi trường thật, khoá đăng nhập hoặc chuỗi nháp (`run.app`, `web.app`, `cave_erp_token`, `cdn.jsdelivr`, `[QA]`, `legal-vn`, `Lộc xác nhận`, `TODO`).
- `README.md` và cập nhật `scripts/guide_video/README.md`.

## 2. Đã sửa theo phản hồi QA vòng 1

- **A1 (`ch4/4_1-step-11.png`):** bổ sung tự cuộn ngang vùng `.lt-scroll` trong `CaptureStepRunner._scroll_and_measure`, nút `"Kết thúc khuyến mãi"` hiển thị trọn vẹn cùng khung đỏ; ghi nhận lỗi tràn ngang của ERP ở mục 4 bên dưới.
- **A2 (`ch1/1_4-step-16.png`):** đổi bộ chọn sang `[role='radiogroup']:has(input[name='apply_on'])` để khoanh đúng nhóm nút chọn `"Áp dụng cho"`.
- **A3 (`ch4/4_4-step-18.png`, `4_4-step-19.png`):** nâng lớp phủ khoanh đỏ lên Top Layer bằng `popover="manual"` để khung đỏ hiện rõ trên tấm trượt `<dialog open>`, đồng thời cuộn khối địa chỉ lên trên trước khi mở bảng chọn để thấy rõ ô `"Tỉnh Lâm Đồng"` và `"Phường/xã"` phía sau. Toàn bộ 381 ảnh không còn cặp ảnh liền kề nào trùng nhau (`0` cặp trùng liền kề).
- **A4 (`ch4/4_7-step-07.png`) & A5 (`ch5/5_2-step-09.png`):** cập nhật nội dung giả hoàn chỉnh qua `runner.api` trong `_demo_polish.py` trước khi chụp và bật cổng quét chữ hiển thị trên DOM + HTML đầu ra không còn `[QA]`, `legal-vn`, `Lộc xác nhận`, `TODO`.
- **A6, A7, A8:** chỉnh khung khoanh khớp câu hướng dẫn tại `4_5-step-07.png` (khối tiêu đề mã đơn công khai), `6_2-step-06.png` (khối Liên hệ của khách), `1_4-step-06.png` (hàng công tắc `"Ảnh minh hoạ"`), `5_1-step-07.png` (bấm trực tiếp thẻ `"Hàng chờ thanh toán"`), `1_4-step-11.png` (khoanh thanh 4 thẻ quản lý danh mục) và `4_3-step-15.png` (giữ khung đỏ ô tìm sau khi nhấn Enter). Mọi bước thao tác khác `goto`/`scroll` đều có khung đỏ (`0` bước thiếu khung).
- **R1 – R5:** viết lại `BR-PQ-12` đúng nguyên văn spec dòng 198 và tách riêng mục `"Bất biến 1 & 9"` (kèm `BR-BH-26`, `BR-DM-25`, nguồn `AGENTS.md`); tách quy tắc ẩn SĐT sau 7 ngày của nhân viên giao sang mã `SR-PII-02` ghi nguồn `doc/features/2026-10-01-pham-vi-du-lieu-khach/`; tách rõ các mã gộp `BR-ND-16`/`BR-ND-20`/`BR-ND-03`/`BR-ND-13`, `BR-TT-02`/`BR-TT-03`/`BR-TT-06`, `BR-GH-01`/`BR-GH-03`/`Tem giao hàng` kèm nguồn; trang bìa hiển thị chính xác `"74 mục quy tắc (71 mã)"`.

## 3. Số liệu kết quả chạy thật (`--ports 84`, ref `origin/main` @ `83b21b0d`)

| Chỉ số | Kết quả |
|---|---|
| Số chương | **8 chương** (Chương 0 → Chương 7) |
| Số tiểu mục có kịch bản chụp ảnh | **23 kịch bản** (17 ERP + 6 Shop) |
| Tổng số ảnh chụp thật có khoanh đỏ | **381 ảnh PNG** (`~/Documents/CaVe-HDSD/img/ch1..ch6/*.png`, `0` cặp ảnh liền kề trùng nhau) |
| Số sơ đồ Mermaid inline SVG | **9 sơ đồ** (1 sơ đồ tổng cỡ chữ in ~12,1 pt chiếm trang A4 riêng + 8 sơ đồ đầu chương) |
| Số quy tắc nghiệp vụ | **74 mục quy tắc (71 mã duy nhất)** trong 8 hộp "Quy tắc cần nhớ" |
| Tệp HTML offline | `~/Documents/CaVe-HDSD/HDSD-Ca-Ve.html` |
| Tệp PDF khổ A4 | `~/Documents/CaVe-HDSD/HDSD-Ca-Ve.pdf` (**232 trang**, **58,92 MB**) |
| Thời gian chạy toàn bộ (sau khi cache build) | **290,9 giây (~4 phút 51 giây)** |

## 4. Lỗi giao diện phát hiện (không tự sửa ngoài phạm vi file của spec)

- **Bảng lịch sử "Giá khuyến mãi" trên trang chi tiết mặt hàng ERP bị tràn ngang ở màn hình máy tính 1440 px (`A1`):**
  - Vị trí mã nguồn:
    - `erp-console/features/catalog/promotions/components/PromotionSection.tsx:46-148` (khai báo 8 cột cho bảng lịch sử khuyến mãi, có gắn `hideBelow: "wide"` trên cột `created_by` tại dòng 80 và `end_reason` tại dòng 86) và `PromotionSection.tsx:178-202` (render `<DataTable>` **không bật cờ `dense`** bên trong cột chính rộng ~820 px của bố cục 2 cột `DetailPage` tại `erp-console/features/catalog/components/ItemDetailScreen.tsx`).
    - `erp-console/shared/ui/list/DataTable.tsx:33-35` & `235` và `erp-console/shared/ui/globals.css:615` (`hideBelow` theo thiết kế dành cho bảng `dense` theo container query `lt-list`; khi bảng thường 8 cột đặt trong cột trái ~820 px ở viewport 1440 px, chiều rộng bảng vượt quá khung `.lt-scroll { overflow-x: auto }` khiến nút `"Kết thúc khuyến mãi"` ở cột phải cùng bị khuất một phần nếu người dùng chưa cuộn ngang bảng).
  - Xử lý trong tài liệu HDSD: giữ nguyên không đụng `erp-console/`; bộ chụp tự cuộn ngang `.lt-scroll` để nút `"Kết thúc khuyến mãi"` hiển thị đầy đủ trong ảnh hướng dẫn.

## 5. Chỗ còn lưu ý / phạm vi ngoài story

- Các tệp sinh ra (`HDSD-Ca-Ve.html`, `HDSD-Ca-Ve.pdf`, `img/**`) nằm tại `~/Documents/CaVe-HDSD/` ngoài repo theo đúng quyết định bảo mật cho kho mã công khai; ảnh kiểm tra mẫu của cổng kiểm chứng lưu tạm tại `/tmp/hdsd-check/` và không đưa vào git.
- Một số màn quản trị nâng cao bật theo cờ riêng chưa bật mặc định trong luồng vận hành cơ bản (như cấu hình chính sách Trợ lý AI khi bật cờ AI, hoặc ghi tay chứng từ kế toán hoá đơn mua chi tiết) đã được tóm tắt quy tắc ở Chương 0, Chương 2 và Phụ lục; khi cần mở rộng chỉ cần thêm kịch bản vào `sessions/` và khai thêm dòng `SectionSpec` trong `scripts/guide_doc/chapters.py`.
