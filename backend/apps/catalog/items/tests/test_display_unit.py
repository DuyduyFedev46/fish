"""
CR-10 (BR-DM-43, BR-DM-06, BR-DM-25, BR-BH-07, BR-BH-22, BR-PQ; 02b §3.1, §3.7, §3.8, §7.2, §8 R6, §9 TL-9) —
Đơn vị hiển thị cho combo ("hũ" cho hũ ngâm tương, mặc định "combo"), đóng băng đơn vị trên dòng đơn Shop & ERP,
luật số lượng số nguyên từ 1, trừ kho thành phần SIMPLE theo kg FEFO, và phân quyền ERP. Toàn bộ dữ liệu là giả.
"""
import datetime
import json
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts import roles
from apps.accounts.models import AuditLog
from apps.catalog.items import services as item_services
from apps.catalog.models import BundleLine, Item, ItemGroup, ItemPrice, PriceList
from apps.common.tests.fixtures import client_for, make_user
from apps.inventory.batches import services as batch_services
from apps.inventory.models import Batch, StockLedgerEntry, Warehouse
from apps.purchasing.models import Supplier
from apps.sales.models import SalesInvoiceLineBatch, SalesOrder, SalesOrderLineBatch
from apps.sales.payments import services as payment_services

FAKE_PHONE = "0900000610"
FAKE_NAME = "Trần Minh Khách Giả"
FAKE_ADDRESS = "15 Đường Bến Cảng Giả, Phan Thiết"
ITEMS_URL = "/api/catalog/items/"
SHOP_CATALOG_URL = "/api/shop/catalog/"
SHOP_ORDERS_URL = "/api/shop/orders/"
SHOP_LOOKUP_URL = "/api/shop/orders/lookup/"
DISPLAY_UNIT_ERROR = "Đơn vị hiển thị 1 tới 10 chữ, chỉ cho combo."


