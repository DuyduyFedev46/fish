# HD-4 — Nhật ký phát triển tài liệu tạm ngưng nhận đơn và đơn chuyển thiếu được giữ trong HDSD

```mermaid
flowchart TD
  A["Đọc màn hình thật trên trang quản lý và cửa hàng"] --> B["Thêm hai mục hướng dẫn mới và sửa câu cũ lệch luật giữ hàng"]
  B --> C["Thêm hai câu hỏi mới vào mục Câu hỏi thường gặp"]
  C --> D["Chụp ảnh từng bước trên máy chủ thử dữ liệu giả và dựng tài liệu vào thư mục tạm"]
  D --> E{"Cổng kiểm chứng đạt?"}
  E -- "Chưa" --> B
  E -- "Đạt" --> F["Ghi nhật ký, lưu nhánh làm việc và bàn giao điều phối viên"]
```

## 1. Đã thực hiện (`fe-dev` — HD-4)

### 1.1. Thêm hai mục hướng dẫn mới vào Chương 5 (Xử lý đơn — Đơn và tiền) và đồng bộ sơ đồ, quy tắc (`scripts/guide_doc/chapters.py`)
- **Mục `5.2` (`HD-4-AC1`):** *"Tạm ngưng nhận đơn và mở lại nhận đơn trực tuyến trên Shop"*
  - Ghi đầy đủ 5 ý tóm tắt và 7 bước thao tác kèm ảnh chụp màn hình ERP thật khoanh đỏ (`img/ch5/5_2-step-01.png` .. `5_2-step-07.png`):
    - **Ai bấm được & vị trí nút:** chỉ **Chủ** và **Quản lý** thấy dải `Shop đang nhận đơn` kèm nút `Tạm ngưng nhận đơn` ngay đầu màn `Tổng quan` (trên dải 5 thẻ số liệu); Nhân viên kho, Nhân viên gọi xác nhận và Nhân viên giao không thấy nút này (gọi thẳng API máy chủ cũng từ chối `403`).
    - **Chọn lý do cố định:** hộp thoại `Tạm ngưng nhận đơn Shop?` nhắc rõ `Khách vẫn xem được hàng nhưng chưa đặt được đơn mới. Đơn đã đặt vẫn chạy như thường.`, bắt buộc chọn 1 trong 5 mục trong khung `Lý do tạm ngưng *` (`Thanh toán đang trục trặc`, `Hệ thống đang trục trặc`, `Đang cập nhật hàng`, `Tạm chưa giao được`, `Lý do khác` — không có ô gõ chữ tự do) rồi bấm nút đỏ `Tạm ngưng` (hoặc `Thôi`), tự lưu `Nhật ký hoạt động`.
    - **Dải báo ở Tổng quan:** mọi tài khoản vào màn `Tổng quan` đều thấy dải cảnh báo vàng `Shop đang tạm ngưng nhận đơn từ HH:MM DD/MM, lý do: …` theo giờ Việt Nam (Chủ và Quản lý thấy thêm `· người bấm: …` và nút `Mở lại nhận đơn`; vai trò khác chỉ thấy dải báo).
    - **Shop thấy gì:** khách vẫn xem hàng, giỏ hàng vẫn giữ nguyên; mở bước đặt hàng (`/shop/checkout/`) hoặc bấm `Đặt hàng` hiện màn `Cá Về tạm ngưng nhận đơn online` kèm câu `Bạn vẫn xem hàng được, giỏ hàng vẫn được giữ. Gọi <số gọi cửa hàng> để đặt hàng, hoặc quay lại sau ít phút.` (lấy từ cấu hình cửa hàng) và 3 nút `Gọi <số gọi>` (hoặc `Liên hệ chúng tôi`), `Thử lại`, `Xem giỏ`; đơn đã tạo trước đó vẫn thanh toán, gọi xác nhận và giao như thường. Phân biệt rõ với lỗi máy chủ `5xx` khác (giữ nguyên biểu mẫu và hiện dải `Hệ thống đang bận nên chưa đặt được hàng. Bạn bấm Đặt hàng lại sau ít phút, hoặc gọi <số gọi> để đặt.`).
    - **Mở lại nhận đơn:** bấm `Mở lại nhận đơn` → hộp thoại `Mở lại nhận đơn?` (`Khách đặt được ngay.`) → bấm `Mở lại` (hoặc `Thôi`), có hiệu lực ngay lập tức không chờ bộ nhớ đệm.
