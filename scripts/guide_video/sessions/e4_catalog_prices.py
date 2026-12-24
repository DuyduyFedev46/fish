"""Video hướng dẫn nội bộ E4: Danh mục món, ảnh, nhóm hàng, đặt giá bán, ưu đãi và nhập xuất Excel (BR-DM)."""
from guide_video.dsl import Session

SESSION = Session(
    code="E4",
    title="Danh mục & giá",
    audience="Chủ",
    app="erp",
    device="desktop",
    login="chu_vua",
    internal=True,
)


def steps(s):
    s.say("Chào anh chị, phần này hướng dẫn quản lý món bán, ảnh, nhóm hàng, giá bán, ưu đãi và Excel.")
    s.goto("/catalog/", say="Mở màn Danh mục và giá. Toàn bộ mức giá tại đây là giá bán niêm yết trên Shop.")
    s.wait_for(text="Thêm mặt hàng")
    s.highlight(
        css="div.fb",
        say="Thanh lọc giúp tra nhanh mặt hàng theo nhóm, trạng thái kinh doanh, tình trạng ảnh hoặc loại combo.",
        zoom=True,
    )
    s.click(
        role=("link", "Cá thu"),
        say="Mở chi tiết món Cá thu để cập nhật hình ảnh, thông tin mô tả và giá bán lẻ.",
    )
    s.wait_for(text="Chữ hiển thị trên Shop")
    s.highlight(
        text="Chữ hiển thị trên Shop",
        say="Các ô mô tả, quy cách và bảo quản khi lưu sẽ cập nhật ngay trên Shop.",
        zoom=True,
    )
    s.click(
        role=("button", "Tải ảnh"),
        say="Bấm Tải ảnh để đưa hình chụp thực tế lên trang món.",
    )
    s.highlight(
        css="[role='dialog'] label.check-row",
        say="Tránh chụp dính hoá đơn hay tên đầu mối. Nếu dùng ảnh minh hoạ thì bật công tắc Ảnh minh hoạ để Shop ghi rõ.",
        zoom=True,
    )
    s.click(role=("button", "Huỷ"), say="Đóng hộp tải ảnh. Hệ thống không xoá món mà chỉ ẩn khỏi Shop để giữ đơn cũ.")
    s.click(
        role=("button", "Đặt giá mới"),
        say="Bấm Đặt giá mới khi cần thay đổi giá bán lẻ theo biến động nguồn cá tại cảng.",
    )
    s.type(
        css="input[name='rate']",
        text="175000",
        say="Giá mới mặc định áp dụng từ ngày mai để các đơn khách đã đặt vẫn giữ nguyên giá cũ.",
        zoom=True,
    )
    s.click(role=("button", "Lưu giá mới"), say="Bấm Lưu giá mới để ghi thêm dòng lịch sử giá bán cho mặt hàng.")
    s.goto("/catalog/")
    s.wait_for(text="Thêm mặt hàng")
    s.highlight(
        role="tablist",
        say="Trở về màn Danh mục và giá, thanh bốn thẻ phía trên giúp chuyển nhanh giữa Mặt hàng, Nhóm hàng, Bảng giá và Ưu đãi.",
        zoom=True,
    )
    s.click(
        role=("tab", "Nhóm hàng"),
        say="Thẻ Nhóm hàng quản lý danh mục hiển thị và đường dẫn thân thiện trên giao diện Shop.",
        zoom=True,
    )
    s.click(
        role=("tab", "Bảng giá"),
        say="Thẻ Bảng giá lưu trọn lịch sử giá bán theo ngày hiệu lực, không ghi đè mức giá cũ.",
        zoom=True,
    )
    s.click(
        role=("tab", "Ưu đãi"),
        say="Thẻ Ưu đãi giúp tạo giảm giá tự động khi khách mua đủ số ký hoặc đủ tổng đơn.",
        zoom=True,
    )
    s.click(
        role=("link", "Tạo ưu đãi"),
        say="Bấm Tạo ưu đãi để mở biểu mẫu thiết lập chương trình khuyến mãi tự động.",
    )
    s.wait_for(text="Tạo ưu đãi giảm giá")
    s.highlight(
        css="[role='radiogroup']:has(input[name='apply_on'])",
        say="Tại nhóm Áp dụng cho, chọn giảm theo Mặt hàng hoặc Tổng đơn. Ưu đãi chỉ áp dụng cho đơn khách đặt mới.",
        zoom=True,
    )
    s.goto("/catalog/")
    s.wait_for(text="Tải file Excel")
    s.highlight(
        role=("tab", "Mặt hàng"),
        say="Quay lại thẻ Mặt hàng khi cần rà soát và cập nhật hàng loạt bằng bảng tính Excel.",
        zoom=True,
    )
    s.highlight(
        css="[data-testid='item-export']",
        say="Bấm Tải file Excel để xuất đúng danh sách món đang lọc ra máy tính và chỉnh giá nhanh.",
        zoom=True,
    )
    s.click(
        css="[data-testid='item-import-link']",
        say="Sau khi sửa xong trên bảng tính, bấm Nhập từ Excel để tải tệp lên kiểm tra.",
    )
    s.wait_for(text="Cách hệ thống đọc file")
    s.highlight(
        css="[data-testid='import-guide']",
        say="Hệ thống cho xem trước từng dòng đổi giá, cảnh báo chênh lệch lớn và giữ nguyên tồn kho.",
        zoom=True,
    )
