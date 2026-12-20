# Kịch bản và lời thoại video hướng dẫn ERP — lô V2 (E1–E6)

```mermaid
flowchart TD
  A["Khảo sát màn vận hành thật và dữ liệu giả"] --> B["Viết sáu kịch bản từ đăng nhập tới đơn hàng"]
  B --> C["Soát độ dài câu, bảo mật giá vốn và dữ liệu khách"]
  C --> D["Quay video và khớp giọng đọc ở giai đoạn hai"]
  D --> E["Điều phối soát lại từng video nội bộ"]
  E --> F{"Duy xem bộ video?"}
  F -- "cần chỉnh" --> B
  F -- "đạt" --> G["Đưa vào thư mục hướng dẫn nội bộ"]
```

## Tổng quan 6 phần của lô V2

- **Phạm vi:** 6 video hướng dẫn nội bộ hệ thống vận hành ERP (`internal=True`, khung máy tính `1440×900`, xuất `1920×1080`, xưng hô **"anh chị"**).
- **An toàn dữ liệu:** chỉ dùng dữ liệu giả của `seed_demo`, `seed_qa` và `frontend/e2e/shop_seed.py`; **không đọc thành tiếng bất kỳ con số giá vốn nào**; không lộ tên, số điện thoại hay địa chỉ thật.
- **Độ dài lời thoại:** 19–24 bước mỗi phần, câu ngắn tự nhiên (tối đa 20 từ mỗi câu), giải thích rõ lý do nghiệp vụ.

| Mã | Tên phần | Tệp kịch bản | Người xem | Tài khoản giả | Số bước (có lời) | Luật nghiệp vụ nhấn mạnh |
|---|---|---|---|---|---:|---|
| E1 | Đăng nhập và Tổng quan | `e1_login_overview.py` | Mọi nhân viên | `qa_manager` | 24 (21) | Phân quyền 3 tầng lọc menu, FEFO trên bảng lô, che tên khách, 1 phiên đăng nhập duy nhất (`BR-PQ`) |
| E2 | Nhập lô tại cảng (Mua hàng) | `e2_receive_batches.py` | Chủ, Quản lý | `qa_owner` | 24 (21) | Chứng từ không xoá, mỗi dòng sinh 1 lô Nháp, hạn dùng chỉ chỉnh ngắn lại, nháp không lưu giá mua (`BR-MH-01`, `BR-MH-02`, `BR-GV`) |
| E3 | Kho & lô, kiểm kê, hàng hoàn | `e3_inventory_stocktake_returns.py` | Chủ, Nhân viên kho | `qa_owner` | 22 (19) | Xuất kho FEFO, mở bán lô Nháp, chênh dương kiểm kê bắt buộc ghi lý do, thời gian hàng hoàn ngoài kho lạnh (`BR-LO`, `BR-KK-01`, `BR-KK-04`, `BR-HV-02`) |
| E4 | Danh mục & giá | `e4_catalog_prices.py` | Chủ | `qa_owner` | 24 (19) | Tách giá bán với giá vốn, không xoá món (chỉ ẩn), giá mới mặc định từ ngày mai để không đổi đơn cũ hay số kỳ trước, xem trước khi nhập Excel (`BR-DM`, `BR-BC`) |
| E5 | Mã giảm giá | `e5_vouchers.py` | Chủ | `qa_owner` | 24 (20) | 1 mã công khai/đơn, trần 50% và mức giảm tối đa, giữ/nhả lượt theo TTL đơn, lượt dùng không lộ dữ liệu khách, tắt mã không xoá (`BR-DM-17`…`24`) |
| E6 | Đơn & tiền | `e6_orders_payments.py` | Chủ, Quản lý, Nhân viên gọi xác nhận | `qa_owner` | 24 (17) | Giữ chỗ 15 phút tự nhả tồn, chốt lô FEFO một lần lúc đặt, hàng chờ thanh toán lệch, huỷ đơn 2 bước có lý do và không ghi số điện thoại (`BR-BH-05`, `BR-TT`, `BR-HT`, `BR-GH-19`) |

