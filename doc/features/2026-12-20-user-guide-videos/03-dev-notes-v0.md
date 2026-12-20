# Ghi chú phát triển V0 — Công cụ quay video hướng dẫn và phần S1 mẫu

```mermaid
flowchart TD
  A["Xuất sạch mã nguồn từ nhánh chính ra thư mục tạm"] --> B["Dựng máy chủ thử cổng riêng và nạp dữ liệu giả"]
  B --> C["Sinh trước giọng đọc tiếng Việt và đo thời lượng"]
  C --> D["Quay trình duyệt kèm con trỏ giả và khung phần tử"]
  D --> E["Dựng thẻ đầu cuối, phóng cận cảnh và phụ đề cháy chữ"]
  E --> F{"Kiểm tra khung hình và cổng kiểm chứng đạt?"}
  F -- "chưa" --> D
  F -- "đạt" --> G["Xuất video mẫu và cập nhật trang mục lục"]
```

## 1. Tệp đã tạo và sửa

- `scripts/guide_video/__init__.py` (mới): hằng số đường dẫn gói, thư mục đầu ra mặc định `~/Movies/CaVe-HDSD/` và đường dẫn `/opt/homebrew/bin/ffmpeg`, `/opt/homebrew/bin/ffprobe`.
- `scripts/guide_video/dsl.py` (mới): hợp đồng `Session` (`code`, `title`, `audience`, `app`, `device`, `login`, `internal`), kiểm tra bắt buộc `internal=True` với mọi video ERP, nạp kịch bản từ `sessions/` và bộ thu lời thoại tĩnh `StepCollector`.
- `scripts/guide_video/stack.py` (mới):
  - Xuất sạch mã nguồn từ `--ref` (mặc định `origin/main` sau `git fetch`) vào `/tmp/cave-video-src-NN` bằng `git archive <sha> | tar -x`, lưu đệm theo SHA commit và giữ lại `node_modules` + `.next/cache` khi `package-lock.json` không đổi.
  - Dùng chung một venv Django backend tại `/tmp/cave-video-shared/backend-venv` (khóa `fcntl.flock` + kiểm SHA-256 `requirements.txt`) để các worker song song không phải cài lại.
  - Build Shop (`NEXT_PUBLIC_PWA_MODE=staging`, `NEXT_PUBLIC_USE_MOCK=0`, kiểm `check-no-mock.mjs`) và ERP (`NEXT_PUBLIC_USE_MOCK=0`) ra `/tmp/cave-video-NN/shop-out` và `erp-out` trỏ `http://localhost:NN00`, cache theo SHA commit.
  - Dựng DB mẫu SQLite (`migrate` + `bootstrap_masterdata` + `seed_demo` + `seed_qa` + `frontend/e2e/shop_seed.py` + `load_shop_content --publish` + gói seed video gồm mã giảm giá `CAVE10`, hạn giữ chỗ đơn `BOOKED` đặt lại ~12 phút tới trước mỗi lần quay, thông tin liên hệ giả `SELLER_ZALO=0900000000` / `SELLER_PHONE=0900000000` / `SHOP_HOTLINE=0900000000` / `SELLER_NAME=Cá Về`, và các tài khoản nhân sự giả `chu_vua`, `loc`, `ql1`, `kho1`, `giao1`, `giao2`, `cs1`, `cs2`).
  - Chặn đụng cổng `8000/3000/3100`; cổng đang bận bởi tiến trình lạ thì dừng và báo ngay, không tự kill; lệnh `stop` kiểm dòng lệnh PID trước khi gửi `SIGTERM`.
  - Hàm `simulate_customer_payment` gọi `/api/internal/payments/sepay-ipn/` kèm `X-Internal-Token` và `create_demo_order` tạo đơn giả qua `/api/shop/orders/`.
- `scripts/guide_video/tts.py` (mới): sinh giọng `edge-tts` (`vi-VN-HoaiMyNeural`), tự rơi về `say -v Linh` khi lỗi mạng, chuẩn hoá WAV 44.1 kHz 16-bit mono, cache theo SHA-256, chế độ `--draft` sinh âm thanh im lặng nhanh, chặn chuỗi giống SĐT ngoài dải số giả `0900000xxx` (bất biến 9).
- `scripts/guide_video/recorder.py` (mới): quay Playwright Python (`record_video_dir`, `record_video_size` khớp đúng CSS viewport để không sinh viền xám), đăng nhập sẵn `storage_state` khi có `SESSION.login`, tiêm script trang vẽ con trỏ giả + vòng sáng khi bấm + khung khoanh sáng `highlight` (không sửa code Shop/ERP), lọc phần tử `:visible` và `editable_only` cho ô nhập liệu, quét chặn trường giá vốn (`landed_unit_cost`, `purchase_rate`) trên DOM video công khai, ghi `recording.json`.
- `scripts/guide_video/compose.py` (mới): vẽ thẻ mở đầu (có huy hiệu **NỘI BỘ — TÀI LIỆU VẬN HÀNH** khi `internal=True`), thẻ kết có `frontend/public/brand/logo-full.png`, dải phụ đề tiếng Việt cháy chữ ở vùng đáy an toàn (không đè `BottomNav`), biểu thức `zoompan` cos mượt `1,6–2,2x` (vào `0,4 s`, ra `0,4 s`) và trộn PCM 16-bit chính xác tới mẫu âm thanh, xuất MP4 H.264 + AAC 30 fps.
- `scripts/guide_video/index.py` (mới): sinh `~/Movies/CaVe-HDSD/index.html` có bộ lọc Tất cả / Shop / ERP và trình phát xem trực tiếp.
- `scripts/guide_video/render.py` (mới): CLI chính (`--session`, `--all`, `--ports`, `--ref`, `--draft`), tự khởi tạo và chuyển sang `scripts/guide_video/.venv` khi gọi bằng `python3`.
- `scripts/guide_video/README.md` (mới): tài liệu cài đặt, vận hành, DSL và quy tắc an toàn dữ liệu (có sơ đồ Mermaid đầu tệp).
- `scripts/guide_video/sessions/s1_browse.py` (mới): kịch bản mẫu phần S1 ("Xem hàng và tìm món" trên Shop khung điện thoại).
- `.gitignore`: thêm `scripts/guide_video/.cache/` và `scripts/guide_video/tmp/`.

