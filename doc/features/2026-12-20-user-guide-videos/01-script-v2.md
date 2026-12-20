# Kịch bản và lời thoại video hướng dẫn ERP — lô V2 (E1–E6)

```mermaid
flowchart TD
  A["Khảo sát màn vận hành thật và dữ liệu giả"] --> B["Viết sáu kịch bản từ đăng nhập tới đơn hàng"]
  B --> C["Soát độ dài câu, bảo mật giá vốn và dữ liệu khách"]
  C --> D["Quay video và khớp giọng đọc Google ở giai đoạn hai"]
  D --> E["Trích bốn khung hình mỗi video để soát trực quan"]
  E --> F{"Duy xem bộ video?"}
  F -- "cần chỉnh" --> B
  F -- "đạt" --> G["Đưa vào thư mục hướng dẫn nội bộ"]
```

## Tổng quan 6 phần của lô V2

- **Phạm vi:** 6 video hướng dẫn nội bộ hệ thống vận hành ERP (`internal=True`, khung máy tính `1440×900`, xuất `1920×1080`, xưng hô **"anh chị"**).
- **An toàn dữ liệu:** chỉ dùng dữ liệu giả của `seed_demo`, `seed_qa`, `frontend/e2e/shop_seed.py` và seed video (SĐT dải `0900000xxx`); **không đọc thành tiếng và không phóng cận cảnh vào bất kỳ con số giá vốn nào**; không nhắc các mục menu đang ẩn ngoài `ACTIVE_NAV_KEYS`.
- **Độ dài lời thoại:** 19–22 bước có lời mỗi phần, câu ngắn tự nhiên (tối đa 20 từ mỗi câu), giải thích rõ lý do nghiệp vụ.

| Mã | Tên phần | Tệp kịch bản | Người xem | Tài khoản giả | Tổng lệnh (bước có lời) | Luật nghiệp vụ nhấn mạnh |
|---|---|---|---|---|---:|---|
| E1 | Đăng nhập và Tổng quan | `e1_login_overview.py` | Mọi nhân viên | `ql1` | 24 (21) | Phân quyền 3 tầng lọc menu, FEFO trên bảng lô, che tên khách, 1 phiên đăng nhập duy nhất (`BR-PQ`) |
| E2 | Nhập lô tại cảng (Mua hàng) | `e2_receive_batches.py` | Chủ, Quản lý | `chu_vua` | 24 (19) | Chứng từ không xoá, mỗi dòng sinh 1 lô Nháp, hạn dùng chỉ chỉnh ngắn lại, nháp không lưu giá mua, không zoom giá vốn (`BR-MH-01`, `BR-MH-02`, `BR-GV`) |
| E3 | Kho & lô, kiểm kê, hàng hoàn | `e3_inventory_stocktake_returns.py` | Chủ, Nhân viên kho | `chu_vua` | 28 (22) | Xuất kho FEFO, mở bán lô Nháp, chênh dương kiểm kê bắt buộc ghi lý do, thời gian hàng hoàn ngoài kho lạnh (`BR-LO`, `BR-KK-01`, `BR-KK-04`, `BR-HV-02`) |
| E4 | Danh mục & giá | `e4_catalog_prices.py` | Chủ | `chu_vua` | 26 (21) | Tách giá bán với giá vốn, không xoá món (chỉ ẩn), giá mới mặc định từ ngày mai để không đổi đơn đã đặt, xem trước khi nhập Excel (`BR-DM`) |
| E5 | Mã giảm giá | `e5_vouchers.py` | Chủ | `chu_vua` | 24 (20) | 1 mã công khai/đơn, trần 50% và mức giảm tối đa, giữ/nhả lượt theo TTL đơn, lượt dùng không lộ dữ liệu khách, tắt mã không xoá (`BR-DM-17`…`24`) |
| E6 | Đơn & tiền | `e6_orders_payments.py` | Chủ, Quản lý, Nhân viên gọi xác nhận | `chu_vua` | 25 (19) | Giữ chỗ 15 phút tự nhả tồn, chốt lô FEFO một lần lúc đặt, hàng chờ thanh toán lệch, huỷ đơn 2 bước có lý do và không ghi số điện thoại (`BR-BH-05`, `BR-TT`, `BR-HT`, `BR-GH-19`) |