---

## E1 — Đăng nhập và Tổng quan (`e1_login_overview.py`)

- Người xem: **Mọi nhân viên** · Khung: `desktop` · Tài khoản giả: `qa_manager` · Nội bộ: `True`

| Bước | Lệnh & mục tiêu | Zoom | Lời thoại |
|---:|---|:---:|---|
| 1 | `say` (giữ khung) | — | Chào anh chị, hôm nay anh chị cùng làm quen màn vận hành nội bộ Cá Về. |
| 2 | `goto('/overview/')` | — | Sau khi đăng nhập, hệ thống mở ngay trang chính tương ứng với vai trò được giao. |
| 3 | `wait_for(text='Đơn chờ xử lý')` | — | *(chờ giao diện, không lời)* |
| 4 | `highlight(css='#rail-left-nav')` | Có | Menu trái tự lọc theo quyền của từng nhóm nhân sự để tránh bấm nhầm việc bộ phận khác. |
| 5 | `click(css="[data-testid='sidebar-toggle']")` | Có | Khi xem bảng nhiều cột, anh chị bấm nút thu gọn menu để mở rộng vùng làm việc. |
| 6 | `click(css="[data-testid='sidebar-toggle']")` | Có | Bấm lại nút này bất cứ lúc nào để hiện đầy đủ tên các mục trên menu. |
| 7 | `click(css='button.search-trigger')` | Có | Ô tìm màn hình góc trên giúp nhảy nhanh tới mục cần làm hoặc tra thẳng mã chứng từ. |
| 8 | `type(css="input[name='cmd']", text='Kho')` | Có | Gõ tên màn hình để lọc ngay tại máy. Hệ thống không lưu từ khoá để bảo vệ dữ liệu. |
| 9 | `click(css='button.cmd-scrim')` | — | Bấm ra ngoài hoặc nhấn phím thoát để đóng hộp tìm nhanh. |
| 10 | `highlight(css='.kpis')` | Có | Dải số liệu đầu trang tóm tắt doanh thu hôm nay, đơn chờ xử lý và số lô cận hạn. |
| 11 | `highlight(text='Cần chú ý')` | Có | Khối Cần chú ý gom việc quá hạn và lô cận hạn để anh chị ưu tiên xử lý. |
| 12 | `highlight(text='Đơn hàng gần đây')` | Có | Bảng đơn gần đây che tên khách và đếm ngược giờ giữ chỗ để theo dõi đơn chưa thanh toán. |
| 13 | `highlight(text='Xếp theo hạn dùng sớm nhất')` | Có | Bảng tồn kho xếp lô hết hạn sớm lên đầu theo nguyên tắc FEFO để xuất đúng thứ tự. |
| 14 | `click(css='button.avatar-btn')` | Có | Để xem quyền cá nhân hoặc đổi mật khẩu, anh chị bấm biểu tượng tài khoản góc phải trên. |
| 15 | `click(role=('menuitem', 'Tài khoản của tôi'))` | Có | Chọn Tài khoản của tôi để kiểm tra nhóm vai trò và phạm vi dữ liệu được cấp. |
| 16 | `wait_for(text='Việc bạn được làm')` | — | *(chờ giao diện, không lời)* |
| 17 | `highlight(css="[data-testid='data-scopes']")` | Có | Khối phạm vi dữ liệu ghi rõ anh chị được xem những đơn, phiếu giao và khách hàng nào. |
| 18 | `scroll(css="[data-row='password']")` | — | Cuộn xuống phần Bảo mật và đăng nhập để quản lý phiên làm việc trên thiết bị này. |
| 19 | `click(role=('button', 'Đổi mật khẩu'))` | Có | Bấm Đổi mật khẩu khi nhận tài khoản mới hoặc khi cần thay mật khẩu định kỳ. |
| 20 | `highlight(css="form[aria-label='Đổi mật khẩu']")` | Có | Mỗi tài khoản chỉ giữ một phiên. Đổi mật khẩu xong thì mọi máy khác sẽ tự đăng xuất. |
| 21 | `click(role=('button', 'Huỷ'))` | — | Bấm Huỷ nếu chưa cần lưu mật khẩu mới. |
| 22 | `click(css="[data-row='logout'] button")` | Có | Cuối ca hoặc khi rời máy dùng chung, anh chị bấm Đăng xuất để khoá phiên làm việc. |
| 23 | `wait_for(text='Đăng nhập vận hành')` | — | *(chờ giao diện, không lời)* |
| 24 | `highlight(css='main.login form.card')` | Có | Tại màn đăng nhập, anh chị nhập tài khoản và mật khẩu. Quên mật khẩu thì nhờ Chủ vựa đặt lại. |

