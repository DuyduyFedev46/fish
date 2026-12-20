# Kịch bản và lời thoại video hướng dẫn Shop — lô V1 (S1 bản thay thế, S2, S3, S4, S5)

```mermaid
flowchart TD
  A["Khách vào Shop Cá Về trên điện thoại"] --> B["Xem hàng, tồn ba mức và tìm món không dấu"]
  B --> C["Thêm món từng nửa ký, kiểm giỏ và áp mã giảm giá"]
  C --> D["Điền người nhận, địa chỉ, đồng ý chính sách rồi mở mã QR"]
  D --> E["Tra cứu tiến độ đơn hoặc thanh toán tiếp trong giờ giữ hàng"]
  A --> H["Bấm Cài đặt xem hướng dẫn cài app trên iPhone và Android"]
  A --> F["Xem chính sách minh bạch, Góc bếp và nhắn Zalo hỗ trợ"]
  E --> G{"Duy xem bộ video sáng 21/12"}
  H --> G
  F --> G
```

> Lô V1 · 2026-12-20 · Khung quay: điện thoại `390×844` (xuất dọc `1080×1920`), xưng **"mình / bạn"**, công khai (`internal=False`), mỗi câu lời thoại **≤ 20 từ**, 100% dữ liệu giả (không đọc tên/SĐT cá nhân thành tiếng, không lộ giá vốn).

## Tổng quan 5 phần của lô V1

| Mã | Tên phần | Tệp kịch bản | Số bước | Thời lượng mục tiêu | Luật nghiệp vụ & an toàn được giải thích trong lời thoại |
|---|---|---|---|---|---|
| **S1** | Xem hàng và tìm món *(bản lời thoại thay thế)* | *(Không ghi đè `s1_browse.py` của V0)* | 16 | ~2' | Mua theo lô cấp đông tại cảng, lô hạn sớm bán trước (FEFO); giá theo kg/combo; bán từ `0,5 kg` bước `0,5 kg`; tồn kho chỉ 3 mức (**Còn hàng / Sắp hết / Hết hàng**); tìm không dấu |
| **S2** | Đặt hàng và thanh toán | `scripts/guide_video/sessions/s2_checkout.py` | 25 | ~2' | Bước `0,5 kg`; hàng trong giỏ chưa giữ chỗ, bấm Đặt hàng mới chốt lô FEFO và giữ hàng `30 phút`; giá đã gồm giao hàng tại Phan Thiết; mỗi đơn 1 mã giảm giá; địa chỉ mới/cũ tìm không dấu; nhớ người nhận chỉ lưu trên máy khách; ô đồng ý quyền riêng tư không tick sẵn; quét mã QR tự xác nhận đơn |
| **S3** | Tra cứu đơn | `scripts/guide_video/sessions/s3_lookup.py` | 19 | ~1'15 | Tra bằng mã đơn + đủ SĐT qua POST (SĐT không lên URL); trang đơn công khai ẩn toàn bộ tên, SĐT, địa chỉ người nhận; thanh toán tiếp đơn còn hạn giữ hàng mà không tạo đơn trùng; quá `30 phút` đơn tự huỷ |
| **S4** | Cài app Cá Về lên điện thoại | `scripts/guide_video/sessions/s4_install_app.py` | 17 | ~1'15 | Thanh gợi ý đầu trang nút **Cài đặt** (đóng `X` ẩn 7 ngày, chỉ lưu ngày đóng trên trình duyệt); màn `/install-app/` có 2 thẻ **iPhone (Safari)** và **Android (Chrome)** tự mở đúng máy (`main 020e2f8`, LD-6/LD-7) |
| **S5** | Chính sách, Góc bếp, liên hệ | `scripts/guide_video/sessions/s5_policies_kitchen.py` | 18 | ~1'30 | Chân trang pháp lý hộ kinh doanh minh bạch; hoàn tiền qua chuyển khoản và không bao giờ hỏi OTP/mật khẩu; giá đã gồm giao hàng Phan Thiết; quyền riêng tư và lưu trên trình duyệt; thẻ món trong bài Góc bếp lấy giá trực tiếp từ cửa hàng; liên hệ hotline/Zalo kèm mã đơn `SO` |

---

