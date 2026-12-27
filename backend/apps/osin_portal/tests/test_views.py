"""
Kiểm thử dữ liệu và hành vi từng view của cổng chỉ xem osin (S4-AC1, S4-AC5, S4-AC6, S10, CV-1, 02b §3, §8).
Toàn bộ dữ liệu là giả (bất biến 9).
"""
from datetime import timedelta
from decimal import Decimal
import hashlib
import io
import json
from unittest import mock
from urllib.error import URLError

from django.core.cache import cache
from django.core.management import call_command
from django.db import DatabaseError, OperationalError, connection
from django.test import TestCase, TransactionTestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
import unittest
from rest_framework.test import APIClient

from apps.accounts import roles
from apps.catalog.models import Item, ItemGroup, ItemPrice, PriceList
from apps.common.formatting import iso_utc
from apps.common.tests.fixtures import make_confirming_note, make_order_with_note, make_user
from apps.common.tests.postgres_race import PostgresRaceFixtureMixin
from apps.delivery.models import ConfirmationTask, DeliveryNote
from apps.inventory.batches import services as batch_services
from apps.inventory.models import Warehouse
from apps.purchasing.models import Supplier
from apps.sales.models import Customer, PaymentTransaction, Refund, SalesOrder, ShopOrderingStatus
from apps.sales.orders import services as order_services
from apps.sales.shop_ordering import services as shop_ordering_services

PORTAL_KEY = "osin_portal_views_test_key_0123456789abcdef0123"
PORTAL_KEY_HASH = hashlib.sha256(PORTAL_KEY.encode("utf-8")).hexdigest()


