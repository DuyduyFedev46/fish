"""Kịch bản video hướng dẫn E10 — Khách hàng (ERP nội bộ)."""

from guide_video.dsl import Session

SESSION = Session(
    code="E10",
    title="Khách hàng",
    audience="Chủ, Nhân viên gọi xác nhận",
    app="erp",
    device="desktop",
    login="qa_owner",
    internal=True,
)


def steps(s):
    s.say("Chào anh chị, phần này hướng dẫn tra cứu khách hàng, lịch sử đơn và quy tắc che dữ liệu.")
    s.goto("/customers/", say="Từ menu Bán hàng, Chủ hoặc Quản lý mở danh bạ Khách hàng.")
    s.wait_for(text="Tổng đã mua")
    s.highlight(
        css=".lt-card",
        say="Danh sách xếp khách mới đặt gần nhất lên đầu kèm tổng số đơn và số đơn huỷ.",
    )
    s.type(
        label="Tìm khách hàng",
        text="090",
        say="Nếu gõ dưới bốn chữ số, hệ thống không dò số điện thoại để chống quét danh bạ.",
        zoom=True,
    )
    s.wait_for(text="Xoá tìm kiếm")
    s.type(
        label="Tìm khách hàng",
        text="0900000010",
        say="Khi gõ đủ mười số, truy vấn gửi ngầm nên không lộ số khách trên thanh địa chỉ.",
        zoom=True,
    )
    s.wait_for(text="Khách QA Giả 10")
    s.click(
        role=("link", "Khách QA Giả 10"),
        say="Bấm vào tên khách để mở hồ sơ chi tiết và lịch sử mua hàng.",
        zoom=True,
    )
    s.wait_for(text="Địa chỉ giao mặc định")
    s.highlight(
        role=("region", "Liên hệ"),
        say="Khối Liên hệ lưu thông tin nhận hàng của khách; trang này không gắn khung Trợ lý AI để dữ liệu cá nhân không bao giờ gửi ra ngoài.",
        zoom=True,
    )
    s.click(
        role=("button", "Sửa thông tin"),
        say="Bấm Sửa thông tin khi cần cập nhật địa chỉ mặc định hoặc ghi chú chăm sóc khách.",
        zoom=True,
    )
    s.type(
        label="Ghi chú",
        text="Khách ưu tiên giao khung giờ sáng",
        say="Lưu thói quen nhận hàng ngắn gọn để các đơn sau phục vụ khách chu đáo hơn.",
        zoom=True,
    )
    s.click(
        role=("button", "Lưu thay đổi"),
        say="Bấm Lưu thay đổi để cập nhật hồ sơ khách.",
        zoom=True,
    )
    s.wait_for(text="Khách ưu tiên giao khung giờ sáng")
    s.scroll(
        role=("region", "Đơn hàng"),
        say="Kéo xuống để xem thống kê mua hàng tự tính cùng lịch sử đơn và phiếu hoàn tiền.",
    )
    s.highlight(
        role=("region", "Đơn hàng"),
        say="Từ bảng Đơn hàng của khách, người có quyền bấm thẳng sang từng đơn để đối chiếu.",
        zoom=True,
    )
    s.goto(
        "/permissions/detail/?group=customer_service",
        say="Với từng vai trò, hệ thống tự giới hạn dữ liệu khách theo đúng phạm vi công việc.",
    )
    s.scroll(
        css="[data-testid='scope-list']",
        say="Nhân viên gọi xác nhận không mở được danh bạ chung và chỉ thấy đơn đang cần gọi.",
    )
    s.highlight(
        css="[data-scope='confirmation']",
        say="Đơn ngoài phạm vi sẽ tự che số điện thoại, còn phiếu giao quá bảy ngày tự ẩn khách.",
        zoom=True,
    )
