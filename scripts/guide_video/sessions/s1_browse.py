"""Phần S1 — Xem hàng và tìm món trên Shop Cá Về (khung điện thoại khách mua online)."""

from guide_video.dsl import Session

SESSION = Session(
    code="S1",
    title="Xem hàng và tìm món",
    audience="Khách mua online",
    app="shop",
    device="mobile",
    login=None,
    internal=False,
)


def steps(s) -> None:
    s.say("Chào bạn! Hôm nay mình cùng xem cách dạo hàng, kiểm tra mức tồn và tìm món hải sản trên Shop Cá Về nhé.")

    s.highlight(
        css="section[aria-label='Danh mục']",
        say="Ngay trên trang chủ, bạn có thể chọn nhanh từng mục như Hot deal, Tươi sống, Cấp đông hoặc Ngâm tương.",
        zoom=True,
    )

    s.scroll(
        delta_y=360,
        say="Kéo xuống một chút là các món hải sản tươi và cấp đông theo lô đang mở bán kèm giá niêm yết rõ ràng.",
    )

    s.goto(
        "/shop/",
        say="Để xem đầy đủ mọi mặt hàng, mình mở mục Danh mục của cửa hàng.",
    )
    s.wait_for(text="Tất cả hải sản")

    s.highlight(
        text="Sắp hết",
        say="Trên thẻ món, Cá Về hiển thị tồn kho theo ba mức dễ hiểu. Món còn ít sẽ có nhãn Sắp hết để bạn tiện đặt sớm.",
        zoom=True,
    )

    s.highlight(
        text="Hết hàng",
        say="Món nào tạm hết sẽ gắn nhãn Hết hàng kèm nút Liên hệ chúng tôi, không hiện số ký tồn gây rối mắt.",
        zoom=True,
    )

    s.click(
        role=("link", "Tươi sống"),
        exact=True,
        say="Bấm mục cấp một Tươi sống để xem câu mô tả mục và toàn bộ món thuộc các nhóm con bên dưới.",
        zoom=True,
    )

    s.click(
        role=("link", "Cá"),
        exact=True,
        say="Tiếp theo, bấm chip nhóm con Cá để lọc riêng các món cá.",
        zoom=True,
    )

    s.click(
        css="#pc-grid-CA-THU",
        say="Mình bấm vào món Cá thu.",
        zoom=False,
    )
    s.wait_for(role=("heading", "Cá thu"))

    s.scroll(delta_y=340)

    s.highlight(
        text="Cá · Mã CA-THU",
        say="Ở đầu trang chi tiết là nhóm hàng, mã món và tên món Cá thu hiển thị rõ ràng.",
        zoom=True,
    )

    s.highlight(
        text="165.000đ",
        say="Ngay bên dưới hiện rõ giá bán theo ký và nhãn Còn hàng để bạn dễ chọn khối lượng.",
        zoom=True,
    )

    s.scroll(css="section[aria-labelledby='item-info']")

    s.highlight(
        css="section[aria-labelledby='item-info']",
        say="Trong khối Thông tin sản phẩm, bạn xem được đầy đủ quy cách đóng gói hút chân không, cách bảo quản ngăn đá và nguồn hàng từ cảng.",
        zoom=True,
    )

    s.goto(
        "/shop/",
        say="Tiếp theo, mình quay lại trang Danh mục để thử tìm nhanh một món theo tên.",
    )
    s.wait_for(label="Tìm sản phẩm")

    s.type(
        label="Tìm sản phẩm",
        text="mực",
        say="Bạn bấm vào ô tìm kiếm và gõ từ khoá như mực, gõ có dấu hay không dấu hệ thống đều hiểu.",
        zoom=True,
    )
    s.wait_for(text="Mực ống")

    s.highlight(
        css="[role='listbox']",
        say="Bảng gợi ý hiện ngay món Mực ống bên dưới để bạn chọn thẳng hoặc nhấn Enter lọc danh sách.",
        zoom=True,
    )

    s.press(
        "Enter",
        label="Tìm sản phẩm",
        say="Nhấn Enter, cửa hàng lọc ra đúng các món khớp với từ khoá bạn cần tìm.",
    )
    s.wait_for(text="Kết quả cho")

    s.highlight(
        role=("link", "Mực ống"),
        say="Vậy là bạn đã biết cách dạo danh mục, xem giá theo ký, ba mức tồn kho và tìm món trên Shop Cá Về. Hẹn gặp bạn ở phần đặt hàng tiếp theo nhé!",
        zoom=True,
    )
