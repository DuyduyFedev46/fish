"""Trạng thái nhận đơn Shop (OS-1, BR-BH-37)."""
from django.conf import settings
from django.db import models


class ShopOrderingStatus(models.Model):
    """Trạng thái nhận đơn Shop (OS-1, BR-BH-37). Chỉ một dòng pk=1. Lịch sử ở AuditLog."""

    class Reason(models.TextChoices):
        PAYMENT_ISSUE = "PAYMENT_ISSUE", "Thanh toán đang trục trặc"
        SYSTEM_ISSUE = "SYSTEM_ISSUE", "Hệ thống đang trục trặc"
        STOCK_UPDATE = "STOCK_UPDATE", "Đang cập nhật hàng"
        DELIVERY_UNAVAILABLE = "DELIVERY_UNAVAILABLE", "Tạm chưa giao được"
        OTHER = "OTHER", "Lý do khác"

    SINGLETON_PK = 1

    is_paused = models.BooleanField("Đang tạm ngưng", default=False)
    paused_at = models.DateTimeField("Tạm ngưng từ", null=True, blank=True)
    paused_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Người bấm tạm ngưng",
    )
    reason_code = models.CharField("Lý do", max_length=24, choices=Reason.choices, blank=True, default="")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Trạng thái nhận đơn Shop"
        verbose_name_plural = "Trạng thái nhận đơn Shop"
        permissions = [("pause_shop_ordering", "Tạm ngưng và mở lại nhận đơn Shop")]

    def __str__(self):
        return "Shop đang tạm ngưng nhận đơn" if self.is_paused else "Shop đang nhận đơn"
