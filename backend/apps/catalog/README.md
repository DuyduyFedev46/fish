# catalog — Danh mục & giá (P-01)

Master data: mặt hàng (bán theo Kg hoặc đơn vị hiển thị riêng cho combo), combo (BUNDLE + công thức), bảng giá niêm yết theo hiệu lực, kỳ giá khuyến mãi có hạn, ưu đãi 1 tầng.
BR chính: BR-DM-01/43 (Kg và đơn vị hiển thị combo), BR-DM-02 (giá theo hiệu lực), BR-DM-05/06 (combo), BR-DM-08 (ưu đãi không cộng dồn), BR-DM-34…44 (cây danh mục 2 cấp, kỳ giá khuyến mãi, trạng thái bán).
Model: `models/` (`items`, `pricing`, `promotions`, `images`, `vouchers`).

| Module | Làm gì |
|---|---|
| `items/` | nhóm hàng (thứ tự hiển thị, mô tả mục), mặt hàng (trạng thái bán, đơn vị hiển thị, hồ sơ tự công bố), công thức combo, kiểm chữ công khai (`public_text.py`); Shop API danh mục (giá + tồn khả dụng) |
| `pricing/` | bảng giá, giá niêm yết, ưu đãi (`PricingRule`); hàm giá hiệu lực |
| `vouchers/` | mã giảm giá công khai (BR-DM-17…24): model `Voucher`, API ERP (`manage_voucher`), kiểm mã Shop, `evaluate_voucher` dùng chung với tạo đơn |
| `images/` | ảnh mặt hàng (1 ảnh/mặt hàng, BR-DM-09..16): kiểm tệp, xử lý (Pillow), lưu trữ (local/GCS), quyền `catalog.change_item_image` |