@override_settings(SHOP_MAX_OPEN_ORDERS_PER_PHONE=50, SHOP_MAX_OPEN_ORDERS_PER_IP=50)
class DisplayUnitTests(TestCase):
    def setUp(self):
        cache.clear()
        self.today = timezone.localdate()
        self.price_list = PriceList.objects.create(name="Bán lẻ", is_default=True)
        self.supplier = Supplier.objects.create(name="Đầu mối Giả Ngâm Tương")
        self.warehouse = Warehouse.objects.create(name="Kho Lạnh Giả")

        self.fresh_group = ItemGroup.objects.create(name="Tươi sống", sort_order=1)
        self.combo_group = ItemGroup.objects.create(name="Combo", parent=self.fresh_group, sort_order=1)
        self.fish_group = ItemGroup.objects.create(name="Cá", parent=self.fresh_group, sort_order=2)
        self.marinated_group = ItemGroup.objects.create(name="Ngâm tương", sort_order=3)

        self.owner = make_user("owner_cr10", roles.OWNER)
        self.manager = make_user("manager_cr10", roles.MANAGER)
        self.warehouse_staff = make_user("warehouse_cr10", roles.WAREHOUSE_STAFF)
        self.delivery_staff = make_user("delivery_cr10", roles.DELIVERY_STAFF)
        self.customer_service = make_user("cs_cr10", roles.CUSTOMER_SERVICE)
        self.no_group = get_user_model().objects.create_user("nogroup_cr10", password="x")

        # Thành phẩm SIMPLE nhập lô theo kg, không đặt giá niêm yết riêng (CR-10-AC1, AC5).
        self.salmon_prepared = Item.objects.create(
            code="CA-HOI-NT",
            name="Cá hồi ngâm tương",
            item_group=self.marinated_group,
            item_type=Item.ItemType.SIMPLE,
        )
        self.jar_item = Item.objects.create(
            code="HU-CA-HOI",
            name="Hũ cá hồi ngâm tương 500 g",
            item_group=self.marinated_group,
            item_type=Item.ItemType.BUNDLE,
        )
        BundleLine.objects.create(
            bundle=self.jar_item,
            component=self.salmon_prepared,
            qty_per_bundle=Decimal("0.500"),
        )
        self.add_list_price(self.jar_item, "180000")

        self.fish_item = Item.objects.create(
            code="CA-THU",
            name="Cá thu",
            item_group=self.fish_group,
            item_type=Item.ItemType.SIMPLE,
        )
        self.add_list_price(self.fish_item, "200000")

        self.hotpot_combo = Item.objects.create(
            code="COMBO-LAU",
            name="Combo lẩu hải sản",
            item_group=self.combo_group,
            item_type=Item.ItemType.BUNDLE,
        )
        BundleLine.objects.create(
            bundle=self.hotpot_combo,
            component=self.fish_item,
            qty_per_bundle=Decimal("1.000"),
        )
        self.add_list_price(self.hotpot_combo, "390000")

    def tearDown(self):
        cache.clear()

    def add_list_price(self, item, rate):
        return ItemPrice.objects.create(
            price_list=self.price_list,
            item=item,
            rate=Decimal(str(rate)),
            valid_from=self.today - datetime.timedelta(days=10),
        )

    def add_published_batch(self, item, qty, *, purchase_rate="120000", received_offset=0, expiry_offset=30):
        received = self.today + datetime.timedelta(days=received_offset)
        batch = batch_services.create_batch(
            item=item,
            supplier=self.supplier,
            warehouse=self.warehouse,
            received_date=received,
            qty=Decimal(str(qty)),
            purchase_rate=Decimal(str(purchase_rate)),
        )
        batch_services.publish_batch(batch=batch, actor=None)
        Batch.objects.filter(pk=batch.pk).update(expiry_date=self.today + datetime.timedelta(days=expiry_offset))
        batch.refresh_from_db()
        return batch

    def patch_item(self, user, item, payload):
        return client_for(user).patch(f"{ITEMS_URL}{item.pk}/", payload, format="json")

    def post_shop_order(self, line_items):
        body = {
            "customer": {"phone": FAKE_PHONE, "name": FAKE_NAME},
            "delivery_address": FAKE_ADDRESS,
            "phone": FAKE_PHONE,
            "items": line_items,
        }
        return APIClient().post(SHOP_ORDERS_URL, body, format="json")

    def test_cr10_ac1_owner_sets_bundle_display_unit_and_other_bundles_keep_combo(self):
        """CR-10-AC1 (BR-DM-43): Chủ đặt display_unit='hũ' cho BUNDLE; Shop trả unit='hũ', combo khác vẫn 'combo', SIMPLE vẫn 'kg'."""
        self.add_published_batch(self.salmon_prepared, "3")
        self.add_published_batch(self.fish_item, "5")

        # Chấp nhận cả khoảng trắng đầu/cuối và dạng Unicode tổ hợp NFD, chuẩn hoá về NFC 'hũ'.
        resp = self.patch_item(self.owner, self.jar_item, {"display_unit": "  hu\u0303  "})
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp.json()["display_unit"], "hũ")

        self.jar_item.refresh_from_db()
        self.assertEqual(self.jar_item.display_unit, "hũ")
        self.assertEqual(item_services.sale_unit(self.jar_item), "hũ")
        self.assertEqual(item_services.sale_unit(self.hotpot_combo), "combo")
        self.assertEqual(item_services.sale_unit(self.fish_item), "kg")

        audit = AuditLog.objects.get(action="update_item", object_id=str(self.jar_item.pk))
        self.assertIn("display_unit", audit.changes["fields"])

        guest = APIClient()
        catalog_resp = guest.get(SHOP_CATALOG_URL)
        self.assertEqual(catalog_resp.status_code, 200, catalog_resp.content)
        by_code = {row["item_code"]: row for row in catalog_resp.json()["items"]}
        self.assertEqual(by_code["HU-CA-HOI"]["unit"], "hũ")
        self.assertEqual(by_code["COMBO-LAU"]["unit"], "combo")
        self.assertEqual(by_code["CA-THU"]["unit"], "kg")

        detail_resp = guest.get(f"{SHOP_CATALOG_URL}HU-CA-HOI/")
        self.assertEqual(detail_resp.status_code, 200, detail_resp.content)
        detail = detail_resp.json()
        self.assertEqual(detail["unit"], "hũ")
        # 02b §3.1: thành phần SIMPLE bên trong bundle_components vẫn giữ đơn vị 'kg'.
        self.assertEqual(
            detail["bundle_components"],
            [
                {
                    "item_code": "CA-HOI-NT",
                    "name": "Cá hồi ngâm tương",
                    "qty_per_bundle": "0.5",
                    "unit": "kg",
                }
            ],
        )

    def test_cr10_ac2_order_snapshots_display_unit_for_shop_and_erp_even_after_item_unit_changes(self):
        """CR-10-AC2 (02b §3.8, §7.2, §9 TL-9): đơn chụp đơn vị 'hũ' vào bundle_snapshot; Shop tạo đơn, tra đơn & ERP đơn đều trả 'hũ'."""
        self.add_published_batch(self.salmon_prepared, "5", purchase_rate="135000")
        self.patch_item(self.owner, self.jar_item, {"display_unit": "hũ"})

        create_resp = self.post_shop_order([{"item_code": "HU-CA-HOI", "qty": "2", "expected_rate": "180000"}])
        self.assertEqual(create_resp.status_code, 201, create_resp.content)
        created = create_resp.json()
        self.assertEqual(
            created["lines"],
            [
                {
                    "item_code": "HU-CA-HOI",
                    "name": "Hũ cá hồi ngâm tương 500 g",
                    "unit": "hũ",
                    "qty": "2",
                    "rate": "180000",
                    "amount": "360000",
                }
            ],
        )

        order = SalesOrder.objects.get(code=created["order_code"])
        order_line = order.lines.get()
        self.assertEqual(order_line.bundle_snapshot.get("display_unit"), "hũ")

        # Sau khi khách đã đặt, Chủ đổi đơn vị hiển thị của món sang 'lọ' -> đơn đã tạo vẫn giữ nguyên 'hũ'.
        change_resp = self.patch_item(self.owner, self.jar_item, {"display_unit": "lọ"})
        self.assertEqual(change_resp.status_code, 200, change_resp.content)

        lookup_resp = APIClient().post(
            SHOP_LOOKUP_URL,
            {"order_code": order.code, "phone": FAKE_PHONE},
            format="json",
        )
        self.assertEqual(lookup_resp.status_code, 200, lookup_resp.content)
        self.assertEqual(lookup_resp.json()["lines"][0]["unit"], "hũ")
        self.assertEqual(lookup_resp.json()["lines"][0]["qty"], "2")

        for staff_user, sees_cost in ((self.owner, True), (self.manager, False)):
            erp_resp = client_for(staff_user).get(f"/api/sales/orders/{order.pk}/")
            self.assertEqual(erp_resp.status_code, 200, erp_resp.content)
            erp_body = erp_resp.json()
            self.assertEqual(erp_body["lines"][0]["unit"], "hũ")
            self.assertEqual(erp_body["lines"][0]["qty_kg"], "2.000")
            self.assertEqual(erp_body["lines"][0]["unit_price"], "180000")
            if sees_cost:
                self.assertEqual(erp_body["allocations"][0]["unit_cost"], "135000")
            else:
                self.assertNotIn("unit_cost", erp_body["allocations"][0])
                self.assertNotIn("135000", json.dumps(erp_body))

        # Đơn cũ trước lô D chưa có khoá display_unit trong bundle_snapshot -> rơi về sale_unit(line.item) hiện tại ('lọ').
        legacy_snapshot = {k: v for k, v in order_line.bundle_snapshot.items() if k != "display_unit"}
        type(order_line).objects.filter(pk=order_line.pk).update(bundle_snapshot=legacy_snapshot)
        legacy_lookup = APIClient().post(
            SHOP_LOOKUP_URL,
            {"order_code": order.code, "phone": FAKE_PHONE},
            format="json",
        ).json()
        self.assertEqual(legacy_lookup["lines"][0]["unit"], "lọ")
        legacy_erp = client_for(self.manager).get(f"/api/sales/orders/{order.pk}/").json()
        self.assertEqual(legacy_erp["lines"][0]["unit"], "lọ")

    def test_cr10_ac3_jar_bundle_requires_positive_integer_quantity_like_combo(self):
        """CR-10-AC3 (BR-DM-43, BR-BH-22): đặt 1.5 hũ, 0 hũ, số âm đều trả 400 INVALID_QTY và không ghi DB."""
        batch = self.add_published_batch(self.salmon_prepared, "5")
        self.patch_item(self.owner, self.jar_item, {"display_unit": "hũ"})

        for bad_qty in ("1.5", "0", "-1", "0.5"):
            with self.subTest(bad_qty=bad_qty):
                resp = self.post_shop_order([{"item_code": "HU-CA-HOI", "qty": bad_qty}])
                self.assertEqual(resp.status_code, 400, resp.content)
                body = resp.json()
                self.assertEqual(body["code"], "INVALID_QTY")
                self.assertEqual(
                    body["lines"],
                    [{"item_code": "HU-CA-HOI", "min_qty": "1", "qty_step": "1"}],
                )

        batch.refresh_from_db()
        self.assertEqual(SalesOrder.objects.count(), 0)
        self.assertEqual(batch.qty_reserved, Decimal("0"))

    def test_cr10_ac4_ordering_and_confirming_two_jars_deducts_one_kg_component_by_fefo_and_snapshots_cost(self):
        """CR-10-AC4 (BR-DM-06, BR-BH-07): lô thành phẩm 3 kg (1 kg hạn sớm + 2 kg hạn muộn), đặt 2 hũ -> trừ 1 kg theo FEFO & đúng giá vốn."""
        later_batch = self.add_published_batch(
            self.salmon_prepared, "2.000", purchase_rate="240000", received_offset=-1, expiry_offset=15
        )
        sooner_batch = self.add_published_batch(
            self.salmon_prepared, "1.000", purchase_rate="210000", received_offset=0, expiry_offset=5
        )
        self.patch_item(self.owner, self.jar_item, {"display_unit": "hũ"})

        resp = self.post_shop_order([{"item_code": "HU-CA-HOI", "qty": "2", "expected_rate": "180000"}])
        self.assertEqual(resp.status_code, 201, resp.content)
        order = SalesOrder.objects.get(code=resp.json()["order_code"])

        # Lúc giữ chỗ: 2 hũ × 0.5 kg = 1.0 kg lấy trọn từ lô hạn sớm (FEFO).
        order_alloc = SalesOrderLineBatch.objects.get(order_line__order=order)
        self.assertEqual(order_alloc.component_item_id, self.salmon_prepared.pk)
        self.assertEqual(order_alloc.batch_id, sooner_batch.pk)
        self.assertEqual(order_alloc.qty, Decimal("1.000"))
        self.assertEqual(order_alloc.unit_cost, Decimal("210000.00"))

        sooner_batch.refresh_from_db()
        later_batch.refresh_from_db()
        self.assertEqual((sooner_batch.qty_available, sooner_batch.qty_reserved), (Decimal("1.000"), Decimal("1.000")))
        self.assertEqual((later_batch.qty_available, later_batch.qty_reserved), (Decimal("2.000"), Decimal("0.000")))

        # Xác nhận thanh toán & xuất hoá đơn -> trừ 1 kg khỏi lô thành phẩm hạn sớm, giá vốn dòng theo lô thành phẩm.
        payment_services.confirm_payment(
            order=order,
            bank_txn_id="TX-CR10-AC4",
            amount=Decimal("360000"),
            received_at=timezone.now(),
        )
        order.refresh_from_db()
        self.assertEqual(order.status, SalesOrder.Status.PROCESSING)

        sooner_batch.refresh_from_db()
        later_batch.refresh_from_db()
        self.assertEqual((sooner_batch.qty_available, sooner_batch.qty_reserved), (Decimal("0.000"), Decimal("0.000")))
        self.assertEqual((later_batch.qty_available, later_batch.qty_reserved), (Decimal("2.000"), Decimal("0.000")))

        invoice_alloc = SalesInvoiceLineBatch.objects.get(invoice_line__invoice=order.invoice)
        self.assertEqual(invoice_alloc.batch_id, sooner_batch.pk)
        self.assertEqual(invoice_alloc.component_item_id, self.salmon_prepared.pk)
        self.assertEqual(invoice_alloc.qty, Decimal("1.000"))
        self.assertEqual(invoice_alloc.unit_cost, Decimal("210000.00"))

        sale_entry = StockLedgerEntry.objects.get(
            batch=sooner_batch,
            movement_type=StockLedgerEntry.MovementType.SALE,
        )
        self.assertEqual(sale_entry.qty_change, Decimal("-1.000"))

    def test_cr10_ac5_unpriced_simple_component_is_hidden_from_shop_and_not_counted_in_group(self):
        """CR-10-AC5 (UC-5, 02b §3.1): thành phẩm SIMPLE không có giá niêm yết không hiện riêng trên Shop và không đếm vào item_count."""
        self.add_published_batch(self.salmon_prepared, "3")
        self.patch_item(self.owner, self.jar_item, {"display_unit": "hũ"})

        guest = APIClient()
        body = guest.get(SHOP_CATALOG_URL).json()
        marinated_items = [row["item_code"] for row in body["items"] if row["group"]["slug"] == "ngam-tuong"]
        self.assertEqual(marinated_items, ["HU-CA-HOI"])

        groups_by_slug = {g["slug"]: g for g in body["groups"]}
        self.assertEqual(groups_by_slug["ngam-tuong"]["item_count"], 1)

        comp_detail = guest.get(f"{SHOP_CATALOG_URL}CA-HOI-NT/")
        self.assertEqual(comp_detail.status_code, 404)
        self.assertEqual(comp_detail.json()["code"], "ITEM_NOT_FOUND")

    def test_cr10_ac6_display_unit_blank_falls_back_to_combo_and_rejects_invalid_values_or_simple_items(self):
        """CR-10-AC6 (BR-DM-43, BR-DM-25, 02b §7.2): rỗng -> lưu '' (Shop hiện 'combo'); > 10 chữ, có số/SĐT/ký tự lạ, hoặc SIMPLE -> 400."""
        self.add_published_batch(self.salmon_prepared, "3")
        self.patch_item(self.owner, self.jar_item, {"display_unit": "hũ"})

        # Rỗng hoặc toàn khoảng trắng khi lưu -> lưu '' và Shop trở về 'combo'.
        for blank in ("", "   "):
            with self.subTest(blank=repr(blank)):
                clear_resp = self.patch_item(self.owner, self.jar_item, {"display_unit": blank})
                self.assertEqual(clear_resp.status_code, 200, clear_resp.content)
                self.assertEqual(clear_resp.json()["display_unit"], "")
                self.jar_item.refresh_from_db()
                self.assertEqual(self.jar_item.display_unit, "")
                self.assertEqual(item_services.sale_unit(self.jar_item), "combo")
                shop_row = next(
                    r for r in APIClient().get(SHOP_CATALOG_URL).json()["items"] if r["item_code"] == "HU-CA-HOI"
                )
                self.assertEqual(shop_row["unit"], "combo")

        # Đặt lại 'hũ' để chắc các lần lưu lỗi bên dưới không ghi đè DB.
        self.patch_item(self.owner, self.jar_item, {"display_unit": "hũ"})

        invalid_units = (
            "đơn vị mười một",  # > 10 ký tự
            "abcdefghijk",      # 11 chữ cái
            "hũ 500g",          # có chữ số
            "hũ2",              # có chữ số
            "0900000610",       # SĐT 10 số
            "123",              # toàn số
            "hũ/lọ",            # dấu gạch chéo
            "hũ-nhỏ",           # dấu gạch ngang
            "hũ!",              # ký tự đặc biệt
            ["hũ"],             # sai kiểu dữ liệu
        )
        for bad_unit in invalid_units:
            with self.subTest(bad_unit=bad_unit):
                bad_resp = self.patch_item(self.owner, self.jar_item, {"display_unit": bad_unit})
                self.assertEqual(bad_resp.status_code, 400, bad_resp.content)
                self.assertEqual(bad_resp.json(), {"display_unit": [DISPLAY_UNIT_ERROR]})

        self.jar_item.refresh_from_db()
        self.assertEqual(self.jar_item.display_unit, "hũ")

        # Đặt display_unit cho món SIMPLE (cả PATCH lẫn POST tạo mới) -> 400 cùng câu thông báo.
        patch_simple = self.patch_item(self.owner, self.fish_item, {"display_unit": "hũ"})
        self.assertEqual(patch_simple.status_code, 400, patch_simple.content)
        self.assertEqual(patch_simple.json(), {"display_unit": [DISPLAY_UNIT_ERROR]})
        self.fish_item.refresh_from_db()
        self.assertEqual(self.fish_item.display_unit, "")

        create_simple = client_for(self.owner).post(
            ITEMS_URL,
            {
                "code": "TOM-THU",
                "name": "Tôm thẻ thử",
                "item_group": self.fish_group.pk,
                "item_type": Item.ItemType.SIMPLE,
                "display_unit": "khay",
            },
            format="json",
        )
        self.assertEqual(create_simple.status_code, 400, create_simple.content)
        self.assertEqual(create_simple.json(), {"display_unit": [DISPLAY_UNIT_ERROR]})

        # Đổi BUNDLE đang có display_unit='hũ' về SIMPLE mà không xoá display_unit cũng bị chặn.
        switch_to_simple = self.patch_item(self.owner, self.jar_item, {"item_type": Item.ItemType.SIMPLE})
        self.assertEqual(switch_to_simple.status_code, 400, switch_to_simple.content)
        self.assertEqual(switch_to_simple.json(), {"display_unit": [DISPLAY_UNIT_ERROR]})

        # Form ERP gửi kèm display_unit='' cho món SIMPLE vẫn hợp lệ (200), đơn vị bán tetap 'kg'.
        empty_on_simple = self.patch_item(self.owner, self.fish_item, {"display_unit": ""})
        self.assertEqual(empty_on_simple.status_code, 200, empty_on_simple.content)
        self.assertEqual(item_services.sale_unit(self.fish_item), "kg")

        # POST tạo mới BUNDLE với display_unit='khay nhỏ' (<= 10 chữ cái + khoảng trắng) thành công.
        create_bundle = client_for(self.owner).post(
            ITEMS_URL,
            {
                "code": "HU-TOM-NT",
                "name": "Hũ tôm ngâm tương 500 g",
                "item_group": self.marinated_group.pk,
                "item_type": Item.ItemType.BUNDLE,
                "display_unit": "khay nhỏ",
            },
            format="json",
        )
        self.assertEqual(create_bundle.status_code, 201, create_bundle.content)
        self.assertEqual(create_bundle.json()["display_unit"], "khay nhỏ")

    def test_cr10_ac8_only_owner_can_update_display_unit(self):
        """CR-10-AC8 (BR-PQ, 02b §8 R6): các vai khác 403, khách chưa đăng nhập 401, DB và AuditLog không đổi."""
        audit_count_before = AuditLog.objects.count()
        for staff in (
            self.manager,
            self.warehouse_staff,
            self.delivery_staff,
            self.customer_service,
            self.no_group,
        ):
            with self.subTest(user=staff.username):
                resp = self.patch_item(staff, self.jar_item, {"display_unit": "hũ"})
                self.assertEqual(resp.status_code, 403, resp.content)

        anon_resp = self.patch_item(None, self.jar_item, {"display_unit": "hũ"})
        self.assertEqual(anon_resp.status_code, 401, anon_resp.content)

        self.jar_item.refresh_from_db()
        self.assertEqual(self.jar_item.display_unit, "")
        self.assertEqual(AuditLog.objects.count(), audit_count_before)