---

## E1 — Đăng nhập và Tổng quan (`e1_login_overview.py`)

- Người xem: **Mọi nhân viên** · Khung: `desktop` · Tài khoản giả: `ql1` · Nội bộ: `True`

| Bước | Lệnh & mục tiêu | Zoom | Lời thoại |
|---:|---|:---:|---|
| 1 | `say` (giữ khung) | — | Chào anh chị, hôm nay anh chị cùng làm quen màn vận hành nội bộ Cá Về. |
| 2 | `goto('/overview/')` | — | Sau khi đăng nhập, hệ thống mở ngay trang chính tương ứng với vai trò được giao. |
| 3 | `wait_for(text='Đơn chờ xử lý')` | — | *(chờ giao diện, không lời)* |
| 4 | `highlight(css='#rail-left-nav')` | Có | Menu trái tự lọc theo quyền của từng nhóm nhân sự để tránh bấm nhầm việc bộ phận khác. |
| 5 | `click(css="[data-testid='sidebar-toggle']")` | — | Khi xem bảng nhiều cột, anh chị bấm nút thu gọn menu để mở rộng vùng làm việc. |
| 6 | `click(css="[data-testid='sidebar-toggle']")` | — | Bấm lại nút này bất cứ lúc nào để hiện đầy đủ tên các mục trên menu. |
| 7 | `click(css='button.search-trigger')` | — | Ô tìm màn hình góc trên giúp nhảy nhanh tới mục cần làm hoặc tra thẳng mã chứng từ. |
| 8 | `type(css="input[name='cmd']", text='Kho')` | Có | Gõ tên màn hình để lọc ngay tại máy. Hệ thống không lưu từ khoá để bảo vệ dữ liệu. |
| 9 | `click(css='button.cmd-scrim')` | — | Bấm ra ngoài hoặc nhấn phím thoát để đóng hộp tìm nhanh. |
| 10 | `highlight(css='.kpis')` | Có | Dải số liệu đầu trang tóm tắt doanh thu hôm nay, đơn chờ xử lý và số lô cận hạn. |
| 11 | `highlight(text='Cần chú ý')` | Có | Khối Cần chú ý gom việc quá hạn và lô cận hạn để anh chị ưu tiên xử lý. |
| 12 | `highlight(text='Đơn hàng gần đây')` | Có | Bảng đơn gần đây che tên khách và đếm ngược giờ giữ chỗ để theo dõi đơn chưa thanh toán. |
| 13 | `highlight(text='Xếp theo hạn dùng sớm nhất')` | Có | Bảng tồn kho xếp lô hết hạn sớm lên đầu theo nguyên tắc FEFO để xuất đúng thứ tự. |
| 14 | `click(css='button.avatar-btn')` | — | Để xem quyền cá nhân hoặc đổi mật khẩu, anh chị bấm biểu tượng tài khoản góc phải trên. |
| 15 | `click(role=('menuitem', 'Tài khoản của tôi'))` | — | Chọn Tài khoản của tôi để kiểm tra nhóm vai trò và phạm vi dữ liệu được cấp. |
| 16 | `wait_for(text='Việc bạn được làm')` | — | *(chờ giao diện, không lời)* |
| 17 | `highlight(css="[data-testid='data-scopes']")` | Có | Khối phạm vi dữ liệu ghi rõ anh chị được xem những đơn, phiếu giao và khách hàng nào. |
| 18 | `scroll(css="[data-row='password']")` | — | Cuộn xuống phần Bảo mật và đăng nhập để quản lý phiên làm việc trên thiết bị này. |
| 19 | `click(role=('button', 'Đổi mật khẩu'))` | — | Bấm Đổi mật khẩu khi nhận tài khoản mới hoặc khi cần thay mật khẩu định kỳ. |
| 20 | `highlight(css="form[aria-label='Đổi mật khẩu']")` | Có | Mỗi tài khoản chỉ giữ một phiên. Đổi mật khẩu xong thì mọi máy khác sẽ tự đăng xuất. |
| 21 | `click(role=('button', 'Huỷ'))` | — | Bấm Huỷ nếu chưa cần lưu mật khẩu mới. |
| 22 | `click(css="[data-row='logout'] button")` | — | Cuối ca hoặc khi rời máy dùng chung, anh chị bấm Đăng xuất để khoá phiên làm việc. |
| 23 | `wait_for(text='Đăng nhập vận hành')` | — | *(chờ giao diện, không lời)* |
| 24 | `highlight(css='main.login form.card')` | Có | Tại màn đăng nhập, anh chị nhập tài khoản và mật khẩu. Quên mật khẩu thì nhờ Chủ vựa đặt lại. |

