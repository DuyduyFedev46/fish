"""
Giám sát sức khoẻ job xử lý thời hạn Gọi xác nhận (02b §5.2).
Exit code 1 nếu phát hiện:
1. Task PENDING quá first_unreachable_at + W + 10' mà chưa chuyển ESCALATED
2. (Khi CONFIRMATION_AUTO_CANCEL_ENABLED=1) Task ESCALATED quá escalated_at + D + 10' mà chưa tự huỷ
"""
import logging

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.delivery.confirmation.job_health import stale_confirmation_task_counts

logger = logging.getLogger("cangca.delivery.confirmation")


class Command(BaseCommand):
    help = "Kiểm tra sức khoẻ của job xử lý thời hạn Gọi xác nhận (exit 1 nếu job có dấu hiệu chết)."

    def add_arguments(self, parser):
        parser.add_argument("--grace-minutes", type=int, default=10, help="Số phút trễ cho phép (mặc định 10).")

    def handle(self, *args, **options):
        now = timezone.now()
        grace = options.get("grace_minutes", 10)

        window_mins = getattr(settings, "CONFIRMATION_UNREACHABLE_WINDOW_MINUTES", 30)
        decision_mins = getattr(settings, "CONFIRMATION_MANAGER_DECISION_MINUTES", 30)

        stale_pending, stale_escalated = stale_confirmation_task_counts(now, grace)

        if stale_pending > 0:
            msg = (
                f"CẢNH BÁO: Có {stale_pending} task xác nhận đơn PENDING quá hạn "
                f">{window_mins + grace} phút chưa được chuyển Quản lý (job process_confirmation_deadlines có thể đã chết)."
            )
            logger.error(msg)
            self.stderr.write(self.style.ERROR(msg))
            raise SystemExit(1)

        if stale_escalated > 0:
            msg = (
                f"CẢNH BÁO: Có {stale_escalated} task xác nhận đơn ESCALATED quá hạn "
                f">{decision_mins + grace} phút chưa được tự huỷ."
            )
            logger.error(msg)
            self.stderr.write(self.style.ERROR(msg))
            raise SystemExit(1)

        self.stdout.write(self.style.SUCCESS("Job confirmation deadlines khoẻ (không có task quá hạn tồn đọng)."))
