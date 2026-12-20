"""
Kiểm API ERP `/api/catalog/item-promotions/` cho CR-5 AC1…AC22
(BR-DM-37, 39, 43, 44; L2, L3, L7; 02b §3.6, §5, §8 R6/R8/R9/R11, §9 TL-1/TL-5/TL-10).
Chỉ dùng dữ liệu giả (bất biến 9).
"""
import datetime
import inspect
import json
from decimal import Decimal
from unittest import mock

from django.contrib.auth.models import User
from django.test import TestCase

from apps.accounts import roles
from apps.accounts.models import AuditLog, StaffProfile
from apps.catalog.models import BundleLine, Item, ItemGroup, ItemPrice, ItemPromotion, PriceList
from apps.common.audit import NOTE_PRESENT_LABEL
from apps.common.tests.fixtures import client_for, make_user

URL = "/api/catalog/item-promotions/"
PREVIEW_URL = "/api/catalog/item-promotions/preview/"
ITEMS_URL = "/api/catalog/items/"

# Hôm nay cố định: 2026-12-21 09:00 giờ VN = 2026-12-21 02:00 UTC.
NOW_DEC_21 = datetime.datetime(2026, 12, 21, 2, 0, 0, tzinfo=datetime.timezone.utc)

EXPECTED_OWNER_KEYS = {
    "id",
    "item",
    "item_code",
    "sale_price",
    "start_date",
    "end_date",
    "status",
    "list_price",
    "discount_amount",
    "discount_percent",
    "compare_at_price",
    "over_half_warning",
    "below_cost_warning",
    "created_by_name",
    "created_at",
    "ended_at",
    "end_reason",
    "end_reason_note",
    "cancelled_at",
}


