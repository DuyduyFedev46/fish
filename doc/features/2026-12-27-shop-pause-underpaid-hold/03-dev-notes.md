# Ghi chú phát triển — Tạm ngưng nhận đơn và giữ đơn chuyển thiếu

```mermaid
flowchart TD
  A["Mở Tổng quan ERP"] --> B["Tải trạng thái nhận đơn Shop và mục Cần chú ý"]
  B --> C{"Chủ hoặc Quản lý bấm tạm ngưng / mở lại?"}
  C -- "tạm ngưng" --> D["Chọn 1 trong 5 lý do cố định, hiện dải báo giờ Việt Nam"]
  C -- "mở lại" --> E["Mở lại nhận đơn ngay"]
  B --> F["Đơn chuyển thiếu quá giờ giữ: hiện ở Cần chú ý, Hàng chờ và giữ chip Giữ chỗ"]
  F --> G["Chủ hoặc Quản lý mở chi tiết đơn, bấm Huỷ và hoàn phần đã trả"]
```

## Lô 3 — FE ERP (`OS-1`, `OS-2` — `BR-BH-37`, `BR-BH-03`, `BR-BH-28`)

### 1. Số lượng test trước và sau lô
- **Vitest trước lô:** `130 test files`, `1502 tests` PASS.
- **Vitest sau lô:** `130 test files`, `1515 tests` PASS (`+13` ca kiểm mới tại `erp-console/features/overview/view.test.ts` và `erp-console/features/orders/orderDetailModel.test.ts`).
- **Playwright E2E mới (`erp-console/e2e/shop_pause_underpaid_hold.py`):** chạy với máy chủ mock cổng riêng `3301` → `22/22 PASS`. Ảnh chụp 1280 px và 360 px lưu ngoài git tại `/tmp/osin-pause-erp-shots/` (`overview-open-owner-1280.png`, `pause-dialog-1280.png`, `overview-paused-owner-1280.png`, `overview-paused-staff-1280.png`, `overview-underpaid-held-1280.png`, `overview-underpaid-urgent-1280.png`, `payment-queue-held-1280.png`, `cancel-underpaid-409-1280.png`, `order-cancelled-underpaid-1280.png`, `overview-paused-held-360.png`).

### 2. Trang, thành phần và hàm API đã thêm / sửa
- **Tổng quan (`erp-console/features/overview/`):**
  - `types.ts`: bổ sung `ShopPauseReasonCode`, `ShopOrderingReason`, `ShopOrderingStatus`, `UnderpaidHeldItem` (kèm `urgent: boolean`), `UnderpaidHeldAttention` (kèm `alert_hours: number`), mở rộng `RecentOrder` có `held_for_payment?: boolean` (không đụng `shared/`).
  - `api.ts`: thêm `getShopOrderingStatus()`, `pauseShopOrdering(reasonCode)`, `resumeShopOrdering()` gọi `/api/sales/shop-ordering/` kèm nhánh mock.
  - `mock.ts`: thêm `mockShopOrdering` (phân quyền `owner`/`manager` `200`, `changed=false` khi bấm trùng trạng thái, 3 vai nhân viên `403`, chưa đăng nhập `401`, `paused_by=null` cho vai không quyền, `reason_code` lạ `400 SHOP_PAUSE_REASON_INVALID`), nối `underpaid_held` vào `mockAttention` cho người có `sales.confirm_payment_manual`.
  - `view.ts` (+ `view.test.ts`): thêm `shopOrderingBannerText`, `underpaidOverdueText`, `underpaidHeldRows`, dòng `underpaid_held` trong `attentionRows`, và tham số `heldForPayment` cho `orderLine`.
  - `components/ShopOrderingBanner.tsx` (mới): dải trạng thái nhận đơn Shop trên KPI Tổng quan + hộp thoại tạm ngưng (5 radio lý do cố định, không ô chữ tự do) / mở lại, xử lý `changed=false` và `403`.
  - `components/OverviewScreen.tsx`, `components/AttentionBlock.tsx`, `overview.module.css`, `README.md`: gắn `ShopOrderingBanner` phía trên KPI, vẽ danh sách tối đa 10 đơn dưới dòng đếm `underpaid_held`, truyền `held_for_payment` ở bảng Đơn hàng gần đây.
