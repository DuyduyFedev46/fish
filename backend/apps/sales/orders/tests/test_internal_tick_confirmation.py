"""
CV-1 (2026-12-28-tick-confirmation): Kiểm thử endpoint nội bộ
`POST /api/internal/jobs/periodic-tick/` chạy luôn bước quét quá hạn gọi xác nhận
(`escalate_expired_windows` + `auto_cancel_overdue`, CS-07 / CS-08, BR-GH-13 / BR-HT-10 / BR-LO-05)
sau bước dọn đơn giữ chỗ quá TTL (`cancel_unpaid_expired`, BR-BH-03/04).

Bao phủ AC1–AC7, bất biến 1 (không rò giá vốn) và bất biến 9 (không trả / không ghi log
mã đơn, tên, SĐT, địa chỉ khách). Toàn bộ dữ liệu là giả.
"""
from datetime import timedelta
from decimal import Decimal
import logging
from unittest import mock
import uuid

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from apps.accounts import roles
from apps.accounts.models import AuditLog
from apps.catalog.models import Item, ItemGroup, ItemPrice, PriceList
from apps.common.tests.fixtures import make_user
from apps.delivery.confirmation import services as confirmation_services
from apps.delivery.models import ConfirmationTask, DeliveryNote
from apps.inventory.batches import services as batch_services
from apps.inventory.models import Batch, Warehouse
from apps.purchasing.models import Supplier
from apps.sales.models import Refund, SalesOrder
from apps.sales.orders import services as order_services
from apps.sales.payments import services as payment_services

PERIODIC_TICK_URL = "/api/internal/jobs/periodic-tick/"
VALID_TOKEN = "internal-tick-confirmation-secret-test"

FAKE_TTL_PHONE = "0900001101"
FAKE_TTL_NAME = "Khách Giả Giữ Chỗ"
FAKE_TTL_ADDRESS = "Số 11 Đường Thử Nghiệm, Phan Thiết"

FAKE_ESCALATE_PHONE = "0900001202"
FAKE_ESCALATE_NAME = "Khách Giả Không Nghe"
FAKE_ESCALATE_ADDRESS = "Số 22 Đường Thử Nghiệm, Phan Thiết"

FAKE_RECENT_PHONE = "0900001299"
FAKE_RECENT_NAME = "Khách Giả Mới Gọi"
FAKE_RECENT_ADDRESS = "Số 29 Đường Thử Nghiệm, Phan Thiết"

FAKE_CANCEL_PHONE = "0900001303"
FAKE_CANCEL_NAME = "Khách Giả Quá Hạn Quyết"
FAKE_CANCEL_ADDRESS = "Số 33 Đường Thử Nghiệm, Phan Thiết"

FAKE_BLOCKED_PHONE = "0900001404"
FAKE_BLOCKED_NAME = "Khách Giả Lô Đã Đóng"
FAKE_BLOCKED_ADDRESS = "Số 44 Đường Thử Nghiệm, Phan Thiết"

EXPECTED_KEYS = {
    "ok",
    "cancelled",
    "escalated",
    "auto_cancelled",
    "blocked",
    "confirmation_ok",
}


class _LogCaptureHandler(logging.Handler):
    def __init__(self):
        super().__init__(level=logging.DEBUG)
        self.messages = []

    def emit(self, record):
        self.messages.append(self.format(record))