---

## E2 — Nhập lô tại cảng (Mua hàng) (`e2_receive_batches.py`)

- Người xem: **Chủ, Quản lý** · Khung: `desktop` · Tài khoản giả: `chu_vua` · Nội bộ: `True`

| Bước | Lệnh & mục tiêu | Zoom | Lời thoại |
|---:|---|:---:|---|
| 1 | `say` (giữ khung) | — | Chào anh chị, phần này hướng dẫn quản lý nhà cung cấp và nhập lô tại cảng. |
| 2 | `goto('/suppliers/')` | — | Trước khi nhập hàng, mở trang Nhà cung cấp để kiểm tra danh sách tàu cá và vựa mối. |
| 3 | `wait_for(text='Thêm nhà cung cấp')` | — | *(chờ giao diện, không lời)* |
| 4 | `highlight(css='div.fb')` | Có | Danh sách hiện số phiếu đã ghi nhận và trạng thái hợp tác để đối chiếu nhanh từng đầu mối. |
| 5 | `click(role=('button', 'Thêm nhà cung cấp'))` | — | Khi mua từ mối mới tại cảng, anh chị bấm Thêm nhà cung cấp để khai báo nhanh. |
| 6 | `type(css="input[name='name']", text='Tàu cá Bình Thuận Giả')` | Có | Điền tên và loại đối tác. Chỉ nhà cung cấp đang hợp tác mới hiện lúc lập phiếu nhập. |
| 7 | `click(role=('button', 'Huỷ'))` | — | Bấm Huỷ để giữ danh sách mẫu. Đối tác ngừng hợp tác cũng không xoá nhằm giữ chứng từ cũ. |
| 8 | `click(css="#rail-left-nav a[href='/purchasing/']")` | — | Chuyển sang mục Mua hàng trên menu trái để theo dõi phiếu nhập, hoá đơn và chi phí mua. |
| 9 | `wait_for(text='Nhập lô tại cảng')` | — | *(chờ giao diện, không lời)* |
| 10 | `highlight(role=('tablist', 'Các phần của Mua hàng'))` | Có | Ba thẻ quản lý trọn vòng mua hàng. Chi phí đá và vận chuyển sẽ chia vào giá vốn lô. |
| 11 | `click(css="[data-testid='new-receipt']")` | — | Ngay khi cân hàng ở cảng, bấm Nhập lô tại cảng để tạo phiếu nhận hàng mới. |
| 12 | `wait_for(text='Ghi nhận phiếu nhập')` | — | *(chờ giao diện, không lời)* |
| 13 | `highlight(css="select[name='supplier']")` | Có | Chọn nhà cung cấp và ngày nhập hàng. Hệ thống mặc định lấy ngày hôm nay theo giờ Việt Nam. |
| 14 | `select(css="select[name='item-0']", value='CA-THU')` | Có | Chọn mặt hàng Cá thu. Mỗi dòng khi ghi nhận sẽ sinh một lô riêng theo hạn dùng. |
| 15 | `type(css="input[name='qty-0']", text='25')` | Có | Nhập khối lượng thực tế vừa cân theo đơn vị ký, phải lớn hơn không. |
| 16 | `type(css="input[name='rate-0']", text='120000')` | — | Ô giá mua dùng tính giá vốn nội bộ của lô. Con số này bảo mật, chỉ Chủ vựa thấy. |
| 17 | `type(css="input[name='shelf-0']", text='10')` | Có | Hạn dùng chỉ được giữ mặc định hoặc chỉnh ngắn lại khi cần bán gấp, không kéo dài thêm. |
| 18 | `click(role=('button', 'Lưu nháp'))` | Có | Bấm Lưu nháp nếu còn chờ cân tiếp. Máy chỉ giữ số ký, không lưu giá mua trên trình duyệt. |
| 19 | `click(role=('button', 'Ghi nhận phiếu nhập'))` | — | Kiểm xong thì bấm Ghi nhận phiếu nhập để kho sinh lô mới ở trạng thái Nháp. |
| 20 | `wait_for(test_id='receive-success')` | — | *(chờ giao diện, không lời)* |
| 21 | `highlight(test_id='receive-success')` | Có | Phiếu đã cấp mã thành công kèm mã lô Nháp. Lô chưa bán trên Shop cho tới khi mở bán. |
| 22 | `click(role=('link', 'Xem phiếu'))` | — | Bấm Xem phiếu để mở trang chi tiết chứng từ vừa lập. |
| 23 | `wait_for(css="section[aria-label='Vòng đời của phiếu nhập']")` | — | *(chờ giao diện, không lời)* |
| 24 | `highlight(css="section[aria-label='Vòng đời của phiếu nhập']")` | Có | Tại trang chi tiết phiếu, Chủ vựa có thể gắn tiếp hoá đơn mua và chi phí phụ phát sinh. |

