"""
Lệnh cấp mã chỉ xem 256 bit cho đội trực osin (02b §2.2).
Chạy trên máy người vận hành, không cần DB, không ghi file, không ghi nhật ký.
"""
import secrets

from django.core.management.base import BaseCommand

from apps.osin_portal.auth import hash_portal_key


class Command(BaseCommand):
    help = "Sinh mã chỉ xem 256 bit và băm SHA-256 cho cổng osin_portal (không đụng DB, không ghi file)."
    requires_system_checks = []

    def handle(self, *args, **options):
        raw_key = secrets.token_urlsafe(32)
        digest = hash_portal_key(raw_key)
        self.stdout.write(f"OSIN_PORTAL_KEY={raw_key}")
        self.stdout.write(f"OSIN_PORTAL_KEY_SHA256={digest}")
        self.stdout.write(
            "Lưu ý: mã gốc chỉ in một lần, dán vào kho bí mật phía nhà máy osin; "
            "đặt OSIN_PORTAL_KEY_SHA256 và OSIN_PORTAL_ENV (staging hoặc production) lên Cloud Run."
        )