- **Mục `5.3` (`HD-4-AC2`):** *"Đơn chuyển thiếu được giữ chờ xử lý và huỷ kèm lập phiếu hoàn"*
  - Ghi đầy đủ 5 ý tóm tắt và 10 bước thao tác kèm ảnh chụp màn hình ERP thật khoanh đỏ (`img/ch5/5_3-step-01.png` .. `5_3-step-10.png`):
    - **Không tự huỷ khi đã có tiền về (`BR-BH-03`):** hết 30 phút giữ chỗ chỉ tự huỷ đơn chưa có khoản tiền nào về; đơn `Giữ chỗ` đã có ít nhất một khoản chuyển khoản thật khớp mã đơn nhưng còn thiếu (loại khoản `Chuyển thiếu`, chưa hoàn và chưa có phiếu hoàn `Chờ hoàn tiền` / `Đã hoàn tiền`) vẫn giữ nguyên trạng thái `Giữ chỗ` và giữ hàng trên lô FEFO (không có cơ chế tự huỷ đơn chuyển thiếu sau N giờ; đơn tự huỷ trước ngày áp luật không khôi phục).
    - **Khối `Cần chú ý`, mốc khẩn 24 giờ và `Hàng chờ thanh toán`:** màn `Tổng quan` của Chủ vựa hiện dòng đỏ `<N> đơn chuyển thiếu đang chờ xử lý` và liệt kê tối đa 10 đơn cũ nhất bên dưới (`<Mã đơn> · thiếu <số tiền> · quá giờ <thời gian>`, không lộ tên/SĐT/địa chỉ khách hay giá vốn); đơn quá hạn giữ chỗ từ **24 giờ** trở lên đổi sang chữ đỏ khẩn `quá 24 giờ, cần xử lý ngay`. Tại thẻ `Hàng chờ thanh toán`, cột `Đơn` gắn nhãn vàng `Đơn quá giờ, đang giữ` kèm `Thiếu <số tiền>`; trên `Chi tiết đơn`, ô `Còn giữ chỗ` ghi `Quá giờ, đang chờ xử lý tiền thiếu`.
    - **Hai cách xử lý:** (1) Khách bù đủ tổng đơn → Chủ vựa mở giao dịch ở `Hàng chờ thanh toán` bấm `Xác nhận đơn đủ tiền` (hộp thoại `Xác nhận đơn đã đủ tiền`, nút `Xác nhận đơn đủ <tổng tiền>`) để xuất hoá đơn và sang `Đang xử lý`; (2) Khách không bù → Chủ vựa (hoặc Quản lý) mở `Chi tiết đơn` bấm nút `…` (`Thao tác khác`) → chọn mục đỏ `Huỷ và hoàn phần đã trả` → hộp thoại `Huỷ và hoàn phần đã trả` chọn `Lý do huỷ *` (`Khách không chuyển bù`, `Khách đổi ý`, `Không liên lạc được khách`, `Lý do khác`) và `Ghi chú` nếu cần → bấm `Huỷ và lập phiếu hoàn tiền` để nhả giữ chỗ, đổi đơn sang `Đã huỷ` và sinh `Phiếu hoàn tiền` trạng thái `Chờ hoàn tiền`.
    - **Khách thấy gì trên trang đơn Shop:** khách không tự huỷ đơn hay tự báo đã trả trên Shop (`BR-BH-28`); khi đơn chuyển thiếu đã quá 30 phút giữ chỗ, trang tra cứu đơn ẩn đồng hồ đếm ngược, ẩn mã QR và ẩn thông tin người nhận, hiện nhãn `Đã nhận một phần tiền`, tiêu đề `Cá Về đã nhận một phần tiền`, câu `Đơn còn thiếu <số tiền thiếu>. Hàng vẫn được giữ cho bạn. Cá Về sẽ gọi để hướng dẫn chuyển bù hoặc hoàn lại phần đã chuyển. Cần gấp, gọi <số gọi>.`, bảng `Tổng tiền đơn` / `Đã nhận` / `Còn thiếu` và nút `Gọi <số gọi>` (hoặc `Liên hệ chúng tôi`), `Tiếp tục mua`.
