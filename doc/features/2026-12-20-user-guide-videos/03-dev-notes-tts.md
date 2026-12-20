# Ghi chú phát triển V-TTS — Đổi giọng đọc video hướng dẫn sang Google

```mermaid
flowchart TD
  A["Nhận câu thoại kịch bản và kiểm tra số điện thoại giả"] --> B{"Đã có sẵn âm thanh đúng bộ đọc và tốc độ?"}
  B -- "có sẵn" --> G["Dùng ngay tệp âm thanh đã lưu đệm"]
  B -- "chưa có" --> C["Gọi giọng đọc Google tiếng Việt"]
  C --> D{"Đọc Google thành công sau ba lần thử lại?"}
  D -- "thành công" --> F["Tăng nhịp đọc, cắt khoảng lặng và chuẩn hoá âm thanh"]
  D -- "lỗi mạng" --> E["Chuyển sang giọng dự phòng rồi giọng sẵn trên máy"]
  E --> F
  F --> G
  G --> H{"Duy nghe duyệt video hướng dẫn?"}
  H -- "cần chỉnh nhịp" --> C
  H -- "đạt" --> I["Dùng cho toàn bộ nhóm quay video"]
```

## 1. Tệp đã sửa và tạo mới

- `scripts/guide_video/tts.py`:
  - Đổi bộ đọc mặc định sang `gTTS` (`gtts.gTTS(text=cleaned, lang="vi", timeout=15.0)`), gọi `.save(...)` ra MP3 tạm rồi qua FFmpeg tăng tốc `atempo=1.15` (cấu hình mặc định `DEFAULT_VOICE_SPEED = 1.15`, hỗ trợ dải `0.5–3.0`), cắt khoảng lặng thừa đầu/cuối và xuất đúng chuẩn PCM 16-bit signed little-endian (`-sample_fmt s16`), 1 kênh mono (`-ac 1`), tần số mẫu `44100 Hz` (`-ar 44100`) khớp với bộ trộn `compose._build_master_audio_wav`.
  - Mở rộng khoá lưu đệm SHA-256 thành `v2|<engine_id>|speed=<speed>|<cleaned_text>` và tên tệp `<engine>_s<speed>_<digest>.wav` (ví dụ `google_s1_15_<digest>.wav`), bảo đảm không bao giờ dùng lại tệp âm thanh `vi_VN_HoaiMyNeural_*` cũ hoặc tệp khác tốc độ; khi rơi sang bộ đọc dự phòng cũng lưu theo tiền tố của bộ đọc dự phòng để không làm bẩn cache `google`.
  - Giữ chuỗi dự phòng theo thứ tự `google` (thử lần đầu + thử lại tối đa 3 lần khi lỗi mạng) → `edge` (`edge-tts` giọng `vi-VN-HoaiMyNeural`) → `say` (`say -v Linh` trên macOS).
  - Giữ nguyên bộ lọc `_assert_safe_narration` chặn mọi chuỗi giống SĐT ngoài dải số giả `0900000xxx` (bất biến 9). Nội dung gửi lên Google chỉ là câu thoại tĩnh của kịch bản hướng dẫn.
  - Bổ sung `configure_voice(engine=..., speed=...)` để nhận cấu hình từ `render.py` mà không cần sửa `recorder.py`, kèm CLI `python3 scripts/guide_video/tts.py --session <mã> --out-wav <tệp>` để sinh và kiểm riêng tệp WAV.
- `scripts/guide_video/render.py`:
  - Thêm hai cờ `--voice-engine google|edge|say` (mặc định `google`) và `--voice-speed` (mặc định `1.15`), truyền vào `configure_voice(...)`.
  - Cài sẵn `gTTS` khi tạo `scripts/guide_video/.venv` (cùng `edge-tts` và `playwright`), tự cài bổ sung `gTTS` nếu `.venv` cũ đã tạo từ trước chưa có gói này, và sửa điều kiện nhận diện đang chạy trong `.venv` sang `Path(sys.prefix).resolve() == TOOL_VENV_DIR.resolve()` (vì symlink `.venv/bin/python` trỏ cùng binary Python gốc khi `.resolve()`).
