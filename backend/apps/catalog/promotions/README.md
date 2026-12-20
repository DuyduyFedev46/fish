# catalog/promotions — Kỳ giá khuyến mãi có hạn của mặt hàng

```mermaid
flowchart TD
  A["Chủ nhập giá khuyến mãi, từ ngày, tới ngày"] --> B["Xem trước mức giảm, giá gạch và cảnh báo"]
  B --> C{"Dữ liệu và khoảng ngày hợp lệ?"}
  C -- "không" --> D["Báo lỗi tại ô cần sửa"]
  C -- "có" --> E["Khoá dòng món, lưu kỳ và ghi nhật ký"]
  E --> F{"Người gọi có quyền xem giá vốn?"}
  F -- "có" --> G["Trả kèm cờ cảnh báo dưới giá vốn"]
  F -- "không" --> H["Ẩn hẳn khoá cảnh báo dưới giá vốn"]
  E --> I["Đang chạy: chỉ cho hạ giá, gia hạn hoặc kết thúc sớm có lý do"]
  E --> J["Sắp chạy: cho sửa hoặc huỷ kỳ, giữ nguyên bản ghi"]
```

Quy tắc: CR-5, CR-6 (BR-DM-37, BR-DM-39, BR-DM-42, BR-DM-43, BR-DM-44; L2, L3, L7; `02b-tech-design.md` §3.6).
Kỳ giá khuyến mãi tách riêng với `ItemPrice` (giá niêm yết không bị cắt/sửa) và không bao giờ bị xoá (bất biến 3, `DELETE` → 405).
Trạng thái (`scheduled` · `running` · `ended` · `ended_early` · `cancelled`) tự tính theo giờ Việt Nam, không cần job nền.

| File | Việc |
|---|---|
| `services.py` | Kiểm dữ liệu §3.6.1/§3.6.2, tính `list_price` và `compare_at_price` (luật 7 ngày L4), tạo/xem trước/sửa/kết thúc sớm/huỷ + `AuditLog` (`end_itempromotion` chỉ ghi `note_marker`) |
| `cost_warning.py` | Chỗ duy nhất đọc `Batch.landed_unit_cost` (bình quân gia quyền `qty_available` trên `sellable_batches`, combo = Σ định mức × bình quân thành phần) để tính `below_cost_warning` |
| `serializers.py` | `ItemPromotionSerializer` khai field tường minh; gỡ khoá `below_cost_warning` khi thiếu `inventory.view_costprice` (bất biến 1) |
| `api.py` | ERP `/api/catalog/item-promotions/` (`GET`, `POST`, `POST preview/`, `PATCH <id>/`, `POST <id>/end/`, `POST <id>/cancel/`) |
| `tests/` | `test_promotion_status.py`, `test_promotion_api.py`, `test_cost_warning.py` |
