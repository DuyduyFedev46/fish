# sales/orders — Đơn hàng (P-05, P-07 huỷ đơn)

Tạo đơn BOOKED + giữ chỗ theo lô chọn FEFO (BR-BH-02/05/06/07; lô chốt một lần lúc tạo đơn, BR-BH-11), giá & ưu đãi (BR-DM-02/08), đóng băng giá/công thức (BR-BH-08).
Job huỷ đơn quá TTL idempotent (BR-BH-03/04, `tasks.py`); huỷ đơn đã thanh toán hoàn kho lô gốc (BR-HT-05, quyền `cancel_paid_order`).
Endpoint: `POST /api/shop/orders/` (tạo đơn, chống trùng `client_request_id`), `POST /api/shop/orders/lookup/` (tra đơn bằng mã + SĐT đầy đủ hoặc mã tra đơn; GET 4 số cuối đã gỡ) (`shop_api.py`); `/api/sales/orders/` (chỉ đọc) + `POST …/{id}/cancel/`.
S10: list lọc `status` (nhiều, dấu phẩy), `date_from`/`date_to` (ngày tạo, giờ VN), `q` (mã đơn/SĐT, khớp một phần), 20 dòng/trang;
chi tiết có dòng hàng, phân bổ lô (`unit_cost` chỉ với `view_costprice`), hoá đơn, thanh toán, phiếu giao, hoàn tiền, `available_actions`
(`services.available_actions` — luật + quyền). S11: `POST …/{id}/confirm-payment` (chỉ Chủ) gọi `payments.services.confirm_payment_manual`.
L7 bổ sung: `q` tìm thêm theo tên khách (không dấu, không phân biệt hoa thường — `utils.fold_text`); chi tiết thêm
`*_label` (phiếu giao, giao dịch, phiếu hoàn) và `timeline` (`timeline.py` — ghép chứng từ + AuditLog, không giá vốn).
L9 (S14): `cancel` nhận `{"reason_code", "note"}` (`CUSTOMER_CHANGED_MIND|DAMAGED_WHEN_PACKING|GIVE_UP_AFTER_FAILED|OTHER`,
OTHER bắt buộc `note`); chặn khi phiếu giao Đang giao (BR-GH-07) hoặc Hoàn tất (BR-GH-05). Hoàn kho lô gốc CHỈ khi hàng còn
ở kho (Soạn hàng/Chờ lấy) — phiếu Giao thất bại thì KHÔNG hoàn kho (Q8b, tránh cộng kho hai lần với luồng duyệt hàng hoàn
P-08). `available_actions.cancel` cũng ẩn theo cùng luật. `timeline` thêm `refund_failed`/`refund_retry` (S16).
File chính: `services.py`, `completion.py` (W37: luật giao xong phiếu cuối thì đơn PROCESSING sang COMPLETED, khoá đơn rồi phiếu, AuditLog `complete_order` do Hệ thống ghi; BR-BH-18, BR-GH-24), `shop_api.py`, `api.py`, `timeline.py`, `tasks.py`; `tests/base.py` là dữ liệu nền cho test payments/refunds.

P5 (BR-BH-15, Q6): `create_order` làm tròn `total_amount` về **SỐ NGUYÊN ĐỒNG** (half-up,
`utils.money_vnd`) — dòng đơn (`SalesOrderLine.amount`) vẫn 2 chữ số thập phân như trước.
P1 (BR-TT-01): đặt hàng KHÔNG còn trả `vietqr` (QR giả) — lập tham số thanh toán cổng SePay
nay ở `payments/checkout.py` + `payments/shop_api.py` (`POST /api/shop/orders/{code}/checkout/`).

Shop lô 3+4 (SHOP-3-01, 3-02, 4-05; BR-BH-25, 26, 27, 29, BR-TT-19, BR-HT-12; 02b §3.3, §3.4): `shop_api.py` kiểm lỗi tạo đơn
theo thứ tự SHOP_CLOSED, VALIDATION, đơn cũ (200), INVALID_QTY, POLICY_CHANGED, OUT_OF_STOCK; `services.place_order` chống trùng
(`SalesOrder.client_request_id` unique, `IntegrityError` bắt ngoài `atomic`); `shop_payload.py` dựng khối dòng/tiền dùng chung;
`lookup_token.py` ký mã tra đơn (chỉ mã đơn + mốc giờ, hạn `SHOP_LOOKUP_TOKEN_DAYS`); `shop_state.py` tính `state` (E6) và
`delivery.step`; `shop_labels.py` nhãn theo `state`; `customer_notices.py` dựng `cancel_notice` (nhãn lý do cố định, không khoá `refund*`).
Lô này không đổi trạng thái đơn.

Shop lô 3b (SHOP-3b-04, BR-DM-17…21; 02b §2.2, §3.3, §4): `create_order(voucher_code=…)` kiểm mã bằng `catalog.vouchers.services.evaluate_voucher`
(cùng hàm với `POST /api/shop/vouchers/check/`), khoá `Voucher` SAU khi chèn đơn và TRƯỚC khi khoá lô, đếm lượt bằng truy vấn mới, không cộng dồn
với `PricingRule`, chia số giảm nguyên đồng vào từng dòng (`allocate_whole_vnd`). `voucher_redemptions.py`: `hold` (tạo đơn), `mark_used`
(`payments.issue_invoice`), `release` (`cancel_unpaid_expired`); huỷ đơn đã trả KHÔNG nhả lượt. Lỗi `VOUCHER_INVALID` + `reason_code`.
Tra đơn thêm `payment_pending_since` (mốc server khách mở cổng thanh toán, từ `SalesOrder.payment_started_at`) và `delivery.awaiting_confirmation`.

CR-8, CR-9 (BR-DM-37, 40, 41, BR-BH-08; L6; 02b §2.3, §3.2, §3.3, §3.8):
- Mọi bước tạo đơn và báo giá giỏ (`create_order`, `quote_cart`) đọc giá bán hôm nay từ `catalog.pricing.selling.selling_prices` tại một mốc `now` duy nhất; dòng đơn `SalesOrderLine` đóng băng cả `rate` (giá bán hôm nay) và `list_rate` (giá niêm yết lúc đặt), chi tiết đơn ERP (`OrderLineSerializer`) trả thêm `list_unit_price`.
- `POST /api/shop/orders/` nhận tuỳ chọn `items[].expected_rate` (chuỗi số nguyên đồng): lệch giá ở bất kỳ dòng nào (sau bước kiểm nhanh mã, trước kiểm tồn) trả `400 PRICE_CHANGED` (`PROMOTION_ENDED` hoặc `PRICE_UPDATED`, kèm `new_total` đã tính lại mã/PricingRule và trần tổng), không tạo đơn, không giữ chỗ, không giữ lượt mã.
- `discount_cap.py` (`cap_order_discount`, `scale_line_discounts`, `format_cap_note`): chặn tổng giảm của đơn (khuyến mãi mặt hàng + mã/PricingRule) không quá `ORDER_MAX_TOTAL_DISCOUNT_PERCENT`% tiền hàng theo giá niêm yết; phần vượt cắt vào mã hoặc PricingRule (so chưa cắt trước theo BR-DM-18); mã bị cắt về `0đ` không gắn mã và không giữ lượt (`TL-3`). Test: `tests/test_price_changed.py`, `tests/test_discount_cap.py`.
