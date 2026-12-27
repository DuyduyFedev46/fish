"""
Endpoint ERP và Shop cho trạng thái nhận đơn Shop (OS-1, BR-BH-37, 02b §2.2, §2.3).

- ERP:
  - `GET /api/sales/shop-ordering/` — mọi tài khoản đã đăng nhập (thấy dải báo tạm ngưng).
  - `POST /api/sales/shop-ordering/pause/` — đòi `sales.pause_shop_ordering` (Chủ, Quản lý).
  - `POST /api/sales/shop-ordering/resume/` — đòi `sales.pause_shop_ordering`.
- Shop công khai:
  - `GET /api/shop/ordering-status/` — AllowAny, `PublicContentThrottle`, `NoStoreMixin`, đúng 2 khoá `paused` và `paused_since`.
"""
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.api import NoStoreMixin, require_perm
from apps.common.throttling import PublicContentThrottle, body_dict
from apps.sales.models import ShopOrderingStatus

from . import services
from .serializers import ShopOrderingStatusSerializer


def _serialize_erp_status(status_obj, *, user, changed=None) -> dict:
    if status_obj is None:
        status_obj = ShopOrderingStatus(pk=ShopOrderingStatus.SINGLETON_PK, is_paused=False)
    ctx = {"user": user}
    if changed is not None:
        ctx["changed"] = changed
    return ShopOrderingStatusSerializer(status_obj, context=ctx).data


class ShopOrderingStatusView(NoStoreMixin, APIView):
    """GET /api/sales/shop-ordering/ — xem trạng thái nhận đơn Shop trong ERP."""

    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "head", "options"]

    def get(self, request):
        status_obj = services.current_status()
        return Response(_serialize_erp_status(status_obj, user=request.user))


class ShopOrderingPauseView(NoStoreMixin, APIView):
    """POST /api/sales/shop-ordering/pause/ — tạm ngưng nhận đơn Shop (BR-BH-37)."""

    permission_classes = [IsAuthenticated]
    http_method_names = ["post", "options"]

    def post(self, request):
        require_perm(request.user, services.PAUSE_PERM)
        data = body_dict(request)
        status_obj, changed = services.pause(actor=request.user, reason_code=data.get("reason_code"))
        return Response(_serialize_erp_status(status_obj, user=request.user, changed=changed))


class ShopOrderingResumeView(NoStoreMixin, APIView):
    """POST /api/sales/shop-ordering/resume/ — mở lại nhận đơn Shop (BR-BH-37)."""

    permission_classes = [IsAuthenticated]
    http_method_names = ["post", "options"]

    def post(self, request):
        require_perm(request.user, services.PAUSE_PERM)
        status_obj, changed = services.resume(actor=request.user)
        return Response(_serialize_erp_status(status_obj, user=request.user, changed=changed))


class ShopPublicOrderingStatusView(NoStoreMixin, APIView):
    """GET /api/shop/ordering-status/ — cờ nhận đơn công khai không cache cho Shop (OS-1-AC4, AC9)."""

    permission_classes = [AllowAny]
    throttle_classes = [PublicContentThrottle]
    http_method_names = ["get", "head", "options"]

    def get(self, request):
        return Response(services.public_ordering_dict())
