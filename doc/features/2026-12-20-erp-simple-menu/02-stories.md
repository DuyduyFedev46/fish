# Menu ERP gọn cho giai đoạn mới mở Shop — tiêu chí (luồng NHANH)

```mermaid
flowchart TD
  A["Người dùng mở ERP"] --> B["Menu chỉ còn mục bán hàng và hàng đang bán"]
  B --> C{"Mục có trong danh sách gọn?"}
  C -- "có" --> D["Hiện như cũ, vẫn theo quyền từng vai"]
  C -- "không" --> E["Ẩn khỏi menu và ô tìm nhanh"]
  E --> F["Trang vẫn còn, gõ địa chỉ vẫn mở được"]
```

> Claude Opus (điều phối) · 2026-12-20 · Luồng **NHANH** (chỉ `erp-console`) · Trạng thái: **ĐÃ DUYỆT** (Duy 20/12: "gom ERP ẩn bớt,
> để lại mấy cái bán hàng", "simple thôi, mới mở Shop").

## Danh sách gọn

| Giữ | Ẩn khỏi menu |
|---|---|
| Tổng quan · cả khu Bán hàng (Đơn & tiền, Hàng chờ thanh toán, Hoàn tiền chờ chuyển, Khách hàng, Gọi xác nhận, Kịch bản gọi, Giao hàng, Quét mã tem, Việc giao của tôi) · Mua hàng (nhập lô hàng về để bán) · Kho & lô · Danh mục & giá · Mã giảm giá · Nhân sự · Phân quyền | Nhà cung cấp · Hàng hoàn · Kiểm kê · Sổ nhập xuất · Báo cáo lãi lỗ · Hoá đơn bán · Hoá đơn mua & chi phí · Nội dung · Chuyên mục · Nhật ký hoạt động · Chính sách AI · Báo cáo AI · AI của tôi · Việc AI |

"Mua hàng" giữ lại dù Duy chọn phương án ẩn: đó là chỗ nhập lô ở cảng, không có thì không có hàng để bán.

## EM-1 — Ẩn mục ngoài danh sách gọn · Must · FE

| Mã | Given | When | Then |
|---|---|---|---|
| EM-1-AC1 | Chủ (owner) đăng nhập | xem menu trái (máy tính và ngăn kéo điện thoại) | Chỉ thấy các mục cột "Giữ"; khu nào không còn mục thì không hiện tiêu đề khu |
| EM-1-AC2 | Vai khác (manager, warehouse_staff, delivery_staff, customer_service) | xem menu | Thấy **giao** của cột "Giữ" và quyền vai đó như trước; không vai nào thấy mục mới |
| EM-1-AC3 | Bất kỳ vai | mở ô tìm nhanh, trang Tài khoản | Không liệt kê mục bị ẩn |
| EM-1-AC4 (không xoá) | Có quyền | gõ thẳng địa chỉ trang bị ẩn (vd `/reports/`, `/content/`) | Trang vẫn mở và chạy như cũ; quyền xem không đổi |
| EM-1-AC5 (bật lại) | Lập trình viên | muốn hiện lại một mục | Chỉ sửa **một danh sách hằng số** trong `shared/lib/nav.ts`, có chú thích nói rõ lý do và ngày |
| EM-1-AC6 (trang chủ) | Vai có trang đầu là mục bị ẩn | đăng nhập | Vẫn vào được trang đầu như cũ, không vòng lặp chuyển hướng |

## Definition of Done
- Test `nav` cho từng vai (owner, manager, warehouse_staff, delivery_staff, customer_service, superuser); test cũ sửa theo danh sách mới.
- `npm ci && npx tsc --noEmit && npm test && npm run build` sạch ở `erp-console`. Ảnh menu 1280 + ngăn kéo 360.