---

## E3 — Kho & lô, kiểm kê, hàng hoàn (`e3_inventory_stocktake_returns.py`)

- Người xem: **Chủ, Nhân viên kho** · Khung: `desktop` · Tài khoản giả: `chu_vua` · Nội bộ: `True`

| Bước | Lệnh & mục tiêu | Zoom | Lời thoại |
|---:|---|:---:|---|
| 1 | `say` (giữ khung) | — | Chào anh chị, phần này hướng dẫn quản lý lô theo hạn dùng, kiểm kê kho và duyệt hàng hoàn. |
| 2 | `goto('/inventory/')` | — | Mở màn Kho và lô để theo dõi tồn kho tách riêng theo từng lô nhập. |
| 3 | `wait_for(text='Tồn theo lô')` | — | *(chờ giao diện, không lời)* |
| 4 | `highlight(role=('tablist', 'Các phần của Kho & lô'))` | Có | Mỗi lô hiện rõ tồn khả dụng, số ký đang giữ chỗ cho đơn chưa trả và ngày hết hạn. |
| 5 | `type(label='Tìm trong các lô đã tải', text='Cá thu')` | Có | Khi một món có nhiều lô đang bán, hệ thống tự xuất theo FEFO: lô hết hạn sớm ra trước. |
| 6 | `click(role=('button', 'Xoá tìm kiếm'))` | — | Xoá bộ lọc tìm kiếm để quay lại toàn bộ danh sách lô trong kho. |
| 7 | `click(role=('link', 'QA-LO-04'))` | — | Mở lô QA-LO-04 vừa nhập còn ở trạng thái Nháp để kiểm chất lượng trước khi đưa lên Shop. |
| 8 | `wait_for(css="section[aria-label='Vòng đời của lô']")` | — | *(chờ giao diện, không lời)* |
| 9 | `click(role=('button', 'Mở bán lô'))` | — | Bấm Mở bán lô để kiểm lại số ký và hạn dùng trước khi công bố lên cửa hàng. |
| 10 | `highlight(css="[role='dialog']")` | Có | Xác nhận Mở bán lô. Lưu ý lô bán hết và đã kiểm kê mới chốt được. |
| 11 | `click(css="[role='dialog'] button.btn.primary")` | — | Lô đã chuyển sang Đang bán để khách trên Shop đặt mua. |
| 12 | `goto('/stocktake/')` | — | Tiếp theo, mở màn Kiểm kê để đối chiếu số ký thực tế trong kho lạnh với sổ hệ thống. |
| 13 | `wait_for(text='Phiếu kiểm kê')` | — | *(chờ giao diện, không lời)* |
| 14 | `click(role=('link', 'Lập phiếu kiểm kê'))` | — | Bấm Lập phiếu kiểm kê khi bắt đầu đợt đếm kho định kỳ hoặc trước khi chốt lô. |
| 15 | `select(css="select[name='warehouse']", option_label='Kho chính')` | Có | Chọn Kho chính để nạp các lô còn tồn. Lô nào đếm dư hơn sổ thì bắt buộc ghi lý do. |
| 16 | `goto('/stocktake/')` | — | Quay về danh sách kiểm kê để duyệt một phiếu đã gửi lên cấp quản lý. |
| 17 | `click(role=('link', 'KK-2'))` | — | Mở phiếu KK-2 đang Chờ duyệt. Hệ thống đã chụp số tồn lúc đếm để tính sẵn mức hao hụt. |
| 18 | `wait_for(text='Số đếm từng lô')` | — | *(chờ giao diện, không lời)* |
| 19 | `click(role=('button', 'Duyệt và điều chỉnh tồn'))` | — | Bấm Duyệt và điều chỉnh tồn để xem tóm tắt chênh lệch trước khi ghi sổ. |
| 20 | `highlight(css="[role='dialog']")` | Có | Khi duyệt phiếu, sổ kho cộng hoặc trừ đúng phần chênh lệch đã ghi và không sửa lại được. |
| 21 | `click(role=('button', 'Duyệt phiếu'))` | — | Xác nhận Duyệt phiếu để hoàn tất cập nhật tồn kho. |
| 22 | `goto('/returns/')` | — | Cuối cùng, mở màn Hàng hoàn để kiểm tra các gói hàng người giao mang về kho. |
| 23 | `wait_for(text='Phiếu hàng hoàn')` | — | *(chờ giao diện, không lời)* |
| 24 | `click(role=('link', 'RT-1'))` | — | Mở phiếu hàng hoàn RT-1 đang chờ duyệt để xem lô gốc và thời gian hàng rời kho lạnh. |
| 25 | `wait_for(text='Thông tin hàng hoàn')` | — | *(chờ giao diện, không lời)* |
| 26 | `click(role=('button', 'Tái nhập vào lô'))` | — | Tuỳ chất lượng cá và thời gian rời kho lạnh, người duyệt chọn tái nhập lô hoặc huỷ ghi lỗ. |
| 27 | `highlight(css="[role='dialog']")` | Có | Xác nhận quyết định để biến động tái nhập hay huỷ hàng tự ghi vào lịch sử của lô. |
| 28 | `click(role=('button', 'Duyệt'))` | — | Phiếu hàng hoàn đã được duyệt và cập nhật tồn lô gốc. |

