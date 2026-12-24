"""Kịch bản hướng dẫn nội bộ E14: Cài trang quản lý ERP Cá Về thành ứng dụng trên máy tính và điện thoại (EI-1)."""

from __future__ import annotations

from guide_video.dsl import Session

SESSION = Session(
    code="E14",
    title="Cài ứng dụng Cá Về Quản lý (ERP)",
    audience="Mọi nhân viên",
    app="erp",
    device="desktop",
    login="ql1",  # naming: allow - username dữ liệu demo
    internal=True,
)


def steps(s) -> None:
    s.say("Chào anh chị, phần này hướng dẫn cài trang vận hành Cá Về Quản lý ra màn hình chính để mở nhanh toàn màn hình.")
    s.goto(
        "/overview/",
        say="Khi mở trang quản lý trên trình duyệt, thanh gợi ý Cài app Cá Về Quản lý hiện gọn ở ngay đầu trang.",
    )
    s.wait_for(test_id="install-prompt")
    s.highlight(
        test_id="install-prompt",
        say="Trên điện thoại thanh này hiện nút Cài đặt, còn trên máy tính hiện liên kết Xem cách cài kèm nút đóng nhớ riêng trên từng máy.",
        zoom=True,
    )
    s.click(
        css="[data-testid='install-prompt'] a[href='/install-app/'], [data-testid='install-prompt'] button:not([aria-label='Đóng gợi ý cài app'])",
        say="Bấm vào nút hướng dẫn trên thanh gợi ý để mở trang Cài app Cá Về Quản lý.",
        zoom=True,
    )
    s.wait_for(test_id="install-app-screen")
    s.highlight(
        test_id="desktop-install-note",
        say="Trên máy tính dùng Chrome hoặc Edge, anh chị bấm biểu tượng cài đặt ngay cuối thanh địa chỉ trình duyệt.",
        zoom=True,
    )
    s.highlight(
        test_id="ios-install-guide",
        say="Với nhân viên dùng iPhone qua Safari, làm theo ba bước: bấm Chia sẻ, chọn Thêm vào màn hình chính rồi bấm Thêm.",
        zoom=True,
    )
    s.click(
        role=("tab", "Android (Chrome)"),
        say="Chuyển sang thẻ Android Chrome để xem hướng dẫn cho nhân viên kho và nhân viên giao hàng dùng điện thoại Android.",
        zoom=True,
    )
    s.highlight(
        test_id="android-install-guide",
        say="Trên Android Chrome, bấm menu ba chấm góc trên phải, chọn Cài đặt ứng dụng rồi xác nhận Cài đặt để đưa biểu tượng CV Quản lý ra màn hình.",
        zoom=True,
    )
    s.click(
        role=("link", "Về trang quản lý"),
        say="Xem xong, bấm Về trang quản lý để quay lại màn hình làm việc theo đúng vai trò.",
        zoom=True,
    )
