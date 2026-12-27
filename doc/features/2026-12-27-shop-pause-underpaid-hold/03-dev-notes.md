# Ghi chú triển khai — Tạm ngưng nhận đơn và giữ đơn chuyển thiếu

```mermaid
flowchart TD
  A["Khách mở trang nhận hàng hoặc bấm đặt hàng"] --> B{"Đang tạm ngưng?"}
  B -- "có" --> C["Hiện màn tạm ngưng có số gọi, nút thử lại và xem giỏ"]
  B -- "không, nhưng máy chủ lỗi" --> D["Hiện thông báo hệ thống bận, giữ nguyên thông tin đã điền"]
  B -- "không, máy chủ nhận đơn" --> E["Chuyển sang bước thanh toán như bình thường"]
  F["Khách tra cứu đơn chuyển thiếu đã quá giờ giữ"] --> G["Hiện màn đã nhận một phần tiền, số còn thiếu và số gọi cửa hàng"]
```

## Lô 2 — FE Shop (`OS-1`, `OS-2`)

- **Vai:** `fe-dev` (`gemini-4-carbon`, mức `high`) · **Ngày:** 27/12/2026
- **Story / AC:** `OS-1-AC1`, `OS-1-AC3`, `OS-1-AC4`, `OS-1-AC8` (`BR-BH-37`); `OS-2` trang đơn `payment_short` (`BR-BH-03` sửa)
- **Lệch thiết kế:** Không có.

### 1. Hai file thêm ngoài danh sách gốc 02c (điều phối viên đã duyệt qua Orca `msg_e4a6274bf5e3`)

1. `frontend/features/checkout/components/OrderScreen.tsx`: chỉ thêm nhánh `screen === "payment_short"` điều hướng sang màn mới `PaymentShortView` (do `OrderScreen.tsx` là nơi điều phối toàn bộ `OrderScreenKey` sang các màn con).
2. `frontend/features/checkout/components/CheckoutScreen.module.css`: chỉ thêm lớp CSS cho màn tạm ngưng (`02b` §6.4 A) và thông báo lỗi hệ thống (`02b` §6.4 B), dùng toàn bộ token CSS sẵn có trong `globals.css`, không dùng inline style hay mã hex rời.

### 2. Quyết định nhỏ đã xác nhận với điều phối viên

- Trong `frontend/lib/types.ts`: ngoài `OrderState` thêm `"payment_short"` và kiểu lỗi `ShopPausedErrorData`, bổ sung hai trường tuỳ chọn `paid_total?: Money` và `missing?: Money` vào `OrderLookupResult` khớp contract `02b` §4.6.
- Trong `frontend/features/checkout/components/CheckoutScreen.tsx`: giữ nguyên nhánh mất kết nối mạng (`!(err instanceof ApiError)`) mở hộp thoại C4 ở đầu `handleSendError` để không ảnh hưởng kịch bản C4 của `shop_full_flow.py` (`BR-BH-27`); mọi `ApiError` có `status >= 500` không mang mã `SHOP_PAUSED` hoặc `SHOP_CLOSED` (500, 502, 503 khác, 504) hiển thị banner lỗi hệ thống `02b` §6.4 B (không chứa chữ `"tạm ngưng"`), giữ nguyên dữ liệu đã điền và giỏ hàng.
- Khi `SHOP_CLOSED` (thiếu chính sách quyền riêng tư đã đăng), giữ nguyên màn `EmptyState` cũ đúng `02b` §3.4 & §6.4 A.

### 3. Tóm tắt thay đổi theo file

- **Kiểu dữ liệu, API & mock trạng thái nhận đơn (`OS-1`):**
  - `frontend/features/site/types.ts`: thêm `OrderingStatusResponse` (`{ paused: boolean; paused_since: string | null }`) và trường tuỳ chọn `ordering?: OrderingStatusResponse` trên `SiteInfoResponse` (`02b` §2.3).
  - `frontend/features/site/api.ts`: thêm `getOrderingStatus()` gọi `GET /api/shop/ordering-status/` trực tiếp qua `apiFetch` (`cache: "no-store"`), tách hoàn toàn khỏi `siteInfoCache` 5 phút của `getSiteInfo()`; nhánh mock dùng điều kiện literal `process.env.NEXT_PUBLIC_USE_MOCK === "1"` + `import("./mock")` động để bản build thật cắt sạch seed.
  - `frontend/features/site/mock.ts`: thêm `ordering` vào `MOCK_SELLER_INFO`, hàm `mockOrderingStatus()`, `readMockOrderingStatus()`, `setMockOrderingPaused()` và gắn `window.__caveMock.setShopPaused(paused, pausedSince)` / `window.__caveMock.shopOrdering(...)` (lưu cờ ở `cangcaloc_mock_shop_ordering_v1`, không chứa dữ liệu khách).
