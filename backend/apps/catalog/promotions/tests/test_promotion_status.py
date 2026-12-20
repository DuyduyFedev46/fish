"""
Kiểm 5 trạng thái kỳ giá khuyến mãi theo ngày Việt Nam và lọc `?status=` trên API ERP
(CR-5-AC1, AC2, AC13, AC14, AC17, AC18; BR-DM-37/39/44; 02b §3.6, §11). Chỉ dùng dữ liệu giả.
"""
import datetime
from decimal import Decimal
from unittest import mock

from django.test import TestCase

from apps.accounts import roles
from apps.catalog.models import Item, ItemGroup, ItemPrice, ItemPromotion, PriceList
from apps.common.tests.fixtures import client_for, make_user

PROMOTIONS_URL = "/api/catalog/item-promotions/"
ITEMS_URL = "/api/catalog/items/"

# Hôm nay cố định: 2026-12-21 10:00 giờ VN = 2026-12-21 03:00 UTC.
FIXED_NOW_UTC = datetime.datetime(2026, 12, 21, 3, 0, 0, tzinfo=datetime.timezone.utc)


class PromotionStatusTests(TestCase):
    def setUp(self):
        self.owner = make_user("status_owner", roles.OWNER)
        self.manager = make_user("status_manager", roles.MANAGER)
        self.group = ItemGroup.objects.create(name="Cá biển")
        self.item_running = Item.objects.create(code="CA-THU", name="Cá thu", item_group=self.group)
        self.item_scheduled = Item.objects.create(code="CA-CHIM", name="Cá chim", item_group=self.group)
        self.item_ended = Item.objects.create(code="MUC-ONG", name="Mực ống", item_group=self.group)
        self.price_list = PriceList.objects.create(name="Bán lẻ", is_default=True)
        for item in (self.item_running, self.item_scheduled, self.item_ended):
            ItemPrice.objects.create(
                price_list=self.price_list,
                item=item,
                rate=Decimal("200000"),
                valid_from=datetime.date(2026, 12, 1),
            )

    def test_cr5_five_statuses_and_api_status_filter_follow_vietnam_date(self):
        ended_promo = ItemPromotion.objects.create(
            item=self.item_ended,
            sale_price=Decimal("150000"),
            start_date=datetime.date(2026, 12, 15),
            end_date=datetime.date(2026, 12, 20),
            created_by=self.owner,
        )
        ended_early_promo = ItemPromotion.objects.create(
            item=self.item_ended,
            sale_price=Decimal("155000"),
            start_date=datetime.date(2026, 12, 21),
            end_date=datetime.date(2026, 12, 25),
            ended_at=datetime.datetime(2026, 12, 21, 2, 0, 0, tzinfo=datetime.timezone.utc),
            end_reason=ItemPromotion.EndReason.OUT_OF_STOCK,
            created_by=self.owner,
        )
        running_promo = ItemPromotion.objects.create(
            item=self.item_running,
            sale_price=Decimal("150000"),
            start_date=datetime.date(2026, 12, 21),
            end_date=datetime.date(2026, 12, 22),
            created_by=self.owner,
        )
        scheduled_promo = ItemPromotion.objects.create(
            item=self.item_scheduled,
            sale_price=Decimal("160000"),
            start_date=datetime.date(2026, 12, 24),
            end_date=datetime.date(2026, 12, 26),
            created_by=self.owner,
        )
        cancelled_promo = ItemPromotion.objects.create(
            item=self.item_scheduled,
            sale_price=Decimal("165000"),
            start_date=datetime.date(2026, 12, 27),
            end_date=datetime.date(2026, 12, 28),
            cancelled_at=datetime.datetime(2026, 12, 21, 1, 0, 0, tzinfo=datetime.timezone.utc),
            created_by=self.owner,
        )

        with mock.patch("django.utils.timezone.now", return_value=FIXED_NOW_UTC):
            expected_by_status = {
                "ended": [ended_promo.pk],
                "ended_early": [ended_early_promo.pk],
                "running": [running_promo.pk],
                "scheduled": [scheduled_promo.pk],
                "cancelled": [cancelled_promo.pk],
            }
            for status_key, expected_ids in expected_by_status.items():
                resp = client_for(self.manager).get(PROMOTIONS_URL, {"status": status_key})
                self.assertEqual(resp.status_code, 200, (status_key, resp.content))
                rows = resp.json()["results"]
                self.assertEqual([row["id"] for row in rows], expected_ids, status_key)
                self.assertTrue(all(row["status"] == status_key for row in rows))

            # Lọc danh sách món `on_promotion=1` chỉ lấy món có kỳ `running` hôm nay.
            resp_on = client_for(self.manager).get(ITEMS_URL, {"on_promotion": "1"})
            self.assertEqual(resp_on.status_code, 200, resp_on.content)
            self.assertEqual(
                {row["id"] for row in resp_on.json()["results"]},
                {self.item_running.pk},
            )
            resp_off = client_for(self.manager).get(ITEMS_URL, {"on_promotion": "0"})
            self.assertEqual(resp_off.status_code, 200, resp_off.content)
            self.assertEqual(
                {row["id"] for row in resp_off.json()["results"]},
                {self.item_scheduled.pk, self.item_ended.pk},
            )

    def test_cr5_ac17_midnight_vietnam_boundary_transitions_running_to_ended_without_job(self):
        promo = ItemPromotion.objects.create(
            item=self.item_running,
            sale_price=Decimal("150000"),
            start_date=datetime.date(2026, 12, 21),
            end_date=datetime.date(2026, 12, 21),
            created_by=self.owner,
        )
        # 2026-12-21 23:59:59 giờ VN = 2026-12-21 16:59:59 UTC -> còn đang chạy
        last_sec_utc = datetime.datetime(2026, 12, 21, 16, 59, 59, tzinfo=datetime.timezone.utc)
        with mock.patch("django.utils.timezone.now", return_value=last_sec_utc):
            detail = client_for(self.owner).get(f"{PROMOTIONS_URL}{promo.pk}/")
            self.assertEqual(detail.status_code, 200, detail.content)
            self.assertEqual(detail.json()["status"], "running")
            on_items = client_for(self.owner).get(ITEMS_URL, {"on_promotion": "1"}).json()["results"]
            self.assertEqual([row["id"] for row in on_items], [self.item_running.pk])

        # 2026-12-22 00:00:00 giờ VN = 2026-12-21 17:00:00 UTC -> tự sang `ended`, DB không sửa
        next_day_utc = datetime.datetime(2026, 12, 21, 17, 0, 0, tzinfo=datetime.timezone.utc)
        with mock.patch("django.utils.timezone.now", return_value=next_day_utc):
            detail = client_for(self.owner).get(f"{PROMOTIONS_URL}{promo.pk}/")
            self.assertEqual(detail.status_code, 200, detail.content)
            self.assertEqual(detail.json()["status"], "ended")
            on_items = client_for(self.owner).get(ITEMS_URL, {"on_promotion": "1"}).json()["results"]
            self.assertEqual(on_items, [])

        promo.refresh_from_db()
        self.assertIsNone(promo.ended_at)
        self.assertIsNone(promo.cancelled_at)

    def test_cr5_invalid_status_or_on_promotion_filter_returns_400_without_echo(self):
        for url, param, bad in (
            (PROMOTIONS_URL, "status", "<script>bad</script>"),
            (PROMOTIONS_URL, "item", "abc"),
            (PROMOTIONS_URL, "item", "-5"),
            (ITEMS_URL, "on_promotion", "maybe<script>"),
        ):
            resp = client_for(self.owner).get(url, {param: bad})
            self.assertEqual(resp.status_code, 400, (url, param, resp.content))
            self.assertEqual(resp.json()["code"], "INVALID_FILTER")
            self.assertNotIn(bad, resp.json()["detail"])
