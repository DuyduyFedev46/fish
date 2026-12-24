"""
Kiểm thử lệnh nạp nội dung Shop `load_shop_content` (SHOP-1-07 AC1–AC8; 02b §3.7.6; BR-ND-03, BR-ND-21, bất biến 9).
"""
import io
import json
import re
import shutil
import tempfile
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from django.contrib.auth.models import Group, User
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts import roles
from apps.catalog.models import Item, ItemGroup, ItemPrice, PriceList
from apps.content.entries.services import save_draft
from apps.content.models.categories import Category
from apps.content.models.entries import Entry, EntryVersion

SOURCE_DIR = Path(__file__).resolve().parents[1] / "management" / "shop_content"
BLOCKED_CLAIMS = ("hút chân không", "cấp đông ngay tại cảng", "cân đúng", "tươi sống", "miễn phí giao", "phí giao")
# "hoàn tiền" chỉ được nằm trong tên trang "Chính sách đổi trả và hoàn tiền" (decisions 2026-10-10, UI-RULES §2.6).
REFUND_PAGE_NAME = "chính sách đổi trả và hoàn tiền"
PHONE_LIKE = re.compile(r"(?<!\d)(?:\+?84|0)(?:[\s.\-]?\d){9,10}(?!\d)")


def _all_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for k, v in value.items():
            if not str(k).startswith("_"):  # khoá "_note" là ghi chú cho người soạn, lệnh không nạp
                yield from _all_strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _all_strings(v)


class LoadShopContentBase(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        override = override_settings(MEDIA_ROOT=self.media, ITEM_IMAGE_STORAGE="local", SEPAY_ENV="SANDBOX")
        override.enable()
        self.addCleanup(override.disable)
        self.author = User.objects.create_user("content_loader", password="x")
        self.author.groups.add(Group.objects.get(name=roles.OWNER))
        self.author = User.objects.get(pk=self.author.pk)

    def run_cmd(self, *args, **kwargs):
        out = io.StringIO()
        call_command("load_shop_content", "--author", "content_loader", *args, stdout=out, stderr=out, **kwargs)
        return out.getvalue()

    def entry_state(self):
        return {
            e.slug: (e.status, e.row_version, e.draft_hash, e.published_version_id)
            for e in Entry.objects.all()
        }


class LoadShopContentPublishTests(LoadShopContentBase):
    def test_ac1_publish_creates_categories_pages_posts_all_published(self):
        """AC1: staging --publish -> 3 chuyên mục, 12 trang (10 trang + 2 khối trang chủ), 5 bài, tất cả Đã đăng; bìa tạm có nhãn Ảnh minh hoạ."""
        self.run_cmd("--publish")
        self.assertEqual(Category.objects.count(), 3)
        self.assertEqual(Entry.objects.filter(kind="page").count(), 12)
        self.assertEqual(Entry.objects.filter(kind="post").count(), 5)
        self.assertFalse(Entry.objects.exclude(status="published").exists())
        self.assertFalse(Entry.objects.filter(slug="ca-nuc-chien-gion").exists())  # S-23
        for post in Entry.objects.filter(kind="post"):
            self.assertIsNotNone(post.cover_image)
            self.assertTrue(post.cover_image.alt.startswith("Ảnh minh hoạ"))
            self.assertEqual(post.cover_image.entry_id, post.pk)
        self.assertEqual(
            set(Entry.objects.exclude(page_role=None).values_list("page_role", flat=True)),
            {"privacy", "terms", "refund", "seller_info", "shipping", "payment", "complaints"},
        )
        self.assertEqual(Entry.objects.get(page_role="terms").title, "Điều kiện giao dịch chung")

    def test_ac1_footer_links_six_pages_in_order(self):
        """AC1 + 06-marketing B4: footer-links công khai trả 6 trang chính sách theo thứ tự 1→6."""
        self.run_cmd("--publish")
        resp = APIClient().get("/api/public/content/footer-links/")
        self.assertEqual(resp.status_code, 200)
        slugs = [row["slug"] for row in resp.json()]
        self.assertEqual(slugs, ["doi-tra", "giao-hang", "thanh-toan", "quyen-rieng-tu", "dieu-khoan", "khieu-nai"])

    def test_ac1_public_about_page_readable(self):
        """SHOP-1-08 AC1: trang gioi-thieu đọc được qua API công khai sau khi nạp."""
        self.run_cmd("--publish")
        resp = APIClient().get("/api/public/content/entries/gioi-thieu/")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["kind"], "page")
        self.assertTrue(data["body"]["blocks"])

    def test_rerun_is_idempotent(self):
        """AC3: chạy lại không tạo bản trùng, không đổi row_version, không đăng thêm phiên bản."""
        self.run_cmd("--publish")
        before = self.entry_state()
        versions = EntryVersion.objects.count()
        out = self.run_cmd("--publish")
        self.assertEqual(self.entry_state(), before)
        self.assertEqual(EntryVersion.objects.count(), versions)
        self.assertEqual(Category.objects.count(), 3)
        self.assertIn("không đổi", out)

    def test_draft_then_publish_publishes_without_duplicates(self):
        """Nạp nháp rồi chạy lại với --publish: đăng đúng các bản đã nạp, không tạo bản trùng."""
        self.run_cmd()
        count = Entry.objects.count()
        self.run_cmd("--publish")
        self.assertEqual(Entry.objects.count(), count)
        self.assertFalse(Entry.objects.exclude(status="published").exists())


