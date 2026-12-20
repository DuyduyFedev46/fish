"""
Kiểm cảnh báo dưới giá vốn theo quyền `inventory.view_costprice` cho CR-6 AC1…AC6
(BR-DM-42, bất biến 1; 02b §3.6, §8 R1, §11). Chỉ dùng dữ liệu giả.
"""
import datetime
import json
from decimal import Decimal
from unittest import mock

from django.test import TestCase

from apps.accounts import roles
from apps.accounts.models import AuditLog
from apps.catalog.models import BundleLine, Item, ItemGroup, ItemPrice, PriceList
from apps.common.cost_keys import COST_KEYS
from apps.common.tests.fixtures import client_for, make_user
from apps.inventory.batches import services as batch_services
from apps.inventory.models import Batch, Warehouse
from apps.purchasing.models import Supplier

URL = "/api/catalog/item-promotions/"
PREVIEW_URL = "/api/catalog/item-promotions/preview/"
SHOP_CATALOG_URL = "/api/shop/catalog/"

NOW_DEC_21 = datetime.datetime(2026, 12, 21, 2, 0, 0, tzinfo=datetime.timezone.utc)
COST_SENTINEL = "160000"


def _walk_keys(data):
    found = set()
    if isinstance(data, dict):
        for k, v in data.items():
            found.add(k)
            found |= _walk_keys(v)
    elif isinstance(data, list):
        for v in data:
            found |= _walk_keys(v)
    return found


