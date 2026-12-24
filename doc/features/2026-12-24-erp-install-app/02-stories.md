# Cài trang quản lý (ERP) thành app — tiêu chí nghiệm thu (luồng NHANH)

```mermaid
flowchart TD
  A["Nhân viên mở trang quản lý trên điện thoại hoặc máy tính"] --> B{"Đã cài app chưa?"}
  B -- "chưa" --> C["Thanh Cài đặt ở đầu trang"]
  C --> D{"Trình duyệt cài thẳng được?"}
  D -- "Chrome, Edge" --> E["Bấm Cài đặt, hiện hộp cài của trình duyệt"]
  D -- "Safari iPhone" --> F["Mở trang hướng dẫn, thẻ iPhone"]
  E --> G["Icon Cá Về Quản lý trên màn hình chính"]
  F --> G
  B -- "rồi" --> H["Mở app, vào thẳng màn đăng nhập hoặc Tổng quan"]
  G --> H
```

Trạng thái: **ĐÃ DUYỆT** (Duy 24/12: "tạo tải shortcut dưới dạng app như Duy từng làm cho cái web quản lý", chọn "giống Shop").
Mẫu tham chiếu: Shop `frontend/features/install-prompt/`, `frontend/features/pwa/`, `frontend/public/sw.js`,
hồ sơ `doc/features/2026-12-12-shop-install-app/`, `doc/features/2026-12-20-shop-install-topbar/`.

## EI-1 — Cài trang quản lý thành app (Must, FE `erp-console/`)

- **AC1** Trang quản lý có tên app riêng "Cá Về Quản lý" (tên ngắn "CV Quản lý"), icon Cá Về; staging có tên và màu khác để không nhầm với bản thật (như Shop).
- **AC2** Mở app đã cài: vào thẳng ERP ở chế độ toàn màn hình (không thanh địa chỉ). Chưa đăng nhập thì ra màn đăng nhập, đã đăng nhập thì ra Tổng quan.
- **AC3** Thanh "Cài đặt" ở đầu trang, chữ nút đúng "Cài đặt", có nút X để ẩn. Chrome/Edge (Android, máy tính) bấm là hiện hộp cài của trình duyệt. Safari iPhone bấm là mở trang hướng dẫn.
- **AC4** Trang hướng dẫn `/install-app/` có 2 thẻ "iPhone (Safari)" và "Android (Chrome)", mở đúng thẻ theo máy đang dùng. Trang này mở được khi chưa đăng nhập.
- **AC5** Không hiện thanh khi đang mở trong app đã cài, khi đã bấm X (nhớ theo máy), và trên trang in tem/in phiếu.
- **AC6 (bảo mật, bắt buộc)** Lớp chạy nền (service worker) **không lưu** HTML, JS, phản hồi API hay bất kỳ dữ liệu nào có giá vốn hoặc thông tin khách. Chỉ lưu trang "mất mạng" và icon. Đăng xuất không để lại dữ liệu trong bộ nhớ đệm của app. Có test chứng minh.
- **AC7** Không đổi luồng đăng nhập, phân quyền, menu hiện có. Header bảo mật (CSP) của Firebase ERP cho phép manifest và service worker (`manifest-src`/`worker-src 'self'`), không nới thêm gì khác.
- **AC8** Ảnh 360 px và 1280 px: thanh Cài đặt, trang hướng dẫn 2 thẻ; Lighthouse/Chrome nhận "Installable".
- **Ngoài đường thuận:** trình duyệt không hỗ trợ cài (Firefox máy tính) thì không hiện nút Cài đặt mà dẫn sang trang hướng dẫn; mất mạng khi mở app thì hiện trang "Mất kết nối" chứ không trắng trang.