class LoadShopContentDraftTests(LoadShopContentBase):
    def test_ac2_default_loads_draft_only(self):
        """AC2: không cờ -> mọi trang, bài ở Nháp; không phiên bản đăng nào."""
        self.run_cmd()
        self.assertEqual(Entry.objects.count(), 17)
        self.assertFalse(Entry.objects.exclude(status="draft").exists())
        self.assertEqual(EntryVersion.objects.count(), 0)
        # Production: bài để Lộc tải ảnh thật, không gắn ảnh tạm.
        self.assertFalse(Entry.objects.filter(kind="post", cover_image__isnull=False).exists())

    def test_ac3_manual_edit_is_skipped_unless_overwrite(self):
        """AC3: Lộc sửa tay trang lien-he -> chạy lại bỏ qua (in 'bỏ qua: đã sửa'); --overwrite thì ghi đè."""
        self.run_cmd()
        loc = User.objects.create_user("owner_two", password="x")
        loc.groups.add(Group.objects.get(name=roles.OWNER))
        loc = User.objects.get(pk=loc.pk)
        page = Entry.objects.get(slug="lien-he")
        edited_body = {"type": "doc", "blocks": [{"type": "paragraph", "children": [{"text": "Bản Lộc sửa."}]}]}
        save_draft(entry=page, data={"body": edited_body}, actor=loc)

        out = self.run_cmd()
        page.refresh_from_db()
        self.assertIn("bỏ qua: đã sửa", out)
        self.assertIn("lien-he", out)
        self.assertEqual(page.body["blocks"][0]["children"][0]["text"], "Bản Lộc sửa.")

        self.run_cmd("--overwrite")
        page.refresh_from_db()
        self.assertNotEqual(page.body["blocks"][0]["children"][0]["text"], "Bản Lộc sửa.")

    def test_ac3_page_created_by_someone_else_is_not_touched(self):
        """AC3: trang cùng slug do người khác tạo trước (không do lệnh nạp) -> bỏ qua, không ghi đè."""
        other = User.objects.create_user("owner_three", password="x")
        other.groups.add(Group.objects.get(name=roles.OWNER))
        other = User.objects.get(pk=other.pk)
        body = {"type": "doc", "blocks": [{"type": "paragraph", "children": [{"text": "Trang có sẵn."}]}]}
        save_draft(data={"kind": "page", "slug": "lien-he", "title": "Liên hệ", "body": body}, actor=other)
        out = self.run_cmd()
        self.assertIn("bỏ qua: đã sửa", out)
        self.assertEqual(Entry.objects.filter(slug="lien-he").count(), 1)
        self.assertEqual(Entry.objects.get(slug="lien-he").body["blocks"][0]["children"][0]["text"], "Trang có sẵn.")