class PromotionCostWarningTests(TestCase):
    def setUp(self):
        self.owner = make_user("owner_cr6", roles.OWNER)
        # Quản lý được gán quyền đặt/sửa/xem kỳ khuyến mãi nhưng KHÔNG có `inventory.view_costprice`.
        self.manager_writer = make_user(
            "manager_writer_cr6",
            roles.MANAGER,
            perms=("catalog.add_itempromotion", "catalog.change_itempromotion"),
        )
        self.manager_reader = make_user("manager_reader_cr6", roles.MANAGER)

        self.group = ItemGroup.objects.create(name="Cá")
        self.item = Item.objects.create(code="CA-THU", name="Cá thu", item_group=self.group)
        self.price_list = PriceList.objects.create(name="Bán lẻ", is_default=True)
        ItemPrice.objects.create(
            price_list=self.price_list,
            item=self.item,
            rate=Decimal("200000"),
            valid_from=datetime.date(2026, 12, 1),
        )
        self.supplier = Supplier.objects.create(name="Đầu mối Giả")
        self.warehouse = Warehouse.objects.create(name="Kho Chính Giả")

    def _create_selling_batch(self, item, *, qty, cost, expiry_date=None, status=Batch.Status.SELLING):
        batch = batch_services.create_batch(
            item=item,
            supplier=self.supplier,
            warehouse=self.warehouse,
            received_date=datetime.date(2026, 12, 15),
            qty=Decimal(qty),
            purchase_rate=Decimal(cost),
        )
        updates = {"status": status, "landed_unit_cost": Decimal(cost)}
        if expiry_date is not None:
            updates["expiry_date"] = expiry_date
        Batch.objects.filter(pk=batch.pk).update(**updates)
        batch.refresh_from_db()
        return batch

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr6_ac1_ac2_owner_sees_below_cost_warning_weighted_by_sellable_qty(self, _mock_now):
        # 2 lô đang bán: 10 kg × 150.000 + 10 kg × 170.000 -> bình quân gia quyền = 160.000 đ/kg
        self._create_selling_batch(self.item, qty="10", cost="150000")
        self._create_selling_batch(self.item, qty="10", cost="170000")

        # AC1: 150.000 < 160.000 -> below_cost_warning = True, vẫn lưu 201
        below = client_for(self.owner).post(
            URL,
            {
                "item": self.item.pk,
                "sale_price": "150000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-21",
            },
            format="json",
        )
        self.assertEqual(below.status_code, 201, below.content)
        self.assertIs(below.json()["below_cost_warning"], True)
        # Không trả con số giá vốn 160000 ở bất kỳ khoá nào, kể cả với Chủ
        self.assertNotIn(COST_SENTINEL, below.content.decode())
        self.assertEqual(_walk_keys(below.json()) & COST_KEYS, set())

        # Bằng đúng giá vốn bình quân (160.000) -> không thấp hơn -> False
        equal_preview = client_for(self.owner).post(
            PREVIEW_URL,
            {
                "item": self.item.pk,
                "sale_price": "160000",
                "start_date": "2026-12-23",
                "end_date": "2026-12-23",
            },
            format="json",
        )
        self.assertEqual(equal_preview.status_code, 200, equal_preview.content)
        self.assertIs(equal_preview.json()["below_cost_warning"], False)

        # AC2: 170.000 > 160.000 -> below_cost_warning = False
        above = client_for(self.owner).post(
            URL,
            {
                "item": self.item.pk,
                "sale_price": "170000",
                "start_date": "2026-12-24",
                "end_date": "2026-12-25",
            },
            format="json",
        )
        self.assertEqual(above.status_code, 201, above.content)
        self.assertIs(above.json()["below_cost_warning"], False)

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr6_ac3_ac4_non_cost_user_never_receives_below_cost_warning_key_or_oracle(self, _mock_now):
        self._create_selling_batch(self.item, qty="20", cost=COST_SENTINEL)

        owner_preview = client_for(self.owner).post(
            PREVIEW_URL,
            {
                "item": self.item.pk,
                "sale_price": "150000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-21",
            },
            format="json",
        )
        owner_keys = set(owner_preview.json())
        self.assertIn("below_cost_warning", owner_keys)

        # AC4: thử nhiều mức giá dưới / bằng / trên giá vốn -> cùng tập khoá, cùng mã 200/201, khác Chủ đúng 1 khoá
        seen_key_sets = []
        for idx, candidate_price in enumerate(("120000", "150000", "160000", "175000"), start=1):
            day = f"2026-12-{20 + idx:02d}"
            preview_resp = client_for(self.manager_writer).post(
                PREVIEW_URL,
                {
                    "item": self.item.pk,
                    "sale_price": candidate_price,
                    "start_date": day,
                    "end_date": day,
                },
                format="json",
            )
            self.assertEqual(preview_resp.status_code, 200, preview_resp.content)
            p_keys = set(preview_resp.json())
            self.assertNotIn("below_cost_warning", p_keys)
            self.assertEqual(owner_keys - p_keys, {"below_cost_warning"})
            self.assertEqual(p_keys - owner_keys, set())
            seen_key_sets.append(p_keys)

            create_resp = client_for(self.manager_writer).post(
                URL,
                {
                    "item": self.item.pk,
                    "sale_price": candidate_price,
                    "start_date": day,
                    "end_date": day,
                },
                format="json",
            )
            self.assertEqual(create_resp.status_code, 201, create_resp.content)
            c_keys = set(create_resp.json())
            self.assertEqual(c_keys, p_keys)
            if candidate_price != COST_SENTINEL:
                self.assertNotIn(COST_SENTINEL, create_resp.content.decode())

        self.assertTrue(all(ks == seen_key_sets[0] for ks in seen_key_sets))

        # AC3: xem chi tiết và lịch sử bằng Quản lý cũng không có khoá `below_cost_warning`
        list_resp = client_for(self.manager_reader).get(URL, {"item": self.item.pk})
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(len(list_resp.json()["results"]), 4)
        for row in list_resp.json()["results"]:
            self.assertNotIn("below_cost_warning", row)
            self.assertEqual(owner_keys - set(row), {"below_cost_warning"})
        first_id = list_resp.json()["results"][0]["id"]
        detail_resp = client_for(self.manager_reader).get(f"{URL}{first_id}/")
        self.assertEqual(detail_resp.status_code, 200)
        self.assertNotIn("below_cost_warning", detail_resp.json())

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr6_ac5_no_sellable_batches_or_expired_batches_ignored(self, _mock_now):
        # Không có lô nào -> False
        no_batch_resp = client_for(self.owner).post(
            PREVIEW_URL,
            {
                "item": self.item.pk,
                "sale_price": "150000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-21",
            },
            format="json",
        )
        self.assertEqual(no_batch_resp.status_code, 200, no_batch_resp.content)
        self.assertIs(no_batch_resp.json()["below_cost_warning"], False)

        # Lô DRAFT, EXPIRED, hoặc lô SELLING nhưng hạn dùng đã qua ngày hôm qua (20/12) đều KHÔNG tính vào giá vốn bình quân
        self._create_selling_batch(self.item, qty="50", cost="190000", status=Batch.Status.DRAFT)
        self._create_selling_batch(self.item, qty="50", cost="190000", status=Batch.Status.EXPIRED)
        self._create_selling_batch(
            self.item,
            qty="50",
            cost="190000",
            status=Batch.Status.SELLING,
            expiry_date=datetime.date(2026, 12, 20),
        )
        ignored_resp = client_for(self.owner).post(
            PREVIEW_URL,
            {
                "item": self.item.pk,
                "sale_price": "150000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-21",
            },
            format="json",
        )
        self.assertEqual(ignored_resp.status_code, 200)
        self.assertIs(ignored_resp.json()["below_cost_warning"], False)

        # Thêm 1 lô NEAR_EXPIRY còn hạn (21/12) giá vốn 140.000 -> bình quân = 140.000 -> giá 150.000 không dưới giá vốn
        self._create_selling_batch(
            self.item,
            qty="10",
            cost="140000",
            status=Batch.Status.NEAR_EXPIRY,
            expiry_date=datetime.date(2026, 12, 21),
        )
        valid_batch_resp = client_for(self.owner).post(
            PREVIEW_URL,
            {
                "item": self.item.pk,
                "sale_price": "150000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-21",
            },
            format="json",
        )
        self.assertEqual(valid_batch_resp.status_code, 200)
        self.assertIs(valid_batch_resp.json()["below_cost_warning"], False)

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr6_combo_cost_warning_sums_component_weighted_costs(self, _mock_now):
        shrimp = Item.objects.create(code="TOM-SU", name="Tôm sú", item_group=self.group)
        combo = Item.objects.create(
            code="CB-HAI-SAN",
            name="Combo hải sản",
            item_group=self.group,
            item_type=Item.ItemType.BUNDLE,
        )
        # Combo = 1.5 kg Cá thu (160.000/kg) + 0.5 kg Tôm sú (200.000/kg) = 240.000 + 100.000 = 340.000 đ
        BundleLine.objects.create(bundle=combo, component=self.item, qty_per_bundle=Decimal("1.500"))
        BundleLine.objects.create(bundle=combo, component=shrimp, qty_per_bundle=Decimal("0.500"))
        ItemPrice.objects.create(
            price_list=self.price_list,
            item=combo,
            rate=Decimal("450000"),
            valid_from=datetime.date(2026, 12, 1),
        )
        self._create_selling_batch(self.item, qty="10", cost="160000")

        # Tôm sú chưa có lô bán được -> chưa đủ lô thành phần -> False
        partial_resp = client_for(self.owner).post(
            PREVIEW_URL,
            {
                "item": combo.pk,
                "sale_price": "300000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-21",
            },
            format="json",
        )
        self.assertEqual(partial_resp.status_code, 200)
        self.assertIs(partial_resp.json()["below_cost_warning"], False)

        # Thêm lô Tôm sú 200.000/kg -> tổng giá vốn combo = 340.000
        self._create_selling_batch(shrimp, qty="10", cost="200000")
        below_combo = client_for(self.owner).post(
            PREVIEW_URL,
            {
                "item": combo.pk,
                "sale_price": "330000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-21",
            },
            format="json",
        )
        self.assertEqual(below_combo.status_code, 200)
        self.assertIs(below_combo.json()["below_cost_warning"], True)

        above_combo = client_for(self.owner).post(
            PREVIEW_URL,
            {
                "item": combo.pk,
                "sale_price": "340000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-21",
            },
            format="json",
        )
        self.assertEqual(above_combo.status_code, 200)
        self.assertIs(above_combo.json()["below_cost_warning"], False)

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr6_ac6_never_leaks_cost_or_warning_to_audit_log_or_shop_catalog(self, _mock_now):
        self._create_selling_batch(self.item, qty="10", cost=COST_SENTINEL)
        # Đặt AuditLog trước khi tạo kỳ khuyến mãi để chỉ soát dòng AuditLog của kỳ khuyến mãi & API Shop
        AuditLog.objects.all().delete()

        resp = client_for(self.owner).post(
            URL,
            {
                "item": self.item.pk,
                "sale_price": "150000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-21",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 201, resp.content)
        self.assertIs(resp.json()["below_cost_warning"], True)

        audit_blob = json.dumps(
            list(AuditLog.objects.values("action", "changes", "note", "object_repr")),
            ensure_ascii=False,
            default=str,
        )
        self.assertNotIn(COST_SENTINEL, audit_blob)
        self.assertNotIn("below_cost_warning", audit_blob)

        shop_resp = client_for(None).get(SHOP_CATALOG_URL)
        self.assertEqual(shop_resp.status_code, 200, shop_resp.content)
        shop_text = shop_resp.content.decode()
        self.assertNotIn(COST_SENTINEL, shop_text)
        self.assertNotIn("below_cost_warning", shop_text)
