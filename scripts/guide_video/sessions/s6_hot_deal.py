"""Kịch bản hướng dẫn Shop S6: Xem mục Hot deal, giá gạch, phần trăm giảm và hạn áp dụng trên điện thoại (CR-7, BR-DM-34..38)."""

from __future__ import annotations

from guide_video.dsl import Session

SESSION = Session(
    code="S6",
    title="Xem mục Hot deal và giá khuyến mãi",
    audience="Khách mua online",
    app="shop",
    device="mobile",
    login=None,
    internal=False,
)


def steps(s) -> None:
    s.say("Chào bạn, mình cùng xem cách săn các món đang giảm giá trong mục Hot deal trên Shop Cá Về nhé.")
    s.goto(
        "/",
        say="Mở trang chủ Shop Cá Về trên điện thoại. Khi có món đang trong kỳ giảm giá, mục Hot deal tự động xuất hiện.",
    )
    s.highlight(
        css="nav[aria-label='Danh mục'] a[href='/shop/?deal=hot']",
        say="Trên dãy danh mục đầu trang, ô Hot deal luôn đứng vị trí đầu tiên kèm số lượng món đang giảm giá hôm nay.",
        zoom=True,
    )
    s.scroll(
        css="section[aria-labelledby='home-hot-deal']",
        say="Kéo xuống khu vực Hot deal ngay trên trang chủ để lướt nhanh các món ưu đãi nổi bật.",
    )
    s.highlight(
        css="section[aria-labelledby='home-hot-deal']",
        say="Mỗi thẻ món hiện rõ giá khuyến mãi, giá cũ gạch ngang, phần trăm giảm làm tròn xuống và thời điểm kết thúc.",
        zoom=True,
    )
    s.click(
        css="section[aria-labelledby='home-hot-deal'] a[href='/shop/?deal=hot']",
        say="Bấm Xem tất cả để mở trọn danh sách món trong mục Hot deal.",
        zoom=True,
    )
    s.wait_for(role=("heading", "Hot deal"))
    s.highlight(
        css="article:has(#pc-grid-GHE-XANH)",
        say="Các món đủ điều kiện giữ một giá niêm yết suốt bảy ngày trước đợt giảm sẽ hiện giá gạch ngang và phần trăm giảm, xếp mức giảm lớn lên trước.",
        zoom=True,
    )
    s.scroll(
        css="article:has(#pc-grid-TOM-SU-1)",
        say="Cuộn xuống cuối danh sách để xem quy tắc hiển thị với món mới đổi giá hoặc tạm hết hàng.",
    )
    s.highlight(
        css="article:has(#pc-grid-TOM-SU-1)",
        say="Món mới đổi giá niêm yết trong bảy ngày gần đây chỉ gắn nhãn Hot deal và hạn kết thúc mà không gạch giá cũ; món tạm hết xếp ở cuối kèm nút Liên hệ.",
        zoom=True,
    )
    s.click(
        css="#pc-grid-GHE-XANH",
        say="Bấm vào món Ghẹ xanh để kiểm tra thông tin giá trên trang chi tiết sản phẩm.",
        zoom=True,
    )
    s.wait_for(role=("heading", "Ghẹ xanh"))
    s.highlight(
        text="Giá Hot deal áp dụng tới",
        say="Trang chi tiết hiển thị cùng một mức giá khuyến mãi như ngoài danh mục và ghi rõ thời hạn áp dụng trước khi bạn thêm vào giỏ.",
        zoom=True,
    )
