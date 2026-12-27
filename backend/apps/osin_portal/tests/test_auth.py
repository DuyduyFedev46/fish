"""
Kiểm thử xác thực, phân quyền, giới hạn tần suất, chỉ đọc và nhật ký cho cổng chỉ xem osin (S4-AC1, S4-AC3, S4-AC4, S4-AC5, S4-AC6, 02b §1–§2, §8).
Toàn bộ dữ liệu dùng trong test là dữ liệu giả (bất biến 9).
"""
from decimal import Decimal
import hashlib

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from apps.accounts import roles
from apps.accounts.models import AuditLog
from apps.ai.policy.rules import FORBIDDEN_PREFIXES, is_url_forbidden
from apps.ai.registry.discovery import get_registry
from apps.common.tests.fixtures import make_user
from apps.common.tests.throttle_defaults import default_throttle_rates
from apps.sales.models import Customer, PaymentTransaction, Refund, SalesOrder

RAW_KEY_1 = "osin_portal_test_key_primary_0123456789abcdef"
RAW_KEY_2 = "osin_portal_test_key_rotated_fedcba9876543210"
RAW_KEY_3 = "osin_portal_test_key_dropped_1122334455667788"
WRONG_KEY = "osin_portal_wrong_secret_key_9999999999999999"

HASH_1 = hashlib.sha256(RAW_KEY_1.encode("utf-8")).hexdigest()
HASH_2 = hashlib.sha256(RAW_KEY_2.encode("utf-8")).hexdigest()
HASH_3 = hashlib.sha256(RAW_KEY_3.encode("utf-8")).hexdigest()

EXPECTED_401_BODY = {"detail": "Không có quyền.", "code": "unauthorized"}