## S1 — Xem hàng và tìm món *(bản lời thoại đề xuất thay thế — không đè tệp V0)*

> Ghi chú: `S1` do lô `V0` dựng mẫu tại `scripts/guide_video/sessions/s1_browse.py`. Bảng dưới đây là bản lời thoại thay thế của `V1` (16 bước, nhấn mạnh lý do cấp đông theo lô, tồn 3 mức, bán từng `0,5 kg` và tìm không dấu) để đối chiếu sau khi `V0` gộp mà không đè tệp của `V0`.

| Bước | Thao tác & bộ chọn | Zoom | Lời thoại (`say`, ≤ 20 từ/câu) | Giải thích nghiệp vụ |
|---:|---|:---:|---|---|
| 1 | `goto("/")` | — | Chào bạn, mình cùng dạo một vòng xem hải sản và tìm món trên Shop Cá Về nhé. | Mở trang chủ điện thoại |
| 2 | `highlight(text="Cá Về: hải sản cấp đông theo lô")` | Có | Cá Về mua hải sản theo từng lô tại cảng và cấp đông ngay để giữ trọn độ tươi. | Nguồn hàng theo lô, xuất lô hạn sớm trước |
| 3 | `scroll(css="#home-in-stock")` | — | Kéo xuống trang chủ, bạn thấy ngay các nhóm hải sản, món đang có và combo nấu nhanh. | Bố cục bán lẻ dễ quét trên điện thoại |
| 4 | `click(role=("link", "Xem tất cả"))` | Có | Mình bấm Xem tất cả để mở toàn bộ bảng hàng đang bán hôm nay. | Điều hướng sang `/shop/` |
| 5 | `wait_for(text="Tất cả hải sản")` | — | *(chờ tải danh mục, không lời)* | — |
| 6 | `highlight(css="nav[aria-label='Danh mục']")` | Có | Hàng chip trên đầu giúp bạn lọc riêng từng nhóm như Cá, Tôm, Mực hoặc Combo. | Lọc tại chỗ không tải lại trang |
| 7 | `click(css="nav[aria-label='Danh mục'] a:has-text('Cá')")` | Có | Mình bấm vào nhóm Cá để chỉ xem các món cá đang có. | Lọc nhóm Cá |
| 8 | `click(css="nav[aria-label='Danh mục'] a:has-text('Tất cả')")` | Có | Bấm lại Tất cả để xem đủ ba mức tình trạng hàng trên cửa hàng. | Quay về toàn bộ danh mục |
| 9 | `highlight(text="Sắp hết")` | Có | Shop chỉ báo ba mức dễ hiểu là Còn hàng, Sắp hết và Hết hàng, không rối số ký kho. | BR-BH-23: tồn kho công khai chỉ 3 mức |
| 10 | `highlight(role=("link", "Liên hệ chúng tôi"))` | Có | Món nào tạm hết theo mùa đánh bắt sẽ hiện nút Liên hệ chúng tôi để bạn hỏi đợt mới. | Món hết ẩn nút thêm giỏ |
| 11 | `click(role=("link", "Cá thu"))` | Có | Mình bấm vào món Cá thu để xem kỹ giá bán và quy cách đóng gói. | Sang `/shop/item/?code=CA-THU` |
| 12 | `wait_for(text="Thông tin sản phẩm")` | — | *(chờ tải chi tiết món, không lời)* | — |
| 13 | `click(role=("button", "1,5 kg"))` | Có | Giá niêm yết rõ theo từng ký. Bạn chọn từ nửa ký, tăng từng nửa ký và thấy ngay tạm tính. | BR-BH-22: tối thiểu `0,5 kg`, bước `0,5 kg` |
| 14 | `scroll(css="#item-info")` | — | Phần thông tin ghi rõ quy cách hút chân không, nguồn cảng Phan Thiết và cách giữ ngăn đá. | Minh bạch quy cách và bảo quản |
| 15 | `goto("/shop/")` | — | Quay lại cửa hàng, mình thử tìm nhanh món mực bằng ô tìm kiếm nhé. | Về `/shop/` thử tìm kiếm |
| 16 | `type(css="input[type='search']", text="muc")` | Có | Bạn chỉ cần gõ chữ mực không dấu, gợi ý Mực ống kèm giá hiện ra ngay tức thì. | Tìm tiếng Việt không dấu, tối đa 5 gợi ý |

