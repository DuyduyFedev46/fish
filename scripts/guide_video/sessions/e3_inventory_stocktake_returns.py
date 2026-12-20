"""Video hướng dẫn nội bộ E3: Kho & lô theo FEFO, kiểm kê thực tế và xử lý hàng hoàn (BR-LO, BR-KK, BR-HV)."""
from guide_video.dsl import Session

SESSION = Session(
    code="E3",
    title="Kho & lô, kiểm kê, hàng hoàn",
    audience="Chủ, Nhân viên kho",
    app="erp",
    device="desktop",
    login="qa_owner",
    internal=True,
)


def steps(s):
    s.say("Chào anh chị, phần này hướng dẫn quản lý lô theo hạn dùng, kiểm kê kho và duyệt hàng hoàn.")
    s.goto("/inventory/", say="Mở màn Kho và lô để theo dõi tồn kho tách riêng theo từng lô nhập.")
    s.wait_for(text="Tồn theo lô")
    s.highlight(
        css=".lt-card",
        say="Mỗi dòng hiện tồn khả dụng, số ký đang giữ chỗ cho đơn chưa trả và ngày hết hạn.",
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
        zoom=True,
    )
    s.click(
        role=("button", "Mở bán lô"),
        say="Bấm Mở bán lô sau khi kiểm đạt. Từ lúc này khách trên Shop mới thấy tồn và đặt mua được.",
        zoom=True,
    )
    s.click(
        role=("button", "Quay lại"),
        say="Đóng hộp thoại. Lưu ý lô bán hết và đã kiểm kê mới chốt được, còn lô quá hạn phải xử lý tồn.",
    )
    s.goto("/stocktake/", say="Tiếp theo, mở màn Kiểm kê để đối chiếu số ký thực tế trong kho lạnh với sổ hệ thống.")
    s.wait_for(text="Phiếu kiểm kê")
    s.click(
        role=("link", "Lập phiếu kiểm kê"),
        say="Bấm Lập phiếu kiểm kê khi bắt đầu đợt đếm kho định kỳ hoặc trước khi chốt lô.",
        zoom=True,
    )
    s.highlight(
        css="select[name='warehouse']",
        say="Chọn kho để nạp các lô còn tồn. Nếu lô nào đếm dư hơn sổ thì bắt buộc ghi rõ lý do.",
        zoom=True,
    )
    s.goto("/stocktake/", say="Quay về danh sách kiểm kê để xem một phiếu đã gửi và đang chờ cấp quản lý duyệt.")
    s.click(
        role=("link", "KK-2"),
        say="Mở phiếu KK-2 đang Chờ duyệt. Hệ thống đã chụp số tồn lúc đếm để tính sẵn mức hao hụt.",
        zoom=True,
    )
    s.click(
        role=("button", "Duyệt và điều chỉnh tồn"),
        say="Khi bấm duyệt, sổ kho sẽ cộng hoặc trừ đúng phần chênh lệch đã ghi và không sửa lại được.",
        zoom=True,
    )
    s.click(role=("button", "Quay lại"), say="Bấm Quay lại để tiếp tục sang quy trình xử lý hàng giao thất bại quay về kho.")
    s.goto("/returns/", say="Mở màn Hàng hoàn để kiểm tra các gói hàng người giao mang về sau ca giao thất bại.")
    s.wait_for(text="Phiếu hàng hoàn")
    s.click(
        role=("link", "RT-1"),
        say="Mở phiếu hàng hoàn RT-1 đang chờ duyệt để xem lô gốc và thời gian hàng rời kho lạnh.",
        zoom=True,
    )
    s.click(
        role=("button", "Tái nhập vào lô"),
        say="Tuỳ chất lượng cá và thời gian rời kho lạnh, người duyệt chọn tái nhập lô hoặc huỷ ghi lỗ.",
        zoom=True,
    )
    s.click(role=("button", "Quay lại"), say="Sau khi duyệt, mọi biến động tái nhập hay huỷ hàng đều tự ghi vào sổ nhập xuất.")