- **Đơn & tiền (`erp-console/features/orders/`):**
  - `types.ts`, `messages.ts`, `api.ts`: thêm `held_for_payment` trên `OrderListItem`, `OrderDetail`, `QueueOrderRef` (kèm `missing`, `reserved_until`); thêm `UnderpaidCancelReasonCode`, `CancelUnderpaidInput`, `CancelUnderpaidResult` và hàm `cancelUnderpaidOrder()` gọi `POST /api/sales/orders/{id}/cancel-underpaid/`.
  - `orderDetailModel.ts` (+ `orderDetailModel.test.ts`): `holdInfo` và `effectiveOrderStatus` nhận `heldForPayment` (giữ nguyên chip `BOOKED`, ô giữ chỗ hiện `"Quá giờ, đang chờ xử lý tiền thiếu"`); `orderActionPlan` thêm mục menu `cancel_underpaid` (`"Huỷ và hoàn phần đã trả"`, bỏ khoá `BLOCKED_CANCEL_BOOKED`); thêm `UNDERPAID_CANCEL_REASONS` và `underpaidOrderPaidTotal`.
  - `components/CancelUnderpaidModal.tsx` (mới): chọn 1 trong 4 lý do §4.4, ghi chú tuỳ chọn (≤ 200 ký tự, bắt `400 BR-GH-19`), `request_id` UUID sinh một lần chống bấm đúp, bắt `409 PAYMENT_DUPLICATE_WARNING` báo đối chiếu sao kê ở Hàng chờ thanh toán trước khi huỷ.
  - `components/OrdersScreen.tsx`, `components/OrderDetailScreen.tsx`, `components/PaymentQueueScreen.tsx`: truyền `held_for_payment`, nối hộp thoại `CancelUnderpaidModal`, hiển thị chip `"Đơn quá giờ, đang giữ"` + `"Thiếu {missing}"` ở Hàng chờ thanh toán.
  - `mock.ts`: bổ sung `held_for_payment`, `cancel-underpaid`, `mockUnderpaidHeldAttention`, `mockUnderpaidHeldRecentOrders` và helper E2E `ageUnderpaidOrder`, `cancelUnderpaidJson`.

### 3. Cập nhật contract đã áp dụng & quyết định nhỏ
- **Bổ sung contract `underpaid_held` (điều phối chốt với Lô 1 BE):** khối `underpaid_held` ở `/api/dashboard/attention/` giữ nguyên các khoá `02b` §4.5 và thêm `alert_hours: 24` ở cấp khối cùng `urgent: boolean` trên từng phần tử `items[]` (máy chủ tính khi quá 24 giờ kể từ `hold_expired_at`). FE dùng trực tiếp cờ `item.urgent` để hiển thị `"quá 24 giờ, cần xử lý ngay"`, **không tự tính ngưỡng** ở trình duyệt.
- **Thuật ngữ chuẩn ERP:** câu cảnh báo và nhãn nút trong `CancelUnderpaidModal` dùng đầy đủ `"phiếu hoàn tiền"` (`"Hàng giữ cho đơn sẽ được nhả. Hệ thống lập phiếu hoàn tiền {paid_total} chờ anh/chị chuyển trả."`, nút `"Huỷ và lập phiếu hoàn tiền"`) để khớp `doc/thuat-ngu-va-trang-thai.md` và cổng `shared/lib/noLabelCopies.test.ts` (`/phiếu hoàn(?! tiền)/i`).
- **Hàng chờ thanh toán:** chip `"Đơn quá giờ, đang giữ"` và `"Thiếu {missing}"` đặt ngay trong cột `Đơn` để giữ nguyên bộ 6 tiêu đề cột chuẩn của bảng Hàng chờ.
- **Lệch thiết kế:** không có.
