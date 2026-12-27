"""
View cổng chỉ xem `GET /api/osin/v1/<view_name>` cho đội trực osin (S4, S10, 02b §1–§3).
"""
import logging

from django.conf import settings
from django.db import DatabaseError, connection, transaction
from django.utils import timezone
from rest_framework.permissions import AllowAny
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.api import NoStoreMixin

from .auth import OsinPortalIpThrottle, PortalUnauthorized, portal_key_ok
from .builders import (
    build_call_tasks,
    build_health,
    build_holding_orders,
    build_ordering_pause,
    build_payment_mismatches,
    build_release,
    make_envelope,
)

logger = logging.getLogger("cangca.osin_portal")

IMPLEMENTED_VIEWS = {
    "health": build_health,
    "payment_mismatches": build_payment_mismatches,
    "holding_orders": build_holding_orders,
    "call_tasks": build_call_tasks,
    "ordering_pause": build_ordering_pause,
    "release": build_release,
}

UNIMPLEMENTED_VIEWS = frozenset(
    {
        "reported_paid",
        "checkout_errors",
        "bank_feed",
    }
)

# Những view đọc thẳng bảng chứng từ cần bọc giao dịch chỉ đọc và giới hạn thời gian truy vấn (02b §3.0).
# `health` tự xử lý lỗi DB để vẫn trả 200 (02b §3.1); `release` không chạm DB (02b §3.6).
_DB_TRANSACTION_VIEWS = frozenset(
    {
        "payment_mismatches",
        "holding_orders",
        "call_tasks",
        "ordering_pause",
    }
)


def _execute_in_readonly_transaction(builder, *, now):
    """Chạy `builder` trong `transaction.atomic()` chỉ đọc với `statement_timeout` trên PostgreSQL (02b §3.0)."""
    with transaction.atomic():
        if connection.vendor == "postgresql":
            timeout_ms = max(int(settings.OSIN_PORTAL_STATEMENT_TIMEOUT_MS), 1)
            with connection.cursor() as cursor:
                if not connection.savepoint_ids:
                    cursor.execute("SET TRANSACTION READ ONLY")
                cursor.execute(f"SET LOCAL statement_timeout = '{timeout_ms}ms'")
        return builder(now=now)


class OsinPortalView(NoStoreMixin, APIView):
    """Endpoint duy nhất `/api/osin/v1/<view_name>` theo hợp đồng `osin.portal/v1`."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [OsinPortalIpThrottle]
    renderer_classes = [JSONRenderer]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not portal_key_ok(request.headers.get("Authorization", "")):
            logger.warning("osin portal rejected key view=%s", kwargs.get("view_name", ""))
            raise PortalUnauthorized()

    def get(self, request, view_name: str):
        now = timezone.now()
        if view_name in UNIMPLEMENTED_VIEWS:
            return Response(
                make_envelope(view_name=view_name, now=now, complete=False, items=[]),
                status=501,
            )

        builder = IMPLEMENTED_VIEWS.get(view_name)
        if builder is None:
            return Response(
                {"detail": "Không có view này.", "code": "unknown_view"},
                status=404,
            )

        if view_name not in _DB_TRANSACTION_VIEWS:
            return Response(builder(now=now), status=200)

        try:
            payload = _execute_in_readonly_transaction(builder, now=now)
        except DatabaseError:
            return Response(
                make_envelope(view_name=view_name, now=now, complete=False, items=[]),
                status=503,
            )
        return Response(payload, status=200)
