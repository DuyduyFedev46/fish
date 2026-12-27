"""
TICK-01 (2026-12-12-toi-uu-chi-phi) & CV-1 (2026-12-28-tick-confirmation):
Endpoint nội bộ chạy việc định kỳ từ Cloud Scheduler.

Thay Cloud Run Job `cangca-ttl` / `process_confirmation_deadlines` bằng lời gọi HTTP POST
10–15 phút/lần vào `cangca-api`:
- Xác thực bằng `X-Internal-Token` dùng chung với `SepayGatewayIpnInternalView`.
- Bước 1: gọi `services.cancel_unpaid_expired()` (BR-BH-03/04, idempotent), vừa nhả giữ chỗ
  đơn quá TTL vừa thực thi truy vấn SQL thật để giữ ấm container và tránh Supabase Free tự tạm dừng.
- Bước 2 (CV-1, ngày 28/12): gọi `escalate_expired_windows(now=now)` (CS-07) và
  `auto_cancel_overdue(now=now)` (CS-08, tự kiểm cờ `CONFIRMATION_AUTO_CANCEL_ENABLED`)
  trong khối `try/except Exception` độc lập để lỗi bước gọi xác nhận không làm mất kết quả bước TTL.
- Bất biến 9: chỉ trả
  `{"ok": true, "cancelled": <int>, "escalated": <int>, "auto_cancelled": <int>, "blocked": <int>, "confirmation_ok": <bool>}`,
  log lỗi chỉ ghi tên lớp ngoại lệ (`type(exc).__name__`), tuyệt đối không trả hay ghi log mã đơn,
  tên, SĐT, địa chỉ khách.
"""
import logging

from django.utils import timezone
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.delivery.confirmation import services as confirmation_services
from apps.osin_portal.heartbeat import mark_job_run
from apps.sales.payments.internal_api import check_internal_token

from . import services

logger = logging.getLogger("cangca.sales.ttl")


class PeriodicTickInternalView(APIView):
    """POST /api/internal/jobs/periodic-tick/ — dọn đơn quá TTL và quét hạn gọi xác nhận định kỳ (TICK-01, CV-1)."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        auth_error = check_internal_token(request)
        if auth_error is not None:
            return auth_error
        cancelled = services.cancel_unpaid_expired()
        if cancelled:
            logger.info("Đã tự huỷ %s đơn quá hạn giữ chỗ.", cancelled)

        escalated = 0
        auto_cancelled = 0
        blocked = 0
        confirmation_ok = True
        try:
            now = timezone.now()
            escalated = confirmation_services.escalate_expired_windows(now=now)
            auto_result = confirmation_services.auto_cancel_overdue(now=now)
            auto_cancelled = auto_result.get("cancelled", 0)
            blocked = auto_result.get("blocked", 0)
            if escalated or auto_cancelled or blocked:
                logger.info(
                    "Đã chuyển Quản lý %s phiếu gọi quá hạn; tự huỷ %s đơn; chặn %s đơn.",
                    escalated,
                    auto_cancelled,
                    blocked,
                )
            mark_job_run("confirmation_job")
        except Exception as exc:
            confirmation_ok = False
            logger.error("Bước quét hạn gọi xác nhận gặp lỗi: %s", type(exc).__name__)

        return Response(
            {
                "ok": True,
                "cancelled": cancelled,
                "escalated": escalated,
                "auto_cancelled": auto_cancelled,
                "blocked": blocked,
                "confirmation_ok": confirmation_ok,
            }
        )