---

## S2 — Đặt hàng và thanh toán (`scripts/guide_video/sessions/s2_checkout.py`)

| Bước | Thao tác & bộ chọn | Zoom | Lời thoại (`say`, ≤ 20 từ/câu) | Giải thích nghiệp vụ |
|---:|---|:---:|---|---|
| 1 | `goto("/shop/")` | — | Chào bạn, mình cùng đặt thử một đơn hải sản và thanh toán trên Shop Cá Về nhé. | Mở danh mục `/shop/` |
| 2 | `click(role=("button", "Thêm 0,5 kg Cá thu vào giỏ"))` | Có | Mỗi món lẻ bán từ nửa ký để vừa bữa ăn. Mình thêm nửa ký cá thu vào giỏ. | BR-BH-22: mức tối thiểu `0,5 kg` |
| 3 | `click(role=("button", "Thêm 0,5 kg Cá thu"))` | Có | Muốn mua tròn một ký, bạn bấm dấu cộng để tăng thêm từng bước nửa ký. | BR-BH-22: bước tăng `0,5 kg` |
| 4 | `click(role=("button", "Thêm 0,5 kg Ghẹ xanh vào giỏ"))` | Có | Mình chọn thêm nửa ký ghẹ xanh nữa cho đủ món bữa tối. | Thêm món thứ 2 vào giỏ |
| 5 | `click(css="a[href='/shop/cart/']:has-text('Xem giỏ')")` | Có | Thanh dưới cùng hiện sẵn số món và tạm tính. Mình bấm Xem giỏ để kiểm tra lại. | Thanh `CartBar` dính đáy điện thoại |
| 6 | `highlight(text="Mua tối thiểu 0,5 kg mỗi món.")` | Có | Lưu ý là hàng trong giỏ chưa được giữ chỗ. Đặt đơn xong kho mới giữ hàng cho bạn. | Tránh giữ kho ảo khi khách mới bỏ giỏ |
| 7 | `highlight(text="Đã gồm giao hàng. Bạn trả một lần, không trả thêm khi nhận hàng.")` | Có | Giá hiển thị đã gồm giao hàng tại Phan Thiết. Bạn trả một lần, không tốn thêm tiền mặt. | BR-BH-30: đã gồm giao hàng, trả 1 lần |
| 8 | `click(role=("button", "Nhập mã"))` | Có | Nếu có mã khuyến mãi, bạn bấm Nhập mã. Mỗi đơn dùng một mã có lợi nhất. | BR-DM-17..24: 1 mã công khai/đơn |
| 9 | `type(css="dialog[open] input[type='text']", text="CAVE10")` | Có | Mình gõ mã giảm giá công khai vào ô để hệ thống kiểm điều kiện đơn. | Kiểm mã trực tiếp trên máy chủ |
| 10 | `click(css="dialog[open] button:has-text('Áp dụng')")` | Có | Bấm Áp dụng, máy chủ tính ngay số tiền được giảm vào tổng đơn hàng. | Số tiền giảm do BE trả về |
| 11 | `click(role=("button", "Tiếp tục: nhập thông tin nhận hàng"))` | Có | Kiểm tra số lượng xong, mình bấm Tiếp tục để điền thông tin người nhận. | Sang `/shop/checkout/` |
| 12 | `type(css="#f-name", text="Lê Thị Mẫu")` | Có | Bạn nhập họ tên người nhận. Shop không bắt tạo tài khoản nên đặt rất nhanh. | Dữ liệu giả `Lê Thị Mẫu` |
| 13 | `type(css="#f-phone", text="0900000001")` | Có | Nhập đúng số điện thoại nhận hàng để nhân viên gọi giao và dùng tra cứu đơn sau này. | Dữ liệu giả `0900000001`, không đọc số |
| 14 | `click(css="#f-addr-province")` | Có | Phần địa chỉ hỗ trợ cả danh mục mới lẫn kiểu cũ trước sắp xếp để bạn dễ chọn. | BR-BH-29 / STA-02: địa chỉ 2 chế độ |
| 15 | `type(css="dialog[open] input[role='combobox']", text="Lam Dong")` | Có | Ô tìm hỗ trợ gõ không dấu, giúp bạn lọc nhanh tên tỉnh thành. | Tìm địa giới không dấu |
| 16 | `click(css="dialog[open] [role='option']:has-text('Lâm Đồng')")` | Có | Mình chọn Tỉnh Lâm Đồng trong danh sách kết quả. | Chọn cấp tỉnh |
| 17 | `click(css="#f-addr-ward")` | Có | Tiếp theo, mình mở danh sách Phường xã thuộc tỉnh vừa chọn. | Chọn cấp phường/xã |
| 18 | `type(css="dialog[open] input[role='combobox']", text="Phan Thiet")` | Có | Gõ nhanh tên phường không dấu rồi chọn Phường Phan Thiết. | Lọc phường không dấu |
| 19 | `click(css="dialog[open] [role='option']:has-text('Phường Phan Thiết')")` | Có | Chọn đúng phường giúp kho xếp tuyến giao hàng nhanh và chuẩn hơn. | Khóa mã phường hợp lệ |
| 20 | `type(css="#f-addr", text="1 Đường Thử, Phường Mẫu")` | Có | Bạn ghi rõ số nhà, tên đường hoặc hẻm để người giao dễ tìm. | Dữ liệu địa chỉ giả |
| 21 | `click(css="label[for='f-remember-recipient']")` | Có | Dùng máy cá nhân thì bạn có thể tick nhớ người nhận ngay trên trình duyệt cho lần sau. | RC-1: chỉ lưu trên máy khách, tối đa 3 người |
| 22 | `highlight(css="label[for='f-pay-qr']")` | Có | Shop nhận chuyển khoản quét mã QR để đơn tự xác nhận ngay khi tiền về đủ. | BR-TT-01: không ghi tên cổng, tự xác nhận |
| 23 | `check(css="#f-consent")` | — | Bạn đọc và chủ động tick đồng ý Chính sách quyền riêng tư trước khi gửi đơn. | BR-BH-17: ô đồng ý không bao giờ tick sẵn |
| 24 | `click(role=("button", "Đặt hàng"))` | Có | Bấm Đặt hàng, hệ thống chốt lô hạn sớm ra trước, giữ hàng ba mươi phút và mở mã QR. | BR-BH-03/05, FEFO, TTL `30 phút`, chống bấm đúp |
| 25 | `highlight(text="Quét mã QR ngân hàng")` | Có | Trang thanh toán hiện mã QR. Bạn mở ứng dụng ngân hàng quét đúng số tiền là hoàn tất. | Hiển thị rõ thẻ mã QR thanh toán |

