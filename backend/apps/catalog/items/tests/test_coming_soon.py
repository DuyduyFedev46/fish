"""
CR-11 (L8, L9, N6, BR-DM-34, BR-BH-24, BR-PQ, bất biến 1 & 9; 02b §3.1, §3.4, §3.7, §7.1, §8 R2/R6/R7/R10, §11;
05-phap-ly.md §3.4) — Trạng thái bán "Sắp có" (`COMING_SOON`) cho hũ ngâm tương chưa có hồ sơ tự công bố:
- Hiện trên Shop list & detail với `availability = "coming_soon"`, `price = null`, `stock_level = "out"`, không Hot deal.
- Máy chủ chặn tạo đơn ở mọi đường (`POST /api/shop/orders/`, `POST /api/shop/vouchers/check/`, `POST /api/sales/orders/`,
  `orders.services.create_order`).
- Mở bán (`ON_SALE`) bắt buộc đã có giá niêm yết hiệu lực; ghi `AuditLog` `from -> to` cho `sale_status` và số/ngày tự công bố.
- Chặn chữ công dụng/sức khoẻ trên món "Sắp có" khi lưu ở ERP và che chữ cũ lúc đọc trên Shop.
- Tập khoá món công khai đúng 17 khoá; không bao giờ lộ giá vốn, mã lô, hay số/ngày bản tự công bố ra Shop.
Toàn bộ dữ liệu là giả.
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
from apps.catalog.models import BundleLine, Item, ItemGroup, ItemPrice, ItemPromotion, PriceList, Voucher
from apps.common.tests.fixtures import client_for, make_user
from apps.inventory.batches import services as batch_services
from apps.inventory.models import Batch, Warehouse
from apps.purchasing.models import Supplier
from apps.sales.models import SalesOrder
from apps.sales.orders import services as order_services
from apps.sales.orders.shop_errors import OutOfStockError

from .test_shop_catalog import FORBIDDEN_KEYS, all_keys

FAKE_PHONE = "0900000611"
FAKE_NAME = "Lê Thị Khách Giả"
FAKE_ADDRESS = "22 Đường Cảng Cá Giả, Phan Thiết"
ITEMS_URL = "/api/catalog/items/"
SHOP_CATALOG_URL = "/api/shop/catalog/"
SHOP_ORDERS_URL = "/api/shop/orders/"
SHOP_VOUCHER_CHECK_URL = "/api/shop/vouchers/check/"
ERP_ORDERS_URL = "/api/sales/orders/"
ERP_PROMOTIONS_URL = "/api/catalog/item-promotions/"

EXPECTED_SHOP_ROOT_KEYS = {"groups", "hot_deal_count", "items"}
EXPECTED_SHOP_GROUP_KEYS = {"slug", "name", "parent_slug", "sort_order", "description", "item_count"}
EXPECTED_SHOP_ITEM_KEYS = {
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
EXPECTED_SHOP_DETAIL_EXTRA_KEYS = {"description", "spec", "storage", "origin"}
SELF_DECLARATION_FORBIDDEN_KEYS = {"self_declaration_no", "self_declaration_date", "sale_status", "display_unit"}


@override_settings(SHOP_MAX_OPEN_ORDERS_PER_PHONE=50, SHOP_MAX_OPEN_ORDERS_PER_IP=50)
class ComingSoonTests(TestCase):
    def setUp(self):
        cache.clear()
        self.today = timezone.localdate()
        self.price_list = PriceList.objects.create(name="Bán lẻ", is_default=True)
        self.supplier = Supplier.objects.create(name="Đầu mối Ngâm Tương Giả")
        self.warehouse = Warehouse.objects.create(name="Kho Lạnh Giả")

        self.fresh_group = ItemGroup.objects.create(name="Tươi sống", sort_order=1)
        self.fish_group = ItemGroup.objects.create(name="Cá", parent=self.fresh_group, sort_order=2)
        self.marinated_group = ItemGroup.objects.create(
            name="Ngâm tương",
            sort_order=3,
            description="Các món ngâm tương do Cá Về tự làm sẽ mở bán sớm. Hiện chưa nhận đặt.",
        )

        self.owner = make_user("owner_cr11", roles.OWNER)
        self.manager = make_user("manager_cr11", roles.MANAGER)
        self.warehouse_staff = make_user("warehouse_cr11", roles.WAREHOUSE_STAFF)
        self.delivery_staff = make_user("delivery_cr11", roles.DELIVERY_STAFF)
        self.customer_service = make_user("cs_cr11", roles.CUSTOMER_SERVICE)
        self.no_group = get_user_model().objects.create_user("nogroup_cr11", password="x")

        self.salmon_component = Item.objects.create(
            code="CA-HOI-NT",
            name="Cá hồi ngâm tương thành phẩm",
            item_group=self.marinated_group,
            item_type=Item.ItemType.SIMPLE,
        )
        self.jar_salmon = Item.objects.create(
            code="HU-CA-HOI",
            name="Hũ cá hồi ngâm tương 500 g",
            item_group=self.marinated_group,
            item_type=Item.ItemType.BUNDLE,
            display_unit="hũ",
        )
        BundleLine.objects.create(
            bundle=self.jar_salmon,
            component=self.salmon_component,
            qty_per_bundle=Decimal("0.500"),
        )

        self.fish_item = Item.objects.create(
            code="CA-THU",
            name="Cá thu",
            item_group=self.fish_group,
            item_type=Item.ItemType.SIMPLE,
        )
        self.add_list_price(self.fish_item, "200000")
        self.add_published_batch(self.fish_item, "10", purchase_rate="130000")

    def tearDown(self):
        cache.clear()

    def add_list_price(self, item, rate, *, valid_from=None, valid_upto=None):
        return ItemPrice.objects.create(
            price_list=self.price_list,
            item=item,
            rate=Decimal(str(rate)),
            valid_from=valid_from or (self.today - datetime.timedelta(days=15)),
            valid_upto=valid_upto,
        )

    def add_published_batch(self, item, qty, *, purchase_rate="135790"):
        batch = batch_services.create_batch(
            item=item,
            supplier=self.supplier,
            warehouse=self.warehouse,
            received_date=self.today,
            qty=Decimal(str(qty)),
            purchase_rate=Decimal(str(purchase_rate)),
        )
        batch_services.publish_batch(batch=batch, actor=None)
        return batch

    def patch_item(self, user, item, payload):
        return client_for(user).patch(f"{ITEMS_URL}{item.pk}/", payload, format="json")

    def test_cr11_ac1_coming_soon_item_is_returned_on_shop_list_and_detail_with_null_prices_and_out_stock(self):
        """CR-11-AC1 (L8, 02b §3.1, §7.1, §8 R10): món Sắp có hiện trên Shop dù chưa có giá (hoặc có giá + kỳ KM + lô), price=null, stock_level='out'."""
        # 1) Chưa có giá niêm yết, Chủ chuyển sang COMING_SOON -> lưu được và hiện trên Shop.
        patch_resp = self.patch_item(self.owner, self.jar_salmon, {"sale_status": Item.SaleStatus.COMING_SOON})
        self.assertEqual(patch_resp.status_code, 200, patch_resp.content)
        self.assertEqual(patch_resp.json()["sale_status"], "COMING_SOON")

        guest = APIClient()
        cat_body = guest.get(SHOP_CATALOG_URL).json()
        by_code = {row["item_code"]: row for row in cat_body["items"]}
        self.assertIn("HU-CA-HOI", by_code)
        jar_row = by_code["HU-CA-HOI"]
        self.assertEqual(
            (
                jar_row["availability"],
                jar_row["unit"],
                jar_row["price"],
                jar_row["compare_at_price"],
                jar_row["discount_percent"],
                jar_row["is_hot_deal"],
                jar_row["hot_deal_rank"],
                jar_row["promotion_ends_at"],
                jar_row["stock_level"],
                jar_row["min_qty"],
                jar_row["qty_step"],
            ),
            ("coming_soon", "hũ", None, None, None, False, None, None, "out", "1", "1"),
        )
        self.assertEqual(by_code["CA-THU"]["availability"], "available")

        # 2) Kể cả khi món đã có lô tồn kho, giá niêm yết và kỳ khuyến mãi cũ trong DB, chuyển COMING_SOON vẫn ẩn sạch giá & Hot deal.
        self.add_list_price(self.jar_salmon, "180000")
        self.add_published_batch(self.salmon_component, "20")
        ItemPromotion.objects.create(
            item=self.jar_salmon,
            sale_price=Decimal("150000"),
            start_date=self.today,
            end_date=self.today + datetime.timedelta(days=2),
            created_by=self.owner,
        )
        self.jar_salmon.refresh_from_db()
        self.assertEqual(item_services.stock_level(self.jar_salmon), "out")

        cat_after = guest.get(SHOP_CATALOG_URL).json()
        self.assertEqual(cat_after["hot_deal_count"], 0)
        jar_after = next(r for r in cat_after["items"] if r["item_code"] == "HU-CA-HOI")
        self.assertEqual(
            (
                jar_after["availability"],
                jar_after["price"],
                jar_after["compare_at_price"],
                jar_after["discount_percent"],
                jar_after["is_hot_deal"],
                jar_after["hot_deal_rank"],
                jar_after["promotion_ends_at"],
                jar_after["stock_level"],
            ),
            ("coming_soon", None, None, None, False, None, None, "out"),
        )

        detail_resp = guest.get(f"{SHOP_CATALOG_URL}HU-CA-HOI/")
        self.assertEqual(detail_resp.status_code, 200, detail_resp.content)
        detail = detail_resp.json()
        for key in EXPECTED_SHOP_ITEM_KEYS:
            self.assertEqual(detail[key], jar_after[key], key)

        # Món Sắp có nhưng ngừng kinh doanh (is_active=False) vẫn bị ẩn hoàn toàn (404).
        self.jar_salmon.is_active = False
        self.jar_salmon.save(update_fields=["is_active"])
        codes_when_inactive = [r["item_code"] for r in guest.get(SHOP_CATALOG_URL).json()["items"]]
        self.assertNotIn("HU-CA-HOI", codes_when_inactive)
        self.assertEqual(guest.get(f"{SHOP_CATALOG_URL}HU-CA-HOI/").status_code, 404)

    def test_cr11_ac3_direct_shop_order_api_blocks_coming_soon_item_without_reserving_stock(self):
        """CR-11-AC3 & CR-8-AC7 (L8, BR-BH-24): gọi thẳng POST /api/shop/orders/ có món Sắp có -> 400 OUT_OF_STOCK stock_level='out', 0 đơn."""
        self.add_list_price(self.jar_salmon, "180000")
        comp_batch = self.add_published_batch(self.salmon_component, "10")
        self.jar_salmon.sale_status = Item.SaleStatus.COMING_SOON
        self.jar_salmon.save(update_fields=["sale_status"])

        guest = APIClient()
        for items_payload in (
            [{"item_code": "HU-CA-HOI", "qty": "1"}],
            [{"item_code": "HU-CA-HOI", "qty": "2", "expected_rate": "180000"}],
            [
                {"item_code": "CA-THU", "qty": "1", "expected_rate": "200000"},
                {"item_code": "HU-CA-HOI", "qty": "1"},
            ],
        ):
            with self.subTest(items_payload=items_payload):
                resp = guest.post(
                    SHOP_ORDERS_URL,
                    {
                        "customer": {"phone": FAKE_PHONE, "name": FAKE_NAME},
                        "delivery_address": FAKE_ADDRESS,
                        "phone": FAKE_PHONE,
                        "items": items_payload,
                    },
                    format="json",
                )
                self.assertEqual(resp.status_code, 400, resp.content)
                self.assertEqual(
                    resp.json(),
                    {
                        "code": "OUT_OF_STOCK",
                        "detail": "Một số món vừa hết hàng.",
                        "lines": [{"item_code": "HU-CA-HOI", "stock_level": "out"}],
                    },
                )
                raw = resp.content.decode()
                for secret in (FAKE_PHONE, FAKE_NAME, FAKE_ADDRESS, "135790"):
                    self.assertNotIn(secret, raw)

        comp_batch.refresh_from_db()
        self.assertEqual(SalesOrder.objects.count(), 0)
        self.assertEqual(comp_batch.qty_reserved, Decimal("0"))
        self.assertEqual(
            sum(Batch.objects.values_list("qty_reserved", flat=True), Decimal("0")),
            Decimal("0"),
        )

    def test_cr11_ac4_voucher_check_erp_orders_post_and_promotion_create_all_block_coming_soon(self):
        """CR-11-AC4 & CR-5-AC22 (L8, 02b §3.4, §7.1): kiểm mã báo VALIDATION items, POST /api/sales/orders/ 405, service create_order chặn."""
        self.add_list_price(self.jar_salmon, "180000")
        self.add_published_batch(self.salmon_component, "10")
        self.jar_salmon.sale_status = Item.SaleStatus.COMING_SOON
        self.jar_salmon.save(update_fields=["sale_status"])

        Voucher.objects.create(
            code="GIAM10",
            name="Giảm 10%",
            kind=Voucher.Kind.PERCENT,
            value=Decimal("10"),
            starts_at=timezone.now() - datetime.timedelta(days=1),
            ends_at=timezone.now() + datetime.timedelta(days=5),
            total_uses=10,
            is_active=True,
            created_by=self.owner,
        )

        voucher_resp = APIClient().post(
            SHOP_VOUCHER_CHECK_URL,
            {
                "code": "GIAM10",
                "items": [
                    {"item_code": "CA-THU", "qty": "1"},
                    {"item_code": "HU-CA-HOI", "qty": "1"},
                ],
            },
            format="json",
        )
        self.assertEqual(voucher_resp.status_code, 400, voucher_resp.content)
        self.assertEqual(voucher_resp.json()["code"], "VALIDATION")
        self.assertEqual(
            voucher_resp.json()["fields"]["items"],
            "Có món không còn bán. Quay lại giỏ để cập nhật.",
        )

        # ERP không có đường tạo đơn (ReadOnlyModelViewSet -> 405 cho cả Chủ và Quản lý), và gọi thẳng service cũng bị chặn.
        for staff_user in (self.owner, self.manager):
            erp_post = client_for(staff_user).post(
                ERP_ORDERS_URL,
                {"items": [{"item_code": "HU-CA-HOI", "qty": "1"}]},
                format="json",
            )
            self.assertEqual(erp_post.status_code, 405, erp_post.content)

        with self.assertRaises(OutOfStockError):
            order_services.create_order(
                customer_phone=FAKE_PHONE,
                customer_name=FAKE_NAME,
                delivery_address=FAKE_ADDRESS,
                phone=FAKE_PHONE,
                lines=[{"item_code": "HU-CA-HOI", "qty": Decimal("1")}],
            )
        self.assertEqual(SalesOrder.objects.count(), 0)

        # Đặt kỳ khuyến mãi cho món Sắp có cũng bị chặn (CR-5-AC22).
        promo_resp = client_for(self.owner).post(
            ERP_PROMOTIONS_URL,
            {
                "item": self.jar_salmon.pk,
                "sale_price": "150000",
                "start_date": self.today.isoformat(),
                "end_date": self.today.isoformat(),
            },
            format="json",
        )
        self.assertEqual(promo_resp.status_code, 400, promo_resp.content)
        self.assertEqual(promo_resp.json(), {"item": ["Món chưa mở bán, chưa đặt được khuyến mãi."]})

    def test_cr11_ac6_owner_opens_item_for_sale_with_self_declaration_and_audit_logs_from_to(self):
        """CR-11-AC6 (N6, 02b §3.7, §7.1): Chủ mở bán + ghi số/ngày tự công bố -> Shop hiện giá đ/hũ, AuditLog ghi from->to mà không chép chữ tự do."""
        self.jar_salmon.sale_status = Item.SaleStatus.COMING_SOON
        self.jar_salmon.save(update_fields=["sale_status"])
        self.add_list_price(self.jar_salmon, "180000")
        self.add_published_batch(self.salmon_component, "6")

        resp = self.patch_item(
            self.owner,
            self.jar_salmon,
            {
                "sale_status": Item.SaleStatus.ON_SALE,
                "self_declaration_no": "01/CAVE/2026",
                "self_declaration_date": "2026-12-20",
                "spec": "Hũ thuỷ tinh 500 g",
            },
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        erp_data = resp.json()
        self.assertEqual(erp_data["sale_status"], "ON_SALE")
        self.assertEqual(erp_data["display_unit"], "hũ")
        self.assertEqual(erp_data["self_declaration_no"], "01/CAVE/2026")
        self.assertEqual(erp_data["self_declaration_date"], "2026-12-20")

        audit = AuditLog.objects.get(action="update_item", object_id=str(self.jar_salmon.pk))
        self.assertEqual(
            audit.changes["fields"],
            ["sale_status", "self_declaration_date", "self_declaration_no", "spec"],
        )
        self.assertEqual(audit.changes["sale_status"], {"from": "COMING_SOON", "to": "ON_SALE"})
        self.assertEqual(audit.changes["self_declaration_no"], {"from": "", "to": "01/CAVE/2026"})
        self.assertEqual(audit.changes["self_declaration_date"], {"from": None, "to": "2026-12-20"})
        # Bất biến 9: trường chữ tự do 'spec' chỉ có tên trong 'fields', không chép nội dung vào AuditLog.
        self.assertNotIn("spec", {k for k in audit.changes if k != "fields"})
        self.assertNotIn("Hũ thuỷ tinh 500 g", json.dumps(audit.changes, ensure_ascii=False) + audit.note)

        # Shop nay hiện giá '180000', unit 'hũ', availability 'available', stock_level 'in', và khách đặt được.
        shop_cat = APIClient().get(SHOP_CATALOG_URL).json()
        jar_row = next(r for r in shop_cat["items"] if r["item_code"] == "HU-CA-HOI")
        self.assertEqual(
            (jar_row["availability"], jar_row["price"], jar_row["unit"], jar_row["stock_level"]),
            ("available", "180000", "hũ", "in"),
        )
        order_resp = APIClient().post(
            SHOP_ORDERS_URL,
            {
                "customer": {"phone": FAKE_PHONE, "name": FAKE_NAME},
                "delivery_address": FAKE_ADDRESS,
                "phone": FAKE_PHONE,
                "items": [{"item_code": "HU-CA-HOI", "qty": "2", "expected_rate": "180000"}],
            },
            format="json",
        )
        self.assertEqual(order_resp.status_code, 201, order_resp.content)

    def test_cr11_ac7_cannot_switch_coming_soon_to_on_sale_without_effective_list_price(self):
        """CR-11-AC7 (N6, 02b §7.1): món Sắp có chưa có giá niêm yết hiệu lực (hoặc chỉ có giá hết hạn/tương lai) -> 400 khi đổi sang ON_SALE."""
        self.jar_salmon.sale_status = Item.SaleStatus.COMING_SOON
        self.jar_salmon.save(update_fields=["sale_status"])

        # 1) Hoàn toàn chưa có ItemPrice
        resp_no_price = self.patch_item(self.owner, self.jar_salmon, {"sale_status": Item.SaleStatus.ON_SALE})
        self.assertEqual(resp_no_price.status_code, 400, resp_no_price.content)
        self.assertEqual(resp_no_price.json(), {"sale_status": ["Đặt giá niêm yết trước khi mở bán."]})

        # 2) Chỉ có giá đã hết hạn hôm qua hoặc giá tương lai ngày mai -> vẫn chưa có giá hiệu lực hôm nay -> 400
        self.add_list_price(
            self.jar_salmon,
            "170000",
            valid_from=self.today - datetime.timedelta(days=10),
            valid_upto=self.today - datetime.timedelta(days=1),
        )
        self.add_list_price(
            self.jar_salmon,
            "190000",
            valid_from=self.today + datetime.timedelta(days=2),
        )
        resp_inactive_price = self.patch_item(self.owner, self.jar_salmon, {"sale_status": Item.SaleStatus.ON_SALE})
        self.assertEqual(resp_inactive_price.status_code, 400, resp_inactive_price.content)
        self.assertEqual(resp_inactive_price.json(), {"sale_status": ["Đặt giá niêm yết trước khi mở bán."]})

        self.jar_salmon.refresh_from_db()
        self.assertEqual(self.jar_salmon.sale_status, Item.SaleStatus.COMING_SOON)
        self.assertFalse(AuditLog.objects.filter(action="update_item", object_id=str(self.jar_salmon.pk)).exists())

        # Ngược lại: tạo mới mặt hàng thường trong ERP (POST, trước khi đặt giá) vẫn 201 như quy trình chuẩn.
        create_normal = client_for(self.owner).post(
            ITEMS_URL,
            {"code": "GHE-MOI", "name": "Ghẹ xanh mới", "item_group": self.fish_group.pk},
            format="json",
        )
        self.assertEqual(create_normal.status_code, 201, create_normal.content)
        new_item_id = create_normal.json()["id"]
        # Sửa mô tả của món ON_SALE chưa đặt giá (kể cả khi form gửi kèm sale_status='ON_SALE' không đổi) vẫn 200.
        edit_normal = client_for(self.owner).patch(
            f"{ITEMS_URL}{new_item_id}/",
            {"description": "Ghẹ sống về sáng.", "sale_status": Item.SaleStatus.ON_SALE},
            format="json",
        )
        self.assertEqual(edit_normal.status_code, 200, edit_normal.content)

    def test_cr11_ac8_coming_soon_item_rejects_health_and_safety_claims_and_shop_masks_legacy_claims(self):
        """CR-11-AC8 (05-phap-ly §3.4, L9, 02b §7.1 & §8 R7): chặn chữ công dụng/sức khoẻ ở 6 ô chữ món Sắp có & che dữ liệu cũ trên Shop."""
        self.jar_salmon.sale_status = Item.SaleStatus.COMING_SOON
        self.jar_salmon.save(update_fields=["sale_status"])

        field_samples = (
            ("name", "Hũ cá hồi đã kiểm nghiệm", "đã kiểm nghiệm"),
            ("short_note", "Nguyên liệu sạch mỗi mẻ", "sạch"),
            ("spec", "Chế biến an toàn tại bếp", "an toàn"),
            ("storage", "Quy trình đạt chuẩn", "đạt chuẩn"),
            ("origin", "Món ăn tốt cho sức khỏe", "tốt cho sức khoẻ"),
            ("description", "Ăn rất bổ và hỗ trợ chữa mệt", "chữa"),
        )
        for field_name, sample_text, phrase in field_samples:
            with self.subTest(field=field_name):
                resp = self.patch_item(self.owner, self.jar_salmon, {field_name: sample_text})
                self.assertEqual(resp.status_code, 400, resp.content)
                self.assertEqual(
                    resp.json(),
                    {field_name: [f'Không dùng chữ "{phrase}" trên Shop.']},
                )

        # Tạo mới (POST) món COMING_SOON có chữ công dụng cũng bị chặn 400.
        post_bad = client_for(self.owner).post(
            ITEMS_URL,
            {
                "code": "HU-GHE-CS",
                "name": "Hũ ghẹ ngâm tương",
                "item_group": self.marinated_group.pk,
                "item_type": Item.ItemType.BUNDLE,
                "sale_status": Item.SaleStatus.COMING_SOON,
                "description": "Sản phẩm DA KIEM NGHIEM đầy đủ",
            },
            format="json",
        )
        self.assertEqual(post_bad.status_code, 400, post_bad.content)
        self.assertEqual(post_bad.json(), {"description": ['Không dùng chữ "đã kiểm nghiệm" trên Shop.']})

        # Món đang ON_SALE được phép ghi 'làm sạch' / 'an toàn', nhưng nếu chuyển sang COMING_SOON khi đang chứa chữ đó thì bị chặn!
        ok_on_sale = self.patch_item(self.owner, self.fish_item, {"description": "Cá thu làm sạch đóng khay."})
        self.assertEqual(ok_on_sale.status_code, 200, ok_on_sale.content)
        blocked_transition = self.patch_item(
            self.owner,
            self.fish_item,
            {"sale_status": Item.SaleStatus.COMING_SOON},
        )
        self.assertEqual(blocked_transition.status_code, 400, blocked_transition.content)
        self.assertEqual(blocked_transition.json(), {"description": ['Không dùng chữ "sạch" trên Shop.']})

        # Chữ cấm L9 ('xả kho', 'giá gốc'...) bị chặn trên cả món ON_SALE lẫn COMING_SOON.
        l9_on_sale = self.patch_item(self.owner, self.fish_item, {"short_note": "Đợt xả kho cuối tuần"})
        self.assertEqual(l9_on_sale.status_code, 400, l9_on_sale.content)
        self.assertEqual(l9_on_sale.json(), {"short_note": ['Không dùng chữ "xả kho" trên Shop.']})

        # Dữ liệu cũ ghi thẳng qua ORM trên món COMING_SOON bị che thành '' khi khách đọc Shop.
        Item.objects.filter(pk=self.jar_salmon.pk).update(
            short_note="Hàng sạch mỗi ngày",
            description="Đã kiểm nghiệm an toàn",
            spec="Hũ 500 g ngâm tương",
        )
        guest = APIClient()
        cat_row = next(r for r in guest.get(SHOP_CATALOG_URL).json()["items"] if r["item_code"] == "HU-CA-HOI")
        self.assertEqual(cat_row["short_note"], "")
        det_body = guest.get(f"{SHOP_CATALOG_URL}HU-CA-HOI/").json()
        self.assertEqual(det_body["short_note"], "")
        self.assertEqual(det_body["description"], "")
        self.assertEqual(det_body["spec"], "Hũ 500 g ngâm tương")

    def test_cr11_ac9_only_owner_can_update_sale_status_or_self_declaration(self):
        """CR-11-AC9 (BR-PQ, 02b §8 R6): các vai khác 403, khách ẩn danh 401, trạng thái bán và AuditLog không đổi."""
        before_count = AuditLog.objects.count()
        payload = {
            "sale_status": Item.SaleStatus.COMING_SOON,
            "self_declaration_no": "02/CAVE/2026",
            "self_declaration_date": "2026-12-20",
        }
        for staff in (
            self.manager,
            self.warehouse_staff,
            self.delivery_staff,
            self.customer_service,
            self.no_group,
        ):
            with self.subTest(user=staff.username):
                resp = self.patch_item(staff, self.jar_salmon, payload)
                self.assertEqual(resp.status_code, 403, resp.content)

        anon_resp = self.patch_item(None, self.jar_salmon, payload)
        self.assertEqual(anon_resp.status_code, 401, anon_resp.content)

        self.jar_salmon.refresh_from_db()
        self.assertEqual(self.jar_salmon.sale_status, Item.SaleStatus.ON_SALE)
        self.assertEqual(self.jar_salmon.self_declaration_no, "")
        self.assertIsNone(self.jar_salmon.self_declaration_date)
        self.assertEqual(AuditLog.objects.count(), before_count)

    def test_cr11_ac10_group_with_only_three_coming_soon_items_is_shown_with_count_three_and_zero_hot_deal_impact(self):
        """CR-11-AC10 (BR-DM-34, 02b §3.1): Ngâm tương chỉ có 3 món Sắp có -> có trong groups với item_count=3; hot_deal_count không đếm."""
        self.jar_salmon.sale_status = Item.SaleStatus.COMING_SOON
        self.jar_salmon.save(update_fields=["sale_status"])
        for code, name in (
            ("HU-GHE", "Hũ ghẹ ngâm tương 500 g"),
            ("HU-TOM", "Hũ tôm ngâm tương 500 g"),
        ):
            jar = Item.objects.create(
                code=code,
                name=name,
                item_group=self.marinated_group,
                item_type=Item.ItemType.BUNDLE,
                display_unit="hũ",
                sale_status=Item.SaleStatus.COMING_SOON,
            )
            BundleLine.objects.create(bundle=jar, component=self.salmon_component, qty_per_bundle=Decimal("0.500"))

        # CA-THU có 1 kỳ Hot deal đang chạy -> hot_deal_count phải đúng bằng 1, không cộng 3 món Sắp có.
        ItemPromotion.objects.create(
            item=self.fish_item,
            sale_price=Decimal("150000"),
            start_date=self.today,
            end_date=self.today + datetime.timedelta(days=1),
            created_by=self.owner,
        )

        body = APIClient().get(SHOP_CATALOG_URL).json()
        self.assertEqual(body["hot_deal_count"], 1)
        groups_by_slug = {g["slug"]: g for g in body["groups"]}
        self.assertIn("ngam-tuong", groups_by_slug)
        self.assertEqual(groups_by_slug["ngam-tuong"]["item_count"], 3)
        self.assertEqual(
            groups_by_slug["ngam-tuong"]["description"],
            "Các món ngâm tương do Cá Về tự làm sẽ mở bán sớm. Hiện chưa nhận đặt.",
        )

    def test_cr11_ac11_shop_responses_have_exact_17_item_keys_and_never_leak_cost_batch_or_self_declaration(self):
        """CR-11-AC11 (bất biến 1, 02b §3.1, §8 R2): món Shop đủ đúng 17 khoá; không rò giá vốn, mã lô, hay số/ngày tự công bố."""
        self.add_published_batch(self.salmon_component, "8", purchase_rate="135790")
        self.jar_salmon.sale_status = Item.SaleStatus.COMING_SOON
        self.jar_salmon.self_declaration_no = "99/TCB-NOI-BO/2026"
        self.jar_salmon.self_declaration_date = datetime.date(2026, 12, 19)
        self.jar_salmon.save(update_fields=["sale_status", "self_declaration_no", "self_declaration_date"])

        jar_on_sale = Item.objects.create(
            code="HU-TOM-BAN",
            name="Hũ tôm ngâm tương 500 g",
            item_group=self.marinated_group,
            item_type=Item.ItemType.BUNDLE,
            display_unit="hũ",
            sale_status=Item.SaleStatus.ON_SALE,
            self_declaration_no="88/TCB-DA-CO/2026",
            self_declaration_date=datetime.date(2026, 12, 18),
        )
        BundleLine.objects.create(bundle=jar_on_sale, component=self.salmon_component, qty_per_bundle=Decimal("0.500"))
        self.add_list_price(jar_on_sale, "220000")

        guest = APIClient()
        cat_resp = guest.get(SHOP_CATALOG_URL)
        det_coming_resp = guest.get(f"{SHOP_CATALOG_URL}HU-CA-HOI/")
        det_on_sale_resp = guest.get(f"{SHOP_CATALOG_URL}HU-TOM-BAN/")

        self.assertEqual(cat_resp.status_code, 200)
        self.assertEqual(det_coming_resp.status_code, 200)
        self.assertEqual(det_on_sale_resp.status_code, 200)

        cat_body = cat_resp.json()
        self.assertEqual(set(cat_body), EXPECTED_SHOP_ROOT_KEYS)
        self.assertEqual(len(EXPECTED_SHOP_ITEM_KEYS), 17)
        for group_row in cat_body["groups"]:
            self.assertEqual(set(group_row), EXPECTED_SHOP_GROUP_KEYS)
        for item_row in cat_body["items"]:
            self.assertEqual(set(item_row), EXPECTED_SHOP_ITEM_KEYS)
            self.assertEqual(set(item_row["group"]), {"slug", "name", "parent_slug"})

        for det_resp in (det_coming_resp, det_on_sale_resp):
            det_data = det_resp.json()
            self.assertEqual(
                set(det_data),
                EXPECTED_SHOP_ITEM_KEYS | EXPECTED_SHOP_DETAIL_EXTRA_KEYS | {"bundle_components"},
            )

        forbidden = FORBIDDEN_KEYS | SELF_DECLARATION_FORBIDDEN_KEYS
        for resp in (cat_resp, det_coming_resp, det_on_sale_resp):
            self.assertEqual(forbidden & set(all_keys(resp.json())), set())
            raw = resp.content.decode()
            for secret in (
                "135790",
                "Đầu mối Ngâm Tương Giả",
                "99/TCB-NOI-BO/2026",
                "88/TCB-DA-CO/2026",
                "2026-12-19",
                "2026-12-18",
                "self_declaration",
            ):
                self.assertNotIn(secret, raw)
            for batch in Batch.objects.all():
                self.assertNotIn(batch.batch_id, raw)
