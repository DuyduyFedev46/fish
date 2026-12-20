"""
CR-2 & CR-4 (hồi quy BE) — Cây danh mục công khai trên Shop (`GET /api/shop/catalog/`, `GET /api/shop/catalog/<code/>`).
Kiểm CR-2-AC1, AC2, AC4, AC5, AC8, AC9, AC10, AC13, dữ liệu cũ 3 cấp/vòng/chữ bẩn, và hồi quy CR-4. Dữ liệu giả.
"""
import datetime
from decimal import Decimal
import json
import re

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.catalog.models import BundleLine, Item, ItemGroup, ItemPrice, PriceList
from apps.inventory.batches import services as batch_services
from apps.inventory.models import Batch, Warehouse
from apps.purchasing.models import Supplier
from apps.sales.models import Customer, SalesOrder

from .test_shop_catalog import FORBIDDEN_KEYS, all_keys

EXPECTED_PUBLIC_GROUP_KEYS = {
    "slug",
    "name",
    "parent_slug",
    "sort_order",
    "description",
    "item_count",
}
EXPECTED_PUBLIC_ITEM_KEYS = {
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
EXPECTED_ITEM_GROUP_REF_KEYS = {"slug", "name", "parent_slug"}
PII_KEYS = {"phone", "customer", "customer_name", "delivery_address", "recipient_name"}


class ShopCategoryTreeTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.today = timezone.localdate()
        self.price_list = PriceList.objects.create(name="Bán lẻ", is_default=True)
        self.supplier = Supplier.objects.create(name="Đầu mối Giả Cảng")
        self.warehouse = Warehouse.objects.create(name="Kho Lạnh Giả")

        self.fresh_desc = "Hải sản tươi, chưa cấp đông, giữ lạnh từ lúc về vựa tới khi giao."
        self.fresh = ItemGroup.objects.create(
            name="Tươi sống",
            sort_order=1,
            description=self.fresh_desc,
        )
        self.frozen = ItemGroup.objects.create(
            name="Cấp đông",
            sort_order=2,
            description="Cấp đông nhanh giữ độ ngọt.",
        )
        self.marinated = ItemGroup.objects.create(
            name="Ngâm tương",
            sort_order=3,
            description="Các món ngâm tương do Cá Về tự làm sẽ mở bán sớm. Hiện chưa nhận đặt.",
        )
        self.combo_group = ItemGroup.objects.create(name="Combo", parent=self.fresh, sort_order=1)
        self.fish_group = ItemGroup.objects.create(name="Cá", parent=self.fresh, sort_order=2)
        self.seafood_group = ItemGroup.objects.create(name="Hải sản", parent=self.fresh, sort_order=3)
        self.legacy_shrimp = ItemGroup.objects.create(name="Tôm", sort_order=0)

    def make_item(
        self,
        code,
        *,
        group,
        name=None,
        price="180000",
        kg="6",
        item_type=Item.ItemType.SIMPLE,
        active=True,
    ):
        item = Item.objects.create(
            code=code,
            name=name or code,
            item_group=group,
            item_type=item_type,
            is_active=active,
        )
        if price is not None:
            ItemPrice.objects.create(
                price_list=self.price_list,
                item=item,
                rate=Decimal(price),
                valid_from=self.today - datetime.timedelta(days=5),
            )
        if kg is not None and item_type == Item.ItemType.SIMPLE:
            batch = batch_services.create_batch(
                item=item,
                supplier=self.supplier,
                warehouse=self.warehouse,
                received_date=self.today,
                qty=Decimal(str(kg)),
                purchase_rate=Decimal("91234"),
            )
            batch_services.publish_batch(batch=batch, actor=None)
        return item

    def make_bundle(self, code, *, group, component, qty="0.5", price="350000", name=None):
        bundle = self.make_item(
            code,
            group=group,
            name=name or code,
            price=price,
            kg=None,
            item_type=Item.ItemType.BUNDLE,
        )
        BundleLine.objects.create(bundle=bundle, component=component, qty_per_bundle=Decimal(str(qty)))
        return bundle

    def populate_standard_catalog(self):
        self.make_item("CA-THU", group=self.fish_group, name="Cá thu", price="200000")
        self.make_item("TOM-SU-1", group=self.seafood_group, name="Tôm sú", price="260000")
        self.make_item("MUC-ONG", group=self.seafood_group, name="Mực ống", price="240000")
        self.make_item("BACH-TUOC", group=self.seafood_group, name="Bạch tuộc", price="210000")
        self.make_item("GHE-XANH", group=self.seafood_group, name="Ghẹ xanh", price="320000")
        self.make_item("CA-HOI-NU", group=self.frozen, name="Cá hồi Na Uy", price="420000")

    def get_catalog(self):
        resp = self.client.get("/api/shop/catalog/")
        self.assertEqual(resp.status_code, 200, resp.content)
        return resp.json()

    def test_cr2_ac1_ac2_tree_order_parent_slug_and_descriptions(self):
        """CR-2-AC1, AC2 (BR-DM-34, 35, 36): nhóm cấp 1 theo sort_order, con theo sau cha, kèm mô tả mục."""
        self.populate_standard_catalog()
        body = self.get_catalog()

        # Tươi sống (sort_order=1) đứng trước Cấp đông (sort_order=2) dù chữ C đứng trước chữ T.
        # Combo, Ngâm tương, Tôm đang rỗng nên không có mặt.
        self.assertEqual(
            body["groups"],
            [
                {
                    "slug": "tuoi-song",
                    "name": "Tươi sống",
                    "parent_slug": None,
                    "sort_order": 1,
                    "description": self.fresh_desc,
                    "item_count": 5,
                },
                {
                    "slug": "ca",
                    "name": "Cá",
                    "parent_slug": "tuoi-song",
                    "sort_order": 2,
                    "description": "",
                    "item_count": 1,
                },
                {
                    "slug": "hai-san",
                    "name": "Hải sản",
                    "parent_slug": "tuoi-song",
                    "sort_order": 3,
                    "description": "",
                    "item_count": 4,
                },
                {
                    "slug": "cap-dong",
                    "name": "Cấp đông",
                    "parent_slug": None,
                    "sort_order": 2,
                    "description": "Cấp đông nhanh giữ độ ngọt.",
                    "item_count": 1,
                },
            ],
        )

        # Món xếp theo vị trí nhóm trong `groups`, rồi theo `item_code`
        self.assertEqual(
            [row["item_code"] for row in body["items"]],
            ["CA-THU", "BACH-TUOC", "GHE-XANH", "MUC-ONG", "TOM-SU-1", "CA-HOI-NU"],
        )
        items_by_code = {row["item_code"]: row for row in body["items"]}
        self.assertEqual(
            items_by_code["CA-THU"]["group"],
            {"slug": "ca", "name": "Cá", "parent_slug": "tuoi-song"},
        )
        self.assertEqual(
            items_by_code["CA-HOI-NU"]["group"],
            {"slug": "cap-dong", "name": "Cấp đông", "parent_slug": None},
        )

        detail = self.client.get("/api/shop/catalog/CA-THU/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(
            detail.json()["group"],
            {"slug": "ca", "name": "Cá", "parent_slug": "tuoi-song"},
        )

    def test_cr2_ac4_parent_item_count_sums_direct_and_child_items(self):
        """CR-2-AC4 (BR-DM-35): item_count của mục cha = món gắn thẳng vào cha + mọi mục con (1 + 4 + 1 = 6)."""
        self.populate_standard_catalog()
        self.make_item("HAU-TUOI", group=self.fresh, name="Hàu sữa tươi", price="95000")

        body = self.get_catalog()
        counts = {g["slug"]: g["item_count"] for g in body["groups"]}
        self.assertEqual(counts["tuoi-song"], 6)
        self.assertEqual(counts["ca"], 1)
        self.assertEqual(counts["hai-san"], 4)
        self.assertEqual(counts["cap-dong"], 1)

        # Món gắn thẳng vào Tươi sống đứng ở vị trí nhóm `tuoi-song` (đầu danh sách), parent_slug = None
        self.assertEqual(body["items"][0]["item_code"], "HAU-TUOI")
        self.assertEqual(
            body["items"][0]["group"],
            {"slug": "tuoi-song", "name": "Tươi sống", "parent_slug": None},
        )

    def test_cr2_ac5_empty_child_and_empty_root_groups_omitted(self):
        """CR-2-AC5 (SHOP-2-01): nhóm con rỗng và nhóm cấp 1 rỗng (hoặc chỉ có món ẩn/chưa giá) không trả về."""
        self.populate_standard_catalog()
        self.make_item("CB-OFF", group=self.combo_group, active=False)
        self.make_item("HU-NOPRICE", group=self.marinated, price=None)

        slugs = [g["slug"] for g in self.get_catalog()["groups"]]
        self.assertNotIn("combo", slugs)
        self.assertNotIn("ngam-tuong", slugs)
        self.assertNotIn("tom", slugs)

    def test_cr2_ac8_out_of_stock_item_reports_only_three_stock_levels_without_kg(self):
        """CR-2-AC8 (BR-BH-23): món hết hàng trả stock_level = out; chỉ 3 mức tồn, không lộ số kg."""
        self.make_item("HS-IN", group=self.seafood_group, kg="7.25")
        self.make_item("HS-LOW", group=self.seafood_group, kg="2.25")
        self.make_item("HS-OUT", group=self.seafood_group, kg=None)

        resp = self.client.get("/api/shop/catalog/")
        body = resp.json()
        levels = {row["item_code"]: row["stock_level"] for row in body["items"]}
        self.assertEqual(levels, {"HS-IN": "in", "HS-LOW": "low", "HS-OUT": "out"})
        raw = resp.content.decode()
        for qty_str in ("7.25", "7.250", "2.25", "2.250"):
            self.assertIsNone(re.search(rf"(?<![\d.]){re.escape(qty_str)}(?![\d])", raw), qty_str)

    def test_cr2_ac9_exact_group_and_item_keys_and_no_cost_or_batch_leak(self):
        """CR-2-AC9 (bất biến 1, BR-BH-01): groups[] đúng 6 khoá, item.group đúng 3 khoá, không rò giá vốn/lô."""
        self.populate_standard_catalog()
        resp = self.client.get("/api/shop/catalog/")
        body = resp.json()
        self.assertEqual(set(body), {"groups", "hot_deal_count", "items"})
        self.assertTrue(body["groups"])
        self.assertTrue(body["items"])

        for group_row in body["groups"]:
            self.assertEqual(set(group_row), EXPECTED_PUBLIC_GROUP_KEYS)
        for item_row in body["items"]:
            self.assertEqual(set(item_row), EXPECTED_PUBLIC_ITEM_KEYS)
            self.assertEqual(set(item_row["group"]), EXPECTED_ITEM_GROUP_REF_KEYS)

        self.assertEqual(FORBIDDEN_KEYS & set(all_keys(body)), set())
        raw = resp.content.decode()
        self.assertNotIn("91234", raw)
        self.assertNotIn("Đầu mối Giả Cảng", raw)
        for batch in Batch.objects.all():
            self.assertNotIn(batch.batch_id, raw)
            self.assertNotIn(batch.expiry_date.isoformat(), raw)
            self.assertNotIn(batch.received_date.isoformat(), raw)

    def test_cr2_ac10_non_get_methods_return_405_and_leave_data_unchanged(self):
        """CR-2-AC10: khách không đăng nhập gọi POST/PUT/PATCH/DELETE nhận 405, dữ liệu không đổi."""
        self.populate_standard_catalog()
        counts_before = (ItemGroup.objects.count(), Item.objects.count())
        for method in ("post", "put", "patch", "delete"):
            resp = getattr(self.client, method)("/api/shop/catalog/", {"name": "Thử ghi"}, format="json")
            self.assertEqual(resp.status_code, 405, method)
        self.assertEqual((ItemGroup.objects.count(), Item.objects.count()), counts_before)

    def test_cr2_ac13_catalog_never_contains_customer_personal_data(self):
        """CR-2-AC13 (bất biến 9): phản hồi catalog không chứa tên, SĐT, địa chỉ khách nào."""
        self.populate_standard_catalog()
        customer = Customer.objects.create(
            phone="0900000888",
            name="Trần Thị Khách Giả",
            default_address="88 Đường Bến Cá Giả",
        )
        SalesOrder.objects.create(
            code="SO-TEST-PII",
            customer=customer,
            status=SalesOrder.Status.BOOKED,
            phone="0900000888",
            delivery_address="88 Đường Bến Cá Giả",
            total_amount=Decimal("200000"),
        )

        resp = self.client.get("/api/shop/catalog/")
        body = resp.json()
        self.assertEqual(PII_KEYS & set(all_keys(body)), set())
        blob = json.dumps(body, ensure_ascii=False)
        for pii in ("0900000888", "Trần Thị Khách Giả", "88 Đường Bến Cá Giả"):
            self.assertNotIn(pii, blob)

    def test_legacy_three_level_and_cycle_groups_and_unsafe_description_return_200(self):
        """02b §3.1 & §11: dữ liệu cũ 3 cấp gom về tổ tiên cấp 1; vòng cũ coi là cấp 1; mô tả bẩn bị che."""
        # 1) Dữ liệu cũ 3 cấp tạo trực tiếp qua ORM: Tươi sống -> Cá -> Cá biển sâu
        deep_group = ItemGroup.objects.create(name="Cá biển sâu", parent=self.fish_group, sort_order=5)
        self.make_item("CA-HO", group=deep_group, name="Cá hố")

        # 2) Dữ liệu cũ có vòng A <-> B và C -> A
        cycle_a = ItemGroup.objects.create(name="Vòng A", sort_order=10)
        cycle_b = ItemGroup.objects.create(name="Vòng B", parent=cycle_a, sort_order=11)
        ItemGroup.objects.filter(pk=cycle_a.pk).update(parent=cycle_b)
        cycle_tail = ItemGroup.objects.create(name="Đuôi vòng", parent=cycle_a, sort_order=12)
        self.make_item("MON-VONG-A", group=cycle_a)
        self.make_item("MON-DUOI", group=cycle_tail)

        # 3) Mô tả nhóm cũ chưa qua kiểm chữ công khai / L9
        ItemGroup.objects.filter(pk=self.frozen.pk).update(description="Gọi 0900000777 xả kho")
        self.make_item("CA-HOI-NU", group=self.frozen)

        body = self.get_catalog()
        groups_by_slug = {g["slug"]: g for g in body["groups"]}

        # Nhóm cấp 3 gom thẳng về tổ tiên cấp 1 `tuoi-song`
        self.assertEqual(groups_by_slug["ca-bien-sau"]["parent_slug"], "tuoi-song")
        self.assertEqual(groups_by_slug["tuoi-song"]["item_count"], 1)

        # Nhóm dính vòng được coi là cấp 1 (parent_slug = None), không treo
        self.assertIsNone(groups_by_slug["vong-a"]["parent_slug"])
        self.assertIsNone(groups_by_slug["duoi-vong"]["parent_slug"])

        # Mô tả vi phạm bị che thành chuỗi rỗng
        self.assertEqual(groups_by_slug["cap-dong"]["description"], "")
        self.assertNotIn("0900000777", json.dumps(body, ensure_ascii=False))

        # Chi tiết món ở nhóm cấp 3 và nhóm vòng cũng khớp parent_slug và trả 200
        self.assertEqual(
            self.client.get("/api/shop/catalog/CA-HO/").json()["group"]["parent_slug"],
            "tuoi-song",
        )
        self.assertIsNone(
            self.client.get("/api/shop/catalog/MON-VONG-A/").json()["group"]["parent_slug"]
        )
        self.assertIsNone(
            self.client.get("/api/shop/catalog/MON-DUOI/").json()["group"]["parent_slug"]
        )

    def test_cr4_regression_bundle_in_marinated_group_keeps_own_group_slug_separate_from_combo(self):
        """CR-4 (02b §11, 02c): hũ BUNDLE ở Ngâm tương giữ group.slug = ngam-tuong, tách biệt nhóm combo."""
        salmon = self.make_item("CA-HOI-NL", group=self.frozen, name="Cá hồi phi lê", price="420000")
        fish = self.make_item("CA-THU", group=self.fish_group, name="Cá thu", price="200000")

        self.make_bundle("COMBO-LAU", group=self.combo_group, component=fish, price="390000")
        self.make_bundle("COMBO-NUONG", group=self.combo_group, component=fish, price="410000")
        self.make_bundle("HU-CA-HOI", group=self.marinated, component=salmon, price="250000")

        body = self.get_catalog()
        groups_by_slug = {g["slug"]: g for g in body["groups"]}
        self.assertEqual(groups_by_slug["combo"]["parent_slug"], "tuoi-song")
        self.assertEqual(groups_by_slug["combo"]["item_count"], 2)
        self.assertIsNone(groups_by_slug["ngam-tuong"]["parent_slug"])
        self.assertEqual(groups_by_slug["ngam-tuong"]["item_count"], 1)

        items_by_code = {row["item_code"]: row for row in body["items"]}
        self.assertEqual(
            items_by_code["COMBO-LAU"]["group"],
            {"slug": "combo", "name": "Combo", "parent_slug": "tuoi-song"},
        )
        self.assertEqual(
            items_by_code["COMBO-NUONG"]["group"],
            {"slug": "combo", "name": "Combo", "parent_slug": "tuoi-song"},
        )
        self.assertEqual(
            items_by_code["HU-CA-HOI"]["group"],
            {"slug": "ngam-tuong", "name": "Ngâm tương", "parent_slug": None},
        )
