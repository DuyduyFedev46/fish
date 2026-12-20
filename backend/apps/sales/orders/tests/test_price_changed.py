"""
CR-8 (BR-DM-41, BR-DM-37, BR-BH-08, BR-BH-24, L8; 02b §2.3, §3.2, §3.8, §8 R4/R8/R9/R10) — Giỏ & đơn dùng giá khuyến mãi,
chụp `list_rate`, báo `PRICE_CHANGED` khi giá đổi giữa giỏ và đặt, đóng băng đơn đã tạo, tương thích Shop cũ, ERP `list_unit_price`.
Dữ liệu giả.
"""
import datetime
import json
import logging
from decimal import Decimal
from unittest import mock

from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts import roles
from apps.catalog.models import Item, ItemPromotion
from apps.common.tests.fixtures import make_user
from apps.sales.models import SalesInvoice, SalesOrder, SalesOrderLine
from apps.sales.orders.tests.test_shop_create import FAKE_ADDRESS, FAKE_NAME, FAKE_PHONE, ShopCreateBase
from apps.sales.payments import services as payment_services

D = Decimal


def vn_dt(year, month, day, hour, minute, second=0):
    return datetime.datetime(year, month, day, hour, minute, second, tzinfo=timezone.get_current_timezone())


@override_settings(SHOP_MAX_OPEN_ORDERS_PER_PHONE=50, SHOP_MAX_OPEN_ORDERS_PER_IP=50)
class PriceChangedTests(ShopCreateBase):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.owner = make_user("owner_cr8", roles.OWNER)
        self.manager = make_user("manager_cr8", roles.MANAGER)
        # Đặt giá niêm yết hiệu lực rộng từ đầu tháng 12/2026 để test mock giờ 21-22/12/2026 ổn định mọi thời điểm chạy.
        self.fish = Item.objects.create(code="CA-THU", name="Cá thu", item_group=self.g)
        self.fish.prices.create(price_list=self.pl, rate=D("200000"), valid_from=datetime.date(2026, 12, 1))
        self.batch = self._stocked_batch(self.fish, "50", rate="120000", received=datetime.date(2026, 12, 20))

    def post_order(self, items_payload, **extra):
        body = {
            "customer": {"phone": FAKE_PHONE, "name": FAKE_NAME},
            "delivery_address": FAKE_ADDRESS,
            "items": items_payload,
            **extra,
        }
        return self.client.post("/api/shop/orders/", body, format="json")

    def add_promo(self, item, sale_price, start_date, end_date):
        return ItemPromotion.objects.create(
            item=item,
            sale_price=D(str(sale_price)),
            start_date=start_date,
            end_date=end_date,
            created_by=self.owner,
        )

    def test_cr8_ac1_order_uses_promotion_rate_and_snapshots_list_rate(self):
        """CR-8-AC1: CA-THU KM 150k, niêm yết 200k -> đặt 2 kg tạo đơn 300k, dòng đơn rate=150k, list_rate=200k."""
        self.add_promo(self.fish, "150000", self.today, self.today + datetime.timedelta(days=1))
        resp = self.post_order([{"item_code": "CA-THU", "qty": "2", "expected_rate": "150000"}])
        self.assertEqual(resp.status_code, 201, resp.content)
        data = resp.json()
        self.assertEqual((data["subtotal"], data["total_amount"]), ("300000", "300000"))
        self.assertEqual(data["lines"][0]["rate"], "150000")
        self.assertEqual(data["lines"][0]["amount"], "300000")

        order = SalesOrder.objects.get(code=data["order_code"])
        line = order.lines.get()
        self.assertEqual((line.rate, line.list_rate, line.amount), (D("150000"), D("200000"), D("300000")))

    def test_cr8_ac2_promotion_expired_after_midnight_returns_price_changed_then_retry_succeeds(self):
        """CR-8-AC2 (BR-DM-41, R4): giỏ lúc 23:58 21/12 giá 150k, bấm đặt lúc 00:01 22/12 -> 400 PRICE_CHANGED PROMOTION_ENDED."""
        self.add_promo(self.fish, "150000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 21))
        before = self.snapshot()

        after_midnight = vn_dt(2026, 12, 22, 0, 1, 0)
        with mock.patch("django.utils.timezone.now", return_value=after_midnight):
            resp = self.post_order([{"item_code": "CA-THU", "qty": "2", "expected_rate": "150000"}])

        self.assertEqual(resp.status_code, 400)
        self.assertEqual(
            resp.json(),
            {
                "code": "PRICE_CHANGED",
                "detail": "Giá một số món vừa đổi.",
                "lines": [
                    {
                        "item_code": "CA-THU",
                        "old_price": "150000",
                        "new_price": "200000",
                        "reason": "PROMOTION_ENDED",
                    }
                ],
                "new_total": "400000",
            },
        )
        self.assertEqual(self.snapshot(), before)

        # Khách bấm "Đặt tiếp với giá mới" -> tạo đơn 200.000 đ/kg thành công.
        with mock.patch("django.utils.timezone.now", return_value=after_midnight):
            retry = self.post_order([{"item_code": "CA-THU", "qty": "2", "expected_rate": "200000"}])
        self.assertEqual(retry.status_code, 201, retry.content)
        self.assertEqual(retry.json()["total_amount"], "400000")

    def test_cr8_ac3_early_ended_promotion_returns_price_changed_promotion_ended(self):
        """CR-8-AC3: Lộc kết thúc sớm lúc 10:00, khách đặt lúc 10:05 với giá cũ 150k -> PRICE_CHANGED PROMOTION_ENDED."""
        promo = self.add_promo(self.fish, "150000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 23))
        promo.ended_at = vn_dt(2026, 12, 21, 10, 0, 0)
        promo.end_reason = ItemPromotion.EndReason.OUT_OF_STOCK
        promo.save(update_fields=["ended_at", "end_reason"])
        before = self.snapshot()

        with mock.patch("django.utils.timezone.now", return_value=vn_dt(2026, 12, 21, 10, 5, 0)):
            resp = self.post_order([{"item_code": "CA-THU", "qty": "2", "expected_rate": "150000"}])

        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json()["code"], "PRICE_CHANGED")
        self.assertEqual(resp.json()["lines"][0]["reason"], "PROMOTION_ENDED")
        self.assertEqual(resp.json()["new_total"], "400000")
        self.assertEqual(self.snapshot(), before)

    def test_cr8_ac4_favorable_price_drop_also_reports_price_changed_price_updated(self):
        """CR-8-AC4: khách thấy 150k, Lộc hạ còn 140k trước khi đặt -> không tạo ngầm, báo PRICE_CHANGED PRICE_UPDATED."""
        promo = self.add_promo(self.fish, "140000", self.today, self.today + datetime.timedelta(days=1))
        self.assertIsNotNone(promo.pk)
        before = self.snapshot()

        resp = self.post_order([{"item_code": "CA-THU", "qty": "2", "expected_rate": "150000"}])
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(
            resp.json(),
            {
                "code": "PRICE_CHANGED",
                "detail": "Giá một số món vừa đổi.",
                "lines": [
                    {
                        "item_code": "CA-THU",
                        "old_price": "150000",
                        "new_price": "140000",
                        "reason": "PRICE_UPDATED",
                    }
                ],
                "new_total": "280000",
            },
        )
        self.assertEqual(self.snapshot(), before)

    def test_cr8_ac5_already_booked_order_freezes_promotion_price_after_promotion_expires(self):
        """CR-8-AC5 (BR-BH-08, BR-DM-41): đơn tạo lúc 23:50 giữ nguyên giá 150k khi thanh toán lúc 00:05 sau khi KM hết."""
        self.add_promo(self.fish, "150000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 21))
        with mock.patch("django.utils.timezone.now", return_value=vn_dt(2026, 12, 21, 23, 50, 0)):
            created = self.post_order([{"item_code": "CA-THU", "qty": "2", "expected_rate": "150000"}])
        self.assertEqual(created.status_code, 201, created.content)
        order_code = created.json()["order_code"]

        after_expiry = vn_dt(2026, 12, 22, 0, 5, 0)
        with mock.patch("django.utils.timezone.now", return_value=after_expiry):
            lookup = self.client.post(
                "/api/shop/orders/lookup/",
                {"order_code": order_code, "phone": FAKE_PHONE},
                format="json",
            )
            self.assertEqual(lookup.status_code, 200)
            self.assertEqual(lookup.json()["total_amount"], "300000")
            self.assertEqual(lookup.json()["lines"][0]["rate"], "150000")

            order = SalesOrder.objects.get(code=order_code)
            payment_services.confirm_payment(
                order=order,
                bank_txn_id="TX-CR8-AC5",
                amount=D("300000"),
                received_at=after_expiry,
            )

        invoice = SalesInvoice.objects.get(sales_order__code=order_code)
        self.assertEqual(invoice.amount, D("300000"))

    def test_cr8_ac6_legacy_client_without_expected_rate_succeeds_and_bad_expected_rate_is_validation(self):
        """CR-8-AC6 & 02b §3.2: thiếu expected_rate bỏ qua bước so; sai kiểu expected_rate -> 400 VALIDATION."""
        self.add_promo(self.fish, "150000", self.today, self.today + datetime.timedelta(days=1))
        ok = self.post_order([{"item_code": "CA-THU", "qty": "2"}])
        self.assertEqual(ok.status_code, 201, ok.content)
        self.assertEqual(ok.json()["total_amount"], "300000")

        for bad_rate in (150000, True, "", "-150000", "150000.5", "150000.00", "abc"):
            with self.subTest(bad_rate=bad_rate):
                bad = self.post_order([{"item_code": "CA-THU", "qty": "2", "expected_rate": bad_rate}])
                self.assertEqual(bad.status_code, 400)
                self.assertEqual(bad.json()["code"], "VALIDATION")
                self.assertEqual(bad.json()["fields"]["items"], "Giá trong giỏ chưa hợp lệ.")

    def test_cr8_ac7_coming_soon_or_inactive_item_returns_out_of_stock_not_price_changed(self):
        """CR-8-AC7 (BR-BH-24, L8): món vừa chuyển Sắp có hoặc ngừng bán -> OUT_OF_STOCK stock_level=out, không lộ lý do."""
        coming = Item.objects.create(
            code="HU-NGAM",
            name="Hũ cá hồi ngâm tương",
            item_group=self.g,
            sale_status=Item.SaleStatus.COMING_SOON,
        )
        coming.prices.create(price_list=self.pl, rate=D("180000"), valid_from=datetime.date(2026, 12, 1))
        self._stocked_batch(coming, "20", rate="90000", received=datetime.date(2026, 12, 20))

        resp = self.post_order([{"item_code": "HU-NGAM", "qty": "1", "expected_rate": "180000"}])
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(
            resp.json(),
            {
                "code": "OUT_OF_STOCK",
                "detail": "Một số món vừa hết hàng.",
                "lines": [{"item_code": "HU-NGAM", "stock_level": "out"}],
            },
        )

        self.fish.is_active = False
        self.fish.save(update_fields=["is_active"])
        off_resp = self.post_order([{"item_code": "CA-THU", "qty": "2", "expected_rate": "150000"}])
        self.assertEqual(off_resp.status_code, 400)
        self.assertEqual(off_resp.json()["code"], "OUT_OF_STOCK")
        self.assertEqual(off_resp.json()["lines"], [{"item_code": "CA-THU", "stock_level": "out"}])

    def test_cr8_ac9_erp_order_detail_exposes_list_unit_price_and_null_for_legacy_lines(self):
        """CR-8-AC9 (02b §3.8): chi tiết đơn ERP trả list_unit_price='200000' bên cạnh unit_price='150000'; đơn cũ null."""
        self.add_promo(self.fish, "150000", self.today, self.today + datetime.timedelta(days=1))
        created = self.post_order([{"item_code": "CA-THU", "qty": "2", "expected_rate": "150000"}]).json()
        order = SalesOrder.objects.get(code=created["order_code"])

        erp_client = APIClient()
        erp_client.force_authenticate(self.manager)
        detail = erp_client.get(f"/api/sales/orders/{order.pk}/")
        self.assertEqual(detail.status_code, 200, detail.content)
        line_payload = detail.json()["lines"][0]
        self.assertEqual(line_payload["unit_price"], "150000")
        self.assertEqual(line_payload["list_unit_price"], "200000")

        # Đơn cũ trước migration 0025 có list_rate = None -> list_unit_price = None.
        SalesOrderLine.objects.filter(order=order).update(list_rate=None)
        legacy_detail = erp_client.get(f"/api/sales/orders/{order.pk}/").json()
        self.assertIsNone(legacy_detail["lines"][0]["list_unit_price"])

    def test_cr8_ac10_price_changed_response_and_logs_never_leak_cost_batch_or_customer_pii(self):
        """CR-8-AC10 (bất biến 1, 9; 02b R8): phản hồi PRICE_CHANGED & log không có giá vốn, lô, tồn, tên/SĐT/địa chỉ khách."""
        class LogCapture(logging.Handler):
            def __init__(self):
                super().__init__(level=logging.DEBUG)
                self.records = []

            def emit(self, record):
                self.records.append(record.getMessage())
                self.records.append(json.dumps(record.__dict__, default=str, ensure_ascii=False))

        self.batch.qty_available = D("37.25")
        self.batch.save(update_fields=["qty_available"])

        capture = LogCapture()
        root = logging.getLogger()
        old_level = root.level
        root.addHandler(capture)
        root.setLevel(logging.DEBUG)
        try:
            resp = self.post_order([{"item_code": "CA-THU", "qty": "2", "expected_rate": "150000"}])
        finally:
            root.removeHandler(capture)
            root.setLevel(old_level)

        self.assertEqual(resp.status_code, 400)
        body = resp.json()
        self.assertEqual(set(body), {"code", "detail", "lines", "new_total"})
        self.assertEqual(set(body["lines"][0]), {"item_code", "old_price", "new_price", "reason"})

        raw_resp = resp.content.decode()
        raw_logs = "\n".join(capture.records)
        for text in (raw_resp, raw_logs):
            for pii in (FAKE_PHONE, FAKE_PHONE[1:], FAKE_NAME, FAKE_ADDRESS, "Đường Thử", "Phường Mẫu"):
                self.assertNotIn(pii, text)
        for secret in ("120000", self.batch.batch_id, "unit_cost", "landed_unit_cost", "purchase_rate", "37.25", "37.250"):
            self.assertNotIn(secret, raw_resp)

    def test_order_cap_uses_promotion_selling_price_and_price_changed_precedes_out_of_stock(self):
        """02b §3.2 bước 5, 7, 8: trần đơn tính theo giá khuyến mãi hôm nay; PRICE_CHANGED đứng trước OUT_OF_STOCK."""
        with override_settings(SHOP_MAX_ORDER_VND=D("350000")):
            self.add_promo(self.fish, "150000", self.today, self.today + datetime.timedelta(days=1))
            # 2 kg * niêm yết 200k = 400k (> 350k), nhưng theo giá bán hôm nay 150k = 300k (<= 350k) -> được đặt!
            ok = self.post_order([{"item_code": "CA-THU", "qty": "2", "expected_rate": "150000"}])
            self.assertEqual(ok.status_code, 201, ok.content)

        # Hết tồn kho nhưng giá cũng vừa đổi -> bước 7 PRICE_CHANGED báo trước bước 8 OUT_OF_STOCK (không lộ tồn).
        self.batch.qty_available = D("0")
        self.batch.save(update_fields=["qty_available"])
        changed = self.post_order([{"item_code": "CA-THU", "qty": "2", "expected_rate": "140000"}])
        self.assertEqual(changed.status_code, 400)
        self.assertEqual(changed.json()["code"], "PRICE_CHANGED")