@override_settings(
    OSIN_PORTAL_KEY_SHA256=[PORTAL_KEY_HASH],
    OSIN_PORTAL_ENV="staging",
    SEPAY_ENV="SANDBOX",
    APP_VERSION="api:v36",
    SHOP_EXPECTED_VERSION="shop-sha-01",
)
class OsinPortalViewsTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.auth = {"HTTP_AUTHORIZATION": f"Bearer {PORTAL_KEY}"}
        self.customer = Customer.objects.create(
            phone="0900000222",
            name="Khách Giả View",
            default_address="Số 2 Đường Giả, Phan Thiết",
        )

    def tearDown(self):
        cache.clear()

    def _get(self, view_name: str):
        return self.client.get(f"/api/osin/v1/{view_name}", **self.auth)

    def _make_order(
        self,
        code: str,
        *,
        status: str = SalesOrder.Status.BOOKED,
        total: str = "200000",
        expires_delta_mins: int | None = 25,
        payment_started_at=None,
    ) -> SalesOrder:
        now = timezone.now()
        booked_expires_at = (
            now + timedelta(minutes=expires_delta_mins) if expires_delta_mins is not None else None
        )
        return SalesOrder.objects.create(
            code=code,
            customer=self.customer,
            status=status,
            delivery_address="Số 2 Đường Giả, Phan Thiết",
            phone="0900000222",
            total_amount=Decimal(total),
            booked_expires_at=booked_expires_at,
            payment_started_at=payment_started_at,
        )

    # --- 1. payment_mismatches (02b §3.2) ---

    def test_payment_mismatches_all_five_kinds_held_order_and_resolved_excluded(self):
        """S4-AC1 (02b §3.2): Đủ 5 kind (duplicate đè short), không đơn -> null, giữ chờ Lộc -> hold_expires_at null, RESOLVED ẩn."""
        base_time = timezone.now() - timedelta(minutes=10)

        order_active = self._make_order("SO261228-PM0001", status=SalesOrder.Status.BOOKED, total="300000", expires_delta_mins=20)
        order_held = self._make_order("SO261228-PM0002", status=SalesOrder.Status.BOOKED, total="400000", expires_delta_mins=-15)
        order_paid = self._make_order("SO261228-PM0003", status=SalesOrder.Status.PAID, total="250000", expires_delta_mins=10)
        order_cancelled = self._make_order("SO261228-PM0004", status=SalesOrder.Status.AUTO_CANCELLED, total="180000", expires_delta_mins=-5)

        # 1. short (đơn BOOKED còn hạn -> hold_expires_at có mốc)
        PaymentTransaction.objects.create(
            bank_txn_id="TXN-PM-SHORT",
            sales_order=order_active,
            amount=Decimal("120000"),
            match_status=PaymentTransaction.MatchStatus.UNDERPAID,
            resolution_status=PaymentTransaction.ResolutionStatus.OPEN,
            received_at=base_time,
        )
        # 2. short trên đơn quá hạn giữ chờ Lộc -> hold_expires_at = None
        PaymentTransaction.objects.create(
            bank_txn_id="TXN-PM-HELD",
            sales_order=order_held,
            amount=Decimal("150000"),
            match_status=PaymentTransaction.MatchStatus.UNDERPAID,
            resolution_status=PaymentTransaction.ResolutionStatus.OPEN,
            received_at=base_time + timedelta(seconds=1),
        )
        # 3. duplicate đè short khi có duplicate_warning
        PaymentTransaction.objects.create(
            bank_txn_id="TXN-PM-DUP",
            sales_order=order_active,
            amount=Decimal("120000"),
            match_status=PaymentTransaction.MatchStatus.UNDERPAID,
            duplicate_warning="Nghi trùng khoản nhập tay",
            resolution_status=PaymentTransaction.ResolutionStatus.OPEN,
            received_at=base_time + timedelta(seconds=2),
        )
        # 4. over (phần thừa)
        PaymentTransaction.objects.create(
            bank_txn_id="TXN-PM-OVER",
            sales_order=order_paid,
            amount=Decimal("50000"),
            match_status=PaymentTransaction.MatchStatus.OVERPAID,
            resolution_status=PaymentTransaction.ResolutionStatus.OPEN,
            received_at=base_time + timedelta(seconds=3),
        )
        # 5. after_cancel (ORPHAN)
        PaymentTransaction.objects.create(
            bank_txn_id="TXN-PM-ORPHAN",
            sales_order=order_cancelled,
            amount=Decimal("180000"),
            match_status=PaymentTransaction.MatchStatus.ORPHAN,
            resolution_status=PaymentTransaction.ResolutionStatus.OPEN,
            received_at=base_time + timedelta(seconds=4),
        )
        # 6. unmatched (không có đơn)
        PaymentTransaction.objects.create(
            bank_txn_id="TXN-PM-UNMATCHED",
            sales_order=None,
            amount=Decimal("99000"),
            match_status=PaymentTransaction.MatchStatus.UNMATCHED,
            resolution_status=PaymentTransaction.ResolutionStatus.OPEN,
            received_at=base_time + timedelta(seconds=5),
        )
        # Giao dịch đã RESOLVED và MATCHED thường -> không xuất hiện
        PaymentTransaction.objects.create(
            bank_txn_id="TXN-PM-RESOLVED",
            sales_order=order_paid,
            amount=Decimal("10000"),
            match_status=PaymentTransaction.MatchStatus.OVERPAID,
            resolution_status=PaymentTransaction.ResolutionStatus.RESOLVED,
            received_at=base_time + timedelta(seconds=6),
        )
        PaymentTransaction.objects.create(
            bank_txn_id="TXN-PM-MATCHED-NORMAL",
            sales_order=order_paid,
            amount=Decimal("250000"),
            match_status=PaymentTransaction.MatchStatus.MATCHED,
            resolution_status=None,
            received_at=base_time + timedelta(seconds=7),
        )

        resp = self._get("payment_mismatches")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertIs(body["complete"], True)
        items = body["items"]
        self.assertEqual(len(items), 6)

        self.assertEqual(items[0]["order_code"], "SO261228-PM0001")
        self.assertEqual(items[0]["kind"], "short")
        self.assertEqual(items[0]["expected_amount"], "300000")
        self.assertEqual(items[0]["received_amount"], "120000")
        self.assertEqual(items[0]["order_state"], "BOOKED")
        self.assertEqual(items[0]["hold_expires_at"], iso_utc(order_active.booked_expires_at))

        self.assertEqual(items[1]["order_code"], "SO261228-PM0002")
        self.assertEqual(items[1]["kind"], "short")
        self.assertIsNone(items[1]["hold_expires_at"])

        self.assertEqual(items[2]["kind"], "duplicate")

        self.assertEqual(items[3]["kind"], "over")
        self.assertEqual(items[3]["received_amount"], "50000")
        self.assertEqual(items[3]["order_state"], "PAID")
        self.assertIsNone(items[3]["hold_expires_at"])

        self.assertEqual(items[4]["kind"], "after_cancel")
        self.assertEqual(items[4]["order_state"], "AUTO_CANCELLED")
        self.assertIsNone(items[4]["hold_expires_at"])

        self.assertEqual(items[5]["kind"], "unmatched")
        self.assertIsNone(items[5]["order_code"])
        self.assertIsNone(items[5]["expected_amount"])
        self.assertIsNone(items[5]["order_state"])
        self.assertIsNone(items[5]["hold_expires_at"])

    def test_payment_mismatches_anomalous_matched_in_open_queue_marks_incomplete(self):
        """02b §3.2: MATCHED nằm nhầm ở resolution_status=OPEN thì bỏ qua và hạ complete:false."""
        order = self._make_order("SO261228-PMANOM", status=SalesOrder.Status.PAID)
        PaymentTransaction.objects.create(
            bank_txn_id="TXN-PM-ANOMALOUS",
            sales_order=order,
            amount=Decimal("200000"),
            match_status=PaymentTransaction.MatchStatus.MATCHED,
            resolution_status=PaymentTransaction.ResolutionStatus.OPEN,
            received_at=timezone.now(),
        )
        resp = self._get("payment_mismatches")
        self.assertEqual(resp.status_code, 200)
        self.assertIs(resp.json()["complete"], False)
        self.assertEqual(resp.json()["items"], [])

    # --- 2. holding_orders (02b §3.3) ---

    def test_holding_orders_active_held_stale_and_recent_auto_cancelled(self):
        """S4-AC1 (02b §3.3): BOOKED còn hạn, quá hạn có tiền (null), quá hạn không tiền (giữ mốc), AUTO_CANCELLED <=60p và >60p."""
        started = timezone.now() - timedelta(minutes=5)
        o_active = self._make_order(
            "SO261228-HO0001", status=SalesOrder.Status.BOOKED, total="150000", expires_delta_mins=20, payment_started_at=started
        )
        o_held = self._make_order(
            "SO261228-HO0002", status=SalesOrder.Status.BOOKED, total="220000", expires_delta_mins=-15
        )
        PaymentTransaction.objects.create(
            bank_txn_id="TXN-HO-HELD",
            sales_order=o_held,
            amount=Decimal("100000"),
            match_status=PaymentTransaction.MatchStatus.UNDERPAID,
            resolution_status=PaymentTransaction.ResolutionStatus.OPEN,
            received_at=timezone.now() - timedelta(minutes=20),
        )
        o_stale_unpaid = self._make_order(
            "SO261228-HO0003", status=SalesOrder.Status.BOOKED, total="180000", expires_delta_mins=-12
        )
        o_released_recent = self._make_order(
            "SO261228-HO0004", status=SalesOrder.Status.AUTO_CANCELLED, total="130000", expires_delta_mins=-30
        )
        # AUTO_CANCELLED cũ hơn 60 phút và đơn PAID -> không xuất hiện
        self._make_order(
            "SO261228-HO0005", status=SalesOrder.Status.AUTO_CANCELLED, total="130000", expires_delta_mins=-90
        )
        self._make_order(
            "SO261228-HO0006", status=SalesOrder.Status.PAID, total="130000", expires_delta_mins=10
        )

        resp = self._get("holding_orders")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertIs(body["complete"], True)
        by_code = {item["order_code"]: item for item in body["items"]}
        self.assertEqual(
            list(by_code.keys()),
            ["SO261228-HO0001", "SO261228-HO0002", "SO261228-HO0003", "SO261228-HO0004"],
        )

        self.assertEqual(by_code["SO261228-HO0001"]["hold_expires_at"], iso_utc(o_active.booked_expires_at))
        self.assertEqual(by_code["SO261228-HO0001"]["payment_started_at"], iso_utc(started))
        self.assertEqual(by_code["SO261228-HO0001"]["amount"], "150000")
        self.assertIs(by_code["SO261228-HO0001"]["stock_released"], False)

        self.assertIsNone(by_code["SO261228-HO0002"]["hold_expires_at"])
        self.assertIs(by_code["SO261228-HO0002"]["stock_released"], False)

        self.assertEqual(by_code["SO261228-HO0003"]["hold_expires_at"], iso_utc(o_stale_unpaid.booked_expires_at))
        self.assertIs(by_code["SO261228-HO0003"]["stock_released"], False)

        self.assertEqual(by_code["SO261228-HO0004"]["hold_expires_at"], iso_utc(o_released_recent.booked_expires_at))
        self.assertIs(by_code["SO261228-HO0004"]["stock_released"], True)

    # --- 3. call_tasks (02b §3.4) ---

    def test_call_tasks_all_four_kinds_six_sources_sorting_and_exclusions(self):
        """S4-AC1 (02b §3.4): Đủ 4 kind với 6 nguồn, sắp due_at tăng dần (null cuối), DONE ẩn, Refund không đơn -> order_code null."""
        now = timezone.now()

        # Nguồn 1: PENDING + CONFIRMING (due_at = issued_at + 60m)
        o_pending, _, note_pending = make_confirming_note("SO261228-CT0001", "0900000301")
        inv_pending = note_pending.sales_invoice
        inv_pending.issued_at = now - timedelta(minutes=10)
        inv_pending.save(update_fields=["issued_at"])

        # Nguồn 2: CALLBACK + CONFIRMING (due_at = callback_at sớm nhất -> đứng đầu)
        o_cb, _, note_cb = make_confirming_note("SO261228-CT0002", "0900000302")
        task_cb = note_cb.confirmation
        cb_due = now + timedelta(minutes=5)
        task_cb.state = ConfirmationTask.State.CALLBACK
        task_cb.callback_at = cb_due
        task_cb.save(update_fields=["state", "callback_at", "updated_at"])

        # Nguồn 3: ESCALATED (due_at = escalated_at + 30m)
        o_esc, _, note_esc = make_confirming_note("SO261228-CT0003", "0900000303")
        task_esc = note_esc.confirmation
        esc_at = now - timedelta(minutes=15)
        task_esc.state = ConfirmationTask.State.ESCALATED
        task_esc.escalated_at = esc_at
        task_esc.save(update_fields=["state", "escalated_at", "updated_at"])

        # Nguồn 4: DeliveryNote FAILED (due_at = None)
        o_fail, _, note_fail = make_order_with_note("SO261228-CT0004", "0900000304", confirmed=True)
        fail_at = now - timedelta(minutes=20)
        note_fail.status = DeliveryNote.Status.FAILED
        note_fail.failed_at = fail_at
        note_fail.save(update_fields=["status", "failed_at"])

        # Nguồn 5a: Refund PENDING gắn hoá đơn (due_at = created_at + 30d)
        o_ref, _, note_ref = make_order_with_note("SO261228-CT0005", "0900000305", confirmed=True)
        refund_inv = Refund.objects.create(
            sales_invoice=note_ref.sales_invoice,
            amount=Decimal("100000"),
            status=Refund.Status.PENDING,
        )

        # Nguồn 5b: Refund PENDING gắn giao dịch không đơn -> order_code = None
        unmatched_tx = PaymentTransaction.objects.create(
            bank_txn_id="TXN-CT-UNMATCHED",
            sales_order=None,
            amount=Decimal("80000"),
            match_status=PaymentTransaction.MatchStatus.UNMATCHED,
            resolution_status=PaymentTransaction.ResolutionStatus.OPEN,
            received_at=now - timedelta(hours=1),
        )
        Refund.objects.create(
            payment_transaction=unmatched_tx,
            amount=Decimal("80000"),
            status=Refund.Status.PENDING,
        )

        # Nguồn 5c: Refund PENDING gắn giao dịch CÓ đơn -> order_code lấy từ đơn của giao dịch
        o_tx_ref = self._make_order("SO261228-CT0007", status=SalesOrder.Status.AUTO_CANCELLED, expires_delta_mins=-5)
        orphan_tx = PaymentTransaction.objects.create(
            bank_txn_id="TXN-CT-ORPHAN",
            sales_order=o_tx_ref,
            amount=Decimal("90000"),
            match_status=PaymentTransaction.MatchStatus.ORPHAN,
            resolution_status=PaymentTransaction.ResolutionStatus.OPEN,
            received_at=now - timedelta(minutes=30),
        )
        Refund.objects.create(
            payment_transaction=orphan_tx,
            amount=Decimal("90000"),
            status=Refund.Status.PENDING,
        )

        # Nguồn 6: ConfirmationTask REFUND_CALL (due_at = None)
        o_rcall, _, note_rcall = make_confirming_note("SO261228-CT0006", "0900000306")
        note_rcall.status = DeliveryNote.Status.CANCELLED
        note_rcall.save(update_fields=["status"])
        task_rcall = note_rcall.confirmation
        task_rcall.state = ConfirmationTask.State.REFUND_CALL
        task_rcall.save(update_fields=["state", "updated_at"])

        # Đã xong (DONE + COMPLETED + REFUNDED) -> không được xuất hiện
        _, _, note_done = make_order_with_note("SO261228-CTDONE", "0900000399", confirmed=True)
        Refund.objects.create(
            sales_invoice=note_done.sales_invoice,
            amount=Decimal("50000"),
            status=Refund.Status.REFUNDED,
            bank_txn_ref="DONE-REF",
        )

        resp = self._get("call_tasks")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertIs(body["complete"], True)
        items = body["items"]
        self.assertEqual(len(items), 8)

        # Các mục có due_at đứng trước theo thứ tự tăng dần; các mục due_at=None đứng cuối
        non_null_dues = [it["due_at"] for it in items if it["due_at"] is not None]
        self.assertEqual(len(non_null_dues), 6)
        self.assertEqual(non_null_dues, sorted(non_null_dues))
        self.assertIsNone(items[6]["due_at"])
        self.assertIsNone(items[7]["due_at"])

        summary = {(it["order_code"], it["kind"], it["assigned_role"]): it for it in items}
        self.assertIn((o_pending.code, "confirm", "customer_service"), summary)
        self.assertIn((o_cb.code, "confirm", "customer_service"), summary)
        self.assertEqual(summary[(o_cb.code, "confirm", "customer_service")]["due_at"], iso_utc(cb_due))
        self.assertIn((o_esc.code, "decision", "manager"), summary)
        self.assertEqual(
            summary[(o_esc.code, "decision", "manager")]["due_at"],
            iso_utc(esc_at + timedelta(minutes=30)),
        )
        self.assertIn((o_fail.code, "delivery_failed", "manager"), summary)
        self.assertIsNone(summary[(o_fail.code, "delivery_failed", "manager")]["due_at"])
        self.assertIn((o_ref.code, "refund", "owner"), summary)
        self.assertEqual(
            summary[(o_ref.code, "refund", "owner")]["due_at"],
            iso_utc(refund_inv.created_at + timedelta(days=30)),
        )
        self.assertIn((o_tx_ref.code, "refund", "owner"), summary)
        self.assertIn((None, "refund", "owner"), summary)
        self.assertIn((o_rcall.code, "refund", "customer_service"), summary)
        self.assertIsNone(summary[(o_rcall.code, "refund", "customer_service")]["due_at"])

    # --- 4. ordering_pause (02b §3.5) ---

    def test_ordering_pause_missing_row_open_and_paused_by_owner_or_manager(self):
        """02b §3.5: Không dòng pk=1 -> mở; đang mở -> paused:false; tạm ngưng bởi owner/manager -> by_staff_alias là mã vai."""
        ShopOrderingStatus.objects.all().delete()
        resp_missing = self._get("ordering_pause")
        self.assertEqual(resp_missing.status_code, 200)
        self.assertEqual(
            {k: resp_missing.json()[k] for k in ("paused", "since", "reason", "by_staff_alias")},
            {"paused": False, "since": None, "reason": None, "by_staff_alias": None},
        )

        owner = make_user("pause_owner_fake", roles.OWNER, roles.MANAGER)
        manager = make_user("pause_manager_fake", roles.MANAGER)

        shop_ordering_services.pause(actor=owner, reason_code=ShopOrderingStatus.Reason.PAYMENT_ISSUE)
        resp_owner = self._get("ordering_pause").json()
        self.assertIs(resp_owner["paused"], True)
        self.assertEqual(resp_owner["reason"], "PAYMENT_ISSUE")
        self.assertEqual(resp_owner["by_staff_alias"], "owner")
        self.assertTrue(resp_owner["since"].endswith("Z"))

        shop_ordering_services.resume(actor=owner)
        resp_open = self._get("ordering_pause").json()
        self.assertIs(resp_open["paused"], False)
        self.assertIsNone(resp_open["since"])
        self.assertIsNone(resp_open["reason"])
        self.assertIsNone(resp_open["by_staff_alias"])

        shop_ordering_services.pause(actor=manager, reason_code=ShopOrderingStatus.Reason.SYSTEM_ISSUE)
        resp_mgr = self._get("ordering_pause").json()
        self.assertIs(resp_mgr["paused"], True)
        self.assertEqual(resp_mgr["reason"], "SYSTEM_ISSUE")
        self.assertEqual(resp_mgr["by_staff_alias"], "manager")

        # Nhân viên không thuộc owner/manager -> by_staff_alias = "staff"
        warehouse_user = make_user("pause_warehouse_fake", roles.WAREHOUSE_STAFF)
        ShopOrderingStatus.objects.filter(pk=ShopOrderingStatus.SINGLETON_PK).update(paused_by=warehouse_user)
        resp_staff = self._get("ordering_pause").json()
        self.assertEqual(resp_staff["by_staff_alias"], "staff")

    # --- 5. health (02b §3.1 & CV-1 periodic-tick) ---

    def test_health_ok_db_failure_stale_jobs_env_mismatch_and_adapter_cache(self):
        """02b §3.1: DB ổn -> ok:true; DB hỏng -> vẫn 200 db:false, ok:false; đơn treo/env lệch -> ok:false; adapter cache 60s."""
        resp = self._get("health")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertIs(body["ok"], True)
        self.assertIs(body["complete"], True)
        self.assertEqual(body["app_version"], "api:v36")
        self.assertEqual(
            body["checks"],
            {
                "db": True,
                "ttl_job_last_run_at": None,
                "confirmation_job_last_run_at": None,
                "payment_adapter_ok": None,
                "last_backup_at": None,
            },
        )

        # DB lỗi -> health vẫn trả 200 với db:false, ok:false, complete:false
        with mock.patch("django.db.connection.cursor", side_effect=OperationalError("db down")):
            resp_db_down = self._get("health")
        self.assertEqual(resp_db_down.status_code, 200)
        self.assertIs(resp_db_down.json()["checks"]["db"], False)
        self.assertIs(resp_db_down.json()["ok"], False)
        self.assertIs(resp_db_down.json()["complete"], False)

        # Env lệch SEPAY_ENV -> ok:false
        with override_settings(OSIN_PORTAL_ENV="production", SEPAY_ENV="SANDBOX"):
            resp_env_mismatch = self._get("health")
        self.assertEqual(resp_env_mismatch.status_code, 200)
        self.assertIs(resp_env_mismatch.json()["ok"], False)

        # Adapter healthz: thành công + cache 60s (gọi 2 lần chỉ 1 lần urlopen)
        fake_http_resp = mock.MagicMock()
        fake_http_resp.status = 200
        fake_http_resp.read.return_value = json.dumps({"status": "ok"}).encode("utf-8")
        fake_http_resp.__enter__.return_value = fake_http_resp
        fake_http_resp.__exit__.return_value = False

        with override_settings(OSIN_PORTAL_ADAPTER_HEALTHZ_URL="https://adapter.example.invalid/healthz"):
            with mock.patch("urllib.request.urlopen", return_value=fake_http_resp) as mocked_open:
                r1 = self._get("health").json()
                r2 = self._get("health").json()
            self.assertEqual(mocked_open.call_count, 1)
            self.assertIs(r1["checks"]["payment_adapter_ok"], True)
            self.assertIs(r2["checks"]["payment_adapter_ok"], True)

            cache.clear()
            with mock.patch("urllib.request.urlopen", side_effect=URLError("timeout")) as mocked_fail:
                r_err1 = self._get("health").json()
                r_err2 = self._get("health").json()
            self.assertEqual(mocked_fail.call_count, 1)
            self.assertIs(r_err1["checks"]["payment_adapter_ok"], False)
            self.assertIs(r_err2["checks"]["payment_adapter_ok"], False)

        # Đơn BOOKED quá hạn không tiền quá ngưỡng grace -> ok:false
        self._make_order("SO261228-STALE1", status=SalesOrder.Status.BOOKED, expires_delta_mins=-15)
        resp_stale = self._get("health").json()
        self.assertIs(resp_stale["checks"]["db"], True)
        self.assertIs(resp_stale["ok"], False)
        self.assertIs(resp_stale["complete"], True)

        # Lỗi đếm đơn treo dù SELECT 1 qua được -> vẫn trả 200 với complete:false, ok:false
        with mock.patch("apps.osin_portal.builders.stale_booked_order_count", side_effect=DatabaseError("count timeout")):
            resp_count_err = self._get("health")
        self.assertEqual(resp_count_err.status_code, 200)
        self.assertIs(resp_count_err.json()["checks"]["db"], True)
        self.assertIs(resp_count_err.json()["complete"], False)
        self.assertIs(resp_count_err.json()["ok"], False)

    @override_settings(INTERNAL_SERVICE_TOKEN="tick-token-portal-test-1234567890")
    def test_health_heartbeats_from_commands_and_periodic_tick_cv1(self):
        """02b §3.1 + CV-1: cancel_unpaid_expired, process_confirmation_deadlines và periodic-tick cập nhật mốc chạy job."""
        order_services.cancel_unpaid_expired()
        after_ttl = self._get("health").json()["checks"]
        self.assertIsNotNone(after_ttl["ttl_job_last_run_at"])
        self.assertIsNone(after_ttl["confirmation_job_last_run_at"])

        call_command("process_confirmation_deadlines", stdout=io.StringIO())
        after_cmd = self._get("health").json()["checks"]
        self.assertIsNotNone(after_cmd["confirmation_job_last_run_at"])

        # CV-1: periodic-tick thành công ghi cả ttl_job và confirmation_job, giữ nguyên thân trả về
        cache.clear()
        tick_ok = self.client.post(
            "/api/internal/jobs/periodic-tick/",
            format="json",
            HTTP_X_INTERNAL_TOKEN="tick-token-portal-test-1234567890",
        )
        self.assertEqual(tick_ok.status_code, 200)
        self.assertEqual(
            tick_ok.json(),
            {
                "ok": True,
                "cancelled": 0,
                "escalated": 0,
                "auto_cancelled": 0,
                "blocked": 0,
                "confirmation_ok": True,
            },
        )
        checks_after_tick_ok = self._get("health").json()["checks"]
        self.assertIsNotNone(checks_after_tick_ok["ttl_job_last_run_at"])
        self.assertIsNotNone(checks_after_tick_ok["confirmation_job_last_run_at"])

        # CV-1: bước gọi xác nhận trong periodic-tick gặp lỗi -> KHÔNG ghi confirmation_job_last_run_at
        cache.clear()
        with self.assertLogs("cangca.sales.ttl", level="ERROR"):
            with mock.patch(
                "apps.delivery.confirmation.services.escalate_expired_windows",
                side_effect=RuntimeError("boom"),
            ):
                tick_fail = self.client.post(
                    "/api/internal/jobs/periodic-tick/",
                    format="json",
                    HTTP_X_INTERNAL_TOKEN="tick-token-portal-test-1234567890",
                )
        self.assertEqual(tick_fail.status_code, 200)
        self.assertIs(tick_fail.json()["confirmation_ok"], False)
        checks_after_tick_fail = self._get("health").json()["checks"]
        self.assertIsNotNone(checks_after_tick_fail["ttl_job_last_run_at"])
        self.assertIsNone(checks_after_tick_fail["confirmation_job_last_run_at"])

    # --- 6. release (S10, 02b §3.6) ---

    def test_s10_release_versions_fallback_and_incomplete_when_backend_version_empty(self):
        """S10 (02b §3.6): release trả backend_version, frontend_version_expected (rỗng -> bằng APP_VERSION), thiếu APP_VERSION -> complete:false."""
        resp = self._get("release")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(
            {
                k: resp.json()[k]
                for k in ("complete", "backend_version", "frontend_version_expected", "deploying", "started_at")
            },
            {
                "complete": True,
                "backend_version": "api:v36",
                "frontend_version_expected": "shop-sha-01",
                "deploying": None,
                "started_at": None,
            },
        )

        with override_settings(APP_VERSION="api:v37", SHOP_EXPECTED_VERSION=""):
            body_fallback = self._get("release").json()
            self.assertIs(body_fallback["complete"], True)
            self.assertEqual(body_fallback["backend_version"], "api:v37")
            self.assertEqual(body_fallback["frontend_version_expected"], "api:v37")

        with override_settings(APP_VERSION="", SHOP_EXPECTED_VERSION=""):
            body_empty = self._get("release").json()
            self.assertIs(body_empty["complete"], False)
            self.assertIsNone(body_empty["backend_version"])
            self.assertIsNone(body_empty["frontend_version_expected"])

    # --- 7. Trần dòng & lỗi DB (S4-AC5, S4-AC6, 02b §3.0) ---

    def test_s4_ac5_max_items_cap_200_sets_complete_false(self):
        """02b §3.0, §8: Quá 200 dòng mặc định -> trả đúng 200 dòng đầu và complete:false."""
        now = timezone.now()
        SalesOrder.objects.bulk_create(
            [
                SalesOrder(
                    code=f"SO261228-CAP{i:03d}",
                    customer=self.customer,
                    status=SalesOrder.Status.BOOKED,
                    delivery_address="Số 2 Đường Giả",
                    phone="0900000222",
                    total_amount=Decimal("100000"),
                    booked_expires_at=now + timedelta(minutes=20),
                )
                for i in range(201)
            ]
        )
        resp = self._get("holding_orders")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(len(body["items"]), 200)
        self.assertIs(body["complete"], False)

    def test_s4_ac5_database_error_returns_503_with_complete_false_and_no_error_leak(self):
        """S4-AC5 (02b §3.0, §8): Lỗi DB (OperationalError / hết statement_timeout) -> 503 complete:false, không lộ chi tiết lỗi."""
        for view_name in ("payment_mismatches", "holding_orders", "call_tasks", "ordering_pause"):
            with self.subTest(view_name=view_name):
                with mock.patch(
                    f"apps.osin_portal.views.IMPLEMENTED_VIEWS",
                    {view_name: mock.Mock(side_effect=OperationalError("sensitive pg detail 10.0.0.5"))},
                ):
                    resp = self._get(view_name)
                self.assertEqual(resp.status_code, 503)
                body = resp.json()
                self.assertIs(body["complete"], False)
                self.assertEqual(body["items"], [])
                self.assertNotIn("sensitive", resp.content.decode("utf-8"))

    # --- 8. Cố định số câu truy vấn (S4-AC6, chống N+1) ---

    def test_s4_ac6_query_count_is_constant_independent_of_row_count(self):
        """02b §7, §8: Số truy vấn SQL mỗi view cố định (O(1)), không tăng theo số dòng."""
        g = ItemGroup.objects.create(name="Nhóm Giả")
        item = Item.objects.create(code="CA-PORTAL-Q", name="Cá Giả", item_group=g)
        pl = PriceList.objects.create(name="Lẻ Giả", is_default=True)
        ItemPrice.objects.create(
            price_list=pl, item=item, rate=Decimal("100000"), valid_from=timezone.localdate() - timedelta(days=1)
        )
        b = batch_services.create_batch(
            item=item,
            supplier=Supplier.objects.create(name="Đầu mối Giả"),
            warehouse=Warehouse.objects.create(name="Kho Giả"),
            received_date=timezone.localdate(),
            qty=Decimal("100"),
            purchase_rate=Decimal("60000"),
        )
        batch_services.publish_batch(batch=b, actor=None)
        owner = make_user("qcount_owner", roles.OWNER)
        shop_ordering_services.pause(actor=owner, reason_code=ShopOrderingStatus.Reason.STOCK_UPDATE)

        def seed_one_set(idx: int):
            o = self._make_order(f"SO261228-QC{idx:04d}", status=SalesOrder.Status.BOOKED, expires_delta_mins=-10)
            PaymentTransaction.objects.create(
                bank_txn_id=f"TXN-QC-{idx}",
                sales_order=o,
                amount=Decimal("50000"),
                match_status=PaymentTransaction.MatchStatus.UNDERPAID,
                resolution_status=PaymentTransaction.ResolutionStatus.OPEN,
                received_at=timezone.now(),
            )
            _, _, note = make_confirming_note(f"SO261228-QN{idx:04d}", f"0900001{idx:03d}")
            Refund.objects.create(
                sales_invoice=note.sales_invoice,
                amount=Decimal("50000"),
                status=Refund.Status.PENDING,
            )

        seed_one_set(1)
        counts_single = {}
        for view_name in ("release", "ordering_pause", "payment_mismatches", "holding_orders", "call_tasks", "health"):
            with CaptureQueriesContext(connection) as ctx:
                r = self._get(view_name)
                self.assertEqual(r.status_code, 200)
            counts_single[view_name] = len(ctx)

        self.assertEqual(counts_single["release"], 0)

        for idx in range(2, 8):
            seed_one_set(idx)

        for view_name, single_n in counts_single.items():
            with self.subTest(view_name=view_name):
                with self.assertNumQueries(single_n):
                    r = self._get(view_name)
                    self.assertEqual(r.status_code, 200)

    def test_postgres_readonly_and_statement_timeout_commands_are_issued(self):
        """02b §3.0: Khi connection.vendor == 'postgresql' ở giao dịch cấp cao nhất, đặt READ ONLY và statement_timeout."""
        import contextlib
        from apps.osin_portal.views import _execute_in_readonly_transaction

        fake_cursor = mock.MagicMock()
        fake_cursor.__enter__.return_value = fake_cursor
        fake_cursor.__exit__.return_value = False

        with (
            mock.patch("apps.osin_portal.views.transaction.atomic", return_value=contextlib.nullcontext()),
            mock.patch.object(connection, "vendor", "postgresql"),
            mock.patch.object(connection, "savepoint_ids", []),
            mock.patch.object(connection, "cursor", return_value=fake_cursor),
            override_settings(OSIN_PORTAL_STATEMENT_TIMEOUT_MS=800),
        ):
            result = _execute_in_readonly_transaction(lambda *, now: {"ok": True}, now=timezone.now())

        self.assertEqual(result, {"ok": True})
        executed_sql = [call.args[0] for call in fake_cursor.execute.call_args_list]
        self.assertEqual(
            executed_sql,
            [
                "SET TRANSACTION READ ONLY",
                "SET LOCAL statement_timeout = '800ms'",
            ],
        )


