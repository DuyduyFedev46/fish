"""
Kiểm chuỗi migration danh mục Shop & kỳ khuyến mãi: catalog 0011..0014 và sales 0025
(CR-1-AC14, CR-5, CR-8, CR-10, CR-11, CR-13-AC7; 02b §4, §11). Chỉ dùng dữ liệu giả.
"""
import importlib
from decimal import Decimal

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

from apps.accounts import roles

BEFORE_CATALOG = ("catalog", "0010_grant_manage_voucher")
AFTER_PROMO_MODEL = ("catalog", "0012_itempromotion")
AFTER_PROMO_GRANT = ("catalog", "0013_grant_item_promotion")
AFTER_CATALOG = ("catalog", "0014_item_sale_status_display_unit")

BEFORE_SALES = ("sales", "0024_salesorder_structured_address")
AFTER_SALES = ("sales", "0025_salesorderline_list_rate")


def _migrate(targets):
    executor = MigrationExecutor(connection)
    executor.loader.build_graph()
    executor.migrate(targets)
    executor = MigrationExecutor(connection)
    return executor.loader.project_state(targets).apps


class ShopCategoryMigrationsTests(TransactionTestCase):
    def _restore_leaf(self):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(executor.loader.graph.leaf_nodes())

    def setUp(self):
        super().setUp()
        self.addCleanup(self._restore_leaf)

    def test_cr1_ac14_legacy_rows_receive_safe_defaults_and_no_hardcoded_groups(self):
        old_apps = _migrate([BEFORE_CATALOG, BEFORE_SALES])
        OldGroup = old_apps.get_model("catalog", "ItemGroup")
        OldItem = old_apps.get_model("catalog", "Item")
        OldCustomer = old_apps.get_model("sales", "Customer")
        OldOrder = old_apps.get_model("sales", "SalesOrder")
        OldLine = old_apps.get_model("sales", "SalesOrderLine")

        group_count_before = OldGroup.objects.count()
        item_count_before = OldItem.objects.count()

        legacy_group = OldGroup.objects.create(name="Nhóm Cũ", slug="nhom-cu")
        legacy_item = OldItem.objects.create(code="CA-LEGACY", name="Cá Cũ", item_group=legacy_group)
        customer = OldCustomer.objects.create(name="Khách Giả", phone="0900000102")
        order = OldOrder.objects.create(
            code="SO261221-MIG001",
            customer=customer,
            delivery_address="12 Đường Giả, Phan Thiết",
            phone="0900000102",
            total_amount=Decimal("180000.00"),
        )
        legacy_line = OldLine.objects.create(
            order=order,
            item=legacy_item,
            qty=Decimal("1.000"),
            rate=Decimal("180000.00"),
            amount=Decimal("180000.00"),
        )

        new_apps = _migrate([AFTER_CATALOG, AFTER_SALES])
        NewGroup = new_apps.get_model("catalog", "ItemGroup")
        NewItem = new_apps.get_model("catalog", "Item")
        NewLine = new_apps.get_model("sales", "SalesOrderLine")

        # CR-13-AC7: không có data migration nào tự thêm nhóm hàng hay mặt hàng.
        self.assertEqual(NewGroup.objects.count(), group_count_before + 1)
        self.assertEqual(NewItem.objects.count(), item_count_before + 1)

        migrated_group = NewGroup.objects.get(pk=legacy_group.pk)
        self.assertEqual(migrated_group.sort_order, 0)
        self.assertEqual(migrated_group.description, "")

        migrated_item = NewItem.objects.get(pk=legacy_item.pk)
        self.assertEqual(migrated_item.sale_status, "ON_SALE")
        self.assertEqual(migrated_item.display_unit, "")
        self.assertEqual(migrated_item.self_declaration_no, "")
        self.assertIsNone(migrated_item.self_declaration_date)

        migrated_line = NewLine.objects.get(pk=legacy_line.pk)
        self.assertEqual(migrated_line.rate, Decimal("180000.00"))
        self.assertIsNone(migrated_line.list_rate)

        # Lùi ngược về 0010 / 0024 không làm mất dòng dữ liệu cũ.
        reverted_apps = _migrate([BEFORE_CATALOG, BEFORE_SALES])
        self.assertTrue(reverted_apps.get_model("catalog", "ItemGroup").objects.filter(pk=legacy_group.pk).exists())
        self.assertTrue(reverted_apps.get_model("catalog", "Item").objects.filter(pk=legacy_item.pk).exists())
        self.assertTrue(reverted_apps.get_model("sales", "SalesOrderLine").objects.filter(pk=legacy_line.pk).exists())

    def test_cr5_grant_item_promotion_migration_is_idempotent_and_reversible(self):
        # TransactionTestCase flush bảng auth_group sau mỗi test; lùi về 0012 rồi dựng lại 5 Group vai để kiểm 0012 -> 0013 -> 0012.
        apps_before_grant = _migrate([AFTER_PROMO_MODEL])
        GroupAtModel = apps_before_grant.get_model("auth", "Group")
        for role_name in roles.ALL_ROLES:
            GroupAtModel.objects.get_or_create(name=role_name)

        apps_at_grant = _migrate([AFTER_PROMO_GRANT])
        Group = apps_at_grant.get_model("auth", "Group")
        grant_module = importlib.import_module("apps.catalog.migrations.0013_grant_item_promotion")

        def promo_perms(group_model, group_name):
            return set(
                group_model.objects.get(name=group_name)
                .permissions.filter(content_type__app_label="catalog", codename__endswith="_itempromotion")
                .values_list("codename", flat=True)
            )

        self.assertEqual(
            promo_perms(Group, roles.OWNER),
            {"add_itempromotion", "change_itempromotion", "view_itempromotion"},
        )
        self.assertEqual(promo_perms(Group, roles.MANAGER), {"view_itempromotion"})
        for role_name in (roles.WAREHOUSE_STAFF, roles.DELIVERY_STAFF, roles.CUSTOMER_SERVICE):
            self.assertEqual(promo_perms(Group, role_name), set(), role_name)

        # Chạy grant lần hai vẫn giữ đúng tập quyền (idempotent).
        grant_module.grant(apps_at_grant, None)
        self.assertEqual(
            promo_perms(Group, roles.OWNER),
            {"add_itempromotion", "change_itempromotion", "view_itempromotion"},
        )
        self.assertEqual(promo_perms(Group, roles.MANAGER), {"view_itempromotion"})

        # Lùi về 0012: gỡ sạch quyền đã cấp.
        apps_at_model = _migrate([AFTER_PROMO_MODEL])
        GroupReverted = apps_at_model.get_model("auth", "Group")
        for role_name in roles.ALL_ROLES:
            self.assertEqual(promo_perms(GroupReverted, role_name), set(), role_name)
