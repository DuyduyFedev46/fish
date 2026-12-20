"""Video hướng dẫn nội bộ E3: Kho & lô theo FEFO, kiểm kê thực tế và xử lý hàng hoàn (BR-LO, BR-KK, BR-HV)."""
from guide_video.dsl import Session

SESSION = Session(
    code="E3",
    title="Kho & lô, kiểm kê, hàng hoàn",
    audience="Chủ, Nhân viên kho",
    app="erp",
    device="desktop",
    login="chu_vua",
    internal=True,
)


def steps(s):
    s.say("Chào anh chị, phần này hướng dẫn quản lý lô theo hạn dùng, kiểm kê kho và duyệt hàng hoàn.")
    s.goto("/inventory/", say="Mở màn Kho và lô để theo dõi tồn kho tách riêng theo từng lô nhập.")
    s.wait_for(text="Tồn theo lô")
    s.highlight(
        role=("tablist", "Các phần của Kho & lô"),
        say="Mỗi lô hiện rõ tồn khả dụng, số ký đang giữ chỗ cho đơn chưa trả và ngày hết hạn.",
        zoom=True,
    )
    s.type(
        label="Tìm trong các lô đã tải",
        text="Cá thu",
        say="Khi một món có nhiều lô đang bán, hệ thống tự xuất theo FEFO: lô hết hạn sớm ra trước.",
        zoom=True,
    )
    s.click(role=("button", "Xoá tìm kiếm"), say="Xoá bộ lọc tìm kiếm để quay lại toàn bộ danh sách lô trong kho.")
    s.click(
        role=("link", "QA-LO-04"),
        say="Mở lô QA-LO-04 vừa nhập còn ở trạng thái Nháp để kiểm chất lượng trước khi đưa lên Shop.",
    )
    s.wait_for(css="section[aria-label='Vòng đời của lô']")
    s.click(
        role=("button", "Mở bán lô"),
        say="Bấm Mở bán lô để kiểm lại số ký và hạn dùng trước khi công bố lên cửa hàng.",
    )
    s.highlight(
        css="[role='dialog']",
        say="Xác nhận Mở bán lô. Lưu ý lô bán hết và đã kiểm kê mới chốt được.",
        zoom=True,
    )
    s.click(css="[role='dialog'] button.btn.primary", say="Lô đã chuyển sang Đang bán để khách trên Shop đặt mua.")
    s.goto("/stocktake/", say="Tiếp theo, mở màn Kiểm kê để đối chiếu số ký thực tế trong kho lạnh với sổ hệ thống.")
    s.wait_for(text="Phiếu kiểm kê")
    s.click(
        role=("link", "Lập phiếu kiểm kê"),
        say="Bấm Lập phiếu kiểm kê khi bắt đầu đợt đếm kho định kỳ hoặc trước khi chốt lô.",
    )
    s.select(
        css="select[name='warehouse']",
        option_label="Kho chính",
        say="Chọn Kho chính để nạp các lô còn tồn. Lô nào đếm dư hơn sổ thì bắt buộc ghi lý do.",
        zoom=True,
    )
    s.goto("/stocktake/", say="Quay về danh sách kiểm kê để duyệt một phiếu đã gửi lên cấp quản lý.")
    s.click(
        role=("link", "KK-2"),
        say="Mở phiếu KK-2 đang Chờ duyệt. Hệ thống đã chụp số tồn lúc đếm để tính sẵn mức hao hụt.",
    )
    s.wait_for(text="Số đếm từng lô")
    s.click(
        role=("button", "Duyệt và điều chỉnh tồn"),
        say="Bấm Duyệt và điều chỉnh tồn để xem tóm tắt chênh lệch trước khi ghi sổ.",
    )
    s.highlight(
        css="[role='dialog']",
        say="Khi duyệt phiếu, sổ kho cộng hoặc trừ đúng phần chênh lệch đã ghi và không sửa lại được.",
        zoom=True,
    )
    s.click(role=("button", "Duyệt phiếu"), say="Xác nhận Duyệt phiếu để hoàn tất cập nhật tồn kho.")
    s.goto("/returns/", say="Cuối cùng, mở màn Hàng hoàn để kiểm tra các gói hàng người giao mang về kho.")
    s.wait_for(text="Phiếu hàng hoàn")
    s.click(
        role=("link", "RT-1"),
        say="Mở phiếu hàng hoàn RT-1 đang chờ duyệt để xem lô gốc và thời gian hàng rời kho lạnh.",
    )
    s.wait_for(text="Thông tin hàng hoàn")
    s.click(
        role=("button", "Tái nhập vào lô"),
        say="Tuỳ chất lượng cá và thời gian rời kho lạnh, người duyệt chọn tái nhập lô hoặc huỷ ghi lỗ.",
    )
    s.highlight(
        css="[role='dialog']",
        say="Xác nhận quyết định để biến động tái nhập hay huỷ hàng tự ghi vào lịch sử của lô.",
        zoom=True,
    )
    s.click(role=("button", "Duyệt"), say="Phiếu hàng hoàn đã được duyệt và cập nhật tồn lô gốc.")
