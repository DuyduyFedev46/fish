"""Kịch bản hướng dẫn nội bộ E15: Báo cáo giá vốn và lãi lỗ theo tháng và theo lô (P-10, BR-BC-01..04)."""

from __future__ import annotations

from guide_video.dsl import Session

SESSION = Session(
    code="E15",
    title="Báo cáo giá vốn và lãi lỗ",
    audience="Chủ",
    app="erp",
    device="desktop",
    login="chu_vua",  # naming: allow - username dữ liệu demo
    internal=True,
)


def steps(s) -> None:
    s.say("Chào anh chị, phần này hướng dẫn Chủ vựa xem báo cáo lãi lỗ theo kỳ tháng và đối chiếu lãi lỗ thực của từng lô.")
    s.goto(
        "/reports/",
        say="Từ menu trái, mở mục Báo cáo lãi lỗ. Màn hình này khoá riêng cho nhóm Chủ để bảo mật tuyệt đối giá vốn.",
    )
    s.wait_for(test_id="report-month")
    s.highlight(
        test_id="report-month",
        say="Chọn tháng báo cáo cần xem. Các khoản hoàn tiền và điều chỉnh được ghi vào kỳ phát sinh, không sửa ngược số liệu kỳ đã qua.",
        zoom=True,
    )
    s.highlight(
        test_id="breakdown",
        say="Khối Cấu thành lãi tổng hợp doanh thu ghi nhận lúc nhận tiền, trừ giá vốn phân bổ theo lô và khoản hoàn tiền trong kỳ.",
        zoom=True,
    )
    s.scroll(
        css="#report-batches",
        say="Cuộn xuống bảng Lãi lỗ theo lô — đây là nguồn sự thật đối chiếu hiệu quả từng chuyến hàng nhập tại cảng.",
    )
    s.click(
        css="#report-batches tbody tr:first-child button",
        say="Bấm vào mã lô đầu tiên để mở hộp chi tiết doanh thu, tổng chi phí mua cộng chi phí phụ và phần hao hụt tham khảo.",
        zoom=True,
    )
    s.wait_for(test_id="batch-detail")
    s.highlight(
        test_id="batch-detail",
        say="Hộp chi tiết lô tách riêng giá trị hao hụt kiểm kê và hàng hỏng để tham khảo, không cộng trùng hai lần vào tổng chi phí lô.",
        zoom=True,
    )
