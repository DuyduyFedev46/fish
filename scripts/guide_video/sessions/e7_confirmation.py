"""Kịch bản video hướng dẫn E7 — Gọi xác nhận đơn (ERP nội bộ)."""

from guide_video.dsl import Session
from guide_video.sessions._demo_polish import polish_call_scripts

SESSION = Session(
    code="E7",
    title="Gọi xác nhận đơn",
    audience="Nhân viên gọi xác nhận",
    app="erp",
    device="desktop",
    login="qa_cs1",
    internal=True,
)


def steps(s):
    polish_call_scripts(s)
    s.say("Chào anh chị, phần này hướng dẫn quy trình gọi xác nhận đơn trên hệ thống Cá Về.")
    s.goto("/confirmation/", say="Sau khi đăng nhập, nhân viên gọi xác nhận vào thẳng hàng chờ Gọi xác nhận.")
    s.wait_for(text="Đến giờ gọi")
    s.click(
        role=("tab", "Tất cả"),
        say="Bấm thẻ Tất cả để nhìn toàn bộ đơn chờ gọi, hẹn gọi lại và cần quyết định.",
        zoom=True,
    )
    s.wait_for(text="QA-SO-04")
    s.click(
        role=("link", "Kịch bản gọi"),
        say="Đầu ca trực, anh chị mở Kịch bản gọi để xem mẫu câu tư vấn thống nhất.",
        zoom=True,
    )
    s.wait_for(text="Khách mua lần đầu")
    s.highlight(
        css="#call-scripts",
        say="Chủ vựa soạn sẵn lời chào theo từng tình huống để nhân viên đọc đúng chuẩn.",
    )
    s.click(
        css="main header a[href='/confirmation/']",
        say="Quay lại danh sách Gọi xác nhận để bắt đầu nhận đơn gọi cho khách.",
        zoom=True,
    )
    s.click(
        role=("tab", "Chờ gọi"),
        say="Chọn thẻ Chờ gọi để ưu tiên các đơn khách vừa thanh toán xong.",
        zoom=True,
    )
    s.wait_for(text="QA-SO-04")
    s.type(
        label="Tìm trong hàng chờ gọi",
        text="QA-SO-04",
        say="Ô tìm kiếm lọc ngay trên bảng đã tải, không gửi từ khoá đi đâu để bảo mật.",
        zoom=True,
    )
    s.click(
        role=("link", "QA-SO-04"),
        say="Bấm vào mã đơn để mở chi tiết việc gọi xác nhận.",
        zoom=True,
    )
    s.wait_for(text="Đơn & người nhận")
    s.highlight(
        role=("region", "Kịch bản gọi"),
        say="Hệ thống tự hiện đúng kịch bản hợp với đơn này ngay đầu trang.",
        zoom=True,
    )
    s.highlight(
        role=("button", "Ghi kết quả gọi"),
        say="Khi bấm gọi hoặc ghi kết quả, hệ thống giữ đơn năm phút tránh hai người gọi trùng.",
        zoom=True,
    )
    s.click(
        role=("button", "Ghi kết quả gọi"),
        say="Trao đổi xong với khách, anh chị bấm Ghi kết quả gọi.",
        zoom=True,
    )
    s.wait_for(text="Kết quả cuộc gọi")
    s.click(
        css="[role='dialog'] label:has(input[value='CONFIRMED'])",
        say="Chọn Đã xác nhận khi khách đồng ý món hàng, số ký và địa chỉ nhận.",
        zoom=True,
    )
    s.type(
        label="Ghi chú (không ghi số điện thoại hay số tài khoản)",
        text="Khách xác nhận nhận hàng giờ hành chính",
        say="Chỉ ghi dặn dò giao hàng, hệ thống chặn gõ số điện thoại hay số tài khoản.",
        zoom=True,
    )
    s.click(
        role=("button", "Lưu kết quả"),
        say="Bấm Lưu kết quả để lưu vào lịch sử cuộc gọi.",
        zoom=True,
    )
    s.wait_for(text="Kho soạn hàng")
    s.highlight(
        css="#confirmation-detail",
        say="Phiếu giao tự chuyển sang Đang soạn hàng để kho đóng gói ngay cho khách.",
    )
    s.say("Nếu gọi ba lần không nghe máy, đơn tự chuyển sang Cần quyết định cho Quản lý xử lý.")