---

## E2 — Nhập lô tại cảng (Mua hàng) (`e2_receive_batches.py`)

- Người xem: **Chủ, Quản lý** · Khung: `desktop` · Tài khoản giả: `qa_owner` · Nội bộ: `True`

| Bước | Lệnh & mục tiêu | Zoom | Lời thoại |
|---:|---|:---:|---|
| 1 | `say` (giữ khung) | — | Chào anh chị, phần này hướng dẫn quản lý nhà cung cấp và nhập lô tại cảng. |
| 2 | `goto('/suppliers/')` | — | Trước khi nhập hàng, mở trang Nhà cung cấp để kiểm tra danh sách tàu cá và vựa mối. |
| 3 | `wait_for(text='Thêm nhà cung cấp')` | — | *(chờ giao diện, không lời)* |
| 4 | `highlight(css='.lt-card')` | Có | Bảng hiện số phiếu đã ghi nhận và trạng thái hợp tác. Cột tổng tiền mua chỉ Chủ vựa thấy. |
| 5 | `click(role=('button', 'Thêm nhà cung cấp'))` | Có | Khi mua từ mối mới tại cảng, anh chị bấm Thêm nhà cung cấp để khai báo nhanh. |
| 6 | `type(css="input[name='name']", text='Tàu cá Bình Thuận Giả')` | Có | Điền tên và loại đối tác. Chỉ nhà cung cấp đang hợp tác mới hiện lúc lập phiếu nhập. |
| 7 | `click(role=('button', 'Huỷ'))` | — | Bấm Huỷ để giữ danh sách mẫu. Đối tác ngừng hợp tác cũng không xoá nhằm giữ chứng từ cũ. |
| 8 | `click(css="#rail-left-nav a[href='/purchasing/']")` | Có | Chuyển sang mục Mua hàng trên menu trái để theo dõi phiếu nhập, hoá đơn và chi phí mua. |
| 9 | `wait_for(text='Nhập lô tại cảng')` | — | *(chờ giao diện, không lời)* |
| 10 | `highlight(role=('tablist', 'Các phần của Mua hàng'))` | Có | Ba thẻ quản lý trọn vòng mua hàng. Chi phí đá và vận chuyển sẽ chia vào giá vốn lô. |
| 11 | `click(css="[data-testid='new-receipt']")` | Có | Ngay khi cân hàng ở cảng, bấm Nhập lô tại cảng để tạo phiếu nhận hàng mới. |
| 12 | `wait_for(text='Ghi nhận phiếu nhập')` | — | *(chờ giao diện, không lời)* |
| 13 | `highlight(css="select[name='supplier']")` | Có | Chọn nhà cung cấp và ngày nhập hàng. Hệ thống mặc định lấy ngày hôm nay theo giờ Việt Nam. |
| 14 | `highlight(css="select[name='item-0']")` | Có | Chọn mặt hàng cho từng dòng. Mỗi dòng khi ghi nhận sẽ sinh một lô riêng theo hạn dùng. |
| 15 | `type(css="input[name='qty-0']", text='25')` | Có | Nhập khối lượng thực tế vừa cân theo đơn vị ký, phải lớn hơn không. |
| 16 | `type(css="input[name='rate-0']", text='120000')` | Có | Ô giá mua dùng tính giá vốn nội bộ của lô. Số này được bảo mật, chỉ Chủ vựa thấy. |
| 17 | `type(css="input[name='shelf-0']", text='10')` | Có | Hạn dùng chỉ được giữ mặc định hoặc chỉnh ngắn lại khi cần bán gấp, không kéo dài thêm. |
| 18 | `click(role=('button', 'Lưu nháp'))` | Có | Bấm Lưu nháp nếu còn chờ cân tiếp. Máy chỉ giữ số ký, không lưu giá mua trên trình duyệt. |
| 19 | `goto('/purchasing/')` | — | Quay về danh sách Phiếu nhập để xem bước ghi nhận một phiếu đang ở trạng thái Nháp. |
| 20 | `click(role=('link', 'PR-1'))` | Có | Mở phiếu nháp PR-1 để kiểm tra lại toàn bộ thông tin trước khi chính thức nhập kho. |
| 21 | `click(css="[data-testid='submit-receipt']")` | Có | Bấm Ghi nhận phiếu để sinh lô mới ở trạng thái Nháp. Lô chưa bán trên Shop tới khi mở bán. |
| 22 | `click(role=('button', 'Quay lại'))` | — | Đóng hộp xác nhận và mở một phiếu đã ghi nhận để xem kết quả sinh lô. |
| 23 | `goto('/purchasing/')` | — | Trở lại bảng Phiếu nhập và chọn phiếu PR-2 đã hoàn tất ghi nhận. |
| 24 | `click(role=('link', 'PR-2'))` | Có | Trong phiếu đã ghi nhận, mỗi dòng gắn thẳng mã lô, kèm khu hoá đơn và chi phí phụ. |

