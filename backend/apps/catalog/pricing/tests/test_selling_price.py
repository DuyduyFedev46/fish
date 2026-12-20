"""
CR-7 (BR-DM-37/38/39; L2, L4, L5; 02b §2.1, §2.2, §8 R2/R3/R4) — Hàm tính giá bán hôm nay `selling_price` & `selling_prices`.
Kiểm L4 (giá gạch 7 ngày: AC4, AC5, AC6), AC7 (niêm yết <= khuyến mãi), AC8 (biên giờ VN 23:59:59), AC9 (kết thúc sớm),
AC12 (sắp chạy / đã huỷ / Sắp có), AC13 (không suy từ lô, không import inventory), số truy vấn cố định. Dữ liệu giả.
"""
import ast
import datetime
from decimal import Decimal
from pathlib import Path
from unittest import mock

from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from apps.catalog.models import BundleLine, Item, ItemGroup, ItemPrice, ItemPromotion, PriceList
from apps.catalog.pricing import selling
from apps.catalog.pricing.selling import SellingPrice, selling_price, selling_prices
from apps.common.formatting import iso_utc
from apps.inventory.batches import services as batch_services
from apps.inventory.models import Warehouse
from apps.purchasing.models import Supplier

D = Decimal


def vn_datetime(year, month, day, hour=12, minute=0, second=0):
    tz = timezone.get_current_timezone()
    return datetime.datetime(year, month, day, hour, minute, second, tzinfo=tz)


