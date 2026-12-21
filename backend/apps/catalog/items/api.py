"""API nội bộ — nhóm hàng, mặt hàng, công thức combo (P-01). CRUD theo perm model (Tầng 1)."""
from django.db.models import Case, Count, IntegerField, Value, When
from django.db.models.functions import Coalesce
from rest_framework import viewsets

from apps.ai.declare import AiMeta
from apps.catalog.models import BundleLine, Item, ItemGroup
from apps.catalog.pricing.services import prefetch_current_prices
from apps.common.api import BusinessModelPermissions
from apps.common.audit import record_audit

from .filters import apply_item_filters
from .serializers import BundleLineSerializer, ItemGroupSerializer, ItemSerializer, can_view_item_price

_GROUP_AUDIT_FIELDS = (
    ("name", "name"),
    ("slug", "slug"),
    ("parent", "parent_id"),
    ("sort_order", "sort_order"),
    ("description", "description"),
)


class ItemGroupViewSet(viewsets.ModelViewSet):
    # R14 & CR-1 (02b §3.5): `parent_name` cần `parent`; hai `Count` dùng `distinct=True`; sắp theo cây 2 cấp.
    queryset = (
        ItemGroup.objects.select_related("parent")
        .annotate(
            item_count=Count("items", distinct=True),
            child_count=Count("children", distinct=True),
            root_sort=Coalesce("parent__sort_order", "sort_order"),
            root_name=Coalesce("parent__name", "name"),
            root_id=Coalesce("parent_id", "id"),
            is_child=Case(
                When(parent__isnull=True, then=Value(0)),
                default=Value(1),
                output_field=IntegerField(),
            ),
        )
        .order_by("root_sort", "root_name", "root_id", "is_child", "sort_order", "name", "id")
    )
    serializer_class = ItemGroupSerializer
    permission_classes = [BusinessModelPermissions]

    def perform_update(self, serializer):
        """CR-1-AC12, SHOP-2b-02 AC1 (02b §3.5, BR-PQ-04): ghi AuditLog trước → sau cho trường nhóm đã đổi."""
        instance = serializer.instance
        before = {audit_key: getattr(instance, attr) for audit_key, attr in _GROUP_AUDIT_FIELDS}
        group = serializer.save()
        changes = {}
        for audit_key, attr in _GROUP_AUDIT_FIELDS:
            after_val = getattr(group, attr)
            if after_val != before[audit_key]:
                changes[audit_key] = {"from": before[audit_key], "to": after_val}
        if changes:
            record_audit("update_itemgroup", actor=self.request.user, obj=group, changes=changes)


class ItemViewSet(viewsets.ModelViewSet):
    ai = AiMeta(keywords=("tra hàng",))
    queryset = Item.objects.select_related("item_group").prefetch_related("bundle_lines__component")
    serializer_class = ItemSerializer
    permission_classes = [BusinessModelPermissions]

    def perform_update(self, serializer):
        """SHOP-2b-01 AC6 & CR-11-AC6 (02b §7.1): ghi AuditLog `update_item` chỉ với TÊN trường đã đổi (không chép chữ
        tự do — bất biến 9); riêng `sale_status`, `self_declaration_no`, `self_declaration_date` ghi thêm `from -> to`."""
        tracked_value_fields = ("sale_status", "self_declaration_no", "self_declaration_date")
        instance = serializer.instance
        before = {name: getattr(instance, name) for name in serializer.validated_data if hasattr(instance, name)}
        item = serializer.save()
        changed = sorted(name for name, old in before.items() if getattr(item, name) != old)
        if changed:
            diff = {"fields": changed}
            for field_name in tracked_value_fields:
                if field_name in changed:
                    old_val = before[field_name]
                    new_val = getattr(item, field_name)
                    diff[field_name] = {
                        "from": old_val.isoformat() if hasattr(old_val, "isoformat") else old_val,
                        "to": new_val.isoformat() if hasattr(new_val, "isoformat") else new_val,
                    }
            record_audit("update_item", actor=self.request.user, obj=item, changes=diff)

    def get_queryset(self):
        # A2-AC16: bộ lọc "Chưa có ảnh" cho UC-A5 (nhập ảnh ban đầu cho toàn bộ danh mục).
        qs = super().get_queryset().select_related("image")
        if can_view_item_price(self.request):  # R14/T9: chỉ nạp giá bán khi người xem được phép thấy
            qs = qs.prefetch_related(prefetch_current_prices())
        if self.action == "list":
            qs = self.filter_list(qs)
        return qs

    def filter_list(self, qs):
        """R14: `item_group=<id>`, `is_active=1|0`, `item_type=SIMPLE|BUNDLE`, `has_image=1|0`. Rỗng = không lọc; sai → 400 INVALID_FILTER."""
        return apply_item_filters(qs, self.request.query_params)


class BundleLineViewSet(viewsets.ModelViewSet):
    queryset = BundleLine.objects.select_related("bundle", "component").all()
    serializer_class = BundleLineSerializer
    permission_classes = [BusinessModelPermissions]
