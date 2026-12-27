"""Serializer tường minh cho trạng thái nhận đơn Shop trong ERP (OS-1, 02b §2.2)."""
from rest_framework import serializers

from apps.common.formatting import iso_utc
from apps.sales.models import ShopOrderingStatus

from .services import PAUSE_PERM


class ShopOrderingStatusSerializer(serializers.Serializer):
    """
    Trạng thái nhận đơn Shop cho ERP:
    - `paused_by` chỉ lộ khi người gọi có `sales.pause_shop_ordering`; vai khác nhận `null` (thu tối thiểu).
    - `changed` chỉ gắn thêm ở phản hồi POST pause/resume.
    - Khai field tường minh, không dùng `__all__`.
    """

    is_paused = serializers.BooleanField(read_only=True)
    paused_at = serializers.SerializerMethodField()
    reason_code = serializers.CharField(read_only=True)
    reason_label = serializers.SerializerMethodField()
    paused_by = serializers.SerializerMethodField()
    can_toggle = serializers.SerializerMethodField()
    reasons = serializers.SerializerMethodField()

    def _can_toggle(self) -> bool:
        user = self.context.get("user")
        return bool(user and user.is_authenticated and user.has_perm(PAUSE_PERM))

    def get_paused_at(self, obj: ShopOrderingStatus):
        return iso_utc(obj.paused_at)

    def get_reason_label(self, obj: ShopOrderingStatus) -> str:
        return obj.get_reason_code_display() if obj.reason_code else ""

    def get_paused_by(self, obj: ShopOrderingStatus):
        if not self._can_toggle() or obj.paused_by_id is None:
            return None
        user = obj.paused_by
        profile = getattr(user, "staff_profile", None)
        return {
            "id": user.pk,
            "display_name": getattr(profile, "display_name", "") or user.username,
        }

    def get_can_toggle(self, obj: ShopOrderingStatus) -> bool:
        return self._can_toggle()

    def get_reasons(self, obj: ShopOrderingStatus) -> list[dict]:
        return [{"code": code, "label": str(label)} for code, label in ShopOrderingStatus.Reason.choices]

    def to_representation(self, instance):
        if instance is None:
            instance = ShopOrderingStatus(pk=ShopOrderingStatus.SINGLETON_PK, is_paused=False)
        data = super().to_representation(instance)
        if "changed" in self.context:
            data["changed"] = bool(self.context["changed"])
        return data
