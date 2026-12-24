"""Kịch bản video hướng dẫn S3: Tra cứu đơn và thanh toán tiếp trên Shop Cá Về.

Quy trình: mở trang Đơn hàng -> tra cứu bằng mã đơn + SĐT -> xem tiến độ 5 bước (ẩn người nhận)
-> tra lại đơn đang chờ thanh toán -> bấm Thanh toán mở lại cổng mã QR.
Mã nghiệp vụ: BR-BH-03/04/25/26, BR-TT-01/12, S7, bất biến 9.
"""

from guide_video.dsl import Session

SESSION = Session(
    code="S3",
    title="Tra cứu đơn",
    audience="Khách mua online",
    app="shop",
    device="mobile",
    login=None,
    internal=False,
)


def steps(s):
    s.goto("/", say="Chào bạn, mình cùng xem cách tra cứu trạng thái đơn và thanh toán tiếp trên Shop Cá Về nhé.")
    s.click(
        role=("link", "Đơn hàng"),
        say="Ở thanh điều hướng dưới cùng, bạn bấm mục Đơn hàng để mở trang tra cứu.",
        zoom=True,
    )
    s.wait_for(css="#lookup-code")
    s.type(
        css="#lookup-code",
        text="QA-SO-05",
        say="Bạn nhập mã đơn hàng đã lưu lúc đặt vào ô Mã đơn.",
        zoom=True,
    )
    s.type(
        css="#lookup-phone",
        text="0900000005",
        say="Nhập tiếp đúng số điện thoại lúc đặt đơn để hệ thống xác minh chính chủ.",
        zoom=True,
    )
    s.click(
        role=("button", "Tra cứu"),
        say="Bấm Tra cứu. Số điện thoại được gửi ẩn, không lộ lên thanh địa chỉ trình duyệt.",
        zoom=True,
    )
    s.wait_for(text="QA-SO-05")
    s.highlight(
        css="#order-status-title",
        say="Trang đơn hiện rõ tiến độ năm bước, từ lúc đặt tới khi giao tận nhà.",
        zoom=True,
    )
    s.highlight(
        css="main div:has(> h1)",
        say="Đầu trang đơn công khai chỉ hiện mã đơn và nút Sao chép mã đơn; toàn bộ tên, số điện thoại và địa chỉ người nhận đều được ẩn để bảo mật.",
        zoom=True,
    )
    s.scroll(
        css="#order-lines-title",
        say="Kéo xuống dưới, bạn kiểm tra lại danh sách món và số tiền đã thanh toán.",
    )
    s.goto(
        "/shop/orders/",
        say="Nếu lúc đặt bạn lỡ đóng màn mã QR, hãy mở lại trang Tra cứu đơn này.",
    )
    s.wait_for(css="#lookup-code")
    s.type(
        css="#lookup-code",
        text="QA-SO-01",
        say="Mình nhập mã của đơn đang còn trong thời gian giữ hàng.",
        zoom=True,
    )
    s.type(
        css="#lookup-phone",
        text="0900000001",
        say="Điền lại số điện thoại đặt hàng rồi bấm Tra cứu để mở tiếp đơn cũ.",
        zoom=True,
    )
    s.click(
        role=("button", "Tra cứu"),
        say="Hệ thống mở lại đúng đơn đang giữ hàng mà không tạo thêm đơn trùng.",
        zoom=True,
    )
    s.wait_for(text="Cần thanh toán")
    s.highlight(
        text="Chuyển khoản ngân hàng (quét mã QR)",
        say="Trong ba mươi phút giữ hàng, bạn thanh toán tiếp bất cứ lúc nào. Quá hạn đơn sẽ tự huỷ.",
        zoom=True,
    )
    s.click(
        role=("button", "Thanh toán"),
        say="Bấm Thanh toán để quay lại trang mã QR và hoàn tất chuyển khoản cho đơn.",
        zoom=True,
    )
    s.highlight(
        text="Quét mã QR ngân hàng",
        say="Màn hình mã QR hiện lại ngay để bạn quét chuyển khoản và hoàn tất đơn hàng.",
        zoom=True,
    )
