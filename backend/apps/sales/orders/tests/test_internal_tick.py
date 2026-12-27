"""
TICK-01 (2026-12-12-toi-uu-chi-phi): Endpoint nội bộ `POST /api/internal/jobs/periodic-tick/`
cho Cloud Scheduler gọi định kỳ (10–15 phút) thay Cloud Run Job `cangca-ttl`.

Thực thi BR-BH-03/04 (tự huỷ đơn giữ chỗ quá TTL, nhả tồn, idempotent), bất biến 1 (không rò
giá vốn) và bất biến 9 (không trả, không log dữ liệu cá nhân khách). Toàn bộ dữ liệu là giả.
"""
import datetime
import hmac
import logging
from decimal import Decimal
from unittest import mock

from django.contrib.auth.models import Group, User
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from apps.accounts import roles
from apps.catalog.models import Item, ItemGroup, ItemPrice, PriceList
from apps.inventory.batches import services as batch_services
from apps.inventory.models import Batch, Warehouse
from apps.purchasing.models import Supplier
from apps.sales.models import SalesOrder
from apps.sales.orders import services as order_services

PERIODIC_TICK_URL = "/api/internal/jobs/periodic-tick/"
VALID_TOKEN = "internal-tick-secret-test"
FAKE_EXPIRED_PHONE = "0900000101"
FAKE_EXPIRED_NAME = "Khách Giả Quá Hạn"
FAKE_EXPIRED_ADDRESS = "Số 101 Đường Thử Nghiệm, Phan Thiết"
FAKE_ACTIVE_PHONE = "0900000202"
FAKE_ACTIVE_NAME = "Khách Giả Còn Hạn"
FAKE_ACTIVE_ADDRESS = "Số 202 Đường Thử Nghiệm, Phan Thiết"


class _LogCaptureHandler(logging.Handler):
    def __init__(self):
        super().__init__()
        self.messages = []

    def emit(self, record):
        self.messages.append(self.format(record))


