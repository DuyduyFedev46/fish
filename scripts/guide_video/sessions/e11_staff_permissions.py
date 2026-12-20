"""Kịch bản video hướng dẫn E11 — Nhân sự và phân quyền (ERP nội bộ)."""

from guide_video.dsl import Session

SESSION = Session(
    code="E11",
    title="Nhân sự và phân quyền",
    audience="Chủ",
    app="erp",
    device="desktop",
    login="qa_owner",
    internal=True,
)


def steps(s):
    s.say("Chào anh chị, phần này hướng dẫn Chủ thêm nhân viên, gán vai, chỉnh phạm vi và khoá tài khoản.")
    s.goto("/staff/", say="Từ khu Quản trị ở menu trái, Chủ mở màn Nhân sự để quản lý tài khoản và nhóm quyền.")
    s.click(
        role=("button", "Thêm nhân viên"),
        say="Bấm Thêm nhân viên để cấp tài khoản mới cho người vừa nhận việc.",
        zoom=True,
    )
    s.type(
        label="Tên đăng nhập",
        text="staff_demo_01",
        say="Tên đăng nhập viết liền không dấu và cố định vĩnh viễn để giữ dấu vết nhật ký.",
        zoom=True,
    )
    s.type(
        label="Tên hiển thị",
        text="Nhân viên Kho Mới (giả)",
        say="Điền tên hiển thị dễ nhận biết trên các phiếu vận hành hằng ngày.",
        zoom=True,
    )
    s.type(
        label="Số điện thoại",
        text="0900000955",
        say="Nhập số điện thoại nội bộ để liên hệ khi bàn giao ca.",
        zoom=True,
    )
    s.click(
        css="label.check-row:has(input[value='warehouse_staff'])",
        say="Chọn nhóm Nhân viên kho để cấp bộ quyền nhập lô, soạn hàng và kiểm kê.",
        zoom=True,
    )
    s.click(
        role=("button", "Tạo ngẫu nhiên"),
        say="Bấm Tạo ngẫu nhiên để sinh mật khẩu tạm; lần đầu đăng nhập nhân viên phải tự đổi mới.",
        zoom=True,
    )
    s.click(
        role=("button", "Tạo tài khoản"),
        say="Bấm Tạo tài khoản để hoàn tất cấp tài khoản mới.",
        zoom=True,
    )
    s.click(
        role=("button", "Xong"),
        say="Chép mật khẩu tạm gửi riêng cho nhân viên rồi bấm Xong.",
        zoom=True,
    )
    s.click(
        role=("link", "Nhân viên Kho Mới (giả)"),
        say="Mở hồ sơ nhân viên vừa tạo để gán thêm vai hoặc quản lý trạng thái làm việc.",
        zoom=True,
    )
    s.click(
        role=("button", "Đổi nhóm"),
        say="Khi nhân viên kiêm thêm việc giao hàng, Chủ bấm Đổi nhóm.",
        zoom=True,
    )
    s.click(
        css="label.check-row:has(input[value='delivery_staff'])",
        say="Đánh dấu thêm nhóm Nhân viên giao; hệ thống tự động cộng dồn quyền của hai nhóm.",
        zoom=True,
    )
    s.click(
        role=("button", "Lưu nhóm"),
        say="Bấm Lưu nhóm, quyền mới áp dụng ngay mà không làm đổi chứng từ cũ.",
        zoom=True,
    )
    s.goto(
        "/permissions/",
        say="Mở mục Phân quyền để xem ma trận việc được làm giữa năm nhóm nhân sự.",
    )
    s.highlight(
        css="table th[title*='Chỉ nhóm Chủ']",
        say="Các quyền xem giá vốn, báo cáo lãi lỗ và xác nhận hoàn tiền luôn khoá riêng cho Chủ.",
        zoom=True,
    )
    s.click(
        role=("link", "Mở nhóm Nhân viên kho"),
        say="Bấm vào nhóm Nhân viên kho để kiểm soát phạm vi dữ liệu nhìn thấy của cả nhóm.",
        zoom=True,
    )
    s.scroll(
        css="[data-testid='scope-list']",
        say="Khối Phạm vi dữ liệu quy định nhóm được thấy mọi phiếu hay chỉ phiếu tạo trong ngày.",
    )
    s.highlight(
        css="[data-testid='scope-list']",
        say="Khi mở rộng mục Có dữ liệu khách, hệ thống luôn hỏi xác nhận lần hai để bảo mật.",
        zoom=True,
    )
    s.goto("/staff/", say="Quay lại Nhân sự để khoá tài khoản khi nhân viên nghỉ việc.")
    s.click(
        role=("link", "Nhân viên Kho Mới (giả)"),
        say="Mở hồ sơ nhân viên cần ngừng quyền truy cập.",
        zoom=True,
    )
    s.click(
        role=("button", "Thao tác khác"),
        say="Hệ thống không xoá tài khoản để bảo toàn lịch sử chứng từ, chỉ dùng thao tác Cho nghỉ.",
        zoom=True,
    )
    s.click(
        role=("menuitem", "Cho nghỉ"),
        say="Chọn Cho nghỉ; nếu người này còn giữ phiếu đang giao thì hệ thống sẽ chặn lại.",
        zoom=True,
    )
    s.click(
        role=("button", "Cho nghỉ"),
        say="Xác nhận Cho nghỉ để khoá đăng nhập và đăng xuất khỏi mọi thiết bị ngay lập tức.",
        zoom=True,
    )
    s.highlight(
        css="#staff-detail",
        say="Tài khoản chuyển sang Đã nghỉ, còn chứng từ cũ vẫn giữ nguyên tên người thực hiện.",
    )