- **Màn đặt hàng Shop (`OS-1-AC1`, `AC3`, `AC4`, `AC8`):**
  - `frontend/features/checkout/components/CheckoutScreen.tsx` & `CheckoutScreen.module.css`: gọi `getOrderingStatus()` song song với `getSiteInfo()` và `getPrivacyPolicy()` khi mở trang (lỗi `ordering-status` vẫn coi như đang mở theo `02b` §3.5); tách `SHOP_PAUSED` sang màn tạm ngưng mới có tiêu đề `"Cá Về tạm ngưng nhận đơn online"`, câu mô tả kèm hotline từ `pickHotline`, và 3 nút `"Gọi {hotline}"` · `"Thử lại"` · `"Xem giỏ"`; tách `5xx` không mã sang banner lỗi hệ thống `02b` §6.4 B.
- **Trang đơn thiếu tiền quá giờ (`OS-2`, `payment_short`):**
  - `frontend/lib/types.ts`: thêm `"payment_short"` vào `OrderState`, `ShopPausedErrorData`, và `paid_total?: Money`, `missing?: Money` vào `OrderLookupResult`.
  - `frontend/features/checkout/orderState.ts`: thêm `"payment_short"` vào `OrderScreenKey` và nhánh `case "payment_short"` trong `screenFor` trả `{ screen: "payment_short", banner: null, pollMs: POLL_SLOW_MS }` (30 giây); giữ nguyên `isPaymentScreen` (`false`) và `effectiveState` (chỉ đổi `awaiting_payment`).
  - `frontend/features/checkout/components/OrderStatusBadge.tsx`: thêm tông `"warn"` cho `payment_short`.
  - `frontend/features/checkout/components/PaymentShortView.tsx` & `PaymentShortView.module.css` (mới), gắn từ `OrderScreen.tsx`: hiện nhãn trạng thái `"Đã nhận một phần tiền"`, tiêu đề `"Cá Về đã nhận một phần tiền"`, câu mô tả `02b` §6.4 C kèm `{missing}` và `{hotline}`, bảng tổng tiền / đã nhận / còn thiếu, danh sách món `OrderLines`, nút gọi cửa hàng / tiếp tục mua và khối tra đơn khác; không có đồng hồ đếm ngược, không có mã QR hay tên cổng thanh toán, không có thông tin người nhận.
  - `frontend/lib/mock.ts`: thêm đơn mẫu `SO000000-MOCKB5` (tổng `720.000đ`, đã nhận `500.000đ`, thiếu `220.000đ`, quá hạn giữ hàng → `state = "payment_short"`), nhánh `SHOP_PAUSED` trong `mockCreateOrder` (sau bước trả đơn cũ theo `client_request_id`, kích hoạt qua `window.__caveMock.setShopPaused(true)` hoặc `#paused`) và nhánh `#server503` cho lỗi 503 không mã.
- **Test đơn vị & E2E:**
  - `frontend/scripts/test-order-state.mjs`: thêm 6 ca kiểm cho `payment_short` (`screenFor` không `result` / `result=success` / `result=cancel`, `isPaymentScreen === false`, `effectiveState` khi `remaining = 0`, `buildOrderTimeline === []`).
  - `frontend/e2e/shop_pause_underpaid_hold.py` (mới): kiểm 360 px và 1280 px ở cả hai chế độ — (1) phục vụ `frontend/out` (`USE_MOCK=0`) trên cổng ngẫu nhiên `127.0.0.1:0` kèm `route` theo contract `02b`, và (2) chạy trực tiếp với dev server `NEXT_PUBLIC_USE_MOCK=1` trên cổng riêng `3201`.

### 4. Số lượng test trước và sau Lô 2