- Đánh số lại các mục tiếp theo của Chương 5 thành `5.4` (Gọi xác nhận), `5.5` (Điều phối giao hàng) và `5.6` (Việc giao của tôi trên điện thoại).
- **Cập nhật sơ đồ Mermaid và câu chữ cũ theo `BR-BH-03`, `BR-BH-28`, `BR-BH-37`:**
  - Cập nhật `MASTER_FLOWCHART` (tách nhánh `Quá hạn, chưa có tiền` tự huỷ với nhánh `Chuyển thiếu` giữ đơn chờ xử lý bù hoặc hoàn) và sơ đồ Mermaid đầu Chương 5 (bổ sung nhánh tạm ngưng nhận đơn đầu ca và tách nhánh chuyển thiếu không tự huỷ khỏi các khoản chuyển thừa/sai mã/tiền về sau khi tự huỷ).
  - Bổ sung `RuleItem("BR-BH-37", ...)` và `RuleItem("BR-BH-03", ...)` vào hộp quy tắc Chương 5; cập nhật `RuleItem("BR-BH-03", ...)` ở Chương 4, `RuleItem("BR-BH-06", ...)` và `RuleItem("BR-TT-04", ...)` ở Chương 5; cập nhật bảng `7.1a` (trạng thái `Giữ chỗ`, `Hết giờ giữ chỗ`, `Đã huỷ`) và bảng `7.2` (thêm dòng quyền `Tạm ngưng và mở lại nhận đơn trên Shop` và quyền huỷ đơn chuyển thiếu).

### 1.2. Cập nhật mục `7.3. Câu hỏi thường gặp` (`HD-4-AC3`, `HD-4-AC4`)
- Sửa **Câu 9** (nhóm `Đơn và thanh toán`): tách rõ trường hợp quá 30 phút chưa có khoản tiền nào khớp mã đơn (gồm cả chuyển khoản quên/sai mã đơn chưa gắn vào đơn) sẽ tự huỷ sang `Hết giờ giữ chỗ`, khác với trường hợp đã nhận khoản chuyển thiếu khớp mã đơn thì không tự huỷ; cập nhật `source` dẫn `BR-BH-03`, `doc/decisions.md` mục `2026-12-27`, `backend/config/settings.py:282` và `backend/apps/sales/orders/services.py:584,696-729`.
- Thêm 2 câu hỏi mới vào nhóm `Đơn và thanh toán`:
  - **Câu 13:** *"13. Muốn ngừng nhận đơn tạm thời thì làm sao?"*
  - **Câu 14:** *"14. Khách chuyển thiếu tiền thì đơn có bị huỷ không?"*
- Đánh số nối tiếp các câu thuộc Nhóm 4..7 thành **Câu 15 – Câu 26** (tổng cộng **26 câu · 7 nhóm**).

### 1.3. Mở rộng nhẹ bộ dựng tài liệu và thêm bước chụp kịch bản (`scripts/guide_doc/render_doc.py`, `scripts/guide_video/sessions/e6_orders_payments.py`)
- Thêm hai trường tuỳ chọn `steps_attr: str = "steps"` và `notes: tuple[str, ...]` vào `SectionSpec` (`chapters.py`) và dựng danh sách `<ul class="section-notes">` kèm cơ chế nạp hàm bước chụp phụ trong `render_doc.py` để tái sử dụng tệp kịch bản `e6_orders_payments.py` sẵn có (không tạo tệp mới).
- Trong `scripts/guide_video/sessions/e6_orders_payments.py`: sửa câu thoại cũ `"mười lăm phút"` thành `"ba mươi phút … chưa nhận khoản tiền nào"` ở bước 5 của `steps`, và bổ sung hai hàm bước chụp `steps_pause_shop_ordering` (7 ảnh) cùng `steps_underpaid_hold` (10 ảnh trên dữ liệu giả `QA-SO-13` quá 26 giờ và một đơn mẫu `CA-THU` chuyển thiếu quá 2 giờ 15 phút).

