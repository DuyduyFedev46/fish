# Gỡ khẩn lớp chạy nền trên Shop Cá Về

```mermaid
flowchart TD
  A["Phát hiện Shop trắng trang hoặc lỗi riêng trên máy đã cài"] --> B["Tạo nhánh sửa tách từ nhánh chính"]
  B --> C["Chép bản tự huỷ đè lên tệp lớp chạy nền của Shop"]
  C --> D["Đóng gói Shop ở chế độ tắt cài app"]
  D --> E["Đưa lên bản thử và kiểm tra đã gỡ sạch"]
  E --> F{"Cần gỡ trên bản thật và Duy đã duyệt?"}
  F -- "chưa" --> G["Theo dõi và tìm nguyên nhân trên bản thử"]
  F -- "Duy duyệt" --> H["Đóng gói và đưa bản gỡ lên bản thật"]
  H --> I["Kiểm tra máy khách tự sạch ở lần mở tiếp theo"]
  G --> J["Sửa xong lỗi gốc, khôi phục bản thường và tăng số phiên bản"]
  I --> J
```

Runbook xử lý sự cố lớp chạy nền của Shop (`BR-BH-35`, `S3-AC4`, `S3-AC6`, thiết kế kỹ thuật `doc/features/2026-12-12-shop-install-app/02b-tech-design.md` §3.7).

## 1. Khi nào cần gỡ khẩn

Thực hiện ngay quy trình này khi gặp một trong các dấu hiệu:
- Khách mở Shop từ biểu tượng màn hình chính bị **trắng trang**, kẹt màn mất mạng dù đang có mạng, hoặc lỗi chuyển hướng sau thanh toán mà mở trên trình duyệt ẩn danh không bị.
- Cần tắt hoàn toàn lớp chạy nền trên mọi điện thoại đã từng mở hoặc cài Shop mà không thể yêu cầu từng khách tự xoá dữ liệu trình duyệt.

## 2. Cơ chế gỡ khẩn 2 lớp và lệnh triển khai

Shop có sẵn **2 lớp gỡ độc lập** để bảo đảm máy khách tự phục hồi kể cả khi gói JS của trang gặp trục trặc:
- **Lớp (a) — Đóng gói với cờ tắt (`off`, mặc định khi không truyền `NEXT_PUBLIC_PWA_MODE`):** khi trang tải được, `PwaRegister` chủ động huỷ mọi lớp chạy nền đã đăng ký và xoá các kho bộ nhớ đệm `shop-*`.
- **Lớp (b) — Thay `public/sw.js` bằng bản tự huỷ `scripts/sw-kill.js`:** trình duyệt tự kiểm `/sw.js` mới ở mỗi lần mở trang (`Cache-Control: no-cache, max-age=0`, `updateViaCache: "none"`). Ngay khi kích hoạt, bản tự huỷ xoá toàn bộ kho `shop-*`, tự gọi `unregister()` và không chặn bất kỳ yêu cầu mạng nào.

Chạy từ worktree của lô sửa (trên nhánh tách từ `origin/main`):

```bash
# Bước 1: chép bản tự huỷ đè lên public/sw.js (lớp b)
cp frontend/scripts/sw-kill.js frontend/public/sw.js
node --check frontend/public/sw.js

# Bước 2: đóng gói bản thử KHÔNG truyền NEXT_PUBLIC_PWA_MODE (= off, lớp a) và kiểm đúng bản gỡ khẩn
cd frontend
NEXT_PUBLIC_USE_MOCK=0 \
  NEXT_PUBLIC_API_BASE=https://cangca-api-staging-675411800433.asia-southeast1.run.app \
  npm run build
node scripts/check-pwa-build.mjs --mode off --kill-switch
node scripts/check-no-mock.mjs

# Bước 3: đưa lên staging trước để kiểm chứng
firebase deploy --only hosting --config firebase.staging.json --project keolai-63ec1
```

Nếu bản thật đang bật cài app và **Duy đã duyệt** đưa bản gỡ lên production:

```bash
cd frontend
NEXT_PUBLIC_USE_MOCK=0 \
  NEXT_PUBLIC_API_BASE=https://cangca-api-675411800433.asia-southeast1.run.app \
  npm run build
node scripts/check-pwa-build.mjs --mode off --kill-switch
node scripts/check-no-mock.mjs
firebase deploy --only hosting --project keolai-63ec1
```

## 3. Cách kiểm chứng đã gỡ sạch

1. **Kiểm tệp trên máy chủ:**
   ```bash
   curl -s https://cangca-loc-staging.web.app/sw.js | grep -c unregister
   # Kết quả phải ra: 1
   curl -sI https://cangca-loc-staging.web.app/sw.js | grep -i cache-control
   # Kết quả có: no-cache, max-age=0
   ```
   (Thay bằng tên miền production khi kiểm bản thật.)
2. **Kiểm trên trình duyệt / điện thoại đã từng cài bản cũ:**
   - Mở Shop lần 1 sau khi deploy: mở Chrome DevTools → **Application → Service workers** thấy bản cũ chuyển sang trạng thái đã huỷ (`deleted` / trống).
   - Mở lại lần 2: danh sách **Service workers** trống hoàn toàn; mục **Cache Storage** không còn kho nào bắt đầu bằng `shop-`; các trang Shop xem hàng và đặt đơn bình thường như web.

## 4. Khôi phục sau khi đã sửa xong lỗi gốc

1. Lấy lại `frontend/public/sw.js` bản thường từ nhánh chính (`git checkout origin/main -- frontend/public/sw.js` hoặc từ commit trước khi gỡ) kèm bản sửa lỗi.
2. **Bắt buộc tăng hằng `SW_VERSION`** trong `frontend/public/sw.js` lên số kế tiếp để trình duyệt tạo kho đệm mới sạch sẽ.
3. Đóng gói lại với `NEXT_PUBLIC_PWA_MODE=staging` (hoặc `production` khi Duy duyệt), chạy `node scripts/check-pwa-build.mjs --mode staging` (hoặc `production`) + `node scripts/check-no-mock.mjs`, thử trên staging trước theo đúng quy trình `doc/ops/moi-truong.md`.

## 5. Lưu ý vận hành

- **Khách hàng không cần làm gì:** không phải gỡ biểu tượng trên màn hình chính, không phải xoá lịch sử hay bộ nhớ trình duyệt; biểu tượng đã thêm vẫn mở thẳng vào Shop như web thường.
- Ghi đầy đủ mã commit, thời điểm gỡ và thời điểm bật lại vào mục nhật ký trong `doc/ops/moi-truong.md`.
