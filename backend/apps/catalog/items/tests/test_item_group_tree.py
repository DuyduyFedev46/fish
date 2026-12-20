"""
CR-1 — Cây nhóm hàng hai cấp, thứ tự hiển thị và câu mô tả mục trong ERP (`/api/catalog/item-groups/`).
Kiểm đủ CR-1-AC1…AC15, BR-DM-25, BR-DM-34/35/36/38, BR-PQ-04, L9, bất biến 1 và 9. Mọi dữ liệu là giả.
"""
import json

from apps.accounts.models import AuditLog
from apps.catalog.models import ItemGroup

from .api_base import COST_SENTINEL, CatalogApiBase, find_cost_keys

GROUPS = "/api/catalog/item-groups/"
EXPECTED_GROUP_KEYS = {
    "id",
    "name",
    "slug",
    "parent",
    "parent_name",
    "sort_order",
    "description",
    "child_count",
    "item_count",
}


class ItemGroupTreeApiTests(CatalogApiBase):
    def group_url(self, group):
        return f"{GROUPS}{group.pk}/"

    def list_rows(self, user=None):
        resp = self.get(user or self.owner, GROUPS)
        self.assertEqual(resp.status_code, 200, resp.content)
        return resp.json()["results"]

    def test_cr1_ac1_owner_creates_level_one_group_with_auto_slug_and_sort_order(self):
        """CR-1-AC1 (BR-DM-35): tạo nhóm cấp 1 không chọn cha, tự sinh slug, lưu sort_order."""
        resp = self.send(self.owner, "post", GROUPS, {"name": "Tươi sống", "sort_order": 1})
        self.assertEqual(resp.status_code, 201, resp.content)
        body = resp.json()
        self.assertEqual(set(body), EXPECTED_GROUP_KEYS)
        self.assertEqual(body["name"], "Tươi sống")
        self.assertEqual(body["slug"], "tuoi-song")
        self.assertIsNone(body["parent"])
        self.assertIsNone(body["parent_name"])
        self.assertEqual(body["sort_order"], 1)
        self.assertEqual(body["description"], "")
        self.assertEqual(body["child_count"], 0)
        self.assertEqual(body["item_count"], 0)

    def test_cr1_ac2_owner_moves_existing_group_under_parent_keeping_slug(self):
        """CR-1-AC2 (BR-DM-35): chuyển nhóm sang cấp 2 dưới cha, giữ nguyên slug cũ."""
        ItemGroup.objects.filter(pk=self.group_child.pk).delete()
        fresh = ItemGroup.objects.create(name="Tươi sống", sort_order=1)
        self.group_fish.refresh_from_db()
        self.assertEqual(self.group_fish.slug, "ca")

        resp = self.send(
            self.owner,
            "patch",
            self.group_url(self.group_fish),
            {"name": "Cá", "parent": fresh.pk, "sort_order": 2, "description": ""},
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        body = resp.json()
        self.assertEqual(body["parent"], fresh.pk)
        self.assertEqual(body["parent_name"], "Tươi sống")
        self.assertEqual(body["sort_order"], 2)
        self.assertEqual(body["slug"], "ca")

        fresh_detail = self.get(self.owner, self.group_url(fresh)).json()
        self.assertEqual(fresh_detail["child_count"], 1)

    def test_cr1_ac3_list_orders_tree_by_root_sort_order_then_name_and_children_under_parent(self):
        """CR-1-AC3 (BR-DM-34, 35): cấp 1 theo sort_order rồi tên; con ngay dưới cha theo sort_order rồi tên."""
        ItemGroup.objects.filter(pk=self.group_child.pk).delete()
        # self.group_fish ("Cá") và self.group_shrimp ("Tôm") đang ở sort_order=0
        octopus = ItemGroup.objects.create(name="Bạch tuộc", sort_order=0)
        fresh = ItemGroup.objects.create(name="Tươi sống", sort_order=1)
        frozen = ItemGroup.objects.create(name="Cấp đông", sort_order=2)
        marinated = ItemGroup.objects.create(name="Ngâm tương", sort_order=3)

        seafood = ItemGroup.objects.create(name="Hải sản", parent=fresh, sort_order=3)
        combo_group = ItemGroup.objects.create(name="Combo", parent=fresh, sort_order=1)
        self.group_fish.parent = fresh
        self.group_fish.sort_order = 2
        self.group_fish.save(update_fields=["parent", "sort_order"])

        # Hai nhóm con cùng sort_order=1 dưới Cấp đông để kiểm phụ thuộc theo tên
        frozen_squid = ItemGroup.objects.create(name="Mực đông", parent=frozen, sort_order=1)
        frozen_salmon = ItemGroup.objects.create(name="Cá hồi", parent=frozen, sort_order=1)

        rows = self.list_rows()
        self.assertEqual(
            [row["id"] for row in rows],
            [
                octopus.pk,
                self.group_shrimp.pk,
                fresh.pk,
                combo_group.pk,
                self.group_fish.pk,
                seafood.pk,
                frozen.pk,
                frozen_salmon.pk,
                frozen_squid.pk,
                marinated.pk,
            ],
        )
        by_id = {row["id"]: row for row in rows}
        self.assertEqual(by_id[fresh.pk]["child_count"], 3)
        self.assertEqual(by_id[frozen.pk]["child_count"], 2)
        self.assertEqual(by_id[marinated.pk]["child_count"], 0)
        self.assertEqual(by_id[self.group_fish.pk]["child_count"], 0)

    def test_cr1_ac4_owner_saves_and_reads_group_description(self):
        """CR-1-AC4 (BR-DM-36): lưu và đọc câu mô tả mục ≤ 200 ký tự."""
        desc = "Hải sản tươi, chưa cấp đông, giữ lạnh từ lúc về vựa tới khi giao."
        created = self.send(
            self.owner,
            "post",
            GROUPS,
            {"name": "Tươi sống", "sort_order": 1, "description": desc},
        )
        self.assertEqual(created.status_code, 201, created.content)
        group_id = created.json()["id"]
        self.assertEqual(created.json()["description"], desc)

        detail = self.get(self.owner, f"{GROUPS}{group_id}/").json()
        self.assertEqual(detail["description"], desc)
        listed = {row["id"]: row for row in self.list_rows()}
        self.assertEqual(listed[group_id]["description"], desc)

        max_desc = "a" * 200
        patched = self.send(self.owner, "patch", f"{GROUPS}{group_id}/", {"description": max_desc})
        self.assertEqual(patched.status_code, 200, patched.content)
        self.assertEqual(patched.json()["description"], max_desc)

    def test_cr1_ac5_rejects_third_level_when_parent_is_already_child(self):
        """CR-1-AC5 (BR-DM-35): cha đã là nhóm cấp 2 thì chặn tạo/sửa thành cấp 3."""
        # self.group_child ("Cá biển") đang là con của self.group_fish ("Cá")
        created = self.send(
            self.owner,
            "post",
            GROUPS,
            {"name": "Cá thu câu", "parent": self.group_child.pk},
        )
        self.assertEqual(created.status_code, 400)
        self.assertEqual(created.json(), {"parent": ["Danh mục Shop chỉ có hai cấp."]})
        self.assertFalse(ItemGroup.objects.filter(name="Cá thu câu").exists())

        moved = self.send(
            self.owner,
            "patch",
            self.group_url(self.group_shrimp),
            {"parent": self.group_child.pk},
        )
        self.assertEqual(moved.status_code, 400)
        self.assertEqual(moved.json(), {"parent": ["Danh mục Shop chỉ có hai cấp."]})
        self.group_shrimp.refresh_from_db()
        self.assertIsNone(self.group_shrimp.parent_id)

    def test_cr1_ac6_rejects_assigning_parent_to_group_that_already_has_children(self):
        """CR-1-AC6 (BR-DM-35): nhóm đang có con không được gán thêm cha (cấp 3 ngược)."""
        marinated = ItemGroup.objects.create(name="Ngâm tương", sort_order=3)
        # self.group_fish đang có con self.group_child
        resp = self.send(
            self.owner,
            "patch",
            self.group_url(self.group_fish),
            {"parent": marinated.pk},
        )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json(), {"parent": ["Danh mục Shop chỉ có hai cấp."]})
        self.group_fish.refresh_from_db()
        self.assertIsNone(self.group_fish.parent_id)

    def test_cr1_ac7_rejects_cycle_self_or_descendant_as_parent(self):
        """CR-1-AC7: chọn chính nó hoặc con của nó làm cha bị chặn bởi kiểm vòng N13-3."""
        for bad_parent in (self.group_fish, self.group_child):
            resp = self.send(
                self.owner,
                "patch",
                self.group_url(self.group_fish),
                {"parent": bad_parent.pk},
            )
            self.assertEqual(resp.status_code, 400)
            self.assertEqual(
                resp.json(),
                {"parent": ["Không thể chọn nhóm này hoặc nhóm con của nó làm nhóm cha. Hãy chọn nhóm cha khác."]},
            )
        self.group_fish.refresh_from_db()
        self.assertIsNone(self.group_fish.parent_id)

    def test_cr1_ac8_rejects_duplicate_group_name_with_vietnamese_message(self):
        """CR-1-AC8: trùng tên nhóm trả đúng câu tiếng Việt."""
        ItemGroup.objects.create(name="Hải sản")
        count_before = ItemGroup.objects.count()
        created = self.send(self.owner, "post", GROUPS, {"name": "Hải sản"})
        self.assertEqual(created.status_code, 400)
        self.assertEqual(created.json(), {"name": ["Tên nhóm đã có."]})
        self.assertEqual(ItemGroup.objects.count(), count_before)

        renamed = self.send(self.owner, "patch", self.group_url(self.group_shrimp), {"name": "Hải sản"})
        self.assertEqual(renamed.status_code, 400)
        self.assertEqual(renamed.json(), {"name": ["Tên nhóm đã có."]})
        self.group_shrimp.refresh_from_db()
        self.assertEqual(self.group_shrimp.name, "Tôm")

    def test_cr1_ac9_rejects_hot_deal_name_on_create_and_rename(self):
        """CR-1-AC9 (BR-DM-38): không cho tạo hoặc đổi tên nhóm thành Hot deal."""
        expected = {"name": ["Hot deal tự gom món đang giảm giá, không cần tạo nhóm."]}
        for variant in ("Hot deal", "hot deal", "HOT DEAL", "  Hot   Deal  "):
            with self.subTest(variant=variant):
                created = self.send(self.owner, "post", GROUPS, {"name": variant})
                self.assertEqual(created.status_code, 400)
                self.assertEqual(created.json(), expected)

                renamed = self.send(self.owner, "patch", self.group_url(self.group_shrimp), {"name": variant})
                self.assertEqual(renamed.status_code, 400)
                self.assertEqual(renamed.json(), expected)
        self.group_shrimp.refresh_from_db()
        self.assertEqual(self.group_shrimp.name, "Tôm")

    def test_cr1_ac10_rejects_phone_price_source_and_banned_claims_in_name_and_description(self):
        """CR-1-AC10 (BR-DM-36, 25, L9): tên và mô tả qua public_text_error + public_claim_error."""
        bad_samples = (
            ("Cá gọi 0900000000", "Không ghi số điện thoại trong thông tin món."),
            ("Cá 150k", "Không ghi giá trong thông tin món. Giá lấy từ bảng giá."),
            ("Lô CA01-261010-A1B2C", "Không ghi mã lô trong thông tin món."),
            ("Nhà cung cấp Hải Long", "Không ghi nhà cung cấp, tên tàu hay ngày nhập lô trong thông tin món."),
            ("Hải sản xả kho", 'Không dùng chữ "xả kho" trên Shop.'),
            ("Món CAN HAN hôm nay", 'Không dùng chữ "cận hạn" trên Shop.'),
            ("Bán giá gốc tại bến", 'Không dùng chữ "giá gốc" trên Shop.'),
            ("Hải sản rẻ nhất vùng", 'Không dùng chữ "rẻ nhất" trên Shop.'),
            ("Giá sốc nhất thị trường", 'Không dùng chữ "giá sốc nhất thị trường" trên Shop.'),
        )
        count_before = ItemGroup.objects.count()
        for bad_text, expected_msg in bad_samples:
            with self.subTest(bad_text=bad_text):
                res_create_name = self.send(self.owner, "post", GROUPS, {"name": bad_text})
                self.assertEqual(res_create_name.status_code, 400)
                self.assertEqual(res_create_name.json()["name"], [expected_msg])

                res_patch_name = self.send(
                    self.owner, "patch", self.group_url(self.group_shrimp), {"name": bad_text}
                )
                self.assertEqual(res_patch_name.status_code, 400)
                self.assertEqual(res_patch_name.json()["name"], [expected_msg])

                res_create_desc = self.send(
                    self.owner, "post", GROUPS, {"name": "Ngâm tương", "description": bad_text}
                )
                self.assertEqual(res_create_desc.status_code, 400)
                self.assertEqual(res_create_desc.json()["description"], [expected_msg])

                res_patch_desc = self.send(
                    self.owner, "patch", self.group_url(self.group_shrimp), {"description": bad_text}
                )
                self.assertEqual(res_patch_desc.status_code, 400)
                self.assertEqual(res_patch_desc.json()["description"], [expected_msg])

        self.assertEqual(ItemGroup.objects.count(), count_before)
        self.group_shrimp.refresh_from_db()
        self.assertEqual(self.group_shrimp.name, "Tôm")
        self.assertEqual(self.group_shrimp.description, "")

    def test_cr1_ac11_rejects_invalid_sort_order_and_overlong_description(self):
        """CR-1-AC11 (02b §3.5): sort_order số nguyên 0…9999; description tối đa 200 ký tự."""
        for bad_order in (-1, "-1", 1.5, "1.5", 1.0, "1.0", "abc", "", None, True, False):
            with self.subTest(bad_order=bad_order):
                resp = self.send(
                    self.owner,
                    "patch",
                    self.group_url(self.group_shrimp),
                    {"sort_order": bad_order},
                )
                self.assertEqual(resp.status_code, 400)
                self.assertEqual(resp.json(), {"sort_order": ["Thứ tự phải là số nguyên từ 0 trở lên."]})

        for over_max in (10000, "10000"):
            resp = self.send(
                self.owner,
                "patch",
                self.group_url(self.group_shrimp),
                {"sort_order": over_max},
            )
            self.assertEqual(resp.status_code, 400)
            self.assertEqual(resp.json(), {"sort_order": ["Thứ tự tối đa là 9999."]})

        for valid_edge in (0, 9999):
            ok = self.send(
                self.owner,
                "patch",
                self.group_url(self.group_shrimp),
                {"sort_order": valid_edge},
            )
            self.assertEqual(ok.status_code, 200)
            self.assertEqual(ok.json()["sort_order"], valid_edge)

        too_long = self.send(
            self.owner,
            "patch",
            self.group_url(self.group_shrimp),
            {"description": "m" * 201},
        )
        self.assertEqual(too_long.status_code, 400)
        self.assertEqual(too_long.json(), {"description": ["Mô tả tối đa 200 ký tự."]})

    def test_cr1_ac12_audit_log_records_only_changed_fields_and_skips_noop(self):
        """CR-1-AC12 (BR-PQ-04): AuditLog update_itemgroup chỉ ghi trường đã đổi; không đổi không ghi."""
        ItemGroup.objects.filter(pk=self.group_child.pk).delete()
        fresh = ItemGroup.objects.create(name="Tươi sống", sort_order=1)

        first = self.send(
            self.owner,
            "patch",
            self.group_url(self.group_fish),
            {"name": "Cá", "parent": fresh.pk, "sort_order": 2, "description": ""},
        )
        self.assertEqual(first.status_code, 200, first.content)
        logs = list(AuditLog.objects.filter(action="update_itemgroup").order_by("id"))
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0].actor, self.owner)
        self.assertEqual(logs[0].object_id, str(self.group_fish.pk))
        self.assertEqual(
            logs[0].changes,
            {
                "parent": {"from": None, "to": fresh.pk},
                "sort_order": {"from": 0, "to": 2},
            },
        )

        # Lưu lại y nguyên không đổi gì -> không ghi thêm AuditLog
        noop = self.send(
            self.owner,
            "patch",
            self.group_url(self.group_fish),
            {"name": "Cá", "parent": fresh.pk, "sort_order": 2, "description": ""},
        )
        self.assertEqual(noop.status_code, 200)
        self.assertEqual(AuditLog.objects.filter(action="update_itemgroup").count(), 1)

        # Đổi tên, slug và mô tả -> ghi đúng 3 trường
        second = self.send(
            self.owner,
            "patch",
            self.group_url(self.group_fish),
            {"name": "Cá biển tươi", "slug": "ca-bien-tuoi", "description": "Cá tươi giữ lạnh."},
        )
        self.assertEqual(second.status_code, 200, second.content)
        logs = list(AuditLog.objects.filter(action="update_itemgroup").order_by("id"))
        self.assertEqual(len(logs), 2)
        self.assertEqual(
            logs[1].changes,
            {
                "name": {"from": "Cá", "to": "Cá biển tươi"},
                "slug": {"from": "ca", "to": "ca-bien-tuoi"},
                "description": {"from": "", "to": "Cá tươi giữ lạnh."},
            },
        )

    def test_cr1_ac13_non_owner_roles_get_403_and_anonymous_401_without_audit(self):
        """CR-1-AC13 (BR-PQ): vai không phải Chủ bị 403 khi tạo/sửa nhóm; khách 401; DB và AuditLog không đổi."""
        count_before = ItemGroup.objects.count()
        for user in (self.manager, self.warehouse_staff, self.courier, self.customer_service, self.no_group):
            with self.subTest(role=user.username):
                res_post = self.send(user, "post", GROUPS, {"name": "Ngâm tương", "sort_order": 3})
                self.assertEqual(res_post.status_code, 403)
                res_patch = self.send(
                    user,
                    "patch",
                    self.group_url(self.group_shrimp),
                    {"sort_order": 5, "description": "Thử sửa"},
                )
                self.assertEqual(res_patch.status_code, 403)

        self.assertEqual(self.send(None, "post", GROUPS, {"name": "Ngâm tương"}).status_code, 401)
        self.assertEqual(
            self.send(None, "patch", self.group_url(self.group_shrimp), {"sort_order": 5}).status_code,
            401,
        )
        self.assertEqual(ItemGroup.objects.count(), count_before)
        self.group_shrimp.refresh_from_db()
        self.assertEqual(self.group_shrimp.sort_order, 0)
        self.assertEqual(self.group_shrimp.description, "")
        self.assertFalse(AuditLog.objects.filter(action="update_itemgroup").exists())

    def test_cr1_ac14_default_sort_order_zero_and_empty_description_sort_by_name(self):
        """CR-1-AC14 (bất biến 8): nhóm mặc định sort_order=0, description="", sắp theo tên."""
        ItemGroup.objects.filter(pk=self.group_child.pk).delete()
        ItemGroup.objects.create(name="Mực")
        rows = self.list_rows()
        self.assertEqual([r["name"] for r in rows], ["Cá", "Mực", "Tôm"])
        for row in rows:
            self.assertEqual(row["sort_order"], 0)
            self.assertEqual(row["description"], "")

    def test_cr1_ac15_exact_nine_keys_and_no_cost_or_batch_leak(self):
        """CR-1-AC15 (bất biến 1): đúng 9 khoá contract, không rò giá vốn/lô/tồn với mọi vai có quyền đọc."""
        self.add_price(self.item_a)
        self.add_costed_batch(self.item_a)
        for user in (self.owner, self.manager, self.warehouse_staff):
            list_resp = self.get(user, GROUPS)
            self.assertEqual(list_resp.status_code, 200)
            list_body = list_resp.json()
            for row in list_body["results"]:
                self.assertEqual(set(row), EXPECTED_GROUP_KEYS, user.username)
            self.assertEqual(find_cost_keys(list_body), set(), user.username)
            self.assertNotIn(COST_SENTINEL, json.dumps(list_body, ensure_ascii=False))

            detail_resp = self.get(user, self.group_url(self.group_fish))
            self.assertEqual(detail_resp.status_code, 200)
            detail_body = detail_resp.json()
            self.assertEqual(set(detail_body), EXPECTED_GROUP_KEYS, user.username)
            self.assertEqual(find_cost_keys(detail_body), set(), user.username)
            self.assertNotIn(COST_SENTINEL, json.dumps(detail_body, ensure_ascii=False))
