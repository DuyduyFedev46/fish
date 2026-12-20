"""
API ERP kỳ giá khuyến mãi `/api/catalog/item-promotions/` (CR-5, CR-6; 02b §3.6, §5).

- Xem danh sách / chi tiết: `catalog.view_itempromotion` (mặc định Chủ, Quản lý).
- Tạo / xem trước (`preview/`): `catalog.add_itempromotion` (mặc định chỉ Chủ, thuộc năng lực `set_price`).
- Sửa / kết thúc sớm (`end/`) / huỷ (`cancel/`): `catalog.change_itempromotion` (mặc định chỉ Chủ).
- Không có `DELETE` hay `PUT` (405 cho người đã đăng nhập, 401 khi chưa đăng nhập; bất biến 3).
"""
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import MethodNotAllowed
from rest_framework.response import Response

from apps.catalog.items.filters import choice_param, id_param
from apps.catalog.models import ItemPromotion
from apps.common.api import BusinessModelPermissions, StandardPagination

from . import services
from .serializers import ItemPromotionSerializer


def _request_data(request) -> dict:
    return request.data if isinstance(request.data, dict) or hasattr(request.data, "get") else {}


class ItemPromotionViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    """Quản lý kỳ giá khuyến mãi có hạn của mặt hàng trong ERP."""

    queryset = ItemPromotion.objects.all()
    serializer_class = ItemPromotionSerializer
    permission_classes = [BusinessModelPermissions]
    pagination_class = StandardPagination
    http_method_names = ["get", "post", "patch", "head", "options"]
    required_perms: tuple = ()

    def check_permissions(self, request):
        if request.user and request.user.is_authenticated and request.method.lower() not in self.http_method_names:
            raise MethodNotAllowed(request.method)
        super().check_permissions(request)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context.setdefault("now", getattr(self, "_current_now", None) or timezone.now())
        return context

    def get_queryset(self):
        now = timezone.now()
        self._current_now = now
        qs = services.with_pricing_context(ItemPromotion.objects.all()).order_by("-start_date", "-id")
        if self.action == "list":
            params = self.request.query_params
            item_id = id_param(params, "item")
            if item_id is not None:
                qs = qs.filter(item_id=item_id)
            status_filter = choice_param(params, "status", ItemPromotion.Status.values)
            if status_filter is not None:
                qs = services.filter_by_status(qs, status_filter, now=now)
        return qs

    def _serialize_one(self, promotion: ItemPromotion, *, now=None) -> dict:
        current = timezone.now() if now is None else now
        if promotion.pk is not None:
            promotion = services.with_pricing_context(ItemPromotion.objects.filter(pk=promotion.pk)).get()
        context = self.get_serializer_context()
        context["now"] = current
        return self.get_serializer(promotion, context=context).data

    def create(self, request, *args, **kwargs):
        """Tạo kỳ giá khuyến mãi mới cho mặt hàng đang mở bán."""
        now = timezone.now()
        promotion = services.create_promotion(actor=request.user, data=_request_data(request), now=now)
        return Response(self._serialize_one(promotion, now=now), status=status.HTTP_201_CREATED)

    def partial_update(self, request, *args, **kwargs):
        """Sửa kỳ giá khuyến mãi sắp chạy hoặc hạ giá / gia hạn kỳ đang chạy."""
        now = timezone.now()
        promotion = services.update_promotion(
            promotion=self.get_object(),
            actor=request.user,
            data=_request_data(request),
            now=now,
        )
        return Response(self._serialize_one(promotion, now=now))

    @action(detail=False, methods=["post"], required_perms=("catalog.add_itempromotion",))
    def preview(self, request):
        """Xem trước mức giảm, cảnh báo trên 50% và cảnh báo dưới giá vốn mà không lưu dữ liệu."""
        now = timezone.now()
        unsaved = services.preview_promotion(actor=request.user, data=_request_data(request), now=now)
        return Response(self._serialize_one(unsaved, now=now))

    @action(detail=True, methods=["post"], required_perms=("catalog.change_itempromotion",))
    def end(self, request, pk=None):
        """Kết thúc sớm kỳ giá khuyến mãi đang chạy kèm lý do."""
        now = timezone.now()
        data = _request_data(request)
        promotion = services.end_promotion(
            promotion=self.get_object(),
            actor=request.user,
            end_reason=data.get("end_reason"),
            end_reason_note=data.get("end_reason_note", ""),
            now=now,
        )
        return Response(self._serialize_one(promotion, now=now))

    @action(detail=True, methods=["post"], required_perms=("catalog.change_itempromotion",))
    def cancel(self, request, pk=None):
        """Huỷ kỳ giá khuyến mãi sắp chạy (giữ lại bản ghi lịch sử)."""
        now = timezone.now()
        promotion = services.cancel_promotion(promotion=self.get_object(), actor=request.user, now=now)
        return Response(self._serialize_one(promotion, now=now))