## 2. Giả định & tuân thủ ràng buộc

- Không có giả định tự suy diễn: mọi nhãn giao diện, mã trạng thái, ngưỡng 30 phút / 24 giờ và phân quyền đều đối chiếu trực tiếp từ mã nguồn trên `HEAD` (`249f175a`).
- Không viết bất kỳ tính năng nào chưa hiện thực (không viết khách tự báo đã trả tiền, không viết khách tự huỷ đơn trên Shop, không viết hệ thống tự huỷ đơn chuyển thiếu sau 24 giờ).
- Bản dựng chỉ xuất ra `/tmp/cave-hdsd-hd4`; **tuyệt đối không** ghi vào `~/Documents/CaVe-HDSD` và không commit tệp HTML/PDF/PNG xuất ra.

## 3. Đối chiếu nhãn giao diện thật & API đã dùng (`file:line`)

### 3.1. Nhãn màn hình ERP (`erp-console/`) và Shop (`frontend/`) đã dùng
- `erp-console/features/overview/components/OverviewScreen.tsx:176` — đặt `<ShopOrderingBanner />` ngay đầu màn `Tổng quan`, trên dải 5 thẻ số liệu.
- `erp-console/features/overview/components/ShopOrderingBanner.tsx:23-24,60,67,83,98,101,157,166,180,188,220-264` — dải `Shop đang nhận đơn`, nút `Tạm ngưng nhận đơn`, hộp thoại `Tạm ngưng nhận đơn Shop?`, câu nhắc `Khách vẫn xem được hàng nhưng chưa đặt được đơn mới. Đơn đã đặt vẫn chạy như thường.`, khung `Lý do tạm ngưng *`, nút `Thôi` / `Tạm ngưng`, thông báo `Đã tạm ngưng nhận đơn Shop.`, nút `Mở lại nhận đơn`, hộp thoại `Mở lại nhận đơn?` (`Khách đặt được ngay.`, nút `Thôi` / `Mở lại`), thông báo `Đã mở lại nhận đơn Shop.` và thông báo `403` `Bạn không có quyền tạm ngưng nhận đơn.`.
- `erp-console/features/overview/view.ts:9,12-18,38-52,75,101-146` — `UNDERPAID_HOLD_ALERT_HOURS = 24`, 5 nhãn lý do tạm ngưng cố định (`Thanh toán đang trục trặc`, `Hệ thống đang trục trặc`, `Đang cập nhật hàng`, `Tạm chưa giao được`, `Lý do khác`), câu dải báo `Shop đang tạm ngưng nhận đơn từ …, lý do: … · người bấm: ….`, dòng `đơn chuyển thiếu đang chờ xử lý` và chuỗi `thiếu <số tiền> · quá giờ <X giờ Y phút>` / `quá 24 giờ, cần xử lý ngay`.
- `erp-console/features/overview/components/AttentionBlock.tsx:75-103` — danh sách dòng `data-attention="underpaid_held"` và tối đa 10 dòng con `data-underpaid-held-item` mở thẳng `/orders/detail/?id=…`.
- `erp-console/features/orders/components/PaymentQueueScreen.tsx:83-90,120` — ô tìm `Tìm khoản tiền`, cột `Đơn` gắn chip `Đơn quá giờ, đang giữ` và chữ `Thiếu <số tiền>`.
- `erp-console/features/orders/components/CancelUnderpaidModal.tsx:73-126` & `erp-console/features/orders/components/ActionModal.tsx:50,68-86` — hộp thoại `Huỷ và hoàn phần đã trả`, cảnh báo `Hàng giữ cho đơn sẽ được nhả. Hệ thống lập phiếu hoàn tiền <số đã nhận> chờ anh/chị chuyển trả.`, khối tóm tắt `Đơn` / `Tổng đơn` / `Đã nhận`, ô `Lý do huỷ *`, ô `Ghi chú` (`maxLength=200`), nút `Quay lại` và nút đỏ `Huỷ và lập phiếu hoàn tiền`.
- `erp-console/features/orders/orderDetailModel.ts:41-46,121-122,145-177,207` — 4 lý do huỷ đơn chuyển thiếu (`Khách không chuyển bù`, `Khách đổi ý`, `Không liên lạc được khách`, `Lý do khác`), mục menu `Huỷ và hoàn phần đã trả`, giữ nguyên chip `Giữ chỗ` khi `heldForPayment=true` và nút `Xác nhận đơn đủ tiền`.
- `erp-console/features/orders/messages.ts:63,65,154-168,200,211-212,262,265` — các chuỗi `Còn giữ chỗ`, `Quá giờ, đang chờ xử lý tiền thiếu`, `Huỷ và hoàn phần đã trả`, `Huỷ và lập phiếu hoàn tiền`, `Đơn quá giờ, đang giữ`, `Xác nhận đơn đã đủ tiền`.
- `erp-console/features/orders/components/OrderDetailScreen.tsx:128-129,194,206-212,378-386,580-598` & `erp-console/shared/ui/detail/MoreMenu.tsx:21,68-105` — nút `…` (`aria-label="Thao tác khác"`), mục `role="menuitem"` mở `CancelUnderpaidModal`.
- `erp-console/features/orders/components/PaymentDetailScreen.tsx:80-83,210-220` & `erp-console/features/orders/components/RefundQueueScreen.tsx:26-32,74-80` — nút `Xác nhận đơn đủ tiền` trên chi tiết khoản tiền và bảng thẻ `Phiếu hoàn tiền` (`Hoàn tiền chờ chuyển`).
- `erp-console/shared/lib/enums.ts:22,26,27,35,41,71` — nhãn chip `Giữ chỗ`, `Đã huỷ`, `Hết giờ giữ chỗ`, `Chuyển thiếu`, `Chờ xử lý`, `Chờ hoàn tiền`.
- `frontend/features/checkout/components/CheckoutScreen.tsx:210,720-723,847-893,946-962` — màn `Cá Về tạm ngưng nhận đơn online`, câu `Bạn vẫn xem hàng được, giỏ hàng vẫn được giữ. Gọi {hotline} để đặt hàng, hoặc quay lại sau ít phút.` (hoặc `Liên hệ Cá Về để đặt hàng.`), ba nút `Gọi {hotline}` (hoặc `Liên hệ chúng tôi`) / `Thử lại` / `Xem giỏ`, và dải lỗi `5xx` `Hệ thống đang bận nên chưa đặt được hàng. Bạn bấm Đặt hàng lại sau ít phút, hoặc gọi {hotline} để đặt.`.
- `frontend/features/checkout/components/PaymentShortView.tsx:50-123` — trang đơn Shop trạng thái `payment_short`: huy hiệu `Đã nhận một phần tiền`, tiêu đề `Cá Về đã nhận một phần tiền`, câu `Đơn còn thiếu {missing}. Hàng vẫn được giữ cho bạn. Cá Về sẽ gọi để hướng dẫn chuyển bù hoặc hoàn lại phần đã chuyển. Cần gấp, gọi {hotline}.`, bảng `Tổng tiền đơn` / `Đã nhận` / `Còn thiếu`, nút `Sao chép mã đơn`, `Gọi {hotline}` (hoặc `Liên hệ chúng tôi`), `Tiếp tục mua`.

