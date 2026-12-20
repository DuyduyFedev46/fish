"""
CR-3 (phần BE hồi quy) — Nhập file Excel hàng bán khi danh mục có cây nhóm 2 cấp + phân quyền đổi nhóm món.
Kiểm CR-3-AC4, AC5, AC6, AC7 (BR-DM-27…33, BR-PQ). Mọi dữ liệu là giả.
"""
from decimal import Decimal

from apps.accounts.models import AuditLog
from apps.catalog.items.tests.api_base import today
from apps.catalog.models import Item, ItemGroup, ItemPrice

from .base import ItemFilesBase

ITEMS_URL = "/api/catalog/items/"


class GroupTreeExcelImportTests(ItemFilesBase):
    def setUp(self):
        super().setUp()
        self.fresh = ItemGroup.objects.create(name="Tươi sống", sort_order=1)
        self.combo_child = ItemGroup.objects.create(name="Combo", parent=self.fresh, sort_order=1)
        self.seafood_child = ItemGroup.objects.create(name="Hải sản", parent=self.fresh, sort_order=3)
        self.shrimp_item = Item.objects.create(
            code="TOM-SU-1",
            name="Tôm sú thiên nhiên",
            item_group=self.group_shrimp,
            is_active=True,
        )
        ItemPrice.objects.create(
            item=self.shrimp_item,
            price_list=self.price_list,
            rate=Decimal("260000"),
            valid_from=today(),
        )

    def test_cr3_ac4_excel_import_moves_item_into_child_group_and_records_audit(self):
        """CR-3-AC4 (BR-DM-27…32): đổi cột Nhóm hàng sang nhóm con Hải sản qua Excel hoạt động và ghi AuditLog."""
        xlsx_file = self.make_xlsx_file([
            {
                "code": "TOM-SU-1",
                "name": "Tôm sú thiên nhiên",
                "item_group": "Hải sản",
                "is_active": True,
                "shelf_life_in_days": 365,
                "has_batch_no": True,
                "has_expiry_date": True,
            },
        ])
        preview = self.post_preview(self.owner, xlsx_file)
        self.assertEqual(preview.status_code, 200, preview.content)
        token = preview.json()["preview_token"]

        committed = self.post_commit(self.owner, xlsx_file, token)
        self.assertEqual(committed.status_code, 200, committed.content)
        self.assertEqual(committed.json()["updated"], 1)

        self.shrimp_item.refresh_from_db()
        self.assertEqual(self.shrimp_item.item_group, self.seafood_child)

        log = AuditLog.objects.get(action="update_item", object_id=str(self.shrimp_item.pk))
        self.assertEqual(log.actor, self.owner)
        self.assertEqual(log.note, "Nhập từ file Excel")
        self.assertIn("item_group", log.changes["fields"])
        self.assertTrue(AuditLog.objects.filter(action="import_items").exists())

        shop_body = self.client.get("/api/shop/catalog/").json()
        shop_items = {row["item_code"]: row for row in shop_body["items"]}
        self.assertEqual(
            shop_items["TOM-SU-1"]["group"],
            {"slug": "hai-san", "name": "Hải sản", "parent_slug": "tuoi-song"},
        )

    def test_cr3_ac5_excel_import_rejects_unknown_group_and_writes_no_rows(self):
        """CR-3-AC5 (BR-DM-31): tên nhóm chưa có trả lỗi theo dòng, không ghi dòng nào."""
        audit_before = AuditLog.objects.count()
        xlsx_file = self.make_xlsx_file([
            {
                "code": "CA01",
                "name": "Cá thu đổi tên",
                "item_group": "Cá",
                "is_active": True,
                "shelf_life_in_days": 365,
                "has_batch_no": True,
                "has_expiry_date": True,
            },
            {
                "code": "TOM-SU-1",
                "name": "Tôm sú thiên nhiên",
                "item_group": "Hải sản tươi",
                "is_active": True,
                "shelf_life_in_days": 365,
                "has_batch_no": True,
                "has_expiry_date": True,
            },
        ])
        preview = self.post_preview(self.owner, xlsx_file)
        self.assertEqual(preview.status_code, 400)
        body = preview.json()
        self.assertEqual(body["code"], "IMPORT_INVALID_ROWS")
        self.assertEqual(len(body["errors"]), 1)
        self.assertEqual(body["errors"][0]["code"], "TOM-SU-1")
        self.assertEqual(body["errors"][0]["column"], "Nhóm hàng")
        self.assertIn("Hải sản tươi", body["errors"][0]["message"])

        self.item_a.refresh_from_db()
        self.shrimp_item.refresh_from_db()
        self.assertEqual(self.item_a.name, "Cá thu")
        self.assertEqual(self.shrimp_item.item_group, self.group_shrimp)
        self.assertEqual(AuditLog.objects.count(), audit_before)

    def test_cr3_ac6_excel_import_blocks_changing_bundle_group(self):
        """CR-3-AC6 (BR-DM-33): file Excel đổi nhóm của một combo bị chặn, hướng dẫn đổi ở form combo."""
        audit_before = AuditLog.objects.count()
        xlsx_file = self.make_xlsx_file([
            {
                "code": "CB01",
                "name": "Combo thử",
                "item_group": "Combo",
                "item_type": "Combo",
                "is_active": True,
                "shelf_life_in_days": 365,
                "has_batch_no": True,
                "has_expiry_date": True,
            },
        ])
        preview = self.post_preview(self.owner, xlsx_file)
        self.assertEqual(preview.status_code, 400)
        body = preview.json()
        self.assertEqual(body["code"], "IMPORT_INVALID_ROWS")
        self.assertEqual(body["errors"][0]["code"], "CB01")
        self.assertEqual(body["errors"][0]["column"], "Nhóm hàng")
        self.assertIn("form combo", body["errors"][0]["message"])

        self.combo.refresh_from_db()
        self.assertEqual(self.combo.item_group, self.group_fish)
        self.assertEqual(AuditLog.objects.count(), audit_before)

    def test_cr3_ac7_non_owner_roles_cannot_patch_item_group_on_item(self):
        """CR-3-AC7 (BR-PQ) & Q6: vai thiếu change_item bị 403; Chủ gắn món vào nhóm cha vẫn lưu được."""
        item_url = f"{ITEMS_URL}{self.shrimp_item.pk}/"
        for user in (self.manager, self.warehouse_staff, self.courier, self.customer_service, self.no_group):
            resp = self.send(user, "patch", item_url, {"item_group": self.seafood_child.pk})
            self.assertEqual(resp.status_code, 403, user.username)
        self.assertEqual(self.send(None, "patch", item_url, {"item_group": self.seafood_child.pk}).status_code, 401)

        self.shrimp_item.refresh_from_db()
        self.assertEqual(self.shrimp_item.item_group, self.group_shrimp)
        self.assertFalse(AuditLog.objects.filter(action="update_item").exists())

        # CR-3-AC2 (Q6): Chủ gắn thẳng món vào nhóm cha đang có con vẫn được BE cho lưu
        ok = self.send(self.owner, "patch", item_url, {"item_group": self.fresh.pk})
        self.assertEqual(ok.status_code, 200, ok.content)
        self.shrimp_item.refresh_from_db()
        self.assertEqual(self.shrimp_item.item_group, self.fresh)
