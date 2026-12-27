"""
OS-1 (BR-BH-37) — Tạm ngưng và mở lại nhận đơn Shop.

Kiểm thử đầy đủ theo 02c Lô 1 (mục 1–7, 15):
- Phân quyền ERP GET/POST pause/resume trên cả 5 Group + khách chưa đăng nhập; AuditLog; bấm đúp; ẩn paused_by với vai không có quyền.
- Chặn tạo đơn mới khi tạm ngưng (503 SHOP_PAUSED), không tạo đơn, không giữ chỗ lô, không giữ lượt mã giảm giá.
- Gửi lại client_request_id của đơn tạo trước khi tạm ngưng vẫn trả 200 đơn cũ.
- Đua lúc bấm (OS-1-AC3): lần kiểm thứ hai cuối transaction raise ShopPaused -> rollback trọn vẹn.
- Đơn cũ khi tạm ngưng vẫn lập tham số cổng thanh toán và nhận IPN khớp đủ.
- Mở lại đặt được ngay (không cache); TransactionTestCase không có dòng pk=1 coi là đang mở.
- site-info và /api/shop/ordering-status/ trả đúng 2 khoá {"paused", "paused_since"}, không lộ người bấm hay lý do; no-store.
- Migration 0026, 0027: dòng pk=1 và quyền sales.pause_shop_ordering cho owner/manager, 3 vai khác không có.
Toàn bộ dữ liệu trong test là giả (bất biến 9).
"""
import datetime
import importlib
import json
from decimal import Decimal
from unittest import mock

from django.apps import apps as django_apps
from django.contrib.auth.models import Group
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts import roles
from apps.accounts.models import AuditLog, StaffProfile
from apps.catalog.models import Item, ItemGroup, ItemPrice, PriceList
from apps.catalog.vouchers.tests.base import make_voucher
from apps.common.tests.fixtures import client_for, make_user
from apps.common.tests.postgres_race import PostgresRaceFixtureMixin
from apps.inventory.batches import services as batch_services
from apps.inventory.models import Batch, Warehouse
from apps.purchasing.models import Supplier
from apps.sales.models import (
    PaymentTransaction,
    SalesInvoice,
    SalesOrder,
    SalesOrderLine,
    SalesOrderLineBatch,
    ShopOrderingStatus,
    VoucherRedemption,
)
from apps.sales.orders.tests.test_s10_api import SENSITIVE_KEYS, find_keys
from apps.sales.shop_ordering import services as shop_ordering_services

ERP_STATUS_URL = "/api/sales/shop-ordering/"
ERP_PAUSE_URL = "/api/sales/shop-ordering/pause/"
ERP_RESUME_URL = "/api/sales/shop-ordering/resume/"
SHOP_STATUS_URL = "/api/shop/ordering-status/"
SITE_INFO_URL = "/api/public/site-info/"
SHOP_ORDERS_URL = "/api/shop/orders/"
IPN_URL = "/api/internal/payments/sepay-ipn/"

FAKE_PHONE = "0900000111"
FAKE_NAME = "Khách Giả Tạm Ngưng"
FAKE_ADDRESS = "10 Đường Giả, Phường Mẫu"
CLIENT_REQ_ID = "8a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"


class ShopOrderingTestMixin:
    def setup_catalog_and_users(self):
        group = ItemGroup.objects.create(name="Hải sản")
        self.supplier = Supplier.objects.create(name="Đầu mối Giả")
        self.warehouse = Warehouse.objects.create(name="Kho Giả")
        self.price_list = PriceList.objects.create(name="Bán lẻ", is_default=True)
        today = timezone.localdate()
        self.item = Item.objects.create(code="CA-THU-01", name="Cá thu cắt lát", item_group=group)
        ItemPrice.objects.create(
            price_list=self.price_list,
            item=self.item,
            rate=Decimal("200000"),
            valid_from=today - timezone.timedelta(days=1),
        )
        self.batch = batch_services.create_batch(
            item=self.item,
            supplier=self.supplier,
            warehouse=self.warehouse,
            received_date=today,
            qty=Decimal("50"),
            purchase_rate=Decimal("120000"),
        )
        batch_services.publish_batch(batch=self.batch, actor=None)
        self.batch.refresh_from_db()

        self.owner = make_user("owner_pause", roles.OWNER)
        StaffProfile.objects.create(user=self.owner, display_name="Chủ Vựa Giả", phone="0900000901")
        self.manager = make_user("manager_pause", roles.MANAGER)
        StaffProfile.objects.create(user=self.manager, display_name="Quản Lý Giả", phone="0900000902")
        self.warehouse_staff = make_user("warehouse_pause", roles.WAREHOUSE_STAFF)
        self.delivery_staff = make_user("courier_pause", roles.DELIVERY_STAFF)
        self.customer_service = make_user("cs_pause", roles.CUSTOMER_SERVICE)

        self.voucher = make_voucher(owner=self.owner)

    def place_shop_order(self, *, qty="2", voucher_code=None, client_request_id=None, phone=FAKE_PHONE):
        body = {
            "customer": {"phone": phone, "name": FAKE_NAME},
            "delivery_address": FAKE_ADDRESS,
            "items": [{"item_code": self.item.code, "qty": str(qty)}],
        }
        if voucher_code is not None:
            body["voucher_code"] = voucher_code
        if client_request_id is not None:
            body["client_request_id"] = client_request_id
        return APIClient().post(SHOP_ORDERS_URL, body, format="json")


