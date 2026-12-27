"""
Chỉ mục lệnh AI không được chứa route của việc gọi xác nhận đơn (P8b Lô 3, rủi ro R1, bất biến 9).

Hàng đợi gọi xác nhận trả tên, SĐT, địa chỉ khách. Route `/api/confirmation/` và tên cũ `/api/cskh/` đều phải nằm trong
`FORBIDDEN_PREFIXES` để registry bỏ qua. Route `/api/cskh/` đã gỡ ở P8b Lô 5 nhưng tiền tố GIỮ VĨNH VIỄN trong danh sách cấm
(phòng thủ nhiều lớp: ai thêm lại route tên cũ thì AI vẫn không thấy).
"""
from unittest import mock

from django.test import TestCase
from django.urls import get_resolver

from apps.ai.policy import rules
from apps.ai.policy.rules import FORBIDDEN_PREFIXES, is_url_forbidden
from apps.ai.registry.discovery import CommandRegistry, _clean_path, _collect_routes, get_registry

REMOVED_PREFIX = "/api/cskh/"  # tên cũ, route đã gỡ ở Lô 5; tiền tố vẫn bị cấm
LIVE_PREFIX = "/api/confirmation/"
CUSTOMER_DATA_PREFIXES = (REMOVED_PREFIX, LIVE_PREFIX)


class ForbiddenPrefixesTests(TestCase):
    def test_both_confirmation_prefixes_are_forbidden(self):
        for prefix in CUSTOMER_DATA_PREFIXES:
            self.assertIn(prefix, FORBIDDEN_PREFIXES)
            self.assertTrue(is_url_forbidden(f"{prefix}queue/"))
            self.assertTrue(is_url_forbidden(f"{prefix}search/"))

    def test_registry_has_no_command_under_confirmation_prefixes(self):
        specs = get_registry().get_specs()
        self.assertGreater(len(specs), 0, "Phải quét được registry thật (không rỗng).")
        offenders = [s.id for s in specs if s.path.startswith(CUSTOMER_DATA_PREFIXES)]
        self.assertEqual(offenders, [])
        # Không lệnh nào có tên/đường dẫn của hàng đợi xác nhận dù route đi đường nào.
        self.assertEqual([s.id for s in specs if "confirmationtask" in s.id.lower()], [])

    def test_sweep_sees_the_confirmation_routes_so_the_assertion_above_is_meaningful(self):
        """Route xác nhận có thật trong URLconf (quét > 0), nhưng registry vẫn bỏ qua; tên cũ không còn route nào."""
        routes = []
        _collect_routes(get_resolver().url_patterns, prefix="", routes=routes)
        paths = [_clean_path(pattern) for pattern, _cb, _args in routes]
        hits = [p for p in paths if p.startswith(LIVE_PREFIX)]
        self.assertGreater(len(hits), 0, f"URLconf phải có route dưới {LIVE_PREFIX}")
        self.assertEqual([p for p in paths if p.startswith(REMOVED_PREFIX)], [], "route tên cũ đã gỡ ở Lô 5")

    def test_guard_is_what_keeps_the_routes_out_of_the_index(self):
        """Bỏ tiền tố khỏi danh sách cấm thì route xác nhận lọt vào chỉ mục: chứng minh test có răng."""
        allowed = tuple(p for p in rules.FORBIDDEN_PREFIXES if p != LIVE_PREFIX)
        with mock.patch.object(rules, "FORBIDDEN_PREFIXES", allowed):
            registry = CommandRegistry()
            registry.build(force=True)
            leaked = [s.path for s in registry.get_specs() if s.path.startswith(LIVE_PREFIX)]
        self.assertGreater(len(leaked), 0, f"Thiếu {LIVE_PREFIX} trong danh sách cấm thì phải thấy lệnh lọt vào chỉ mục.")


class VoucherForbiddenForAiTests(TestCase):
    """Lô 3b (BR-DM-23): mã giảm giá là việc tiền rời túi, chỉ Chủ/người được uỷ làm bằng tay; AI không thấy."""

    def test_voucher_routes_are_forbidden(self):
        self.assertIn("/api/catalog/vouchers/", FORBIDDEN_PREFIXES)
        for path in ("/api/catalog/vouchers/", "/api/catalog/vouchers/1/", "/api/catalog/vouchers/1/disable/",
                     "/api/catalog/vouchers/1/redemptions/"):
            self.assertTrue(is_url_forbidden(path), path)

    def test_registry_has_no_voucher_command(self):
        specs = get_registry().get_specs()
        self.assertEqual([s.id for s in specs if "voucher" in s.id or s.path.startswith("/api/catalog/vouchers")], [])


class ItemPromotionForbiddenForAiTests(TestCase):
    """CR-5 / CR-6 (BR-DM-42, BR-DM-44): kỳ giá khuyến mãi là việc sửa giá của Chủ và có cờ cảnh báo giá vốn; AI không thấy."""

    def test_item_promotion_routes_are_forbidden(self):
        self.assertIn("/api/catalog/item-promotions/", FORBIDDEN_PREFIXES)
        for path in (
            "/api/catalog/item-promotions/",
            "/api/catalog/item-promotions/1/",
            "/api/catalog/item-promotions/preview/",
            "/api/catalog/item-promotions/1/end/",
            "/api/catalog/item-promotions/1/cancel/",
        ):
            self.assertTrue(is_url_forbidden(path), path)

    def test_registry_has_no_item_promotion_command(self):
        specs = get_registry().get_specs()
        self.assertEqual(
            [s.id for s in specs if "itempromotion" in s.id or s.path.startswith("/api/catalog/item-promotions")],
            [],
        )


class ShopOrderingForbiddenForAiTests(TestCase):
    """OS-1 (BR-BH-37): tạm ngưng nhận đơn Shop chỉ Chủ/Quản lý bấm tay; AI không thấy."""

    def test_shop_ordering_routes_are_forbidden(self):
        self.assertIn("/api/sales/shop-ordering/", FORBIDDEN_PREFIXES)
        for path in (
            "/api/sales/shop-ordering/",
            "/api/sales/shop-ordering/pause/",
            "/api/sales/shop-ordering/resume/",
        ):
            self.assertTrue(is_url_forbidden(path), path)

    def test_registry_has_no_shop_ordering_command(self):
        specs = get_registry().get_specs()
        self.assertEqual(
            [s.id for s in specs if "shop_ordering" in s.id or s.path.startswith("/api/sales/shop-ordering")],
            [],
        )

