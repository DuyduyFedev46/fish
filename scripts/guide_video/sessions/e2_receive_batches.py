"""Video hướng dẫn nội bộ E2: Nhà cung cấp, nhập lô tại cảng và ghi nhận phiếu mua (BR-MH, BR-GV)."""
from guide_video.dsl import Session

SESSION = Session(
    code="E2",
    title="Nhập lô tại cảng (Mua hàng)",
    audience="Chủ, Quản lý",
    app="erp",
    device="desktop",
    login="qa_owner",
    internal=True,
)


def steps(s):
    s.say("Chào anh chị, phần này hướng dẫn quản lý nhà cung cấp và nhập lô tại cảng.")
    s.goto("/suppliers/", say="Trước khi nhập hàng, mở trang Nhà cung cấp để kiểm tra danh sách tàu cá và vựa mối.")
    s.wait_for(text="Thêm nhà cung cấp")
    s.highlight(
        css=".lt-card",
        say="Bảng hiện số phiếu đã ghi nhận và trạng thái hợp tác. Cột tổng tiền mua chỉ Chủ vựa thấy.",
        zoom=True,
    )
    s.click(
        role=("button", "Thêm nhà cung cấp"),
        say="Khi mua từ mối mới tại cảng, anh chị bấm Thêm nhà cung cấp để khai báo nhanh.",
        zoom=True,
    )
    s.type(
        css="input[name='name']",
        text="Tàu cá Bình Thuận Giả",
        say="Điền tên và loại đối tác. Chỉ nhà cung cấp đang hợp tác mới hiện lúc lập phiếu nhập.",
        zoom=True,
    )
    s.click(
        role=("button", "Huỷ"),
        say="Bấm Huỷ để giữ danh sách mẫu. Đối tác ngừng hợp tác cũng không xoá nhằm giữ chứng từ cũ.",
    )
    s.click(
        css="#rail-left-nav a[href='/purchasing/']",
        say="Chuyển sang mục Mua hàng trên menu trái để theo dõi phiếu nhập, hoá đơn và chi phí mua.",
        zoom=True,
    )
    s.wait_for(text="Nhập lô tại cảng")
    s.highlight(
        role=("tablist", "Các phần của Mua hàng"),
        say="Ba thẻ quản lý trọn vòng mua hàng. Chi phí đá và vận chuyển sẽ chia vào giá vốn lô.",
        zoom=True,
    )
    s.click(
        css="[data-testid='new-receipt']",
        say="Ngay khi cân hàng ở cảng, bấm Nhập lô tại cảng để tạo phiếu nhận hàng mới.",
        zoom=True,
    )
    s.wait_for(text="Ghi nhận phiếu nhập")
    s.highlight(
        css="select[name='supplier']",
        say="Chọn nhà cung cấp và ngày nhập hàng. Hệ thống mặc định lấy ngày hôm nay theo giờ Việt Nam.",
        zoom=True,
    )
    s.highlight(
        css="select[name='item-0']",
        say="Chọn mặt hàng cho từng dòng. Mỗi dòng khi ghi nhận sẽ sinh một lô riêng theo hạn dùng.",
        zoom=True,
    )
    s.type(
        css="input[name='qty-0']",
        text="25",
        say="Nhập khối lượng thực tế vừa cân theo đơn vị ký, phải lớn hơn không.",
        zoom=True,
    )
    s.type(
        css="input[name='rate-0']",
        text="120000",
        say="Ô giá mua dùng tính giá vốn nội bộ của lô. Số này được bảo mật, chỉ Chủ vựa thấy.",
        zoom=True,
    )
    s.type(
        css="input[name='shelf-0']",
        text="10",
        say="Hạn dùng chỉ được giữ mặc định hoặc chỉnh ngắn lại khi cần bán gấp, không kéo dài thêm.",
        zoom=True,
    )
    s.click(
        role=("button", "Lưu nháp"),
        say="Bấm Lưu nháp nếu còn chờ cân tiếp. Máy chỉ giữ số ký, không lưu giá mua trên trình duyệt.",
        zoom=True,
    )
    s.goto("/purchasing/", say="Quay về danh sách Phiếu nhập để xem bước ghi nhận một phiếu đang ở trạng thái Nháp.")
    s.click(
        role=("link", "PR-1"),
        say="Mở phiếu nháp PR-1 để kiểm tra lại toàn bộ thông tin trước khi chính thức nhập kho.",
        zoom=True,
    )
    s.click(
        css="[data-testid='submit-receipt']",
        say="Bấm Ghi nhận phiếu để sinh lô mới ở trạng thái Nháp. Lô chưa bán trên Shop tới khi mở bán.",
        zoom=True,
    )
    s.click(role=("button", "Quay lại"), say="Đóng hộp xác nhận và mở một phiếu đã ghi nhận để xem kết quả sinh lô.")
    s.goto("/purchasing/", say="Trở lại bảng Phiếu nhập và chọn phiếu PR-2 đã hoàn tất ghi nhận.")
    s.click(
        role=("link", "PR-2"),
        say="Trong phiếu đã ghi nhận, mỗi dòng gắn thẳng mã lô, kèm khu hoá đơn và chi phí phụ.",
        zoom=True,
    )
