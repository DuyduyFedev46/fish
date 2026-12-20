"""Kịch bản video hướng dẫn E9 — Hoàn tiền chờ chuyển (ERP nội bộ)."""

from guide_video.dsl import Session

SESSION = Session(
    code="E9",
    title="Hoàn tiền chờ chuyển",
    audience="Chủ, Quản lý",
    app="erp",
    device="desktop",
    login="qa_owner",
    internal=True,
)


def steps(s):
    s.say("Chào anh chị, phần này hướng dẫn theo dõi và xác nhận hoàn tiền cho đơn đã trả tiền.")
    s.goto("/orders/", say="Từ menu Bán hàng bên trái, anh chị mở mục Đơn & tiền.")
    s.wait_for(text="QA-SO-10")
    s.type(
        label="Tìm đơn hàng",
        text="QA-SO-10",
        say="Tìm đơn đã thanh toán nhưng khách đổi ý báo huỷ trước khi giao.",
        zoom=True,
    )
    s.click(
        role=("link", "QA-SO-10"),
        say="Bấm mở trang chi tiết đơn đã huỷ.",
        zoom=True,
    )
    s.wait_for(text="Thông tin đơn")
    s.highlight(
        text="Ghi chú huỷ",
        say="Hệ thống không bao giờ xoá chứng từ mà giữ nguyên đơn ở trạng thái Đã huỷ kèm lý do.",
        zoom=True,
    )
    s.scroll(
        role=("region", "Hoàn tiền"),
        say="Khi lập phiếu hoàn tiền từ đơn huỷ, tiền chưa tự rời tài khoản mà chờ Chủ chuyển khoản.",
    )
    s.highlight(
        role=("region", "Hoàn tiền"),
        say="Khối Hoàn tiền dưới cuối đơn cho biết phiếu đang ở trạng thái Chờ hoàn tiền.",
        zoom=True,
    )
    s.click(
        css="main header a[href='/orders/']",
        say="Quay về Đơn & tiền để mở hàng đợi hoàn tiền tập trung.",
        zoom=True,
    )
    s.click(
        role=("tab", "Phiếu hoàn tiền"),
        say="Chuyển sang thẻ Phiếu hoàn tiền để gom mọi khoản đang chờ Chủ chuyển trả khách.",
        zoom=True,
    )
    s.wait_for(text="Chờ hoàn tiền")
    s.highlight(
        css=".fb",
        say="Mặc định danh sách lọc sẵn cả phiếu Chờ hoàn tiền và Hoàn thất bại để không bỏ sót.",
        zoom=True,
    )
    s.type(
        label="Tìm phiếu hoàn tiền",
        text="QA-SO-10",
        say="Lọc theo mã đơn để tìm đúng phiếu hoàn tiền vừa đối chiếu.",
        zoom=True,
    )
    s.click(
        text="QA-SO-10",
        say="Bấm vào dòng phiếu để mở trang chi tiết hoàn tiền.",
        zoom=True,
    )
    s.wait_for(text="Xác nhận đã hoàn tiền")
    s.highlight(
        role=("button", "Xác nhận đã hoàn tiền"),
        say="Quản lý xem được danh sách để theo dõi, nhưng chỉ Chủ mới có quyền xác nhận tiền rời túi.",
        zoom=True,
    )
    s.click(
        role=("button", "Thao tác khác"),
        say="Nếu chuyển khoản bị trả lại, Chủ mở Thao tác khác để Báo chuyển thất bại rồi chuyển lại sau.",
        zoom=True,
    )
    s.click(
        role=("button", "Xác nhận đã hoàn tiền"),
        say="Sau khi chuyển khoản thành công trên ngân hàng, Chủ bấm Xác nhận đã hoàn tiền.",
        zoom=True,
    )
    s.wait_for(text="Mã giao dịch chuyển khoản hoàn")
    s.type(
        label="Mã giao dịch chuyển khoản hoàn",
        text="HT-261220-01",
        say="Nhập mã giao dịch ngân hàng để đối chiếu sao kê; hệ thống không lưu số tài khoản của khách.",
        zoom=True,
    )
    s.click(
        role=("button", "Xác nhận đã hoàn 200.000 đ"),
        say="Bấm xác nhận hoàn tất khoản tiền đã chuyển trả cho khách.",
        zoom=True,
    )
    s.wait_for(text="HT-261220-01")
    s.highlight(
        css="#refund-detail",
        say="Phiếu chuyển sang Đã hoàn tiền, lưu vết vào nhật ký hoạt động và không thể đảo ngược.",
    )