class LoadShopContentGuardTests(LoadShopContentBase):
    def _copy_source(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        for name in ("categories.json", "pages.json", "posts.json"):
            shutil.copy(SOURCE_DIR / name, tmp / name)
        return tmp

    def _patch_page(self, src, slug, line):
        data = json.loads((src / "pages.json").read_text(encoding="utf-8"))
        for page in data["pages"]:
            if page["slug"] == slug:
                page["body"].append(line)
        (src / "pages.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def test_ac4_disallowed_phone_stops_that_page_only(self):
        """AC4: thân bài có SĐT ngoài danh sách được phép -> báo slug + lý do, trang khác vẫn nạp, exit != 0."""
        src = self._copy_source()
        self._patch_page(src, "lien-he", "Gọi 0900 000 009 để hỏi.")
        out = io.StringIO()
        with self.assertRaises(CommandError):
            call_command("load_shop_content", "--author", "content_loader", "--source", str(src), stdout=out, stderr=out)
        text = out.getvalue()
        self.assertIn("lien-he", text)
        self.assertIn("số điện thoại", text)
        self.assertNotIn("0900 000 009", text)  # không in lại số (bất biến 9)
        self.assertFalse(Entry.objects.filter(slug="lien-he").exists())
        self.assertTrue(Entry.objects.filter(slug="cach-mua-hang").exists())
        self.assertEqual(Entry.objects.count(), 16)

    def test_ac4_hotline_is_allowed(self):
        """AC4 + AC8: hotline từ settings được thay vào {hotline} và không bị chặn như SĐT lạ."""
        with override_settings(SHOP_HOTLINE="0900 000 001"):
            self.run_cmd("--publish")
        seller = Entry.objects.get(page_role="seller_info")
        self.assertIn("0900 000 001", json.dumps(seller.body, ensure_ascii=False))
        self.assertEqual(seller.status, "published")

    def test_ac8_placeholder_hotline_kept_in_brackets(self):
        """AC8: hotline chưa cấu hình (không phải số) -> giữ chữ [hotline] để dễ tìm."""
        with override_settings(SHOP_HOTLINE="1900 xxxx"):
            self.run_cmd()
        seller = Entry.objects.get(page_role="seller_info")
        self.assertIn("[hotline]", json.dumps(seller.body, ensure_ascii=False))

    def test_ac5_blocked_claim_in_page_is_rejected(self):
        """AC5: dữ liệu nạp chứa cụm bị chặn -> trang đó bị từ chối."""
        src = self._copy_source()
        self._patch_page(src, "gioi-thieu", "Hàng tươi sống mỗi ngày.")
        out = io.StringIO()
        with self.assertRaises(CommandError):
            call_command("load_shop_content", "--author", "content_loader", "--source", str(src), stdout=out, stderr=out)
        self.assertIn("gioi-thieu", out.getvalue())
        self.assertFalse(Entry.objects.filter(slug="gioi-thieu").exists())

    def test_ac5_ac8_source_files_have_no_claims_or_phones(self):
        """AC5, AC8: file nguồn không có cụm bị chặn (S-18), không số giống SĐT, không bài cá nục (S-23)."""
        for name in ("categories.json", "pages.json", "posts.json"):
            data = json.loads((SOURCE_DIR / name).read_text(encoding="utf-8"))
            for text in _all_strings(data):
                lowered = text.lower()
                for claim in BLOCKED_CLAIMS:
                    self.assertNotIn(claim, lowered, f"{name}: {text}")
                self.assertIsNone(PHONE_LIKE.search(text), f"{name}: {text}")
                self.assertNotIn("cá nục", lowered)

    def test_qa_b1_loaded_content_has_no_banned_words(self):
        """QA lô 1 B1 (BR-BH-30, UI-RULES §2.3, §2.6): dữ liệu đã nạp (tiêu đề, tóm tắt, SEO, thân bài) không có
        "Phí giao", "miễn phí giao", "Cân đúng"; "hoàn tiền" chỉ có trong tên trang chính sách đổi trả."""
        self.run_cmd()
        for e in Entry.objects.all():
            text = " ".join([e.title, e.excerpt, e.seo_title, e.seo_description, json.dumps(e.body, ensure_ascii=False)]).lower()
            for banned in ("phí giao", "miễn phí giao", "cân đúng"):
                self.assertNotIn(banned, text, e.slug)
            self.assertNotIn("hoàn tiền", text.replace(REFUND_PAGE_NAME, ""), e.slug)
        cach_mua = Entry.objects.get(slug="cach-mua-hang")
        self.assertIn("Đã gồm giao hàng".lower(), json.dumps(cach_mua.body, ensure_ascii=False).lower())

    def test_qa_b1_page_with_delivery_fee_line_is_rejected(self):
        """QA lô 1 B1: trang có chữ "Phí giao" bị lệnh từ chối như cụm khẳng định cấm."""
        src = self._copy_source()
        self._patch_page(src, "cach-mua-hang", "### Phí giao bao nhiêu?")
        out = io.StringIO()
        with self.assertRaises(CommandError):
            call_command("load_shop_content", "--author", "content_loader", "--source", str(src), stdout=out, stderr=out)
        self.assertIn("cach-mua-hang", out.getvalue())
        self.assertFalse(Entry.objects.filter(slug="cach-mua-hang").exists())

    def test_seo_lengths_and_no_brackets_in_about_meta(self):
        """SHOP-1-09 AC2: seo_title <= 60, seo_description <= 160; trang gioi-thieu không có ngoặc vuông ở SEO."""
        self.run_cmd()
        for e in Entry.objects.all():
            self.assertLessEqual(len(e.seo_title), 60, e.slug)
            self.assertLessEqual(len(e.seo_description), 160, e.slug)
        page = Entry.objects.get(slug="gioi-thieu")
        self.assertNotRegex(page.seo_title + page.seo_description, r"[\[\]]")

    def test_ac6_production_requires_confirmation_flag(self):
        """AC6: SEPAY_ENV=PRODUCTION mà thiếu --environment production -> từ chối, không tạo gì."""
        with override_settings(SEPAY_ENV="PRODUCTION"):
            with self.assertRaises(CommandError):
                self.run_cmd()
            self.assertEqual(Entry.objects.count(), 0)
            with self.assertRaises(CommandError):
                self.run_cmd("--environment", "production", "--publish")
            self.assertEqual(Entry.objects.count(), 0)
            self.run_cmd("--environment", "production")
        self.assertEqual(Entry.objects.count(), 17)
        self.assertFalse(Entry.objects.exclude(status="draft").exists())

    def test_author_must_exist_and_have_publish_permission(self):
        """--author bắt buộc là tài khoản có thật, có quyền đăng nội dung."""
        with self.assertRaises(CommandError):
            call_command("load_shop_content", "--author", "khong_co_ai", stdout=io.StringIO())
        User.objects.create_user("plain_user", password="x")
        with self.assertRaises(CommandError):
            call_command("load_shop_content", "--author", "plain_user", stdout=io.StringIO())
        self.assertEqual(Entry.objects.count(), 0)

    def test_item_card_only_for_real_priced_items(self):
        """06-marketing C2.3, cms-cho-mkt §9: thẻ hàng chỉ chèn khi mã có thật, đang bán, có giá."""
        group = ItemGroup.objects.create(name="Cá biển")
        item = Item.objects.create(code="CA-THU", name="Cá thu", item_group=group, is_active=True)
        Item.objects.create(code="MUC-ONG", name="Mực ống", item_group=group, is_active=True)  # không giá
        price_list, _ = PriceList.objects.get_or_create(name="Bán lẻ", is_default=True)
        ItemPrice.objects.create(item=item, price_list=price_list, rate=165000,
                                 valid_from=timezone.localdate() - timedelta(days=1))
        self.run_cmd("--publish")
        page = Entry.objects.get(slug="gioi-thieu")
        codes = [b["item_code"] for b in page.body["blocks"] if b["type"] == "item_card"]
        self.assertEqual(codes, ["CA-THU"])
        self.assertEqual(page.status, "published")


class LoadShopContentCleanupTests(LoadShopContentBase):
    def test_publish_failure_rolls_back_and_removes_placeholder_files(self):
        """Review lô 1 L6: đăng lỗi sau khi đã tải ảnh tạm -> DB rollback, tệp ảnh tạm (kho local) bị dọn, lệnh exit != 0."""
        from unittest import mock

        from apps.common.exceptions import BusinessError

        def fail_posts(*, entry, **kwargs):
            if entry.kind == "post":
                raise BusinessError("Lỗi đăng giả lập.", code="TEST")
            return real_publish(entry=entry, **kwargs)

        from apps.content.management.commands import load_shop_content as command_module

        real_publish = command_module.publish_entry
        with mock.patch.object(command_module, "publish_entry", side_effect=fail_posts):
            with self.assertRaises(CommandError):
                self.run_cmd("--publish")
        self.assertFalse(Entry.objects.filter(kind="post").exists())
        self.assertEqual(Entry.objects.filter(kind="page", status="published").count(), 12)
        content_dir = Path(self.media) / "content"
        leftover = [p for p in content_dir.rglob("*") if p.is_file()] if content_dir.exists() else []
        self.assertEqual(leftover, [])


class LoadShopContentPageRoleTests(LoadShopContentBase):
    """SHOP-5-02 AC1: lệnh nạp gắn vai trò shipping/payment/complaints cho giao-hang, thanh-toan, khieu-nai (BR-ND-20)."""

    EXPECTED = {"giao-hang": "shipping", "thanh-toan": "payment", "khieu-nai": "complaints"}

    def roles_of(self):
        return dict(Entry.objects.filter(slug__in=self.EXPECTED).values_list("slug", "page_role"))

    def test_shop_5_02_ac1_fresh_load_sets_roles_and_footer(self):
        self.run_cmd("--publish")
        self.assertEqual(self.roles_of(), self.EXPECTED)
        resp = APIClient().get("/api/public/content/footer-links/")
        self.assertEqual(
            [row["slug"] for row in resp.json()],
            ["doi-tra", "giao-hang", "thanh-toan", "quyen-rieng-tu", "dieu-khoan", "khieu-nai"],
        )

    def _simulate_old_load(self):
        """Trạng thái staging đã nạp ở lô 1: ba trang chưa có vai trò."""
        self.run_cmd("--publish")
        Entry.objects.filter(slug__in=self.EXPECTED).update(page_role=None)

    def test_shop_5_02_rerun_assigns_roles_to_existing_pages_idempotently(self):
        """Trang đã nạp trước (chưa vai trò): chạy lại gắn vai trò, không đăng thêm phiên bản; chạy lần nữa không đổi gì."""
        self._simulate_old_load()
        versions = EntryVersion.objects.count()
        self.run_cmd("--publish")
        self.assertEqual(self.roles_of(), self.EXPECTED)
        self.assertEqual(EntryVersion.objects.count(), versions)
        self.assertEqual(Entry.objects.filter(kind="page").count(), 12)
        before = self.entry_state()
        out = self.run_cmd("--publish")
        self.assertEqual(self.entry_state(), before)
        self.assertNotIn("gắn vai trò", out)

    def test_shop_5_02_edited_page_gets_role_without_touching_content(self):
        """Lộc đã sửa giao-hang: lệnh không ghi đè nội dung nhưng vẫn gắn vai trò (trang bắt buộc phải khoá gỡ)."""
        self._simulate_old_load()
        loc = User.objects.create_user("owner_edit", password="x")
        loc.groups.add(Group.objects.get(name=roles.OWNER))
        loc = User.objects.get(pk=loc.pk)
        page = Entry.objects.get(slug="giao-hang")
        edited = {"type": "doc", "blocks": [{"type": "paragraph", "children": [{"text": "Bản Lộc sửa."}]}]}
        save_draft(entry=page, data={"body": edited}, actor=loc)

        out = self.run_cmd()
        page.refresh_from_db()
        self.assertEqual(page.page_role, "shipping")
        self.assertEqual(page.body["blocks"][0]["children"][0]["text"], "Bản Lộc sửa.")
        self.assertIn("gắn vai trò shipping", out)
        self.assertIn("bỏ qua: đã sửa", out)
        # Lần sau vẫn coi là đã sửa (không nhầm là bản lệnh nạp) và không gắn lại.
        out2 = self.run_cmd()
        self.assertIn("bỏ qua: đã sửa", out2)
        self.assertNotIn("gắn vai trò", out2)

    def test_shop_5_02_role_held_by_other_page_is_not_moved(self):
        """Vai trò shipping đã có trang khác giữ -> không chuyển vai trò, giao-hang giữ nguyên."""
        self._simulate_old_load()
        other = save_draft(
            data={"kind": "page", "slug": "giao-hang-cu", "title": "Giao hàng (cũ)", "page_role": "shipping",
                  "body": {"type": "doc", "blocks": []}},
            actor=self.author,
        )
        out = self.run_cmd("--publish")
        self.assertIn("vai trò shipping đã có trang khác giữ", out)
        self.assertEqual(Entry.objects.get(page_role="shipping").pk, other.pk)
        self.assertIsNone(Entry.objects.get(slug="giao-hang").page_role)


def _inline_text(nodes):
    return "".join(n.get("text", "") for n in nodes)


class LoadShopContentHomeBlockTests(LoadShopContentBase):
    """SHOP-5-03 (02b §3.7.2): trang cố định `home-banner`, `home-commitments` cho banner và dải cam kết trang chủ."""

    def test_shop_5_03_home_pages_published_outside_footer_without_role(self):
        self.run_cmd("--publish")
        for slug in ("home-banner", "home-commitments"):
            page = Entry.objects.get(slug=slug)
            self.assertEqual((page.kind, page.status, page.show_in_footer, page.page_role), ("page", "published", False, None))
            self.assertEqual(APIClient().get(f"/api/public/content/entries/{slug}/").status_code, 200)
        slugs = [row["slug"] for row in APIClient().get("/api/public/content/footer-links/").json()]
        self.assertNotIn("home-banner", slugs)
        self.assertNotIn("home-commitments", slugs)

    @override_settings(SHOP_MIN_QTY_KG="1")  # FISH-66 S1: câu cũ "mua từ 1 kg"; mặc định mới 0,5 ở ca dưới
    def test_shop_5_03_banner_shape_follows_contract(self):
        """Mỗi slide: heading cấp 2 + paragraph + (tuỳ chọn) paragraph chỉ có một link nội bộ. Tối đa 3 slide.
        excerpt = dải chữ đầu trang, số kg tối thiểu lấy từ settings (L7)."""
        self.run_cmd("--publish")
        data = APIClient().get("/api/public/content/entries/home-banner/").json()
        blocks = data["body"]["blocks"]
        headings = [b for b in blocks if b["type"] == "heading"]
        self.assertTrue(1 <= len(headings) <= 3)
        self.assertEqual(blocks[0], {"type": "heading", "level": 2, "text": "Mua theo lô tại cảng"})
        self.assertEqual(blocks[1]["type"], "paragraph")
        self.assertEqual(_inline_text(blocks[1]["children"]), "Hải sản tươi và cấp đông, giá theo kg, mua từ 1 kg.")
        self.assertNotIn("href", json.dumps(blocks[1]))
        button = blocks[2]
        self.assertEqual(button["type"], "paragraph")
        links = [n for n in button["children"] if n.get("href")]
        self.assertEqual(len(links), 1)
        self.assertEqual(_inline_text(button["children"]).strip(), links[0]["text"])
        self.assertTrue(links[0]["href"].startswith("/") and not links[0]["href"].startswith("//"))
        self.assertEqual(data["excerpt"], "Hải sản tươi và cấp đông theo lô · mua từ 1 kg · giao tận nhà")

    @override_settings(SHOP_MIN_QTY_KG="0.5")
    def test_shop_5_03_strip_text_reads_min_qty_from_settings(self):
        self.run_cmd("--publish")
        self.assertIn("mua từ 0,5 kg", Entry.objects.get(slug="home-banner").excerpt)

    def test_shop_5_03_commitments_one_list_bold_title_and_detail(self):
        """Một khối list, mỗi mục = phần đậm (tiêu đề) + phần thường (mô tả); 3 mục; không "Cân đúng" (S-18)."""
        self.run_cmd("--publish")
        blocks = APIClient().get("/api/public/content/entries/home-commitments/").json()["body"]["blocks"]
        self.assertEqual([b["type"] for b in blocks], ["list"])
        items = blocks[0]["items"]
        self.assertEqual(len(items), 3)
        titles = []
        for item in items:
            self.assertIn("bold", item[0].get("marks", []))
            self.assertTrue(_inline_text(item[1:]).strip())
            titles.append(item[0]["text"])
        self.assertEqual(titles, ["Tươi và cấp đông", "Giao tận nhà", "Quét mã QR"])
        self.assertIn("Đã gồm giao hàng", _inline_text(items[1]))
        self.assertNotIn("cân đúng", json.dumps(blocks, ensure_ascii=False).lower())

    def test_shop_5_03_home_pages_have_no_claim_warnings(self):
        """Nội dung nạp sẵn sạch theo máy quét CMS (không cảnh báo nào)."""
        from apps.content.body.scan import scan_entry_warnings

        self.run_cmd("--publish")
        for slug in ("home-banner", "home-commitments"):
            self.assertEqual(scan_entry_warnings(Entry.objects.get(slug=slug)), [], slug)


class LoadShopContentPolicyTextTests(LoadShopContentBase):
    """SHOP-5-06: câu tạm theo doc/ops/hoi-loc.md + Duy chốt 11/10; ô chờ số thật giữ ngoặc vuông (AC3)."""

    def page_text(self, slug):
        e = Entry.objects.get(slug=slug)
        return " ".join([e.title, e.excerpt, json.dumps(e.body, ensure_ascii=False)])

    def test_shop_5_06_duy_confirmed_numbers(self):
        self.run_cmd()
        self.assertIn("Phan Thiết", self.page_text("giao-hang"))
        complaints = self.page_text("khieu-nai")
        self.assertIn("trong vòng 2 giờ", complaints)
        self.assertNotIn("chờ Duy xác nhận", complaints)
        refund = self.page_text("doi-tra")
        self.assertIn("gọi cho bạn trong 1 ngày làm việc", refund)
        self.assertIn("chuyển tiền trong 3 ngày làm việc", refund)

    def test_shop_5_06_ac3_waiting_slots_keep_brackets(self):
        self.run_cmd()
        self.assertIn("[số] giờ", self.page_text("doi-tra"))
        self.assertIn("[Thời gian giao dự kiến", self.page_text("giao-hang"))
        self.assertIn("[mã số thuế]", self.page_text("thong-tin-nguoi-ban"))

    def test_privacy_policy_names_vietmap_instead_of_google_maps(self):
        """SHOP-3-04 (05-phap-ly §1.2c-A, decisions 2026-11-24, bất biến 9): trang quyen-rieng-tu nêu VietMap theo phương án A (tìm địa chỉ qua máy chủ Cá Về, không gửi IP/trình duyệt/họ tên/SĐT, có ô chờ tên pháp nhân và link chính sách VietMap); không còn Google Maps Platform, giữ Google Cloud ở mục hạ tầng."""
        self.run_cmd()
        privacy = self.page_text("quyen-rieng-tu")
        self.assertIn("VietMap", privacy)
        self.assertIn("[tên pháp nhân ghi trên hợp đồng hoặc hoá đơn VietMap]", privacy)
        self.assertIn("dịch vụ tìm địa chỉ tại Việt Nam", privacy)
        self.assertIn("máy chủ Cá Về (xem mục 4) chuyển tới VietMap", privacy)
        self.assertIn("VietMap không nhận địa chỉ IP", privacy)
        self.assertIn("https://maps.vietmap.vn/console/privacy-policy", privacy)
        self.assertNotIn("Google Maps Platform", privacy)
        self.assertNotIn("policies.google.com/privacy", privacy)
        self.assertNotIn("vị trí bạn ghim", privacy)
        self.assertIn("Google Cloud và Supabase", privacy)

    def test_privacy_policy_section_5_covers_remembered_recipient_and_app_install_prompt(self):
        """RC-1-AC11 (05-phap-ly §4, decisions 2026-12-20, bất biến 9): mục 5 trang quyen-rieng-tu nêu nhớ người nhận trên máy khách (khi tick, tối đa 3 người, nút xoá), cam kết đặt hộ người khác và cờ gợi ý cài app; không còn đoạn cũ phủ nhận lưu họ tên/SĐT/địa chỉ trên trình duyệt."""
        self.run_cmd()
        privacy = self.page_text("quyen-rieng-tu")
        self.assertIn("Nhớ thông tin người nhận trên máy này cho lần đặt sau", privacy)
        self.assertIn("Xoá thông tin đã lưu", privacy)
        self.assertIn("tối đa 3 người", privacy)
        self.assertIn("Đặt hộ người khác", privacy)
        self.assertIn("gợi ý cài app", privacy)
        self.assertNotIn(
            "mã tra đơn tạm thời trên chính trình duyệt của bạn để trang chạy đúng. Các thông tin này không chứa họ tên, số điện thoại hay địa chỉ, và Cá Về không thu về. Shop không dùng",
            privacy,
        )

    def test_shop_5_06_every_loaded_entry_passes_cms_scan(self):
        """Mọi trang, bài nạp sẵn không có cụm khẳng định cấm theo máy quét CMS (02b §3.7.5)."""
        from apps.content.body.scan import scan_entry_warnings

        self.run_cmd()
        for e in Entry.objects.all():
            claims = [w for w in scan_entry_warnings(e) if w["type"] == "claim"]
            self.assertEqual(claims, [], e.slug)

    @override_settings(SEPAY_ENV="PRODUCTION")
    def test_shop_5_06_ac5_production_policy_pages_flagged_waiting_legal(self):
        """AC5: production -> mọi trang Nháp; trang chính sách có ghi chú "chờ legal-vn duyệt" ở dòng nạp (AuditLog)."""
        from apps.accounts.models import AuditLog
        from apps.content.entries.services import GOLIVE_PAGE_ROLES

        self.run_cmd("--environment", "production")
        self.assertFalse(Entry.objects.exclude(status="draft").exists())
        for e in Entry.objects.all():
            log = AuditLog.objects.filter(action="content_load", object_id=str(e.pk)).latest("id")
            if e.page_role in GOLIVE_PAGE_ROLES:
                self.assertIn("chờ legal-vn duyệt", log.note, e.slug)
            else:
                self.assertNotIn("legal-vn", log.note, e.slug)


class LoadShopContentMinQtyTextTests(LoadShopContentBase):
    """FISH-66 S2 (02b §8.2, BR-BH-22, bất biến 7): mọi câu về mức mua tối thiểu trong nội dung nạp sẵn đi theo
    tham số `SHOP_MIN_QTY_KG`, không viết cứng số kg. Các trang có câu này: Cách mua hàng, Điều kiện giao dịch chung,
    Giới thiệu, Banner trang chủ."""

    # Trang có câu về mức mua tối thiểu, kèm vị trí phải có câu đó (S2-AC1).
    MIN_QTY_PAGES = {
        "cach-mua-hang": ("excerpt", "seo_description", "body"),
        "dieu-khoan": ("body",),
        "gioi-thieu": ("excerpt",),
        "home-banner": ("excerpt", "body"),
    }
    # Câu nói về mức tối thiểu: "từ N kg", "tối thiểu N kg", "ít nhất N kg". Không bắt "thêm từng 0,5 kg" (bước).
    MIN_QTY_PHRASE = re.compile(r"(?:từ|tối thiểu|ít nhất)\s+(\d+(?:[.,]\d+)?)\s*kg", re.IGNORECASE)
    # Số kg viết cứng trong file nguồn (phải đi qua {min_qty_kg} hoặc {qty_step_kg}).
    LITERAL_KG = re.compile(r"\d+(?:[.,]\d+)?\s*(?:kg|ký|kí|ki-lô|kilô)(?!\w)", re.IGNORECASE)

    def field_text(self, entry, field):
        if field == "body":
            return json.dumps(entry.body, ensure_ascii=False)
        return getattr(entry, field)

    def all_text(self, entry):
        return " ".join(
            [entry.title, entry.excerpt, entry.seo_title, entry.seo_description, json.dumps(entry.body, ensure_ascii=False)]
        )

    def assert_min_qty_text(self, expected):
        for slug, fields in self.MIN_QTY_PAGES.items():
            entry = Entry.objects.get(slug=slug)
            for field in fields:
                self.assertIn(f"từ {expected} kg", self.field_text(entry, field), f"{slug}.{field}")
        for entry in Entry.objects.all():
            text = self.all_text(entry)
            self.assertNotIn("{min_qty_kg}", text, entry.slug)
            self.assertNotIn("{qty_step_kg}", text, entry.slug)
            for number in self.MIN_QTY_PHRASE.findall(text):
                self.assertEqual(number, expected, f"{entry.slug}: mức tối thiểu ghi {number} kg")

    @override_settings(SHOP_MIN_QTY_KG=Decimal("0.5"), SHOP_QTY_STEP_KG=Decimal("0.5"))
    def test_s2_ac1_min_qty_half_kg_written_vietnamese_style(self):
        """S2-AC1 (BR-BH-22): tham số 0,5 -> các trang ghi "từ 0,5 kg" (dấu phẩy), không còn "từ 1 kg" về mức mua."""
        self.run_cmd("--publish")
        self.assert_min_qty_text("0,5")
        for entry in Entry.objects.all():
            self.assertNotIn("0.5 kg", self.all_text(entry), entry.slug)
        public = APIClient().get("/api/public/content/entries/cach-mua-hang/").json()
        self.assertIn("từ 0,5 kg", public["excerpt"])
        self.assertIn("Mỗi món từ 0,5 kg, thêm từng 0,5 kg.", json.dumps(public["body"], ensure_ascii=False))

    @override_settings(SHOP_MIN_QTY_KG=Decimal("1"), SHOP_QTY_STEP_KG=Decimal("0.5"))
    def test_s2_ac4_min_qty_follows_setting_when_one_kg(self):
        """S2-AC4 (bất biến 7): môi trường chưa bật 0,5 (tham số 1) -> chữ ghi "từ 1 kg", không viết cứng 0,5."""
        self.run_cmd("--publish")
        self.assert_min_qty_text("1")

    def test_s2_source_files_have_no_hard_coded_kg(self):
        """S2 (bất biến 7): file nguồn không viết cứng số kg; mức tối thiểu và bước đi qua {min_qty_kg}, {qty_step_kg}."""
        for name in ("categories.json", "pages.json", "posts.json"):
            data = json.loads((SOURCE_DIR / name).read_text(encoding="utf-8"))
            for text in _all_strings(data):
                self.assertIsNone(self.LITERAL_KG.search(text), f"{name}: {text}")

    def test_s2_ac2_rerun_after_param_change_keeps_owner_edit(self):
        """S2-AC2: trang Cách mua đã nạp (1 kg), Lộc sửa một đoạn khác; đổi tham số 0,5 rồi chạy lại lệnh nạp
        -> bỏ qua trang đó, giữ nguyên chữ Lộc sửa. Vì vậy nội dung staging/production phải sửa tay ở màn Nội dung ERP."""
        with override_settings(SHOP_MIN_QTY_KG=Decimal("1")):
            self.run_cmd()
        owner = User.objects.create_user("owner_two", password="x")
        owner.groups.add(Group.objects.get(name=roles.OWNER))
        owner = User.objects.get(pk=owner.pk)
        page = Entry.objects.get(slug="cach-mua-hang")
        edited_body = {"type": "doc", "blocks": [{"type": "paragraph", "children": [{"text": "Đoạn Lộc sửa."}]}]}
        save_draft(entry=page, data={"body": edited_body}, actor=owner)

        with override_settings(SHOP_MIN_QTY_KG=Decimal("0.5")):
            out = self.run_cmd()
        page.refresh_from_db()
        self.assertIn("bỏ qua: đã sửa", out)
        self.assertIn("cach-mua-hang", out)
        self.assertEqual(page.body["blocks"][0]["children"][0]["text"], "Đoạn Lộc sửa.")
        self.assertIn("từ 1 kg", page.excerpt)  # trang bị bỏ qua giữ nguyên, kể cả tóm tắt


class LoadShopContentCategoryRenameCopyTests(LoadShopContentBase):
    """CR-12 (06-marketing.md, 05-phap-ly.md §1.5 & §2, BR-DM-25, BR-DM-36, BR-DM-40, L9):
    câu chữ công khai 'hải sản tươi và cấp đông', giữ bài mẹo rã đông, mục Hot deal trong Chính sách thanh toán,
    và không ghi đè bản đã sửa tay / đã đăng khác bản nạp."""

    TEMPERATURE_RE = re.compile(r"\d+\s*[–\-~]?\s*\d*\s*°\s*c\b", re.IGNORECASE)

    def _entry_full_text(self, slug: str) -> str:
        entry = Entry.objects.get(slug=slug)
        return " ".join(
            [entry.title, entry.excerpt, entry.seo_title, entry.seo_description, json.dumps(entry.body, ensure_ascii=False)]
        )

    def test_cr12_ac2_fresh_and_frozen_copy_replaces_all_frozen_claims_and_keeps_thawing_guides(self):
        """CR-12-AC2 (BR-DM-36): các trang/chuyên mục/bài nấu không còn khẳng định mọi hàng là cấp đông hay
        'cất ngay vào ngăn đá' cho mọi đơn; hai bài và chuyên mục mẹo rã đông giữ nguyên."""
        self.run_cmd("--publish")

        how_to_buy = Entry.objects.get(slug="cach-mua-hang")
        self.assertIn("hải sản tươi và cấp đông", how_to_buy.seo_description)
        how_to_buy_body = json.dumps(how_to_buy.body, ensure_ascii=False)
        self.assertIn(
            "Hải sản tươi và cấp đông, mua theo từng lô tại cảng. Khi nhận hàng, hàng tươi chưa nấu ngay bạn giữ ngăn mát, hàng cấp đông giữ ngăn đá; xem mục Bảo quản trên trang từng món.",
            how_to_buy_body,
        )
        self.assertNotIn("cất ngay vào ngăn đá", how_to_buy_body.lower())

        about = Entry.objects.get(slug="gioi-thieu")
        self.assertIn("bán hải sản tươi và cấp đông theo kg từ 0,5 kg", about.excerpt)
        self.assertIn("bán hải sản tươi và cấp đông theo kg, giao tận nhà ở Phan Thiết", about.seo_description)
        about_body = json.dumps(about.body, ensure_ascii=False)
        self.assertIn("Cá Về mua hải sản theo từng lô tại cảng, bán hải sản tươi và cấp đông theo kg, giao tận nhà bạn.", about_body)
        self.assertIn("Giữ lạnh theo lô.", about_body)
        self.assertIn("Bảo quản theo từng loại hàng", about_body)
        self.assertIn(
            "Hàng tươi chưa nấu ngay bạn giữ ngăn mát; hàng cấp đông cất vào ngăn đá. Cách bảo quản ghi riêng ở từng món, hạn dùng ghi theo từng lô.",
            about_body,
        )
        self.assertNotIn("Giữ đông theo lô", about_body)
        self.assertNotIn("Cấp đông theo lô, rã đông là nấu", about_body)
        self.assertNotIn("Cất ngay vào ngăn đá nếu chưa nấu", about_body)
        self.assertIn("Rã đông đúng", about_body)

        commitments = Entry.objects.get(slug="home-commitments")
        self.assertEqual(
            commitments.excerpt,
            "Hải sản tươi và cấp đông theo lô, giao tận nhà ở Phan Thiết, thanh toán bằng chuyển khoản quét mã QR.",
        )

        thaw_cat = Category.objects.get(slug="ra-dong")
        self.assertEqual(thaw_cat.description, "Cách rã đông từng loại hải sản cấp đông trước khi nấu.")
        steam_cat = Category.objects.get(slug="mon-hap")
        self.assertEqual(steam_cat.description, "Món hấp đơn giản từ cá, mực, tôm tươi và cấp đông.")

        # Hai bài mẹo rã đông giữ nguyên hướng dẫn cho hàng cấp đông.
        self.assertIn("Rã đông cá cấp đông trong ngăn mát", Entry.objects.get(slug="ra-dong-ca-dung-cach").seo_description)
        self.assertIn("Cách rã đông tôm cấp đông trong ngăn mát", Entry.objects.get(slug="ra-dong-tom").seo_description)

        # Ba bài món nấu không còn mặc định nguyên liệu chỉ là hàng cấp đông.
        squid = self._entry_full_text("muc-ong-hap-chien-hay-xao")
        self.assertNotIn("Mực ống cấp đông nấu món gì", squid)
        self.assertIn("Mực ống tươi đã làm sạch chỉ cần rửa lại là nấu được; nếu là mực cấp đông thì rã đông trong ngăn mát trước.", squid)
        for slug in ("ca-thu-hap-gung-hanh", "ca-thu-chien-sa-ot"):
            txt = self._entry_full_text(slug)
            self.assertNotIn("cá thu cắt khúc cấp đông", txt)
            self.assertIn("500 g cá thu cắt khúc (nếu dùng hàng cấp đông thì rã đông trước)", txt)

    def test_cr12_ac3_payment_policy_includes_hot_deal_section_and_discount_cap_sentence(self):
        """CR-12-AC3 (05-phap-ly §1.5, Q-L2, BR-DM-40): trang Chính sách thanh toán có mục '6. Hot deal' kèm câu trần 50%."""
        self.run_cmd("--publish")
        payment = Entry.objects.get(page_role="payment")
        self.assertEqual(payment.slug, "thanh-toan")
        headings = [b["text"] for b in payment.body["blocks"] if b["type"] == "heading" and b.get("level") == 2]
        self.assertEqual(
            headings,
            [
                "1. Hình thức thanh toán",
                "2. Thời gian giữ hàng",
                "3. Xác nhận thanh toán",
                "4. Số tiền chưa khớp",
                "5. Mã giảm giá",
                "6. Hot deal",
                "7. Hoá đơn",
            ],
        )
        body_text = json.dumps(payment.body, ensure_ascii=False)
        self.assertIn("Mã không cộng dồn với ưu đãi tự động khác; Cá Về tự chọn mức có lợi hơn cho bạn. Riêng món đang Hot deal vẫn dùng được mã theo mục 6.", body_text)
        self.assertIn(
            "Hot deal là giá giảm của từng món trong thời gian ghi kèm món. Giá cũ hiển thị là giá Cá Về bán ngay trước đợt giảm. Đơn đặt trong thời gian Hot deal giữ giá Hot deal; nếu Hot deal kết thúc trước khi bạn bấm Đặt hàng, Shop báo giá mới trước khi tạo đơn. Mã giảm giá dùng được cùng Hot deal; tổng giảm của đơn tối đa 50% giá niêm yết.",
            body_text,
        )

    def test_cr12_ac4_published_manual_edit_not_overwritten_even_if_draft_restored_to_loaded_version(self):
        """CR-12-AC4: bài trên CMS đã có phiên bản đăng sửa tay khác bản nạp (kể cả cùng người chạy lệnh và nháp vừa khôi phục về v1)
        -> chạy lại load_shop_content không --overwrite phải bỏ qua, giữ nguyên phiên bản đang đăng và chuyên mục đã có."""
        from apps.content.entries.services import publish_entry, restore_entry_version

        self.run_cmd("--publish")
        steam_cat = Category.objects.get(slug="mon-hap")
        Category.objects.filter(pk=steam_cat.pk).update(description="Mô tả chuyên mục Chủ sửa trên ERP.")

        page = Entry.objects.get(slug="thanh-toan")
        manual_body = {"type": "doc", "blocks": [{"type": "paragraph", "children": [{"text": "Chính sách Chủ đã sửa và đăng trên ERP."}]}]}
        page = save_draft(entry=page, data={"body": manual_body}, actor=self.author)
        publish_entry(entry=page, actor=self.author, row_version=page.row_version, checklist_confirmed=True)
        page.refresh_from_db()
        self.assertEqual(page.published_version.version, 2)

        # Khôi phục bản nháp về v1 (trùng hash lần nạp đầu, cùng updated_by = self.author) trong khi bản đang đăng trên Shop vẫn là v2.
        restore_entry_version(entry=page, actor=self.author, version_no=1, row_version=page.row_version)

        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        for name in ("categories.json", "pages.json", "posts.json"):
            shutil.copy(SOURCE_DIR / name, tmp / name)
        pages_data = json.loads((tmp / "pages.json").read_text(encoding="utf-8"))
        for spec in pages_data["pages"]:
            if spec["slug"] == "thanh-toan":
                spec["body"].append("Dòng mới trong tệp nguồn.")
        (tmp / "pages.json").write_text(json.dumps(pages_data, ensure_ascii=False), encoding="utf-8")

        out = self.run_cmd("--publish", "--source", str(tmp))
        page.refresh_from_db()
        steam_cat.refresh_from_db()
        self.assertIn("bỏ qua: đã sửa: thanh-toan", out)
        self.assertEqual(EntryVersion.objects.filter(entry=page).count(), 2)
        self.assertIn(
            "Chính sách Chủ đã sửa và đăng trên ERP.",
            json.dumps(page.published_version.body, ensure_ascii=False),
        )
        self.assertEqual(steam_cat.description, "Mô tả chuyên mục Chủ sửa trên ERP.")

    def test_cr12_ac5_modified_entries_and_categories_pass_public_text_and_claim_filters(self):
        """CR-12-AC5 (BR-DM-25, L9, 05-phap-ly §2): mọi câu chữ nạp sẵn qua public_text_error, public_claim_error,
        máy quét CMS và không ghi nhiệt độ cụ thể."""
        from apps.catalog.items.public_text import public_claim_error, public_text_error
        from apps.content.body.scan import scan_entry_warnings

        self.run_cmd("--publish")
        for cat in Category.objects.all():
            for text in (cat.name, cat.description):
                self.assertIsNone(public_text_error(text), f"{cat.slug}: {text}")
                self.assertIsNone(public_claim_error(text), f"{cat.slug}: {text}")
                self.assertIsNone(self.TEMPERATURE_RE.search(text), f"{cat.slug}: {text}")

        cr12_slugs = (
            "cach-mua-hang",
            "gioi-thieu",
            "thanh-toan",
            "home-banner",
            "home-commitments",
            "ra-dong-ca-dung-cach",
            "ra-dong-tom",
            "muc-ong-hap-chien-hay-xao",
            "ca-thu-hap-gung-hanh",
            "ca-thu-chien-sa-ot",
        )
        for slug in cr12_slugs:
            entry = Entry.objects.get(slug=slug)
            self.assertEqual(scan_entry_warnings(entry), [], slug)
            texts = [entry.title, entry.excerpt, entry.seo_title, entry.seo_description]
            for block in entry.body.get("blocks", []):
                if block.get("text"):
                    texts.append(block["text"])
                for child in block.get("children", []):
                    if child.get("text"):
                        texts.append(child["text"])
                for item in block.get("items", []):
                    for child in item:
                        if child.get("text"):
                            texts.append(child["text"])
            for text in texts:
                self.assertIsNone(public_text_error(text), f"{slug}: {text}")
                self.assertIsNone(public_claim_error(text), f"{slug}: {text}")
                self.assertIsNone(self.TEMPERATURE_RE.search(text), f"{slug}: {text}")

