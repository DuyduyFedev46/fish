# Công cụ quay và dựng video hướng dẫn sử dụng Cá Về

```mermaid
flowchart TD
  A["Viết kịch bản thao tác và lời thoại"] --> B["Bật bộ máy chủ thử ở cổng riêng với dữ liệu giả"]
  B --> C["Sinh trước giọng đọc tiếng Việt và đo độ dài"]
  C --> D["Trình duyệt tự thao tác, ghi hình và khung phần tử"]
  D --> E["Ghép giọng đọc, phóng cận cảnh, phụ đề và thẻ đầu cuối"]
  E --> F["Xuất video MP4 kèm trang mục lục xem trực tiếp"]
  F --> G{"Duy xem và duyệt bộ video?"}
  G -- "cần chỉnh lời hoặc nhịp" --> A
  G -- "đạt" --> H["Phân phối hướng dẫn Shop và tài liệu nội bộ ERP"]
```

Công cụ `scripts/guide_video/` tự động dựng môi trường local tách biệt (không đụng cổng `8000/3000/3100` của e2e, không đụng staging hay production), đọc lời thoại tiếng Việt tự nhiên, quay màn hình thật trên Chromium, phóng cận cảnh mượt vào vùng thao tác, chèn phụ đề cháy chữ và xuất MP4 H.264 + AAC 1080p vào `~/Movies/CaVe-HDSD/`.

## 1. Kiến trúc tệp trong `scripts/guide_video/`

| Tệp | Vai trò |
|---|---|
| `dsl.py` | Khai báo `Session`, nạp tệp kịch bản trong `sessions/` và bộ thu lời thoại tĩnh trước khi bấm máy. |
| `stack.py` | Xuất mã nguồn sạch từ `--ref` (mặc định `origin/main` sau `git fetch`) ra `/tmp/cave-video-src-NN` (cache theo SHA), dùng chung venv backend `/tmp/cave-video-shared/backend-venv`, dựng bộ máy chủ cổng `--ports NN` (`NN00` backend, `NN01` Shop static, `NN02` ERP static) trên SQLite tạm `/tmp/cave-video-NN/`, nạp dữ liệu giả và giả lập thanh toán IPN. |
| `tts.py` | Sinh giọng đọc mặc định bằng `gTTS` (`lang="vi"`, Google Dịch), tăng tốc đọc qua FFmpeg `atempo=1.15`; khi lỗi mạng tự thử lại 3 lần trước khi rơi về `edge-tts` (`vi-VN-HoaiMyNeural`) rồi `say -v Linh` của macOS; xuất WAV PCM 16-bit mono 44.1 kHz và cache theo `(bộ đọc, tốc độ, SHA-256 câu thoại)`. |
| `recorder.py` | Quay màn hình bằng Playwright Python (`record_video_size` khớp đúng CSS viewport 390×844 / 1440×900 ở DPI 2x), vẽ con trỏ giả, vòng sáng khi bấm, khung khoanh vùng và ghi `recording.json`; đồng thời có **chế độ chụp ảnh** (`capture_session` / `record_session(..., capture_dir=...)`) lưu PNG khoanh đỏ kèm số bước (không gọi giọng đọc, không quay video) phục vụ `scripts/guide_doc/render_doc.py`. |
| `compose.py` | Dựng thẻ mở đầu (có nhãn **Nội bộ** nếu `internal=True`), phóng cận cảnh `1,6–2,2x` (vào `0,4 s`, ra `0,4 s`), phụ đề tiếng Việt cháy chữ, thẻ kết logo Cá Về và trộn âm thanh chuẩn mẫu. |
| `index.py` | Sinh `~/Movies/CaVe-HDSD/index.html` có bảng lọc Shop / ERP và trình phát xem trực tiếp. |
| `render.py` | CLI chính: tự khởi tạo `.venv` riêng của công cụ nếu chưa có, điều phối `stack` → `recorder` → `compose` → `index`. |

## 2. Cài đặt và yêu cầu máy

Không cần cài tay nếu máy đã có `python3.11`, `node`/`npm` và `/opt/homebrew/bin/ffmpeg`:
- Lần chạy đầu tiên, `render.py` tự tạo `scripts/guide_video/.venv` (cài `gTTS`, `edge-tts` và `playwright`, không đụng `backend/requirements.txt`). Nếu `.venv` đã tạo từ bản trước chưa có `gTTS`, `render.py` tự cài bổ sung `gTTS`. Có thể cài/cập nhật tay bằng:
  ```bash
  scripts/guide_video/.venv/bin/python -m pip install gTTS edge-tts playwright
  ```
- `stack.py` xuất mã nguồn sạch của `origin/main` (hoặc `--ref <git-ref>`) bằng `git fetch` + `git archive <sha> | tar -x` vào `/tmp/cave-video-src-NN` để các worker ở nhánh cũ vẫn quay giao diện mới nhất trên `main` mà không đụng tệp trong worktree.
- Venv Django backend được dùng chung cho mọi worker tại `/tmp/cave-video-shared/backend-venv` (khóa `flock` và kiểm hash `requirements.txt`, không cài lại mỗi lần). `npm ci` của bản xuất nguồn cũng được giữ lại qua các lần chạy khi `package-lock.json` không đổi.

