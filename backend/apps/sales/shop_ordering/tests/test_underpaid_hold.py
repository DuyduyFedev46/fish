"""
OS-2 (BR-BH-03 sửa 27/12/2026) — Đơn chuyển thiếu không tự huỷ khi hết giờ giữ hàng, chờ Lộc xử lý.

Kiểm thử đầy đủ theo 02c Lô 1 (mục 8–14) và quyết định điều phối:
- cancel_unpaid_expired: giữ đơn BOOKED có khoản UNDERPAID còn tính (idempotent, không ngập AuditLog);
  huỷ đơn không tiền; huỷ đơn mà khoản tiền duy nhất đã có phiếu hoàn tiền PENDING; không đụng đơn đã AUTO_CANCELLED.
- Đua job <-> tiền về trên PostgreSQL (TransactionTestCase + skipUnless postgresql): job chờ khoá đơn rồi bỏ qua.
- Khách bù đủ -> resolve_payment CONFIRM_ORDER -> hoá đơn, trừ kho, PROCESSING.
- cancel_underpaid_order & POST /api/sales/orders/{id}/cancel-underpaid/: Chủ/Quản lý huỷ, nhả giữ chỗ + lượt mã,
  lập phiếu hoàn tiền PENDING, chống bấm đúp theo request_id, chặn 409 khi có duplicate_warning (rollback trọn),
  400 khi đơn không tiền, 403 cho 3 vai nhân viên, tiền về sau khi huỷ -> ORPHAN.
- Cần chú ý (/api/dashboard/attention/): underpaid_held đủ count, alert_hours, items (tối đa 10, cũ nhất trước, urgent),
  không lộ PII hay giá vốn; lọc theo quyền confirm_payment_manual.
- Hàng chờ thanh toán, danh sách/chi tiết đơn ERP, dashboard summary (booked_soon loại đơn có tiền, recent_orders có held_for_payment).
- check_ttl_job_health: bỏ qua đơn thiếu tiền đang giữ, báo lỗi khi có đơn không tiền treo.
- Tra đơn Shop (/api/shop/orders/lookup/): state = "payment_short", status_label, paid_total, missing, không lộ người nhận.
Toàn bộ dữ liệu trong test là giả (bất biến 9).
"""
import datetime
import json
import threading
import uuid
from decimal import Decimal
from unittest import skipUnless

from django.core.management import call_command
from django.db import connection, transaction
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts import roles
from apps.accounts.models import AuditLog
from apps.catalog.models import Item, ItemGroup, ItemPrice, PriceList
from apps.catalog.vouchers.tests.base import make_voucher
from apps.common.tests.fixtures import client_for, make_user
from apps.common.tests.postgres_race import PostgresRaceFixtureMixin
from apps.inventory.batches import services as batch_services
from apps.inventory.models import Batch, StockLedgerEntry, Warehouse
from apps.purchasing.models import Supplier
from apps.sales.models import (
    PaymentTransaction,
    Refund,
    SalesCreditNote,
    SalesInvoice,
    SalesOrder,
    VoucherRedemption,
)
from apps.sales.orders import services as order_services
from apps.sales.orders.tests.test_s10_api import SENSITIVE_KEYS, find_keys
from apps.sales.payments import services as payment_services

FAKE_PHONE = "0900000222"
FAKE_NAME = "Khách Giả Chuyển Thiếu"
FAKE_ADDRESS = "22 Đường Giả, Phường Mẫu"


