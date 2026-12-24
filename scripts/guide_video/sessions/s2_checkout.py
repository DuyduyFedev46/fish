"""Kịch bản video hướng dẫn S2: Đặt hàng và thanh toán trên Shop Cá Về.

Quy trình: thêm món theo bước 0,5 kg -> kiểm tra giỏ -> áp mã giảm giá -> điền người nhận
và địa chỉ theo danh mục -> tuỳ chọn nhớ người nhận trên máy -> đồng ý chính sách -> đặt hàng mở cổng QR.
Mã nghiệp vụ: BR-BH-03/05/17/22/27/29/30, BR-DM-17..24, BR-TT-01, RC-1, bất biến 1 và 9.
"""

from guide_video.dsl import Session
from guide_video.sessions._demo_polish import polish_cms_pages

SESSION = Session(
    code="S2",
    title="Đặt hàng và thanh toán",
    audience="Khách mua online",
    app="shop",
    device="mobile",
    login=None,
    internal=False,
)


def steps(s):
    polish_cms_pages(s)
    s.goto("/shop/", say="Chào bạn, mình cùng đặt thử một đơn hải sản và thanh toán trên Shop Cá Về nhé.")
    s.click(
        role=("button", "Thêm 0,5 kg Cá thu vào giỏ"),
        say="Mỗi món lẻ bán từ nửa ký để vừa bữa ăn. Mình thêm nửa ký cá thu vào giỏ.",
        zoom=True,
    )
    s.click(
        role=("button", "Thêm 0,5 kg Cá thu"),
        say="Muốn mua tròn một ký, bạn bấm dấu cộng để tăng thêm từng bước nửa ký.",
        zoom=True,
    )
    s.click(
        role=("button", "Thêm 0,5 kg Ghẹ xanh vào giỏ"),
        say="Mình chọn thêm nửa ký ghẹ xanh nữa cho đủ món bữa tối.",
        zoom=True,
    )
    s.click(
        css="a[href='/shop/cart/']:has-text('Xem giỏ')",
        say="Thanh dưới cùng hiện sẵn số món và tạm tính. Mình bấm Xem giỏ để kiểm tra lại.",
        zoom=True,
    )
    s.highlight(
        text="Mua tối thiểu 0,5 kg mỗi món.",
        say="Lưu ý là hàng trong giỏ chưa được giữ chỗ. Đặt đơn xong kho mới giữ hàng cho bạn.",
        zoom=True,
    )
    s.highlight(
        text="Đã gồm giao hàng. Bạn trả một lần, không trả thêm khi nhận hàng.",
        say="Giá hiển thị đã gồm giao hàng tại Phan Thiết. Bạn trả một lần, không tốn thêm tiền mặt.",
        zoom=True,
    )
    s.click(
        role=("button", "Nhập mã"),
        say="Nếu có mã khuyến mãi, bạn bấm Nhập mã. Mỗi đơn dùng một mã có lợi nhất.",
        zoom=True,
    )
    s.type(
        css="dialog[open] input[type='text']",
        text="CAVE10",
        say="Mình gõ mã giảm giá công khai vào ô để hệ thống kiểm điều kiện đơn.",
        zoom=True,
    )
    s.click(
        css="dialog[open] button:has-text('Áp dụng')",
        say="Bấm Áp dụng, máy chủ tính ngay số tiền được giảm vào tổng đơn hàng.",
        zoom=True,
    )
    s.click(
        role=("button", "Tiếp tục: nhập thông tin nhận hàng"),
        say="Kiểm tra số lượng xong, mình bấm Tiếp tục để điền thông tin người nhận.",
        zoom=True,
    )
    s.type(
        css="#f-name",
        text="Lê Thị Mẫu",
        say="Bạn nhập họ tên người nhận. Shop không bắt tạo tài khoản nên đặt rất nhanh.",
        zoom=True,
    )
    s.type(
        css="#f-phone",
        text="0900000001",
        say="Nhập đúng số điện thoại nhận hàng để nhân viên gọi giao và dùng tra cứu đơn sau này.",
        zoom=True,
    )
    s.click(
        css="#f-addr-province",
        say="Phần địa chỉ hỗ trợ cả danh mục mới lẫn kiểu cũ trước sắp xếp để bạn dễ chọn.",
        zoom=True,
    )
    s.type(
        css="dialog[open] input[role='combobox']",
        text="Lam Dong",  # naming: allow - từ khoá tìm địa giới không dấu trên giao diện
        say="Ô tìm hỗ trợ gõ không dấu, giúp bạn lọc nhanh tên tỉnh thành.",
        zoom=True,
    )
    s.click(
        css="dialog[open] [role='option']:has-text('Lâm Đồng')",
        say="Mình chọn Tỉnh Lâm Đồng trong danh sách kết quả.",
        zoom=True,
    )
    if getattr(s, "config", None) is not None:
        s.page.evaluate(
            """() => {
              const el = document.querySelector('#f-addr-province') || document.querySelector('#f-addr-ward');
              if (el) {
                const card = el.closest('section, fieldset, div');
                const anchor = el;
                const top = anchor.getBoundingClientRect().top + window.scrollY - 90;
                window.scrollTo({ top: Math.max(0, top), behavior: 'instant' });
              }
            }"""
        )
        s.page.wait_for_timeout(140)
    s.click(
        css="#f-addr-ward",
        say="Tiếp theo, mình mở danh sách Phường xã thuộc tỉnh vừa chọn.",
        zoom=True,
    )
    s.type(
        css="dialog[open] input[role='combobox']",
        text="Phan Thiet",  # naming: allow - từ khoá tìm địa giới không dấu trên giao diện
        say="Gõ nhanh tên phường không dấu rồi chọn Phường Phan Thiết.",
        zoom=True,
    )
    s.click(
        css="dialog[open] [role='option']:has-text('Phường Phan Thiết')",
        say="Chọn đúng phường giúp kho xếp tuyến giao hàng nhanh và chuẩn hơn.",
        zoom=True,
    )
    s.type(
        css="#f-addr",
        text="1 Đường Thử, Phường Mẫu",
        say="Bạn ghi rõ số nhà, tên đường hoặc hẻm để người giao dễ tìm.",
        zoom=True,
    )
    s.click(
        css="label[for='f-remember-recipient']",
        say="Dùng máy cá nhân thì bạn có thể tick nhớ người nhận ngay trên trình duyệt cho lần sau.",
        zoom=True,
    )
    if getattr(s, "config", None) is not None:
        s.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        s.page.wait_for_timeout(250)
    s.highlight(
        css="label[for='f-pay-qr']",
        say="Shop nhận chuyển khoản quét mã QR để đơn tự xác nhận ngay khi tiền về đủ.",
        zoom=True,
    )
    s.check(
        css="#f-consent",
        say="Bạn đọc và chủ động tick đồng ý Chính sách quyền riêng tư trước khi gửi đơn.",
        zoom=False,
    )
    s.click(
        role=("button", "Đặt hàng"),
        say="Bấm Đặt hàng, hệ thống chốt lô hạn sớm ra trước, giữ hàng ba mươi phút và mở mã QR.",
        zoom=True,
    )
    s.highlight(
        text="Quét mã QR ngân hàng",
        say="Trang thanh toán hiện mã QR. Bạn mở ứng dụng ngân hàng quét đúng số tiền là hoàn tất.",
        zoom=True,
    )
