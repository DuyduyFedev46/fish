"""
Ghi và đọc mốc chạy job nền trong bộ nhớ đệm dùng chung cho `osin_portal` (S4, 02b D8, §3.1a).
Lỗi cache được bắt và ghi cảnh báo kỹ thuật (chỉ tên lớp lỗi), tuyệt đối không làm hỏng job chính.
"""
import logging

from django.core.cache import cache
from django.utils import timezone

from apps.common.formatting import iso_utc

HEARTBEAT_TIMEOUT_SECONDS = 7 * 24 * 60 * 60
logger = logging.getLogger("cangca.osin_portal")


def _heartbeat_cache_key(name: str) -> str:
    return f"osin_portal:{name}_last_run_at"


def mark_job_run(name: str, *, now=None) -> None:
    """Ghi mốc hoàn tất job `name` dạng ISO 8601 UTC vào cache (giữ tối đa 7 ngày)."""
    timestamp = iso_utc(now or timezone.now())
    try:
        cache.set(_heartbeat_cache_key(name), timestamp, timeout=HEARTBEAT_TIMEOUT_SECONDS)
    except Exception as exc:
        logger.warning("osin portal heartbeat write failed job=%s error=%s", name, type(exc).__name__)


def last_job_run(name: str) -> str | None:
    """Đọc mốc chạy gần nhất của job `name`; chưa chạy hoặc lỗi cache -> `None`."""
    try:
        value = cache.get(_heartbeat_cache_key(name))
    except Exception as exc:
        logger.warning("osin portal heartbeat read failed job=%s error=%s", name, type(exc).__name__)
        return None
    return value if isinstance(value, str) and value else None