### 3.2. Mã nguồn backend đã đối chiếu nghiệp vụ (`file:line`)
- `backend/apps/sales/models/shop_ordering.py:6-37` — `ShopOrderingStatus`, 5 mã `Reason` và quyền `sales.pause_shop_ordering`.
- `backend/apps/sales/shop_ordering/services.py:37-127` — `current_status`, `ensure_ordering_open`, `public_ordering_dict` (chỉ trả `paused` và `paused_since`), `pause` và `resume` ghi `AuditLog`.
- `backend/apps/sales/shop_ordering/api.py:32-76` & `backend/apps/sales/shop_ordering/serializers.py:10-58` — các endpoint `/api/sales/shop-ordering/`, `pause/`, `resume/`, `/api/shop/ordering-status/` (`NoStoreMixin`) và quy tắc ẩn `paused_by` với vai không có `pause_shop_ordering`.
- `backend/apps/sales/orders/services.py:526,584,660,682-685,696-729,779-874` — kiểm hai lần `ensure_ordering_open` trong `create_order`, trả đơn cũ ở `place_order`, giữ đơn đã nhận tiền trong `cancel_unpaid_expired` và hàm `cancel_underpaid_order`.
- `backend/apps/sales/orders/api.py:295-320` & `backend/apps/sales/orders/next_steps.py:74-91` — action `cancel-underpaid` đòi đồng thời `sales.cancel_paid_order` và `sales.create_refund`.
- `backend/apps/sales/payments/services.py:229-299` — `_countable_payments`, `has_received_payment`, `underpaid_held_orders`, `is_order_held_for_payment`.
- `backend/apps/delivery/attention_api.py:28,39,106-133` — khối `underpaid_held` cho người có `sales.confirm_payment_manual`, ngưỡng `UNDERPAID_HOLD_ALERT_HOURS = 24`.
- `backend/apps/sales/orders/shop_state.py:39-45` & `backend/apps/sales/orders/shop_labels.py:13,17-20` — trạng thái `payment_short` (`Đã nhận một phần tiền`) và `expired` (`Đã huỷ vì quá giờ thanh toán`).
- `backend/config/settings.py:282,325` — `SALES_ORDER_TTL_MINUTES = 30`, `UNDERPAID_HOLD_ALERT_HOURS = 24`.