---

## E3 — Kho & lô, kiểm kê, hàng hoàn (`e3_inventory_stocktake_returns.py`)

- Người xem: **Chủ, Nhân viên kho** · Khung: `desktop` · Tài khoản giả: `qa_owner` · Nội bộ: `True`

| Bước | Lệnh & mục tiêu | Zoom | Lời thoại |
|---:|---|:---:|---|
| 1 | `say` (giữ khung) | — | Chào anh chị, phần này hướng dẫn quản lý lô theo hạn dùng, kiểm kê kho và duyệt hàng hoàn. |
| 2 | `goto('/inventory/')` | — | Mở màn Kho và lô để theo dõi tồn kho tách riêng theo từng lô nhập. |
| 3 | `wait_for(text='Tồn theo lô')` | — | *(chờ giao diện, không lời)* |
| 4 | `highlight(css='.lt-card')` | Có | Mỗi dòng hiện tồn khả dụng, số ký đang giữ chỗ cho đơn chưa trả và ngày hết hạn. |
| 5 | `type(label='Tìm trong các lô đã tải', text='Cá thu')` | Có | Khi một món có nhiều lô đang bán, hệ thống tự xuất theo FEFO: lô hết hạn sớm ra trước. |
| 6 | `click(role=('button', 'Xoá tìm kiếm'))` | — | Xoá bộ lọc tìm kiếm để quay lại toàn bộ danh sách lô trong kho. |
| 7 | `click(role=('link', 'QA-LO-04'))` | Có | Mở lô QA-LO-04 vừa nhập còn ở trạng thái Nháp để kiểm chất lượng trước khi đưa lên Shop. |
| 8 | `click(role=('button', 'Mở bán lô'))` | Có | Bấm Mở bán lô sau khi kiểm đạt. Từ lúc này khách trên Shop mới thấy tồn và đặt mua được. |
| 9 | `click(role=('button', 'Quay lại'))` | — | Đóng hộp thoại. Lưu ý lô bán hết và đã kiểm kê mới chốt được, còn lô quá hạn phải xử lý tồn. |
| 10 | `goto('/stocktake/')` | — | Tiếp theo, mở màn Kiểm kê để đối chiếu số ký thực tế trong kho lạnh với sổ hệ thống. |
| 11 | `wait_for(text='Phiếu kiểm kê')` | — | *(chờ giao diện, không lời)* |
| 12 | `click(role=('link', 'Lập phiếu kiểm kê'))` | Có | Bấm Lập phiếu kiểm kê khi bắt đầu đợt đếm kho định kỳ hoặc trước khi chốt lô. |
| 13 | `highlight(css="select[name='warehouse']")` | Có | Chọn kho để nạp các lô còn tồn. Nếu lô nào đếm dư hơn sổ thì bắt buộc ghi rõ lý do. |
| 14 | `goto('/stocktake/')` | — | Quay về danh sách kiểm kê để xem một phiếu đã gửi và đang chờ cấp quản lý duyệt. |
| 15 | `click(role=('link', 'KK-2'))` | Có | Mở phiếu KK-2 đang Chờ duyệt. Hệ thống đã chụp số tồn lúc đếm để tính sẵn mức hao hụt. |
| 16 | `click(role=('button', 'Duyệt và điều chỉnh tồn'))` | Có | Khi bấm duyệt, sổ kho sẽ cộng hoặc trừ đúng phần chênh lệch đã ghi và không sửa lại được. |
| 17 | `click(role=('button', 'Quay lại'))` | — | Bấm Quay lại để tiếp tục sang quy trình xử lý hàng giao thất bại quay về kho. |
| 18 | `goto('/returns/')` | — | Mở màn Hàng hoàn để kiểm tra các gói hàng người giao mang về sau ca giao thất bại. |
| 19 | `wait_for(text='Phiếu hàng hoàn')` | — | *(chờ giao diện, không lời)* |
| 20 | `click(role=('link', 'RT-1'))` | Có | Mở phiếu hàng hoàn RT-1 đang chờ duyệt để xem lô gốc và thời gian hàng rời kho lạnh. |
| 21 | `click(role=('button', 'Tái nhập vào lô'))` | Có | Tuỳ chất lượng cá và thời gian rời kho lạnh, người duyệt chọn tái nhập lô hoặc huỷ ghi lỗ. |
| 22 | `click(role=('button', 'Quay lại'))` | — | Sau khi duyệt, mọi biến động tái nhập hay huỷ hàng đều tự ghi vào sổ nhập xuất. |