class PromotionApiTests(TestCase):
    def setUp(self):
        self.owner = make_user("owner_cr5", roles.OWNER)
        StaffProfile.objects.create(user=self.owner, display_name="Chủ vựa")
        self.manager = make_user("manager_cr5", roles.MANAGER)
        StaffProfile.objects.create(user=self.manager, display_name="Quản lý Giả")
        self.warehouse_staff = make_user("warehouse_cr5", roles.WAREHOUSE_STAFF)
        self.courier = make_user("courier_cr5", roles.DELIVERY_STAFF)
        self.customer_service = make_user("cs_cr5", roles.CUSTOMER_SERVICE)
        self.no_group = User.objects.create_user("nogroup_cr5", password="x")

        self.group = ItemGroup.objects.create(name="Cá")
        self.item = Item.objects.create(code="CA-THU", name="Cá thu", item_group=self.group)
        self.price_list = PriceList.objects.create(name="Bán lẻ", is_default=True)
        self.base_price = ItemPrice.objects.create(
            price_list=self.price_list,
            item=self.item,
            rate=Decimal("200000"),
            valid_from=datetime.date(2026, 12, 1),
        )

    def _post(self, user, payload, url=URL):
        return client_for(user).post(url, payload, format="json")

    def _patch(self, user, promo_id, payload):
        return client_for(user).patch(f"{URL}{promo_id}/", payload, format="json")

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr5_ac1_create_running_promotion_preserves_item_price(self, _mock_now):
        price_count_before = ItemPrice.objects.count()
        resp = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "150000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-21",
            },
        )
        self.assertEqual(resp.status_code, 201, resp.content)
        body = resp.json()
        self.assertEqual(set(body), EXPECTED_OWNER_KEYS)
        self.assertEqual(body["item"], self.item.pk)
        self.assertEqual(body["item_code"], "CA-THU")
        self.assertEqual(body["sale_price"], "150000")
        self.assertEqual(body["start_date"], "2026-12-21")
        self.assertEqual(body["end_date"], "2026-12-21")
        self.assertEqual(body["status"], "running")
        self.assertEqual(body["list_price"], "200000")
        self.assertEqual(body["discount_amount"], "50000")
        self.assertEqual(body["discount_percent"], 25)
        self.assertEqual(body["compare_at_price"], "200000")
        self.assertFalse(body["over_half_warning"])
        self.assertEqual(body["created_by_name"], "Chủ vựa")
        self.assertIsNotNone(body["created_at"])
        self.assertIsNone(body["ended_at"])
        self.assertIsNone(body["end_reason"])
        self.assertEqual(body["end_reason_note"], "")
        self.assertIsNone(body["cancelled_at"])

        # Giá niêm yết giữ nguyên, không tạo ItemPrice mới.
        self.assertEqual(ItemPrice.objects.count(), price_count_before)
        self.base_price.refresh_from_db()
        self.assertEqual(self.base_price.rate, Decimal("200000"))
        self.assertIsNone(self.base_price.valid_upto)

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr5_ac2_schedule_future_promotion(self, _mock_now):
        running = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "150000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-21",
            },
        )
        self.assertEqual(running.status_code, 201, running.content)
        scheduled = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "160000",
                "start_date": "2026-12-24",
                "end_date": "2026-12-26",
            },
        )
        self.assertEqual(scheduled.status_code, 201, scheduled.content)
        body = scheduled.json()
        self.assertEqual(body["status"], "scheduled")
        self.assertEqual(body["discount_amount"], "40000")
        self.assertEqual(body["discount_percent"], 20)
        # Trong 7 ngày trước 24/12 (17/12..23/12) có kỳ ngày 21/12 nên giá gạch của kỳ sau là null (L4).
        self.assertIsNone(body["compare_at_price"])

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr5_ac3_create_promotion_for_bundle_does_not_alter_component_price(self, _mock_now):
        combo = Item.objects.create(
            code="CB-LAU",
            name="Combo lẩu",
            item_group=self.group,
            item_type=Item.ItemType.BUNDLE,
        )
        BundleLine.objects.create(bundle=combo, component=self.item, qty_per_bundle=Decimal("1.500"))
        ItemPrice.objects.create(
            price_list=self.price_list,
            item=combo,
            rate=Decimal("450000"),
            valid_from=datetime.date(2026, 12, 1),
        )
        resp = self._post(
            self.owner,
            {
                "item": combo.pk,
                "sale_price": "399000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-23",
            },
        )
        self.assertEqual(resp.status_code, 201, resp.content)
        self.assertEqual(resp.json()["sale_price"], "399000")
        self.assertEqual(resp.json()["list_price"], "450000")
        self.assertEqual(resp.json()["discount_amount"], "51000")
        self.assertEqual(resp.json()["discount_percent"], 11)  # floor(51000 * 100 / 450000) = 11
        self.base_price.refresh_from_db()
        self.assertEqual(self.base_price.rate, Decimal("200000"))

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr5_ac4_rejects_sale_price_not_lower_than_list_price_on_any_day(self, _mock_now):
        for bad_price in ("200000", "210000"):
            resp = self._post(
                self.owner,
                {
                    "item": self.item.pk,
                    "sale_price": bad_price,
                    "start_date": "2026-12-21",
                    "end_date": "2026-12-21",
                },
            )
            self.assertEqual(resp.status_code, 400, (bad_price, resp.content))
            self.assertEqual(resp.json(), {"sale_price": ["Giá khuyến mãi phải thấp hơn giá niêm yết."]})

        # TL-10: ngày đầu thấp hơn (200k), nhưng từ 25/12 giá niêm yết hạ xuống 150k -> đặt 150k cho 23/12..27/12 bị chặn.
        self.base_price.valid_upto = datetime.date(2026, 12, 24)
        self.base_price.save(update_fields=["valid_upto"])
        ItemPrice.objects.create(
            price_list=self.price_list,
            item=self.item,
            rate=Decimal("150000"),
            valid_from=datetime.date(2026, 12, 25),
        )
        resp = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "150000",
                "start_date": "2026-12-23",
                "end_date": "2026-12-27",
            },
        )
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertEqual(resp.json(), {"sale_price": ["Giá khuyến mãi phải thấp hơn giá niêm yết."]})
        self.assertEqual(ItemPromotion.objects.count(), 0)

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr5_ac5_rejects_non_positive_or_non_integer_sale_price(self, _mock_now):
        for bad_price in (0, "0", "-1000", "150000.5", "abc", "", None, True, False):
            resp = self._post(
                self.owner,
                {
                    "item": self.item.pk,
                    "sale_price": bad_price,
                    "start_date": "2026-12-21",
                    "end_date": "2026-12-21",
                },
            )
            self.assertEqual(resp.status_code, 400, (bad_price, resp.content))
            self.assertEqual(
                resp.json(),
                {"sale_price": ["Giá khuyến mãi là số nguyên đồng lớn hơn 0."]},
                bad_price,
            )
        self.assertEqual(ItemPromotion.objects.count(), 0)

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr5_ac6_requires_end_date(self, _mock_now):
        for payload in (
            {"item": self.item.pk, "sale_price": "150000", "start_date": "2026-12-21"},
            {"item": self.item.pk, "sale_price": "150000", "start_date": "2026-12-21", "end_date": ""},
            {"item": self.item.pk, "sale_price": "150000", "start_date": "2026-12-21", "end_date": None},
        ):
            resp = self._post(self.owner, payload)
            self.assertEqual(resp.status_code, 400, resp.content)
            self.assertEqual(resp.json(), {"end_date": ["Nhập ngày kết thúc khuyến mãi."]})
        self.assertEqual(ItemPromotion.objects.count(), 0)

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr5_ac7_rejects_end_before_start_or_past_start_date(self, _mock_now):
        resp_order = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "150000",
                "start_date": "2026-12-25",
                "end_date": "2026-12-24",
            },
        )
        self.assertEqual(resp_order.status_code, 400, resp_order.content)
        self.assertEqual(resp_order.json(), {"end_date": ["Ngày kết thúc phải từ ngày bắt đầu trở đi."]})

        resp_past = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "150000",
                "start_date": "2026-12-20",
                "end_date": "2026-12-22",
            },
        )
        self.assertEqual(resp_past.status_code, 400, resp_past.content)
        self.assertEqual(resp_past.json(), {"start_date": ["Ngày bắt đầu phải từ hôm nay trở đi."]})
        self.assertEqual(ItemPromotion.objects.count(), 0)

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr5_ac8_rejects_overlapping_promotions_but_allows_after_cancel_or_early_end(self, _mock_now):
        created = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "150000",
                "start_date": "2026-12-24",
                "end_date": "2026-12-26",
            },
        )
        self.assertEqual(created.status_code, 201, created.content)
        promo_id = created.json()["id"]

        # Chạm đúng ngày 26/12 -> chồng kỳ
        overlap = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "155000",
                "start_date": "2026-12-26",
                "end_date": "2026-12-28",
            },
        )
        self.assertEqual(overlap.status_code, 400, overlap.content)
        self.assertEqual(
            overlap.json(),
            {"start_date": ["Đã có kỳ khuyến mãi khác trong khoảng ngày này."]},
        )

        # Huỷ kỳ sắp chạy rồi tạo lại trùng khoảng ngày -> được (TL-5)
        self.assertEqual(client_for(self.owner).post(f"{URL}{promo_id}/cancel/").status_code, 200)
        recreated = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "155000",
                "start_date": "2026-12-26",
                "end_date": "2026-12-28",
            },
        )
        self.assertEqual(recreated.status_code, 201, recreated.content)

        # Kỳ đang chạy kết thúc sớm hôm nay -> tạo kỳ mới ngay hôm nay được (TL-5)
        running = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "150000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-23",
            },
        )
        self.assertEqual(running.status_code, 201, running.content)
        end_resp = self._post(
            self.owner,
            {"end_reason": "out_of_stock"},
            url=f"{URL}{running.json()['id']}/end/",
        )
        self.assertEqual(end_resp.status_code, 200, end_resp.content)
        replacement = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "145000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-22",
            },
        )
        self.assertEqual(replacement.status_code, 201, replacement.content)

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr5_ac9_rejects_when_item_lacks_list_price_for_full_range(self, _mock_now):
        squid = Item.objects.create(code="MUC-ONG", name="Mực ống", item_group=self.group)
        ItemPrice.objects.create(
            price_list=self.price_list,
            item=squid,
            rate=Decimal("250000"),
            valid_from=datetime.date(2026, 12, 1),
            valid_upto=datetime.date(2026, 12, 24),
        )
        resp = self._post(
            self.owner,
            {
                "item": squid.pk,
                "sale_price": "200000",
                "start_date": "2026-12-23",
                "end_date": "2026-12-27",
            },
        )
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertEqual(
            resp.json(),
            {"end_date": ["Món chưa có giá niêm yết cho cả khoảng ngày khuyến mãi."]},
        )
        self.assertEqual(ItemPromotion.objects.count(), 0)

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr5_ac10_over_half_warning_does_not_block_and_preview_writes_nothing(self, _mock_now):
        audit_before = AuditLog.objects.count()
        preview = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "90000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-21",
            },
            url=PREVIEW_URL,
        )
        self.assertEqual(preview.status_code, 200, preview.content)
        p_body = preview.json()
        self.assertEqual(set(p_body), EXPECTED_OWNER_KEYS)
        self.assertIsNone(p_body["id"])
        self.assertTrue(p_body["over_half_warning"])
        self.assertEqual(p_body["discount_percent"], 55)
        self.assertEqual(ItemPromotion.objects.count(), 0)
        self.assertEqual(AuditLog.objects.count(), audit_before)

        # Lưu thật với -55% vẫn trả 201 (L3: nhắc, không chặn).
        created = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "90000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-21",
            },
        )
        self.assertEqual(created.status_code, 201, created.content)
        self.assertTrue(created.json()["over_half_warning"])

        # Đúng 50% (100.000 trên 200.000) -> không cảnh báo "trên 50%".
        exact_half = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "100000",
                "start_date": "2026-12-23",
                "end_date": "2026-12-23",
            },
            url=PREVIEW_URL,
        )
        self.assertEqual(exact_half.status_code, 200, exact_half.content)
        self.assertFalse(exact_half.json()["over_half_warning"])

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr5_ac11_ac12_update_running_promotion_allows_favorable_and_blocks_unfavorable(self, _mock_now):
        created = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "150000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-21",
            },
        )
        promo_id = created.json()["id"]

        # AC11: hạ giá còn 140.000 và gia hạn tới 23/12 -> thành công + ghi AuditLog trước -> sau
        patched = self._patch(self.owner, promo_id, {"sale_price": "140000", "end_date": "2026-12-23"})
        self.assertEqual(patched.status_code, 200, patched.content)
        self.assertEqual(patched.json()["sale_price"], "140000")
        self.assertEqual(patched.json()["end_date"], "2026-12-23")
        log = AuditLog.objects.get(action="update_itempromotion")
        self.assertEqual(
            log.changes,
            {
                "sale_price": {"from": "150000", "to": "140000"},
                "end_date": {"from": "2026-12-21", "to": "2026-12-23"},
            },
        )

        # Gửi lại giá trị không đổi -> không sinh thêm AuditLog
        noop = self._patch(self.owner, promo_id, {"sale_price": "140000"})
        self.assertEqual(noop.status_code, 200, noop.content)
        self.assertEqual(AuditLog.objects.filter(action="update_itempromotion").count(), 1)

        # AC12: nâng giá, rút ngày kết thúc, đổi ngày bắt đầu đều bị chặn theo đúng trường bất lợi
        expected_msg = [
            "Kỳ đang chạy chỉ được hạ giá hoặc gia hạn. Muốn đổi khác thì kết thúc kỳ này và tạo kỳ mới."
        ]
        raise_price = self._patch(self.owner, promo_id, {"sale_price": "160000"})
        self.assertEqual(raise_price.status_code, 400, raise_price.content)
        self.assertEqual(raise_price.json(), {"sale_price": expected_msg})

        shorten_end = self._patch(self.owner, promo_id, {"end_date": "2026-12-22"})
        self.assertEqual(shorten_end.status_code, 400, shorten_end.content)
        self.assertEqual(shorten_end.json(), {"end_date": expected_msg})

        change_start = self._patch(self.owner, promo_id, {"start_date": "2026-12-22"})
        self.assertEqual(change_start.status_code, 400, change_start.content)
        self.assertEqual(change_start.json(), {"start_date": expected_msg})

        # Huỷ kỳ đang chạy cũng bị chặn
        cancel_running = client_for(self.owner).post(f"{URL}{promo_id}/cancel/")
        self.assertEqual(cancel_running.status_code, 400, cancel_running.content)

        promo = ItemPromotion.objects.get(pk=promo_id)
        self.assertEqual(promo.sale_price, Decimal("140000"))
        self.assertEqual(promo.end_date, datetime.date(2026, 12, 23))
        self.assertIsNone(promo.cancelled_at)

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr5_ac13_update_and_cancel_scheduled_promotion(self, _mock_now):
        created = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "160000",
                "start_date": "2026-12-24",
                "end_date": "2026-12-26",
            },
        )
        promo_id = created.json()["id"]

        # Sửa tự do cả tăng giá (vẫn < 200k) và rút ngắn ngày trên kỳ sắp chạy
        patched = self._patch(
            self.owner,
            promo_id,
            {"sale_price": "170000", "start_date": "2026-12-25", "end_date": "2026-12-25"},
        )
        self.assertEqual(patched.status_code, 200, patched.content)
        self.assertEqual(patched.json()["sale_price"], "170000")
        self.assertEqual(patched.json()["start_date"], "2026-12-25")
        self.assertEqual(patched.json()["end_date"], "2026-12-25")

        # Kết thúc sớm kỳ chưa chạy -> 400
        end_scheduled = self._post(self.owner, {"end_reason": "out_of_stock"}, url=f"{URL}{promo_id}/end/")
        self.assertEqual(end_scheduled.status_code, 400, end_scheduled.content)

        # Huỷ kỳ sắp chạy -> 200 `cancelled`, bản ghi vẫn còn trong DB, có AuditLog
        cancelled = client_for(self.owner).post(f"{URL}{promo_id}/cancel/")
        self.assertEqual(cancelled.status_code, 200, cancelled.content)
        self.assertEqual(cancelled.json()["status"], "cancelled")
        self.assertIsNotNone(cancelled.json()["cancelled_at"])
        self.assertTrue(ItemPromotion.objects.filter(pk=promo_id).exists())
        self.assertTrue(AuditLog.objects.filter(action="cancel_itempromotion", object_id=str(promo_id)).exists())

        # Đã huỷ rồi thì không sửa / huỷ lại được nữa
        edit_cancelled = self._patch(self.owner, promo_id, {"sale_price": "150000"})
        self.assertEqual(edit_cancelled.status_code, 400, edit_cancelled.content)
        self.assertEqual(edit_cancelled.json()["detail"], "Kỳ khuyến mãi đã kết thúc, không sửa được.")

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr5_ac14_ac15_end_early_requires_reason_and_scrubs_note_from_audit(self, _mock_now):
        first = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "150000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-25",
            },
        )
        first_id = first.json()["id"]

        # AC14: hết hàng -> kết thúc sớm thành công
        ended = self._post(self.owner, {"end_reason": "out_of_stock"}, url=f"{URL}{first_id}/end/")
        self.assertEqual(ended.status_code, 200, ended.content)
        e_body = ended.json()
        self.assertEqual(e_body["status"], "ended_early")
        self.assertEqual(e_body["end_reason"], "out_of_stock")
        self.assertEqual(e_body["ended_at"], "2026-12-21T02:00:00Z")
        promo = ItemPromotion.objects.get(pk=first_id)
        self.assertFalse(promo.is_in_effect(NOW_DEC_21))

        # Kỳ đã kết thúc sớm không sửa tiếp được
        after_end_patch = self._patch(self.owner, first_id, {"sale_price": "140000"})
        self.assertEqual(after_end_patch.status_code, 400)
        self.assertEqual(after_end_patch.json()["detail"], "Kỳ khuyến mãi đã kết thúc, không sửa được.")

        # Tạo kỳ mới để test AC15 ("other" + ghi chú, chặn ghi chú rỗng / SĐT / quá 200 ký tự)
        second = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "145000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-23",
            },
        )
        second_id = second.json()["id"]

        missing_note = self._post(
            self.owner,
            {"end_reason": "other", "end_reason_note": "   "},
            url=f"{URL}{second_id}/end/",
        )
        self.assertEqual(missing_note.status_code, 400, missing_note.content)
        self.assertEqual(missing_note.json(), {"end_reason_note": ["Ghi lý do kết thúc sớm."]})

        phone_note = self._post(
            self.owner,
            {"end_reason": "other", "end_reason_note": "Gọi khách 0900000101"},
            url=f"{URL}{second_id}/end/",
        )
        self.assertEqual(phone_note.status_code, 400, phone_note.content)
        self.assertIn("end_reason_note", phone_note.json())

        long_note = self._post(
            self.owner,
            {"end_reason": "other", "end_reason_note": "x" * 201},
            url=f"{URL}{second_id}/end/",
        )
        self.assertEqual(long_note.status_code, 400, long_note.content)
        self.assertIn("end_reason_note", long_note.json())

        raw_secret_note = "Đổi mẻ hàng buổi chiều của Anh Giả"
        ok_other = self._post(
            self.owner,
            {"end_reason": "other", "end_reason_note": raw_secret_note},
            url=f"{URL}{second_id}/end/",
        )
        self.assertEqual(ok_other.status_code, 200, ok_other.content)
        self.assertEqual(ok_other.json()["end_reason"], "other")
        self.assertEqual(ok_other.json()["end_reason_note"], raw_secret_note)

        audit_log = AuditLog.objects.get(action="end_itempromotion", object_id=str(second_id))
        self.assertEqual(audit_log.actor, self.owner)
        self.assertEqual(audit_log.note, NOTE_PRESENT_LABEL)
        audit_dump = json.dumps(
            {"note": audit_log.note, "changes": audit_log.changes, "repr": audit_log.object_repr},
            ensure_ascii=False,
        )
        self.assertNotIn(raw_secret_note, audit_dump)
        self.assertNotIn("Anh Giả", audit_dump)

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr5_ac16_delete_is_405_and_protected_fields_are_rejected(self, _mock_now):
        created = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "150000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-21",
            },
        )
        promo_id = created.json()["id"]

        for user in (self.owner, self.manager, self.warehouse_staff, self.courier, self.customer_service):
            resp = client_for(user).delete(f"{URL}{promo_id}/")
            self.assertEqual(resp.status_code, 405, (user.username, resp.content))
        self.assertEqual(client_for(None).delete(f"{URL}{promo_id}/").status_code, 401)
        self.assertTrue(ItemPromotion.objects.filter(pk=promo_id).exists())

        # Gửi trường khoá hoặc created_by trực tiếp bị chặn 400 BR-PQ-14 / BR-PQ-16
        resp_locked = self._patch(self.owner, promo_id, {"ended_at": "2026-12-21T02:00:00Z"})
        self.assertEqual(resp_locked.status_code, 400)
        self.assertEqual(resp_locked.json()["code"], "BR-PQ-14")
        resp_actor = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "150000",
                "start_date": "2026-12-25",
                "end_date": "2026-12-26",
                "created_by": self.manager.pk,
            },
        )
        self.assertEqual(resp_actor.status_code, 400)
        self.assertEqual(resp_actor.json()["code"], "BR-PQ-16")

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr5_ac18_history_ordering_and_item_on_promotion_filter(self, _mock_now):
        other_item = Item.objects.create(code="GHE-XANH", name="Ghẹ xanh", item_group=self.group)
        ItemPrice.objects.create(
            price_list=self.price_list,
            item=other_item,
            rate=Decimal("300000"),
            valid_from=datetime.date(2026, 12, 1),
        )
        ended = ItemPromotion.objects.create(
            item=self.item,
            sale_price=Decimal("170000"),
            start_date=datetime.date(2026, 12, 10),
            end_date=datetime.date(2026, 12, 12),
            created_by=self.owner,
        )
        running = ItemPromotion.objects.create(
            item=self.item,
            sale_price=Decimal("150000"),
            start_date=datetime.date(2026, 12, 21),
            end_date=datetime.date(2026, 12, 22),
            created_by=self.owner,
        )
        scheduled = ItemPromotion.objects.create(
            item=self.item,
            sale_price=Decimal("160000"),
            start_date=datetime.date(2026, 12, 25),
            end_date=datetime.date(2026, 12, 27),
            created_by=self.owner,
        )
        ItemPromotion.objects.create(
            item=other_item,
            sale_price=Decimal("250000"),
            start_date=datetime.date(2026, 12, 25),
            end_date=datetime.date(2026, 12, 26),
            created_by=self.owner,
        )

        history = client_for(self.owner).get(URL, {"item": self.item.pk})
        self.assertEqual(history.status_code, 200, history.content)
        results = history.json()["results"]
        self.assertEqual([r["id"] for r in results], [scheduled.pk, running.pk, ended.pk])
        self.assertEqual([r["status"] for r in results], ["scheduled", "running", "ended"])
        self.assertTrue(all(r["created_by_name"] == "Chủ vựa" for r in results))

        filtered_items = client_for(self.owner).get(ITEMS_URL, {"on_promotion": "1"})
        self.assertEqual(filtered_items.status_code, 200)
        self.assertEqual([r["code"] for r in filtered_items.json()["results"]], ["CA-THU"])

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr5_ac19_audit_logs_cover_all_four_actions_without_cost_fields(self, _mock_now):
        created = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "150000",
                "start_date": "2026-12-24",
                "end_date": "2026-12-25",
            },
        )
        promo_id = created.json()["id"]
        self._patch(self.owner, promo_id, {"sale_price": "140000"})
        client_for(self.owner).post(f"{URL}{promo_id}/cancel/")

        running = self._post(
            self.owner,
            {
                "item": self.item.pk,
                "sale_price": "150000",
                "start_date": "2026-12-21",
                "end_date": "2026-12-22",
            },
        )
        self._post(self.owner, {"end_reason": "out_of_stock"}, url=f"{URL}{running.json()['id']}/end/")

        actions = list(
            AuditLog.objects.filter(model_name="catalog.ItemPromotion")
            .order_by("id")
            .values_list("action", flat=True)
        )
        self.assertEqual(
            actions,
            [
                "create_itempromotion",
                "update_itempromotion",
                "cancel_itempromotion",
                "create_itempromotion",
                "end_itempromotion",
            ],
        )
        blob = json.dumps(
            list(AuditLog.objects.filter(model_name="catalog.ItemPromotion").values("changes", "note")),
            ensure_ascii=False,
        )
        self.assertNotIn("below_cost_warning", blob)
        self.assertNotIn("landed_unit_cost", blob)

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr5_ac20_ac21_permissions_across_all_roles_and_direct_grant(self, _mock_now):
        running = ItemPromotion.objects.create(
            item=self.item,
            sale_price=Decimal("150000"),
            start_date=datetime.date(2026, 12, 21),
            end_date=datetime.date(2026, 12, 23),
            created_by=self.owner,
        )
        scheduled = ItemPromotion.objects.create(
            item=self.item,
            sale_price=Decimal("160000"),
            start_date=datetime.date(2026, 12, 25),
            end_date=datetime.date(2026, 12, 26),
            created_by=self.owner,
        )
        payload = {
            "item": self.item.pk,
            "sale_price": "155000",
            "start_date": "2026-12-28",
            "end_date": "2026-12-29",
        }
        audit_before = AuditLog.objects.count()

        # Khách chưa đăng nhập -> 401 ở mọi endpoint
        self.assertEqual(client_for(None).get(URL).status_code, 401)
        self.assertEqual(client_for(None).get(f"{URL}{running.pk}/").status_code, 401)
        self.assertEqual(self._post(None, payload).status_code, 401)
        self.assertEqual(self._post(None, payload, url=PREVIEW_URL).status_code, 401)
        self.assertEqual(self._patch(None, running.pk, {"sale_price": "140000"}).status_code, 401)
        self.assertEqual(self._post(None, {"end_reason": "out_of_stock"}, url=f"{URL}{running.pk}/end/").status_code, 401)
        self.assertEqual(client_for(None).post(f"{URL}{scheduled.pk}/cancel/").status_code, 401)

        # Quản lý: xem 200, ghi 403
        self.assertEqual(client_for(self.manager).get(URL).status_code, 200)
        self.assertEqual(client_for(self.manager).get(f"{URL}{running.pk}/").status_code, 200)

        # Các vai không có quyền ghi -> 403 ở POST, preview, PATCH, end, cancel; dữ liệu & AuditLog không đổi
        for writer in (self.manager, self.warehouse_staff, self.courier, self.customer_service, self.no_group):
            self.assertEqual(self._post(writer, payload).status_code, 403, writer.username)
            self.assertEqual(self._post(writer, payload, url=PREVIEW_URL).status_code, 403, writer.username)
            self.assertEqual(self._patch(writer, running.pk, {"sale_price": "140000"}).status_code, 403, writer.username)
            self.assertEqual(
                self._post(writer, {"end_reason": "out_of_stock"}, url=f"{URL}{running.pk}/end/").status_code,
                403,
                writer.username,
            )
            self.assertEqual(client_for(writer).post(f"{URL}{scheduled.pk}/cancel/").status_code, 403, writer.username)

        # Các vai không có view_itempromotion -> GET 403
        for reader in (self.warehouse_staff, self.courier, self.customer_service, self.no_group):
            self.assertEqual(client_for(reader).get(URL).status_code, 403, reader.username)
            self.assertEqual(client_for(reader).get(f"{URL}{running.pk}/").status_code, 403, reader.username)

        self.assertEqual(ItemPromotion.objects.count(), 2)
        self.assertEqual(AuditLog.objects.count(), audit_before)

        # AC21 (02b §9 TL-1): Quản lý được gán trực tiếp quyền ghi đặt được kỳ khuyến mãi, AuditLog ghi tên Quản lý
        delegated = make_user(
            "delegated_manager",
            roles.MANAGER,
            perms=("catalog.add_itempromotion", "catalog.change_itempromotion"),
        )
        StaffProfile.objects.create(user=delegated, display_name="Quản lý Được Uỷ")
        ok_resp = self._post(delegated, payload)
        self.assertEqual(ok_resp.status_code, 201, ok_resp.content)
        self.assertEqual(ok_resp.json()["created_by_name"], "Quản lý Được Uỷ")
        log = AuditLog.objects.get(action="create_itempromotion", object_id=str(ok_resp.json()["id"]))
        self.assertEqual(log.actor, delegated)

    @mock.patch("django.utils.timezone.now", return_value=NOW_DEC_21)
    def test_cr5_ac22_rejects_inactive_or_coming_soon_items(self, _mock_now):
        inactive_item = Item.objects.create(
            code="CA-NGUNG", name="Cá ngừng bán", item_group=self.group, is_active=False
        )
        coming_soon_item = Item.objects.create(
            code="HU-CA-HOI",
            name="Hũ cá hồi ngâm tương",
            item_group=self.group,
            sale_status=Item.SaleStatus.COMING_SOON,
        )
        for candidate in (inactive_item, coming_soon_item):
            ItemPrice.objects.create(
                price_list=self.price_list,
                item=candidate,
                rate=Decimal("200000"),
                valid_from=datetime.date(2026, 12, 1),
            )
            resp = self._post(
                self.owner,
                {
                    "item": candidate.pk,
                    "sale_price": "150000",
                    "start_date": "2026-12-21",
                    "end_date": "2026-12-22",
                },
            )
            self.assertEqual(resp.status_code, 400, (candidate.code, resp.content))
            self.assertEqual(resp.json(), {"item": ["Món chưa mở bán, chưa đặt được khuyến mãi."]})

    def test_r11_write_services_lock_item_with_select_for_update_inside_atomic(self):
        from apps.catalog.promotions import services

        for fn in (
            services.create_promotion,
            services.update_promotion,
            services.end_promotion,
            services.cancel_promotion,
        ):
            self.assertTrue(hasattr(fn, "__wrapped__"), fn.__name__)
        self.assertIn("select_for_update", inspect.getsource(services))
