"""
Kiểm thử lưới quét dữ liệu cấm cho cổng chỉ xem osin (S4-AC2, bất biến 1 không rò giá vốn, bất biến 9 không rò dữ liệu cá nhân, 02b §4, §8).
Toàn bộ dữ liệu dùng trong test là dữ liệu giả dễ nhận diện.
"""
from datetime import timedelta
from decimal import Decimal
import hashlib

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts import roles
from apps.accounts.models import StaffProfile
from apps.ai.policy.rules import SCRUB_PII_KEYS
from apps.catalog.models import Item, ItemGroup, ItemPrice, PriceList
from apps.common.cost_keys import COST_KEYS
from apps.common.tests.fixtures import make_user
from apps.delivery.models import ConfirmationTask, DeliveryNote
from apps.inventory.batches import services as batch_services
from apps.inventory.models import Warehouse
from apps.purchasing.models import Supplier
from apps.sales.models import PaymentTransaction, Refund, ShopOrderingStatus
from apps.sales.orders import services as order_services
from apps.sales.payments import services as payment_services
from apps.sales.shop_ordering import services as shop_ordering_services

PORTAL_KEY = "osin_portal_forbidden_scan_key_0123456789abcdef"
PORTAL_KEY_HASH = hashlib.sha256(PORTAL_KEY.encode("utf-8")).hexdigest()

EXTRA_FORBIDDEN_KEYS = frozenset(
    {
        "bank_txn_id",
        "bank_txn_ref",
        "account_number",
        "bank_account",
        "username",
        "display_name",
        "user_id",
        "id",
    }
)
ALL_FORBIDDEN_KEYS = SCRUB_PII_KEYS | COST_KEYS | EXTRA_FORBIDDEN_KEYS

ENVELOPE_KEYS = {"schema", "view", "env", "generated_at", "complete", "items"}

ALLOWED_TOP_KEYS = {
    "health": ENVELOPE_KEYS | {"ok", "app_version", "checks"},
    "payment_mismatches": ENVELOPE_KEYS,
    "holding_orders": ENVELOPE_KEYS,
    "call_tasks": ENVELOPE_KEYS,
    "ordering_pause": ENVELOPE_KEYS | {"paused", "since", "reason", "by_staff_alias"},
    "release": ENVELOPE_KEYS | {"backend_version", "frontend_version_expected", "deploying", "started_at"},
}

ALLOWED_ITEM_KEYS = {
    "payment_mismatches": {
        "order_code",
        "kind",
        "expected_amount",
        "received_amount",
        "received_at",
        "order_state",
        "hold_expires_at",
    },
    "holding_orders": {
        "order_code",
        "created_at",
        "hold_expires_at",
        "payment_started_at",
        "amount",
        "stock_released",
    },
    "call_tasks": {
        "order_code",
        "kind",
        "since",
        "due_at",
        "assigned_role",
    },
}

ALLOWED_HEALTH_CHECK_KEYS = {
    "db",
    "ttl_job_last_run_at",
    "confirmation_job_last_run_at",
    "payment_adapter_ok",
    "last_backup_at",
}

CANARY_CUSTOMER_NAME = "Khách Giả Quét"
CANARY_PHONE = "0900000999"
CANARY_RECIPIENT_NAME = "Người Nhận Hộ Giả Quét"
CANARY_RECIPIENT_PHONE = "0900000888"
CANARY_ADDRESS = "Số 9 Đường Giả Quét, Phan Thiết"
CANARY_EMAIL = "quet@example.invalid"
CANARY_STAFF_USERNAME = "staff_canary_login"
CANARY_STAFF_DISPLAY = "NV Giả Quét"
CANARY_PAYER_NAME = "Người Chuyển Giả Quét"
CANARY_BANK_ACCOUNT = "190099998888"
CANARY_BANK_TXN_ID = "BANK-TXN-CANARY-999"
CANARY_REFUND_REF = "REF-BANK-CANARY-777"
CANARY_UNIT_COST = "73197"
CANARY_NOTES = (
    "Ghi chú lệch giả quét",
    "Ghi chú giao hỏng giả quét",
    "Ghi chú phiếu giao giả quét",
    "Ghi chú quyết định giả quét",
    "Lý do hoàn tiền giả quét",
    "Lý do hoàn thất bại giả quét",
    "Ghi chú huỷ đơn giả quét",
)


def _collect_all_keys(value) -> set[str]:
    found: set[str] = set()
    if isinstance(value, dict):
        for k, v in value.items():
            found.add(str(k))
            found |= _collect_all_keys(v)
    elif isinstance(value, list):
        for elem in value:
            found |= _collect_all_keys(elem)
    return found


