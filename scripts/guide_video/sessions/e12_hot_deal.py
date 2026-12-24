"""Kịch bản hướng dẫn nội bộ E12: Đặt giá khuyến mãi có hạn, xem trước giá gạch và kết thúc sớm (CR-5, CR-6, BR-DM-37..44)."""

from __future__ import annotations

import datetime as dt

from guide_video.dsl import Session

SESSION = Session(
    code="E12",
    title="Đặt giá khuyến mãi và Hot deal",
    audience="Chủ",
    app="erp",
    device="desktop",
    login="chu_vua",  # naming: allow - username dữ liệu demo
    internal=True,
)


def steps(s) -> None:
    today = dt.date.today()
    start_date = today.isoformat()
    end_date = (today + dt.timedelta(days=2)).isoformat()

    s.say("Chào anh chị, phần này hướng dẫn đặt giá khuyến mãi có hạn để đưa món vào mục Hot deal và kết thúc sớm khi cần.")
    s.goto(
        "/catalog/",
        say="Mở màn Danh mục và giá để chọn mặt hàng cần chạy khuyến mãi.",
    )
    s.wait_for(text="Thêm mặt hàng")
    s.click(
        role=("link", "Cá thu"),
        say="Mở trang chi tiết món Cá thu đang có giá niêm yết ổn định.",
        zoom=True,
    )
    s.wait_for(css="section[aria-label='Giá khuyến mãi']")
    s.scroll(
        css="section[aria-label='Giá khuyến mãi']",
        say="Cuộn xuống khối Giá khuyến mãi. Kỳ khuyến mãi tách riêng nên giá niêm yết gốc của món không bị sửa.",
    )
    s.click(
        test_id="promotion-add",
        say="Bấm Đặt giá khuyến mãi để mở hộp thiết lập kỳ giảm giá có thời hạn.",
        zoom=True,
    )
    s.type(
        css="input[name='sale_price']",
        text="140000",
        say="Nhập mức Giá khuyến mãi thấp hơn giá niêm yết. Nếu thấp hơn giá vốn lô đang bán, riêng Chủ vựa sẽ thấy dòng cảnh báo.",
        zoom=True,
    )
    s.type(
        css="input[name='start_date']",
        text=start_date,
        say="Chọn Từ ngày bắt đầu áp dụng từ không giờ sáng theo giờ Việt Nam.",
        zoom=True,
    )
    s.type(
        css="input[name='end_date']",
        text=end_date,
        say="Bắt buộc chọn Tới ngày kết thúc; kỳ khuyến mãi có hiệu lực tới 23 giờ 59 phút của ngày này.",
        zoom=True,
    )
    s.highlight(
        css="[role='dialog']",
        say="Khối tóm tắt tự tính số tiền giảm, phần trăm làm tròn xuống và báo Shop sẽ hiện giá gạch khi bảy ngày liền trước đó giữ một giá niêm yết.",
        zoom=True,
    )
    s.click(
        test_id="promotion-submit",
        say="Bấm Lưu giá khuyến mãi để kích hoạt ngay kỳ giảm giá và tự gom món vào mục Hot deal trên Shop.",
        zoom=True,
    )
    s.wait_for(text="Đang chạy")
    s.highlight(
        css="section[aria-label='Giá khuyến mãi']",
        say="Bảng lịch sử ghi đầy đủ mức giảm, khoảng ngày, trạng thái Đang chạy và người tạo. Kỳ đang chạy chỉ sửa được theo hướng có lợi hơn cho khách.",
        zoom=True,
    )
    s.click(
        css="section[aria-label='Giá khuyến mãi'] button.btn.danger",
        say="Khi muốn dừng đợt giảm giá trước hạn, bấm nút Kết thúc khuyến mãi trên dòng đang chạy.",
        zoom=True,
    )
    s.wait_for(text="Kết thúc sớm khuyến mãi")
    s.click(
        css="[role='dialog'] label:has(input[value='out_of_stock'])",
        say="Bắt buộc chọn lý do kết thúc sớm như Hết hàng hoặc Lý do khác kèm ghi chú để lưu nhật ký.",
        zoom=True,
    )
    s.click(
        test_id="promotion-end-confirm",
        say="Xác nhận Kết thúc khuyến mãi. Giá bán trên Shop về lại giá niêm yết ngay, còn đơn khách đã đặt trước đó vẫn giữ giá khuyến mãi.",
        zoom=True,
    )
    s.wait_for(text="Đã kết thúc sớm")
    s.highlight(
        css="section[aria-label='Giá khuyến mãi']",
        say="Hệ thống không xoá bản ghi mà lưu trạng thái Đã kết thúc sớm cùng lý do Hết hàng để đối chiếu về sau.",
        zoom=True,
    )
