# HD-1 — Nhật ký phát triển tài liệu hướng dẫn sử dụng đầy đủ Cá Về (HDSD)

```mermaid
flowchart TD
  A["Thêm chế độ chụp ảnh khoanh đỏ vào công cụ quay"] --> B["Viết các kịch bản thiếu: cây nhóm hàng, Hot deal, nội dung, cài app, lãi lỗ"]
  B --> C["Soạn nội dung 8 chương, sơ đồ luồng và 66 quy tắc nghiệp vụ"]
  C --> D["Dựng bộ máy chủ thử dữ liệu giả ở cổng 8400/8401/8402"]
  D --> E["Xuất tệp HTML mở không cần mạng và tệp PDF khổ A4"]
  E --> F{"Cổng kiểm chứng và video nháp đạt?"}
  F -- "Chưa" --> B
  F -- "Đạt" --> G["Bàn giao điều phối viên và QA nghiệm thu"]
```

## 1. Đã thực hiện (`fe-dev` — HD-1)

### 1.1. Chế độ chụp ảnh khoanh đỏ cho kịch bản (`scripts/guide_video/recorder.py`)
- Bổ sung `CaptureStepRunner` (kế thừa `LiveStepRunner`), `CapturedStep`, `CaptureResult`, hàm `capture_session(...)` và tham số tuỳ chọn `capture_dir` trên `record_session(...)`.
- Khi chạy ở chế độ chụp:
  - Không gọi tổng hợp giọng đọc (`gTTS` / `edge-tts`), không quay screencast video, không chờ theo độ dài âm thanh; dùng chung một phiên trình duyệt Chromium cho cả đợt chụp.
  - Chờ mạng đứng yên (`networkidle`) và hết trạng thái đang tải (`[aria-busy="true"]`, `.sk`) trước khi chụp để không dính khung xương tải trang.
  - Mỗi bước thao tác có `say` (`goto`, `click`, `type`, `press`, `select`, `check`, `scroll`, `wait_for`, `highlight`) lưu một ảnh PNG kèm khung khoanh đỏ (`#DC2626`) và huy hiệu tròn ghi số thứ tự bước ngay góc vùng thao tác. Với thao tác `click` làm chuyển trang hoặc mở/đóng hộp thoại đè lên nút gốc, ảnh chụp ngay thời điểm nút đích đang hiển thị rõ để khung đỏ luôn trúng phần tử cần bấm; với thao tác đổi thẻ (`tab`), chọn `radio`/`checkbox`, mở menu phụ hay gõ/chọn dữ liệu, ảnh chụp sau khi giao diện đã phản hồi.
  - Hỗ trợ điền chuẩn các ô `<input type="date">` trong `LiveStepRunner.type()` cho cả chế độ quay video lẫn chụp ảnh.
  - Quét chặn rò trường giá vốn (`landed_unit_cost`, `purchase_rate`) trên mọi kịch bản công khai của Shop (`internal=False`).

### 1.2. Bật cờ cài app staging cho bản build tĩnh ERP (`scripts/guide_video/stack.py`)
- Theo cho phép của điều phối viên, thêm `"NEXT_PUBLIC_PWA_MODE": "staging"` vào `erp_env` và khoá `"erp_pwa_mode": "staging"` vào `expected_meta` trong `ensure_static_builds` (`scripts/guide_video/stack.py:523-556`) để kịch bản `e14_install_erp_app` hiển thị đúng thanh gợi ý cài đặt và trang `/install-app/` của ERP (giống cấu hình sẵn có của Shop). Không sửa logic nào khác của `stack.py`.

### 1.3. Kịch bản mới và cập nhật kịch bản dùng chung (`scripts/guide_video/sessions/`)
- `e4b_category_tree.py` (`E4B`, ERP 1440 px): mở thẻ Nhóm hàng, tạo nhóm cấp 1 "Tươi sống" có thứ tự và câu mô tả mục, tạo nhóm con cấp 2, sửa nhóm cũ ("Cá", "Hải sản") gắn vào nhóm cha mà vẫn giữ nguyên đường dẫn cũ, xem bảng cây 2 cấp và quy tắc ẩn nhóm rỗng trên Shop.
- `e12_hot_deal.py` (`E12`, ERP 1440 px — gộp việc video V4): mở trang chi tiết món, bấm "Đặt giá khuyến mãi", nhập giá giảm, từ ngày, tới ngày, xem khối tóm tắt mức giảm + điều kiện hiện giá gạch 7 ngày, lưu kỳ "Đang chạy", xem bảng lịch sử kỳ và bấm "Kết thúc khuyến mãi" bắt buộc chọn lý do.
- `s6_hot_deal.py` (`S6`, Shop 390 px — gộp việc video V4): xem ô "Hot deal" đứng đầu trang chủ và dải món giảm giá, mở `/shop/?deal=hot` đối chiếu thẻ món đủ điều kiện 7 ngày (hiện giá gạch, `%` làm tròn xuống, hạn kết thúc) với thẻ món mới đổi giá niêm yết trong 7 ngày gần đây (chỉ hiện nhãn Hot deal, không gạch giá) và trang chi tiết sản phẩm.
- `e13_cms_content.py` (`E13`, ERP 1440 px): lọc và mở trang chính sách bắt buộc ("Chính sách thanh toán", khoá vai trò trang pháp lý), trang "Banner trang chủ" (`home-banner`), màn "Quản lý chuyên mục" (`/content/categories/`) và bài viết Góc bếp gắn thẻ mặt hàng trực tiếp.
- `e14_install_erp_app.py` (`E14`, ERP 1440 px): thanh gợi ý "Cài app Cá Về Quản lý" đầu trang và trang `/install-app/` (hướng dẫn máy tính Chrome/Edge, iPhone Safari, Android Chrome).
- `e15_profit_report.py` (`E15`, ERP 1440 px): màn Báo cáo lãi lỗ (`/reports/`) khoá riêng cho Chủ vựa — chọn tháng, xem Cấu thành lãi, bảng Lãi lỗ theo lô và hộp chi tiết từng lô tách riêng hao hụt/hàng hỏng tham khảo.
- `s1_browse.py` (`S1`, Shop 390 px): cập nhật bước lọc danh mục theo cây 2 cấp mới trên `origin/main` (bấm mục cấp 1 "Tươi sống" rồi bấm chip nhóm con "Cá").

