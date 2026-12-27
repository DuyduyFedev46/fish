# features/overview — Tổng quan (ED-08 / board D1, OS-1, OS-2)

```mermaid
flowchart TD
  A["Mở Tổng quan"] --> B["Tải song song: số liệu tổng quan, nhận đơn Shop, việc cần chú ý"]
  B --> C{"Shop đang tạm ngưng?"}
  C -- "có" --> D["Hiện dải cảnh báo kèm giờ Việt Nam và lý do"]
  C -- "không, có quyền bật tắt" --> E["Hiện dòng Shop đang nhận đơn và nút tạm ngưng"]
  C -- "không, không quyền" --> F["Ẩn dải nhận đơn"]
  B --> G["Hiện dải 5 số liệu, khối Cần chú ý, Đơn gần đây, Tồn theo lô"]
```

Màn đầu của Chủ/Quản lý/NV kho. Dải trạng thái nhận đơn Shop (OS-1, BR-BH-37) · dải 5 số liệu (Doanh thu, Đơn chờ xử lý, Sắp hết giữ chỗ, Lô cận hạn, Giá trị tồn kho) ·
"Cần chú ý" (gồm đơn chuyển thiếu quá giờ giữ OS-2) · "Đơn hàng gần đây" · "Tồn kho theo lô" (xếp theo hạn dùng sớm nhất). Story gốc **S8**, làm lại theo design ở Lô 15; bổ sung **OS-1, OS-2** ở đợt `2026-12-27-shop-pause-underpaid-hold`.

- Endpoint:
  - `GET /api/dashboard/summary/` — BE đòi `reports.view_dashboard`. Contract + kiểu cơ sở ở `shared/lib/dashboardSummary.ts`
    (dùng chung với `orders`, `inventory`), cache chung qua `shared/lib/useResource.ts`.
  - `GET /api/dashboard/attention/` — khối "Cần chú ý" gọi riêng nên lỗi của khối này không làm hỏng cả màn. Nhánh `underpaid_held`
    (OS-2, chỉ người có `sales.confirm_payment_manual`) liệt kê tối đa 10 đơn thiếu tiền quá giờ (mã đơn, số thiếu, quá giờ bao lâu; quá 24 giờ nhắc khẩn).
  - `GET|POST /api/sales/shop-ordering/[pause/|resume/]` — trạng thái nhận đơn Shop (OS-1, BR-BH-37). Tạm ngưng/mở lại đòi
    `sales.pause_shop_ordering` (Chủ, Quản lý); lý do chọn từ 5 mục cố định, không chữ tự do; lỗi gọi GET thì ẩn dải.
- Quyền xem màn (FE): `reports.view_dashboard` hoặc thuộc `owner`/`manager`/`warehouse_staff` (`shared/lib/nav.ts`).
- **Giá vốn** (bất biến 1, ED-08-AC4): ô "Giá trị tồn kho" và cột "Giá vốn/kg" chỉ có trong DOM khi `user.can_cost`.
- **Dữ liệu cá nhân** (bất biến 9): bảng đơn và dòng `underpaid_held` không có tên khách/SĐT/địa chỉ.
- Tìm kiếm dùng ô tìm chung của khung app (⌘K); màn này không có ô tìm riêng.
- Cột "Còn giữ chỗ" đếm ngược mm:ss riêng, không gộp vào Lý do. Đơn Giữ chỗ quá mốc đổi sang "Đã huỷ" ngay tại máy (ED-09-AC5),
  trừ đơn thiếu tiền đang giữ (`held_for_payment`, hiện "Quá giờ, đang chờ xử lý tiền thiếu").
- Dòng "đề xuất AI chờ duyệt" (`AiProposalsRow`) chỉ hiện khi có quyền `ai-actions`, AI đang bật và có ≥1 đề xuất; lỗi hay AI tắt thì ẩn (không tải runtime AI).
- Mock: `mock.ts` → seed chung `shared/lib/dashboardSummary.mock.ts` (mã đơn dạng `SO…`). Thử lỗi 500 / rỗng:
  `window.__caveMock.dashboard("fail" | "empty")`, `window.__caveMock.shopOrdering("ok" | "fail")`.

| File | Làm gì |
|---|---|
| `api.ts` | `getOverview()`, `getDashboardAttention()`, `getShopOrderingStatus()`, `pauseShopOrdering()`, `resumeShopOrdering()` |
| `mock.ts` | mock endpoint theo người đăng nhập (401 nếu token hỏng, 403 khi thiếu quyền tạm ngưng) |
| `types.ts` | `OverviewData`, `DashboardAttentionData` (`underpaid_held`), `ShopOrderingStatus` |
| `view.ts` (+ `.test.ts`) | Logic thuần: dải tạm ngưng, dòng cần chú ý + danh sách đơn thiếu tiền quá giờ, nhãn doanh thu, dòng cận hạn, gom đề xuất AI, dòng đơn |
| `overview.module.css` | Style màn (chỉ dùng token) |
| `components/OverviewScreen.tsx` | Màn: dải nhận đơn Shop, dải số liệu, 2 khối giữa, bảng lô |
| `components/ShopOrderingBanner.tsx` | Dải trạng thái nhận đơn Shop + hộp thoại tạm ngưng / mở lại (OS-1) |
| `components/KpiTiles.tsx` | 5 ô số liệu (ô tồn kho chỉ khi có quyền giá vốn) |
| `components/AttentionBlock.tsx` | "Cần chú ý": việc quá hạn, đơn thiếu tiền quá giờ, đề xuất AI, lô cận hạn |
| `components/AiProposalsRow.tsx` | Dòng đề xuất AI chờ duyệt (có cổng, nhẹ) |
