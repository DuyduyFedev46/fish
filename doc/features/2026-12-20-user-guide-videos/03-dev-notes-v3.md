# Ghi chú phát triển lô V3 — Video hướng dẫn ERP (E7, E8, E8B, E9, E10, E11)

```mermaid
flowchart TD
  A["Đối chiếu màn thật trên vận hành và dữ liệu giả"] --> B["Viết sáu kịch bản nội bộ E7 tới E11"]
  B --> C["Chạy thử trên cụm máy chủ riêng cổng 85"]
  C --> D["Soi khung hình và chỉnh góc phóng cận"]
  D --> E["Quay chính thức bằng giọng Google Dịch 1.15x"]
  E --> F{"Kiểm tra hình và tiếng đạt?"}
  F -- "chưa đạt" --> D
  F -- "đạt" --> G["Lưu ghi chú và bàn giao video"]
```

## 1. Phạm vi đã thực hiện

- Tác giả kịch bản và lời thoại cho 6 video hướng dẫn nội bộ (`internal=True`, xưng `"anh chị"`, câu thoại `≤ 20 từ`, dữ liệu giả `seed_qa`, số điện thoại dải `0900000xxx`, không đọc và không phóng cận giá vốn):
  1. `scripts/guide_video/sessions/e7_confirmation.py` (`E7` — Gọi xác nhận đơn, `qa_cs1`, `desktop`)
  2. `scripts/guide_video/sessions/e8_deliveries.py` (`E8` — Giao hàng: phân việc, in tem, quét mã tem, `qa_manager`, `desktop`)
  3. `scripts/guide_video/sessions/e8b_my_deliveries.py` (`E8B` — Việc giao của tôi trên điện thoại, `qa_courier1`, `mobile`)
  4. `scripts/guide_video/sessions/e9_pending_refunds.py` (`E9` — Hoàn tiền chờ chuyển, `qa_owner`, `desktop`)
  5. `scripts/guide_video/sessions/e10_customers.py` (`E10` — Khách hàng, `qa_owner`, `desktop`)
  6. `scripts/guide_video/sessions/e11_staff_permissions.py` (`E11` — Nhân sự và phân quyền, `qa_owner`, `desktop`)
- Bảng tổng hợp bước và lời thoại: `doc/features/2026-12-20-user-guide-videos/01-script-v3.md`.

## 2. Tinh chỉnh giao diện và góc zoom từ kiểm chứng khung hình

- **Tách `E8` thành `E8` (máy tính) và `E8B` (điện thoại)** theo quyết định của điều phối viên để giữ nguyên DSL `Session`.
- **Tránh lọt cột giá vốn vào khung zoom ở `E9`**: trên màn chi tiết đơn `QA-SO-10` (đăng nhập `qa_owner`), bảng `Hàng & phân bổ lô` nằm ngay phía trên khối `Hoàn tiền`. Khi đặt `zoom=True` ở khối `Hoàn tiền`, khung phóng cận kẹp sát đáy trang sẽ làm lộ dòng `Giá vốn/kg`. Đã tắt `zoom` tại bước khoanh vùng khối `Hoàn tiền` ở trang chi tiết đơn và chỉ bật `zoom` ở danh sách đơn, menu điều hướng, hàng đợi hoàn tiền và hộp xác nhận hoàn tiền (nơi không có cột giá vốn).
- **Tránh xén chữ ngang trên khung `mobile` (`390×844`) ở `E8B`**: các hộp thoại toàn màn (`Báo giao thất bại`, `Xác nhận đã giao xong`) đã chiếm gần trọn bề ngang điện thoại nên tắt `zoom` ở bước mở/khoanh hộp thoại để không xén ký tự đầu dòng, giữ `zoom` ở các nút hành động gọn và nhãn nhắc không thu thêm tiền.
- **Ổn định bộ chọn qua mốc nửa đêm ở `E8B`**: màn `Việc giao của tôi` lọc nhóm `Đã xong` theo ngày giờ Việt Nam hiện tại (`todayInVietnam()`), nên bước chờ sau khi giao xong dùng `[data-group='COMPLETED'] li:first-child` để chạy ổn định cả trước và sau 00:00.

## 3. API công cụ đã dùng (`file:line`)

- `scripts/guide_video/dsl.py:30` — `Session(code, title, audience, app, device, login, internal)`
- `scripts/guide_video/recorder.py:482` — `StepContext.say(text)`
- `scripts/guide_video/recorder.py:490` — `StepContext.goto(path, say=...)`
- `scripts/guide_video/recorder.py:515` — `StepContext.click(..., role=..., text=..., css=..., say=..., zoom=...)`
- `scripts/guide_video/recorder.py:565` — `StepContext.type(..., label=..., text=..., say=..., zoom=...)`
- `scripts/guide_video/recorder.py:753` — `StepContext.scroll(..., role=..., css=..., say=...)`
- `scripts/guide_video/recorder.py:826` — `StepContext.wait_for(..., text=..., css=...)`
- `scripts/guide_video/recorder.py:878` — `StepContext.highlight(..., role=..., label=..., text=..., css=..., say=..., zoom=...)`
- `scripts/guide_video/tts.py:34-35` — `DEFAULT_VOICE_ENGINE = "google"`, `DEFAULT_VOICE_SPEED = 1.15` (`[tts] Bộ đọc đang dùng: google, tốc độ 1.15x`)
- `scripts/guide_video/render.py:51` — CLI `render.py --session ... --ports 85`

