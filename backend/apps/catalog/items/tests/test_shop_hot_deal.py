"""
CR-7 & CR-6-AC6 (BR-DM-34, 37, 38, 39, 42; BR-BH-23; SHOP-2-01; L1, L2, L4, L5; 02b §3.1, §8 R2/R3/R4, §9 TL-6/TL-7) —
API danh mục công khai Shop cho mục ảo Hot deal (`GET /api/shop/catalog/`, `GET /api/shop/catalog/<item_code>/`).

Lô C-BE: gốc 3 khoá (`groups`, `hot_deal_count`, `items`), mỗi món đúng 16 khoá (11 khoá cũ + 5 khoá khuyến mãi;
`availability` sẽ thêm ở lô D-BE nâng lên 17 khoá theo bảng 02b §3.1). Dữ liệu giả.
"""
import datetime
import json
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.catalog.models import Item, ItemGroup, ItemPrice, ItemPromotion, PriceList
from apps.inventory.batches import services as batch_services
from apps.inventory.models import Batch, Warehouse
from apps.purchasing.models import Supplier

from .test_shop_catalog import FORBIDDEN_KEYS, all_keys

D = Decimal

EXPECTED_ROOT_KEYS = {"groups", "hot_deal_count", "items"}
EXPECTED_ITEM_KEYS_C_BE = {
    "item_code",
    "name",
    "item_type",
    "unit",
    "price",
    "compare_at_price",
    "discount_percent",
    "is_hot_deal",
    "hot_deal_rank",
    "promotion_ends_at",
    "availability",
    "stock_level",
    "min_qty",
    "qty_step",
    "group",
    "short_note",
    "image",
}
EXPECTED_DETAIL_EXTRA_KEYS = {"description", "spec", "storage", "origin"}
EXPECTED_GROUP_REF_KEYS = {"slug", "name", "parent_slug"}
PROMOTION_INTERNAL_FORBIDDEN_KEYS = {
    "below_cost_warning",
    "over_half_warning",
    "created_by",
    "created_by_name",
    "end_reason",
    "end_reason_note",
    "ended_at",
    "cancelled_at",
    "list_rate",
    "list_price",
}


def vn_dt(year, month, day, hour=12, minute=0, second=0):
    return datetime.datetime(year, month, day, hour, minute, second, tzinfo=timezone.get_current_timezone())


class ShopHotDealApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.price_list = PriceList.objects.create(name="Bán lẻ", is_default=True)
        self.supplier = Supplier.objects.create(name="Đầu mối Cảng Giả")
        self.warehouse = Warehouse.objects.create(name="Kho Lạnh Giả")
        self.creator = get_user_model().objects.create_user("creator_internal_secret", password="x")

        self.fresh = ItemGroup.objects.create(name="Tươi sống", sort_order=1)
        self.fish_group = ItemGroup.objects.create(name="Cá", parent=self.fresh, sort_order=2)
        self.seafood_group = ItemGroup.objects.create(name="Hải sản", parent=self.fresh, sort_order=3)

    def make_item(
        self,
        code,
        *,
        group,
        name,
        list_price="200000",
        valid_from=datetime.date(2026, 12, 1),
        kg="10",
        cost="160000",
        active=True,
    ):
        item = Item.objects.create(code=code, name=name, item_group=group, is_active=active)
        if list_price is not None:
            ItemPrice.objects.create(
                price_list=self.price_list,
                item=item,
                rate=D(str(list_price)),
                valid_from=valid_from,
            )
        if kg is not None:
            batch = batch_services.create_batch(
                item=item,
                supplier=self.supplier,
                warehouse=self.warehouse,
                received_date=datetime.date(2026, 12, 20),
                qty=D(str(kg)),
                purchase_rate=D(str(cost)),
            )
            batch_services.publish_batch(batch=batch, actor=None)
        return item

    def add_promo(self, item, sale_price, start_date, end_date, **extra):
        return ItemPromotion.objects.create(
            item=item,
            sale_price=D(str(sale_price)),
            start_date=start_date,
            end_date=end_date,
            created_by=self.creator,
            **extra,
        )

    def test_cr7_ac1_ac2_ac3_hot_deal_count_rank_and_consistent_price_between_list_and_detail(self):
        """CR-7-AC1..AC3: hot_deal_count=2, xếp CA-THU (-25%) rank 1 trước GHE-XANH (-20%) rank 2, đồng nhất list & detail."""
        fish = self.make_item("CA-THU", group=self.fish_group, name="Cá thu", list_price="200000")
        crab = self.make_item("GHE-XANH", group=self.seafood_group, name="Ghẹ xanh", list_price="300000")
        self.make_item("BACH-TUOC", group=self.seafood_group, name="Bạch tuộc", list_price="210000")

        self.add_promo(fish, "150000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 21))
        self.add_promo(crab, "240000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 23))

        with mock.patch("django.utils.timezone.now", return_value=vn_dt(2026, 12, 21, 9, 30, 0)):
            cat_resp = self.client.get("/api/shop/catalog/")
            detail_fish_resp = self.client.get("/api/shop/catalog/CA-THU/")
            detail_crab_resp = self.client.get("/api/shop/catalog/GHE-XANH/")

        self.assertEqual(cat_resp.status_code, 200)
        body = cat_resp.json()
        self.assertEqual(body["hot_deal_count"], 2)

        by_code = {row["item_code"]: row for row in body["items"]}
        self.assertEqual(
            (
                by_code["CA-THU"]["price"],
                by_code["CA-THU"]["compare_at_price"],
                by_code["CA-THU"]["discount_percent"],
                by_code["CA-THU"]["is_hot_deal"],
                by_code["CA-THU"]["hot_deal_rank"],
                by_code["CA-THU"]["promotion_ends_at"],
            ),
            ("150000", "200000", 25, True, 1, "2026-12-21T16:59:59Z"),
        )
        self.assertEqual(
            (
                by_code["GHE-XANH"]["price"],
                by_code["GHE-XANH"]["compare_at_price"],
                by_code["GHE-XANH"]["discount_percent"],
                by_code["GHE-XANH"]["is_hot_deal"],
                by_code["GHE-XANH"]["hot_deal_rank"],
                by_code["GHE-XANH"]["promotion_ends_at"],
            ),
            ("240000", "300000", 20, True, 2, "2026-12-23T16:59:59Z"),
        )
        self.assertEqual(
            (
                by_code["BACH-TUOC"]["price"],
                by_code["BACH-TUOC"]["compare_at_price"],
                by_code["BACH-TUOC"]["discount_percent"],
                by_code["BACH-TUOC"]["is_hot_deal"],
                by_code["BACH-TUOC"]["hot_deal_rank"],
                by_code["BACH-TUOC"]["promotion_ends_at"],
            ),
            ("210000", None, None, False, None, None),
        )

        # AC3: mọi khoá chung trên trang chi tiết món khớp tuyệt đối với danh mục (kể cả hot_deal_rank).
        detail_fish = detail_fish_resp.json()
        detail_crab = detail_crab_resp.json()
        for key in EXPECTED_ITEM_KEYS_C_BE:
            self.assertEqual(detail_fish[key], by_code["CA-THU"][key], key)
            self.assertEqual(detail_crab[key], by_code["GHE-XANH"][key], key)

    def test_cr7_ac4_ac11_rank_includes_unqualified_compare_at_and_puts_out_of_stock_last(self):
        """CR-7-AC4, AC11 & 02b TL-7: món không có giá gạch vẫn xếp hạng theo tỉ lệ giảm thật; món hết hàng đứng cuối Hot deal."""
        # MUC-ONG hết hàng dù giảm 40% -> đứng cuối (rank 3).
        squid_out = self.make_item("MUC-ONG", group=self.seafood_group, name="Mực ống", list_price="250000", kg=None)
        self.add_promo(squid_out, "150000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 21))

        # TOM-SU-1 mới đổi giá niêm yết ngày 18/12 (không đủ 7 ngày -> compare_at_price=None) nhưng giảm 30% > 25% -> rank 1.
        shrimp = self.make_item(
            "TOM-SU-1",
            group=self.seafood_group,
            name="Tôm sú",
            list_price="213456",
            valid_from=datetime.date(2026, 12, 18),
        )
        self.add_promo(shrimp, "149419", datetime.date(2026, 12, 21), datetime.date(2026, 12, 22))

        # CA-THU đủ 7 ngày, giảm 25% -> rank 2.
        fish = self.make_item("CA-THU", group=self.fish_group, name="Cá thu", list_price="200000")
        self.add_promo(fish, "150000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 21))

        with mock.patch("django.utils.timezone.now", return_value=vn_dt(2026, 12, 21, 10, 0, 0)):
            resp = self.client.get("/api/shop/catalog/")
        body = resp.json()
        self.assertEqual(body["hot_deal_count"], 3)
        by_code = {row["item_code"]: row for row in body["items"]}

        self.assertIsNone(by_code["TOM-SU-1"]["compare_at_price"])
        self.assertIsNone(by_code["TOM-SU-1"]["discount_percent"])
        self.assertTrue(by_code["TOM-SU-1"]["is_hot_deal"])
        self.assertEqual(by_code["TOM-SU-1"]["hot_deal_rank"], 1)

        self.assertEqual(by_code["CA-THU"]["hot_deal_rank"], 2)
        self.assertEqual((by_code["MUC-ONG"]["stock_level"], by_code["MUC-ONG"]["hot_deal_rank"]), ("out", 3))

        # TL-7: khi không đủ điều kiện gạch giá, chuỗi JSON không rò cả giá niêm yết 213456 ra Shop.
        self.assertNotIn("213456", resp.content.decode())

    def test_cr7_ac8_ac9_ac10_ac12_expiry_early_end_inactive_scheduled_and_empty_hot_deal(self):
        """CR-7-AC8..AC10, AC12: hết hạn 00:00 VN, kết thúc sớm, ngừng bán và kỳ sắp chạy đều không vào Hot deal."""
        fish = self.make_item("CA-THU", group=self.fish_group, name="Cá thu", list_price="200000")
        promo = self.add_promo(fish, "150000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 21))

        inactive = self.make_item("CA-NGUNG", group=self.fish_group, name="Cá ngừng", list_price="180000", active=False)
        self.add_promo(inactive, "120000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 22))

        scheduled = self.make_item("GHE-XANH", group=self.seafood_group, name="Ghẹ xanh", list_price="300000")
        self.add_promo(scheduled, "240000", datetime.date(2026, 12, 24), datetime.date(2026, 12, 26))

        # 23:59:59 21/12 VN -> chỉ CA-THU là Hot deal (hot_deal_count = 1).
        with mock.patch("django.utils.timezone.now", return_value=vn_dt(2026, 12, 21, 23, 59, 59)):
            at_2359 = self.client.get("/api/shop/catalog/").json()
        self.assertEqual(at_2359["hot_deal_count"], 1)
        codes_shown = {row["item_code"]: row for row in at_2359["items"]}
        self.assertNotIn("CA-NGUNG", codes_shown)
        self.assertFalse(codes_shown["GHE-XANH"]["is_hot_deal"])
        self.assertEqual(codes_shown["GHE-XANH"]["price"], "300000")

        # 00:00:00 22/12 VN -> hết hạn tự động, hot_deal_count = 0.
        with mock.patch("django.utils.timezone.now", return_value=vn_dt(2026, 12, 22, 0, 0, 0)):
            at_0000 = self.client.get("/api/shop/catalog/").json()
        self.assertEqual(at_0000["hot_deal_count"], 0)
        fish_after = next(row for row in at_0000["items"] if row["item_code"] == "CA-THU")
        self.assertEqual((fish_after["is_hot_deal"], fish_after["price"], fish_after["promotion_ends_at"]), (False, "200000", None))

        # AC9: kết thúc sớm lúc 10:00 ngày 21/12 -> sau 10:00 cũng rời Hot deal ngay.
        promo.ended_at = vn_dt(2026, 12, 21, 10, 0, 0)
        promo.end_reason = ItemPromotion.EndReason.OTHER
        promo.end_reason_note = "Ghi chú nội bộ cần ẩn"
        promo.save(update_fields=["ended_at", "end_reason", "end_reason_note"])

        with mock.patch("django.utils.timezone.now", return_value=vn_dt(2026, 12, 21, 10, 1, 0)):
            after_early_end = self.client.get("/api/shop/catalog/").json()
        self.assertEqual(after_early_end["hot_deal_count"], 0)

    def test_cr7_ac14_and_cr6_ac6_exact_keys_and_zero_cost_or_internal_promotion_leak(self):
        """CR-7-AC14, CR-6-AC6 (bất biến 1, BR-DM-42): kiểm đúng tập khoá (gốc 3, món 16 ở C-BE) & không lộ giá vốn/nội bộ."""
        # Giá khuyến mãi 150.000 thấp hơn giá vốn lô 161.234 (kịch bản bán dưới giá vốn của CR-6-AC1).
        fish = self.make_item("CA-THU", group=self.fish_group, name="Cá thu", list_price="200000", cost="161234")
        self.add_promo(
            fish,
            "140000",
            datetime.date(2026, 12, 1),
            datetime.date(2026, 12, 5),
            ended_at=vn_dt(2026, 12, 5, 12, 0, 0),
            end_reason=ItemPromotion.EndReason.OTHER,
            end_reason_note="Lý do nội bộ bí mật",
        )
        self.add_promo(fish, "150000", datetime.date(2026, 12, 21), datetime.date(2026, 12, 21))

        with mock.patch("django.utils.timezone.now", return_value=vn_dt(2026, 12, 21, 9, 0, 0)):
            cat_resp = self.client.get("/api/shop/catalog/")
            det_resp = self.client.get("/api/shop/catalog/CA-THU/")

        self.assertEqual(cat_resp.status_code, 200)
        self.assertEqual(det_resp.status_code, 200)

        cat_body = cat_resp.json()
        det_body = det_resp.json()
        self.assertEqual(set(cat_body), EXPECTED_ROOT_KEYS)
        for row in cat_body["items"]:
            self.assertEqual(set(row), EXPECTED_ITEM_KEYS_C_BE)
            self.assertEqual(set(row["group"]), EXPECTED_GROUP_REF_KEYS)
        self.assertEqual(set(det_body), EXPECTED_ITEM_KEYS_C_BE | EXPECTED_DETAIL_EXTRA_KEYS)

        forbidden = FORBIDDEN_KEYS | PROMOTION_INTERNAL_FORBIDDEN_KEYS
        for resp in (cat_resp, det_resp):
            data = resp.json()
            self.assertEqual(forbidden & set(all_keys(data)), set())
            raw = resp.content.decode()
            for secret in (
                "161234",
                "Đầu mối Cảng Giả",
                "creator_internal_secret",
                "Lý do nội bộ bí mật",
                "below_cost_warning",
            ):
                self.assertNotIn(secret, raw)
            for batch in Batch.objects.all():
                self.assertNotIn(batch.batch_id, raw)