---

## E4 — Danh mục & giá (`e4_catalog_prices.py`)

- Người xem: **Chủ** · Khung: `desktop` · Tài khoản giả: `qa_owner` · Nội bộ: `True`

| Bước | Lệnh & mục tiêu | Zoom | Lời thoại |
|---:|---|:---:|---|
| 1 | `say` (giữ khung) | — | Chào anh chị, phần này hướng dẫn quản lý món bán, ảnh, nhóm hàng, giá bán, ưu đãi và Excel. |
| 2 | `goto('/catalog/')` | — | Mở màn Danh mục và giá. Toàn bộ mức giá tại đây là giá bán niêm yết trên Shop. |
| 3 | `wait_for(text='Thêm mặt hàng')` | — | *(chờ giao diện, không lời)* |
| 4 | `highlight(css='.lt-card')` | Có | Bảng hiện ảnh thu nhỏ, mã hàng, nhóm, giá đang bán, hạn dùng mặc định và trạng thái kinh doanh. |
| 5 | `click(role=('link', 'Cá thu'))` | Có | Mở chi tiết món Cá thu để cập nhật hình ảnh, thông tin mô tả và giá bán lẻ. |
| 6 | `wait_for(text='Chữ hiển thị trên Shop')` | — | *(chờ giao diện, không lời)* |
| 7 | `highlight(text='Chữ hiển thị trên Shop')` | Có | Các ô mô tả, quy cách và bảo quản khi lưu sẽ cập nhật ngay trên Shop. |
| 8 | `click(role=('button', 'Tải ảnh'))` | Có | Bấm Tải ảnh để đưa hình chụp thực tế lên trang món. Tránh chụp dính hoá đơn hay tên đầu mối. |
| 9 | `click(role=('button', 'Huỷ'))` | — | Đóng hộp tải ảnh. Hệ thống không xoá món mà chỉ ẩn khỏi Shop để giữ đơn cũ. |
| 10 | `click(role=('button', 'Đặt giá mới'))` | Có | Bấm Đặt giá mới khi cần thay đổi giá bán lẻ theo biến động nguồn cá tại cảng. |
| 11 | `type(css="input[name='rate']", text='175000')` | Có | Giá mới mặc định áp dụng từ ngày mai. Đơn cũ giữ nguyên giá và không đổi số báo cáo kỳ trước. |
| 12 | `click(role=('button', 'Huỷ'))` | — | Đóng hộp đặt giá và quay lại màn chính để xem nhóm hàng cùng ưu đãi. |
| 13 | `goto('/catalog/')` | — | Trở về màn Danh mục và giá để chuyển giữa bốn thẻ quản lý. |
| 14 | `click(role=('tab', 'Nhóm hàng'))` | Có | Thẻ Nhóm hàng quản lý danh mục hiển thị và đường dẫn thân thiện trên giao diện Shop. |
| 15 | `click(role=('tab', 'Bảng giá'))` | Có | Thẻ Bảng giá lưu trọn lịch sử giá bán theo ngày hiệu lực, không ghi đè mức giá cũ. |
| 16 | `click(role=('tab', 'Ưu đãi'))` | Có | Thẻ Ưu đãi giúp tạo giảm giá tự động khi khách mua đủ số ký hoặc đủ tổng đơn. |
| 17 | `click(role=('link', 'Tạo ưu đãi'))` | Có | Bấm Tạo ưu đãi để chọn kiểu giảm phần trăm hoặc số tiền. Ưu đãi chỉ tính cho đơn đặt mới. |
| 18 | `wait_for(text='Tạo ưu đãi giảm giá')` | — | *(chờ giao diện, không lời)* |
| 19 | `goto('/catalog/')` | — | Quay lại thẻ Mặt hàng khi cần rà soát và cập nhật hàng loạt bằng bảng tính Excel. |
| 20 | `wait_for(text='Tải file Excel')` | — | *(chờ giao diện, không lời)* |
| 21 | `highlight(css="[data-testid='item-export']")` | Có | Bấm Tải file Excel để xuất đúng danh sách món đang lọc ra máy tính và chỉnh giá nhanh. |
| 22 | `click(css="[data-testid='item-import-link']")` | Có | Sau khi sửa xong trên bảng tính, bấm Nhập từ Excel để tải tệp lên kiểm tra. |
| 23 | `wait_for(text='Cách hệ thống đọc file')` | — | *(chờ giao diện, không lời)* |
| 24 | `highlight(css="[data-testid='import-guide']")` | Có | Hệ thống cho xem trước từng dòng đổi giá, cảnh báo chênh lệch lớn và giữ nguyên tồn kho. |

