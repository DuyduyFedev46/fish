"""Kịch bản hướng dẫn nội bộ E13: Quản trị nội dung Shop — trang chính sách, banner trang chủ và bài Góc bếp (BR-ND)."""

from __future__ import annotations

from guide_video.dsl import Session
from guide_video.sessions._demo_polish import polish_cms_pages

SESSION = Session(
    code="E13",
    title="Nội dung Shop: chính sách, banner và Góc bếp",
    audience="Chủ, Quản lý",
    app="erp",
    device="desktop",
    login="chu_vua",  # naming: allow - username dữ liệu demo
    internal=True,
)


def steps(s) -> None:
    polish_cms_pages(s)
    s.say("Chào anh chị, phần này hướng dẫn chỉnh sửa trang chính sách, banner trang chủ và bài viết Góc bếp ngay trong ERP.")
    s.goto(
        "/content/",
        say="Từ menu trái, mở mục Nội dung để quản lý toàn bộ trang thông tin và bài viết hiển thị trên Shop.",
    )
    s.wait_for(text="Viết bài mới")
    s.highlight(
        css="div.fb",
        say="Thanh lọc cho phép tìm nhanh theo tiêu đề hoặc lọc riêng loại Trang và loại Bài viết theo từng chuyên mục.",
        zoom=True,
    )
    s.select(
        label="Lọc theo loại",
        value="page",
        say="Chọn lọc theo loại Trang để rà các trang chính sách bắt buộc và khối nội dung trang chủ.",
        zoom=True,
    )
    s.type(
        label="Tìm bài viết hoặc trang",
        text="Chính sách thanh toán",
        say="Gõ Chính sách thanh toán để mở trang quy định thanh toán QR và quy tắc Hot deal.",
        zoom=True,
    )
    s.click(
        text="Chính sách thanh toán",
        say="Bấm vào dòng Chính sách thanh toán để mở trình soạn thảo.",
        zoom=True,
    )
    s.wait_for(text="Thông tin xuất bản")
    s.highlight(
        css="aside[aria-label='Thông tin xuất bản']",
        say="Cột phải hiện phiên bản đã đăng, đường dẫn cố định và nút mở Thiết lập bài viết. Trang bắt buộc mở bán không thể gỡ khỏi Shop.",
        zoom=True,
    )
    s.click(
        role=("button", "Thiết lập bài viết"),
        say="Bấm Thiết lập bài viết để kiểm tra vai trò trang pháp lý, vị trí chân trang và mô tả tìm kiếm.",
        zoom=True,
    )
    s.wait_for(text="Phân loại")
    s.highlight(
        text="Vai trò trang",
        say="Trang chính sách đang đăng sẽ khoá ô Vai trò trang để tránh mất đường dẫn pháp lý ở chân trang Shop.",
        zoom=True,
    )
    s.click(
        role=("button", "Viết bài"),
        say="Bấm nút quay lại màn Viết bài.",
        zoom=True,
    )
    s.goto(
        "/content/",
        say="Quay về danh sách Nội dung để xem cách cập nhật câu chữ Banner trang chủ.",
    )
    s.wait_for(text="Viết bài mới")
    s.type(
        label="Tìm bài viết hoặc trang",
        text="Banner trang chủ",
        say="Tìm trang Banner trang chủ có đường dẫn home-banner.",
        zoom=True,
    )
    s.click(
        text="Banner trang chủ",
        say="Mở trang Banner trang chủ để sửa tiêu đề khẩu hiệu, dòng phụ và nút dẫn sang danh mục mà không cần sửa mã nguồn.",
        zoom=True,
    )
    s.wait_for(text="Thông tin xuất bản")
    s.highlight(
        text="Nội dung bài viết",
        say="Trình soạn thảo hỗ trợ định dạng gọn sạch, tự quét cảnh báo nếu gõ nhầm số điện thoại khách, từ khoá giá vốn hoặc cam kết chưa kiểm chứng.",
        zoom=True,
    )
    s.goto(
        "/content/categories/",
        say="Tiếp theo, mở trang Quản lý chuyên mục để xem các nhóm bài viết của Góc bếp.",
    )
    s.wait_for(text="Thêm chuyên mục")
    s.highlight(
        css="table",
        say="Mỗi chuyên mục như Rã đông hay Món hấp hiện rõ thứ tự và số bài đang đăng; còn bài đang đăng thì hệ thống chặn ngừng dùng.",
        zoom=True,
    )
    s.click(
        css="main a.btn[href='/content/']",
        say="Quay lại danh sách Nội dung để xem một bài hướng dẫn nấu ăn trong Góc bếp.",
        zoom=True,
    )
    s.wait_for(text="Viết bài mới")
    s.select(
        label="Lọc theo loại",
        value="post",
        say="Lọc riêng loại Bài viết thuộc Góc bếp.",
        zoom=True,
    )
    s.click(
        text="Cá thu hấp gừng hành",
        say="Mở bài viết Cá thu hấp gừng hành để xem cách gắn thẻ mặt hàng trực tiếp vào bài công thức.",
        zoom=True,
    )
    s.wait_for(text="Thông tin xuất bản")
    s.click(
        role=("button", "Thao tác khác"),
        say="Khi đăng bài mới hoặc đăng bản sửa, hệ thống yêu cầu tick đủ năm mục kiểm tra và lưu trọn lịch sử phiên bản trong menu Thao tác khác.",
        zoom=True,
    )