@override_settings(INTERNAL_SERVICE_TOKEN=VALID_TOKEN)
class PeriodicTickConfirmationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.warehouse = Warehouse.objects.create(name="Kho thử tick")
        self.supplier = Supplier.objects.create(name="Đầu mối thử tick")
        self.price_list = PriceList.objects.create(name="Bán lẻ thử", is_default=True)
        self.item_group = ItemGroup.objects.create(name="Hải sản thử tick")

        today = timezone.localdate()
        self.item = Item.objects.create(
            code="CA-TICK-CONF",
            name="Cá thu thử xác nhận",
            item_group=self.item_group,
        )
        ItemPrice.objects.create(
            price_list=self.price_list,
            item=self.item,
            rate=Decimal("160000"),
            valid_from=today - timedelta(days=1),
        )
        self.batch = batch_services.create_batch(
            item=self.item,
            supplier=self.supplier,
            warehouse=self.warehouse,
            received_date=today,
            qty=Decimal("80"),
            purchase_rate=Decimal("91234"),
        )
        batch_services.publish_batch(batch=self.batch, actor=None)

        self.agent = make_user("cs_tick_agent", roles.CUSTOMER_SERVICE)
        self.owner = make_user("owner_tick_user", roles.OWNER)

    def _create_booked_order(
        self,
        *,
        qty="2",
        expired=False,
        phone=FAKE_TTL_PHONE,
        name=FAKE_TTL_NAME,
        address=FAKE_TTL_ADDRESS,
        item_code="CA-TICK-CONF",
    ):
        order = order_services.create_order(
            customer_phone=phone,
            customer_name=name,
            delivery_address=address,
            phone=phone,
            lines=[{"item_code": item_code, "qty": Decimal(qty)}],
        )
        if expired:
            order.booked_expires_at = timezone.now() - timedelta(minutes=15)
            order.save(update_fields=["booked_expires_at"])
        return order

    def _create_paid_order_with_confirmation(
        self,
        *,
        qty="2",
        phone=FAKE_ESCALATE_PHONE,
        name=FAKE_ESCALATE_NAME,
        address=FAKE_ESCALATE_ADDRESS,
        item_code="CA-TICK-CONF",
    ):
        order = self._create_booked_order(
            qty=qty,
            expired=False,
            phone=phone,
            name=name,
            address=address,
            item_code=item_code,
        )
        payment_services.confirm_payment(
            order=order,
            bank_txn_id=f"TXN-TICK-{uuid.uuid4().hex[:10]}",
            amount=order.total_amount,
            received_at=timezone.now(),
        )
        order.refresh_from_db()
        note = DeliveryNote.objects.get(sales_invoice__sales_order=order)
        task = ConfirmationTask.objects.get(note=note)
        return order, note, task

    def _post_tick(self, token=VALID_TOKEN, **extra):
        headers = dict(extra)
        if token is not None:
            headers["HTTP_X_INTERNAL_TOKEN"] = token
        return self.client.post(PERIODIC_TICK_URL, format="json", **headers)

    def test_ac1_escalates_overdue_pending_confirmation_tasks_and_skips_recent_ones(self):
        """CV-1 AC1 (CS-07): Phiếu PENDING quá cửa sổ không nghe máy -> ESCALATED, trả escalated dạng int."""
        now = timezone.now()
        _overdue_order, overdue_note, overdue_task = self._create_paid_order_with_confirmation(
            phone=FAKE_ESCALATE_PHONE,
            name=FAKE_ESCALATE_NAME,
            address=FAKE_ESCALATE_ADDRESS,
        )
        confirmation_services.record_call(
            overdue_task.pk,
            self.agent,
            result="UNREACHABLE",
            now=now - timedelta(minutes=35),
        )

        _recent_order, _recent_note, recent_task = self._create_paid_order_with_confirmation(
            phone=FAKE_RECENT_PHONE,
            name=FAKE_RECENT_NAME,
            address=FAKE_RECENT_ADDRESS,
        )
        confirmation_services.record_call(
            recent_task.pk,
            self.agent,
            result="UNREACHABLE",
            now=now - timedelta(minutes=10),
        )

        resp = self._post_tick()
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        self.assertEqual(
            data,
            {
                "ok": True,
                "cancelled": 0,
                "escalated": 1,
                "auto_cancelled": 0,
                "blocked": 0,
                "confirmation_ok": True,
            },
        )
        self.assertIs(type(data["escalated"]), int)

        overdue_task.refresh_from_db()
        recent_task.refresh_from_db()
        self.assertEqual(overdue_task.state, ConfirmationTask.State.ESCALATED)
        self.assertEqual(
            overdue_task.escalation_reason,
            ConfirmationTask.EscalationReason.UNREACHABLE,
        )
        self.assertIsNotNone(overdue_task.escalated_at)
        self.assertTrue(
            AuditLog.objects.filter(
                action="delivery_escalated",
                object_id=str(overdue_note.pk),
            ).exists()
        )
        self.assertEqual(recent_task.state, ConfirmationTask.State.PENDING)

    @override_settings(CONFIRMATION_AUTO_CANCEL_ENABLED=False)
    def test_ac2_auto_cancel_disabled_keeps_overdue_escalated_orders_intact(self):
        """CV-1 AC2 (CS-08): CONFIRMATION_AUTO_CANCEL_ENABLED=False -> không huỷ đơn ESCALATED quá hạn."""
        order, note, task = self._create_paid_order_with_confirmation(
            phone=FAKE_CANCEL_PHONE,
            name=FAKE_CANCEL_NAME,
            address=FAKE_CANCEL_ADDRESS,
        )
        task.state = ConfirmationTask.State.ESCALATED
        task.escalation_reason = ConfirmationTask.EscalationReason.UNREACHABLE
        task.escalated_at = timezone.now() - timedelta(minutes=45)
        task.save(update_fields=["state", "escalation_reason", "escalated_at", "updated_at"])

        resp = self._post_tick()
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["auto_cancelled"], 0)
        self.assertEqual(data["blocked"], 0)
        self.assertIs(data["confirmation_ok"], True)

        order.refresh_from_db()
        note.refresh_from_db()
        task.refresh_from_db()
        self.assertEqual(order.status, SalesOrder.Status.PROCESSING)
        self.assertEqual(note.status, DeliveryNote.Status.CONFIRMING)
        self.assertEqual(task.state, ConfirmationTask.State.ESCALATED)
        self.assertEqual(Refund.objects.count(), 0)

    @override_settings(CONFIRMATION_AUTO_CANCEL_ENABLED=True)
    def test_ac3_auto_cancel_enabled_cancels_overdue_escalated_orders(self):
        """CV-1 AC3 (CS-08, BR-HT-10): Cờ bật -> tự huỷ đơn ESCALATED quá hạn quyết, trả auto_cancelled & blocked dạng int."""
        overdue_order, overdue_note, overdue_task = self._create_paid_order_with_confirmation(
            phone=FAKE_CANCEL_PHONE,
            name=FAKE_CANCEL_NAME,
            address=FAKE_CANCEL_ADDRESS,
        )
        overdue_task.state = ConfirmationTask.State.ESCALATED
        overdue_task.escalation_reason = ConfirmationTask.EscalationReason.UNREACHABLE
        overdue_task.escalated_at = timezone.now() - timedelta(minutes=45)
        overdue_task.save(update_fields=["state", "escalation_reason", "escalated_at", "updated_at"])

        recent_order, _recent_note, recent_task = self._create_paid_order_with_confirmation(
            phone=FAKE_RECENT_PHONE,
            name=FAKE_RECENT_NAME,
            address=FAKE_RECENT_ADDRESS,
        )
        recent_task.state = ConfirmationTask.State.ESCALATED
        recent_task.escalation_reason = ConfirmationTask.EscalationReason.UNREACHABLE
        recent_task.escalated_at = timezone.now() - timedelta(minutes=10)
        recent_task.save(update_fields=["state", "escalation_reason", "escalated_at", "updated_at"])

        qty_before = Batch.objects.get(pk=self.batch.pk).qty_available

        resp = self._post_tick()
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["auto_cancelled"], 1)
        self.assertEqual(data["blocked"], 0)
        self.assertIs(type(data["auto_cancelled"]), int)
        self.assertIs(type(data["blocked"]), int)
        self.assertIs(data["confirmation_ok"], True)

        overdue_order.refresh_from_db()
        overdue_note.refresh_from_db()
        overdue_task.refresh_from_db()
        recent_order.refresh_from_db()
        self.assertEqual(overdue_order.status, SalesOrder.Status.CANCELLED)
        self.assertEqual(overdue_note.status, DeliveryNote.Status.CANCELLED)
        self.assertEqual(overdue_task.state, ConfirmationTask.State.REFUND_CALL)
        self.assertIsNotNone(overdue_task.refund)
        self.assertEqual(overdue_task.refund.status, Refund.Status.PENDING)
        self.assertEqual(
            Batch.objects.get(pk=self.batch.pk).qty_available,
            qty_before + Decimal("2"),
        )
        self.assertEqual(recent_order.status, SalesOrder.Status.PROCESSING)

    @override_settings(CONFIRMATION_AUTO_CANCEL_ENABLED=True)
    def test_ac3_auto_cancel_enabled_reports_blocked_integer_when_batch_closed(self):
        """CV-1 AC3 (BR-LO-05): Cờ bật nhưng lô đã CLOSED -> chặn tự huỷ, trả blocked=1 dạng int."""
        order, _note, task = self._create_paid_order_with_confirmation(
            phone=FAKE_BLOCKED_PHONE,
            name=FAKE_BLOCKED_NAME,
            address=FAKE_BLOCKED_ADDRESS,
        )
        task.state = ConfirmationTask.State.ESCALATED
        task.escalation_reason = ConfirmationTask.EscalationReason.UNREACHABLE
        task.escalated_at = timezone.now() - timedelta(minutes=45)
        task.save(update_fields=["state", "escalation_reason", "escalated_at", "updated_at"])

        self.batch.status = Batch.Status.CLOSED
        self.batch.save(update_fields=["status"])

        resp = self._post_tick()
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["auto_cancelled"], 0)
        self.assertEqual(data["blocked"], 1)
        self.assertIs(type(data["blocked"]), int)
        self.assertIs(data["confirmation_ok"], True)

        order.refresh_from_db()
        task.refresh_from_db()
        self.assertEqual(order.status, SalesOrder.Status.PROCESSING)
        self.assertEqual(task.auto_cancel_blocked_code, "BR-LO-05")

    @override_settings(CONFIRMATION_AUTO_CANCEL_ENABLED=True)
    def test_ac1_ac3_newly_escalated_task_waits_for_manager_window_before_auto_cancel(self):
        """CV-1 AC1/AC3: Phiếu PENDING vừa chuyển ESCALATED trong lượt tick này chưa bị tự huỷ ngay cùng lượt."""
        order, _note, task = self._create_paid_order_with_confirmation(
            phone=FAKE_ESCALATE_PHONE,
            name=FAKE_ESCALATE_NAME,
            address=FAKE_ESCALATE_ADDRESS,
        )
        confirmation_services.record_call(
            task.pk,
            self.agent,
            result="UNREACHABLE",
            now=timezone.now() - timedelta(minutes=90),
        )

        resp = self._post_tick()
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["escalated"], 1)
        self.assertEqual(data["auto_cancelled"], 0)

        order.refresh_from_db()
        task.refresh_from_db()
        self.assertEqual(order.status, SalesOrder.Status.PROCESSING)
        self.assertEqual(task.state, ConfirmationTask.State.ESCALATED)

    @override_settings(CONFIRMATION_AUTO_CANCEL_ENABLED=True)
    def test_ac4_consecutive_tick_is_idempotent(self):
        """CV-1 AC4: Gọi tick lần 2 ngay sau lần 1 không chuyển hay huỷ thêm gì."""
        now = timezone.now()
        self._create_booked_order(expired=True)

        _esc_order, _esc_note, esc_task = self._create_paid_order_with_confirmation(
            phone=FAKE_ESCALATE_PHONE,
            name=FAKE_ESCALATE_NAME,
            address=FAKE_ESCALATE_ADDRESS,
        )
        confirmation_services.record_call(
            esc_task.pk,
            self.agent,
            result="UNREACHABLE",
            now=now - timedelta(minutes=40),
        )

        _cancel_order, _cancel_note, cancel_task = self._create_paid_order_with_confirmation(
            phone=FAKE_CANCEL_PHONE,
            name=FAKE_CANCEL_NAME,
            address=FAKE_CANCEL_ADDRESS,
        )
        cancel_task.state = ConfirmationTask.State.ESCALATED
        cancel_task.escalation_reason = ConfirmationTask.EscalationReason.UNREACHABLE
        cancel_task.escalated_at = now - timedelta(minutes=45)
        cancel_task.save(update_fields=["state", "escalation_reason", "escalated_at", "updated_at"])

        first = self._post_tick()
        self.assertEqual(first.status_code, 200)
        self.assertEqual(
            first.json(),
            {
                "ok": True,
                "cancelled": 1,
                "escalated": 1,
                "auto_cancelled": 1,
                "blocked": 0,
                "confirmation_ok": True,
            },
        )
        refund_count_after_first = Refund.objects.count()
        audit_count_after_first = AuditLog.objects.count()

        second = self._post_tick()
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
        self.assertEqual(Refund.objects.count(), refund_count_after_first)
        self.assertEqual(AuditLog.objects.count(), audit_count_after_first)

    def test_ac5_escalate_failure_still_cleans_ttl_and_logs_only_exception_class_name(self):
        """CV-1 AC5/AC6: Bước escalate ném lỗi -> đơn quá TTL vẫn huỷ, trả 200 confirmation_ok=False, log chỉ tên lớp lỗi."""
        expired_order = self._create_booked_order(qty="3", expired=True)
        sensitive_exc = RuntimeError(
            f"Boom {expired_order.code} {FAKE_TTL_NAME} {FAKE_TTL_PHONE} {FAKE_TTL_ADDRESS}"
        )

        handler = _LogCaptureHandler()
        root_logger = logging.getLogger()
        root_logger.addHandler(handler)
        try:
            with mock.patch(
                "apps.delivery.confirmation.services.escalate_expired_windows",
                side_effect=sensitive_exc,
            ):
                resp = self._post_tick()
        finally:
            root_logger.removeHandler(handler)

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(
            resp.json(),
            {
                "ok": True,
                "cancelled": 1,
                "escalated": 0,
                "auto_cancelled": 0,
                "blocked": 0,
                "confirmation_ok": False,
            },
        )

        expired_order.refresh_from_db()
        self.assertEqual(expired_order.status, SalesOrder.Status.AUTO_CANCELLED)
        self.assertEqual(Batch.objects.get(pk=self.batch.pk).qty_reserved, Decimal("0"))

        logged_text = "\n".join(handler.messages)
        self.assertIn("RuntimeError", logged_text)
        for forbidden in (
            "Boom",
            "Traceback",
            expired_order.code,
            FAKE_TTL_NAME,
            FAKE_TTL_PHONE,
            FAKE_TTL_ADDRESS,
        ):
            self.assertNotIn(forbidden, logged_text)
            self.assertNotIn(forbidden, resp.content.decode("utf-8"))

    def test_ac5_auto_cancel_failure_keeps_ttl_and_escalation_and_logs_only_exception_class(self):
        """CV-1 AC5: Bước auto_cancel_overdue ném lỗi sau khi escalate xong -> giữ kết quả TTL + escalate, confirmation_ok=False."""
        expired_order = self._create_booked_order(qty="2", expired=True)
        _esc_order, _esc_note, esc_task = self._create_paid_order_with_confirmation(
            phone=FAKE_ESCALATE_PHONE,
            name=FAKE_ESCALATE_NAME,
            address=FAKE_ESCALATE_ADDRESS,
        )
        confirmation_services.record_call(
            esc_task.pk,
            self.agent,
            result="UNREACHABLE",
            now=timezone.now() - timedelta(minutes=40),
        )

        with self.assertLogs("cangca.sales.ttl", level="ERROR") as captured:
            with mock.patch(
                "apps.delivery.confirmation.services.auto_cancel_overdue",
                side_effect=ValueError(f"Secret {FAKE_ESCALATE_PHONE} {FAKE_ESCALATE_NAME}"),
            ):
                resp = self._post_tick()

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(
            resp.json(),
            {
                "ok": True,
                "cancelled": 1,
                "escalated": 1,
                "auto_cancelled": 0,
                "blocked": 0,
                "confirmation_ok": False,
            },
        )
        expired_order.refresh_from_db()
        esc_task.refresh_from_db()
        self.assertEqual(expired_order.status, SalesOrder.Status.AUTO_CANCELLED)
        self.assertEqual(esc_task.state, ConfirmationTask.State.ESCALATED)

        joined_logs = "\n".join(captured.output)
        self.assertIn("ValueError", joined_logs)
        self.assertNotIn("Secret", joined_logs)
        self.assertNotIn(FAKE_ESCALATE_PHONE, joined_logs)
        self.assertNotIn(FAKE_ESCALATE_NAME, joined_logs)

    def test_ac5_ttl_failure_is_not_swallowed(self):
        """CV-1 spec mục 2: Bước TTL lỗi thì giữ hành vi cũ (không bọc thêm try/except)."""
        with mock.patch(
            "apps.sales.orders.services.cancel_unpaid_expired",
            side_effect=RuntimeError("TTL db down"),
        ):
            with self.assertRaises(RuntimeError):
                self._post_tick()

    @override_settings(CONFIRMATION_AUTO_CANCEL_ENABLED=True)
    def test_ac6_response_and_logs_contain_only_counts_and_flags_without_pii_or_cost(self):
        """CV-1 AC6 (bất biến 1 & 9): Mọi nhánh cùng chạy -> thân và log chỉ có số đếm & cờ, không mã đơn/PII/giá vốn."""
        now = timezone.now()
        ttl_order = self._create_booked_order(
            qty="2",
            expired=True,
            phone=FAKE_TTL_PHONE,
            name=FAKE_TTL_NAME,
            address=FAKE_TTL_ADDRESS,
        )

        esc_order, esc_note, esc_task = self._create_paid_order_with_confirmation(
            phone=FAKE_ESCALATE_PHONE,
            name=FAKE_ESCALATE_NAME,
            address=FAKE_ESCALATE_ADDRESS,
        )
        confirmation_services.record_call(
            esc_task.pk,
            self.agent,
            result="UNREACHABLE",
            now=now - timedelta(minutes=40),
        )

        cancel_order, cancel_note, cancel_task = self._create_paid_order_with_confirmation(
            phone=FAKE_CANCEL_PHONE,
            name=FAKE_CANCEL_NAME,
            address=FAKE_CANCEL_ADDRESS,
        )
        cancel_task.state = ConfirmationTask.State.ESCALATED
        cancel_task.escalation_reason = ConfirmationTask.EscalationReason.UNREACHABLE
        cancel_task.escalated_at = now - timedelta(minutes=45)
        cancel_task.save(update_fields=["state", "escalation_reason", "escalated_at", "updated_at"])

        closed_item = Item.objects.create(
            code="CA-CLOSED-CONF",
            name="Cá bớp lô đóng",
            item_group=self.item_group,
        )
        ItemPrice.objects.create(
            price_list=self.price_list,
            item=closed_item,
            rate=Decimal("200000"),
            valid_from=timezone.localdate() - timedelta(days=1),
        )
        closed_batch = batch_services.create_batch(
            item=closed_item,
            supplier=self.supplier,
            warehouse=self.warehouse,
            received_date=timezone.localdate(),
            qty=Decimal("20"),
            purchase_rate=Decimal("76543"),
        )
        batch_services.publish_batch(batch=closed_batch, actor=None)
        blocked_order, blocked_note, blocked_task = self._create_paid_order_with_confirmation(
            phone=FAKE_BLOCKED_PHONE,
            name=FAKE_BLOCKED_NAME,
            address=FAKE_BLOCKED_ADDRESS,
            item_code="CA-CLOSED-CONF",
        )
        blocked_task.state = ConfirmationTask.State.ESCALATED
        blocked_task.escalation_reason = ConfirmationTask.EscalationReason.UNREACHABLE
        blocked_task.escalated_at = now - timedelta(minutes=45)
        blocked_task.save(update_fields=["state", "escalation_reason", "escalated_at", "updated_at"])
        closed_batch.status = Batch.Status.CLOSED
        closed_batch.save(update_fields=["status"])

        handler = _LogCaptureHandler()
        root_logger = logging.getLogger()
        root_logger.addHandler(handler)
        try:
            resp = self._post_tick()
        finally:
            root_logger.removeHandler(handler)

        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertEqual(set(payload.keys()), EXPECTED_KEYS)
        self.assertIs(payload["ok"], True)
        self.assertIs(payload["confirmation_ok"], True)
        for count_key, expected_val in (
            ("cancelled", 1),
            ("escalated", 1),
            ("auto_cancelled", 1),
            ("blocked", 1),
        ):
            self.assertIs(type(payload[count_key]), int)
            self.assertEqual(payload[count_key], expected_val)

        raw_body = resp.content.decode("utf-8")
        logged_text = "\n".join(handler.messages)
        forbidden_tokens = (
            ttl_order.code,
            esc_order.code,
            cancel_order.code,
            blocked_order.code,
            esc_note.code,
            cancel_note.code,
            blocked_note.code,
            FAKE_TTL_PHONE,
            FAKE_TTL_NAME,
            FAKE_TTL_ADDRESS,
            FAKE_ESCALATE_PHONE,
            FAKE_ESCALATE_NAME,
            FAKE_ESCALATE_ADDRESS,
            FAKE_CANCEL_PHONE,
            FAKE_CANCEL_NAME,
            FAKE_CANCEL_ADDRESS,
            FAKE_BLOCKED_PHONE,
            FAKE_BLOCKED_NAME,
            FAKE_BLOCKED_ADDRESS,
            "91234",
            "76543",
            "purchase_rate",
            "landed_unit_cost",
        )
        for token in forbidden_tokens:
            self.assertNotIn(token, raw_body)
            self.assertNotIn(token, logged_text)

    @override_settings(CONFIRMATION_AUTO_CANCEL_ENABLED=True)
    def test_ac7_missing_or_wrong_token_rejected_without_running_any_step(self):
        """CV-1 AC7: Thiếu hoặc sai X-Internal-Token -> 401 như cũ, không bước TTL hay gọi xác nhận nào chạy."""
        now = timezone.now()
        ttl_order = self._create_booked_order(expired=True)

        _esc_order, _esc_note, esc_task = self._create_paid_order_with_confirmation(
            phone=FAKE_ESCALATE_PHONE,
            name=FAKE_ESCALATE_NAME,
            address=FAKE_ESCALATE_ADDRESS,
        )
        confirmation_services.record_call(
            esc_task.pk,
            self.agent,
            result="UNREACHABLE",
            now=now - timedelta(minutes=40),
        )

        cancel_order, _cancel_note, cancel_task = self._create_paid_order_with_confirmation(
            phone=FAKE_CANCEL_PHONE,
            name=FAKE_CANCEL_NAME,
            address=FAKE_CANCEL_ADDRESS,
        )
        cancel_task.state = ConfirmationTask.State.ESCALATED
        cancel_task.escalation_reason = ConfirmationTask.EscalationReason.UNREACHABLE
        cancel_task.escalated_at = now - timedelta(minutes=45)
        cancel_task.save(update_fields=["state", "escalation_reason", "escalated_at", "updated_at"])

        owner_token, _ = Token.objects.get_or_create(user=self.owner)

        for bad_token, extra_headers in (
            (None, {}),
            ("", {}),
            ("wrong-token", {}),
            (None, {"HTTP_AUTHORIZATION": f"Token {owner_token.key}"}),
        ):
            with self.subTest(token=bad_token, extra=bool(extra_headers)):
                resp = self._post_tick(token=bad_token, **extra_headers)
                self.assertEqual(resp.status_code, 401)
                self.assertEqual(resp.json(), {"detail": "Sai service token."})

        ttl_order.refresh_from_db()
        esc_task.refresh_from_db()
        cancel_order.refresh_from_db()
        cancel_task.refresh_from_db()
        self.assertEqual(ttl_order.status, SalesOrder.Status.BOOKED)
        self.assertEqual(esc_task.state, ConfirmationTask.State.PENDING)
        self.assertEqual(cancel_order.status, SalesOrder.Status.PROCESSING)
        self.assertEqual(cancel_task.state, ConfirmationTask.State.ESCALATED)
        self.assertEqual(Refund.objects.count(), 0)
