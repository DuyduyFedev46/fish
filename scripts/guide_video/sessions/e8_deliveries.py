"""Kịch bản video hướng dẫn E8 — Giao hàng: điều phối, in tem, quét mã tem (ERP nội bộ)."""

from guide_video.dsl import Session

SESSION = Session(
    code="E8",
    title="Giao hàng: phân việc, in tem, quét mã tem",
    audience="Quản lý, Nhân viên kho",
    app="erp",
    device="desktop",
    login="qa_manager",
    internal=True,
)


def steps(s):
    s.say("Chào anh chị, phần này hướng dẫn Quản lý phân việc giao hàng, in tem và quét mã tem.")
    s.goto("/deliveries/", say="Từ menu Bán hàng bên trái, Quản lý mở mục Giao hàng.")
    s.wait_for(text="QA-GH-05")
    s.highlight(
        css="#deliveries-panel .tabs",
        say="Danh sách chia phiếu rõ theo từng chặng từ Chờ gọi xác nhận, Đang soạn hàng tới Đã giao.",
        zoom=True,
    )
    s.click(
        role=("link", "QA-GH-05"),
        say="Bấm vào mã phiếu đang soạn hàng để kiểm tra lô xuất kho và phân người giao.",
        zoom=True,
    )
    s.wait_for(text="Hàng soạn theo lô")
    s.highlight(
        role=("region", "Hàng soạn theo lô"),
        say="Hệ thống tự chọn lô có hạn dùng sớm nhất theo quy tắc FEFO để kho lấy đúng thùng.",
        zoom=True,
    )
    s.click(
        role=("button", "Thao tác khác"),
        say="Mở Thao tác khác để phân công người giao hoặc in phiếu soạn nội bộ.",
        zoom=True,
    )
    s.click(
        role=("menuitem", "Giao cho người giao"),
        say="Chọn Giao cho người giao để mở danh sách nhân viên giao đang trực.",
        zoom=True,
    )
    s.wait_for(text="Chọn người giao")
    s.click(
        text="QA Giao 1 (giả)",
        say="Mỗi người hiện rõ số phiếu đang giao và chờ lấy để Quản lý chia đều việc.",
        zoom=True,
    )
    s.click(
        role=("button", "Giao phiếu"),
        say="Bấm Giao phiếu để đẩy đơn sang màn Việc giao của tôi trên điện thoại người giao.",
        zoom=True,
    )
    s.wait_for(text="QA Giao 1 (giả)")
    s.click(
        role=("button", "In tem"),
        say="Bấm In tem để xuất nhãn dán thùng, số điện thoại khách tự che chỉ giữ bốn số cuối.",
        zoom=True,
    )
    s.wait_for(text="Đã in (lần 1)")
    s.click(
        role=("button", "Đã đóng gói"),
        say="Dán tem lên thùng xong, bấm Đã đóng gói để chuyển phiếu sang trạng thái Chờ lấy hàng.",
        zoom=True,
    )
    s.wait_for(text="Người giao nhận hàng đi giao")
    s.click(
        css="main header a[href='/deliveries/']",
        say="Quay lại danh sách Giao hàng để xem công cụ tra phiếu nhanh bằng mã tem.",
        zoom=True,
    )
    s.click(
        role=("link", "Quét mã tem"),
        say="Tại bàn đóng gói, bấm Quét mã tem để dùng súng mã vạch hoặc camera mở đúng phiếu.",
        zoom=True,
    )
    s.wait_for(text="Mã trên tem")
    s.highlight(
        label="Mã tem",
        say="Khi quét tem còn hiệu lực, hệ thống mở thẳng trang phiếu giao tương ứng.",
        zoom=True,
    )
    s.highlight(
        role=("button", "Tra mã"),
        say="Ô mã tem chặn gõ nhầm số điện thoại khách và cảnh báo ngay nếu quét phải tem cũ.",
        zoom=True,
    )
    s.say("Phiếu đã lên xe thì không đổi người giao nữa; mời anh chị xem tiếp phần điện thoại.")
