"""
Shop API công khai — danh mục & bảng giá (guest, không đăng nhập). SHOP-2-01, CR-2, contract 02b §3.1.

Mọi dict dựng tường minh, KHÔNG dùng serializer back-office. Không bao giờ trả số kg tồn,
giá vốn hay mã lô: chỉ trả `stock_level` ("in" | "low" | "out", BR-BH-23) — bất biến 1, BR-BH-01.
Chỉ GET (DRF trả 405 cho phương thức khác).
"""
from django.utils import timezone
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.images.serializers import serialize_item_image_public
from apps.catalog.models import Item, ItemGroup
from apps.catalog.pricing.selling import selling_price, selling_prices
from apps.common.formatting import iso_utc
from apps.sales.utils import money_str

from .public_text import public_claim_error, public_text_error
from .services import qty_rule, sale_unit, stock_level

ITEM_NOT_FOUND = {"code": "ITEM_NOT_FOUND", "detail": "Không tìm thấy món này."}
# SHOP-2b-01: bốn trường chữ đọc từ Item (đã kiểm BR-DM-25 lúc lưu ở ERP). Khoá luôn có mặt để FE ổn định.
DETAIL_TEXT_KEYS = ("description", "spec", "storage", "origin")
AVAILABILITY_AVAILABLE = "available"
AVAILABILITY_COMING_SOON = "coming_soon"


def _safe_text(value, *, coming_soon=False):
    """Review lô 2 H1, L9, CR-11-AC8: chữ cũ chưa qua kiểm BR-DM-25 / L9 / chữ công dụng món Sắp có bị che khi đọc."""
    return "" if (public_text_error(value) or public_claim_error(value, coming_soon=coming_soon)) else (value or "")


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


def _hot_deal_sort_key(entry):
    """02b §3.1 & §9 TL-7: hết hàng đứng cuối, rồi tỉ lệ giảm so với giá niêm yết lớn trước, rồi tên, mã."""
    item, selling, stock_lvl = entry
    is_out = 1 if stock_lvl == "out" else 0
    discount_ratio = (selling.list_rate - selling.rate) / selling.list_rate
    return (is_out, -discount_ratio, item.name, item.code)


def _compute_hot_deal_ranks(hot_deal_entries) -> dict[int, int]:
    ordered = sorted(hot_deal_entries, key=_hot_deal_sort_key)
    return {item.pk: rank for rank, (item, _selling, _lvl) in enumerate(ordered, start=1)}


def _item_public(item, selling, *, parent_slug=None, stock_lvl=None, hot_deal_rank=None):
    min_qty, qty_step = qty_rule(item)
    is_coming_soon = item.sale_status == Item.SaleStatus.COMING_SOON
    is_hot_deal = (not is_coming_soon) and (selling is not None) and (selling.promotion is not None)
    return {
        "item_code": item.code,
        "name": item.name,
        "item_type": item.item_type,
        "unit": sale_unit(item),
        "price": None if is_coming_soon or selling is None else money_str(selling.rate),
        "compare_at_price": None if is_coming_soon or selling is None else money_str(selling.compare_at),
        "discount_percent": None if is_coming_soon or selling is None else selling.discount_percent,
        "is_hot_deal": is_hot_deal,
        "hot_deal_rank": hot_deal_rank if is_hot_deal else None,
        "promotion_ends_at": None if is_coming_soon or selling is None else iso_utc(selling.ends_at),
        "availability": AVAILABILITY_COMING_SOON if is_coming_soon else AVAILABILITY_AVAILABLE,
        "stock_level": stock_level(item) if stock_lvl is None else stock_lvl,
        "min_qty": money_str(min_qty),
        "qty_step": money_str(qty_step),
        "group": {
            "slug": item.item_group.slug,
            "name": item.item_group.name,
            "parent_slug": parent_slug,
        },
        "short_note": _safe_text(item.short_note, coming_soon=is_coming_soon),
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
        now = timezone.now()
        groups_by_id = {group.pk: group for group in ItemGroup.objects.all()}
        active_items = list(
            Item.objects.filter(is_active=True)
            .select_related("item_group", "image")
            .order_by("code")
        )
        prices_by_id = selling_prices(active_items, now=now)

        visible = []
        direct_counts = {}
        hot_deal_entries = []
        for item in active_items:
            is_coming_soon = item.sale_status == Item.SaleStatus.COMING_SOON
            selling = prices_by_id.get(item.pk)
            if selling is None and not is_coming_soon:
                continue
            lvl = stock_level(item)
            group = groups_by_id.get(item.item_group_id, item.item_group)
            root = _resolve_root_group(group, groups_by_id)
            parent_slug = root.slug if root is not None else None
            visible.append((item, selling, lvl, parent_slug))
            direct_counts[group.pk] = direct_counts.get(group.pk, 0) + 1
            if selling is not None and selling.promotion is not None:
                hot_deal_entries.append((item, selling, lvl))

        ranks_by_id = _compute_hot_deal_ranks(hot_deal_entries)
        items = [
            _item_public(
                item,
                selling,
                parent_slug=parent_slug,
                stock_lvl=lvl,
                hot_deal_rank=ranks_by_id.get(item.pk),
            )
            for item, selling, lvl, parent_slug in visible
        ]
        groups = _build_group_tree(direct_counts, groups_by_id)
        group_order = {entry["slug"]: index for index, entry in enumerate(groups)}
        items.sort(key=lambda row: (group_order.get(row["group"]["slug"], len(group_order)), row["item_code"]))
        return Response({"groups": groups, "hot_deal_count": len(hot_deal_entries), "items": items})


class ShopItemDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, item_code):
        now = timezone.now()
        item = (
            Item.objects.select_related("item_group__parent", "image")
            .filter(code=item_code, is_active=True)
            .first()
        )
        is_coming_soon = item is not None and item.sale_status == Item.SaleStatus.COMING_SOON
        selling = selling_price(item, now=now) if (item is not None and not is_coming_soon) else None
        if item is None or (selling is None and not is_coming_soon):
            # Cùng một câu cho: không có mã, ngưng bán, không có giá hiệu lực mà không Sắp có (không lộ lý do nội bộ).
            return Response(ITEM_NOT_FOUND, status=404)

        lvl = stock_level(item)
        rank = None
        if selling is not None and selling.promotion is not None:
            today = timezone.localdate(now)
            peer_items = list(
                Item.objects.filter(
                    is_active=True,
                    promotions__cancelled_at__isnull=True,
                    promotions__start_date__lte=today,
                    promotions__end_date__gte=today,
                ).distinct()
            )
            peer_prices = selling_prices(peer_items, now=now)
            peer_entries = []
            for peer in peer_items:
                peer_sp = peer_prices.get(peer.pk)
                if peer_sp is not None and peer_sp.promotion is not None:
                    peer_lvl = lvl if peer.pk == item.pk else stock_level(peer)
                    peer_entries.append((peer, peer_sp, peer_lvl))
            rank = _compute_hot_deal_ranks(peer_entries).get(item.pk)

        data = _item_public(
            item,
            selling,
            parent_slug=_detail_parent_slug(item.item_group),
            stock_lvl=lvl,
            hot_deal_rank=rank,
        )
        data.update({key: _safe_text(getattr(item, key), coming_soon=is_coming_soon) for key in DETAIL_TEXT_KEYS})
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
