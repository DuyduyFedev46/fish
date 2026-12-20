"""Video hướng dẫn nội bộ E2: Nhà cung cấp, nhập lô tại cảng và ghi nhận phiếu mua (BR-MH, BR-GV)."""
from guide_video.dsl import Session

SESSION = Session(
    code="E2",
    title="Nhập lô tại cảng (Mua hàng)",
    audience="Chủ, Quản lý",
    app="erp",
    device="desktop",
    login="chu_vua",
    internal=True,
)


def steps(s):
    s.say("Chào anh chị, phần này hướng dẫn quản lý nhà cung cấp và nhập lô tại cảng.")
    s.goto("/suppliers/", say="Trước khi nhập hàng, mở trang Nhà cung cấp để kiểm tra danh sách tàu cá và vựa mối.")
    s.wait_for(text="Thêm nhà cung cấp")
    s.highlight(
        css="div.fb",
        say="Danh sách hiện số phiếu đã ghi nhận và trạng thái hợp tác để đối chiếu nhanh từng đầu mối.",
        zoom=True,
    )
    s.click(
        role=("button", "Thêm nhà cung cấp"),
        say="Khi mua từ mối mới tại cảng, anh chị bấm Thêm nhà cung cấp để khai báo nhanh.",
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
    )
    s.wait_for(text="Ghi nhận phiếu nhập")
    s.highlight(
        css="select[name='supplier']",
        say="Chọn nhà cung cấp và ngày nhập hàng. Hệ thống mặc định lấy ngày hôm nay theo giờ Việt Nam.",
        zoom=True,
    )
    s.select(
        css="select[name='item-0']",
        value="CA-THU",
        say="Chọn mặt hàng Cá thu. Mỗi dòng khi ghi nhận sẽ sinh một lô riêng theo hạn dùng.",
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
        say="Ô giá mua dùng tính giá vốn nội bộ của lô. Con số này bảo mật, chỉ Chủ vựa thấy.",
        zoom=False,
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
    s.click(
        role=("button", "Ghi nhận phiếu nhập"),
        say="Kiểm xong thì bấm Ghi nhận phiếu nhập để kho sinh lô mới ở trạng thái Nháp.",
    )
    s.wait_for(test_id="receive-success")
    s.highlight(
        test_id="receive-success",
        say="Phiếu đã cấp mã thành công kèm mã lô Nháp. Lô chưa bán trên Shop cho tới khi mở bán.",
        zoom=True,
    )
    s.click(
        role=("link", "Xem phiếu"),
        say="Bấm Xem phiếu để mở trang chi tiết chứng từ vừa lập.",
    )
    s.wait_for(css="section[aria-label='Vòng đời của phiếu nhập']")
    s.highlight(
        css="section[aria-label='Vòng đời của phiếu nhập']",
        say="Tại trang chi tiết phiếu, Chủ vựa có thể gắn tiếp hoá đơn mua và chi phí phụ phát sinh.",
        zoom=True,
    )
