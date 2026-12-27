"""
Xác thực mã chỉ xem SHA-256 và giới hạn tần suất theo IP cho cổng `osin_portal` (S4-AC3, 02b §1.3, §2, §6).
"""
import hashlib
import hmac
import re

from django.conf import settings
from rest_framework import status
from rest_framework.exceptions import APIException

from apps.common.throttling import SettingsRateThrottle

VALID_PORTAL_ENVS = ("staging", "production")
_HEX_CHARS = frozenset("0123456789abcdef")
_RAW_KEY_RE = re.compile(r"^[A-Za-z0-9_-]{40,100}$")


class PortalUnauthorized(APIException):
    """Lỗi 401 thống nhất cho mọi lời gọi thiếu hoặc sai mã chỉ xem (02b §1.3)."""

    status_code = status.HTTP_401_UNAUTHORIZED
    default_detail = "Không có quyền."
    default_code = "unauthorized"
    render_code = True


class OsinPortalIpThrottle(SettingsRateThrottle):
    """Giới hạn tần suất theo IP (`60/min` mặc định), chạy trước bước kiểm mã (02b §2.4)."""

    scope = "osin_portal_ip"


def hash_portal_key(raw_key: str) -> str:
    """Băm SHA-256 dạng 64 ký tự hex chữ thường cho mã gốc."""
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def configured_portal_env() -> str | None:
    """Đọc `OSIN_PORTAL_ENV`; chỉ chấp nhận đúng `staging` hoặc `production`."""
    raw_env = getattr(settings, "OSIN_PORTAL_ENV", "")
    if isinstance(raw_env, str) and raw_env in VALID_PORTAL_ENVS:
        return raw_env
    return None


def configured_key_hashes() -> list[str]:
    """Đọc tối đa 2 băm SHA-256 hợp lệ từ `settings.OSIN_PORTAL_KEY_SHA256` (chuỗi phẩy hoặc danh sách)."""
    raw = getattr(settings, "OSIN_PORTAL_KEY_SHA256", ())
    if isinstance(raw, str):
        candidates = [item.strip().lower() for item in raw.split(",") if item.strip()][:2]
    elif isinstance(raw, (list, tuple)):
        candidates = [str(item).strip().lower() for item in list(raw)[:2] if str(item).strip()]
    else:
        return []
    return [item for item in candidates if len(item) == 64 and set(item) <= _HEX_CHARS]


def portal_key_ok(auth_header: str) -> bool:
    """Kiểm tra `Authorization: Bearer <mã>` hằng thời gian; cổng tắt khi thiếu băm hoặc sai `OSIN_PORTAL_ENV`."""
    if configured_portal_env() is None:
        return False
    hashes = configured_key_hashes()
    if not hashes:
        return False
    if not isinstance(auth_header, str) or len(auth_header) <= 7:
        return False
    if auth_header[:7].lower() != "bearer ":
        return False
    raw_key = auth_header[7:]
    if not _RAW_KEY_RE.fullmatch(raw_key):
        return False
    candidate_digest = hash_portal_key(raw_key).encode("ascii")
    matched = False
    for expected in hashes:
        if hmac.compare_digest(candidate_digest, expected.encode("ascii")):
            matched = True
    return matched
