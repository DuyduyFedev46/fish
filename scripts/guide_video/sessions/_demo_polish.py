"""Tiện ích làm sạch câu chữ mẫu trên máy chủ thử local trước khi quay video hoặc chụp ảnh HDSD.

Không sửa mã nguồn ``backend/`` hay dữ liệu seed gốc: mọi cập nhật đi qua ``runner.api(...)``
trên phiên DB tạm của ``guide_video.stack`` (``/api/content/entries/`` và ``/api/confirmation/scripts/``).
"""

from __future__ import annotations

from typing import Any

from guide_video.stack import login_api_token

CMS_DRAFT_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    ("[giờ mở] – [giờ đóng], [ngày trong tuần].", "07:30 – 19:30, từ Thứ Hai đến Chủ Nhật."),
    ("([giờ mở] – [giờ đóng])", "(07:30 – 19:30)"),
    (
        "[Hàng được đổi khi nào. Do legal-vn soạn, Lộc cung cấp sự thật.]",
        "Áp dụng khi mặt hàng giao không đúng món trên đơn, thiếu khối lượng so với mức đã đặt "
        "hoặc bao bì bảo quản bị rách, hỏng ngay lúc mở thùng kiểm tra khi nhận hàng.",
    ),
    ("trong [số] giờ", "trong 24 giờ"),
    ("nhắn Zalo [số Zalo]", "nhắn qua kênh Zalo chính thức trên trang Liên hệ"),
    (
        "[Do legal-vn soạn. Lộc xác nhận các trường hợp như hàng đã rã đông, bảo quản sai.]",
        "Không áp dụng đổi trả đối với hải sản khách đã tự rã đông bằng nước nóng, để ngoài nhiệt độ "
        "phòng sai hướng dẫn bảo quản trên nhãn hoặc báo sau 24 giờ kể từ lúc nhận hàng.",
    ),
    (
        "[Thời gian giao dự kiến: chờ Lộc.] ",
        "Đơn thanh toán trước 15:00 được giao ngay trong ngày; đơn sau 15:00 được giao vào sáng hôm sau. ",
    ),
    (
        " [Số lần giao lại và cách xử lý khi không giao được. Do legal-vn soạn.]",
        " Nhân viên hỗ trợ hẹn giao lại tối đa 2 lần; nếu vẫn không giao được, đơn được huỷ và hoàn lại toàn bộ tiền đã thanh toán.",
    ),
    (" [Câu chữ cuối do legal-vn soát.]", ""),
    (" [Câu chữ cuối do legal-vn soạn.]", ""),
    (" [Phần tranh chấp do legal-vn soạn.]", ""),
    (
        " ([tên pháp nhân ghi trên hợp đồng hoặc hoá đơn VietMap], dịch vụ tìm địa chỉ tại Việt Nam)",
        " (dịch vụ gợi ý địa chỉ hành chính tại Việt Nam)",
    ),
    (" [Câu về hồ sơ đánh giá tác động chuyển dữ liệu ra nước ngoài: chỉ thêm khi Cá Về đã nộp hồ sơ.]", ""),
    (" ([thời hạn lưu: Duy điền sau khi kế toán chốt])", ""),
    ("gửi email [email]", "gửi thư điện tử tới hộp thư hỗ trợ ở trang Liên hệ"),
    ("[1 ngày làm việc]", "1 ngày làm việc"),
    ("trong [số ngày]", "trong 3 ngày làm việc"),
    ("[2 ngày làm việc]", "2 ngày làm việc"),
    ("[5 ngày làm việc]", "5 ngày làm việc"),
    ("(Sở Công Thương [tỉnh/thành])", "(Sở Công Thương địa phương)"),
    (
        "[Tên doanh nghiệp], [địa chỉ kinh doanh], mã số thuế [mã số thuế].",
        "Hộ kinh doanh Hải sản Cá Về (dữ liệu mẫu), khu cảng Phan Thiết.",
    ),
)