@override_settings(INTERNAL_SERVICE_TOKEN=VALID_TOKEN)
class PeriodicTickInternalApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        item_group = ItemGroup.objects.create(name="Hải sản thử")
        self.item = Item.objects.create(code="CA-TICK", name="Cá thu thử", item_group=item_group)
        price_list = PriceList.objects.create(name="Bán lẻ", is_default=True)
        ItemPrice.objects.create(
            price_list=price_list,
            item=self.item,
            rate=Decimal("150000"),
            valid_from=timezone.localdate() - datetime.timedelta(days=1),
        )
        self.batch = batch_services.create_batch(
            item=self.item,
            supplier=Supplier.objects.create(name="Đầu mối thử"),
            warehouse=Warehouse.objects.create(name="Kho thử"),
            received_date=timezone.localdate(),
            qty=Decimal("50"),
            purchase_rate=Decimal("87654"),
        )
        batch_services.publish_batch(batch=self.batch, actor=None)

    def _create_booked_order(self, *, qty, expired, phone, name, address):
        order = order_services.create_order(
            customer_phone=phone,
            customer_name=name,
            delivery_address=address,
            phone=phone,
            lines=[{"item_code": "CA-TICK", "qty": Decimal(qty)}],
        )
        if expired:
            order.booked_expires_at = timezone.now() - datetime.timedelta(minutes=10)
            order.save(update_fields=["booked_expires_at"])
        return order

    def _post_tick(self, token=None):
        extra = {} if token is None else {"HTTP_X_INTERNAL_TOKEN": token}
        return self.client.post(PERIODIC_TICK_URL, format="json", **extra)

    def test_missing_token_header_rejected_401(self):
        """TICK-01 AC1: Không gửi header X-Internal-Token -> 401, đơn quá TTL không bị đụng."""
        expired_order = self._create_booked_order(
            qty="3",
            expired=True,
            phone=FAKE_EXPIRED_PHONE,
            name=FAKE_EXPIRED_NAME,
            address=FAKE_EXPIRED_ADDRESS,
        )
        resp = self._post_tick(token=None)
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(resp.json(), {"detail": "Sai service token."})
        expired_order.refresh_from_db()
        self.assertEqual(expired_order.status, SalesOrder.Status.BOOKED)
        self.assertEqual(Batch.objects.get(pk=self.batch.pk).qty_reserved, Decimal("3"))

    def test_wrong_token_rejected_401_constant_time(self):
        """TICK-01 AC1: Sai token (kể cả chuỗi rỗng hoặc Unicode) -> 401 qua compare_digest."""
        expired_order = self._create_booked_order(
            qty="3",
            expired=True,
            phone=FAKE_EXPIRED_PHONE,
            name=FAKE_EXPIRED_NAME,
            address=FAKE_EXPIRED_ADDRESS,
        )
        with mock.patch(
            "apps.sales.payments.internal_api.hmac.compare_digest",
            wraps=hmac.compare_digest,
        ) as spy:
            for bad_token in ("wrong-token", "", "tôken-không-ascii"):
                with self.subTest(bad_token=bad_token):
                    resp = self._post_tick(token=bad_token)
                    self.assertEqual(resp.status_code, 401)
                    self.assertEqual(resp.json(), {"detail": "Sai service token."})
        self.assertEqual(spy.call_count, 3)
        expired_order.refresh_from_db()
        self.assertEqual(expired_order.status, SalesOrder.Status.BOOKED)

    def test_unconfigured_token_rejects_all_including_empty_header(self):
        """TICK-01 AC1: INTERNAL_SERVICE_TOKEN rỗng/None -> luôn 401 kể cả không gửi hoặc gửi header rỗng."""
        expired_order = self._create_booked_order(
            qty="2",
            expired=True,
            phone=FAKE_EXPIRED_PHONE,
            name=FAKE_EXPIRED_NAME,
            address=FAKE_EXPIRED_ADDRESS,
        )
        for empty_setting in ("", None):
            with override_settings(INTERNAL_SERVICE_TOKEN=empty_setting):
                for header_val in (None, "", VALID_TOKEN):
                    with self.subTest(setting=empty_setting, header=header_val):
                        resp = self._post_tick(token=header_val)
                        self.assertEqual(resp.status_code, 401)
                        self.assertEqual(resp.json(), {"detail": "Sai service token."})
        expired_order.refresh_from_db()
        self.assertEqual(expired_order.status, SalesOrder.Status.BOOKED)

    def test_valid_token_cancels_expired_booked_orders_and_keeps_active_orders(self):
        """TICK-01 AC2 (BR-BH-03/04): Token đúng -> 200, huỷ đơn quá TTL + nhả tồn, giữ nguyên đơn còn hạn."""
        expired_order = self._create_booked_order(
            qty="3",
            expired=True,
            phone=FAKE_EXPIRED_PHONE,
            name=FAKE_EXPIRED_NAME,
            address=FAKE_EXPIRED_ADDRESS,
        )
        active_order = self._create_booked_order(
            qty="2",
            expired=False,
            phone=FAKE_ACTIVE_PHONE,
            name=FAKE_ACTIVE_NAME,
            address=FAKE_ACTIVE_ADDRESS,
        )
        self.assertEqual(Batch.objects.get(pk=self.batch.pk).qty_reserved, Decimal("5"))

        resp = self._post_tick(token=VALID_TOKEN)
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(
            resp.json(),
            {
                "ok": True,
                "cancelled": 1,
                "escalated": 0,
                "auto_cancelled": 0,
                "blocked": 0,
                "confirmation_ok": True,
            },
        )

        expired_order.refresh_from_db()
        active_order.refresh_from_db()
        self.assertEqual(expired_order.status, SalesOrder.Status.AUTO_CANCELLED)
        self.assertEqual(active_order.status, SalesOrder.Status.BOOKED)
        self.assertEqual(Batch.objects.get(pk=self.batch.pk).qty_reserved, Decimal("2"))

    def test_second_consecutive_call_is_idempotent(self):
        """TICK-01 AC2 (BR-BH-04): Gọi 2 lần liên tiếp -> lần 2 trả cancelled: 0, không đụng đơn còn hạn."""
        self._create_booked_order(
            qty="4",
            expired=True,
            phone=FAKE_EXPIRED_PHONE,
            name=FAKE_EXPIRED_NAME,
            address=FAKE_EXPIRED_ADDRESS,
        )
        active_order = self._create_booked_order(
            qty="1.5",
            expired=False,
            phone=FAKE_ACTIVE_PHONE,
            name=FAKE_ACTIVE_NAME,
            address=FAKE_ACTIVE_ADDRESS,
        )

        first = self._post_tick(token=VALID_TOKEN)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(
            first.json(),
            {
                "ok": True,
                "cancelled": 1,
                "escalated": 0,
                "auto_cancelled": 0,
                "blocked": 0,
                "confirmation_ok": True,
            },
        )

        second = self._post_tick(token=VALID_TOKEN)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(
            second.json(),
            {
                "ok": True,
                "cancelled": 0,
                "escalated": 0,
                "auto_cancelled": 0,
                "blocked": 0,
                "confirmation_ok": True,
            },
        )

        active_order.refresh_from_db()
        self.assertEqual(active_order.status, SalesOrder.Status.BOOKED)
        self.assertEqual(Batch.objects.get(pk=self.batch.pk).qty_reserved, Decimal("1.5"))

    def test_get_and_non_post_methods_return_405(self):
        """TICK-01 AC3: Chỉ nhận POST; GET/PUT/PATCH/DELETE đều trả 405 kể cả khi có X-Internal-Token đúng."""
        expired_order = self._create_booked_order(
            qty="2",
            expired=True,
            phone=FAKE_EXPIRED_PHONE,
            name=FAKE_EXPIRED_NAME,
            address=FAKE_EXPIRED_ADDRESS,
        )
        for method in ("get", "put", "patch", "delete"):
            for token in (None, VALID_TOKEN):
                with self.subTest(method=method, has_token=token is not None):
                    extra = {} if token is None else {"HTTP_X_INTERNAL_TOKEN": token}
                    caller = getattr(self.client, method)
                    resp = caller(PERIODIC_TICK_URL, **extra)
                    self.assertEqual(resp.status_code, 405)
        expired_order.refresh_from_db()
        self.assertEqual(expired_order.status, SalesOrder.Status.BOOKED)

    def test_response_keys_strict_and_no_pii_or_cost_in_response_or_logs(self):
        """TICK-01 AC2/AC5 (bất biến 1 & 9): Body chỉ có {ok, cancelled}; không trả/log mã đơn, PII khách hay giá vốn."""
        expired_order = self._create_booked_order(
            qty="3",
            expired=True,
            phone=FAKE_EXPIRED_PHONE,
            name=FAKE_EXPIRED_NAME,
            address=FAKE_EXPIRED_ADDRESS,
        )
        handler = _LogCaptureHandler()
        root_logger = logging.getLogger()
        root_logger.addHandler(handler)
        try:
            resp = self._post_tick(token=VALID_TOKEN)
        finally:
            root_logger.removeHandler(handler)

        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertEqual(
            set(payload.keys()),
            {"ok", "cancelled", "escalated", "auto_cancelled", "blocked", "confirmation_ok"},
        )
        self.assertIs(payload["ok"], True)
        self.assertEqual(payload["cancelled"], 1)
        self.assertEqual(payload["escalated"], 0)
        self.assertEqual(payload["auto_cancelled"], 0)
        self.assertEqual(payload["blocked"], 0)
        self.assertIs(payload["confirmation_ok"], True)

        raw_body = resp.content.decode("utf-8")
        logged_text = "\n".join(handler.messages)
        for forbidden in (
            expired_order.code,
            FAKE_EXPIRED_PHONE,
            FAKE_EXPIRED_NAME,
            FAKE_EXPIRED_ADDRESS,
            "87654",
            "purchase_rate",
            "landed_unit_cost",
        ):
            self.assertNotIn(forbidden, raw_body)
        for pii in (FAKE_EXPIRED_PHONE, FAKE_EXPIRED_NAME, FAKE_EXPIRED_ADDRESS):
            self.assertNotIn(pii, logged_text)

    def test_authentication_classes_empty_ignores_drf_token_header(self):
        """TICK-01 AC3: authentication_classes=[] nên Authorization Token ERP không mở được job và cũng không chặn X-Internal-Token."""
        owner = User.objects.create_user("owner_tick_fake", password="x")
        owner.groups.add(Group.objects.get(name=roles.OWNER))
        owner_token, _ = Token.objects.get_or_create(user=owner)

        # Có token Chủ ERP nhưng không có X-Internal-Token -> vẫn 401
        resp_no_internal = self.client.post(
            PERIODIC_TICK_URL,
            format="json",
            HTTP_AUTHORIZATION=f"Token {owner_token.key}",
        )
        self.assertEqual(resp_no_internal.status_code, 401)

        # Header Authorization rác nhưng X-Internal-Token đúng -> 200 (DRF TokenAuthentication không chạy)
        resp_bad_auth = self.client.post(
            PERIODIC_TICK_URL,
            format="json",
            HTTP_AUTHORIZATION="Token invalid-garbage-token",
            HTTP_X_INTERNAL_TOKEN=VALID_TOKEN,
        )
        self.assertEqual(resp_bad_auth.status_code, 200)
        self.assertEqual(
            resp_bad_auth.json(),
            {
                "ok": True,
                "cancelled": 0,
                "escalated": 0,
                "auto_cancelled": 0,
                "blocked": 0,
                "confirmation_ok": True,
            },
        )