- `scripts/guide_video/README.md`:
  - Cập nhật kiến trúc `tts.py`, cách cài `gTTS` trong `scripts/guide_video/.venv`, ví dụ cờ `--voice-engine` / `--voice-speed` và lệnh chạy thử riêng `tts.py`, đồng thời ghi rõ quy tắc chỉ gửi lời thoại kịch bản dữ liệu giả lên Google TTS.

## 2. API thư viện ngoài và trong repo đã đối chiếu mã nguồn

- `gtts.gTTS` (`__init__`, `save`) và `gtts.tts.gTTSError`:
  - `scripts/guide_video/.venv/lib/python3.11/site-packages/gtts/__init__.py:3`
  - `scripts/guide_video/.venv/lib/python3.11/site-packages/gtts/tts.py:33`, `tts.py:102-124`, `tts.py:324-337`, `tts.py:340`
  - `scripts/guide_video/.venv/lib/python3.11/site-packages/gtts/lang.py:13`
- `edge_tts.Communicate` (`__init__`, `save_sync`):
  - `scripts/guide_video/.venv/lib/python3.11/site-packages/edge_tts/__init__.py:5`
  - `scripts/guide_video/.venv/lib/python3.11/site-packages/edge_tts/communicate.py:88`, `communicate.py:97-112`, `communicate.py:478-488`
- Chuẩn âm thanh đầu vào của bộ dựng video (`SAMPLE_RATE = 44100`, PCM 16-bit mono `array('h')`, `nchannels=1`, `sampwidth=2`):
  - `scripts/guide_video/compose.py:19`, `compose.py:459-510`, `compose.py:630-635`
- Điểm gọi `prewarm_narrations` và `synthesize_text` từ bộ quay trình duyệt:
  - `scripts/guide_video/recorder.py:24`, `recorder.py:432-435`, `recorder.py:949-955`

## 3. Kết quả kiểm chứng

- Chạy riêng TTS cho toàn bộ 16 câu thoại của `sessions/s1_browse.py` bằng `gTTS` (`google`, `speed=1.15`):
  - Tổng thời lượng thoại: `85.41s` (gộp kèm nhịp nghỉ `0.25s` ra `/tmp/cave_tts_s1_google.wav`: `89.16s`).
  - `ffprobe`: `stream|codec_name=pcm_s16le|sample_rate=44100|channels=1`, `format|duration=89.156825`.
  - Tỉ lệ tốc độ thực tế trên cùng câu mẫu: `1.813s` (`speed=1.0`) → `1.568s` (`speed=1.15`), tỉ lệ `1.156x`.
  - Kiểm thử tự động tách khoá cache theo `(engine, speed, text)`, chặn SĐT ngoài dải `0900000xxx`, và thử lại đủ 3 lần khi giả lập lỗi mạng `gTTS` rồi rơi tuần tự về `edge` → `say`: đạt.
- Quay thật `python3 scripts/guide_video/render.py --session s1_browse --ports 86`:
  - Xuất `/Users/dangthiduyen/Movies/CaVe-HDSD/S1-browse.mp4` (`1080x1920`, `100.266667s`).
  - `ffprobe`: `stream|codec_name=h264`, `stream|codec_name=aac`, `format|duration=100.266667` (`volumedetect`: `mean_volume: -19.7 dB`, `max_volume: -3.7 dB`).
- `python3 scripts/check_naming.py`: đạt, không phát sinh vi phạm mới.

## 4. Giả định và việc còn lại

- Giả định: `recorder.py` thuộc danh sách không được đụng nên dòng log tĩnh của `recorder.py` vẫn giữ chữ cũ, còn `tts.py` in ngay dòng kế tiếp `[tts] Bộ đọc đang dùng: google, tốc độ 1.15x` để người vận hành thấy rõ bộ đọc và tốc độ thực tế.
- Không còn việc nợ trong phạm vi V-TTS; các nhóm quay V1–V4 có thể dùng ngay mặc định giọng Google `1.15x`.
