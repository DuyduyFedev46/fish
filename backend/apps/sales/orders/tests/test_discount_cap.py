"""
CR-9 (BR-DM-40, BR-DM-18, BR-DM-20, BR-DM-21, BR-BH-08, BR-BC; L6; 02b §3.3, §9 TL-3) — Trần tổng giảm 50% giá niêm yết
cho đơn hàng (khuyến mãi + mã giảm giá / PricingRule). Kiểm hàm thuần `discount_cap.py` và luồng tạo đơn AC1..AC9. Dữ liệu giả.
"""
import datetime
from decimal import Decimal
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from django.utils import timezone

from apps.accounts import roles
from apps.catalog.models import ItemPromotion, PricingRule
from apps.catalog.vouchers.tests.base import make_voucher
from apps.common.tests.fixtures import make_user
from apps.reports import services as report_services
from apps.sales.models import SalesInvoice, SalesOrder, VoucherRedemption
from apps.sales.orders.discount_cap import cap_order_discount, format_cap_note, scale_line_discounts
from apps.sales.orders.tests.test_shop_create import FAKE_PHONE, ShopCreateBase
from apps.sales.payments import services as payment_services

D = Decimal


class DiscountCapPureTests(SimpleTestCase):
    def test_cr9_ac1_below_total_cap_is_unchanged(self):
        self.assertEqual(
            cap_order_discount(list_total=D("400000"), sale_subtotal=D("300000"), discount=D("30000")),
            (D("30000"), False),
        )

    def test_cr9_ac2_exceeding_total_cap_cuts_voucher_or_rule(self):
        self.assertEqual(
            cap_order_discount(list_total=D("400000"), sale_subtotal=D("300000"), discount=D("150000")),
            (D("100000"), True),
        )
        self.assertEqual(
            format_cap_note(D("100000")),
            "Mã giảm còn 100.000đ vì tổng giảm của đơn tối đa 50% giá niêm yết.",
        )

    def test_cr9_ac3_promotion_already_over_half_cuts_extra_discount_to_zero(self):
        self.assertEqual(
            cap_order_discount(list_total=D("200000"), sale_subtotal=D("90000"), discount=D("9000")),
            (D("0"), True),
        )
        self.assertEqual(
            cap_order_discount(list_total=D("200000"), sale_subtotal=D("90000"), discount=D("0")),
            (D("0"), False),
        )
        self.assertEqual(
            format_cap_note(D("0")),
            "Mã giảm còn 0đ vì tổng giảm của đơn tối đa 50% giá niêm yết.",
        )

    @override_settings(ORDER_MAX_TOTAL_DISCOUNT_PERCENT=40)
    def test_cap_percent_and_note_read_from_settings_and_floor_odd_vnd(self):
        self.assertEqual(
            cap_order_discount(list_total=D("100003"), sale_subtotal=D("100003"), discount=D("50000")),
            (D("40001"), True),
        )
        self.assertEqual(
            format_cap_note(D("40001")),
            "Mã giảm còn 40.001đ vì tổng giảm của đơn tối đa 40% giá niêm yết.",
        )

    def test_scale_line_discounts_preserves_sum_and_never_exceeds_line_discount(self):
        scaled = scale_line_discounts({0: D("90000"), 2: D("60000")}, capped=D("100000"), uncapped=D("150000"))
        self.assertEqual(scaled, {0: D("60000"), 2: D("40000")})

        # Trường hợp dòng cuối rất nhỏ (1 đồng): phần dư không làm dòng cuối vượt mức giảm gốc của nó.
        tiny_tail = scale_line_discounts(
            {0: D("100000"), 1: D("100000"), 2: D("1")},
            capped=D("100000"),
            uncapped=D("200001"),
        )
        self.assertEqual(sum(tiny_tail.values()), D("100000"))
        self.assertLessEqual(tiny_tail[2], D("1"))


