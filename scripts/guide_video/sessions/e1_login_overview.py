"""Video hướng dẫn nội bộ E1: Đăng nhập, menu theo vai, Tổng quan và Tài khoản của tôi (BR-PQ)."""
from guide_video.dsl import Session

SESSION = Session(
    code="E1",
    title="Đăng nhập và Tổng quan",
    audience="Mọi nhân viên",
    app="erp",
    device="desktop",
    login="qa_manager",
    internal=True,
)


def steps(s):
    s.say("Chào anh chị, hôm nay anh chị cùng làm quen màn vận hành nội bộ Cá Về.")
    s.goto("/overview/", say="Sau khi đăng nhập, hệ thống mở ngay trang chính tương ứng với vai trò được giao.")
    s.wait_for(text="Đơn chờ xử lý")
    s.highlight(
        css="#rail-left-nav",
        say="Menu trái tự lọc theo quyền của từng nhóm nhân sự để tránh bấm nhầm việc bộ phận khác.",
        zoom=True,
    )
    s.click(
        css="[data-testid='sidebar-toggle']",
        say="Khi xem bảng nhiều cột, anh chị bấm nút thu gọn menu để mở rộng vùng làm việc.",
        zoom=True,
    )
    s.click(
        css="[data-testid='sidebar-toggle']",
        say="Bấm lại nút này bất cứ lúc nào để hiện đầy đủ tên các mục trên menu.",
        zoom=True,
    )
    s.click(
        css="button.search-trigger",
        say="Ô tìm màn hình góc trên giúp nhảy nhanh tới mục cần làm hoặc tra thẳng mã chứng từ.",
        zoom=True,
    )
    s.type(
        css="input[name='cmd']",
        text="Kho",
        say="Gõ tên màn hình để lọc ngay tại máy. Hệ thống không lưu từ khoá để bảo vệ dữ liệu.",
        zoom=True,
    )
    s.click(css="button.cmd-scrim", say="Bấm ra ngoài hoặc nhấn phím thoát để đóng hộp tìm nhanh.")
    s.highlight(
        css=".kpis",
        say="Dải số liệu đầu trang tóm tắt doanh thu hôm nay, đơn chờ xử lý và số lô cận hạn.",
        zoom=True,
    )
    s.highlight(
        text="Cần chú ý",
        say="Khối Cần chú ý gom việc quá hạn và lô cận hạn để anh chị ưu tiên xử lý.",
        zoom=True,
    )
    s.highlight(
        text="Đơn hàng gần đây",
        say="Bảng đơn gần đây che tên khách và đếm ngược giờ giữ chỗ để theo dõi đơn chưa thanh toán.",
        zoom=True,
    )
    s.highlight(
        text="Xếp theo hạn dùng sớm nhất",
        say="Bảng tồn kho xếp lô hết hạn sớm lên đầu theo nguyên tắc FEFO để xuất đúng thứ tự.",
        zoom=True,
    )
    s.click(
        css="button.avatar-btn",
        say="Để xem quyền cá nhân hoặc đổi mật khẩu, anh chị bấm biểu tượng tài khoản góc phải trên.",
        zoom=True,
    )
    s.click(
        role=("menuitem", "Tài khoản của tôi"),
        say="Chọn Tài khoản của tôi để kiểm tra nhóm vai trò và phạm vi dữ liệu được cấp.",
        zoom=True,
    )
    s.wait_for(text="Việc bạn được làm")
    s.highlight(
        css="[data-testid='data-scopes']",
        say="Khối phạm vi dữ liệu ghi rõ anh chị được xem những đơn, phiếu giao và khách hàng nào.",
        zoom=True,
    )
    s.scroll(
        css="[data-row='password']",
        say="Cuộn xuống phần Bảo mật và đăng nhập để quản lý phiên làm việc trên thiết bị này.",
    )
    s.click(
        role=("button", "Đổi mật khẩu"),
        say="Bấm Đổi mật khẩu khi nhận tài khoản mới hoặc khi cần thay mật khẩu định kỳ.",
        zoom=True,
    )
    s.highlight(
        css="form[aria-label='Đổi mật khẩu']",
        say="Mỗi tài khoản chỉ giữ một phiên. Đổi mật khẩu xong thì mọi máy khác sẽ tự đăng xuất.",
        zoom=True,
    )
    s.click(role=("button", "Huỷ"), say="Bấm Huỷ nếu chưa cần lưu mật khẩu mới.")
    s.click(
        css="[data-row='logout'] button",
        say="Cuối ca hoặc khi rời máy dùng chung, anh chị bấm Đăng xuất để khoá phiên làm việc.",
        zoom=True,
    )
    s.wait_for(text="Đăng nhập vận hành")
    s.highlight(
        css="main.login form.card",
        say="Tại màn đăng nhập, anh chị nhập tài khoản và mật khẩu. Quên mật khẩu thì nhờ Chủ vựa đặt lại.",
        zoom=True,
    )