### 1.4. Công cụ ghép tài liệu HTML offline + PDF (`scripts/guide_doc/`)
- `chapters.py`: khai báo trọn bộ 8 chương đúng thứ tự vận hành của `HD-1-AC1` (Chương 0 Tổng quan và vai trò · Chương 1 Cài đặt ban đầu · Chương 2 Mua hàng và nhập lô · Chương 3 Kho, lô, kiểm kê, hàng hoàn · Chương 4 Bán hàng · Chương 5 Xử lý đơn · Chương 6 Sau bán · Chương 7 Phụ lục), gồm 1 sơ đồ tổng + 8 sơ đồ đầu chương, đoạn "Ai làm, khi nào", 23 tiểu mục chụp ảnh từ kịch bản, 66 quy tắc nghiệp vụ trích đúng mã `BR-*`, bảng trạng thái chứng từ, bảng ma trận vai trò × việc chính và 8 câu hỏi thường gặp.
- `render_doc.py`:
  - Tải một lần gói `mermaid@11.17.2` (`https://cdn.jsdelivr.net/npm/mermaid@11.17.2/dist/mermaid.min.js`) lưu đệm tại `/tmp/cave-guide-doc-cache/mermaid-11.17.2.min.js` (không commit vào repo), dựng toàn bộ 9 sơ đồ Mermaid thành thẻ `<svg>` tĩnh bằng Playwright và nhúng inline vào HTML. Tệp HTML và PDF đầu ra hoàn toàn không tham chiếu CDN; nếu chạy khi mất mạng và chưa có cache thì in cảnh báo và hiện khối chữ sơ đồ, không làm gãy lệnh.
  - Hỗ trợ dựng toàn bộ (`--ports 84`) hoặc chụp lại riêng từng chương (`--ports 84 --chapter <mã>`).
  - Tự quét chặn nếu HTML có chứa chuỗi môi trường thật hoặc khoá đăng nhập (`run.app`, `web.app`, `cave_erp_token`).
- `README.md` và cập nhật `scripts/guide_video/README.md`.

## 2. Số liệu kết quả chạy thật (`--ports 84`, ref `origin/main` @ `83b21b0d`)

| Chỉ số | Kết quả |
|---|---|
| Số chương | **8 chương** (Chương 0 → Chương 7) |
| Số tiểu mục có kịch bản chụp ảnh | **23 kịch bản** (17 ERP + 6 Shop) |
| Tổng số ảnh chụp thật có khoanh đỏ | **381 ảnh PNG** (`~/Documents/CaVe-HDSD/img/ch1..ch6/*.png`) |
| Số sơ đồ Mermaid inline SVG | **9 sơ đồ** (1 sơ đồ tổng + 8 sơ đồ đầu chương) |
| Số quy tắc nghiệp vụ `BR-*` | **66 quy tắc** trong 8 hộp "Quy tắc cần nhớ" |
| Tệp HTML offline | `~/Documents/CaVe-HDSD/HDSD-Ca-Ve.html` |
| Tệp PDF khổ A4 | `~/Documents/CaVe-HDSD/HDSD-Ca-Ve.pdf` (**227 trang**, **58,5 MB**) |
| Thời gian chạy toàn bộ (sau khi cache build) | **285,3 giây (~4 phút 45 giây)**; chạy lẻ 1 chương (`--chapter 3`) ~25 giây |

## 3. Chỗ còn lưu ý / phạm vi ngoài story

- Các tệp sinh ra (`HDSD-Ca-Ve.html`, `HDSD-Ca-Ve.pdf`, `img/**`) nằm tại `~/Documents/CaVe-HDSD/` ngoài repo theo đúng quyết định bảo mật cho kho mã công khai; ảnh kiểm tra mẫu của cổng kiểm chứng lưu tạm tại `/tmp/hdsd-check/` và không đưa vào git.
- Một số màn quản trị nâng cao bật theo cờ riêng chưa bật mặc định trong luồng vận hành cơ bản (như cấu hình chính sách Trợ lý AI khi bật cờ AI, hoặc ghi tay chứng từ kế toán hoá đơn mua chi tiết) đã được tóm tắt quy tắc ở Chương 0, Chương 2 và Phụ lục; khi cần mở rộng chỉ cần thêm kịch bản vào `sessions/` và khai thêm dòng `SectionSpec` trong `scripts/guide_doc/chapters.py`.
