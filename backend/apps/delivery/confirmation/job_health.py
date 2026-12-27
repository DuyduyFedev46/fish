"""
Truy vấn dùng chung đếm việc gọi xác nhận quá hạn xử lý bị treo (02b §3.1a).
Dùng chung cho lệnh `check_confirmation_job_health` và view `health` của `osin_portal`.
"""
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from apps.delivery.models import ConfirmationTask, DeliveryNote


def stale_confirmation_task_counts(now=None, grace_minutes: int = 10) -> tuple[int, int]:
    """Trả `(stale_pending, stale_escalated)` theo ngưỡng cửa sổ gọi và hạn quyết định Quản lý."""
    if now is None:
        now = timezone.now()

    window_mins = settings.CONFIRMATION_UNREACHABLE_WINDOW_MINUTES
    decision_mins = settings.CONFIRMATION_MANAGER_DECISION_MINUTES
    auto_cancel_enabled = settings.CONFIRMATION_AUTO_CANCEL_ENABLED

    pending_cutoff = now - timedelta(minutes=window_mins + grace_minutes)
    stale_pending = ConfirmationTask.objects.filter(
        state=ConfirmationTask.State.PENDING,
        attempts__gte=1,
        first_unreachable_at__isnull=False,
        first_unreachable_at__lt=pending_cutoff,
        note__status=DeliveryNote.Status.CONFIRMING,
    ).count()

    stale_escalated = 0
    if auto_cancel_enabled:
        escalated_cutoff = now - timedelta(minutes=decision_mins + grace_minutes)
        stale_escalated = ConfirmationTask.objects.filter(
            state=ConfirmationTask.State.ESCALATED,
            escalation_reason__in=(
                ConfirmationTask.EscalationReason.UNREACHABLE,
                ConfirmationTask.EscalationReason.WRONG_NUMBER,
            ),
            auto_cancel_blocked_code="",
            escalated_at__isnull=False,
            escalated_at__lt=escalated_cutoff,
            note__status=DeliveryNote.Status.CONFIRMING,
        ).count()

    return stale_pending, stale_escalated