class UnderpaidHoldBase(TestCase):
    def setUp(self):
        group = ItemGroup.objects.create(name="Hải sản")
        self.supplier = Supplier.objects.create(name="Đầu mối Giả")
        self.warehouse = Warehouse.objects.create(name="Kho Giả")
        self.price_list = PriceList.objects.create(name="Bán lẻ", is_default=True)
        today = timezone.localdate()
        self.item = Item.objects.create(code="MUC-LA-01", name="Mực lá đại dương", item_group=group)
        ItemPrice.objects.create(
            price_list=self.price_list,
            item=self.item,
            rate=Decimal("225000"),
            valid_from=today - datetime.timedelta(days=1),
        )
        self.batch = batch_services.create_batch(
            item=self.item,
            supplier=self.supplier,
            warehouse=self.warehouse,
            received_date=today,
            qty=Decimal("100"),
            purchase_rate=Decimal("140000"),
        )
        batch_services.publish_batch(batch=self.batch, actor=None)
        self.batch.refresh_from_db()

        self.owner = make_user("owner_os2", roles.OWNER)
        self.manager = make_user("manager_os2", roles.MANAGER)
        self.warehouse_staff = make_user("warehouse_os2", roles.WAREHOUSE_STAFF)
        self.delivery_staff = make_user("courier_os2", roles.DELIVERY_STAFF)
        self.customer_service = make_user("cs_os2", roles.CUSTOMER_SERVICE)
        self.voucher = make_voucher(owner=self.owner)

    def make_order(self, *, qty="2", phone=FAKE_PHONE, voucher_code=None, expired_minutes_ago=None):
        order = order_services.create_order(
            customer_phone=phone,
            customer_name=FAKE_NAME,
            delivery_address=FAKE_ADDRESS,
            phone=phone,
            lines=[{"item_code": self.item.code, "qty": Decimal(str(qty))}],
            voucher_code=voucher_code,
        )
        if expired_minutes_ago is not None:
            SalesOrder.objects.filter(pk=order.pk).update(
                booked_expires_at=timezone.now() - datetime.timedelta(minutes=expired_minutes_ago)
            )
            order.refresh_from_db()
        return order

    def pay_partial(self, order, txn_id, amount):
        return payment_services.confirm_payment(
            order=order,
            bank_txn_id=txn_id,
            amount=Decimal(str(amount)),
            received_at=timezone.now(),
        )


class CancelUnpaidExpiredUnderpaidHoldTests(UnderpaidHoldBase):
    def test_os2_ac1_ac2_underpaid_expired_order_is_kept_while_unpaid_is_auto_cancelled(self):
        held = self.make_order(qty="2", voucher_code="CAVE10", expired_minutes_ago=40)
        unpaid = self.make_order(qty="1", phone="0900000223", expired_minutes_ago=40)
        self.pay_partial(held, "FTOS2HOLD1", "200000")

        cancelled_first = order_services.cancel_unpaid_expired()
        self.assertEqual(cancelled_first, 1)

        held.refresh_from_db()
        unpaid.refresh_from_db()
        self.batch.refresh_from_db()
        self.assertEqual(held.status, SalesOrder.Status.BOOKED)
        self.assertEqual(unpaid.status, SalesOrder.Status.AUTO_CANCELLED)
        self.assertEqual(self.batch.qty_reserved, Decimal("2"))
        self.assertEqual(
            VoucherRedemption.objects.get(order=held).state,
            VoucherRedemption.State.HELD,
        )
        self.assertFalse(
            AuditLog.objects.filter(action="cancel_unpaid_expired", object_id=str(held.pk)).exists()
        )

        # Chạy lần 2 idempotent: không huỷ đơn đang giữ, không sinh AuditLog mới
        audit_before = AuditLog.objects.count()
        cancelled_second = order_services.cancel_unpaid_expired()
        self.assertEqual(cancelled_second, 0)
        held.refresh_from_db()
        self.assertEqual(held.status, SalesOrder.Status.BOOKED)
        self.assertEqual(AuditLog.objects.count(), audit_before)

    def test_os2_order_whose_only_payment_has_pending_refund_is_auto_cancelled(self):
        order = self.make_order(qty="2", expired_minutes_ago=40)
        payment = self.pay_partial(order, "FTOS2REF1", "150000")
        Refund.objects.create(
            payment_transaction=payment,
            amount=Decimal("150000"),
            created_by=self.owner,
            status=Refund.Status.PENDING,
        )

        self.assertFalse(payment_services.has_received_payment(order))
        cancelled = order_services.cancel_unpaid_expired()
        self.assertEqual(cancelled, 1)
        order.refresh_from_db()
        self.batch.refresh_from_db()
        self.assertEqual(order.status, SalesOrder.Status.AUTO_CANCELLED)
        self.assertEqual(self.batch.qty_reserved, Decimal("0"))

    def test_os2_ac7_previously_auto_cancelled_order_is_never_restored(self):
        old_order = self.make_order(qty="2", expired_minutes_ago=60)
        self.assertEqual(order_services.cancel_unpaid_expired(), 1)
        old_order.refresh_from_db()
        self.assertEqual(old_order.status, SalesOrder.Status.AUTO_CANCELLED)

        # Tiền về muộn thành ORPHAN trên đơn đã tự huỷ -> job chạy tiếp không khôi phục
        orphan = self.pay_partial(old_order, "FTOS2LATE1", "200000")
        self.assertEqual(orphan.match_status, PaymentTransaction.MatchStatus.ORPHAN)
        self.assertEqual(order_services.cancel_unpaid_expired(), 0)
        old_order.refresh_from_db()
        self.assertEqual(old_order.status, SalesOrder.Status.AUTO_CANCELLED)


