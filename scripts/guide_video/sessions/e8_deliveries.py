"""Kịch bản video hướng dẫn E8 — Giao hàng (ERP nội bộ)."""

from guide_video.dsl import Session

SESSION = Session(
    code="E8",
    title="Giao hàng",
    audience="Quản lý, Nhân viên giao",
    app="erp",
    device="desktop",
    login="qa_manager",
    internal=True,
)


def steps(s):
    s.say("Chào anh chị, phần này hướng dẫn điều phối giao hàng từ lúc soạn tới khi giao xong.")
    s.goto("/deliveries/", say="Quản lý mở mục Giao hàng để xem các phiếu đang chờ kho đóng gói.")
    s.click(
        role=("link", "QA-GH-05"),
        say="Bấm vào mã phiếu đang soạn hàng để kiểm tra lô xuất và phân người giao.",
        zoom=True,
    )
    s.highlight(
        role=("region", "Hàng soạn theo lô"),
        say="Hệ thống tự chọn lô hạn dùng sớm nhất theo quy tắc FEFO để kho lấy đúng hàng.",
        zoom=True,
    )
    s.click(
        role=("button", "Thao tác khác"),
        say="Mở Thao tác khác để phân công người giao ngay khi kho đang đóng thùng.",
        zoom=True,
    )
    s.click(
        role=("menuitem", "Giao cho người giao"),
        say="Chọn Giao cho người giao để mở danh sách nhân viên giao đang trực.",
        zoom=True,
    )
    s.click(
        text="QA Giao 1 (giả)",
        say="Mỗi người hiện rõ số phiếu đang giao và chờ lấy để Quản lý chia đều việc.",
        zoom=True,
    )
    s.click(
        role=("button", "Giao phiếu"),
        say="Bấm Giao phiếu để đẩy đơn về màn Việc giao của tôi trên điện thoại người giao.",
        zoom=True,
    )
    s.wait_for(text="QA Giao 1 (giả)")
    s.click(
        role=("button", "In tem"),
        say="Bấm In tem để xuất nhãn dán thùng, che số điện thoại chỉ giữ bốn số cuối.",
        zoom=True,
    )
    s.wait_for(text="Đã in (lần 1)")
    s.click(
        role=("button", "Đã đóng gói"),
        say="Dán tem xong, bấm Đã đóng gói để chuyển phiếu sang trạng thái Chờ lấy hàng.",
        zoom=True,
    )
    s.wait_for(text="Người giao nhận hàng đi giao")
    s.click(
        css="main header a[href='/deliveries/']",
        say="Quay lại danh sách Giao hàng để xem công cụ quét mã tem tại bàn đóng gói.",
        zoom=True,
    )
    s.click(
        role=("link", "Quét mã tem"),
        say="Mở Quét mã tem để dùng súng mã vạch hoặc camera mở đúng phiếu trên thùng.",
        zoom=True,
    )
    s.highlight(
        label="Mã tem",
        say="Ô mã tem chặn gõ nhầm số điện thoại khách và cảnh báo ngay nếu quét tem cũ.",
        zoom=True,
    )
    s.click(
        css="main header a[href='/deliveries/']",
        say="Quay lại Giao hàng để theo dõi bước nhận hàng lên xe và giao cho khách.",
        zoom=True,
    )
    s.click(
        role=("tab", "Chờ lấy hàng"),
        say="Trên điện thoại, nhân viên giao mở Việc giao của tôi để thấy ngay thẻ Chờ lấy hàng.",
        zoom=True,
    )
    s.click(
        role=("link", "QA-GH-05"),
        say="Mở phiếu vừa đóng gói khi nhân viên nhận thùng hàng lên xe.",
        zoom=True,
    )
    s.click(
        role=("button", "Thao tác khác"),
        say="Khi hàng đã lên xe thì không đổi người giao nữa để tránh thất lạc thùng hàng.",
        zoom=True,
    )
    s.click(
        role=("menuitem", "Đã lấy hàng, bắt đầu giao"),
        say="Chọn Đã lấy hàng, bắt đầu giao; thẻ giao luôn nhắc đơn đã trả tiền, không thu thêm.",
        zoom=True,
    )
    s.click(
        role=("button", "Đã giao xong"),
        say="Giao tận tay khách xong, bấm Đã giao xong để mở hộp xác nhận lần cuối.",
        zoom=True,
    )
    s.click(
        css="[role='dialog'] button.primary",
        say="Xác nhận Đã giao xong; đây là bước cuối không sửa lại được và đơn tự hoàn tất.",
        zoom=True,
    )
    s.wait_for(text="Giao xong")
    s.highlight(
        css="#delivery-detail",
        say="Phiếu đã khép vòng đời giao hàng và lưu đầy đủ mốc giờ vào dòng thời gian.",
    )
