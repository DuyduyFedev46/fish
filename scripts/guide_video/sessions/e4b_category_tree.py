"""Kịch bản hướng dẫn nội bộ E4B: Dựng cây nhóm hàng hai cấp, thứ tự và mô tả mục trên Shop (CR-1, CR-2, BR-DM-34..36)."""

from __future__ import annotations

from guide_video.dsl import Session
from guide_video.stack import login_api_token

SESSION = Session(
    code="E4B",
    title="Cây nhóm hàng hai cấp",
    audience="Chủ",
    app="erp",
    device="desktop",
    login="chu_vua",  # naming: allow - username dữ liệu demo
    internal=True,
)


def _prepare_groups_for_demo(runner) -> None:
    """Đưa nhóm Tươi sống về trạng thái chưa tạo để trình diễn trọn luồng tạo mục cha và gắn mục con."""
    token = login_api_token(runner.config, "chu_vua")  # naming: allow - username dữ liệu demo
    status, data = runner.api("GET", "/api/catalog/item-groups/", token=token)
    if status != 200 or not isinstance(data, dict):
        return
    rows = data.get("results") or []
    by_slug = {row.get("slug"): row for row in rows if isinstance(row, dict)}
    fresh = by_slug.get("tuoi-song")  # naming: allow - slug dữ liệu danh mục
    if not fresh:
        return

    fresh_id = fresh["id"]
    for row in rows:
        if row.get("parent") == fresh_id:
            runner.api(
                "PATCH",
                f"/api/catalog/item-groups/{row['id']}/",
                body={"parent": None, "sort_order": 0},
                token=token,
            )

    del_status, _ = runner.api("DELETE", f"/api/catalog/item-groups/{fresh_id}/", token=token)
    if del_status not in (200, 204):
        runner.api(
            "PATCH",
            f"/api/catalog/item-groups/{fresh_id}/",
            body={
                "name": "Nhóm cũ lưu trữ",
                "slug": "legacy-archive",
                "sort_order": 99,
                "description": "",
            },
            token=token,
        )


def steps(s) -> None:
    if hasattr(s, "config"):
        _prepare_groups_for_demo(s)

    s.say("Chào anh chị, phần này hướng dẫn Chủ dựng cây nhóm hàng hai cấp, đặt thứ tự và câu mô tả hiển thị trên Shop.")
    s.goto(
        "/catalog/",
        say="Từ menu Danh mục bên trái, Chủ mở màn Danh mục và giá.",
    )
    s.wait_for(text="Thêm mặt hàng")
    s.click(
        role=("tab", "Nhóm hàng"),
        say="Chuyển sang thẻ Nhóm hàng để quản lý cây danh mục cấp một, nhóm con và thứ tự hiển thị.",
        zoom=True,
    )
    s.wait_for(text="Thêm nhóm hàng")
    s.click(
        role=("button", "Thêm nhóm hàng"),
        say="Bấm Thêm nhóm hàng để tạo một mục cấp một mới trên cửa hàng.",
        zoom=True,
    )
    s.type(
        css="input[name='name']",
        text="Tươi sống",
        say="Nhập tên nhóm cấp một Tươi sống và giữ nguyên Nhóm cha là Không có nhóm cha.",
        zoom=True,
    )
    s.type(
        css="input[name='sort_order']",
        text="1",
        say="Đặt Thứ tự bằng 1 để mục Tươi sống đứng đầu các nhóm hàng thật trên Shop.",
        zoom=True,
    )
    s.type(
        css="textarea[name='description']",
        text="Hải sản tươi, chưa cấp đông, giữ lạnh từ lúc về vựa tới khi giao.",
        say="Nhập câu mô tả mục tối đa hai trăm ký tự để Shop hiện ngay dưới tiêu đề nhóm.",
        zoom=True,
    )
    s.click(
        css="[role='dialog'] button[type='submit']",
        say="Bấm Thêm nhóm hàng để lưu mục cấp một Tươi sống với đường dẫn tự sinh.",
        zoom=True,
    )
    s.wait_for(text="Tươi sống")
    s.click(
        role=("button", "Thêm nhóm hàng"),
        say="Tiếp tục bấm Thêm nhóm hàng để tạo thêm một nhóm con cấp hai.",
        zoom=True,
    )
    s.type(
        css="input[name='name']",
        text="Ốc biển",
        say="Nhập tên nhóm con mới thuộc mục Tươi sống.",
        zoom=True,
    )
    s.select(
        css="select[name='parent']",
        option_label="Tươi sống",
        say="Chọn Nhóm cha là Tươi sống. Hệ thống chỉ cho chọn nhóm cấp một để giới hạn cây đúng hai cấp.",
        zoom=True,
    )
    s.type(
        css="input[name='sort_order']",
        text="4",
        say="Đặt thứ tự hiển thị cho nhóm con bên trong mục Tươi sống.",
        zoom=True,
    )
    s.click(
        css="[role='dialog'] button[type='submit']",
        say="Lưu nhóm con mới vào dưới mục cha Tươi sống.",
        zoom=True,
    )
    s.wait_for(text="Ốc biển")
    s.click(
        role=("button", "Sửa Cá"),
        say="Với nhóm Cá đã có sẵn từ trước, bấm nút Sửa trên dòng Cá để đưa vào dưới mục cha.",
        zoom=True,
    )
    s.select(
        css="select[name='parent']",
        option_label="Tươi sống",
        say="Đặt Nhóm cha là Tươi sống; đường dẫn cũ của nhóm Cá vẫn được giữ nguyên.",
        zoom=True,
    )
    s.type(
        css="input[name='sort_order']",
        text="2",
        say="Đặt Thứ tự bằng 2 để sắp vị trí chip Cá bên dưới mục Tươi sống.",
        zoom=True,
    )
    s.click(
        css="[role='dialog'] button[type='submit']",
        say="Bấm Lưu nhóm hàng để cập nhật cây danh mục và ghi vết vào nhật ký hoạt động.",
        zoom=True,
    )
    s.click(
        role=("button", "Sửa Hải sản"),
        say="Tương tự, bấm Sửa trên dòng Hải sản để xếp nốt vào mục Tươi sống.",
        zoom=True,
    )
    s.select(
        css="select[name='parent']",
        option_label="Tươi sống",
        say="Gắn nhóm Hải sản làm nhóm con của Tươi sống.",
        zoom=True,
    )
    s.type(
        css="input[name='sort_order']",
        text="3",
        say="Đặt Thứ tự bằng 3 cho nhóm Hải sản rồi lưu lại.",
        zoom=True,
    )
    s.click(
        css="[role='dialog'] button[type='submit']",
        say="Lưu thay đổi để hoàn chỉnh các nhóm con dưới mục Tươi sống.",
        zoom=True,
    )
    s.highlight(
        css="#catalog-panel table",
        say="Bảng Nhóm hàng hiện rõ cây hai cấp thụt lề dưới nhóm cha. Nhóm rỗng không có món đang bán tự ẩn trên Shop, còn nhóm đã có món không xoá được.",
        zoom=True,
    )