class TopUpAndCancelUnderpaidOrderTests(UnderpaidHoldBase):
    def cancel_url(self, order):
        return f"/api/sales/orders/{order.pk}/cancel-underpaid/"

    def test_os2_ac4_top_up_then_confirm_order_issues_invoice_and_moves_to_processing(self):
        order = self.make_order(qty="2", expired_minutes_ago=45)  # tổng 450.000
        first_pay = self.pay_partial(order, "FTTOPUP1", "300000")
        self.assertEqual(order_services.cancel_unpaid_expired(), 0)

        second_pay = self.pay_partial(order, "FTTOPUP2", "150000")
        self.assertEqual(second_pay.match_status, PaymentTransaction.MatchStatus.UNDERPAID)

        resp = client_for(self.owner).post(
            f"/api/sales/payments/{first_pay.pk}/resolve",
            {"action": "CONFIRM_ORDER", "note": "Khách đã chuyển bù đủ"},
            format="json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        order.refresh_from_db()
        self.batch.refresh_from_db()
        self.assertEqual(order.status, SalesOrder.Status.PROCESSING)
        self.assertTrue(SalesInvoice.objects.filter(sales_order=order).exists())
        self.assertEqual(self.batch.qty_reserved, Decimal("0"))
        self.assertEqual(self.batch.qty_available, Decimal("98"))

    def test_os2_ac5_cancel_underpaid_releases_stock_creates_pending_refunds_and_is_idempotent(self):
        order = self.make_order(qty="2", voucher_code="CAVE10", expired_minutes_ago=45)
        p1 = self.pay_partial(order, "FTCU01", "150000")
        p2 = self.pay_partial(order, "FTCU02", "100000")

        # Next steps trước khi huỷ: không còn auto_cancel, có cancel_underpaid cho Chủ và Quản lý
        for privileged in (self.owner, self.manager):
            detail = client_for(privileged).get(f"/api/sales/orders/{order.pk}/").json()
            self.assertIn("cancel_underpaid", detail["available_actions"])
        guidance = client_for(self.manager).get(f"/api/guidance/order/{order.pk}/").json()
        step_keys = {s["key"] for s in guidance["next_steps"]}
        self.assertNotIn("auto_cancel", step_keys)
        self.assertIn("cancel_underpaid", step_keys)

        req_id = str(uuid.uuid4())
        resp = client_for(self.manager).post(
            self.cancel_url(order),
            {
                "reason_code": "CUSTOMER_NO_TOP_UP",
                "cancel_note": "Khách báo không chuyển thêm",
                "request_id": req_id,
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        body = resp.json()
        self.assertEqual(body["order"], {"id": order.pk, "code": order.code, "status": "CANCELLED"})
        self.assertEqual(len(body["refunds"]), 2)
        self.assertEqual({r["amount"] for r in body["refunds"]}, {"150000", "100000"})
        self.assertTrue(all(r["status"] == "PENDING" for r in body["refunds"]))

        order.refresh_from_db()
        self.batch.refresh_from_db()
        self.assertEqual(order.status, SalesOrder.Status.CANCELLED)
        self.assertEqual(order.cancel_note, "Khách báo không chuyển thêm")
        self.assertEqual(self.batch.qty_reserved, Decimal("0"))
        self.assertEqual(self.batch.qty_available, Decimal("100"))
        self.assertEqual(VoucherRedemption.objects.get(order=order).state, VoucherRedemption.State.RELEASED)
        self.assertEqual(SalesCreditNote.objects.count(), 0)
        self.assertFalse(
            StockLedgerEntry.objects.filter(
                batch=self.batch, movement_type=StockLedgerEntry.MovementType.CANCEL_RESTORE
            ).exists()
        )
        self.assertEqual(Refund.objects.filter(payment_transaction__in=[p1, p2], status="PENDING").count(), 2)

        audit = AuditLog.objects.filter(action="cancel_underpaid_order", object_id=str(order.pk)).get()
        self.assertEqual(audit.actor, self.manager)
        self.assertEqual(audit.changes["status"], {"from": "BOOKED", "to": "CANCELLED"})
        self.assertEqual(audit.changes["reason_code"], "CUSTOMER_NO_TOP_UP")
        self.assertEqual(len(audit.changes["refund_ids"]), 2)
        self.assertNotIn("Khách báo không chuyển thêm", audit.note)
        self.assertIn("Khách không chuyển bù", audit.note)

        # Bấm đúp cùng request_id -> trả lại đúng kết quả cũ, không tạo thêm phiếu hoàn tiền hay AuditLog
        replay = client_for(self.manager).post(
            self.cancel_url(order),
            {
                "reason_code": "CUSTOMER_NO_TOP_UP",
                "cancel_note": "Khách báo không chuyển thêm",
                "request_id": req_id,
            },
            format="json",
        )
        self.assertEqual(replay.status_code, 200, replay.content)
        self.assertEqual(replay.json(), body)
        self.assertEqual(Refund.objects.count(), 2)
        self.assertEqual(AuditLog.objects.filter(action="cancel_underpaid_order").count(), 1)

        # Tiền về muộn sau khi huỷ -> ORPHAN trong hàng chờ
        late_pay = self.pay_partial(order, "FTCU03LATE", "200000")
        self.assertEqual(late_pay.match_status, PaymentTransaction.MatchStatus.ORPHAN)
        self.assertEqual(late_pay.resolution_status, PaymentTransaction.ResolutionStatus.OPEN)

    def test_os2_ac5_cancel_underpaid_works_before_ttl_expiry_and_respects_partial_prior_refund(self):
        order = self.make_order(qty="2", expired_minutes_ago=None)  # còn trong 30 phút
        pay = self.pay_partial(order, "FTEARLY1", "250000")
        # Đã có một phiếu hoàn FAILED trước đó -> không trừ; nếu có một khoản khác đã hoàn một phần thì chỉ hoàn phần còn lại
        Refund.objects.create(
            payment_transaction=pay,
            amount=Decimal("50000"),
            created_by=self.owner,
            status=Refund.Status.FAILED,
        )
        resp = client_for(self.owner).post(
            self.cancel_url(order),
            {"reason_code": "CUSTOMER_CHANGED_MIND", "cancel_note": ""},
            format="json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp.json()["refunds"][0]["amount"], "250000")

    def test_os2_ac5_duplicate_warning_returns_409_and_rolls_back_entire_cancellation(self):
        order = self.make_order(qty="2", voucher_code="CAVE10", expired_minutes_ago=45)
        pay = self.pay_partial(order, "FTDUPWARN1", "200000")
        PaymentTransaction.objects.filter(pk=pay.pk).update(
            duplicate_warning="Nghi trùng khoản ghi tay tiền về muộn, đối chiếu sao kê trước khi hoàn"
        )

        resp = client_for(self.owner).post(
            self.cancel_url(order),
            {"reason_code": "CUSTOMER_NO_TOP_UP", "cancel_note": ""},
            format="json",
        )
        self.assertEqual(resp.status_code, 409, resp.content)
        self.assertEqual(resp.json()["code"], "PAYMENT_DUPLICATE_WARNING")

        order.refresh_from_db()
        self.batch.refresh_from_db()
        self.assertEqual(order.status, SalesOrder.Status.BOOKED)
        self.assertEqual(self.batch.qty_reserved, Decimal("2"))
        self.assertEqual(VoucherRedemption.objects.get(order=order).state, VoucherRedemption.State.HELD)
        self.assertEqual(Refund.objects.count(), 0)
        self.assertEqual(AuditLog.objects.filter(action="cancel_underpaid_order").count(), 0)

    def test_os2_ac5_rejects_unpaid_order_400_bad_note_400_and_staff_roles_403(self):
        unpaid = self.make_order(qty="1")
        resp_unpaid = client_for(self.owner).post(
            self.cancel_url(unpaid),
            {"reason_code": "CUSTOMER_NO_TOP_UP"},
            format="json",
        )
        self.assertEqual(resp_unpaid.status_code, 400)
        self.assertEqual(resp_unpaid.json()["code"], "UNDERPAID_CANCEL_NOT_ALLOWED")

        held = self.make_order(qty="2", phone="0900000229", expired_minutes_ago=45)
        self.pay_partial(held, "FTPERM01", "100000")

        # Chưa đăng nhập -> 401
        self.assertEqual(
            client_for(None).post(self.cancel_url(held), {"reason_code": "OTHER"}, format="json").status_code,
            401,
        )

        # 3 vai nhân viên -> 403, đơn vẫn BOOKED, không sinh phiếu hoàn tiền
        for staff in (self.warehouse_staff, self.delivery_staff, self.customer_service):
            with self.subTest(staff=staff.username):
                resp = client_for(staff).post(
                    self.cancel_url(held),
                    {"reason_code": "CUSTOMER_NO_TOP_UP"},
                    format="json",
                )
                self.assertEqual(resp.status_code, 403)
                held.refresh_from_db()
                self.assertEqual(held.status, SalesOrder.Status.BOOKED)
                self.assertEqual(Refund.objects.count(), 0)

        # Lý do lạ hoặc ghi chú chứa SĐT -> 400
        bad_reason = client_for(self.owner).post(
            self.cancel_url(held),
            {"reason_code": "UNKNOWN_REASON"},
            format="json",
        )
        self.assertEqual(bad_reason.status_code, 400)

        bad_note = client_for(self.owner).post(
            self.cancel_url(held),
            {"reason_code": "OTHER", "cancel_note": "Gọi lại khách số 0901234567"},
            format="json",
        )
        self.assertEqual(bad_note.status_code, 400)
        self.assertEqual(bad_note.json()["code"], "BR-GH-19")


class AttentionDashboardHealthAndShopLookupTests(UnderpaidHoldBase):
    def test_os2_ac3_ac6_attention_api_underpaid_held_ordering_limit_urgency_and_no_pii_or_cost(self):
        # 12 đơn thiếu tiền quá giờ: 2 đơn quá > 24 giờ (urgent=True), 10 đơn quá < 24 giờ (urgent=False)
        orders = []
        for idx in range(12):
            mins = (25 * 60 + idx * 10) if idx < 2 else (60 + idx * 5)
            o = self.make_order(qty="2", phone=f"09000003{idx:02d}", expired_minutes_ago=mins)
            self.pay_partial(o, f"FTATTN{idx:02d}", "150000")
            orders.append(o)

        # Đơn thiếu tiền nhưng CHƯA quá giờ -> không vào underpaid_held
        not_expired = self.make_order(qty="2", phone="0900000399", expired_minutes_ago=None)
        self.pay_partial(not_expired, "FTATTN99", "100000")

        resp = client_for(self.owner).get("/api/dashboard/attention/")
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        self.assertIn("underpaid_held", data)
        block = data["underpaid_held"]
        self.assertEqual(block["count"], 12)
        self.assertEqual(block["alert_hours"], 24)
        self.assertEqual(len(block["items"]), 10)

        # Cũ nhất trước (booked_expires_at tăng dần)
        expired_ats = [item["hold_expired_at"] for item in block["items"]]
        self.assertEqual(expired_ats, sorted(expired_ats))

        expected_item_keys = {
            "order_id", "order_code", "total_amount", "paid_total", "missing", "hold_expired_at", "urgent",
        }
        for item in block["items"]:
            self.assertEqual(set(item.keys()), expected_item_keys)
            self.assertEqual(item["total_amount"], "450000")
            self.assertEqual(item["paid_total"], "150000")
            self.assertEqual(item["missing"], "300000")

        # 2 đơn cũ nhất quá > 24 giờ có urgent=True; các đơn còn lại urgent=False
        self.assertTrue(block["items"][0]["urgent"])
        self.assertTrue(block["items"][1]["urgent"])
        self.assertTrue(all(not item["urgent"] for item in block["items"][2:]))

        # Không có PII hay giá vốn
        raw = json.dumps(block, ensure_ascii=False)
        for forbidden_key in (
            "name", "phone", "delivery_address", "customer", "unit_cost", "landed_unit_cost", "purchase_rate", "cogs",
        ):
            self.assertNotIn(f'"{forbidden_key}"', raw)
        for secret in (FAKE_NAME, FAKE_ADDRESS, "0900000300", "140000"):
            self.assertNotIn(secret, raw)
        self.assertEqual(find_keys(block, SENSITIVE_KEYS), set())

        # Vai không có confirm_payment_manual không thấy khoá underpaid_held
        for other in (self.manager, self.warehouse_staff, self.customer_service):
            other_resp = client_for(other).get("/api/dashboard/attention/")
            self.assertEqual(other_resp.status_code, 200)
            self.assertNotIn("underpaid_held", other_resp.json())

        # Tài khoản chỉ có đúng quyền sales.confirm_payment_manual vẫn nhận 200 (không bị 403)
        payment_only_user = make_user("only_confirm_pay", perms=("sales.confirm_payment_manual",))
        only_resp = client_for(payment_only_user).get("/api/dashboard/attention/")
        self.assertEqual(only_resp.status_code, 200)
        self.assertEqual(set(only_resp.json().keys()), {"underpaid_held"})

    def test_os2_ac3_payment_queue_erp_orders_and_dashboard_summary_expose_held_for_payment(self):
        held = self.make_order(qty="2", expired_minutes_ago=45)
        pay = self.pay_partial(held, "FTQ01", "300000")
        unpaid_soon = self.make_order(qty="1", phone="0900000401", expired_minutes_ago=None)
        SalesOrder.objects.filter(pk=unpaid_soon.pk).update(
            booked_expires_at=timezone.now() + datetime.timedelta(minutes=5)
        )

        # 1) Hàng chờ thanh toán
        queue_row = client_for(self.owner).get(f"/api/sales/payments/{pay.pk}/").json()
        self.assertEqual(queue_row["order"]["missing"], "150000")
        self.assertTrue(queue_row["order"]["held_for_payment"])
        self.assertIsNotNone(queue_row["order"]["reserved_until"])

        # 2) Danh sách và chi tiết đơn ERP
        list_rows = {r["id"]: r for r in client_for(self.manager).get("/api/sales/orders/").json()["results"]}
        self.assertTrue(list_rows[held.pk]["held_for_payment"])
        self.assertFalse(list_rows[unpaid_soon.pk]["held_for_payment"])
        detail_body = client_for(self.manager).get(f"/api/sales/orders/{held.pk}/").json()
        self.assertTrue(detail_body["held_for_payment"])

        # 3) Dashboard summary: booked_soon loại đơn đã có tiền (chỉ đếm unpaid_soon = 1), recent_orders có held_for_payment
        dash = client_for(self.warehouse_staff).get("/api/dashboard/summary/").json()
        self.assertEqual(dash["kpis"]["booked_soon"], 1)
        recent_by_id = {r["id"]: r for r in dash["recent_orders"]}
        self.assertTrue(recent_by_id[held.pk]["held_for_payment"])
        self.assertFalse(recent_by_id[unpaid_soon.pk]["held_for_payment"])
        self.assertEqual(find_keys(dash, SENSITIVE_KEYS), set())

    def test_os2_check_ttl_job_health_ignores_underpaid_held_and_flags_unpaid_stale(self):
        held = self.make_order(qty="2", expired_minutes_ago=30)
        self.pay_partial(held, "FTHEALTH1", "100000")

        # Chỉ có đơn thiếu tiền quá hạn -> exit 0
        call_command("check_ttl_job_health", "--grace-minutes", "5")

        # Thêm đơn không tiền quá hạn -> exit 1
        self.make_order(qty="1", phone="0900000555", expired_minutes_ago=30)
        with self.assertRaises(SystemExit) as ctx:
            call_command("check_ttl_job_health", "--grace-minutes", "5")
        self.assertEqual(ctx.exception.code, 1)

    def test_os2_shop_lookup_returns_payment_short_with_paid_total_and_missing_without_pii(self):
        order = self.make_order(qty="2", phone=FAKE_PHONE, expired_minutes_ago=None)
        self.pay_partial(order, "FTLOOK1", "300000")

        # Chưa quá giờ -> awaiting_payment, chưa có paid_total/missing
        before_exp = APIClient().post(
            "/api/shop/orders/lookup/",
            {"order_code": order.code, "phone": FAKE_PHONE},
            format="json",
        )
        self.assertEqual(before_exp.status_code, 200)
        self.assertEqual(before_exp.json()["state"], "awaiting_payment")
        self.assertNotIn("paid_total", before_exp.json())
        self.assertNotIn("missing", before_exp.json())

        # Quá giờ -> payment_short, có paid_total và missing, không lộ người nhận
        SalesOrder.objects.filter(pk=order.pk).update(
            booked_expires_at=timezone.now() - datetime.timedelta(minutes=5)
        )
        after_exp = APIClient().post(
            "/api/shop/orders/lookup/",
            {"order_code": order.code, "phone": FAKE_PHONE},
            format="json",
        )
        self.assertEqual(after_exp.status_code, 200)
        body = after_exp.json()
        self.assertEqual(body["state"], "payment_short")
        self.assertEqual(body["status_label"], "Đã nhận một phần tiền")
        self.assertEqual(body["paid_total"], "300000")
        self.assertEqual(body["missing"], "150000")
        self.assertFalse(body["late_payment"])

        raw = after_exp.content.decode()
        for secret in (FAKE_PHONE, FAKE_NAME, FAKE_ADDRESS, "140000", "customer", "delivery_address"):
            self.assertNotIn(secret, raw)


@skipUnless(connection.vendor == "postgresql", "Cần PostgreSQL để kiểm khoá dòng select_for_update.")
class UnderpaidHoldPostgresRaceTests(PostgresRaceFixtureMixin, TransactionTestCase):
    def test_os2_ac1_job_waits_on_order_lock_while_partial_payment_commits_then_skips_cancel(self):
        today = timezone.localdate()
        group = ItemGroup.objects.create(name="Hải sản đua")
        item = Item.objects.create(code="CA-RACE-OS2", name="Cá đua OS2", item_group=group)
        price_list = PriceList.objects.create(name="Bán lẻ", is_default=True)
        ItemPrice.objects.create(
            price_list=price_list,
            item=item,
            rate=Decimal("200000"),
            valid_from=today - datetime.timedelta(days=1),
        )
        batch = batch_services.create_batch(
            item=item,
            supplier=Supplier.objects.create(name="Đầu mối đua"),
            warehouse=Warehouse.objects.create(name="Kho đua"),
            received_date=today,
            qty=Decimal("20"),
            purchase_rate=Decimal("100000"),
        )
        batch_services.publish_batch(batch=batch, actor=None)

        order = order_services.create_order(
            customer_phone="0900000888",
            customer_name="Khách Giả Đua",
            delivery_address="88 Đường Giả",
            phone="0900000888",
            lines=[{"item_code": item.code, "qty": Decimal("2")}],
        )
        SalesOrder.objects.filter(pk=order.pk).update(
            booked_expires_at=timezone.now() - datetime.timedelta(minutes=5)
        )

        lock_held = threading.Event()
        job_started = threading.Event()
        job_result = {}

        def run_job():
            try:
                job_started.set()
                job_result["cancelled"] = order_services.cancel_unpaid_expired()
            except Exception as exc:  # pragma: no cover
                job_result["error"] = exc
            finally:
                connection.close()

        worker = threading.Thread(target=run_job)
        with transaction.atomic():
            locked_order = SalesOrder.objects.select_for_update().get(pk=order.pk)
            lock_held.set()
            worker.start()
            job_started.wait(timeout=5)
            # Ghi khoản UNDERPAID trong khi đang giữ khoá dòng đơn, buộc luồng job phải chờ khoá
            PaymentTransaction.objects.create(
                bank_txn_id="FTRACEOS2",
                sales_order=locked_order,
                amount=Decimal("150000"),
                match_status=PaymentTransaction.MatchStatus.UNDERPAID,
                resolution_status=PaymentTransaction.ResolutionStatus.OPEN,
                source=PaymentTransaction.Source.GATEWAY,
                received_at=timezone.now(),
            )

        worker.join(timeout=15)
        self.assertFalse(worker.is_alive(), "Luồng job không kết thúc kịp.")
        self.assertNotIn("error", job_result)
        self.assertEqual(job_result["cancelled"], 0)
        order.refresh_from_db()
        batch.refresh_from_db()
        self.assertEqual(order.status, SalesOrder.Status.BOOKED)
        self.assertEqual(batch.qty_reserved, Decimal("2"))
