# features/checkout

```mermaid
flowchart TD
  A["Khách điền thông tin nhận hàng"] --> T{"Cờ tìm địa chỉ bật?"}
  T -- "có, khách bấm Tìm địa chỉ" --> V["Tìm gợi ý VietMap qua máy chủ Cá Về"]
  V --> G["Điền số nhà, hiện gợi ý phường để khách tự chọn"]
  G --> B{"Bấm Đặt hàng"}
  T -- "tắt hoặc khách gõ tay" --> B
  B -- "còn chỗ sai" --> A
  B -- "hết hàng" --> C["Sửa giỏ rồi đặt lại"]
  B -- "mất mạng" --> D["Thử lại cùng mã yêu cầu"]
  B -- "đặt được" --> E["Mở cổng chuyển khoản quét mã QR, giữ hàng 30 phút"]
  D --> E
  C --> B
  E --> K{"Cổng đưa khách quay về đâu?"}
  K -- "trong app hoặc còn mã phiên" --> P{"Đơn còn chờ tiền mà đã mở cổng?"}
  K -- "trình duyệt tách bộ nhớ với app" --> L["Nhắc quay lại app, tra bằng mã đơn và số điện thoại"]
  L --> P
  P -- "có, ở màn thanh toán" --> W["Cảnh báo đừng trả hai lần, tự hỏi lại 10 giây, hỏi chắc trước khi mở lại cổng"]
  W -- "chọn đã chuyển" --> H["Chờ xác nhận tiền"]
  W -- "chọn chưa chuyển" --> E
  P -- "về từ cổng thành công" --> H
  H --> I["Trang đơn: đã thanh toán, theo dõi giao hàng"]
```

Đặt hàng, thanh toán và trang đơn (cũng là trang tra cứu) của Shop, Shop lô 3+4 + VietMap phương án A
(`doc/features/2026-10-06-shop-giao-dien-moi/02b-tech-design.md` §1, §1.9b, §3.3–3.5, §6) và chống trả hai lần khi cài app
(`doc/features/2026-12-12-shop-install-app/02b-tech-design.md` §6.2–6.3).

## Nội dung

- `components/CheckoutScreen.tsx` — `/shop/checkout/`: form nhận hàng, ô tick tuỳ chọn nhớ người nhận trên máy (RC-1, không tick sẵn, tách riêng dưới khối địa chỉ), ô đồng ý chính sách đặt hàng (không tick sẵn), tìm địa chỉ VietMap, gửi đơn,
  các hộp thoại C3 (hết hàng), C4 (mất mạng), C5 (tìm địa chỉ lỗi), C8 (429), C9 (chính sách đổi), X2 (Shop tạm ngưng).
- `savedRecipients.ts` — đọc/ghi/xoá khoá `localStorage` `shop_saved_recipients_v1` (RC-1, quyết định 2026-12-20): có `version` và `consentVersion`, lưu tối đa 3 người nhận theo SĐT chuẩn hoá, tự xoá khi dữ liệu hỏng hoặc lệch `consentVersion`, bọc `try/catch` mọi truy cập storage, kiểm mã tỉnh/quận/phường còn trong danh mục trước khi điền. Có test `scripts/test-saved-recipients.mjs` và e2e `e2e/shop_saved_recipients.py`.
- `components/OrderScreen.tsx` — `/shop/orders/?code=&result=`: tra cứu (F1/F2) và mọi màn đơn. Chọn màn bằng `orderState.ts`.
  Màn con: `PaymentView` (D1, D2, nền D4), `PendingView` (D3), `ExpiredView` (D4 trang), `OrderView` (E1–E5), `LookupForm`,
  `GatewayReturnNotice` (cảnh báo đơn đã mở cổng), `AppReturnHint` (nhắc quay lại app khi cổng đưa về trình duyệt ngoài).
- `orderState.ts` — `screenFor(order, result, clock)`: trạng thái máy chủ + `result` URL → màn; đồng hồ giữ hàng; dòng thời gian.
- `gatewayReturn.ts` — `repayWarning`, `shouldShowAppReturnHint`, `appReturnCopy`, `orderInstallPromptContext` (S7: 3 lớp chống
  trả hai lần dựa `payment_pending_since` và gợi ý cài trên trang đơn đã thanh toán). Thuần TypeScript, có test `scripts/test-gateway-return.mjs`.
- `components/AddressField.tsx`, `AdministrativeUnitPicker.tsx` — địa chỉ có cấu trúc (STA-02): kiểu mới/cũ, tỉnh → [huyện] → xã chọn từ `GET /api/shop/administrative-units/`, ô tìm không dấu, nút "Tìm địa chỉ" (chỉ hiện khi `site-info.address_search_enabled === true`), banner gợi ý phường + nút "Dùng phường này", gửi `delivery_address_parts`.
- `components/AddressSearchSheet.tsx`, `addressSearch.ts` — hộp tìm địa chỉ qua máy chủ Cá Về (`POST /api/shop/address-search/`, `POST /api/shop/address-place/`, 02b §1.9b phương án A): không nạp thư viện bản đồ, không gọi thẳng dịch vụ bản đồ ngoài từ trình duyệt, không xin vị trí, không toạ độ; dòng thông báo VietMap hiện trước request đầu tiên; lỗi 503/mạng đóng hộp rồi mở C5, hai lần lỗi trong phiên thì lần bấm sau mở thẳng C5.
- `formRules.ts`, `reorder.ts` — luật form, dựng lại giỏ ("Đặt lại", "Mua lại"). Thuần TypeScript, có test.
- `requestId.ts` — `client_request_id` (sessionStorage, kèm vân tay giỏ) để không tạo đơn trùng.
- `lookupToken.ts` — mã tra đơn trong sessionStorage (`cangcaloc_order_tokens_v1`), không bao giờ trên URL.
- `gateway.ts` — chuyển sang cổng thanh toán (`fields` giữ nguyên thứ tự, BR-TT-13). `MockGatewayPanel` chỉ có ở mock.

## Quy tắc

- Không đưa tên, SĐT, địa chỉ lên URL, console, `sessionStorage` hay Cache Storage. SĐT khách gõ ở form tra đơn bị bỏ ngay khi tra xong.
- **Ngoại lệ có đồng ý trên máy khách (RC-1, quyết định 2026-12-20, memo pháp lý `05-phap-ly.md` mục 2):** chỉ khi khách chủ động tick "Nhớ thông tin người nhận trên máy này cho lần đặt sau" và tạo đơn thành công mới lưu họ tên, SĐT chuẩn hoá, kiểu địa chỉ, mã tỉnh/quận/phường, số nhà, ngày lưu và `consentVersion` vào đúng một khoá `localStorage` `shop_saved_recipients_v1` (tối đa 3 người nhận). Không gửi dữ liệu đã lưu lên máy chủ, không hiện ở trang nào ngoài `/shop/checkout/`, bỏ tick khi đặt thì xoá bản của SĐT đó, bấm "Xoá thông tin đã lưu" thì xoá khoá ngay.
- Trang đơn công khai không hiện người nhận. Không chữ "hoàn tiền", không tên cổng thanh toán, không nút "Huỷ đơn".
- Gọi API qua `lib/api.ts` (`createOrder`, `lookupOrder`, `startCheckoutSession`, `searchAddress`, `getAddressPlace`) kèm nhánh mock trong `lib/mock.ts`.
