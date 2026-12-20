"""
CR-8-AC8 & CR-9-AC9 (BR-BC-01/02/03/04, BR-DM-37/40, bất biến 1; 02b §0, §3.3, §8 R9, §11) — Báo cáo lãi lỗ theo lô và theo kỳ
cho đơn hàng bán theo giá khuyến mãi (không mã, có mã bị cắt trần tổng 50%, mã bị cắt về 0đ, và huỷ đơn đã thanh toán).
Kèm kiểm phân quyền 403/401 không rò giá vốn qua API báo cáo. Dữ liệu giả.
"""
import datetime
from decimal import Decimal

from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts import roles
from apps.catalog.models import ItemPromotion
from apps.catalog.vouchers.tests.base import make_voucher
from apps.common.tests.fixtures import make_user
from apps.reports import services as report_services
from apps.sales.models import SalesInvoice
from apps.sales.orders import services as order_services
from apps.sales.orders.tests.base import SalesServiceBase
from apps.sales.payments import services as payment_services

D = Decimal


class PromotionPnlTests(SalesServiceBase):
    def setUp(self):
        super().setUp()
        self.owner = make_user("owner_promo_pnl", roles.OWNER)
        self.manager = make_user("manager_promo_pnl", roles.MANAGER)
        self.warehouse = make_user("warehouse_promo_pnl", roles.WAREHOUSE_STAFF)
        self.courier = make_user("courier_promo_pnl", roles.DELIVERY_STAFF)
        self.confirmation = make_user("cs_promo_pnl", roles.CUSTOMER_SERVICE)
        self.no_group = make_user("nogroup_promo_pnl")

        self.fish = self._item("CA-THU", price="200000")
        self.batch = self._stocked_batch(self.fish, "20", rate="120000")  # giá vốn giả 120.000 đ/kg

    def add_promo(self, sale_price):
        return ItemPromotion.objects.create(
            item=self.fish,
            sale_price=D(str(sale_price)),
            start_date=self.today,
            end_date=self.today + datetime.timedelta(days=2),
            created_by=self.owner,
        )

    def place_and_pay(self, phone, qty="2", voucher_code=None):
        order = order_services.create_order(
            customer_phone=phone,
            customer_name="Khách Giả Báo Cáo",
            delivery_address="12 Đường Thử, Phường Mẫu",
            phone=phone,
            lines=[{"item_code": "CA-THU", "qty": D(str(qty))}],
            voucher_code=voucher_code,
        )
        payment_services.confirm_payment(
            order=order,
            bank_txn_id=f"TX-{phone}",
            amount=order.total_amount,
            received_at=timezone.now(),
        )
        return order, SalesInvoice.objects.get(sales_order=order)

    def test_cr8_ac8_promotion_order_records_promotion_revenue_and_preserves_past_period(self):
        """CR-8-AC8: đơn 2 kg giá KM 150k (niêm yết 200k) không mã -> doanh thu lô = 300.000 (không phải 400.000); kỳ cũ không đổi."""
        # Tạo 1 hoá đơn ở kỳ đã qua (trước khi có khuyến mãi) với giá niêm yết 200.000.
        past_dt = timezone.now() - datetime.timedelta(days=62)
        _past_order, past_invoice = self.place_and_pay("0900000601", qty="1")
        SalesInvoice.objects.filter(pk=past_invoice.pk).update(issued_at=past_dt)
        past_snapshot = report_services.period_pnl(year=past_dt.year, month=past_dt.month)
        self.assertEqual(past_snapshot["revenue"], D("200000"))

        # Bật khuyến mãi 150.000 và bán 2 kg ở kỳ hiện tại.
        self.add_promo("150000")
        now = timezone.now()
        _order, invoice = self.place_and_pay("0900000602", qty="2")
        self.assertEqual(invoice.amount, D("300000"))

        self.batch.refresh_from_db()
        batch_report = report_services.batch_pnl(batch=self.batch)
        # Tổng doanh thu lô = 1 kg kỳ trước (200.000) + 2 kg khuyến mãi (300.000) = 500.000 (không phải 600.000).
        self.assertEqual(batch_report["qty_sold"], D("3"))
        self.assertEqual(batch_report["revenue"], D("500000"))

        current_period = report_services.period_pnl(year=now.year, month=now.month)
        self.assertEqual(current_period["revenue"], D("300000"))
        self.assertEqual(current_period["cogs"], D("240000"))  # 2 kg × 120.000
        self.assertEqual(current_period["profit"], D("60000"))

        # Báo cáo kỳ đã qua giữ nguyên tuyệt đối (BR-BC-03, 02b R9).
        self.assertEqual(report_services.period_pnl(year=past_dt.year, month=past_dt.month), past_snapshot)

    def test_cr9_ac9_promotion_with_capped_voucher_and_zero_cut_voucher_batch_pnl(self):
        """CR-9-AC9 & TL-3: đơn KM + mã cắt trần 50% tính theo thực thu (200.000); mã cắt về 0đ không giữ lượt tính qty × rate."""
        promo = self.add_promo("150000")
        make_voucher(
            owner=self.owner,
            code="GIAM50",
            kind="PERCENT",
            value=D("50"),
            max_discount=D("500000"),
            min_order_amount=D("0"),
        )
        _order1, inv1 = self.place_and_pay("0900000603", qty="2", voucher_code="GIAM50")
        self.assertEqual(inv1.amount, D("200000"))

        self.batch.refresh_from_db()
        self.assertEqual(report_services.batch_pnl(batch=self.batch)["revenue"], D("200000"))

        # Hạ khuyến mãi xuống 90.000 (>50% niêm yết 200.000) -> mã bị cắt về 0đ, không gắn lượt mã -> cộng đúng 1 × 90.000.
        promo.sale_price = D("90000")
        promo.save(update_fields=["sale_price"])
        _order2, inv2 = self.place_and_pay("0900000604", qty="1", voucher_code="GIAM50")
        self.assertEqual(inv2.amount, D("90000"))

        self.batch.refresh_from_db()
        self.assertEqual(report_services.batch_pnl(batch=self.batch)["revenue"], D("290000"))

    def test_cancelled_paid_promotion_order_reverses_promotion_revenue_cleanly(self):
        """Huỷ đơn khuyến mãi đã thanh toán đảo đúng 300.000 (không đảo nhầm theo giá niêm yết 400.000)."""
        self.add_promo("150000")
        order, _invoice = self.place_and_pay("0900000605", qty="2")
        order.refresh_from_db()
        order_services.cancel_paid_order(order=order, actor=self.owner, reason_code="CUSTOMER_CHANGED_MIND")

        self.batch.refresh_from_db()
        pnl = report_services.batch_pnl(batch=self.batch)
        self.assertEqual(pnl["reversed_revenue"], D("300000"))
        self.assertEqual(pnl["revenue"], D("0"))

    def test_report_api_enforces_profitreport_permission_and_hides_cost_from_other_roles(self):
        """Bất biến 1 & 2: chỉ Chủ có view_profitreport đọc được API lãi lỗ lô; các vai khác 403, khách 401."""
        self.add_promo("150000")
        self.place_and_pay("0900000606", qty="2")
        url = f"/api/reports/batch/{self.batch.batch_id}/"

        anon = APIClient().get(url)
        self.assertEqual(anon.status_code, 401)

        for staff in (self.manager, self.warehouse, self.courier, self.confirmation, self.no_group):
            with self.subTest(role=staff.username):
                client = APIClient()
                client.force_authenticate(staff)
                resp = client.get(url)
                self.assertEqual(resp.status_code, 403)
                self.assertNotIn("120000", resp.content.decode())

        owner_client = APIClient()
        owner_client.force_authenticate(self.owner)
        ok = owner_client.get(url)
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(Decimal(ok.json()["revenue"]), D("300000"))