| Bộ kiểm thử | Trước Lô 2 | Sau Lô 2 | Ghi chú |
|---|---|---|---|
| `frontend/scripts/test-order-state.mjs` | 101/101 đạt | 107/107 đạt | +6 ca cho `payment_short` |
| Toàn bộ `frontend/scripts/test-*.mjs` (14 file) | 945/945 đạt | 951/951 đạt | 0 lỗi |
| `frontend/e2e/shop_pause_underpaid_hold.py` (contract route, `USE_MOCK=0`) | — | 26/26 PASS | 360 px & 1280 px, 0 lỗi console, 0 rò PII |
| `frontend/e2e/shop_pause_underpaid_hold.py --mock-server` (dev server cổng `3201`) | — | 10/10 PASS | Đã chụp & soát 6 ảnh 360/1280 ngoài git |

> Không chạy `frontend/e2e/run_shop_e2e.py` (cổng `8000/3000/3100`) theo đúng chỉ dẫn giao việc để tránh đụng các lô đang chạy song song; phần này QA chạy sau khi gộp.

### 5. API trong repo và thư viện ngoài đã dùng (`file:line`)

- `frontend/lib/api.ts:32` — `apiFetch` (gọi `GET /api/shop/ordering-status/` với `cache: "no-store"`).
- `frontend/lib/format.ts:29,102` — `formatPriceVnd`, `formatTimeDayVn` (định dạng tiền VNĐ và giờ Việt Nam).
- `frontend/lib/phone.ts:16` — `pickHotline` (lấy hotline hợp lệ từ `site-info`).
- `frontend/components/shopLinks.ts:24` — `contactTarget` (chuẩn hoá đích `tel:` hoặc trang liên hệ).
- `frontend/components/ui/Banner.tsx:26` — `Banner` (`tone="crit"`, `live="assertive"`).
- `frontend/components/ui/Button.tsx:44` — `Button` (`primary`, `secondary`, `ghost`, `loading`).
- `frontend/components/ui/Icon.tsx:130` — `Icon` (`clock`, `phone`, `refresh`, `warning`, `copy`).
- `frontend/components/ui/Toast.tsx:51` — `useToast` (thông báo trạng thái khi sao chép mã đơn hoặc kiểm lại trạng thái tạm ngưng).
- `frontend/components/ui/cx.ts:4` — `cx` (ghép class CSS Module).
- `frontend/features/checkout/components/OrderLines.tsx:26` — `OrderLines` (danh sách món trong đơn trên `PaymentShortView`).
- `frontend/features/checkout/components/LookupForm.tsx:29` — `LookupForm` (khối `"Tra đơn khác"` trên `PaymentShortView`).
- `frontend/features/checkout/components/OrderStatusBadge.tsx:20` — `OrderStatusBadge` (nhãn trạng thái đơn tông `"warn"`).
- `frontend/node_modules/@types/react/index.d.ts:1883,1993,2045,2069,2077` — `useState`, `useRef`, `useEffect`, `useCallback`, `useMemo` (`react`).
- `frontend/node_modules/next/dist/client/components/navigation.d.ts:24,62` — `useSearchParams`, `useRouter` (`next/navigation`).
- `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/site-packages/playwright/sync_api/__init__.py:88` — `sync_playwright` (`playwright.sync_api`).

### 6. Bằng chứng cổng kiểm chứng (20 dòng cuối mỗi lệnh)

#### 6.1 `cd frontend && npm ci && npx tsc --noEmit && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build`

```text
Route (app)                                 Size  First Load JS
┌ ○ /                                    7.95 kB         144 kB
├ ○ /_not-found                            574 B         104 kB
├ ○ /about                               4.57 kB         141 kB
├ ○ /blog                                6.16 kB         150 kB
├ ○ /install-app                         5.57 kB         138 kB
├ ○ /pages                               5.39 kB         141 kB
├ ○ /shop                                7.86 kB         148 kB
├ ○ /shop/cart                           11.3 kB         152 kB
├ ○ /shop/checkout                       22.2 kB         161 kB
├ ○ /shop/item                           6.62 kB         143 kB
└ ○ /shop/orders                         13.8 kB         153 kB
+ First Load JS shared by all             103 kB
  ├ chunks/255-0e5ac6cd71b0e266.js       46.7 kB
  ├ chunks/4bd1b696-c023c6e3521b1417.js  54.2 kB
  └ other shared chunks (total)          2.06 kB


○  (Static)  prerendered as static content
```

#### 6.2 `cd frontend && node scripts/check-no-mock.mjs`

```text
check-no-mock: 4 file mock, 29 chuỗi seed, 76 file build (out/)
check-no-mock: XANH — không thấy seed mock nào trong bản build.
```

#### 6.3 `python3 scripts/check_naming.py`

```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemGroupModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
```
