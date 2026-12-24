"""Video hướng dẫn nội bộ E6: Danh sách đơn, giữ chỗ 15 phút, hàng chờ thanh toán và huỷ đơn có lý do (BR-BH, BR-TT, BR-HT)."""
from guide_video.dsl import Session

SESSION = Session(
    code="E6",
    title="Đơn & tiền",
    audience="Chủ, Quản lý, Nhân viên gọi xác nhận",
    app="erp",
    device="desktop",
    login="chu_vua",
    internal=True,
)


def steps(s):
    s.say("Chào anh chị, phần này hướng dẫn tra cứu đơn, xử lý tiền lệch và huỷ đơn có lý do.")
    s.goto("/orders/", say="Mở màn Đơn và tiền để theo dõi toàn bộ đơn đặt từ Shop cùng trạng thái giao nhận.")
    s.wait_for(text="Đơn hàng")
    s.highlight(
        css="div.fb",
        say="Thanh lọc giúp tìm mã đơn, lọc trạng thái và ngày đặt. Hệ thống không đưa dữ liệu khách lên đường dẫn.",
        zoom=True,
    )
    s.type(
        label="Tìm đơn hàng",
        text="QA-SO-01",
        say="Gõ mã QA-SO-01 để kiểm tra một đơn khách mới đặt đang chờ chuyển khoản.",
        zoom=True,
    )
    s.click(
        role=("link", "QA-SO-01"),
        say="Bấm vào mã đơn để mở trang chi tiết, xem dòng thời gian và lô hàng đang giữ chỗ.",
    )
    s.wait_for(text="Hàng & phân bổ lô")
    s.highlight(
        css="section[aria-label='Tóm tắt đơn']",
        say="Đơn mới được giữ chỗ mười lăm phút. Quá giờ chưa nhận tiền, hệ thống tự huỷ và nhả hàng về kho.",
        zoom=True,
    )
    s.highlight(
        css="section[aria-label='Hàng & phân bổ lô']",
        say="Lô xuất theo FEFO được chốt ngay lúc tạo đơn, không chọn lại khi trả tiền để chuẩn giá vốn.",
        zoom=False,
    )
    s.goto("/orders/")
    s.wait_for(text="Đơn hàng")
    s.click(
        role=("tab", "Hàng chờ thanh toán"),
        say="Chuyển sang thẻ Hàng chờ thanh toán để rà các giao dịch ngân hàng về lệch với đơn.",
        zoom=True,
    )
    s.wait_for(text="Khoản tiền lệch")
    s.highlight(
        css="div.fb",
        say="Bảng gom các khoản chuyển thiếu, chuyển thừa, sai mã đơn hoặc tiền về sau khi đơn tự huỷ.",
        zoom=True,
    )
    s.click(
        role=("link", "QA-TXN-90-UNMATCHED"),
        say="Mở một giao dịch không khớp đơn để đối chiếu sao kê và xử lý thủ công.",
    )
    s.wait_for(text="Gắn vào đơn")
    s.highlight(
        role=("button", "Gắn vào đơn"),
        say="Chủ vựa có thể gắn khoản tiền vào đơn giữ chỗ hoặc mở menu phụ để lập phiếu hoàn.",
        zoom=True,
    )
    s.goto("/orders/payments/")
    s.wait_for(text="Khoản tiền lệch")
    s.click(
        role=("tab", "Đơn hàng"),
        say="Chuyển về thẻ Đơn hàng để xem quy trình huỷ một đơn đã thanh toán.",
        zoom=True,
    )
    s.type(
        label="Tìm đơn hàng",
        text="QA-SO-04",
        say="Tìm đơn QA-SO-04 đã nhận đủ tiền nhưng chưa bàn giao cho người đi giao.",
        zoom=True,
    )
    s.click(
        role=("link", "QA-SO-04"),
        say="Mở chi tiết đơn. Lưu ý đơn đang trên đường giao phải báo giao thất bại trước rồi mới huỷ được.",
    )
    s.wait_for(text="Huỷ đơn")
    s.click(
        role=("button", "Huỷ đơn"),
        say="Hệ thống không xoá chứng từ. Bấm Huỷ đơn sẽ mở quy trình hai bước bắt buộc chọn lý do rõ ràng.",
    )
    s.select(
        css="select[name='reason_code']",
        value="CUSTOMER_CHANGED_MIND",
        say="Chọn lý do Khách đổi ý từ danh sách quy chuẩn.",
        zoom=True,
    )
    s.type(
        css="textarea[name='note']",
        text="Khách hẹn dời lịch nhận sang cuối tuần",
        say="Ghi ngắn nguyên nhân để lưu vào lịch sử đơn. Tuyệt đối không gõ số điện thoại hay tài khoản.",
        zoom=True,
    )
    s.click(css="[role='dialog'] button.btn.primary", say="Bấm Tiếp tục sang bước xác nhận hậu quả trước khi huỷ.")
    s.click(
        css="[role='dialog'] button.btn.danger",
        say="Xác nhận Huỷ đơn. Hàng tự về đúng lô gốc và màn hình nhắc lập phiếu hoàn tiền ngay.",
    )
    s.wait_for(text="Lập phiếu hoàn tiền")
