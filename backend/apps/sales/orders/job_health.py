"""
Truy vấn dùng chung kiểm tra đơn giữ chỗ quá hạn chưa có tiền về bị treo (BR-BH-04, 02b §3.1a).
Dùng chung cho lệnh `check_ttl_job_health` và view `health` của `osin_portal`.
"""
from django.conf import settings
from django.utils import timezone

from apps.sales.models import SalesOrder
from apps.sales.payments.services import received_payment_exists


def stale_booked_order_count(now=None, grace_minutes: int | None = None) -> int:
    """Đếm số đơn `BOOKED` chưa có tiền về đã quá `booked_expires_at` lâu hơn `grace_minutes` phút."""
    if now is None:
        now = timezone.now()
    if grace_minutes is None:
        grace_minutes = settings.TTL_JOB_HEALTH_GRACE_MINUTES
    threshold = now - timezone.timedelta(minutes=grace_minutes)
    return (
        SalesOrder.objects.filter(
            status=SalesOrder.Status.BOOKED,
            booked_expires_at__lt=threshold,
        )
        .exclude(received_payment_exists())
        .count()
    )