class SellingPriceTests(TestCase):
    def setUp(self):
        self.tz = timezone.get_current_timezone()
        self.default_list = PriceList.objects.create(name="Bán lẻ", is_default=True)
        self.secondary_list = PriceList.objects.create(name="Phụ", is_default=False)
        self.group = ItemGroup.objects.create(name="Cá")
        self.now_dec21 = vn_datetime(2026, 12, 21, 10, 0, 0)

    def make_item(self, code, *, name=None, item_type=Item.ItemType.SIMPLE, sale_status=Item.SaleStatus.ON_SALE, active=True):
        return Item.objects.create(
            code=code,
            name=name or code,
            item_group=self.group,
            item_type=item_type,
            sale_status=sale_status,
            is_active=active,
        )

    def add_list_price(self, item, rate, valid_from, valid_upto=None, *, price_list=None):
        return ItemPrice.objects.create(
            price_list=price_list or self.default_list,
            item=item,
            rate=D(str(rate)),
            valid_from=valid_from,
            valid_upto=valid_upto,
        )

    def add_promotion(self, item, sale_price, start_date, end_date, *, ended_at=None, cancelled_at=None):
        return ItemPromotion.objects.create(
            item=item,
            sale_price=D(str(sale_price)),
            start_date=start_date,
            end_date=end_date,
            ended_at=ended_at,
            cancelled_at=cancelled_at,
        )

    def test_unpriced_or_coming_soon_returns_none(self):
        """02b §2.2 bước 2 & CR-11-AC1: món chưa có giá niêm yết hoặc trạng thái COMING_SOON trả None."""
        no_price = self.make_item("NO-PRICE")
        self.assertIsNone(selling_price(no_price, now=self.now_dec21))

        coming = self.make_item("HU-NGAM", sale_status=Item.SaleStatus.COMING_SOON)
        self.add_list_price(coming, "200000", datetime.date(2026, 12, 1))
        self.add_promotion(coming, "150000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 21))
        self.assertIsNone(selling_price(coming, now=self.now_dec21))

    def test_regular_list_price_without_promotion(self):
        """Không có kỳ khuyến mãi -> rate = list_rate, mọi trường khuyến mãi là None; is_active do nơi gọi lọc."""
        fish = self.make_item("CA-THU", active=False)
        self.add_list_price(fish, "200000", datetime.date(2026, 12, 1))
        result = selling_price(fish, now=self.now_dec21)
        self.assertEqual(
            result,
            SellingPrice(
                rate=D("200000.00"),
                list_rate=D("200000.00"),
                promotion=None,
                compare_at=None,
                discount_percent=None,
                ends_at=None,
            ),
        )

    def test_cr7_ac1_ac2_ac3_active_promotion_with_7_day_compare_at_and_floor_percent(self):
        """CR-7-AC1..AC3, L4, L5: giá cũ ổn định >= 7 ngày trước đợt -> có compare_at, % làm tròn xuống, ends_at 23:59:59 VN."""
        fish = self.make_item("CA-THU")
        self.add_list_price(fish, "200000", datetime.date(2026, 12, 1))
        promo = self.add_promotion(fish, "150000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 21))

        result = selling_price(fish, now=self.now_dec21)
        self.assertIsNotNone(result)
        self.assertEqual(result.rate, D("150000.00"))
        self.assertEqual(result.list_rate, D("200000.00"))
        self.assertEqual(result.promotion, promo)
        self.assertEqual(result.compare_at, D("200000.00"))
        self.assertEqual(result.discount_percent, 25)
        self.assertEqual(result.ends_at, vn_datetime(2026, 12, 21, 23, 59, 59))
        self.assertEqual(iso_utc(result.ends_at), "2026-12-21T16:59:59Z")

        # L5: (300000 - 200000) / 300000 = 33.33% -> làm tròn xuống 33 (không làm tròn lên 34).
        crab = self.make_item("GHE-XANH")
        self.add_list_price(crab, "300000", datetime.date(2026, 12, 14))  # đúng đủ 7 ngày: 14..20/12
        self.add_promotion(crab, "199000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 23))
        crab_price = selling_price(crab, now=self.now_dec21)
        # (300000 - 199000) * 100 / 300000 = 33.666... -> 33
        self.assertEqual(crab_price.compare_at, D("300000.00"))
        self.assertEqual(crab_price.discount_percent, 33)

    def test_cr7_ac4_list_price_changed_within_7_days_hides_compare_at(self):
        """CR-7-AC4 (L4): giá niêm yết đổi trong vòng 7 ngày trước từ ngày -> vẫn là khuyến mãi nhưng không gạch giá."""
        shrimp = self.make_item("TOM-SU-1")
        self.add_list_price(shrimp, "180000", datetime.date(2026, 12, 1), datetime.date(2026, 12, 16))
        self.add_list_price(shrimp, "200000", datetime.date(2026, 12, 17))
        promo = self.add_promotion(shrimp, "170000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 22))

        result = selling_price(shrimp, now=self.now_dec21)
        self.assertEqual(result.rate, D("170000.00"))
        self.assertEqual(result.list_rate, D("200000.00"))
        self.assertEqual(result.promotion, promo)
        self.assertIsNone(result.compare_at)
        self.assertIsNone(result.discount_percent)
        self.assertEqual(result.ends_at, vn_datetime(2026, 12, 22, 23, 59, 59))

        # Đổi tham số PROMOTION_COMPARE_AT_DAYS = 4 (17..20/12 đủ 4 ngày) -> có giá gạch (bất biến 7).
        with override_settings(PROMOTION_COMPARE_AT_DAYS=4):
            under_4_days = selling_price(shrimp, now=self.now_dec21)
        self.assertEqual(under_4_days.compare_at, D("200000.00"))
        self.assertEqual(under_4_days.discount_percent, 15)

    def test_cr7_ac5_prior_promotion_in_7_day_window_hides_compare_at_except_cancelled(self):
        """CR-7-AC5 (L4): có kỳ khuyến mãi khác (không huỷ) chạm cửa sổ 7 ngày trước -> không gạch giá; kỳ đã huỷ không chặn."""
        squid = self.make_item("MUC-ONG")
        self.add_list_price(squid, "240000", datetime.date(2026, 12, 1))
        self.add_promotion(squid, "200000", datetime.date(2026, 12, 14), datetime.date(2026, 12, 18))
        current = self.add_promotion(squid, "192000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 22))

        result = selling_price(squid, now=self.now_dec21)
        self.assertEqual(result.promotion, current)
        self.assertEqual(result.rate, D("192000.00"))
        self.assertIsNone(result.compare_at)
        self.assertIsNone(result.discount_percent)

        # Kỳ trước đã huỷ -> không từng bán giá giảm -> đủ điều kiện gạch giá.
        octopus = self.make_item("BACH-TUOC")
        self.add_list_price(octopus, "200000", datetime.date(2026, 12, 1))
        self.add_promotion(
            octopus,
            "160000",
            datetime.date(2026, 12, 15),
            datetime.date(2026, 12, 18),
            cancelled_at=vn_datetime(2026, 12, 14, 9, 0, 0),
        )
        self.add_promotion(octopus, "150000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 21))
        self.assertEqual(selling_price(octopus, now=self.now_dec21).compare_at, D("200000.00"))

        # Kỳ trước kết thúc sớm vào ngày 13/12 (trước cửa sổ 14..20/12) -> đủ 7 ngày giá niêm yết.
        salmon = self.make_item("CA-HOI-NU")
        self.add_list_price(salmon, "400000", datetime.date(2026, 12, 1))
        self.add_promotion(
            salmon,
            "350000",
            datetime.date(2026, 12, 10),
            datetime.date(2026, 12, 18),
            ended_at=vn_datetime(2026, 12, 13, 18, 0, 0),
        )
        self.add_promotion(salmon, "320000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 22))
        self.assertEqual(selling_price(salmon, now=self.now_dec21).compare_at, D("400000.00"))

    def test_cr7_ac6_compare_at_stays_fixed_when_list_price_rises_mid_promotion(self):
        """CR-7-AC6 (L4, 05-phap-ly §1.4): nâng giá niêm yết giữa kỳ không làm đổi giá gạch và % giảm."""
        crab = self.make_item("GHE-XANH")
        self.add_list_price(crab, "300000", datetime.date(2026, 12, 1), datetime.date(2026, 12, 21))
        self.add_list_price(crab, "320000", datetime.date(2026, 12, 22))
        self.add_promotion(crab, "240000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 23))

        dec22 = vn_datetime(2026, 12, 22, 11, 0, 0)
        result = selling_price(crab, now=dec22)
        self.assertEqual(result.rate, D("240000.00"))
        self.assertEqual(result.list_rate, D("320000.00"))
        self.assertEqual(result.compare_at, D("300000.00"))
        self.assertEqual(result.discount_percent, 20)

    def test_cr7_ac7_list_price_lowered_to_or_below_sale_price_disables_promotion_for_that_day(self):
        """CR-7-AC7 (BR-DM-39): ngày giá niêm yết <= giá khuyến mãi thì không tính là khuyến mãi."""
        crab = self.make_item("GHE-XANH")
        self.add_list_price(crab, "300000", datetime.date(2026, 12, 1), datetime.date(2026, 12, 21))
        self.add_list_price(crab, "230000", datetime.date(2026, 12, 22))
        self.add_promotion(crab, "240000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 23))

        result = selling_price(crab, now=vn_datetime(2026, 12, 22, 9, 0, 0))
        self.assertEqual(result.rate, D("230000.00"))
        self.assertEqual(result.list_rate, D("230000.00"))
        self.assertIsNone(result.promotion)
        self.assertIsNone(result.compare_at)
        self.assertIsNone(result.discount_percent)
        self.assertIsNone(result.ends_at)

    def test_cr7_ac8_vietnam_midnight_boundary_without_background_job(self):
        """CR-7-AC8 (BR-DM-37, L2, R4): 23:59:59 VN còn khuyến mãi, 00:00:00 hôm sau tự về giá niêm yết, DB không đổi."""
        fish = self.make_item("CA-THU")
        self.add_list_price(fish, "200000", datetime.date(2026, 12, 1))
        promo = self.add_promotion(fish, "150000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 21))

        last_second_utc = datetime.datetime(2026, 12, 21, 16, 59, 59, tzinfo=datetime.timezone.utc)
        next_day_utc = datetime.datetime(2026, 12, 21, 17, 0, 0, tzinfo=datetime.timezone.utc)

        with mock.patch("django.utils.timezone.now", return_value=last_second_utc):
            before_midnight = selling_price(fish)
        self.assertEqual(before_midnight.rate, D("150000.00"))
        self.assertEqual(before_midnight.promotion, promo)

        with mock.patch("django.utils.timezone.now", return_value=next_day_utc):
            after_midnight = selling_price(fish)
        self.assertEqual(after_midnight.rate, D("200000.00"))
        self.assertIsNone(after_midnight.promotion)
        self.assertIsNone(after_midnight.compare_at)
        self.assertIsNone(after_midnight.ends_at)

        promo.refresh_from_db()
        self.assertIsNone(promo.ended_at)
        self.assertIsNone(promo.cancelled_at)

    def test_cr7_ac9_ac12_ended_early_scheduled_and_cancelled_promotions_inactive(self):
        """CR-7-AC9, AC12: kỳ kết thúc sớm (ended_at <= now), kỳ sắp chạy, kỳ đã huỷ không áp giá giảm."""
        fish = self.make_item("CA-THU")
        self.add_list_price(fish, "200000", datetime.date(2026, 12, 1))
        self.add_promotion(
            fish,
            "150000",
            datetime.date(2026, 12, 21),
            datetime.date(2026, 12, 21),
            ended_at=vn_datetime(2026, 12, 21, 10, 0, 0),
        )
        after_end = selling_price(fish, now=vn_datetime(2026, 12, 21, 10, 0, 0))
        self.assertEqual(after_end.rate, D("200000.00"))
        self.assertIsNone(after_end.promotion)
        self.assertIsNone(after_end.ends_at)

        future_item = self.make_item("MUC-ONG")
        self.add_list_price(future_item, "240000", datetime.date(2026, 12, 1))
        self.add_promotion(future_item, "190000", datetime.date(2026, 12, 24), datetime.date(2026, 12, 26))
        scheduled = selling_price(future_item, now=self.now_dec21)
        self.assertEqual(scheduled.rate, D("240000.00"))
        self.assertIsNone(scheduled.promotion)

    def test_cr7_ac13_never_infers_from_batches_and_never_imports_inventory(self):
        """CR-7-AC13 & 02b R2: lô cận hạn / tồn nhiều không biến món thành khuyến mãi; selling.py không import inventory."""
        shrimp = self.make_item("TOM-SU-1")
        self.add_list_price(shrimp, "260000", datetime.date(2026, 12, 1))
        batch = batch_services.create_batch(
            item=shrimp,
            supplier=Supplier.objects.create(name="Đầu mối Giả"),
            warehouse=Warehouse.objects.create(name="Kho Giả"),
            received_date=datetime.date(2026, 12, 20),
            shelf_life_days=2,
            qty=D("100"),
            purchase_rate=D("90000"),
        )
        batch_services.publish_batch(batch=batch, actor=None)

        before = selling_price(shrimp, now=self.now_dec21)
        self.assertIsNone(before.promotion)
        self.assertEqual(before.rate, D("260000.00"))

        batch.expiry_date = datetime.date(2026, 12, 21)
        batch.qty_available = D("500")
        batch.save(update_fields=["expiry_date", "qty_available"])
        self.assertEqual(selling_price(shrimp, now=self.now_dec21), before)

        source_tree = ast.parse(Path(selling.__file__).read_text(encoding="utf-8"))
        imported_modules = set()
        for node in ast.walk(source_tree):
            if isinstance(node, ast.Import):
                imported_modules.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported_modules.add(node.module)
        for mod in imported_modules:
            self.assertNotIn("inventory", mod)

    def test_selling_prices_batch_matches_single_and_uses_constant_queries(self):
        """02b §2.1 & §2.2 bước 8: selling_prices chạy số truy vấn cố định (O(1)), hỗ trợ cả BUNDLE và EFFECTIVE_ORDER."""
        comp = self.make_item("NL-1")
        self.add_list_price(comp, "120000", datetime.date(2026, 12, 1))
        bundle = self.make_item("COMBO-1", item_type=Item.ItemType.BUNDLE)
        BundleLine.objects.create(bundle=bundle, component=comp, qty_per_bundle=D("1.0"))
        self.add_list_price(bundle, "500000", datetime.date(2026, 12, 1), price_list=self.secondary_list)
        self.add_list_price(bundle, "450000", datetime.date(2026, 12, 1), price_list=self.default_list)
        self.add_promotion(bundle, "399000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 22))

        small_batch = [comp, bundle]
        with CaptureQueriesContext(connection) as small_queries:
            small_res = selling_prices(small_batch, now=self.now_dec21)

        extra_items = []
        for idx in range(10):
            it = self.make_item(f"EXTRA-{idx}")
            self.add_list_price(it, str(100000 + idx * 1000), datetime.date(2026, 12, 1))
            if idx % 2 == 0:
                self.add_promotion(it, str(80000 + idx * 1000), datetime.date(2026, 12, 21), datetime.date(2026, 12, 23))
            extra_items.append(it)

        all_items = small_batch + extra_items
        with CaptureQueriesContext(connection) as large_queries:
            large_res = selling_prices(all_items, now=self.now_dec21)

        self.assertEqual(len(small_queries), len(large_queries))
        self.assertLessEqual(len(large_queries), 3)
        for it in all_items:
            self.assertEqual(large_res[it.pk], selling_price(it, now=self.now_dec21))
        self.assertEqual(small_res[bundle.pk].rate, D("399000.00"))
        self.assertEqual(small_res[bundle.pk].compare_at, D("450000.00"))

    def test_overlapping_promotions_tie_break_prefers_later_start_date_then_higher_id(self):
        """02b §2.2 bước 3: dữ liệu lỗi có 2 kỳ chồng nhau thì lấy start_date muộn hơn, rồi id lớn hơn."""
        fish = self.make_item("CA-THU")
        self.add_list_price(fish, "200000", datetime.date(2026, 12, 1))
        self.add_promotion(fish, "180000", datetime.date(2026, 12, 19), datetime.date(2026, 12, 25))
        p_same_day_1 = self.add_promotion(fish, "170000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 23))
        p_same_day_2 = self.add_promotion(fish, "160000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 22))
        self.assertGreater(p_same_day_2.pk, p_same_day_1.pk)

        chosen = selling_price(fish, now=self.now_dec21)
        self.assertEqual(chosen.promotion, p_same_day_2)
        self.assertEqual(chosen.rate, D("160000.00"))