## 2. API trong repo và thư viện ngoài đã đối chiếu mã nguồn

- `edge_tts.Communicate.__init__`, `Communicate.save_sync`: `scripts/guide_video/.venv/lib/python3.11/site-packages/edge_tts/communicate.py:88`, `communicate.py:478`.
- `playwright.sync_api.sync_playwright`: `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/site-packages/playwright/sync_api/__init__.py:88`.
- `BrowserType.launch`, `Browser.new_context`, `BrowserContext.add_init_script`, `Page.goto`, `Page.get_by_role`, `Page.get_by_label`, `Page.get_by_text`, `Locator.press_sequentially`, `Locator.bounding_box`, `Locator.is_visible`, `Video.path`: `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/site-packages/playwright/sync_api/_generated.py:14447`, `13824`, `13083`, `8989`, `10363`, `10281`, `10602`, `17881`, `15445`, `17278`, `7396`.
- `PIL.Image.new`, `PIL.Image.open`, `PIL.ImageDraw.Draw`, `PIL.ImageFont.truetype`: `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/site-packages/PIL/Image.py:3072`, `Image.py:3458`, `ImageDraw.py:804`, `ImageFont.py:784`.
- Endpoint IPN thanh toán nội bộ `POST /api/internal/payments/sepay-ipn/` (`SepayGatewayIpnInternalView`, header `X-Internal-Token`): `backend/config/api_urls.py:185`, `backend/apps/sales/payments/internal_api.py:36-39`, `internal_api.py:62-88`, `internal_api.py:141-155`.
- Endpoint đăng nhập token `POST /api/auth/token/` và tra danh sách đơn `GET /api/sales/orders/?q=`: `backend/config/api_urls.py:96`, `api_urls.py:170`, `backend/apps/sales/orders/api.py:6`, `backend/apps/sales/orders/serializers.py:61-65`.
- Model `Voucher` (`is_active`, `created_by`): `backend/apps/catalog/models/vouchers.py:23-40`.
- Biến cấu hình người bán & Zalo trên Shop (`SHOP_HOTLINE`, `SELLER_NAME`, `SELLER_PHONE`, `SELLER_ZALO`): `backend/config/settings.py:361`, `settings.py:390-396`, `settings.py:431`.
- Biểu mẫu đăng nhập ERP (`#u`, `#p`, nút `"Đăng nhập"`): `erp-console/features/auth/components/LoginScreen.tsx:98-137`.
- Mẫu dựng môi trường e2e (`be_env`, `StaticHandler`, `StaticServer`, `port_in_use`, `shop_seed.py`): `frontend/e2e/run_shop_e2e.py:50-197`, `frontend/e2e/shop_seed.py:18-75`.

## 3. Kết quả kiểm chứng và khung hình trích xuất

- Video xuất ra: `/Users/dangthiduyen/Movies/CaVe-HDSD/S1-browse.mp4` (`h264` `1080x1920` 30 fps + `aac` 44.1 kHz, thời lượng `107.57s`, âm thanh và hình ảnh khớp sát chênh `< 0.02s`).
- Trang mục lục: `/Users/dangthiduyen/Movies/CaVe-HDSD/index.html`.
- 4 khung hình trích xuất đã kiểm tra trực quan:
  1. Thẻ mở đầu: `/tmp/cave-video-82/frames/01-title-card.png`
  2. Giữa video có zoom + khoanh sáng mức tồn: `/tmp/cave-video-82/frames/02-middle-zoom.png` (và khung zoom tìm kiếm `/tmp/cave-video-82/frames/05-search-zoom.png`)
  3. Khung toàn màn có phụ đề cháy chữ bên dưới `BottomNav`: `/tmp/cave-video-82/frames/03-subtitle.png`
  4. Thẻ kết thúc có logo Cá Về: `/tmp/cave-video-82/frames/04-end-card.png`
- `python3 scripts/check_naming.py`: `OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.`

## 4. Điều còn nợ / giả định

- Không còn nợ kỹ thuật trong phạm vi V0. Các worker V1 (`--ports 81`), V2 (`--ports 82`), V3 (`--ports 83`) có thể chạy song song ngay trên cùng máy mà không đụng cổng hay venv backend dùng chung.