## 4. Danh sách video MP4 chính thức (giọng Google Dịch `1.15x`) và khung hình kiểm chứng

| Mã | Đường dẫn MP4 | Độ phân giải | Thời lượng (`ffprobe`) | Âm thanh (`volumedetect`) | Khung hình trích kiểm tra (4 ảnh / phần) |
|---|---|---|---|---|---|
| E7 | `/Users/dangthiduyen/Movies/CaVe-HDSD/E7-confirmation.mp4` | `1920×1080` (`h264`) | `76.77s` (`1m16.8s`) | `aac 44100Hz` (`mean -19.9dB`, `max -3.7dB`) | `/tmp/cave-v3-frames/E7/01-start.png` (`1.30s`), `02-zoom.png` (`42.99s`), `03-subtitle.png` (`59.11s`), `04-end.png` (`75.57s`) |
| E8 | `/Users/dangthiduyen/Movies/CaVe-HDSD/E8-deliveries.mp4` | `1920×1080` (`h264`) | `80.57s` (`1m20.6s`) | `aac 44100Hz` (`mean -19.7dB`, `max -3.7dB`) | `/tmp/cave-v3-frames/E8/01-start.png` (`1.30s`), `02-zoom.png` (`22.56s`), `03-subtitle.png` (`49.95s`), `04-end.png` (`79.37s`) |
| E8B | `/Users/dangthiduyen/Movies/CaVe-HDSD/E8B-my_deliveries.mp4` | `1080×1920` (`h264`) | `78.20s` (`1m18.2s`) | `aac 44100Hz` (`mean -20.0dB`, `max -3.9dB`) | `/tmp/cave-v3-frames/E8B/01-start.png` (`1.30s`), `02-zoom.png` (`39.10s`), `03-subtitle.png` (`61.00s`), `04-end.png` (`77.00s`) |
| E9 | `/Users/dangthiduyen/Movies/CaVe-HDSD/E9-pending_refunds.mp4` | `1920×1080` (`h264`) | `82.92s` (`1m22.9s`) | `aac 44100Hz` (`mean -19.6dB`, `max -2.9dB`) | `/tmp/cave-v3-frames/E9/01-start.png` (`1.30s`), `02-zoom.png` (`45.50s`), `03-subtitle.png` (`69.66s`), `04-end.png` (`81.72s`) |
| E10 | `/Users/dangthiduyen/Movies/CaVe-HDSD/E10-customers.mp4` | `1920×1080` (`h264`) | `74.23s` (`1m14.2s`) | `aac 44100Hz` (`mean -19.7dB`, `max -3.9dB`) | `/tmp/cave-v3-frames/E10/01-start.png` (`1.30s`), `02-zoom.png` (`25.50s`), `03-subtitle.png` (`50.48s`), `04-end.png` (`73.03s`) |
| E11 | `/Users/dangthiduyen/Movies/CaVe-HDSD/E11-staff_permissions.mp4` | `1920×1080` (`h264`) | `113.03s` (`1m53.0s`) | `aac 44100Hz` (`mean -19.1dB`, `max -3.8dB`) | `/tmp/cave-v3-frames/E11/01-start.png` (`1.30s`), `02-zoom.png` (`29.39s`), `03-subtitle.png` (`82.50s`), `04-end.png` (`111.83s`) |

## 5. Kết quả cổng kiểm chứng

```text
py_compile: OK (6 files)
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
sync_ai_workspace: OK - 0 file, 21 liên kết khớp .claude/.
test_ai_guard: 48/48 ca đúng, định dạng Claude và Antigravity đúng
=== E7-confirmation.mp4 ===
stream|codec_name=h264|codec_type=video|width=1920|height=1080
stream|codec_name=aac|codec_type=audio|sample_rate=44100
format|duration=76.766667|size=9323213
=== E8-deliveries.mp4 ===
stream|codec_name=h264|codec_type=video|width=1920|height=1080
stream|codec_name=aac|codec_type=audio|sample_rate=44100
format|duration=80.566667|size=8963310
=== E8B-my_deliveries.mp4 ===
stream|codec_name=h264|codec_type=video|width=1080|height=1920
stream|codec_name=aac|codec_type=audio|sample_rate=44100
format|duration=78.200000|size=6912515
=== E9-pending_refunds.mp4 ===
stream|codec_name=h264|codec_type=video|width=1920|height=1080
stream|codec_name=aac|codec_type=audio|sample_rate=44100
format|duration=82.923991|size=10212349
=== E10-customers.mp4 ===
stream|codec_name=h264|codec_type=video|width=1920|height=1080
stream|codec_name=aac|codec_type=audio|sample_rate=44100
format|duration=74.233333|size=8218750
=== E11-staff_permissions.mp4 ===
stream|codec_name=h264|codec_type=video|width=1920|height=1080
stream|codec_name=aac|codec_type=audio|sample_rate=44100
format|duration=113.033333|size=19598007
```