### 3.3. API trong repo và thư viện chuẩn Python gọi trực tiếp trong mã sửa đổi (`file:line`)
- `guide_video.dsl.Session` — `scripts/guide_video/dsl.py:37`
- `guide_video.dsl.load_session` — `scripts/guide_video/dsl.py:181`
- `guide_video.recorder.capture_session` — `scripts/guide_video/recorder.py:1793`
- `guide_video.recorder.CaptureStepRunner` (`create_demo_order`, `goto`, `click`, `type`, `select`, `wait_for`, `highlight`) — `scripts/guide_video/recorder.py:423,1420,1436,1494,1602,1712,1760`
- `guide_video.stack.shared_backend_python` — `scripts/guide_video/stack.py:320`
- `guide_video.stack.backend_env` — `scripts/guide_video/stack.py:368`
- `guide_video.stack.api_request` — `scripts/guide_video/stack.py:899`
- `dataclasses.dataclass` — `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/dataclasses.py:1202`
- `dataclasses.field` — `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/dataclasses.py:368`
- `dataclasses.replace` — `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/dataclasses.py:1453`
- `html.escape` — `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/html/__init__.py:12`
- `importlib.import_module` — `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/importlib/__init__.py:108`
- `subprocess.run` — `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/subprocess.py:506`
- `decimal.Decimal` — `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/_pydecimal.py:523`
- `datetime.datetime` / `datetime.timezone` — `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/datetime.py:1669,2297`
- `uuid.uuid4` — `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/uuid.py:721`

## 4. Kết quả Cổng kiểm chứng (20 dòng cuối từng lệnh)

