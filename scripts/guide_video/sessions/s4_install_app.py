"""Kịch bản video hướng dẫn S4: Cài app Cá Về lên điện thoại (iPhone Safari và Android Chrome).

Quy trình (theo main 020e2f8, LD-6 + LD-7): mở trang chủ điện thoại (UA iPhone) -> thanh gợi ý đầu trang
có nút "Cài đặt" -> mở /install-app/ -> thẻ "iPhone (Safari)" (Chia sẻ -> Thêm vào MH chính -> Thêm)
-> bấm chuyển thẻ "Android (Chrome)" (menu ⋮ -> Cài đặt ứng dụng -> Cài đặt) -> Về trang chủ.
Mã nghiệp vụ: IT-1, IT-2, LD-6, LD-7, bất biến 9.
"""

from guide_video.dsl import Session

SESSION = Session(
    code="S4",
    title="Cài app Cá Về lên điện thoại",
    audience="Khách mua online",
    app="shop",
    device="mobile",
    login=None,
    internal=False,
)


def steps(s):
    if getattr(s, "config", None) is not None:
        s.page.context.add_init_script(
            "Object.defineProperty(navigator, 'userAgent', {"
            "get: () => 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) "
            "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1'"
            "});"
        )
    s.goto("/", say="Chào bạn, mình cùng xem cách cài biểu tượng Cá Về lên màn hình chính điện thoại nhé.")
    s.wait_for(css="[data-testid='install-prompt']")
    s.highlight(
        css="[data-testid='install-prompt']",
        say="Khi mở Shop trên điện thoại, đầu trang có sẵn thanh gợi ý cài app rất gọn.",
        zoom=True,
    )
    s.highlight(
        role=("button", "Đóng gợi ý cài app"),
        say="Nếu chưa cần cài ngay, bạn bấm dấu đóng để ẩn thanh này trong bảy ngày.",
        zoom=False,
    )
    s.click(
        css="[data-testid='install-prompt'] button:has-text('Cài đặt')",
        say="Muốn cài đặt, bạn bấm nút Cài đặt màu xanh để mở trang hướng dẫn chi tiết.",
        zoom=True,
    )
    s.wait_for(css="[data-testid='install-app-screen']")
    s.highlight(
        css="[data-testid='install-guide-tabs'] [role='tablist']",
        say="Trang hướng dẫn có hai thẻ riêng cho iPhone Safari và Android Chrome, tự mở đúng máy bạn.",
        zoom=True,
    )
    s.highlight(
        css="[data-testid='ios-install-guide'] > li:nth-child(1)",
        say="Trên iPhone dùng Safari, bước một là bấm nút Chia sẻ có hình mũi tên hướng lên.",
        zoom=True,
    )
    s.highlight(
        css="[data-testid='ios-install-guide'] > li:nth-child(2)",
        say="Bước hai, bạn kéo danh sách lên rồi chọn dòng Thêm vào màn hình chính.",
        zoom=True,
    )
    s.highlight(
        css="[data-testid='ios-install-guide'] > li:nth-child(3)",
        say="Bước ba, bấm chữ Thêm ở góc trên phải để biểu tượng Cá Về hiện ra ngoài màn hình.",
        zoom=True,
    )
    s.highlight(
        css="[data-testid='ios-chrome-note']",
        say="Nếu dùng Chrome trên iPhone, nút Chia sẻ nằm ngay góc trên phải của thanh địa chỉ.",
        zoom=True,
    )
    s.click(
        role=("tab", "Android (Chrome)"),
        say="Nếu dùng điện thoại Android, bạn bấm sang thẻ Android Chrome để xem ba bước tương ứng.",
        zoom=True,
    )
    s.highlight(
        css="[data-testid='android-install-guide'] > li:nth-child(1)",
        say="Bước một trên Android là bấm biểu tượng ba chấm dọc ở góc trên phải trình duyệt.",
        zoom=True,
    )
    s.highlight(
        css="[data-testid='android-install-guide'] > li:nth-child(2)",
        say="Bước hai, bạn chọn mục Cài đặt ứng dụng hoặc Thêm vào màn hình chính.",
        zoom=True,
    )
    s.highlight(
        css="[data-testid='android-install-guide'] > li:nth-child(3)",
        say="Bước ba, bấm xác nhận Cài đặt là máy tự thêm biểu tượng Cá Về mà không tốn bộ nhớ.",
        zoom=True,
    )
    s.highlight(
        css="[data-testid='android-topbar-note']",
        say="Trên Chrome Android hỗ trợ cài nhanh, bấm Cài đặt ở đầu trang sẽ bật hộp cài ngay.",
        zoom=True,
    )
    s.click(
        role=("link", "Về trang chủ"),
        say="Xem xong, mình bấm Về trang chủ để tiếp tục chọn mua hải sản như bình thường nhé.",
        zoom=True,
    )