---

## E4 — Danh mục & giá (`e4_catalog_prices.py`)

- Người xem: **Chủ** · Khung: `desktop` · Tài khoản giả: `chu_vua` · Nội bộ: `True`

| Bước | Lệnh & mục tiêu | Zoom | Lời thoại |
|---:|---|:---:|---|
| 1 | `say` (giữ khung) | — | Chào anh chị, phần này hướng dẫn quản lý món bán, ảnh, nhóm hàng, giá bán, ưu đãi và Excel. |
| 2 | `goto('/catalog/')` | — | Mở màn Danh mục và giá. Toàn bộ mức giá tại đây là giá bán niêm yết trên Shop. |
| 3 | `wait_for(text='Thêm mặt hàng')` | — | *(chờ giao diện, không lời)* |
| 4 | `highlight(css='div.fb')` | Có | Thanh lọc giúp tra nhanh mặt hàng theo nhóm, trạng thái kinh doanh, tình trạng ảnh hoặc loại combo. |
| 5 | `click(role=('link', 'Cá thu'))` | — | Mở chi tiết món Cá thu để cập nhật hình ảnh, thông tin mô tả và giá bán lẻ. |
| 6 | `wait_for(text='Chữ hiển thị trên Shop')` | — | *(chờ giao diện, không lời)* |
| 7 | `highlight(text='Chữ hiển thị trên Shop')` | Có | Các ô mô tả, quy cách và bảo quản khi lưu sẽ cập nhật ngay trên Shop. |
| 8 | `click(role=('button', 'Tải ảnh'))` | — | Bấm Tải ảnh để đưa hình chụp thực tế lên trang món. |
| 9 | `highlight(css="[role='dialog']")` | Có | Tránh chụp dính hoá đơn hay tên đầu mối. Nếu dùng ảnh minh hoạ thì bật công tắc để Shop ghi rõ. |
| 10 | `click(role=('button', 'Huỷ'))` | — | Đóng hộp tải ảnh. Hệ thống không xoá món mà chỉ ẩn khỏi Shop để giữ đơn cũ. |
| 11 | `click(role=('button', 'Đặt giá mới'))` | — | Bấm Đặt giá mới khi cần thay đổi giá bán lẻ theo biến động nguồn cá tại cảng. |
| 12 | `type(css="input[name='rate']", text='175000')` | Có | Giá mới mặc định áp dụng từ ngày mai để các đơn khách đã đặt vẫn giữ nguyên giá cũ. |
| 13 | `click(role=('button', 'Lưu giá mới'))` | — | Bấm Lưu giá mới để ghi thêm dòng lịch sử giá bán cho mặt hàng. |
| 14 | `goto('/catalog/')` | — | Trở về màn Danh mục và giá để chuyển giữa bốn thẻ quản lý. |
| 15 | `click(role=('tab', 'Nhóm hàng'))` | Có | Thẻ Nhóm hàng quản lý danh mục hiển thị và đường dẫn thân thiện trên giao diện Shop. |
| 16 | `click(role=('tab', 'Bảng giá'))` | Có | Thẻ Bảng giá lưu trọn lịch sử giá bán theo ngày hiệu lực, không ghi đè mức giá cũ. |
| 17 | `click(role=('tab', 'Ưu đãi'))` | Có | Thẻ Ưu đãi giúp tạo giảm giá tự động khi khách mua đủ số ký hoặc đủ tổng đơn. |
| 18 | `click(role=('link', 'Tạo ưu đãi'))` | — | Bấm Tạo ưu đãi để mở biểu mẫu thiết lập chương trình khuyến mãi tự động. |
| 19 | `wait_for(text='Tạo ưu đãi giảm giá')` | — | *(chờ giao diện, không lời)* |
| 20 | `highlight(css="input[name='name']")` | Có | Chọn giảm theo mặt hàng hoặc tổng đơn. Ưu đãi chỉ áp dụng cho đơn khách đặt mới. |
| 21 | `goto('/catalog/')` | — | Quay lại thẻ Mặt hàng khi cần rà soát và cập nhật hàng loạt bằng bảng tính Excel. |
| 22 | `wait_for(text='Tải file Excel')` | — | *(chờ giao diện, không lời)* |
| 23 | `highlight(css="[data-testid='item-export']")` | Có | Bấm Tải file Excel để xuất đúng danh sách món đang lọc ra máy tính và chỉnh giá nhanh. |
| 24 | `click(css="[data-testid='item-import-link']")` | — | Sau khi sửa xong trên bảng tính, bấm Nhập từ Excel để tải tệp lên kiểm tra. |
| 25 | `wait_for(text='Cách hệ thống đọc file')` | — | *(chờ giao diện, không lời)* |
| 26 | `highlight(css="[data-testid='import-guide']")` | Có | Hệ thống cho xem trước từng dòng đổi giá, cảnh báo chênh lệch lớn và giữ nguyên tồn kho. |