---

## S3 — Tra cứu đơn (`scripts/guide_video/sessions/s3_lookup.py`)

| Bước | Thao tác & bộ chọn | Zoom | Lời thoại (`say`, ≤ 20 từ/câu) | Giải thích nghiệp vụ |
|---:|---|:---:|---|---|
| 1 | `goto("/")` | — | Chào bạn, mình cùng xem cách tra cứu trạng thái đơn và thanh toán tiếp trên Shop Cá Về nhé. | Mở trang chủ |
| 2 | `click(role=("link", "Đơn hàng"))` | Có | Ở thanh điều hướng dưới cùng, bạn bấm mục Đơn hàng để mở trang tra cứu. | Sang `/shop/orders/` |
| 3 | `wait_for(css="#lookup-code")` | — | *(chờ form tra đơn, không lời)* | — |
| 4 | `type(css="#lookup-code", text="QA-SO-05")` | Có | Bạn nhập mã đơn hàng đã lưu lúc đặt vào ô Mã đơn. | Đơn giả `QA-SO-05` đang soạn hàng |
| 5 | `type(css="#lookup-phone", text="0900000005")` | Có | Nhập tiếp đúng số điện thoại lúc đặt đơn để hệ thống xác minh chính chủ. | BR-BH-25: cần đủ mã đơn + SĐT |
| 6 | `click(role=("button", "Tra cứu"))` | Có | Bấm Tra cứu. Số điện thoại được gửi ẩn, không lộ lên thanh địa chỉ trình duyệt. | Bất biến 9: tra bằng `POST`, không đưa SĐT lên URL |
| 7 | `wait_for(text="QA-SO-05")` | — | *(chờ tải kết quả đơn, không lời)* | — |
| 8 | `highlight(css="#order-status-title")` | Có | Trang đơn hiện rõ tiến độ năm bước, từ lúc đặt tới khi giao tận nhà. | BR-BH-26: dòng thời gian 5 bước |
| 9 | `highlight(role=("button", "Sao chép mã đơn"))` | Có | Trang công khai ẩn toàn bộ tên, số điện thoại và địa chỉ người nhận để bảo mật. | Bất biến 9: trang đơn công khai không hiện người nhận |
| 10 | `scroll(css="#order-lines-title")` | — | Kéo xuống dưới, bạn kiểm tra lại danh sách món và số tiền đã thanh toán. | Minh bạch món và tổng tiền |
| 11 | `goto("/shop/orders/")` | — | Nếu lúc đặt bạn lỡ đóng màn mã QR, hãy mở lại trang Tra cứu đơn này. | Quay về form trống để tra đơn chờ trả |
| 12 | `wait_for(css="#lookup-code")` | — | *(chờ form tra đơn, không lời)* | — |
| 13 | `type(css="#lookup-code", text="QA-SO-01")` | Có | Mình nhập mã của đơn đang còn trong thời gian giữ hàng. | Đơn giả `QA-SO-01` trạng thái `BOOKED` |
| 14 | `type(css="#lookup-phone", text="0900000001")` | Có | Điền lại số điện thoại đặt hàng rồi bấm Tra cứu để mở tiếp đơn cũ. | SĐT giả `0900000001` |
| 15 | `click(role=("button", "Tra cứu"))` | Có | Hệ thống mở lại đúng đơn đang giữ hàng mà không tạo thêm đơn trùng. | Không tạo đơn thứ hai |
| 16 | `wait_for(text="Cần thanh toán")` | — | *(chờ tải màn thanh toán đơn giữ chỗ, không lời)* | — |
| 17 | `highlight(text="Chuyển khoản ngân hàng (quét mã QR)")` | Có | Trong ba mươi phút giữ hàng, bạn thanh toán tiếp bất cứ lúc nào. Quá hạn đơn sẽ tự huỷ. | BR-BH-03/04: giữ hàng `30 phút`, quá hạn tự huỷ nhả kho |
| 18 | `click(role=("button", "Thanh toán"))` | Có | Bấm Thanh toán để quay lại trang mã QR và hoàn tất chuyển khoản cho đơn. | Mở lại cổng thanh toán cho đơn cũ |
| 19 | `highlight(text="Quét mã QR ngân hàng")` | Có | Màn hình mã QR hiện lại ngay để bạn quét chuyển khoản và hoàn tất đơn hàng. | Hiển thị rõ thẻ mã QR thanh toán lại |

