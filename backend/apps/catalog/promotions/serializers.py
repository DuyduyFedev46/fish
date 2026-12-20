"""
Serializer ERP cho kỳ giá khuyến mãi (CR-5, CR-6; 02b §3.6, §8 R1).

- Khai báo `fields` tường minh (cấm `fields = "__all__"`).
- Khoá `below_cost_warning` bị gỡ hẳn khỏi `fields` khi người gọi không có `inventory.view_costprice`
  (bất biến 1: người không có quyền xem giá vốn không thấy kể cả dạng `true`/`false`, không suy ngược được giá vốn).
- Không bao giờ trả con số giá vốn ở bất kỳ khoá nào.
"""
from django.utils import timezone
from rest_framework import serializers

from apps.accounts.capabilities.services import display_name
from apps.catalog.models import ItemPromotion
from apps.common.api import VIEW_COSTPRICE_PERM
from apps.common.formatting import iso_utc
from apps.sales.utils import money_str

from . import cost_warning, services


def can_view_cost_warning(request) -> bool:
    """Không có `request` trong context (gọi nội bộ / quét schema AI) thì mặc định ẩn (fail-closed, bất biến 1)."""
    user = getattr(request, "user", None)
    return bool(user and user.has_perm(VIEW_COSTPRICE_PERM))


class ItemPromotionSerializer(serializers.ModelSerializer):
    item_code = serializers.CharField(source="item.code", read_only=True)
    sale_price = serializers.SerializerMethodField()
    start_date = serializers.SerializerMethodField()
    end_date = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    list_price = serializers.SerializerMethodField()
    discount_amount = serializers.SerializerMethodField()
    discount_percent = serializers.SerializerMethodField()
    compare_at_price = serializers.SerializerMethodField()
    over_half_warning = serializers.SerializerMethodField()
    below_cost_warning = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()
    created_at = serializers.SerializerMethodField()
    ended_at = serializers.SerializerMethodField()
    end_reason = serializers.SerializerMethodField()
    cancelled_at = serializers.SerializerMethodField()

    class Meta:
        model = ItemPromotion
        fields = [
            "id",
            "item",
            "item_code",
            "sale_price",
            "start_date",
            "end_date",
            "status",
            "list_price",
            "discount_amount",
            "discount_percent",
            "compare_at_price",
            "over_half_warning",
            "below_cost_warning",
            "created_by_name",
            "created_at",
            "ended_at",
            "end_reason",
            "end_reason_note",
            "cancelled_at",
        ]

    def get_fields(self):
        fields = super().get_fields()
        if not can_view_cost_warning(self.context.get("request")):
            fields.pop("below_cost_warning", None)
        return fields

    def _now(self):
        return self.context.get("now") or timezone.now()

    def _metrics(self, obj: ItemPromotion) -> services.PromotionMetrics:
        cache = getattr(self, "_metrics_cache", None)
        if cache is None:
            cache = {}
            self._metrics_cache = cache
        key = id(obj)
        if key not in cache:
            cache[key] = services.compute_promotion_metrics(obj, now=self._now())
        return cache[key]

    def get_sale_price(self, obj: ItemPromotion) -> str | None:
        return money_str(obj.sale_price)

    def get_start_date(self, obj: ItemPromotion) -> str:
        return obj.start_date.isoformat()

    def get_end_date(self, obj: ItemPromotion) -> str:
        return obj.end_date.isoformat()

    def get_status(self, obj: ItemPromotion) -> str:
        return self._metrics(obj).status

    def get_list_price(self, obj: ItemPromotion) -> str | None:
        return money_str(self._metrics(obj).list_price)

    def get_discount_amount(self, obj: ItemPromotion) -> str | None:
        return money_str(self._metrics(obj).discount_amount)

    def get_discount_percent(self, obj: ItemPromotion) -> int | None:
        return self._metrics(obj).discount_percent

    def get_compare_at_price(self, obj: ItemPromotion) -> str | None:
        return money_str(self._metrics(obj).compare_at_price)

    def get_over_half_warning(self, obj: ItemPromotion) -> bool:
        return self._metrics(obj).over_half_warning

    def get_below_cost_warning(self, obj: ItemPromotion) -> bool:
        on_date = timezone.localdate(self._now())
        return cost_warning.is_below_cost(item=obj.item, sale_price=obj.sale_price, on_date=on_date)

    def get_created_by_name(self, obj: ItemPromotion) -> str | None:
        if obj.created_by is None:
            return None
        return display_name(obj.created_by)

    def get_created_at(self, obj: ItemPromotion) -> str | None:
        return iso_utc(obj.created_at)

    def get_ended_at(self, obj: ItemPromotion) -> str | None:
        return iso_utc(obj.ended_at)

    def get_end_reason(self, obj: ItemPromotion) -> str | None:
        return obj.end_reason or None

    def get_cancelled_at(self, obj: ItemPromotion) -> str | None:
        return iso_utc(obj.cancelled_at)
