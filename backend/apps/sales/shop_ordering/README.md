# sales/shop_ordering — Tạm ngưng và mở lại nhận đơn Shop (OS-1, BR-BH-37)

```mermaid
flowchart TD
  A["Chủ hoặc Quản lý bấm tạm ngưng, chọn lý do"] --> B["Cập nhật dòng trạng thái duy nhất, ghi nhật ký"]
  B --> C["Khách bấm đặt đơn mới"]
  C --> D["Trả lỗi 503 tạm ngưng, không giữ hàng"]
  B --> E["Bấm mở lại nhận đơn"]
  E --> F["Khách đặt đơn mới được ngay"]
```

Quản lý trạng thái nhận đơn mới của Shop (`ShopOrderingStatus`, một dòng duy nhất `pk=1`). Lịch sử bật/tắt nằm ở `AuditLog` (`pause_shop_ordering`, `resume_shop_ordering`), lý do chọn từ 5 mã cố định (không chữ tự do, bất biến 9).

- **Quyền Tầng 2**: `sales.pause_shop_ordering` (Chủ và Quản lý).
- **ERP**: `GET /api/sales/shop-ordering/` (đã đăng nhập; `paused_by` chỉ lộ khi có quyền bật/tắt), `POST /api/sales/shop-ordering/pause/`, `POST /api/sales/shop-ordering/resume/` (đều `Cache-Control: no-store`).
- **Công khai**: `GET /api/shop/ordering-status/` (`no-store`, đúng 2 khoá `paused` và `paused_since`, không lộ người bấm hay lý do) và khoá `ordering` trong `GET /api/public/site-info/`.
- **Chặn tạo đơn**: `orders.services.create_order` gọi `ensure_ordering_open()` hai lần (đầu hàm và cuối `transaction.atomic()`), trả 503 `SHOP_PAUSED` sau bước kiểm đơn cũ `client_request_id` để đơn tạo trước đó vẫn thanh toán và đi tiếp bình thường.