---

## E5 — Mã giảm giá (`e5_vouchers.py`)

- Người xem: **Chủ** · Khung: `desktop` · Tài khoản giả: `qa_owner` · Nội bộ: `True`

| Bước | Lệnh & mục tiêu | Zoom | Lời thoại |
|---:|---|:---:|---|
| 1 | `say` (giữ khung) | — | Chào anh chị, phần này hướng dẫn tạo mã giảm giá, kiểm tra lượt dùng và tắt mã. |
| 2 | `goto('/vouchers/')` | — | Mở màn Mã giảm giá. Mục này chỉ Chủ vựa hoặc nhân sự được Chủ uỷ quyền mới mở được. |
| 3 | `wait_for(text='Tạo mã')` | — | *(chờ giao diện, không lời)* |
| 4 | `click(role=('link', 'Tạo mã'))` | Có | Bấm Tạo mã để mở biểu mẫu thiết lập mã khuyến mãi công khai cho khách nhập ở giỏ hàng. |
| 5 | `wait_for(text='Tạo mã giảm giá')` | — | *(chờ giao diện, không lời)* |
| 6 | `type(css="input[name='code']", text='cave10')` | Có | Nhập mã khách dùng. Hệ thống tự đổi chữ in hoa và mỗi đơn chỉ áp được một mã duy nhất. |
| 7 | `type(css="input[name='name']", text='Ưu đãi mở biển Cá Về')` | Có | Đặt tên chương trình nội bộ để dễ nhận biết mục đích của từng đợt khuyến mãi. |
| 8 | `type(css="input[name='value']", text='10')` | Có | Nhập tỷ lệ giảm phần trăm. Hệ thống chặn trần tối đa năm mươi phần trăm để tránh đặt nhầm. |
| 9 | `type(css="input[name='max_discount']", text='30000')` | Có | Với mã giảm phần trăm, bắt buộc điền mức giảm tối đa để khoá chi phí trên mỗi đơn hàng. |
| 10 | `type(css="input[name='min_order_amount']", text='150000')` | Có | Đặt giá trị đơn tối thiểu được áp mã. Tổng tiền đơn sau giảm vẫn phải lớn hơn không đồng. |
| 11 | `type(css="input[name='total_uses']", text='20')` | Có | Giới hạn tổng số lượt dùng. Hệ thống giữ lượt khi tạo đơn và tự nhả nếu đơn hết giờ giữ chỗ. |
| 12 | `type(css="input[name='starts_at']", text='<hôm qua 08:00>')` | Có | Chọn thời điểm bắt đầu có hiệu lực theo múi giờ Việt Nam. |
| 13 | `type(css="input[name='ends_at']", text='<+30 ngày 22:00>')` | Có | Chọn thời điểm kết thúc để mã tự động hết hạn khi qua đợt ưu đãi. |
| 14 | `type(css="textarea[name='customer_terms']", text='Giảm 10%, tối đa 30.000đ cho đơn từ 150.000đ')` | Có | Viết ngắn điều kiện hiển thị cho khách. Hệ thống chặn ghi số điện thoại vào ô công khai này. |
| 15 | `click(role=('button', 'Tạo mã'))` | Có | Bấm Tạo mã để lưu. Lưu ý mã đã chạy chỉ sửa được theo hướng có lợi hơn cho khách. |
| 16 | `wait_for(text='CAVE10')` | — | *(chờ giao diện, không lời)* |
| 17 | `highlight(css='.lt-card')` | Có | Mã CAVE10 đã hiện trong danh sách với trạng thái Đang chạy cùng bộ đếm số lượt dùng. |
| 18 | `click(role=('button', 'Lượt dùng mã CAVE10'))` | Có | Bấm nút Lượt dùng trên dòng mã để đối chiếu các đơn đã giữ hoặc đã sử dụng ưu đãi. |
| 19 | `highlight(css="[role='dialog']")` | Có | Hộp lượt dùng chỉ hiện mã đơn, mức giảm và giờ dùng, không lộ thông tin cá nhân khách. |
| 20 | `click(role=('button', 'Đóng'))` | — | Đóng bảng lượt dùng để xem thao tác tạm dừng mã. |
| 21 | `click(role=('button', 'Tắt mã CAVE10'))` | Có | Hệ thống không xoá mã để giữ chứng từ kế toán. Muốn dừng sớm, anh chị bấm Tắt trên dòng mã. |
| 22 | `click(role=('radio', 'Hết ngân sách'))` | Có | Chọn lý do tắt mã. Khách mới không nhập được nữa, nhưng đơn đang giữ lượt vẫn hưởng mức giảm cũ. |
| 23 | `click(role=('button', 'Tắt mã'))` | Có | Xác nhận Tắt mã. Trạng thái chuyển sang Đã tắt và Chủ vựa vẫn bật lại được nếu còn hạn. |
| 24 | `wait_for(text='Đã tắt')` | — | *(chờ giao diện, không lời)* |

