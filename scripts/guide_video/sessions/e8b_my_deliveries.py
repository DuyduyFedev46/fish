"""Kịch bản video hướng dẫn E8B — Việc giao của tôi trên điện thoại (ERP nội bộ)."""

from guide_video.dsl import Session

SESSION = Session(
    code="E8B",
    title="Việc giao của tôi trên điện thoại",
    audience="Nhân viên giao",
    app="erp",
    device="mobile",
    login="qa_courier1",
    internal=True,
)


def steps(s):
    s.say("Chào anh chị, phần này hướng dẫn nhân viên giao dùng màn Việc giao của tôi trên điện thoại.")
    s.goto("/my-deliveries/", say="Đăng nhập trên điện thoại, nhân viên giao vào thẳng Việc giao của tôi, chỉ thấy phiếu của mình.")
    s.wait_for(text="Chờ lấy hàng")
    s.highlight(
        css="#my-deliveries",
        say="Phiếu chia thành thẻ lớn dễ bấm ngoài trời theo thứ tự Đang giao và Chờ lấy hàng.",
    )
    s.scroll(
        css="[data-group='READY'] li:first-child",
        say="Kéo tới nhóm Chờ lấy hàng để xem thùng hàng kho vừa đóng gói xong.",
    )
    s.highlight(
        css="[data-group='READY'] li:first-child",
        say="Khi phiếu còn chờ lấy ở kho, số điện thoại khách chưa hiện ra để bảo mật thông tin.",
        zoom=True,
    )
    s.click(
        css="[data-group='READY'] li:first-child button.primary",
        say="Nhận thùng hàng lên xe xong, anh chị bấm Đã lấy hàng, bắt đầu giao.",
        zoom=True,
    )
    s.wait_for(text="Đã chuyển sang Đang giao")
    s.scroll(
        css="[data-group='DELIVERING'] li:first-child",
        say="Phiếu vừa nhận chuyển ngay lên nhóm Đang giao để tiện thao tác trên đường.",
    )
    s.highlight(
        css="[data-group='DELIVERING'] li:first-child",
        say="Mỗi thẻ đều nhắc rõ đơn Đã thanh toán, không thu thêm tiền của khách.",
        zoom=True,
    )
    s.highlight(
        css="[data-group='DELIVERING'] li:first-child a[href^='tel:']",
        say="Lúc đang đi giao, nút Gọi khách mới hiện ra để bấm mở thẳng cuộc gọi điện thoại.",
        zoom=True,
    )
    s.click(
        css="[data-group='DELIVERING'] li:first-child button.danger",
        say="Nếu khách vắng nhà hoặc sai địa chỉ, anh chị bấm Báo giao thất bại.",
        zoom=True,
    )
    s.wait_for(text="Phiếu giao cần báo thất bại")
    s.highlight(
        css="[role='dialog'] fieldset",
        say="Bắt buộc chọn đúng lý do; sau đó mang hàng về kho chờ Quản lý duyệt tái nhập.",
        zoom=True,
    )
    s.click(
        role=("button", "Quay lại"),
        say="Bấm Quay lại để đóng hộp báo thất bại khi khách nhận hàng bình thường.",
        zoom=True,
    )
    s.click(
        css="[data-group='DELIVERING'] li:first-child button.primary",
        say="Trao hàng tận tay khách xong, anh chị bấm nút Đã giao xong trên thẻ.",
        zoom=True,
    )
    s.wait_for(text="Xác nhận đã giao xong")
    s.highlight(
        css="[role='dialog']",
        say="Hệ thống hỏi xác nhận lại một lần để tránh bấm nhầm khi cầm điện thoại ngoài đường.",
        zoom=True,
    )
    s.click(
        css="[role='dialog'] button.primary",
        say="Xác nhận Đã giao xong; phiếu khép lại vĩnh viễn và đơn hàng tự chuyển sang Hoàn tất.",
        zoom=True,
    )
    s.wait_for(text="Đơn đã hoàn tất")
    s.scroll(
        css="[data-group='COMPLETED']",
        say="Phiếu chuyển xuống nhóm Đã xong trong ngày; quá bảy ngày hệ thống tự ẩn thông tin khách.",
    )
