"""
Nghiệp vụ tạm ngưng và mở lại nhận đơn Shop (OS-1, BR-BH-37, 02b §2.1, §3.1).

- Không dùng bộ nhớ đệm: mỗi lần kiểm đọc thẳng dòng pk=1 trong DB để mở lại có hiệu lực ngay.
- TransactionTestCase có thể xoá bảng: không có dòng pk=1 được coi là đang nhận đơn; khi ghi dùng
  `get_or_create(pk=1)` rồi khoá dòng `select_for_update` (không kèm `select_related`).
- Lý do lấy từ danh sách cố định, không có chữ tự do (bất biến 9).
"""
from django.db import transaction
from django.utils import timezone

from apps.common.audit import record_audit
from apps.common.exceptions import BusinessError
from apps.common.formatting import iso_utc
from apps.sales.models import ShopOrderingStatus

PAUSE_PERM = "sales.pause_shop_ordering"
PAUSE_REASON_INVALID_CODE = "SHOP_PAUSE_REASON_INVALID"
SHOP_PAUSED_CODE = "SHOP_PAUSED"
SHOP_PAUSED_MESSAGE = "Cá Về tạm ngưng nhận đơn online."


class ShopPaused(BusinessError):
    """Lỗi 503 khi Shop đang tạm ngưng nhận đơn mới (OS-1, BR-BH-37)."""

    http_status = 503

    def __init__(self, *, paused_at=None):
        super().__init__(
            SHOP_PAUSED_MESSAGE,
            code=SHOP_PAUSED_CODE,
            status_code=503,
            extra={"paused_since": iso_utc(paused_at)},
        )


def current_status() -> ShopOrderingStatus | None:
    """Đọc thẳng DB trạng thái nhận đơn hiện tại (pk=1), không qua cache."""
    return (
        ShopOrderingStatus.objects.select_related("paused_by__staff_profile")
        .filter(pk=ShopOrderingStatus.SINGLETON_PK)
        .first()
    )


def is_paused() -> bool:
    """True khi đang tạm ngưng nhận đơn; không có dòng pk=1 -> False (đang mở)."""
    status = current_status()
    return bool(status is not None and status.is_paused)


def ensure_ordering_open() -> None:
    """Chặn tạo đơn mới khi đang tạm ngưng (raise ShopPaused 503)."""
    status = current_status()
    if status is not None and status.is_paused:
        raise ShopPaused(paused_at=status.paused_at)


def public_ordering_dict() -> dict:
    """Khối công khai cho site-info và /api/shop/ordering-status/: đúng 2 khoá, không người bấm, không lý do."""
    status = current_status()
    if status is not None and status.is_paused:
        return {
            "paused": True,
            "paused_since": iso_utc(status.paused_at),
        }
    return {
        "paused": False,
        "paused_since": None,
    }


@transaction.atomic
def pause(*, actor, reason_code) -> tuple[ShopOrderingStatus, bool]:
    """Tạm ngưng nhận đơn Shop. Đã tạm ngưng -> không đổi, changed=False, không ghi AuditLog."""
    valid_codes = set(ShopOrderingStatus.Reason.values)
    clean_code = reason_code.strip() if isinstance(reason_code, str) else ""
    if clean_code not in valid_codes:
        raise BusinessError("Lý do tạm ngưng không hợp lệ (BR-BH-37).", code=PAUSE_REASON_INVALID_CODE)

    ShopOrderingStatus.objects.get_or_create(pk=ShopOrderingStatus.SINGLETON_PK)
    status = ShopOrderingStatus.objects.select_for_update().get(pk=ShopOrderingStatus.SINGLETON_PK)
    if status.is_paused:
        return status, False

    status.is_paused = True
    status.paused_at = timezone.now()
    status.paused_by = actor
    status.reason_code = clean_code
    status.save(update_fields=["is_paused", "paused_at", "paused_by", "reason_code", "updated_at"])
    record_audit(
        "pause_shop_ordering",
        actor=actor,
        obj=status,
        changes={"is_paused": {"from": False, "to": True}, "reason_code": clean_code},
    )
    return status, True


@transaction.atomic
def resume(*, actor) -> tuple[ShopOrderingStatus, bool]:
    """Mở lại nhận đơn Shop. Đang mở sẵn -> không đổi, changed=False, không ghi AuditLog."""
    ShopOrderingStatus.objects.get_or_create(pk=ShopOrderingStatus.SINGLETON_PK)
    status = ShopOrderingStatus.objects.select_for_update().get(pk=ShopOrderingStatus.SINGLETON_PK)
    if not status.is_paused:
        return status, False

    now = timezone.now()
    paused_minutes = max(int((now - status.paused_at).total_seconds() // 60), 0) if status.paused_at else 0
    previous_reason = status.reason_code

    status.is_paused = False
    status.paused_at = None
    status.paused_by = None
    status.reason_code = ""
    status.save(update_fields=["is_paused", "paused_at", "paused_by", "reason_code", "updated_at"])
    record_audit(
        "resume_shop_ordering",
        actor=actor,
        obj=status,
        changes={
            "is_paused": {"from": True, "to": False},
            "paused_minutes": paused_minutes,
            "reason_code": previous_reason,
        },
    )
    return status, True
