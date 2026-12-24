# Công cụ dựng tài liệu hướng dẫn sử dụng nội bộ Cá Về (HTML offline + PDF)

```mermaid
flowchart TD
  A["Đọc cấu trúc 8 chương và quy tắc nghiệp vụ"] --> B["Bật bộ máy chủ thử ở cổng riêng với dữ liệu giả"]
  B --> C["Chạy từng kịch bản ở chế độ chụp ảnh khoanh đỏ từng bước"]
  C --> D["Dựng toàn bộ sơ đồ luồng sang hình vẽ nhúng thẳng vào trang"]
  D --> E["Ghép trang bìa Nội bộ, mục lục, các chương và hộp quy tắc"]
  E --> F["Xuất tệp HTML mở không cần mạng và tệp PDF khổ A4"]
```

Công cụ `scripts/guide_doc/` tái sử dụng bộ máy chủ thử nghiệm và các kịch bản thao tác của `scripts/guide_video/` để tự động chụp ảnh màn hình thật (khoanh đỏ vùng bấm/điền kèm số bước) trên dữ liệu giả, dựng sẵn các sơ đồ luồng Mermaid thành SVG tĩnh và xuất trọn bộ tài liệu **Hướng dẫn sử dụng Cá Về — Nội bộ** ra `~/Documents/CaVe-HDSD/`.

## 1. Cấu trúc tệp

| Tệp | Vai trò |
|---|---|
| `chapters.py` | Nguồn nội dung chữ của 8 chương (Chương 0 Tổng quan tới Chương 7 Phụ lục): sơ đồ Mermaid đầu tài liệu và đầu mỗi chương, mục "Ai làm, khi nào", danh sách kịch bản tạo ảnh, hộp "Quy tắc cần nhớ" trích mã `BR-*` và bảng phụ lục trạng thái/phân quyền/câu hỏi thường gặp. |
| `render_doc.py` | CLI dựng bộ máy chủ thử trên cổng `--ports NN`, chạy kịch bản ở chế độ chụp nhanh (không sinh âm thanh, không quay video), dựng sơ đồ Mermaid thành inline SVG (cache một lần `mermaid@11.17.2` tại `/tmp/cave-guide-doc-cache/`) và xuất `HDSD-Ca-Ve.html` + `HDSD-Ca-Ve.pdf`. |

## 2. Cách chạy

```bash
# Dựng mới toàn bộ 8 chương (ảnh PNG + HTML offline + PDF khổ A4 tại ~/Documents/CaVe-HDSD/)
python3 scripts/guide_doc/render_doc.py --ports 84

# Chỉ chụp và cập nhật lại riêng một chương khi giao diện của chương đó vừa thay đổi (vd Chương 4 Bán hàng)
python3 scripts/guide_doc/render_doc.py --ports 84 --chapter 4

# Dựng từ một nhánh hoặc commit cụ thể thay vì origin/main
python3 scripts/guide_doc/render_doc.py --ports 84 --ref HEAD
```

## 3. Đầu ra và an toàn dữ liệu

- Tệp xuất ra nằm tại `~/Documents/CaVe-HDSD/` (ngoài kho mã nguồn công khai, tuyệt đối không commit ảnh hay PDF vào git):
  - `HDSD-Ca-Ve.html` và thư mục `img/ch0..ch7/*.png`: mở trực tiếp khi không có mạng, mọi sơ đồ luồng đã là thẻ `<svg>` tĩnh nhúng sẵn, không gọi CDN.
  - `HDSD-Ca-Ve.pdf`: bản in khổ A4 có trang bìa gắn nhãn **Nội bộ**, ngày sinh, commit nguồn, mục lục và đánh số trang.
- Không truyền `--ports 80`, `30`, `31` để tránh đụng cổng `8000/3000/3100` của kiểm thử e2e.
- Toàn bộ ảnh chụp trên bộ dữ liệu giả của `guide_video.stack`; công cụ tự quét chặn nếu HTML xuất hiện chuỗi môi trường thật hoặc khoá phiên đăng nhập.
