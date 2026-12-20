"""
Kiểm model, tham số cấu hình và phân quyền nền cho danh mục Shop & kỳ khuyến mãi
(02b §2.2, §4, §5; CR-1, CR-5, CR-8, CR-10, CR-11). Chỉ dùng dữ liệu giả.
"""
import datetime
from decimal import Decimal
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import ValidationError
from django.db.models import ProtectedError
from django.test import TestCase

from apps.accounts import roles
from apps.catalog.models import Item, ItemGroup, ItemPromotion
from apps.sales.models import Customer, SalesOrder, SalesOrderLine

User = get_user_model()


class PromotionAndCatalogModelTests(TestCase):
    def setUp(self):
        self.owner_user = User.objects.create_user(username="promo_owner", password="x")
        self.group = ItemGroup.objects.create(name="Cá biển thử")
        self.item = Item.objects.create(code="CA-PROMO", name="Cá thu thử", item_group=self.group)

    def test_settings_defaults_present(self):
        self.assertEqual(settings.PROMOTION_COMPARE_AT_DAYS, 7)
        self.assertEqual(settings.PROMOTION_WARN_DISCOUNT_PERCENT, 50)
        self.assertEqual(settings.ORDER_MAX_TOTAL_DISCOUNT_PERCENT, 50)

    def test_cr1_item_group_defaults_and_meta_ordering_unchanged(self):
        self.assertEqual(self.group.sort_order, 0)
        self.assertEqual(self.group.description, "")
        self.assertEqual(ItemGroup._meta.ordering, ["name"])

    def test_cr10_cr11_item_sale_status_display_unit_and_self_declaration_defaults(self):
        self.assertEqual(self.item.sale_status, Item.SaleStatus.ON_SALE)
        self.assertEqual(Item.SaleStatus.ON_SALE, "ON_SALE")
        self.assertEqual(Item.SaleStatus.COMING_SOON, "COMING_SOON")
        self.assertEqual(self.item.display_unit, "")
        self.assertEqual(self.item.self_declaration_no, "")
        self.assertIsNone(self.item.self_declaration_date)

    def test_cr8_sales_order_line_list_rate_nullable_by_default(self):
        customer = Customer.objects.create(name="Khách Giả", phone="0900000101")
        order = SalesOrder.objects.create(
            code="SO261221-TEST01",
            customer=customer,
            delivery_address="10 Đường Giả, Phan Thiết",
            phone="0900000101",
            total_amount=Decimal("150000.00"),
        )
        legacy_line = SalesOrderLine.objects.create(
            order=order,
            item=self.item,
            qty=Decimal("1.000"),
            rate=Decimal("150000.00"),
            amount=Decimal("150000.00"),
        )
        self.assertIsNone(legacy_line.list_rate)

        promo_line = SalesOrderLine.objects.create(
            order=order,
            item=self.item,
            qty=Decimal("1.000"),
            rate=Decimal("150000.00"),
            list_rate=Decimal("200000.00"),
            amount=Decimal("150000.00"),
        )
        promo_line.refresh_from_db()
        self.assertEqual(promo_line.list_rate, Decimal("200000.00"))

    def test_cr5_item_promotion_defaults_ordering_and_protect_fks(self):
        first = ItemPromotion.objects.create(
            item=self.item,
            sale_price=Decimal("150000.00"),
            start_date=datetime.date(2026, 12, 21),
            end_date=datetime.date(2026, 12, 22),
            created_by=self.owner_user,
        )
        second = ItemPromotion.objects.create(
            item=self.item,
            sale_price=Decimal("140000.00"),
            start_date=datetime.date(2026, 12, 21),
            end_date=datetime.date(2026, 12, 23),
            created_by=self.owner_user,
        )
        later = ItemPromotion.objects.create(
            item=self.item,
            sale_price=Decimal("160000.00"),
            start_date=datetime.date(2026, 12, 25),
            end_date=datetime.date(2026, 12, 26),
        )
        self.assertIsNone(first.ended_at)
        self.assertIsNone(first.cancelled_at)
        self.assertEqual(first.end_reason, "")
        self.assertEqual(first.end_reason_note, "")
        self.assertIsNotNone(first.created_at)
        self.assertIsNone(later.created_by)
        self.assertEqual(list(self.item.promotions.all()), [later, second, first])

        with self.assertRaises(ProtectedError):
            self.item.delete()
        with self.assertRaises(ProtectedError):
            self.owner_user.delete()

    def test_cr5_ac16_permissions_have_no_delete_and_match_group_grants(self):
        self.assertEqual(ItemPromotion._meta.default_permissions, ("add", "change", "view"))
        codenames = set(
            Permission.objects.filter(
                content_type__app_label="catalog",
                content_type__model="itempromotion",
            ).values_list("codename", flat=True)
        )
        self.assertEqual(codenames, {"add_itempromotion", "change_itempromotion", "view_itempromotion"})
        self.assertNotIn("delete_itempromotion", codenames)

        def held_by(role_name):
            return set(
                Group.objects.get(name=role_name)
                .permissions.filter(content_type__app_label="catalog", content_type__model="itempromotion")
                .values_list("codename", flat=True)
            )

        self.assertEqual(held_by(roles.OWNER), {"add_itempromotion", "change_itempromotion", "view_itempromotion"})
        self.assertEqual(held_by(roles.MANAGER), {"view_itempromotion"})
        for other_role in (roles.WAREHOUSE_STAFF, roles.DELIVERY_STAFF, roles.CUSTOMER_SERVICE):
            self.assertEqual(held_by(other_role), set(), other_role)

    def test_cr5_ac17_status_at_and_is_in_effect_respect_vietnam_day_boundary(self):
        promo = ItemPromotion.objects.create(
            item=self.item,
            sale_price=Decimal("150000.00"),
            start_date=datetime.date(2026, 12, 21),
            end_date=datetime.date(2026, 12, 21),
        )
        # 2026-12-20 23:59:59 giờ VN = 2026-12-20 16:59:59 UTC -> sắp chạy
        before_start_utc = datetime.datetime(2026, 12, 20, 16, 59, 59, tzinfo=datetime.timezone.utc)
        self.assertEqual(promo.status_at(before_start_utc), "scheduled")
        self.assertFalse(promo.is_in_effect(before_start_utc))

        # 2026-12-21 00:00:00 giờ VN = 2026-12-20 17:00:00 UTC -> đang chạy
        at_start_utc = datetime.datetime(2026, 12, 20, 17, 0, 0, tzinfo=datetime.timezone.utc)
        self.assertEqual(promo.status_at(at_start_utc), "running")
        self.assertTrue(promo.is_in_effect(at_start_utc))

        # 2026-12-21 23:59:59 giờ VN = 2026-12-21 16:59:59 UTC -> vẫn đang chạy
        last_second_utc = datetime.datetime(2026, 12, 21, 16, 59, 59, tzinfo=datetime.timezone.utc)
        self.assertEqual(promo.status_at(last_second_utc), "running")
        self.assertTrue(promo.is_in_effect(last_second_utc))

        # 2026-12-22 00:00:00 giờ VN = 2026-12-21 17:00:00 UTC -> tự hết hạn, không cần job
        after_end_utc = datetime.datetime(2026, 12, 21, 17, 0, 0, tzinfo=datetime.timezone.utc)
        self.assertEqual(promo.status_at(after_end_utc), "ended")
        self.assertFalse(promo.is_in_effect(after_end_utc))
        self.assertEqual(promo.effective_end_date(), datetime.date(2026, 12, 21))

    def test_cr5_ac13_ac14_ended_early_cancelled_and_effective_end_date(self):
        # Kết thúc sớm lúc 01:00 ngày 22/12 giờ VN (= 18:00 ngày 21/12 UTC)
        ended_early_utc = datetime.datetime(2026, 12, 21, 18, 0, 0, tzinfo=datetime.timezone.utc)
        promo = ItemPromotion.objects.create(
            item=self.item,
            sale_price=Decimal("150000.00"),
            start_date=datetime.date(2026, 12, 21),
            end_date=datetime.date(2026, 12, 25),
            ended_at=ended_early_utc,
            end_reason=ItemPromotion.EndReason.OUT_OF_STOCK,
        )
        self.assertEqual(promo.status_at(ended_early_utc), "ended_early")
        self.assertFalse(promo.is_in_effect(ended_early_utc))
        # Trước thời điểm ended_at một giây thì tại mốc đó vẫn còn hiệu lực
        one_sec_before = datetime.datetime(2026, 12, 21, 17, 59, 59, tzinfo=datetime.timezone.utc)
        self.assertTrue(promo.is_in_effect(one_sec_before))
        # effective_end_date lấy theo ngày giờ VN (22/12), không phải ngày UTC (21/12)
        self.assertEqual(promo.effective_end_date(), datetime.date(2026, 12, 22))

        cancelled = ItemPromotion.objects.create(
            item=self.item,
            sale_price=Decimal("150000.00"),
            start_date=datetime.date(2026, 12, 24),
            end_date=datetime.date(2026, 12, 26),
            cancelled_at=datetime.datetime(2026, 12, 21, 2, 0, 0, tzinfo=datetime.timezone.utc),
        )
        self.assertEqual(
            cancelled.status_at(datetime.datetime(2026, 12, 25, 2, 0, 0, tzinfo=datetime.timezone.utc)),
            "cancelled",
        )
        self.assertFalse(
            cancelled.is_in_effect(datetime.datetime(2026, 12, 25, 2, 0, 0, tzinfo=datetime.timezone.utc))
        )

    def test_cr5_ac17_default_now_honors_timezone_now_patch_and_index_present(self):
        promo = ItemPromotion.objects.create(
            item=self.item,
            sale_price=Decimal("150000.00"),
            start_date=datetime.date(2026, 12, 21),
            end_date=datetime.date(2026, 12, 21),
        )
        with mock.patch(
            "django.utils.timezone.now",
            return_value=datetime.datetime(2026, 12, 21, 16, 59, 59, tzinfo=datetime.timezone.utc),
        ):
            self.assertEqual(promo.status_at(), "running")
            self.assertTrue(promo.is_in_effect())
        with mock.patch(
            "django.utils.timezone.now",
            return_value=datetime.datetime(2026, 12, 21, 17, 0, 0, tzinfo=datetime.timezone.utc),
        ):
            self.assertEqual(promo.status_at(), "ended")
            self.assertFalse(promo.is_in_effect())

        index_fields = [idx.fields for idx in ItemPromotion._meta.indexes]
        self.assertIn(["item", "start_date"], index_fields)

    def test_cr5_end_reason_note_validator_blocks_long_digit_runs_and_over_200_chars(self):
        for bad_note in ("Gọi khách số 0900000101", "Chuyển khoản 0900 000 101"):
            promo = ItemPromotion(
                item=self.item,
                sale_price=Decimal("150000.00"),
                start_date=datetime.date(2026, 12, 21),
                end_date=datetime.date(2026, 12, 22),
                end_reason=ItemPromotion.EndReason.OTHER,
                end_reason_note=bad_note,
            )
            with self.assertRaises(ValidationError) as ctx:
                promo.full_clean()
            self.assertEqual(
                ctx.exception.message_dict["end_reason_note"],
                ["Không ghi số điện thoại hay số tài khoản vào ghi chú."],
            )

        too_long = ItemPromotion(
            item=self.item,
            sale_price=Decimal("150000.00"),
            start_date=datetime.date(2026, 12, 21),
            end_date=datetime.date(2026, 12, 22),
            end_reason=ItemPromotion.EndReason.OTHER,
            end_reason_note="a" * 201,
        )
        with self.assertRaises(ValidationError) as ctx_len:
            too_long.full_clean()
        self.assertIn("end_reason_note", ctx_len.exception.message_dict)

        valid_promo = ItemPromotion(
            item=self.item,
            sale_price=Decimal("150000.00"),
            start_date=datetime.date(2026, 12, 21),
            end_date=datetime.date(2026, 12, 22),
            end_reason=ItemPromotion.EndReason.OTHER,
            end_reason_note="Đổi mẻ hàng chiều, còn 3 khay",
        )
        valid_promo.full_clean()
