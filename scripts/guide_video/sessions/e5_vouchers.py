"""Video hướng dẫn nội bộ E5: Tạo mã giảm giá, giới hạn lượt, xem lượt dùng và tắt mã (BR-DM-17..24)."""
import datetime as dt

from guide_video.dsl import Session

SESSION = Session(
    code="E5",
    title="Mã giảm giá",
    audience="Chủ",
    app="erp",
    device="desktop",
    login="chu_vua",
    internal=True,
)


def steps(s):
    today = dt.date.today()
    starts_at = (today - dt.timedelta(days=1)).strftime("%Y-%m-%dT08:00")
    ends_at = (today + dt.timedelta(days=30)).strftime("%Y-%m-%dT22:00")

    if hasattr(s, "config"):
        s.create_demo_order([("CA-THU", "1.5")], paid=True, voucher_code="CAVE10")

    s.say("Chào anh chị, phần này hướng dẫn tạo mã giảm giá, kiểm tra lượt dùng và tắt mã.")
    s.goto("/vouchers/", say="Mở màn Mã giảm giá. Mục này chỉ Chủ vựa hoặc nhân sự được Chủ uỷ quyền mới mở được.")
    s.wait_for(text="Tạo mã")
    s.click(
        role=("link", "Tạo mã"),
        say="Bấm Tạo mã để mở biểu mẫu thiết lập mã khuyến mãi công khai cho khách nhập ở giỏ hàng.",
    )
    s.wait_for(text="Tạo mã giảm giá")
    s.type(
        css="input[name='code']",
        text="bien15",
        say="Nhập mã khách dùng. Hệ thống tự đổi chữ in hoa và mỗi đơn chỉ áp được một mã duy nhất.",
        zoom=True,
    )
    s.type(
        css="input[name='name']",
        text="Ưu đãi mở biển Cá Về",
        say="Đặt tên chương trình nội bộ để dễ nhận biết mục đích của từng đợt khuyến mãi.",
        zoom=True,
    )
    s.type(
        css="input[name='value']",
        text="15",
        say="Nhập tỷ lệ giảm phần trăm. Hệ thống chặn trần tối đa năm mươi phần trăm để tránh đặt nhầm.",
        zoom=True,
    )
    s.type(
        css="input[name='max_discount']",
        text="40000",
        say="Với mã giảm phần trăm, bắt buộc điền mức giảm tối đa để khoá chi phí trên mỗi đơn hàng.",
        zoom=True,
    )
    s.type(
        css="input[name='min_order_amount']",
        text="150000",
        say="Đặt giá trị đơn tối thiểu được áp mã. Tổng tiền đơn sau giảm vẫn phải lớn hơn không đồng.",
        zoom=True,
    )
    s.type(
        css="input[name='total_uses']",
        text="20",
        say="Giới hạn tổng số lượt dùng. Hệ thống giữ lượt khi tạo đơn và tự nhả nếu đơn hết giờ giữ chỗ.",
        zoom=True,
    )
    if hasattr(s, "config"):
        s.page.locator("input[name='starts_at']").fill(starts_at)
    s.highlight(
        css="input[name='starts_at']",
        say="Chọn thời điểm bắt đầu có hiệu lực theo múi giờ Việt Nam.",
        zoom=True,
    )
    if hasattr(s, "config"):
        s.page.locator("input[name='ends_at']").fill(ends_at)
    s.highlight(
        css="input[name='ends_at']",
        say="Chọn thời điểm kết thúc để mã tự động hết hạn khi qua đợt ưu đãi.",
        zoom=True,
    )
    s.type(
        css="textarea[name='customer_terms']",
        text="Giảm 15%, tối đa 40.000đ cho đơn từ 150.000đ",
        say="Viết ngắn điều kiện hiển thị cho khách. Hệ thống chặn ghi số điện thoại vào ô công khai này.",
        zoom=True,
    )
    s.click(
        role=("button", "Tạo mã"),
        say="Bấm Tạo mã để lưu. Lưu ý mã đã chạy chỉ sửa được theo hướng có lợi hơn cho khách.",
    )
    s.wait_for(text="BIEN15")
    s.highlight(
        text="BIEN15",
        say="Mã BIEN15 đã hiện trong danh sách với trạng thái Đang chạy cùng bộ đếm số lượt dùng.",
        zoom=True,
    )
    s.click(
        role=("button", "Lượt dùng mã CAVE10"),
        say="Bấm nút Lượt dùng trên mã CAVE10 để đối chiếu các đơn đã giữ hoặc đã sử dụng ưu đãi.",
    )
    s.highlight(
        css="[role='dialog']",
        say="Hộp lượt dùng chỉ hiện mã đơn, mức giảm và giờ dùng, không lộ thông tin cá nhân khách.",
        zoom=True,
    )
    s.click(css="[role='dialog'] button.btn", say="Đóng bảng lượt dùng để xem thao tác tạm dừng mã.")
    s.click(
        role=("button", "Tắt mã BIEN15"),
        say="Hệ thống không xoá mã để giữ chứng từ kế toán. Muốn dừng sớm, anh chị bấm Tắt trên dòng mã.",
    )
    s.click(
        role=("radio", "Hết ngân sách"),
        say="Chọn lý do tắt mã. Khách mới không nhập được nữa, nhưng đơn đang giữ lượt vẫn hưởng mức giảm cũ.",
        zoom=True,
    )
    s.click(
        css="[role='dialog'] button.btn.primary",
        say="Xác nhận Tắt mã. Trạng thái chuyển sang Đã tắt và Chủ vựa vẫn bật lại được nếu còn hạn.",
    )
    s.wait_for(text="Đã tắt")