## 3. Cách chạy

```bash
# Quay chính thức một phần trên mã nguồn origin/main mới nhất (mặc định giọng Google gTTS 1.15x, xuất ~/Movies/CaVe-HDSD/S1-browse.mp4 + index.html)
python3 scripts/guide_video/render.py --session s1_browse --ports 82

# Tuỳ chỉnh bộ đọc (--voice-engine google|edge|say) và tốc độ đọc (--voice-speed, mặc định 1.15)
python3 scripts/guide_video/render.py --session s1_browse --ports 82 --voice-engine google --voice-speed 1.15
python3 scripts/guide_video/render.py --session s1_browse --ports 82 --voice-engine edge --voice-speed 1.05
python3 scripts/guide_video/render.py --session s1_browse --ports 82 --voice-engine say

# Chạy riêng bước TTS để nghe/đo thử toàn bộ lời thoại của một kịch bản ra tệp WAV
python3 scripts/guide_video/tts.py --session s1_browse --out-wav /tmp/s1_narration.wav

# Chỉ định một ref/commit cụ thể nếu cần đối chiếu
python3 scripts/guide_video/render.py --session s1_browse --ports 82 --ref origin/main

# Xuất nháp nhanh (không gọi mạng TTS, dùng để kiểm tra selector và bố cục)
python3 scripts/guide_video/render.py --session s1_browse --ports 82 --draft

# Quay nhiều phần hoặc toàn bộ thư mục sessions/
python3 scripts/guide_video/render.py --session s1_browse --session s2_checkout --ports 82
python3 scripts/guide_video/render.py --all --ports 82

# Xuất tài liệu hướng dẫn sử dụng đầy đủ (HTML offline + PDF khổ A4) dùng chung kịch bản ở chế độ chụp ảnh
python3 scripts/guide_doc/render_doc.py --ports 84

# Chạy song song nhiều worker trên các đầu cổng khác nhau (không đụng nhau)
# Worker V1: --ports 81 (8100/8101/8102)
# Worker V2: --ports 82 (8200/8201/8202)
# Worker V3: --ports 83 (8300/8301/8302)
```

Quản lý riêng bộ máy chủ video khi muốn giữ server sống để thử kịch bản liên tục:

```bash
python3 scripts/guide_video/stack.py start --ports 82
python3 scripts/guide_video/stack.py status --ports 82
python3 scripts/guide_video/stack.py reset-db --ports 82
python3 scripts/guide_video/stack.py pay --ports 82 --order-code QA-SO-01
python3 scripts/guide_video/stack.py stop --ports 82
```

> **Quy tắc cổng:** Không bao giờ truyền `--ports 80`, `30`, `31` (bị chặn để bảo vệ cổng `8000/3000/3100` của e2e). Nếu cổng đang bận bởi tiến trình lạ, `stack.py` dừng ngay và báo lỗi, tuyệt đối không tự kill.

## 4. Viết phần kịch bản mới (`sessions/<mã thường>_<slug>.py`)

Các kịch bản dùng chung cho cả quay video (`render.py`) và chụp ảnh tài liệu (`guide_doc/render_doc.py`), gồm nhóm Shop (`s1_browse`..`s5_policies_kitchen`, `s6_hot_deal`) và nhóm ERP nội bộ (`e1_login_overview`..`e11_staff_permissions`, `e4b_category_tree`, `e8b_my_deliveries`, `e12_hot_deal`, `e13_cms_content`, `e14_install_erp_app`, `e15_profit_report`).

Tạo tệp mới, ví dụ `scripts/guide_video/sessions/e2_receive_batches.py`:

```python
from guide_video.dsl import Session

SESSION = Session(
    code="E2",
    title="Nhập lô tại cảng (Mua hàng)",
    audience="Chủ vựa, Quản lý",
    app="erp",             # "shop" hoặc "erp"
    device="desktop",      # "mobile" (390x844 -> 1080x1920) hoặc "desktop" (1440x900 -> 1920x1080)
    login="chu_vua",       # None hoặc tài khoản giả của seed; mật khẩu do công cụ tự đăng nhập sẵn
    internal=True,         # BẮT BUỘC True với mọi video ERP (thẻ mở đầu gắn nhãn Nội bộ)
)


def steps(s):
    s.say("Xin chào anh chị, phần này hướng dẫn quy trình nhập lô hải sản mới tại cảng.")
    s.goto("/purchasing/", say="Mở phân hệ Mua hàng từ thanh điều hướng.")
    s.click(role=("link", "Nhập lô mới"), say="Bấm nút Nhập lô mới để mở phiếu nhận hàng.", zoom=True)
    s.type(label="Số lượng (kg)", text="35", say="Nhập khối lượng thực nhận tại cảng.", zoom=True)
    s.highlight(css="[data-testid='landed-cost']", say="Hệ thống tự tính giá vốn lô sau chi phí.", zoom=True)
```

