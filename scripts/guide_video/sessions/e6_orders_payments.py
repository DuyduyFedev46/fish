"""Video hướng dẫn nội bộ E6: Danh sách đơn, giữ chỗ 30 phút, tạm ngưng nhận đơn, đơn chuyển thiếu được giữ và huỷ đơn có lý do (BR-BH, BR-TT, BR-HT)."""
import datetime as dt
from decimal import Decimal
import os
import subprocess
import uuid

from guide_video.dsl import Session
from guide_video.stack import api_request, backend_env, shared_backend_python

SESSION = Session(
    code="E6",
    title="Đơn & tiền",
    audience="Chủ, Quản lý, Nhân viên gọi xác nhận",
    app="erp",
    device="desktop",
    login="chu_vua",
    internal=True,
)


def steps(s):
    s.say("Chào anh chị, phần này hướng dẫn tra cứu đơn, xử lý tiền lệch và huỷ đơn có lý do.")
    s.goto("/orders/", say="Mở màn Đơn và tiền để theo dõi toàn bộ đơn đặt từ Shop cùng trạng thái giao nhận.")
    s.wait_for(text="Đơn hàng")
    s.highlight(
        css="div.fb",
        say="Thanh lọc giúp tìm mã đơn, lọc trạng thái và ngày đặt. Hệ thống không đưa dữ liệu khách lên đường dẫn.",
        zoom=True,
    )
    s.type(
        label="Tìm đơn hàng",
        text="QA-SO-01",
        say="Gõ mã QA-SO-01 để kiểm tra một đơn khách mới đặt đang chờ chuyển khoản.",
        zoom=True,
    )
    s.click(
        role=("link", "QA-SO-01"),
        say="Bấm vào mã đơn để mở trang chi tiết, xem dòng thời gian và lô hàng đang giữ chỗ.",
    )
    s.wait_for(text="Hàng & phân bổ lô")
    s.highlight(
        css="section[aria-label='Tóm tắt đơn']",
        say="Đơn mới được giữ chỗ ba mươi phút. Quá giờ mà chưa nhận khoản tiền nào, hệ thống tự huỷ và nhả hàng về kho.",
        zoom=True,
    )
    s.highlight(
        css="section[aria-label='Hàng & phân bổ lô']",
        say="Lô xuất theo FEFO được chốt ngay lúc tạo đơn, không chọn lại khi trả tiền để chuẩn giá vốn.",
        zoom=False,
    )
    s.goto("/orders/")
    s.wait_for(text="Đơn hàng")
    s.click(
        role=("tab", "Hàng chờ thanh toán"),
        say="Chuyển sang thẻ Hàng chờ thanh toán để rà các giao dịch ngân hàng về lệch với đơn.",
        zoom=True,
    )
    s.wait_for(text="Khoản tiền lệch")
    s.highlight(
        css="div.fb",
        say="Bảng gom các khoản chuyển thiếu, chuyển thừa, sai mã đơn hoặc tiền về sau khi đơn tự huỷ.",
        zoom=True,
    )
    s.click(
        role=("link", "QA-TXN-90-UNMATCHED"),
        say="Mở một giao dịch không khớp đơn để đối chiếu sao kê và xử lý thủ công.",
    )
    s.wait_for(text="Gắn vào đơn")
    s.highlight(
        role=("button", "Gắn vào đơn"),
        say="Chủ vựa có thể gắn khoản tiền vào đơn giữ chỗ hoặc mở menu phụ để lập phiếu hoàn.",
        zoom=True,
    )
    s.goto("/orders/payments/")
    s.wait_for(text="Khoản tiền lệch")
    s.click(
        role=("tab", "Đơn hàng"),
        say="Chuyển về thẻ Đơn hàng để xem quy trình huỷ một đơn đã thanh toán.",
        zoom=True,
    )
    s.type(
        label="Tìm đơn hàng",
        text="QA-SO-04",
        say="Tìm đơn QA-SO-04 đã nhận đủ tiền nhưng chưa bàn giao cho người đi giao.",
        zoom=True,
    )
    s.click(
        role=("link", "QA-SO-04"),
        say="Mở chi tiết đơn. Lưu ý đơn đang trên đường giao phải báo giao thất bại trước rồi mới huỷ được.",
    )
    s.wait_for(text="Huỷ đơn")
    s.click(
        role=("button", "Huỷ đơn"),
        say="Hệ thống không xoá chứng từ. Bấm Huỷ đơn sẽ mở quy trình hai bước bắt buộc chọn lý do rõ ràng.",
    )
    s.select(
        css="select[name='reason_code']",
        value="CUSTOMER_CHANGED_MIND",
        say="Chọn lý do Khách đổi ý từ danh sách quy chuẩn.",
        zoom=True,
    )
    s.type(
        css="textarea[name='note']",
        text="Khách hẹn dời lịch nhận sang cuối tuần",
        say="Ghi ngắn nguyên nhân để lưu vào lịch sử đơn. Tuyệt đối không gõ số điện thoại hay tài khoản.",
        zoom=True,
    )
    s.click(css="[role='dialog'] button.btn.primary", say="Bấm Tiếp tục sang bước xác nhận hậu quả trước khi huỷ.")
    s.click(
        css="[role='dialog'] button.btn.danger",
        say="Xác nhận Huỷ đơn. Hàng tự về đúng lô gốc và màn hình nhắc lập phiếu hoàn tiền ngay.",
    )
    s.wait_for(text="Lập phiếu hoàn tiền")