@override_settings(
    OSIN_PORTAL_KEY_SHA256=[PORTAL_KEY_HASH],
    OSIN_PORTAL_ENV="production",
    SEPAY_ENV="PRODUCTION",
    APP_VERSION="api:v36",
    SHOP_EXPECTED_VERSION="shop-v36",
)
class OsinPortalForbiddenDataTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.auth = {"HTTP_AUTHORIZATION": f"Bearer {PORTAL_KEY}"}

        self.staff = make_user(CANARY_STAFF_USERNAME, roles.OWNER, roles.MANAGER, roles.CUSTOMER_SERVICE, roles.DELIVERY_STAFF)
        StaffProfile.objects.update_or_create(
            user=self.staff,
            defaults={"display_name": CANARY_STAFF_DISPLAY, "phone": "0900000777"},
        )

        g = ItemGroup.objects.create(name="Cá Quét")
        self.item = Item.objects.create(code="CA-SCAN-01", name="Cá thu quét", item_group=g)
        pl = PriceList.objects.create(name="Bán lẻ quét", is_default=True)
        ItemPrice.objects.create(
            price_list=pl,
            item=self.item,
            rate=Decimal("210000"),
            valid_from=timezone.localdate() - timedelta(days=1),
        )
        self.batch = batch_services.create_batch(
            item=self.item,
            supplier=Supplier.objects.create(name="Đầu mối Giả Quét"),
            warehouse=Warehouse.objects.create(name="Kho Giả Quét"),
            received_date=timezone.localdate(),
            qty=Decimal("50"),
            purchase_rate=Decimal(CANARY_UNIT_COST),
        )
        batch_services.publish_batch(batch=self.batch, actor=None)

        # 1. Đơn đang giữ chỗ + khoản chuyển thiếu có raw_payload chứa tên/STK/email người chuyển
        self.holding_order = order_services.create_order(
            customer_phone=CANARY_PHONE,
            customer_name=CANARY_CUSTOMER_NAME,
            delivery_address=CANARY_ADDRESS,
            phone=CANARY_PHONE,
            lines=[{"item_code": "CA-SCAN-01", "qty": Decimal("2")}],
        )
        self.holding_order.cancel_note = "Ghi chú huỷ đơn giả quét"
        self.holding_order.save(update_fields=["cancel_note"])

        PaymentTransaction.objects.create(
            bank_txn_id=CANARY_BANK_TXN_ID,
            sales_order=self.holding_order,
            amount=Decimal("100000"),
            match_status=PaymentTransaction.MatchStatus.UNDERPAID,
            resolution_status=PaymentTransaction.ResolutionStatus.OPEN,
            resolution_note="Ghi chú lệch giả quét",
            raw_payload={
                "payer_name": CANARY_PAYER_NAME,
                "account_number": CANARY_BANK_ACCOUNT,
                "email": CANARY_EMAIL,
                "phone": CANARY_PHONE,
            },
            received_at=timezone.now(),
        )

        # 2. Đơn đã thanh toán -> sinh hoá đơn (có SalesInvoiceLineBatch.unit_cost = 73197), phiếu giao, ConfirmationTask
        self.paid_order = order_services.create_order(
            customer_phone=CANARY_PHONE,
            customer_name=CANARY_CUSTOMER_NAME,
            delivery_address=CANARY_ADDRESS,
            phone=CANARY_PHONE,
            lines=[{"item_code": "CA-SCAN-01", "qty": Decimal("1")}],
        )
        payment_services.confirm_payment(
            order=self.paid_order,
            bank_txn_id="TXN-PAID-SCAN-01",
            amount=self.paid_order.total_amount,
            received_at=timezone.now(),
        )
        self.paid_order.refresh_from_db()
        note = DeliveryNote.objects.get(sales_invoice__sales_order=self.paid_order)
        note.assigned_to = self.staff
        note.recipient_name = CANARY_RECIPIENT_NAME
        note.recipient_phone = CANARY_RECIPIENT_PHONE
        note.failure_note = "Ghi chú giao hỏng giả quét"
        note.note = "Ghi chú phiếu giao giả quét"
        note.save(update_fields=["assigned_to", "recipient_name", "recipient_phone", "failure_note", "note"])

        task = ConfirmationTask.objects.get(note=note)
        task.claimed_by = self.staff
        task.decision_note = "Ghi chú quyết định giả quét"
        task.save(update_fields=["claimed_by", "decision_note", "updated_at"])

        # 3. Thêm 1 phiếu giao FAILED và 1 phiếu hoàn tiền PENDING chứa chữ tự do & mã GD
        self.failed_order = order_services.create_order(
            customer_phone=CANARY_PHONE,
            customer_name=CANARY_CUSTOMER_NAME,
            delivery_address=CANARY_ADDRESS,
            phone=CANARY_PHONE,
            lines=[{"item_code": "CA-SCAN-01", "qty": Decimal("1")}],
        )
        payment_services.confirm_payment(
            order=self.failed_order,
            bank_txn_id="TXN-FAILED-SCAN-02",
            amount=self.failed_order.total_amount,
            received_at=timezone.now(),
        )
        failed_note = DeliveryNote.objects.get(sales_invoice__sales_order=self.failed_order)
        failed_note.status = DeliveryNote.Status.FAILED
        failed_note.failed_at = timezone.now()
        failed_note.assigned_to = self.staff
        failed_note.recipient_name = CANARY_RECIPIENT_NAME
        failed_note.recipient_phone = CANARY_RECIPIENT_PHONE
        failed_note.failure_note = "Ghi chú giao hỏng giả quét"
        failed_note.save(
            update_fields=["status", "failed_at", "assigned_to", "recipient_name", "recipient_phone", "failure_note"]
        )
        failed_task = ConfirmationTask.objects.get(note=failed_note)
        failed_task.state = ConfirmationTask.State.DONE
        failed_task.save(update_fields=["state", "updated_at"])

        Refund.objects.create(
            sales_invoice=failed_note.sales_invoice,
            amount=Decimal("210000"),
            status=Refund.Status.PENDING,
            bank_txn_ref=CANARY_REFUND_REF,
            reason="Lý do hoàn tiền giả quét",
            failure_reason="Lý do hoàn thất bại giả quét",
            created_by=self.staff,
        )

        # 4. Tạm ngưng nhận đơn bởi nhân viên có display_name canary
        shop_ordering_services.pause(actor=self.staff, reason_code=ShopOrderingStatus.Reason.PAYMENT_ISSUE)

    def tearDown(self):
        cache.clear()

    def test_s4_ac2_all_views_match_exact_allowlist_and_contain_zero_forbidden_keys_or_canary_values(self):
        """S4-AC2 (02b §4): Mọi view khớp đúng tập khoá cho phép, không lọt bất kỳ khoá cấm hay chuỗi PII/giá vốn nào."""
        canary_strings = (
            CANARY_CUSTOMER_NAME,
            CANARY_PHONE,
            CANARY_RECIPIENT_NAME,
            CANARY_RECIPIENT_PHONE,
            CANARY_ADDRESS,
            CANARY_EMAIL,
            CANARY_STAFF_USERNAME,
            CANARY_STAFF_DISPLAY,
            CANARY_PAYER_NAME,
            CANARY_BANK_ACCOUNT,
            CANARY_BANK_TXN_ID,
            CANARY_REFUND_REF,
            CANARY_UNIT_COST,
            *CANARY_NOTES,
        )

        for view_name, expected_top_keys in ALLOWED_TOP_KEYS.items():
            with self.subTest(view_name=view_name):
                resp = self.client.get(f"/api/osin/v1/{view_name}", **self.auth)
                self.assertEqual(resp.status_code, 200)
                body = resp.json()

                # 1. Tập khoá cấp trên cùng bằng đúng danh sách cho phép
                self.assertEqual(set(body.keys()), expected_top_keys)

                # 2. Tập khoá bên trong items / checks bằng đúng danh sách cho phép
                if view_name in ALLOWED_ITEM_KEYS:
                    self.assertGreater(len(body["items"]), 0, f"{view_name} phải có dữ liệu thật để quét")
                    for item in body["items"]:
                        self.assertEqual(set(item.keys()), ALLOWED_ITEM_KEYS[view_name])
                        if item["order_code"] is not None:
                            self.assertTrue(item["order_code"].startswith("SO"))
                else:
                    self.assertEqual(body["items"], [])

                if view_name == "health":
                    self.assertEqual(set(body["checks"].keys()), ALLOWED_HEALTH_CHECK_KEYS)

                # 3. Quét đệ quy mọi khoá so với SCRUB_PII_KEYS ∪ COST_KEYS ∪ EXTRA_FORBIDDEN_KEYS
                all_keys = _collect_all_keys(body)
                leaked_keys = all_keys & ALL_FORBIDDEN_KEYS
                self.assertEqual(leaked_keys, set(), f"Rò khoá cấm ở {view_name}: {leaked_keys}")

                # 4. Quét toàn bộ chuỗi trả về không chứa giá trị canary nào
                raw_text = resp.content.decode("utf-8")
                for canary in canary_strings:
                    self.assertNotIn(canary, raw_text, f"Rò chuỗi cấm {canary!r} ở {view_name}")