@override_settings(
    OSIN_PORTAL_KEY_SHA256=[HASH_1],
    OSIN_PORTAL_ENV="staging",
    SEPAY_ENV="SANDBOX",
    APP_VERSION="api:v36",
)
class OsinPortalAuthTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def tearDown(self):
        cache.clear()

    def _auth(self, key: str = RAW_KEY_1, scheme: str = "Bearer") -> dict[str, str]:
        return {"HTTP_AUTHORIZATION": f"{scheme} {key}"}

    def test_s4_ac3_missing_header_wrong_prefix_and_wrong_key_return_401(self):
        """S4-AC3: Thiếu header, sai tiền tố, sai định dạng mã, hoặc sai mã đều trả 401 giống hệt."""
        bad_headers = [
            {},
            {"HTTP_AUTHORIZATION": ""},
            {"HTTP_AUTHORIZATION": "Bearer"},
            {"HTTP_AUTHORIZATION": "Bearer   "},
            {"HTTP_AUTHORIZATION": f"Token {RAW_KEY_1}"},
            {"HTTP_AUTHORIZATION": f"Basic {RAW_KEY_1}"},
            {"HTTP_AUTHORIZATION": "Bearer too_short_key"},
            {"HTTP_AUTHORIZATION": "Bearer " + ("a" * 101)},
            {"HTTP_AUTHORIZATION": "Bearer invalid$chars$in$token$01234567890123456789"},
            self._auth(WRONG_KEY),
        ]
        for headers in bad_headers:
            with self.subTest(headers=headers):
                resp = self.client.get("/api/osin/v1/health", **headers)
                self.assertEqual(resp.status_code, 401)
                self.assertEqual(resp.json(), EXPECTED_401_BODY)

    def test_s4_ac1_case_insensitive_bearer_and_optional_trailing_slash(self):
        """S4-AC1: Tiền tố Bearer không phân biệt hoa thường; nhận cả URL có và không có dấu / cuối."""
        for scheme in ("Bearer", "bearer", "BEARER"):
            for url in ("/api/osin/v1/health", "/api/osin/v1/health/"):
                with self.subTest(scheme=scheme, url=url):
                    resp = self.client.get(url, **self._auth(RAW_KEY_1, scheme=scheme))
                    self.assertEqual(resp.status_code, 200)
                    self.assertEqual(resp.json()["schema"], "osin.portal/v1")
                    self.assertEqual(resp.headers.get("Cache-Control"), "no-store")

    def test_s4_ac3_portal_disabled_when_hash_empty_invalid_or_env_invalid(self):
        """S4-AC3 (02b §2.1, §6): Biến băm rỗng/sai hex hoặc OSIN_PORTAL_ENV thiếu/sai -> cổng tắt (401)."""
        disabled_configs = [
            {"OSIN_PORTAL_KEY_SHA256": []},
            {"OSIN_PORTAL_KEY_SHA256": ""},
            {"OSIN_PORTAL_KEY_SHA256": ["not-valid-hex"]},
            {"OSIN_PORTAL_ENV": ""},
            {"OSIN_PORTAL_ENV": "development"},
            {"OSIN_PORTAL_ENV": "SANDBOX"},
        ]
        for cfg in disabled_configs:
            with self.subTest(cfg=cfg), override_settings(**cfg):
                resp = self.client.get("/api/osin/v1/health", **self._auth(RAW_KEY_1))
                self.assertEqual(resp.status_code, 401)
                self.assertEqual(resp.json(), EXPECTED_401_BODY)

    @override_settings(OSIN_PORTAL_KEY_SHA256=f"{HASH_1},{HASH_2},{HASH_3}")
    def test_s4_ac1_key_rotation_accepts_first_two_hashes_only(self):
        """02b §2.1: Xoay mã cho phép tối đa 2 băm cách nhau dấu phẩy; băm thứ 3 bị bỏ qua."""
        self.assertEqual(self.client.get("/api/osin/v1/health", **self._auth(RAW_KEY_1)).status_code, 200)
        self.assertEqual(self.client.get("/api/osin/v1/health", **self._auth(RAW_KEY_2)).status_code, 200)
        self.assertEqual(self.client.get("/api/osin/v1/health", **self._auth(RAW_KEY_3)).status_code, 401)

    def test_s4_ac3_wrong_key_returns_identical_401_for_any_view_and_any_method(self):
        """S4-AC3: Sai mã với view có, view chưa làm, view lạ và mọi phương thức đều trả cùng 401, không lộ gì."""
        urls = [
            "/api/osin/v1/health",
            "/api/osin/v1/payment_mismatches",
            "/api/osin/v1/reported_paid",
            "/api/osin/v1/totally_unknown_view",
        ]
        methods = ("get", "post", "put", "patch", "delete")
        for url in urls:
            for method_name in methods:
                with self.subTest(url=url, method=method_name):
                    fn = getattr(self.client, method_name)
                    resp = fn(url, **self._auth(WRONG_KEY))
                    self.assertEqual(resp.status_code, 401)
                    self.assertEqual(resp.json(), EXPECTED_401_BODY)

    def test_s4_ac3_erp_tokens_for_all_five_groups_cannot_access_portal(self):
        """02b §2.3, §7: Token nhân viên của đủ 5 Group gửi dạng Token hoặc Bearer đều bị từ chối 401."""
        for idx, role_name in enumerate(roles.ALL_ROLES):
            user = make_user(f"staff_portal_check_{idx}", role_name)
            token, _ = Token.objects.get_or_create(user=user)
            for scheme in ("Token", "Bearer"):
                with self.subTest(role=role_name, scheme=scheme):
                    resp = self.client.get(
                        "/api/osin/v1/health",
                        HTTP_AUTHORIZATION=f"{scheme} {token.key}",
                    )
                    self.assertEqual(resp.status_code, 401)
                    self.assertEqual(resp.json(), EXPECTED_401_BODY)

    def test_s4_ac3_portal_key_cannot_access_other_protected_apis(self):
        """02b §2.3, §7: Mã cổng gửi Bearer vào các API nội bộ/ERP khác đều bị từ chối 401."""
        other_urls = (
            "/api/sales/orders/",
            "/api/sales/payments/",
            "/api/dashboard/attention/",
            "/api/staff/",
        )
        for url in other_urls:
            with self.subTest(url=url):
                resp = self.client.get(url, **self._auth(RAW_KEY_1))
                self.assertEqual(resp.status_code, 401)

    def test_s4_ac4_non_get_methods_return_405_and_keep_database_unchanged(self):
        """S4-AC4: Mã đúng nhưng dùng POST/PUT/PATCH/DELETE -> 405; số dòng chứng từ và AuditLog giữ nguyên."""
        customer = Customer.objects.create(
            phone="0900000111", name="Khách Giả Chỉ Đọc", default_address="Số 1 Đường Giả"
        )
        order = SalesOrder.objects.create(
            code="SO261228-AA11BB",
            customer=customer,
            status=SalesOrder.Status.BOOKED,
            delivery_address="Số 1 Đường Giả",
            phone="0900000111",
            total_amount=Decimal("150000"),
            booked_expires_at=timezone.now() + timezone.timedelta(minutes=20),
        )
        payment = PaymentTransaction.objects.create(
            bank_txn_id="TXN-FAKE-READONLY-1",
            sales_order=order,
            amount=Decimal("100000"),
            match_status=PaymentTransaction.MatchStatus.UNDERPAID,
            resolution_status=PaymentTransaction.ResolutionStatus.OPEN,
            received_at=timezone.now(),
        )
        Refund.objects.create(
            payment_transaction=payment,
            amount=Decimal("100000"),
            status=Refund.Status.PENDING,
        )

        counts_before = (
            SalesOrder.objects.count(),
            PaymentTransaction.objects.count(),
            Refund.objects.count(),
            AuditLog.objects.count(),
        )

        all_views = (
            "health",
            "payment_mismatches",
            "holding_orders",
            "call_tasks",
            "ordering_pause",
            "release",
        )
        for view_name in all_views:
            url = f"/api/osin/v1/{view_name}"
            # GET cũng không ghi AuditLog (D9)
            get_resp = self.client.get(url, **self._auth(RAW_KEY_1))
            self.assertEqual(get_resp.status_code, 200)
            for method_name in ("post", "put", "patch", "delete"):
                fn = getattr(self.client, method_name)
                resp = fn(url, {"tamper": True}, format="json", **self._auth(RAW_KEY_1))
                self.assertEqual(resp.status_code, 405)

        counts_after = (
            SalesOrder.objects.count(),
            PaymentTransaction.objects.count(),
            Refund.objects.count(),
            AuditLog.objects.count(),
        )
        self.assertEqual(counts_before, counts_after)

    def test_s4_ac5_unknown_view_404_and_unimplemented_contract_views_501(self):
        """S4-AC5 (02b §1.3, §3.7): View lạ -> 404 unknown_view; 3 view chưa làm -> 501 complete:false."""
        resp_404 = self.client.get("/api/osin/v1/not_a_contract_view", **self._auth(RAW_KEY_1))
        self.assertEqual(resp_404.status_code, 404)
        self.assertEqual(resp_404.json(), {"detail": "Không có view này.", "code": "unknown_view"})

        for view_name in ("reported_paid", "checkout_errors", "bank_feed"):
            with self.subTest(view_name=view_name):
                resp = self.client.get(f"/api/osin/v1/{view_name}", **self._auth(RAW_KEY_1))
                self.assertEqual(resp.status_code, 501)
                body = resp.json()
                self.assertEqual(body["schema"], "osin.portal/v1")
                self.assertEqual(body["view"], view_name)
                self.assertEqual(body["env"], "staging")
                self.assertIs(body["complete"], False)
                self.assertEqual(body["items"], [])
                self.assertTrue(body["generated_at"].endswith("Z"))

    def test_s4_ac6_default_throttle_rate_and_429_before_key_check(self):
        """02b §2.4: Mặc định 60/min theo IP; throttle chạy trước kiểm mã để chặn dò mã."""
        self.assertEqual(default_throttle_rates().get("osin_portal_ip"), "60/min")

        with override_settings(CAVEVE_THROTTLE_RATES={"osin_portal_ip": "3/min"}):
            for _ in range(3):
                r = self.client.get(
                    "/api/osin/v1/health",
                    REMOTE_ADDR="198.51.100.42",
                    **self._auth(WRONG_KEY),
                )
                self.assertEqual(r.status_code, 401)

            throttled = self.client.get(
                "/api/osin/v1/health",
                REMOTE_ADDR="198.51.100.42",
                **self._auth(RAW_KEY_1),
            )
            self.assertEqual(throttled.status_code, 429)
            self.assertEqual(throttled.json()["code"], "throttled")

    def test_rejected_key_warning_log_contains_no_secret_or_ip(self):
        """02b §2.5, §7: Log 401 chỉ ghi tên view, tuyệt đối không ghi mã, header hay IP."""
        secret_probe = "secret_probe_token_never_log_me_0123456789012345"
        with self.assertLogs("cangca.osin_portal", level="WARNING") as captured:
            resp = self.client.get(
                "/api/osin/v1/payment_mismatches",
                REMOTE_ADDR="203.0.113.99",
                **self._auth(secret_probe),
            )
        self.assertEqual(resp.status_code, 401)
        joined = "\n".join(captured.output)
        self.assertIn("osin portal rejected key view=payment_mismatches", joined)
        self.assertNotIn(secret_probe, joined)
        self.assertNotIn("Bearer", joined)
        self.assertNotIn("203.0.113.99", joined)

    def test_no_cors_header_on_foreign_origin_and_ai_forbids_osin_prefix(self):
        """02b §1.3, §4, §7: Không gắn Access-Control-Allow-Origin cho Origin lạ; AI chặn /api/osin/."""
        resp = self.client.get(
            "/api/osin/v1/health",
            HTTP_ORIGIN="https://untrusted.example.invalid",
            **self._auth(RAW_KEY_1),
        )
        self.assertEqual(resp.status_code, 200)
        self.assertNotIn("Access-Control-Allow-Origin", resp.headers)

        self.assertIn("/api/osin/", FORBIDDEN_PREFIXES)
        self.assertTrue(is_url_forbidden("/api/osin/v1/health"))
        specs = get_registry().get_specs()
        self.assertEqual([s.id for s in specs if "/osin/" in s.path or "osin" in s.id.lower()], [])