### 4.1. `python3 scripts/guide_doc/render_doc.py --ports 84 --output-dir /tmp/cave-hdsd-hd4` (exit `0`)
```text
[capture] Đang chụp E2 — Nhập lô tại cảng (Mua hàng) (1440x900)...
[capture] Đang chụp E3 — Kho & lô, kiểm kê, hàng hoàn (1440x900)...
[capture] Đang chụp E12 — Đặt giá khuyến mãi và Hot deal (1440x900)...
[capture] Đang chụp S6 — Xem mục Hot deal và giá khuyến mãi (390x844)...
[capture] Đang chụp S1 — Xem hàng và tìm món (390x844)...
[capture] Đang chụp S2 — Đặt hàng và thanh toán (390x844)...
[capture] Đang chụp S3 — Tra cứu đơn (390x844)...
[capture] Đang chụp S4 — Cài app Cá Về lên điện thoại (390x844)...
[capture] Đang chụp S5 — Chính sách, Góc bếp, liên hệ (390x844)...
[capture] Đang chụp E6 — Đơn & tiền (1440x900)...
[capture] Đang chụp E6 — Đơn & tiền (1440x900)...
[capture] Đang chụp E6 — Đơn & tiền (1440x900)...
[capture] Đang chụp E7 — Gọi xác nhận đơn (1440x900)...
[capture] Đang chụp E8 — Giao hàng: phân việc, in tem, quét mã tem (1440x900)...
[capture] Đang chụp E8B — Việc giao của tôi trên điện thoại (390x844)...
[capture] Đang chụp E9 — Hoàn tiền chờ chuyển (1440x900)...
[capture] Đang chụp E10 — Khách hàng (1440x900)...
[capture] Đang chụp E15 — Báo cáo giá vốn và lãi lỗ (1440x900)...
[mermaid] Đang dựng 9 sơ đồ luồng sang inline SVG...
[doc] Đã ghi HTML offline: /private/tmp/cave-hdsd-hd4/HDSD-Ca-Ve.html
[doc] Đang xuất PDF khổ A4: /private/tmp/cave-hdsd-hd4/HDSD-Ca-Ve.pdf...
[done] Hoàn tất trong 316.2s · Số chương: 8 · Số ảnh: 398 · HTML: /private/tmp/cave-hdsd-hd4/HDSD-Ca-Ve.html · PDF: /private/tmp/cave-hdsd-hd4/HDSD-Ca-Ve.pdf (62.9 MB)
```

### 4.2. `grep -c 'id="faq"' /tmp/cave-hdsd-hd4/HDSD-Ca-Ve.html` (exit `0`)
```text
1
```

### 4.3. `grep -c "Tạm ngưng nhận đơn\|tạm ngưng nhận đơn" /tmp/cave-hdsd-hd4/HDSD-Ca-Ve.html` (exit `0`)
```text
3
```

### 4.4. `! grep -nE 'run\.app|web\.app|cave_erp_token|QaVideoPass' /tmp/cave-hdsd-hd4/HDSD-Ca-Ve.html` (exit `0`)
```text
(0 dòng khớp — exit 0)
```

### 4.5. `python3 scripts/check_naming.py` (exit `0`)
```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemGroupModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
```

### 4.6. Kiểm bổ sung bằng Playwright trên `/tmp/cave-hdsd-hd4/HDSD-Ca-Ve.html` và PDF
- Khung `360×800` và `1280×900`: mở `#faq` nhảy đúng đỉnh mục (`rectTop = 16 px`), có đủ `#sec-ch5-5-2` và `#sec-ch5-5-3`, đủ `26` thẻ `.faq-item` chia `7` nhóm, toàn bộ `400` thẻ `<img>` (`398` ảnh bước chụp + `2` ảnh Câu 1) nạp hoàn tất (`brokenImgs = 0`), `9` sơ đồ Mermaid SVG nhúng tĩnh, không lỗi console, không cuộn ngang (`scrollWidth == innerWidth` ở cả `360 px` và `1280 px`).
- PDF `/tmp/cave-hdsd-hd4/HDSD-Ca-Ve.pdf`: **253 trang A4** (`62,9 MB`).

## 5. Việc còn lại & câu hỏi mở

- **Việc còn lại (của điều phối viên sau khi QA đạt, theo `01-ac.md`):** đăng bản tài liệu từ thư mục tạm lên `/guide/` của **ERP staging**; giữ nguyên `~/Documents/CaVe-HDSD` cho tới khi Duy duyệt `OS-1`, `OS-2` lên production rồi mới đăng tài liệu lên ERP production cùng lúc.
- **Câu hỏi 🔴:** Không có.
