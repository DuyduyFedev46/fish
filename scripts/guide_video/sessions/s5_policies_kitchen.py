"""Kịch bản video hướng dẫn S5: Chính sách, Góc bếp và liên hệ trên Shop Cá Về.

Quy trình: chân trang pháp lý -> mở nhóm Chính sách -> Đổi trả và hoàn tiền -> Giao hàng -> Quyền riêng tư
-> mở Góc bếp -> lọc chuyên mục -> đọc công thức và thêm món vào giỏ -> trang Liên hệ và Nhắn Zalo.
Mã nghiệp vụ: BR-ND-03/09/18, BR-BH-23/30, bất biến 1 và 9.
"""

from guide_video.dsl import Session
from guide_video.sessions._demo_polish import polish_cms_pages

SESSION = Session(
    code="S5",
    title="Chính sách, Góc bếp, liên hệ",
    audience="Khách mua online",
    app="shop",
    device="mobile",
    login=None,
    internal=False,
)


def steps(s):
    polish_cms_pages(s)
    s.goto("/", say="Chào bạn, mình cùng xem các chính sách mua hàng, Góc bếp và cách liên hệ Cá Về nhé.")
    s.scroll(
        css="footer",
        say="Cuối mọi trang đều có thông tin hộ kinh doanh, mã số thuế và địa chỉ minh bạch.",
    )
    s.click(
        css="footer summary:has-text('Chính sách')",
        say="Trên điện thoại, bạn bấm mở nhóm Chính sách để tra cứu quy định trước khi mua.",
        zoom=True,
    )
    s.click(
        role=("link", "Chính sách đổi trả và hoàn tiền"),
        say="Mình xem Chính sách đổi trả và hoàn tiền để biết quyền lợi khi nhận hàng.",
        zoom=True,
    )
    s.wait_for(text="Chính sách đổi trả và hoàn tiền")
    s.click(
        role=("link", "Xử lý tiền đã chuyển khi đơn huỷ"),
        say="Đầu trang có mục lục. Bấm vào là cuộn ngay tới quy định hoàn tiền khi đơn huỷ.",
        zoom=True,
    )
    s.highlight(
        css="article li:has-text('không bao giờ')",
        say="Cá Về hoàn tiền qua chuyển khoản và không bao giờ hỏi mã OTP hay mật khẩu của bạn.",
        zoom=True,
    )
    s.click(
        css="nav:has(h2:has-text('Các chính sách')) a[href*='slug=giao-hang']",  # naming: allow - slug trang CMS tiếng Việt là dữ liệu
        say="Cuối bài có danh sách Các chính sách. Mình chuyển sang xem Chính sách giao hàng.",
        zoom=True,
    )
    s.highlight(
        css="article h2:has-text('3. Giá đã gồm giao hàng')",
        say="Trang này giải thích rõ khu vực giao tại Phan Thiết và giá đã gồm giao hàng.",
        zoom=True,
    )
    s.click(
        css="nav:has(h2:has-text('Các chính sách')) a[href*='slug=quyen-rieng-tu']",  # naming: allow - slug trang CMS tiếng Việt là dữ liệu
        say="Tiếp theo, mình mở Chính sách quyền riêng tư để xem cách Cá Về bảo vệ dữ liệu.",
        zoom=True,
    )
    s.click(
        role=("link", "Lưu trên trình duyệt của bạn"),
        say="Mục năm nêu rõ thông tin nào chỉ lưu trên máy bạn và cách yêu cầu ẩn danh dữ liệu.",
        zoom=True,
    )
    s.click(
        css="footer summary:has-text('Về Cá Về')",
        say="Muốn xem mẹo sơ chế và nấu hải sản cấp đông, bạn mở mục Về Cá Về ở chân trang.",
        zoom=True,
    )
    s.click(
        css="footer details[open] a[href='/blog/']",
        say="Bấm vào Góc bếp để xem các bài hướng dẫn rã đông và nấu ăn.",
        zoom=True,
    )
    s.click(
        css="nav[aria-label='Chuyên mục'] a:has-text('Món hấp')",
        say="Bạn bấm chọn chuyên mục Món hấp để lọc nhanh các món nhẹ cho bữa tối.",
        zoom=True,
    )
    s.click(
        role=("link", "Cá thu hấp gừng hành"),
        say="Mình mở bài Cá thu hấp gừng hành để xem nguyên liệu và các bước chế biến.",
        zoom=True,
    )
    s.click(
        role=("button", "Thêm 0,5 kg Cá thu vào giỏ"),
        say="Cuối bài có thẻ món lấy giá trực tiếp từ cửa hàng, bấm thêm ngay vào giỏ rất tiện.",
        zoom=True,
    )
    s.goto(
        "/pages/?slug=lien-he",  # naming: allow - slug trang CMS tiếng Việt là dữ liệu
        say="Khi cần hỗ trợ đơn hàng, bạn mở trang Liên hệ để xem hotline, Zalo và địa chỉ vựa.",
    )
    s.highlight(
        css="main a[href*='zalo.me']",
        say="Bạn gọi hotline hoặc bấm Nhắn Zalo kèm mã đơn để nhân viên Cá Về hỗ trợ ngay nhé.",
        zoom=True,
    )