---

## S4 — Cài app Cá Về lên điện thoại (`scripts/guide_video/sessions/s4_install_app.py`)

> Theo `main 020e2f8` (`LD-6`, `LD-7`): quay khung điện thoại `390×844` kèm User-Agent iPhone Safari và `NEXT_PUBLIC_PWA_MODE=staging` (hoặc `production`) để hiện thanh gợi ý đầu trang có nút **Cài đặt** và màn `/install-app/` có đủ 2 thẻ **iPhone (Safari)** và **Android (Chrome)**.

| Bước | Thao tác & bộ chọn | Zoom | Lời thoại (`say`, ≤ 20 từ/câu) | Giải thích nghiệp vụ |
|---:|---|:---:|---|---|
| 1 | `goto("/")` | — | Chào bạn, mình cùng xem cách cài biểu tượng Cá Về lên màn hình chính điện thoại nhé. | Mở trang chủ trên điện thoại |
| 2 | `wait_for(css="[data-testid='install-prompt']")` | — | *(chờ thanh gợi ý cài app, không lời)* | — |
| 3 | `highlight(css="[data-testid='install-prompt']")` | Có | Khi mở Shop trên điện thoại, đầu trang có sẵn thanh gợi ý cài app rất gọn. | IT-1: hiện từ lần đầu, không che nội dung |
| 4 | `highlight(role=("button", "Đóng gợi ý cài app"))` | — | Nếu chưa cần cài ngay, bạn bấm dấu đóng để ẩn thanh này trong bảy ngày. | IT-1-AC2: ẩn 7 ngày trên máy, không gửi PII |
| 5 | `click(css="[data-testid='install-prompt'] button:has-text('Cài đặt')")` | Có | Muốn cài đặt, bạn bấm nút Cài đặt màu xanh để mở trang hướng dẫn chi tiết. | LD-6: nhãn nút ngắn gọn `Cài đặt` |
| 6 | `wait_for(css="[data-testid='install-app-screen']")` | — | *(chờ tải trang hướng dẫn `/install-app/`, không lời)* | — |
| 7 | `highlight(css="[data-testid='install-guide-tabs'] [role='tablist']")` | Có | Trang hướng dẫn có hai thẻ riêng cho iPhone Safari và Android Chrome, tự mở đúng máy bạn. | LD-7-AC1: 2 thẻ luôn chuyển qua lại được |
| 8 | `highlight(css="[data-testid='ios-install-guide'] > li:nth-child(1)")` | Có | Trên iPhone dùng Safari, bước một là bấm nút Chia sẻ có hình mũi tên hướng lên. | IT-2: bước 1 Safari iPhone |
| 9 | `highlight(css="[data-testid='ios-install-guide'] > li:nth-child(2)")` | Có | Bước hai, bạn kéo danh sách lên rồi chọn dòng Thêm vào màn hình chính. | IT-2: bước 2 Safari iPhone |
| 10 | `highlight(css="[data-testid='ios-install-guide'] > li:nth-child(3)")` | Có | Bước ba, bấm chữ Thêm ở góc trên phải để biểu tượng Cá Về hiện ra ngoài màn hình. | IT-2: bước 3 Safari iPhone |
| 11 | `highlight(css="[data-testid='ios-chrome-note']")` | Có | Nếu dùng Chrome trên iPhone, nút Chia sẻ nằm ngay góc trên phải của thanh địa chỉ. | Hỗ trợ cả Chrome trên iOS |
| 12 | `click(role=("tab", "Android (Chrome)"))` | Có | Nếu dùng điện thoại Android, bạn bấm sang thẻ Android Chrome để xem ba bước tương ứng. | LD-7-AC2: chuyển sang thẻ Android |
| 13 | `highlight(css="[data-testid='android-install-guide'] > li:nth-child(1)")` | Có | Bước một trên Android là bấm biểu tượng ba chấm dọc ở góc trên phải trình duyệt. | Bước 1 menu `⋮` Chrome Android |
| 14 | `highlight(css="[data-testid='android-install-guide'] > li:nth-child(2)")` | Có | Bước hai, bạn chọn mục Cài đặt ứng dụng hoặc Thêm vào màn hình chính. | Bước 2 tuỳ phiên bản trình duyệt |
| 15 | `highlight(css="[data-testid='android-install-guide'] > li:nth-child(3)")` | Có | Bước ba, bấm xác nhận Cài đặt là máy tự thêm biểu tượng Cá Về mà không tốn bộ nhớ. | Bước 3 xác nhận cài PWA |
| 16 | `highlight(css="[data-testid='android-topbar-note']")` | Có | Trên Chrome Android hỗ trợ cài nhanh, bấm Cài đặt ở đầu trang sẽ bật hộp cài ngay. | Hỗ trợ hộp cài gốc `beforeinstallprompt` |
| 17 | `click(role=("link", "Về trang chủ"))` | Có | Xem xong, mình bấm Về trang chủ để tiếp tục chọn mua hải sản như bình thường nhé. | Quay lại `/` mua hàng |