### Các lệnh trên đối tượng `s`

- `s.say(text)` — đọc lời thoại, giữ nguyên khung hình hiện tại.
- `s.goto(path, say=...)` — mở đường dẫn tương đối theo `app` (`shop` hoặc `erp`).
- `s.click(..., say=..., zoom=False)` — di con trỏ tới phần tử, loé vòng sáng và bấm thật.
- `s.type(..., text="...", clear=True, press_enter=False, delay_ms=75, say=..., zoom=False)` — bấm vào ô và gõ chậm từng ký tự.
- `s.press(key, ..., say=..., zoom=False)` — nhấn phím (`"Enter"`, `"Escape"`, ...).
- `s.select(..., value=..., option_label=..., say=..., zoom=False)` — chọn mục trong `<select>`.
- `s.check(..., checked=True, say=..., zoom=False)` — tích hoặc bỏ tích checkbox.
- `s.scroll(..., delta_y=420, say=..., zoom=False)` — cuộn mượt tới phần tử (nếu truyền bộ chọn) hoặc cuộn trang theo `delta_y`.
- `s.wait_for(..., timeout_ms=10000)` — chờ phần tử hiển thị trên màn hình.
- `s.highlight(..., say=..., zoom=False)` — di con trỏ và đóng khung sáng nổi bật quanh phần tử mà không bấm.
- `s.create_demo_order([("CA-THU", "1.5")], paid=False, voucher_code=None)` — tạo nhanh đơn hàng giả qua API Shop (trả dict có `order_code`, `total_amount`, `lookup_token`).
- `s.simulate_payment(order_code, amount=None)` — giả lập khách đã thanh toán đơn qua cổng IPN nội bộ `/api/internal/payments/sepay-ipn/`.

### Bộ chọn phần tử (tự động lọc phần tử đang hiển thị `:visible`)

Ưu tiên theo thứ tự:
1. `role=("link", "Cá")` hoặc `role=("button", "Thêm vào giỏ")` (kèm `exact=True` nếu cần khớp tuyệt đối)
2. `label="Tìm sản phẩm"`
3. `placeholder="Tìm cá, tôm, mực…"`
4. `text="Sắp hết"`
5. `test_id="..."` hoặc `css="#pc-grid-CA-THU"`
6. `nth=0` để chọn phần tử hiển thị thứ `n` khi có nhiều kết quả cùng khớp.

## 5. Dữ liệu giả có sẵn trên bộ máy chủ video

Mỗi lần quay, DB tạm được khôi phục sạch từ bản chụp gồm `seed_demo` + `seed_qa` + `shop_seed.py` + `load_shop_content --publish` + gói dữ liệu giả video:
- **Mặt hàng Shop:** đủ 5 nhóm (`Cá`, `Tôm`, `Mực và bạch tuộc`, `Ghẹ`, `Combo`) và đủ 3 mức tồn (`CA-THU` Còn hàng, `MUC-ONG` Sắp hết, `TOM-SU-1` Hết hàng, `COMBO-BEP-NHA` Còn hàng, `COMBO-TOM-MUC` Hết hàng).
- **Mã giảm giá công khai:** `CAVE10` (giảm 10%, tối đa 50.000đ, đơn từ 100.000đ, còn hạn 30 ngày, 200 lượt).
- **Đơn giữ chỗ mẫu:** `QA-SO-01`, `QA-SO-02`... có đồng hồ giữ chỗ đặt lại về ~12 phút trước mỗi lần quay; thông tin liên hệ Shop giả (`0900000000`) bật sẵn nút Nhắn Zalo.
- **Tài khoản đăng nhập ERP (`login=...`):** hỗ trợ cả tên thân thiện `chu_vua`, `loc` (Chủ), `ql1` (Quản lý), `kho1` (Thủ kho), `giao1`, `giao2` (Giao hàng), `cs1`, `cs2` (Gọi xác nhận) lẫn bộ `qa_owner`, `qa_manager`, `qa_warehouse`, `qa_courier1`, `qa_cs1` của `seed_qa`.

## 6. An toàn dữ liệu (bắt buộc)

- Tuyệt đối không dùng SĐT, tên, địa chỉ thật trong kịch bản hay lời thoại (chỉ dùng dải số giả `0900000xxx`, tên giả `Lê Thị Mẫu`...). `tts.py` tự chặn nếu lời thoại chứa chuỗi giống SĐT ngoài dải giả; nội dung gửi lên Google TTS (`gTTS`) hoặc Edge TTS chỉ gồm chuỗi lời thoại tĩnh trong kịch bản (dữ liệu giả), không kèm bất kỳ dữ liệu nào khác.
- Video Shop (`internal=False`) không được đọc hay hiển thị giá vốn; `recorder.py` tự quét DOM chặn trường giá vốn lọt ra màn công khai.
- Mọi video ERP bắt buộc `internal=True` để gắn thẻ **Nội bộ** ngay màn mở đầu.
- Tệp `.mp4` chỉ xuất ra `~/Movies/CaVe-HDSD/`, không commit vào git.