---

## E5 — Mã giảm giá (`e5_vouchers.py`)

- Người xem: **Chủ** · Khung: `desktop` · Tài khoản giả: `chu_vua` · Nội bộ: `True`
- Trước khi mở màn, kịch bản tạo sẵn 1 đơn giả thanh toán xong áp mã `CAVE10` (`create_demo_order`) để bảng `Lượt dùng` có dữ liệu thật từ seed.

| Bước | Lệnh & mục tiêu | Zoom | Lời thoại |
|---:|---|:---:|---|
| 1 | `say` (giữ khung) | — | Chào anh chị, phần này hướng dẫn tạo mã giảm giá, kiểm tra lượt dùng và tắt mã. |
| 2 | `goto('/vouchers/')` | — | Mở màn Mã giảm giá. Mục này chỉ Chủ vựa hoặc nhân sự được Chủ uỷ quyền mới mở được. |
| 3 | `wait_for(text='Tạo mã')` | — | *(chờ giao diện, không lời)* |
| 4 | `click(role=('link', 'Tạo mã'))` | — | Bấm Tạo mã để mở biểu mẫu thiết lập mã khuyến mãi công khai cho khách nhập ở giỏ hàng. |
| 5 | `wait_for(text='Tạo mã giảm giá')` | — | *(chờ giao diện, không lời)* |
| 6 | `type(css="input[name='code']", text='bien15')` | Có | Nhập mã khách dùng. Hệ thống tự đổi chữ in hoa và mỗi đơn chỉ áp được một mã duy nhất. |
| 7 | `type(css="input[name='name']", text='Ưu đãi mở biển Cá Về')` | Có | Đặt tên chương trình nội bộ để dễ nhận biết mục đích của từng đợt khuyến mãi. |
| 8 | `type(css="input[name='value']", text='15')` | Có | Nhập tỷ lệ giảm phần trăm. Hệ thống chặn trần tối đa năm mươi phần trăm để tránh đặt nhầm. |
| 9 | `type(css="input[name='max_discount']", text='40000')` | Có | Với mã giảm phần trăm, bắt buộc điền mức giảm tối đa để khoá chi phí trên mỗi đơn hàng. |
| 10 | `type(css="input[name='min_order_amount']", text='150000')` | Có | Đặt giá trị đơn tối thiểu được áp mã. Tổng tiền đơn sau giảm vẫn phải lớn hơn không đồng. |
| 11 | `type(css="input[name='total_uses']", text='20')` | Có | Giới hạn tổng số lượt dùng. Hệ thống giữ lượt khi tạo đơn và tự nhả nếu đơn hết giờ giữ chỗ. |
| 12 | `fill` + `highlight(css="input[name='starts_at']")` | Có | Chọn thời điểm bắt đầu có hiệu lực theo múi giờ Việt Nam. |
| 13 | `fill` + `highlight(css="input[name='ends_at']")` | Có | Chọn thời điểm kết thúc để mã tự động hết hạn khi qua đợt ưu đãi. |
| 14 | `type(css="textarea[name='customer_terms']", text='Giảm 15%, tối đa 40.000đ cho đơn từ 150.000đ')` | Có | Viết ngắn điều kiện hiển thị cho khách. Hệ thống chặn ghi số điện thoại vào ô công khai này. |
| 15 | `click(role=('button', 'Tạo mã'))` | — | Bấm Tạo mã để lưu. Lưu ý mã đã chạy chỉ sửa được theo hướng có lợi hơn cho khách. |
| 16 | `wait_for(text='BIEN15')` | — | *(chờ giao diện, không lời)* |
| 17 | `highlight(text='BIEN15')` | Có | Mã BIEN15 đã hiện trong danh sách với trạng thái Đang chạy cùng bộ đếm số lượt dùng. |
| 18 | `click(role=('button', 'Lượt dùng mã CAVE10'))` | — | Bấm nút Lượt dùng trên mã CAVE10 để đối chiếu các đơn đã giữ hoặc đã sử dụng ưu đãi. |
| 19 | `highlight(css="[role='dialog']")` | Có | Hộp lượt dùng chỉ hiện mã đơn, mức giảm và giờ dùng, không lộ thông tin cá nhân khách. |
| 20 | `click(css="[role='dialog'] button.btn")` | — | Đóng bảng lượt dùng để xem thao tác tạm dừng mã. |
| 21 | `click(role=('button', 'Tắt mã BIEN15'))` | — | Hệ thống không xoá mã để giữ chứng từ kế toán. Muốn dừng sớm, anh chị bấm Tắt trên dòng mã. |
| 22 | `click(role=('radio', 'Hết ngân sách'))` | Có | Chọn lý do tắt mã. Khách mới không nhập được nữa, nhưng đơn đang giữ lượt vẫn hưởng mức giảm cũ. |
| 23 | `click(css="[role='dialog'] button.btn.primary")` | — | Xác nhận Tắt mã. Trạng thái chuyển sang Đã tắt và Chủ vựa vẫn bật lại được nếu còn hạn. |
| 24 | `wait_for(text='Đã tắt')` | — | *(chờ giao diện, không lời)* |