@override_settings(SHOP_MAX_OPEN_ORDERS_PER_PHONE=50, SHOP_MAX_OPEN_ORDERS_PER_IP=50)
class DiscountCapOrderTests(ShopCreateBase):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.owner = make_user("owner_cap", roles.OWNER)
        self.fish = self._item("CA-THU", price="200000")
        self.fish_batch = self._stocked_batch(self.fish, "50", rate="120000")
        self.squid = self._item("MUC-ONG", price="200000")
        self.squid_batch = self._stocked_batch(self.squid, "50", rate="110000")

    def add_promo(self, item, sale_price, start_date=None, end_date=None):
        return ItemPromotion.objects.create(
            item=item,
            sale_price=D(str(sale_price)),
            start_date=start_date or self.today,
            end_date=end_date or (self.today + datetime.timedelta(days=2)),
            created_by=self.owner,
        )

    def test_cr9_ac1_voucher_on_promotion_within_cap_applies_in_full(self):
        """CR-9-AC1: CA-THU 2 kg niêm yết 200k, KM 150k (tạm tính 300k, niêm yết 400k), GIAM10 -> giảm 30k, trả 270k."""
        self.add_promo(self.fish, "150000")
        make_voucher(owner=self.owner, code="GIAM10", kind="PERCENT", value=D("10"), max_discount=D("500000"), min_order_amount=D("0"))

        resp = self.post([("CA-THU", "2")], voucher_code="GIAM10")
        self.assertEqual(resp.status_code, 201, resp.content)
        data = resp.json()
        self.assertEqual((data["subtotal"], data["total_amount"]), ("300000", "270000"))
        self.assertEqual(data["discount"], {"source": "voucher", "code": "GIAM10", "amount": "30000"})
        redemption = VoucherRedemption.objects.get(order__code=data["order_code"])
        self.assertEqual(redemption.discount_amount, D("30000"))

    def test_cr9_ac2_voucher_cut_by_half_list_price_cap(self):
        """CR-9-AC2: như AC1, mã GIAM50 (50% của 300k = 150k) bị cắt còn 100k để tổng giảm 200k <= 50% của 400k."""
        self.add_promo(self.fish, "150000")
        make_voucher(owner=self.owner, code="GIAM50", kind="PERCENT", value=D("50"), max_discount=D("500000"), min_order_amount=D("0"))

        resp = self.post([("CA-THU", "2")], voucher_code="GIAM50")
        self.assertEqual(resp.status_code, 201, resp.content)
        data = resp.json()
        self.assertEqual((data["subtotal"], data["total_amount"]), ("300000", "200000"))
        self.assertEqual(data["discount"], {"source": "voucher", "code": "GIAM50", "amount": "100000"})

        order = SalesOrder.objects.get(code=data["order_code"])
        line = order.lines.get()
        self.assertEqual((line.rate, line.list_rate, line.discount_amount, line.amount),
                         (D("150000"), D("200000"), D("100000"), D("200000")))
        redemption = VoucherRedemption.objects.get(order=order)
        self.assertEqual(redemption.discount_amount, D("100000"))

    def test_cr9_ac3_promotion_over_half_cuts_voucher_to_zero_without_holding_redemption(self):
        """CR-9-AC3 & 02b TL-3: KM 90k trên niêm yết 200k (>50%) -> mã cắt về 0, khuyến mãi giữ 90k, KHÔNG giữ lượt mã."""
        self.add_promo(self.fish, "90000")
        make_voucher(
            owner=self.owner,
            code="MOTLUOT1",
            kind="PERCENT",
            value=D("20"),
            max_discount=D("500000"),
            min_order_amount=D("0"),
            total_uses=1,
        )

        resp = self.post([("CA-THU", "1")], voucher_code="MOTLUOT1")
        self.assertEqual(resp.status_code, 201, resp.content)
        data = resp.json()
        self.assertEqual((data["subtotal"], data["total_amount"]), ("90000", "90000"))
        self.assertEqual(data["discount"], {"source": None, "code": None, "amount": "0"})
        self.assertEqual(VoucherRedemption.objects.count(), 0)

        # Lượt duy nhất của mã vẫn còn nguyên cho đơn món không giảm giá.
        second = self.post([("MUC-ONG", "1")], voucher_code="MOTLUOT1")
        self.assertEqual(second.status_code, 201, second.content)
        self.assertEqual(second.json()["discount"]["amount"], "40000")
        self.assertEqual(VoucherRedemption.objects.count(), 1)

    def test_cr9_ac4_mixed_order_matches_between_voucher_check_and_order_creation(self):
        """CR-9-AC4: đơn trộn 1 món KM + 1 món niêm yết, trần tính trên tổng niêm yết cả đơn, khớp kiểm mã và tạo đơn."""
        self.add_promo(self.fish, "120000")  # 2 kg: niêm yết 400k, bán 240k (đã giảm 160k)
        # MUC-ONG 1 kg: niêm yết 200k, bán 200k -> tổng niêm yết 600k (trần 300k), tạm tính 440k, dư trần cho mã = 140k.
        make_voucher(owner=self.owner, code="GIAM50", kind="PERCENT", value=D("50"), max_discount=D("500000"), min_order_amount=D("0"))

        check_resp = self.client.post(
            "/api/shop/vouchers/check/",
            {"code": "GIAM50", "items": [{"item_code": "CA-THU", "qty": "2"}, {"item_code": "MUC-ONG", "qty": "1"}]},
            format="json",
        )
        self.assertEqual(check_resp.status_code, 200, check_resp.content)
        chk = check_resp.json()
        self.assertEqual((chk["subtotal"], chk["discount_amount"], chk["total_after"]), ("440000", "140000", "300000"))
        self.assertTrue(chk["cap_applied"])

        order_resp = self.post([("CA-THU", "2"), ("MUC-ONG", "1")], voucher_code="GIAM50")
        self.assertEqual(order_resp.status_code, 201, order_resp.content)
        ord_data = order_resp.json()
        self.assertEqual(ord_data["subtotal"], chk["subtotal"])
        self.assertEqual(ord_data["discount"]["amount"], chk["discount_amount"])
        self.assertEqual(ord_data["total_amount"], chk["total_after"])

    def test_cr9_ac5_pricing_rule_computed_on_sale_price_and_subject_to_total_cap(self):
        """CR-9-AC5: PricingRule tính trên giá khuyến mãi (300k) và vẫn chịu trần tổng 50% giá niêm yết (cắt còn 100k)."""
        self.add_promo(self.fish, "150000")
        rule = PricingRule.objects.create(
            name="Mua từ 2kg giảm 50%",
            apply_on=PricingRule.ApplyOn.ITEM,
            item=self.fish,
            min_qty=D("2"),
            discount_type=PricingRule.DiscountType.PERCENT,
            discount_value=D("50"),
        )

        resp = self.post([("CA-THU", "2")])
        self.assertEqual(resp.status_code, 201, resp.content)
        data = resp.json()
        self.assertEqual((data["subtotal"], data["total_amount"]), ("300000", "200000"))
        self.assertEqual(data["discount"], {"source": "promo", "code": None, "amount": "100000"})
        order = SalesOrder.objects.get(code=data["order_code"])
        line = order.lines.get()
        self.assertEqual((line.pricing_rule_id, line.discount_amount, line.amount), (rule.pk, D("100000"), D("200000")))

    def test_cr9_ac6_voucher_vs_pricing_rule_compares_uncapped_then_caps_winner(self):
        """CR-9-AC6 (BR-DM-18, 02b §3.3): so mã với PricingRule trước khi cắt trần, cái thắng mới đi qua cap_order_discount."""
        self.add_promo(self.fish, "150000")  # 2 kg: niêm yết 400k, bán 300k, dư trần 100k
        rule = PricingRule.objects.create(
            name="Giảm 120k đơn từ 200k",
            apply_on=PricingRule.ApplyOn.ORDER,
            min_amount=D("200000"),
            discount_type=PricingRule.DiscountType.AMOUNT,
            discount_value=D("120000"),
        )
        make_voucher(owner=self.owner, code="MA150K", kind="AMOUNT", value=D("150000"), max_discount=None, min_order_amount=D("0"))
        make_voucher(owner=self.owner, code="MA110K", kind="AMOUNT", value=D("110000"), max_discount=None, min_order_amount=D("0"))

        # Mã 150k > Rule 120k -> mã thắng rồi cắt còn 100k.
        win = self.post([("CA-THU", "2")], voucher_code="MA150K")
        self.assertEqual(win.status_code, 201, win.content)
        self.assertEqual(win.json()["discount"], {"source": "voucher", "code": "MA150K", "amount": "100000"})

        # Mã 110k < Rule 120k -> BETTER_PROMO (dù sau cắt cả hai đều là 100k); đặt không mã thì Rule áp 100k.
        lose = self.post([("CA-THU", "2")], voucher_code="MA110K")
        self.assertEqual(lose.status_code, 400)
        self.assertEqual(lose.json()["reason_code"], "BETTER_PROMO")
        fallback = self.post([("CA-THU", "2")])
        self.assertEqual(fallback.status_code, 201)
        self.assertEqual(fallback.json()["discount"], {"source": "promo", "code": None, "amount": "100000"})
        self.assertEqual(SalesOrder.objects.get(code=fallback.json()["order_code"]).lines.get().pricing_rule_id, rule.pk)

    def test_cr9_ac7_promotion_expires_before_order_with_voucher_recalculates_new_total_or_voucher_invalid(self):
        """CR-9-AC7: khuyến mãi hết trước lúc đặt -> PRICE_CHANGED với new_total đã tính lại mã & trần; mã hết hạn -> VOUCHER_INVALID."""
        promo = self.add_promo(self.fish, "150000", start_date=self.today, end_date=self.today)
        voucher = make_voucher(owner=self.owner, code="GIAM50", kind="PERCENT", value=D("50"), max_discount=D("500000"), min_order_amount=D("0"))

        promo.ended_at = timezone.now() - datetime.timedelta(seconds=10)
        promo.end_reason = ItemPromotion.EndReason.OUT_OF_STOCK
        promo.save(update_fields=["ended_at", "end_reason"])

        # Khuyến mãi đã kết thúc: 2 kg về 400.000, mã GIAM50 giảm 50% = 200.000 (đúng trần 50% của 400k) -> new_total = 200.000.
        resp = self.client.post(
            "/api/shop/orders/",
            {
                "customer": {"phone": FAKE_PHONE, "name": "Nguyễn Văn Giả"},
                "delivery_address": "1 Đường Thử, Phường Mẫu",
                "items": [{"item_code": "CA-THU", "qty": "2", "expected_rate": "150000"}],
                "voucher_code": "GIAM50",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 400)
        body = resp.json()
        self.assertEqual(body["code"], "PRICE_CHANGED")
        self.assertEqual(body["new_total"], "200000")
        self.assertEqual(VoucherRedemption.objects.count(), 0)

        # Nếu mã cũng vừa hết hạn -> VOUCHER_INVALID đứng trước PRICE_CHANGED.
        voucher.ends_at = timezone.now() - datetime.timedelta(seconds=5)
        voucher.save(update_fields=["ends_at"])
        expired_resp = self.client.post(
            "/api/shop/orders/",
            {
                "customer": {"phone": FAKE_PHONE, "name": "Nguyễn Văn Giả"},
                "delivery_address": "1 Đường Thử, Phường Mẫu",
                "items": [{"item_code": "CA-THU", "qty": "2", "expected_rate": "150000"}],
                "voucher_code": "GIAM50",
            },
            format="json",
        )
        self.assertEqual(expired_resp.status_code, 400)
        self.assertEqual(expired_resp.json()["code"], "VOUCHER_INVALID")
        self.assertEqual(expired_resp.json()["reason_code"], "EXPIRED")

    def test_cr9_ac8_ac9_frozen_order_total_and_batch_pnl_after_promotion_and_voucher_end(self):
        """CR-9-AC8, AC9: đơn đã tạo đóng băng số tiền sau khi KM & mã hết hạn; lãi lỗ theo lô ghi đúng tiền thực thu 200.000."""
        promo = self.add_promo(self.fish, "150000")
        voucher = make_voucher(owner=self.owner, code="GIAM50", kind="PERCENT", value=D("50"), max_discount=D("500000"), min_order_amount=D("0"))

        resp = self.post([("CA-THU", "2")], voucher_code="GIAM50")
        self.assertEqual(resp.status_code, 201)
        order_code = resp.json()["order_code"]
        order = SalesOrder.objects.get(code=order_code)
        self.assertEqual(order.total_amount, D("200000"))

        # Kết thúc cả khuyến mãi lẫn mã giảm giá.
        promo.ended_at = timezone.now()
        promo.end_reason = ItemPromotion.EndReason.OUT_OF_STOCK
        promo.save(update_fields=["ended_at", "end_reason"])
        voucher.ends_at = timezone.now() - datetime.timedelta(minutes=1)
        voucher.save(update_fields=["ends_at"])

        lookup = self.client.post("/api/shop/orders/lookup/", {"order_code": order_code, "phone": FAKE_PHONE}, format="json")
        self.assertEqual(lookup.status_code, 200)
        self.assertEqual(lookup.json()["total_amount"], "200000")

        payment_services.confirm_payment(order=order, bank_txn_id="TX-CR9-AC8", amount=D("200000"), received_at=timezone.now())
        invoice = SalesInvoice.objects.get(sales_order=order)
        self.assertEqual(invoice.amount, D("200000"))

        self.fish_batch.refresh_from_db()
        pnl = report_services.batch_pnl(batch=self.fish_batch)
        self.assertEqual(pnl["revenue"], D("200000"))