---

## E6 — Đơn & tiền (`e6_orders_payments.py`)

- Người xem: **Chủ, Quản lý, Nhân viên gọi xác nhận** · Khung: `desktop` · Tài khoản giả: `qa_owner` · Nội bộ: `True`

| Bước | Lệnh & mục tiêu | Zoom | Lời thoại |
|---:|---|:---:|---|
| 1 | `say` (giữ khung) | — | Chào anh chị, phần này hướng dẫn tra cứu đơn, xử lý tiền lệch và huỷ đơn có lý do. |
| 2 | `goto('/orders/')` | — | Mở màn Đơn và tiền để theo dõi toàn bộ đơn đặt từ Shop cùng trạng thái giao nhận. |
| 3 | `wait_for(text='Đơn hàng')` | — | *(chờ giao diện, không lời)* |
| 4 | `highlight(css='div.fb')` | Có | Thanh lọc giúp tìm mã đơn, lọc trạng thái và ngày đặt. Hệ thống không đưa dữ liệu khách lên đường dẫn. |
| 5 | `type(label='Tìm đơn hàng', text='QA-SO-01')` | Có | Gõ mã QA-SO-01 để kiểm tra một đơn khách mới đặt đang chờ chuyển khoản. |
| 6 | `wait_for(text='QA-SO-01')` | — | *(chờ giao diện, không lời)* |
| 7 | `click(role=('link', 'QA-SO-01'))` | Có | Bấm vào mã đơn để mở trang chi tiết, xem dòng thời gian và lô hàng đang giữ chỗ. |
| 8 | `wait_for(text='Hàng & phân bổ lô')` | — | *(chờ giao diện, không lời)* |
| 9 | `highlight(css="section[aria-label='Tóm tắt đơn']")` | Có | Đơn mới được giữ chỗ mười lăm phút. Quá giờ chưa nhận tiền, hệ thống tự huỷ và nhả hàng về kho. |
| 10 | `highlight(css="section[aria-label='Hàng & phân bổ lô']")` | Có | Lô xuất theo FEFO được chốt ngay lúc tạo đơn, không chọn lại khi trả tiền để chuẩn giá vốn. |
| 11 | `goto('/orders/payments/')` | — | Chuyển sang thẻ Hàng chờ thanh toán để rà các giao dịch ngân hàng về lệch với đơn. |
| 12 | `wait_for(text='Khoản tiền lệch')` | — | *(chờ giao diện, không lời)* |
| 13 | `highlight(css='.lt-card')` | Có | Bảng gom các khoản chuyển thiếu, chuyển thừa, sai mã đơn hoặc tiền về sau khi đơn tự huỷ. |
| 14 | `click(role=('link', 'QA-TXN-90-UNMATCHED'))` | Có | Mở một giao dịch không khớp đơn để đối chiếu sao kê và xử lý thủ công. |
| 15 | `wait_for(text='Gắn vào đơn')` | — | *(chờ giao diện, không lời)* |
| 16 | `highlight(role=('button', 'Gắn vào đơn'))` | Có | Chủ vựa có thể gắn khoản tiền vào đơn giữ chỗ hoặc mở menu phụ để lập phiếu hoàn. |
| 17 | `goto('/orders/')` | — | Quay về danh sách Đơn hàng để xem quy trình huỷ một đơn đã thanh toán. |
| 18 | `type(label='Tìm đơn hàng', text='QA-SO-04')` | Có | Tìm đơn QA-SO-04 đã nhận đủ tiền nhưng chưa bàn giao cho người đi giao. |
| 19 | `wait_for(text='QA-SO-04')` | — | *(chờ giao diện, không lời)* |
| 20 | `click(role=('link', 'QA-SO-04'))` | Có | Mở chi tiết đơn. Lưu ý đơn đang trên đường giao phải báo giao thất bại trước rồi mới huỷ được. |
| 21 | `wait_for(text='Huỷ đơn')` | — | *(chờ giao diện, không lời)* |
| 22 | `click(role=('button', 'Huỷ đơn'))` | Có | Hệ thống không xoá chứng từ. Bấm Huỷ đơn sẽ mở quy trình hai bước bắt buộc chọn lý do rõ ràng. |
| 23 | `type(css="textarea[name='note']", text='Khách hẹn dời lịch nhận sang cuối tuần')` | Có | Ghi ngắn nguyên nhân để lưu nhật ký. Tuyệt đối không gõ số điện thoại hay số tài khoản vào đây. |
| 24 | `click(role=('button', 'Đóng'))` | — | Khi xác nhận huỷ, hàng tự về đúng lô gốc và màn hình nhắc lập phiếu hoàn tiền ngay. |
