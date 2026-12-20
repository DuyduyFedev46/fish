"""
Shop API công khai — danh mục & bảng giá (guest, không đăng nhập). SHOP-2-01, CR-2, contract 02b §3.1.

Mọi dict dựng tường minh, KHÔNG dùng serializer back-office. Không bao giờ trả số kg tồn,
giá vốn hay mã lô: chỉ trả `stock_level` ("in" | "low" | "out", BR-BH-23) — bất biến 1, BR-BH-01.
Chỉ GET (DRF trả 405 cho phương thức khác).
"""
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.images.serializers import serialize_item_image_public
from apps.catalog.models import Item, ItemGroup
from apps.catalog.pricing.services import effective_price
from apps.sales.utils import money_str

from .public_text import public_claim_error, public_text_error
from .services import qty_rule, sale_unit, stock_level

ITEM_NOT_FOUND = {"code": "ITEM_NOT_FOUND", "detail": "Không tìm thấy món này."}
# SHOP-2b-01: bốn trường chữ đọc từ Item (đã kiểm BR-DM-25 lúc lưu ở ERP). Khoá luôn có mặt để FE ổn định.
DETAIL_TEXT_KEYS = ("description", "spec", "storage", "origin")


def _safe_text(value):
    """Review lô 2 H1, L9: chữ cũ chưa qua kiểm BR-DM-25 / L9 (ORM, admin) bị che khi đọc; khoá vẫn giữ."""
    return "" if (public_text_error(value) or public_claim_error(value)) else (value or "")


def _resolve_root_group(group, groups_by_id):
    """
    Tìm tổ tiên cấp 1 của `group` (02b §3.1).
    - Nhóm cấp 1 (`parent_id is None`) -> trả `None` (chính nó là cấp 1).
    - Nhóm sâu >= 2 cấp -> đi chuỗi cha có tập `seen` để gom về tổ tiên cấp 1.
    - Dữ liệu cũ có vòng -> coi là cấp 1 (trả `None`).
    """
    if group.parent_id is None:
        return None
    seen = {group.pk}
    current_id = group.parent_id
    last_ancestor = None
    while current_id is not None:
        if current_id in seen:
            return None
        seen.add(current_id)
        parent = groups_by_id.get(current_id)
        if parent is None:
            return None
        last_ancestor = parent
        current_id = parent.parent_id
    return last_ancestor


def _detail_parent_slug(group):
    """Lấy `parent_slug` cho trang chi tiết một món: 0 truy vấn phụ cho cây <= 2 cấp; nạp bảng nhóm nếu sâu/vòng."""
    if group.parent_id is None:
        return None
    parent = group.parent
    if parent is None or group.parent_id == group.pk:
        return None
    if parent.parent_id is None:
        return parent.slug
    groups_by_id = {g.pk: g for g in ItemGroup.objects.all()}
    root = _resolve_root_group(groups_by_id.get(group.pk, group), groups_by_id)
    return root.slug if root is not None else None


def _item_public(item, price, *, parent_slug=None):
    min_qty, qty_step = qty_rule(item)
    return {
        "item_code": item.code,
        "name": item.name,
        "item_type": item.item_type,
        "unit": sale_unit(item),
        "price": money_str(price),
        "stock_level": stock_level(item),
        "min_qty": money_str(min_qty),
        "qty_step": money_str(qty_step),
        "group": {
            "slug": item.item_group.slug,
            "name": item.item_group.name,
            "parent_slug": parent_slug,
        },
        "short_note": _safe_text(item.short_note),
        # A4: ảnh không phải điều kiện hiển thị (BR-DM-09) -> null khi chưa có ảnh.
        # Serializer công khai KHÔNG trả id/người tải/đường dẫn tệp gốc (bất biến 1, BR-DM-15).
        "image": serialize_item_image_public(getattr(item, "image", None)),
    }


def _group_sort_key(group):
    return (group.sort_order, group.name, group.slug)


def _build_group_tree(direct_counts, groups_by_id):
    """
    Dựng mảng phẳng `groups[]` đúng 6 khoá theo cây 2 cấp (CR-2, 02b §3.1):
    - Cấp 1 theo (`sort_order`, `name`, `slug`), theo sau là các con không rỗng cùng quy tắc.
    - Con có mặt khi `item_count > 0`; cha có mặt khi tổng (món riêng + mọi con) > 0.
    """
    children_by_root = {}
    for group_id, count in direct_counts.items():
        if count <= 0:
            continue
        group = groups_by_id[group_id]
        root = _resolve_root_group(group, groups_by_id)
        if root is None:
            children_by_root.setdefault(group.pk, [])
        else:
            children_by_root.setdefault(root.pk, []).append(group)

    active_roots = sorted((groups_by_id[root_id] for root_id in children_by_root), key=_group_sort_key)
    result = []
    for root in active_roots:
        children = sorted(children_by_root[root.pk], key=_group_sort_key)
        root_total = direct_counts.get(root.pk, 0) + sum(direct_counts[child.pk] for child in children)
        result.append({
            "slug": root.slug,
            "name": root.name,
            "parent_slug": None,
            "sort_order": root.sort_order,
            "description": _safe_text(root.description),
            "item_count": root_total,
        })
        for child in children:
            result.append({
                "slug": child.slug,
                "name": child.name,
                "parent_slug": root.slug,
                "sort_order": child.sort_order,
                "description": _safe_text(child.description),
                "item_count": direct_counts[child.pk],
            })
    return result


class ShopCatalogView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        groups_by_id = {group.pk: group for group in ItemGroup.objects.all()}
        queryset = (
            Item.objects.filter(is_active=True)
            .select_related("item_group", "image")
            .order_by("code")
        )
        items = []
        direct_counts = {}
        for item in queryset:
            price = effective_price(item)
            if price is None:  # chỉ hiện món có giá niêm yết hiệu lực
                continue
            group = groups_by_id.get(item.item_group_id, item.item_group)
            root = _resolve_root_group(group, groups_by_id)
            parent_slug = root.slug if root is not None else None
            items.append(_item_public(item, price, parent_slug=parent_slug))
            direct_counts[group.pk] = direct_counts.get(group.pk, 0) + 1

        groups = _build_group_tree(direct_counts, groups_by_id)
        group_order = {entry["slug"]: index for index, entry in enumerate(groups)}
        items.sort(key=lambda row: (group_order.get(row["group"]["slug"], len(group_order)), row["item_code"]))
        return Response({"groups": groups, "items": items})


class ShopItemDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, item_code):
        item = (
            Item.objects.select_related("item_group__parent", "image")
            .filter(code=item_code, is_active=True)
            .first()
        )
        price = effective_price(item) if item is not None else None
        if item is None or price is None:
            # Cùng một câu cho: không có mã, ngưng bán, không có giá hiệu lực (không lộ lý do nội bộ).
            return Response(ITEM_NOT_FOUND, status=404)
        data = _item_public(item, price, parent_slug=_detail_parent_slug(item.item_group))
        data.update({key: _safe_text(getattr(item, key)) for key in DETAIL_TEXT_KEYS})
        if item.item_type == Item.ItemType.BUNDLE:
            data["bundle_components"] = [
                {
                    "item_code": line.component.code,
                    "name": line.component.name,
                    "qty_per_bundle": money_str(line.qty_per_bundle),
                    "unit": sale_unit(line.component),
                }
                for line in item.bundle_lines.select_related("component").order_by("pk")
            ]
        return Response(data)