DEMO_CALL_SCRIPTS: dict[str, str] = {
    "FIRST_ORDER": (
        "Chào anh/chị, em gọi từ vựa hải sản Cá Về để xác nhận đơn hàng mới thanh toán. "
        "Em xin kiểm lại món đã đặt, địa chỉ nhận tại Phan Thiết và khung giờ giao thuận tiện cho mình ạ."
    ),
    "RETURNING": (
        "Chào anh/chị, Cá Về đã nhận thanh toán đơn hàng mới của mình. "
        "Em gọi xác nhận vẫn giao về địa chỉ quen thuộc như lần trước hay anh/chị cần dặn thêm gì cho kho soạn hàng không ạ?"
    ),
    "COMBO": (
        "Với phần combo trong đơn, kho Cá Về đóng gói riêng từng món thành phần đúng định mức ký trên đơn "
        "và giữ lạnh xuyên suốt chặng giao tới nhà mình ạ."
    ),
    "GENERAL": (
        "Nhân viên giao hàng sẽ gọi báo trước khi tới khoảng mười lăm phút. "
        "Đơn đã thanh toán đủ qua mã QR nên khi nhận hàng anh/chị không phải trả thêm khoản tiền nào nữa ạ."
    ),
}


def _clean_json_strings(node: Any) -> Any:
    if isinstance(node, str):
        out = node
        for old_str, new_str in CMS_DRAFT_REPLACEMENTS:
            if old_str in out:
                out = out.replace(old_str, new_str)
        return out
    if isinstance(node, list):
        return [_clean_json_strings(item) for item in node]
    if isinstance(node, dict):
        return {k: _clean_json_strings(v) for k, v in node.items()}
    return node


def polish_cms_pages(runner: Any) -> None:
    """Thay các đoạn ngoặc nháp trên các trang CMS bằng câu chữ tiếng Việt hoàn chỉnh qua API local."""
    cfg = getattr(runner, "config", None)
    if cfg is None:
        return
    token = login_api_token(cfg, "chu_vua")  # naming: allow - username dữ liệu demo
    status_code, listing = runner.api("GET", "/api/content/entries/?kind=page&page_size=50", token=token)
    if status_code != 200 or not isinstance(listing, dict):
        raise RuntimeError(f"Không tải được danh sách trang CMS để làm sạch dữ liệu mẫu: ({status_code}, {listing})")

    for row in listing.get("results") or []:
        entry_id = row.get("id")
        if not entry_id:
            continue
        det_code, detail = runner.api("GET", f"/api/content/entries/{entry_id}/", token=token)
        if det_code != 200 or not isinstance(detail, dict):
            raise RuntimeError(f"Không đọc được trang CMS #{entry_id}: ({det_code}, {detail})")

        orig_body = detail.get("body")
        cleaned_body = _clean_json_strings(orig_body)
        if cleaned_body == orig_body:
            continue

        patch_code, patched = runner.api(
            "PATCH",
            f"/api/content/entries/{entry_id}/",
            body={"body": cleaned_body, "row_version": detail["row_version"]},
            token=token,
        )
        if patch_code != 200 or not isinstance(patched, dict):
            raise RuntimeError(f"Không cập nhật được nháp trang CMS #{entry_id}: ({patch_code}, {patched})")

        if detail.get("status") == "published":
            pub_code, pub_res = runner.api(
                "POST",
                f"/api/content/entries/{entry_id}/publish/",
                body={
                    "row_version": patched["row_version"],
                    "checklist_confirmed": True,
                    "acknowledge_warnings": True,
                },
                token=token,
            )
            if pub_code != 200:
                raise RuntimeError(f"Không đăng lại được trang CMS #{entry_id}: ({pub_code}, {pub_res})")


def polish_call_scripts(runner: Any) -> None:
    """Thay nội dung nháp ``[QA] Kịch bản giả...`` bằng lời chào tiếng Việt đời thường qua API local."""
    cfg = getattr(runner, "config", None)
    if cfg is None:
        return
    token = login_api_token(cfg, "qa_owner")
    for situation, content in DEMO_CALL_SCRIPTS.items():
        patch_code, resp = runner.api(
            "PATCH",
            f"/api/confirmation/scripts/{situation}/",
            body={"content": content, "is_active": True},
            token=token,
        )
        if patch_code == 404:
            post_code, post_resp = runner.api(
                "POST",
                "/api/confirmation/scripts/",
                body={"situation": situation, "content": content, "is_active": True},
                token=token,
            )
            if post_code != 201:
                raise RuntimeError(f"Không tạo được kịch bản gọi {situation}: ({post_code}, {post_resp})")
        elif patch_code != 200:
            raise RuntimeError(f"Không cập nhật được kịch bản gọi {situation}: ({patch_code}, {resp})")
