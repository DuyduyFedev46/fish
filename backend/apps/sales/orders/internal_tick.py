"""
TICK-01 (2026-12-12-toi-uu-chi-phi): Endpoint nội bộ chạy việc định kỳ từ Cloud Scheduler.

Thay Cloud Run Job `cangca-ttl` bằng lời gọi HTTP POST 10–15 phút/lần vào `cangca-api`:
- Xác thực bằng `X-Internal-Token` dùng chung với `SepayGatewayIpnInternalView`.
- Gọi `services.cancel_unpaid_expired()` (BR-BH-03/04, idempotent), vừa nhả giữ chỗ đơn quá TTL
  vừa thực thi truy vấn SQL thật để giữ ấm container và tránh Supabase Free tự tạm dừng.
- Bất biến 9: chỉ trả `{"ok": true, "cancelled": <int>}`, tuyệt đối không trả hay ghi log mã đơn,
  tên, SĐT, địa chỉ khách.
"""
import logging

from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.sales.payments.internal_api import check_internal_token

from . import services

logger = logging.getLogger("cangca.sales.ttl")


class PeriodicTickInternalView(APIView):
    """POST /api/internal/jobs/periodic-tick/ — kích hoạt dọn đơn giữ chỗ quá TTL định kỳ."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        auth_error = check_internal_token(request)
        if auth_error is not None:
            return auth_error
        cancelled = services.cancel_unpaid_expired()
        if cancelled:
            logger.info("Đã tự huỷ %s đơn quá hạn giữ chỗ.", cancelled)
        return Response({"ok": True, "cancelled": cancelled})
