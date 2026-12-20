"""
Kỳ giá khuyến mãi có hạn của mặt hàng (CR-5, BR-DM-37/39/44; 02b §3.6, §4).

Không xoá bản ghi (bất biến 3, `default_permissions` không có `delete`): kỳ chưa chạy thì huỷ (`cancelled_at`),
kỳ đang chạy thì kết thúc sớm (`ended_at` + lý do) hoặc tự hết hạn theo giờ Việt Nam.
"""
import datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.common.pii import has_long_digit_run

from .items import Item

END_REASON_NOTE_DIGIT_MESSAGE = "Không ghi số điện thoại hay số tài khoản vào ghi chú."


def validate_end_reason_note(value):
    """Bất biến 9 (02b §3.6.2, §8 R8): chặn dãy ≥ 9 chữ số (giống SĐT/số tài khoản) trong ghi chú kết thúc sớm."""
    if has_long_digit_run(value):
        raise ValidationError(END_REASON_NOTE_DIGIT_MESSAGE)


class ItemPromotion(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Sắp chạy"
        RUNNING = "running", "Đang chạy"
        ENDED = "ended", "Đã kết thúc"
        ENDED_EARLY = "ended_early", "Đã kết thúc sớm"
        CANCELLED = "cancelled", "Đã huỷ"

    class EndReason(models.TextChoices):
        OUT_OF_STOCK = "out_of_stock", "Hết hàng"
        OTHER = "other", "Lý do khác"

    item = models.ForeignKey(
        Item,
        on_delete=models.PROTECT,
        related_name="promotions",
        verbose_name="Mặt hàng",
    )
    sale_price = models.DecimalField("Giá khuyến mãi", max_digits=14, decimal_places=2)
    start_date = models.DateField("Từ ngày")
    end_date = models.DateField("Tới ngày")
    ended_at = models.DateTimeField("Kết thúc sớm lúc", null=True, blank=True)
    cancelled_at = models.DateTimeField("Huỷ lúc", null=True, blank=True)
    end_reason = models.CharField(
        "Lý do kết thúc sớm",
        max_length=20,
        choices=EndReason.choices,
        blank=True,
        default="",
    )
    end_reason_note = models.CharField(
        "Ghi chú kết thúc sớm",
        max_length=200,
        blank=True,
        default="",
        validators=[validate_end_reason_note],
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Người tạo",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Giá khuyến mãi"
        verbose_name_plural = "Giá khuyến mãi"
        ordering = ["-start_date", "-id"]
        default_permissions = ("add", "change", "view")
        indexes = [models.Index(fields=["item", "start_date"])]

    def __str__(self):
        return f"{self.item.code} · {self.sale_price} ({self.start_date} – {self.end_date})"

    def status_at(self, now=None) -> str:
        """5 trạng thái không lưu DB, tính theo ngày Việt Nam và trường kết thúc/huỷ (02b §3.6, CR-5-AC17)."""
        if self.cancelled_at is not None:
            return self.Status.CANCELLED
        if self.ended_at is not None:
            return self.Status.ENDED_EARLY
        current = timezone.now() if now is None else now
        today = timezone.localdate(current)
        if today > self.end_date:
            return self.Status.ENDED
        if today < self.start_date:
            return self.Status.SCHEDULED
        return self.Status.RUNNING

    def is_in_effect(self, now=None) -> bool:
        """Kỳ đang hiệu lực tại thời điểm `now` (02b §2.2 bước 3, §4)."""
        if self.cancelled_at is not None:
            return False
        current = timezone.now() if now is None else now
        if self.ended_at is not None and self.ended_at <= current:
            return False
        today = timezone.localdate(current)
        return self.start_date <= today <= self.end_date

    def effective_end_date(self) -> datetime.date:
        """Ngày kết thúc thực tế theo giờ Việt Nam: ngày của `ended_at` nếu kết thúc sớm, ngược lại `end_date` (02b §2.2 bước 5, §4)."""
        if self.ended_at is not None:
            return timezone.localdate(self.ended_at)
        return self.end_date