---

## S5 — Chính sách, Góc bếp, liên hệ (`scripts/guide_video/sessions/s5_policies_kitchen.py`)

| Bước | Thao tác & bộ chọn | Zoom | Lời thoại (`say`, ≤ 20 từ/câu) | Giải thích nghiệp vụ |
|---:|---|:---:|---|---|
| 1 | `goto("/")` | — | Chào bạn, mình cùng xem các chính sách mua hàng, Góc bếp và cách liên hệ Cá Về nhé. | Mở trang chủ |
| 2 | `scroll(css="footer")` | — | Cuối mọi trang đều có thông tin hộ kinh doanh, mã số thuế và địa chỉ minh bạch. | BR-ND-18: thông tin pháp lý người bán |
| 3 | `click(css="footer summary:has-text('Chính sách')")` | Có | Trên điện thoại, bạn bấm mở nhóm Chính sách để tra cứu quy định trước khi mua. | Nhóm `<details>` thu gọn trên điện thoại |
| 4 | `click(role=("link", "Chính sách đổi trả và hoàn tiền"))` | Có | Mình xem Chính sách đổi trả và hoàn tiền để biết quyền lợi khi nhận hàng. | Sang `/pages/?slug=doi-tra` |
| 5 | `wait_for(text="Chính sách đổi trả và hoàn tiền")` | — | *(chờ tải trang chính sách, không lời)* | — |
| 6 | `click(role=("link", "Xử lý tiền đã chuyển khi đơn huỷ"))` | Có | Đầu trang có mục lục. Bấm vào là cuộn ngay tới quy định hoàn tiền khi đơn huỷ. | Mục lục neo `#muc-*` tự động |
| 7 | `highlight(css="article li:has-text('không bao giờ')")` | Có | Cá Về hoàn tiền qua chuyển khoản và không bao giờ hỏi mã OTP hay mật khẩu của bạn. | Cảnh báo chống lừa đảo khi hoàn tiền |
| 8 | `click(css="nav:has(h2:has-text('Các chính sách')) a[href*='slug=giao-hang']")` | Có | Cuối bài có danh sách Các chính sách. Mình chuyển sang xem Chính sách giao hàng. | Điều hướng giữa các chính sách trên điện thoại |
| 9 | `highlight(css="article h2:has-text('3. Giá đã gồm giao hàng')")` | Có | Trang này giải thích rõ khu vực giao tại Phan Thiết và giá đã gồm giao hàng. | BR-BH-30: giao tại Phan Thiết đã gồm trong giá |
| 10 | `click(css="nav:has(h2:has-text('Các chính sách')) a[href*='slug=quyen-rieng-tu']")` | Có | Tiếp theo, mình mở Chính sách quyền riêng tư để xem cách Cá Về bảo vệ dữ liệu. | Sang `/pages/?slug=quyen-rieng-tu` |
| 11 | `click(role=("link", "Lưu trên trình duyệt của bạn"))` | Có | Mục năm nêu rõ thông tin nào chỉ lưu trên máy bạn và cách yêu cầu ẩn danh dữ liệu. | Bất biến 9 + RC-1: quyền của khách & lưu cục bộ |
| 12 | `click(css="footer summary:has-text('Về Cá Về')")` | Có | Muốn xem mẹo sơ chế và nấu hải sản cấp đông, bạn mở mục Về Cá Về ở chân trang. | Mở nhóm `Về Cá Về` ở chân trang |
| 13 | `click(css="footer details[open] a[href='/blog/']")` | Có | Bấm vào Góc bếp để xem các bài hướng dẫn rã đông và nấu ăn. | Sang `/blog/` |
| 14 | `click(css="nav[aria-label='Chuyên mục'] a:has-text('Món hấp')")` | Có | Bạn bấm chọn chuyên mục Món hấp để lọc nhanh các món nhẹ cho bữa tối. | Lọc bài theo chuyên mục `?category=` |
| 15 | `click(role=("link", "Cá thu hấp gừng hành"))` | Có | Mình mở bài Cá thu hấp gừng hành để xem nguyên liệu và các bước chế biến. | Sang `/blog/?slug=ca-thu-hap-gung-hanh` |
| 16 | `click(role=("button", "Thêm 0,5 kg Cá thu vào giỏ"))` | Có | Cuối bài có thẻ món lấy giá trực tiếp từ cửa hàng, bấm thêm ngay vào giỏ rất tiện. | BR-ND-09: thẻ món trong bài lấy giá động từ catalog |
| 17 | `goto("/pages/?slug=lien-he")` | — | Khi cần hỗ trợ đơn hàng, bạn mở trang Liên hệ để xem hotline, Zalo và địa chỉ vựa. | Trang Liên hệ không dùng form thu dữ liệu thừa |
| 18 | `highlight(css="main a[href*='zalo.me']")` | Có | Bạn gọi hotline hoặc bấm Nhắn Zalo kèm mã đơn để nhân viên Cá Về hỗ trợ ngay nhé. | Hỗ trợ nhanh qua hotline / Zalo |