@unittest.skipUnless(connection.vendor == "postgresql", "Chỉ chạy trên PostgreSQL thật (CI)")
@override_settings(
    OSIN_PORTAL_KEY_SHA256=[PORTAL_KEY_HASH],
    OSIN_PORTAL_ENV="staging",
    SEPAY_ENV="SANDBOX",
)
class OsinPortalPostgresReadonlyTransactionTests(PostgresRaceFixtureMixin, TransactionTestCase):
    def test_postgres_top_level_readonly_transaction_blocks_writes_and_returns_503(self):
        """02b §3.0, §7: Trên PostgreSQL thật, giao dịch READ ONLY chặn ghi dữ liệu và trả 503 complete:false."""
        client = APIClient()
        auth = {"HTTP_AUTHORIZATION": f"Bearer {PORTAL_KEY}"}

        resp_ok = client.get("/api/osin/v1/holding_orders", **auth)
        self.assertEqual(resp_ok.status_code, 200)
        self.assertIs(resp_ok.json()["complete"], True)

        def write_attempt(*, now):
            Customer.objects.create(phone="0900099999", name="Khách Giả Chặn Ghi", default_address="Phan Thiết")
            return {}

        with mock.patch("apps.osin_portal.views.IMPLEMENTED_VIEWS", {"holding_orders": write_attempt}):
            resp_blocked = client.get("/api/osin/v1/holding_orders", **auth)
        self.assertEqual(resp_blocked.status_code, 503)
        self.assertIs(resp_blocked.json()["complete"], False)
        self.assertEqual(Customer.objects.filter(phone="0900099999").count(), 0)