---

## E6 — Đơn & tiền (`e6_orders_payments.py`)

- Người xem: **Chủ, Quản lý, Nhân viên gọi xác nhận** · Khung: `desktop` · Tài khoản giả: `chu_vua` · Nội bộ: `True`

| Bước | Lệnh & mục tiêu | Zoom | Lời thoại |
|---:|---|:---:|---|
| 1 | `say` (giữ khung) | — | Chào anh chị, phần này hướng dẫn tra cứu đơn, xử lý tiền lệch và huỷ đơn có lý do. |
| 2 | `goto('/orders/')` | — | Mở màn Đơn và tiền để theo dõi toàn bộ đơn đặt từ Shop cùng trạng thái giao nhận. |
| 3 | `wait_for(text='Đơn hàng')` | — | *(chờ giao diện, không lời)* |
| 4 | `highlight(css='div.fb')` | Có | Thanh lọc giúp tìm mã đơn, lọc trạng thái và ngày đặt. Hệ thống không đưa dữ liệu khách lên đường dẫn. |
| 5 | `type(label='Tìm đơn hàng', text='QA-SO-01')` | Có | Gõ mã QA-SO-01 để kiểm tra một đơn khách mới đặt đang chờ chuyển khoản. |
| 6 | `click(role=('link', 'QA-SO-01'))` | — | Bấm vào mã đơn để mở trang chi tiết, xem dòng thời gian và lô hàng đang giữ chỗ. |
| 7 | `wait_for(text='Hàng & phân bổ lô')` | — | *(chờ giao diện, không lời)* |
| 8 | `highlight(css="section[aria-label='Tóm tắt đơn']")` | Có | Đơn mới được giữ chỗ mười lăm phút. Quá giờ chưa nhận tiền, hệ thống tự huỷ và nhả hàng về kho. |
| 9 | `highlight(css="section[aria-label='Hàng & phân bổ lô']")` | — | Lô xuất theo FEFO được chốt ngay lúc tạo đơn, không chọn lại khi trả tiền để chuẩn giá vốn. |
| 10 | `goto('/orders/payments/')` | — | Chuyển sang thẻ Hàng chờ thanh toán để rà các giao dịch ngân hàng về lệch với đơn. |
| 11 | `wait_for(text='Khoản tiền lệch')` | — | *(chờ giao diện, không lời)* |
| 12 | `highlight(css='div.fb')` | Có | Bảng gom các khoản chuyển thiếu, chuyển thừa, sai mã đơn hoặc tiền về sau khi đơn tự huỷ. |
| 13 | `click(role=('link', 'QA-TXN-90-UNMATCHED'))` | — | Mở một giao dịch không khớp đơn để đối chiếu sao kê và xử lý thủ công. |
| 14 | `wait_for(text='Gắn vào đơn')` | — | *(chờ giao diện, không lời)* |
| 15 | `highlight(role=('button', 'Gắn vào đơn'))` | Có | Chủ vựa có thể gắn khoản tiền vào đơn giữ chỗ hoặc mở menu phụ để lập phiếu hoàn. |
| 16 | `goto('/orders/')` | — | Quay về danh sách Đơn hàng để xem quy trình huỷ một đơn đã thanh toán. |
| 17 | `type(label='Tìm đơn hàng', text='QA-SO-04')` | Có | Tìm đơn QA-SO-04 đã nhận đủ tiền nhưng chưa bàn giao cho người đi giao. |
| 18 | `click(role=('link', 'QA-SO-04'))` | — | Mở chi tiết đơn. Lưu ý đơn đang trên đường giao phải báo giao thất bại trước rồi mới huỷ được. |
| 19 | `wait_for(text='Huỷ đơn')` | — | *(chờ giao diện, không lời)* |
| 20 | `click(role=('button', 'Huỷ đơn'))` | — | Hệ thống không xoá chứng từ. Bấm Huỷ đơn sẽ mở quy trình hai bước bắt buộc chọn lý do rõ ràng. |
| 21 | `select(css="select[name='reason_code']", value='CUSTOMER_CHANGED_MIND')` | Có | Chọn lý do Khách đổi ý từ danh sách quy chuẩn. |
| 22 | `type(css="textarea[name='note']", text='Khách hẹn dời lịch nhận sang cuối tuần')` | Có | Ghi ngắn nguyên nhân để lưu vào lịch sử đơn. Tuyệt đối không gõ số điện thoại hay tài khoản. |
| 23 | `click(css="[role='dialog'] button.btn.primary")` | — | Bấm Tiếp tục sang bước xác nhận hậu quả trước khi huỷ. |
| 24 | `click(css="[role='dialog'] button.btn.danger")` | — | Xác nhận Huỷ đơn. Hàng tự về đúng lô gốc và màn hình nhắc lập phiếu hoàn tiền ngay. |
| 25 | `wait_for(text='Lập phiếu hoàn tiền')` | — | *(chờ giao diện, không lời)* |