def _prepare_underpaid_held_demo(runner) -> None:
    """Chuẩn bị hai đơn chuyển thiếu đã quá giờ giữ chỗ (một đơn quá trên 24 giờ, một đơn quá hơn 2 giờ) bằng dữ liệu giả."""
    demo_order = runner.create_demo_order([("CA-THU", "1.0")], paid=False)
    demo_code = str(demo_order["order_code"])
    total_int = int(Decimal(str(demo_order["total_amount"])))
    partial_amount = max(10000, (total_int // 2 // 1000) * 1000)
    ipn_payload = {
        "bank_txn_id": f"VIDEO-{uuid.uuid4().hex[:12].upper()}",
        "order_code": demo_code,
        "amount": str(partial_amount),
        "received_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "raw": {"video_simulation": True},
    }
    ipn_status, ipn_result = api_request(
        runner.config,
        "POST",
        "/api/internal/payments/sepay-ipn/",
        body=ipn_payload,
        headers={"X-Internal-Token": runner.config.internal_token},
    )
    if ipn_status != 200 or not isinstance(ipn_result, dict) or ipn_result.get("match_status") != "UNDERPAID":
        raise RuntimeError(f"Giả lập chuyển thiếu đơn {demo_code!r} thất bại: ({ipn_status}, {ipn_result})")

    py_bin = shared_backend_python(runner.config.backend_dir / "requirements.txt")
    shell_code = (
        "import datetime as dt\n"
        "from django.utils import timezone\n"
        "from apps.sales.models import SalesOrder\n"
        "now = timezone.now()\n"
        "SalesOrder.objects.filter(code='QA-SO-13').update(booked_expires_at=now - dt.timedelta(hours=26))\n"
        f"SalesOrder.objects.filter(code={demo_code!r}).update(booked_expires_at=now - dt.timedelta(hours=2, minutes=15))\n"
    )
    subprocess.run(
        [str(py_bin), "manage.py", "shell", "--no-imports", "-c", shell_code],
        cwd=runner.config.backend_dir,
        env={**os.environ, **backend_env(runner.config)},
        check=True,
        capture_output=True,
        text=True,
    )


def steps_pause_shop_ordering(s) -> None:
    """Bước chụp tài liệu HDSD cho mục 5.2: Tạm ngưng nhận đơn và mở lại nhận đơn Shop (OS-1, BR-BH-37)."""
    s.goto("/overview/")
    s.wait_for(text="Shop đang nhận đơn")
    s.highlight(
        test_id="shop-ordering-banner",
        say="Tại đầu màn Tổng quan (ngay trên dải 5 thẻ số liệu), Chủ vựa và Quản lý thấy dải Shop đang nhận đơn kèm nút Tạm ngưng nhận đơn; các vai trò Nhân viên kho, Nhân viên gọi xác nhận và Nhân viên giao không thấy nút này.",
        zoom=True,
    )
    s.click(
        role=("button", "Tạm ngưng nhận đơn"),
        say="Khi cổng thanh toán hoặc vận hành gặp sự cố cần chặn đơn mới ngay, Chủ vựa hoặc Quản lý bấm nút Tạm ngưng nhận đơn.",
        zoom=True,
    )
    s.wait_for(text="Tạm ngưng nhận đơn Shop?")
    s.click(
        role=("radio", "Thanh toán đang trục trặc"),
        say="Trong hộp thoại Tạm ngưng nhận đơn Shop?, chọn một trong năm lý do cố định trong khung Lý do tạm ngưng (không có ô chữ tự do); phải chọn lý do thì nút Tạm ngưng mới bật.",
        zoom=True,
    )
    s.click(
        css="[role='dialog'] button.btn.danger",
        say="Bấm nút đỏ Tạm ngưng để lưu trạng thái và ghi Nhật ký hoạt động. Trên Shop, khách vẫn xem hàng và giữ nguyên giỏ nhưng bước đặt hàng hiện màn Cá Về tạm ngưng nhận đơn online kèm số gọi cửa hàng; các đơn đã đặt trước đó vẫn thanh toán và giao như thường.",
        zoom=True,
    )
    s.wait_for(text="Mở lại nhận đơn")
    s.highlight(
        test_id="shop-ordering-banner",
        say="Đầu màn Tổng quan hiện dải cảnh báo vàng ghi rõ giờ bắt đầu tạm ngưng theo giờ Việt Nam và lý do (Chủ và Quản lý thấy thêm người bấm cùng nút Mở lại nhận đơn; vai trò khác vào Tổng quan chỉ thấy dải báo).",
        zoom=True,
    )
    s.click(
        role=("button", "Mở lại nhận đơn"),
        say="Khi sự cố đã khắc phục xong, Chủ vựa hoặc Quản lý bấm nút Mở lại nhận đơn ngay trên dải cảnh báo.",
        zoom=True,
    )
    s.wait_for(text="Mở lại nhận đơn?")
    s.click(
        css="[role='dialog'] button.btn.primary",
        say="Trong hộp thoại Mở lại nhận đơn? (báo Khách đặt được ngay.), bấm Mở lại: cửa hàng nhận đơn mới trở lại tức thì mà không phải chờ bộ nhớ đệm.",
        zoom=True,
    )
    s.wait_for(text="Shop đang nhận đơn")


def steps_underpaid_hold(s) -> None:
    """Bước chụp tài liệu HDSD cho mục 5.3: Đơn chuyển thiếu được giữ chờ xử lý và huỷ kèm lập phiếu hoàn (OS-2, BR-BH-03)."""
    if hasattr(s, "config"):
        _prepare_underpaid_held_demo(s)

    s.goto("/overview/")
    s.wait_for(text="đơn chuyển thiếu đang chờ xử lý")
    s.highlight(
        css="[data-attention='underpaid_held']",
        say="Đơn Giữ chỗ đã nhận một phần tiền khớp mã đơn không bị tự huỷ khi hết 30 phút. Trên màn Tổng quan của Chủ vựa, khối Cần chú ý hiện dòng đơn chuyển thiếu đang chờ xử lý kèm danh sách mã đơn, số tiền thiếu và thời gian quá giờ; đơn quá hạn từ 24 giờ trở lên báo khẩn quá 24 giờ, cần xử lý ngay.",
        zoom=True,
    )
    s.click(
        css="[data-attention='underpaid_held'] > a",
        say="Bấm vào dòng tổng đơn chuyển thiếu đang chờ xử lý để nhảy sang thẻ Hàng chờ thanh toán đang lọc các khoản Chờ xử lý.",
        zoom=True,
    )
    s.wait_for(text="Đơn quá giờ, đang giữ")
    s.type(
        label="Tìm khoản tiền",
        text="QA-SO-13",
        say="Tại thẻ Hàng chờ thanh toán (chỉ Chủ vựa mở được), cột Đơn gắn nhãn vàng Đơn quá giờ, đang giữ kèm số tiền còn thiếu. Nếu khách đã chuyển bù đủ tổng đơn, Chủ vựa mở khoản tiền này và bấm Xác nhận đơn đủ tiền để đơn đi tiếp.",
        zoom=True,
    )
    s.goto("/overview/")
    s.wait_for(text="quá 24 giờ, cần xử lý ngay")
    s.click(
        css="[data-underpaid-held-item='QA-SO-13'] a",
        say="Trường hợp khách báo không chuyển bù hoặc quá hạn không liên lạc được, bấm vào dòng đơn QA-SO-13 trong khối Cần chú ý để mở thẳng trang Chi tiết đơn.",
        zoom=True,
    )
    s.wait_for(text="Quá giờ, đang chờ xử lý tiền thiếu")
    s.highlight(
        css="section[aria-label='Tóm tắt đơn']",
        say="Trên trang Chi tiết đơn, trạng thái vẫn giữ nguyên Giữ chỗ và ô Còn giữ chỗ hiện rõ Quá giờ, đang chờ xử lý tiền thiếu (trên trang tra cứu đơn của Shop, khách thấy nhãn Đã nhận một phần tiền cùng số tiền còn thiếu và thông báo hàng vẫn đang được giữ).",
        zoom=True,
    )
    s.click(
        role=("button", "Thao tác khác"),
        say="Để huỷ đơn chuyển thiếu và hoàn phần tiền đã nhận, Chủ vựa (hoặc Quản lý) bấm nút ba chấm Thao tác khác ở góc phải trên trang Chi tiết đơn.",
        zoom=True,
    )
    s.click(
        role=("menuitem", "Huỷ và hoàn phần đã trả"),
        say="Chọn mục màu đỏ Huỷ và hoàn phần đã trả trong menu thao tác.",
        zoom=True,
    )
    s.wait_for(text="Huỷ và lập phiếu hoàn tiền")
    s.select(
        css="select[name='reason_code']",
        value="CUSTOMER_NO_TOP_UP",
        say="Trong hộp thoại Huỷ và hoàn phần đã trả (nhắc rõ hàng giữ cho đơn sẽ được nhả và hệ thống tự lập phiếu hoàn phần tiền đã nhận), chọn Lý do huỷ bắt buộc như Khách không chuyển bù và nhập Ghi chú nếu cần (không ghi số điện thoại hay số tài khoản).",
        zoom=True,
    )
    s.click(
        role=("button", "Huỷ và lập phiếu hoàn tiền"),
        say="Bấm nút đỏ Huỷ và lập phiếu hoàn tiền để nhả ngay hàng giữ chỗ về lô, chuyển đơn sang Đã huỷ và tự lập Phiếu hoàn tiền ở trạng thái Chờ hoàn tiền.",
        zoom=True,
    )
    s.wait_for(text="Đã huỷ")
    s.goto("/orders/refunds/")
    s.wait_for(text="80.000 đ")
    s.highlight(
        css="table",
        say="Mở thẻ Phiếu hoàn tiền trong mục Đơn & tiền: phiếu hoàn phần tiền khách đã trả đã nằm ở trạng thái Chờ hoàn tiền để Chủ vựa chuyển khoản trả khách rồi bấm Xác nhận đã hoàn tiền kèm mã giao dịch ngân hàng.",
        zoom=True,
    )