class ShopOrderingErpApiTests(ShopOrderingTestMixin, TestCase):
    def setUp(self):
        self.setup_catalog_and_users()

    def test_os1_ac5_ac6_owner_and_manager_pause_resume_audit_and_idempotency(self):
        for actor, display_name, reason_code, reason_label in (
            (self.owner, "Chủ Vựa Giả", "PAYMENT_ISSUE", "Thanh toán đang trục trặc"),
            (self.manager, "Quản Lý Giả", "SYSTEM_ISSUE", "Hệ thống đang trục trặc"),
        ):
            with self.subTest(actor=actor.username):
                audit_before = AuditLog.objects.count()
                resp = client_for(actor).post(ERP_PAUSE_URL, {"reason_code": reason_code}, format="json")
                self.assertEqual(resp.status_code, 200, resp.content)
                self.assertEqual(resp["Cache-Control"], "no-store")
                data = resp.json()
                self.assertTrue(data["is_paused"])
                self.assertTrue(data["changed"])
                self.assertTrue(data["can_toggle"])
                self.assertEqual(data["reason_code"], reason_code)
                self.assertEqual(data["reason_label"], reason_label)
                self.assertEqual(data["paused_by"], {"id": actor.pk, "display_name": display_name})
                self.assertRegex(data["paused_at"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
                self.assertEqual(len(data["reasons"]), 5)

                self.assertEqual(AuditLog.objects.count(), audit_before + 1)
                pause_log = AuditLog.objects.filter(action="pause_shop_ordering").latest("id")
                self.assertEqual(pause_log.actor, actor)
                self.assertEqual(
                    pause_log.changes,
                    {"is_paused": {"from": False, "to": True}, "reason_code": reason_code},
                )
                self.assertEqual(pause_log.note, "")

                # Bấm tạm ngưng lần hai khi đã tạm ngưng -> changed=False, không thêm AuditLog
                second_pause = client_for(actor).post(ERP_PAUSE_URL, {"reason_code": "OTHER"}, format="json")
                self.assertEqual(second_pause.status_code, 200)
                self.assertFalse(second_pause.json()["changed"])
                self.assertEqual(second_pause.json()["reason_code"], reason_code)
                self.assertEqual(AuditLog.objects.count(), audit_before + 1)

                # Bấm mở lại -> xoá paused_at/paused_by/reason_code, ghi AuditLog resume_shop_ordering
                resumed = client_for(actor).post(ERP_RESUME_URL, {}, format="json")
                self.assertEqual(resumed.status_code, 200, resumed.content)
                self.assertEqual(resumed["Cache-Control"], "no-store")
                rdata = resumed.json()
                self.assertFalse(rdata["is_paused"])
                self.assertTrue(rdata["changed"])
                self.assertIsNone(rdata["paused_at"])
                self.assertIsNone(rdata["paused_by"])
                self.assertEqual(rdata["reason_code"], "")
                self.assertEqual(rdata["reason_label"], "")

                self.assertEqual(AuditLog.objects.count(), audit_before + 2)
                resume_log = AuditLog.objects.filter(action="resume_shop_ordering").latest("id")
                self.assertEqual(resume_log.actor, actor)
                self.assertEqual(resume_log.changes["is_paused"], {"from": True, "to": False})
                self.assertEqual(resume_log.changes["reason_code"], reason_code)
                self.assertIsInstance(resume_log.changes["paused_minutes"], int)

                # Bấm mở lại lần hai -> changed=False, không thêm AuditLog
                second_resume = client_for(actor).post(ERP_RESUME_URL, {}, format="json")
                self.assertEqual(second_resume.status_code, 200)
                self.assertFalse(second_resume.json()["changed"])
                self.assertEqual(AuditLog.objects.count(), audit_before + 2)

    def test_os1_ac5_unauthorized_roles_get_403_and_anonymous_401(self):
        self.assertEqual(client_for(None).get(ERP_STATUS_URL).status_code, 401)
        self.assertEqual(client_for(None).post(ERP_PAUSE_URL, {"reason_code": "OTHER"}, format="json").status_code, 401)
        self.assertEqual(client_for(None).post(ERP_RESUME_URL, {}, format="json").status_code, 401)

        for staff in (self.warehouse_staff, self.delivery_staff, self.customer_service):
            with self.subTest(role=staff.username):
                resp = client_for(staff).post(ERP_PAUSE_URL, {"reason_code": "PAYMENT_ISSUE"}, format="json")
                self.assertEqual(resp.status_code, 403)
                self.assertFalse(shop_ordering_services.is_paused())
                self.assertEqual(AuditLog.objects.filter(action="pause_shop_ordering").count(), 0)

        shop_ordering_services.pause(actor=self.owner, reason_code="PAYMENT_ISSUE")
        for staff in (self.warehouse_staff, self.delivery_staff, self.customer_service):
            with self.subTest(role_resume=staff.username):
                resp = client_for(staff).post(ERP_RESUME_URL, {}, format="json")
                self.assertEqual(resp.status_code, 403)
                self.assertTrue(shop_ordering_services.is_paused())
                self.assertEqual(AuditLog.objects.filter(action="resume_shop_ordering").count(), 0)

    def test_os1_ac5_ac7_get_status_hides_paused_by_for_non_privileged_roles_and_no_cost_or_pii(self):
        shop_ordering_services.pause(actor=self.owner, reason_code="STOCK_UPDATE")
        expected_get_keys = {
            "is_paused", "paused_at", "reason_code", "reason_label", "paused_by", "can_toggle", "reasons",
        }
        for staff in (self.warehouse_staff, self.delivery_staff, self.customer_service):
            with self.subTest(staff=staff.username):
                resp = client_for(staff).get(ERP_STATUS_URL)
                self.assertEqual(resp.status_code, 200)
                self.assertEqual(resp["Cache-Control"], "no-store")
                body = resp.json()
                self.assertEqual(set(body.keys()), expected_get_keys)
                self.assertTrue(body["is_paused"])
                self.assertEqual(body["reason_code"], "STOCK_UPDATE")
                self.assertEqual(body["reason_label"], "Đang cập nhật hàng")
                self.assertFalse(body["can_toggle"])
                self.assertIsNone(body["paused_by"])
                self.assertNotIn("Chủ Vựa Giả", resp.content.decode())
                self.assertEqual(find_keys(body, SENSITIVE_KEYS), set())

        owner_resp = client_for(self.owner).get(ERP_STATUS_URL)
        self.assertEqual(set(owner_resp.json().keys()), expected_get_keys)
        self.assertEqual(owner_resp.json()["paused_by"], {"id": self.owner.pk, "display_name": "Chủ Vựa Giả"})
        self.assertTrue(owner_resp.json()["can_toggle"])

    def test_os1_ac6_invalid_reason_code_returns_400(self):
        for bad_reason in ("", None, "FREE_TEXT_0901234567", "UNKNOWN", 123):
            with self.subTest(reason=bad_reason):
                resp = client_for(self.owner).post(ERP_PAUSE_URL, {"reason_code": bad_reason}, format="json")
                self.assertEqual(resp.status_code, 400)
                self.assertEqual(resp.json()["code"], "SHOP_PAUSE_REASON_INVALID")
        self.assertFalse(shop_ordering_services.is_paused())


class ShopOrderingPublicAndOrderBlockingTests(ShopOrderingTestMixin, TestCase):
    def setUp(self):
        self.setup_catalog_and_users()

    def test_os1_ac1_paused_blocks_new_order_with_503_and_leaves_no_reservation_or_redemption(self):
        status_obj, _ = shop_ordering_services.pause(actor=self.owner, reason_code="PAYMENT_ISSUE")
        resp = self.place_shop_order(qty="2", voucher_code="CAVE10")
        self.assertEqual(resp.status_code, 503, resp.content)
        body = resp.json()
        self.assertEqual(body["code"], "SHOP_PAUSED")
        self.assertEqual(body["detail"], "Cá Về tạm ngưng nhận đơn online.")
        self.assertEqual(
            body["paused_since"],
            status_obj.paused_at.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        )
        self.assertEqual(SalesOrder.objects.count(), 0)
        self.batch.refresh_from_db()
        self.assertEqual(self.batch.qty_reserved, Decimal("0"))
        self.assertEqual(VoucherRedemption.objects.count(), 0)

    def test_os1_ac2_replay_existing_client_request_id_returns_200_even_when_paused(self):
        first = self.place_shop_order(qty="2", client_request_id=CLIENT_REQ_ID)
        self.assertEqual(first.status_code, 201, first.content)
        shop_ordering_services.pause(actor=self.owner, reason_code="PAYMENT_ISSUE")

        replay = self.place_shop_order(qty="2", client_request_id=CLIENT_REQ_ID)
        self.assertEqual(replay.status_code, 200, replay.content)
        self.assertEqual(replay.json()["order_code"], first.json()["order_code"])
        self.assertEqual(SalesOrder.objects.count(), 1)

    def test_os1_ac3_race_at_commit_check_rolls_back_order_stock_and_voucher(self):
        paused_time = timezone.now().replace(microsecond=0)
        calls = {"count": 0}

        def fake_ensure_open():
            calls["count"] += 1
            if calls["count"] >= 2:
                raise shop_ordering_services.ShopPaused(paused_at=paused_time)

        with mock.patch("apps.sales.shop_ordering.services.ensure_ordering_open", side_effect=fake_ensure_open):
            resp = self.place_shop_order(qty="2", voucher_code="CAVE10")

        self.assertEqual(calls["count"], 2)
        self.assertEqual(resp.status_code, 503, resp.content)
        self.assertEqual(resp.json()["code"], "SHOP_PAUSED")
        self.assertEqual(SalesOrder.objects.count(), 0)
        self.assertEqual(SalesOrderLine.objects.count(), 0)
        self.assertEqual(SalesOrderLineBatch.objects.count(), 0)
        self.assertEqual(VoucherRedemption.objects.count(), 0)
        self.batch.refresh_from_db()
        self.assertEqual(self.batch.qty_reserved, Decimal("0"))

    @override_settings(
        SEPAY_MERCHANT_ID="SP-TEST-MERCHANT",
        SEPAY_SECRET_KEY="sepay-secret-test-key",
        INTERNAL_SERVICE_TOKEN="internal-tok-test",
    )
    def test_os1_ac2_existing_order_can_still_checkout_and_receive_ipn_while_paused(self):
        created = self.place_shop_order(qty="2")
        self.assertEqual(created.status_code, 201, created.content)
        order_code = created.json()["order_code"]
        order = SalesOrder.objects.get(code=order_code)

        shop_ordering_services.pause(actor=self.owner, reason_code="SYSTEM_ISSUE")

        checkout_resp = APIClient().post(f"/api/shop/orders/{order_code}/checkout/", {}, format="json")
        self.assertEqual(checkout_resp.status_code, 200, checkout_resp.content)

        ipn_resp = APIClient().post(
            IPN_URL,
            {
                "bank_txn_id": "FTOS1OLD01",
                "order_code": order_code,
                "amount": str(order.total_amount),
                "received_at": timezone.now().isoformat(),
            },
            format="json",
            HTTP_X_INTERNAL_TOKEN="internal-tok-test",
        )
        self.assertEqual(ipn_resp.status_code, 200, ipn_resp.content)
        order.refresh_from_db()
        self.assertEqual(order.status, SalesOrder.Status.PROCESSING)
        self.assertTrue(SalesInvoice.objects.filter(sales_order=order).exists())
        self.assertTrue(PaymentTransaction.objects.filter(bank_txn_id="FTOS1OLD01").exists())

    def test_os1_ac4_resume_allows_immediate_ordering_without_cache(self):
        shop_ordering_services.pause(actor=self.owner, reason_code="STOCK_UPDATE")
        self.assertEqual(self.place_shop_order(qty="1").status_code, 503)

        shop_ordering_services.resume(actor=self.manager)
        resp = self.place_shop_order(qty="1")
        self.assertEqual(resp.status_code, 201, resp.content)

    def test_os1_ac9_public_site_info_and_shop_ordering_status_expose_only_two_keys(self):
        client = APIClient()
        for url in (SITE_INFO_URL, SHOP_STATUS_URL):
            res = client.get(url)
            self.assertEqual(res.status_code, 200)
            block = res.json()["ordering"] if url == SITE_INFO_URL else res.json()
            self.assertEqual(block, {"paused": False, "paused_since": None})

        status_res = client.get(SHOP_STATUS_URL)
        self.assertEqual(status_res["Cache-Control"], "no-store")
        self.assertEqual(client.post(SHOP_STATUS_URL, {}, format="json").status_code, 405)

        status_obj, _ = shop_ordering_services.pause(actor=self.owner, reason_code="PAYMENT_ISSUE")
        expected_since = status_obj.paused_at.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        for url in (SITE_INFO_URL, SHOP_STATUS_URL):
            res = client.get(url)
            self.assertEqual(res.status_code, 200)
            raw = res.content.decode()
            block = res.json()["ordering"] if url == SITE_INFO_URL else res.json()
            self.assertEqual(set(block.keys()), {"paused", "paused_since"})
            self.assertEqual(block, {"paused": True, "paused_since": expected_since})
            for leaked in ("Chủ Vựa Giả", "owner_pause", "PAYMENT_ISSUE", "Thanh toán đang trục trặc", "paused_by"):
                self.assertNotIn(leaked, raw)


class ShopOrderingMissingSingletonTransactionTests(PostgresRaceFixtureMixin, ShopOrderingTestMixin, TransactionTestCase):
    def test_os1_missing_singleton_row_treated_as_open_and_pause_recreates_it(self):
        self.setup_catalog_and_users()
        ShopOrderingStatus.objects.all().delete()
        self.assertEqual(ShopOrderingStatus.objects.count(), 0)

        self.assertFalse(shop_ordering_services.is_paused())
        self.assertIsNone(shop_ordering_services.current_status())
        pub = APIClient().get(SHOP_STATUS_URL)
        self.assertEqual(pub.status_code, 200)
        self.assertEqual(pub.json(), {"paused": False, "paused_since": None})

        erp_get = client_for(self.owner).get(ERP_STATUS_URL)
        self.assertEqual(erp_get.status_code, 200)
        self.assertFalse(erp_get.json()["is_paused"])

        order_resp = self.place_shop_order(qty="1")
        self.assertEqual(order_resp.status_code, 201, order_resp.content)

        status_obj, changed = shop_ordering_services.pause(actor=self.owner, reason_code="OTHER")
        self.assertTrue(changed)
        self.assertEqual(status_obj.pk, ShopOrderingStatus.SINGLETON_PK)
        self.assertTrue(shop_ordering_services.is_paused())


class ShopOrderingMigrationPermissionsTests(TestCase):
    def test_migration_0026_0027_singleton_and_group_permissions(self):
        self.assertTrue(ShopOrderingStatus.objects.filter(pk=ShopOrderingStatus.SINGLETON_PK, is_paused=False).exists())

        for role_name in (roles.OWNER, roles.MANAGER):
            user = make_user(f"mig_{role_name}", role_name)
            self.assertTrue(user.has_perm("sales.pause_shop_ordering"), role_name)

        for role_name in (roles.WAREHOUSE_STAFF, roles.DELIVERY_STAFF, roles.CUSTOMER_SERVICE):
            user = make_user(f"mig_{role_name}", role_name)
            self.assertFalse(user.has_perm("sales.pause_shop_ordering"), role_name)

        mig_0027 = importlib.import_module("apps.sales.migrations.0027_grant_pause_shop_ordering")
        mig_0027.revoke(django_apps, None)
        for role_name in roles.ALL_ROLES:
            has_it = Group.objects.get(name=role_name).permissions.filter(codename="pause_shop_ordering").exists()
            self.assertFalse(has_it, role_name)

        mig_0027.grant(django_apps, None)
        for role_name in (roles.OWNER, roles.MANAGER):
            has_it = Group.objects.get(name=role_name).permissions.filter(codename="pause_shop_ordering").exists()
            self.assertTrue(has_it, role_name)
