"""
Kiểm thử lệnh quản trị `issue_osin_portal_key`, khả năng chịu lỗi cache của `mark_job_run`,
và hồi quy hai hàm kiểm tra sức khoẻ job (`stale_booked_order_count`, `stale_confirmation_task_counts`) (02b §2.2, §3.1a, §7, §8).
Toàn bộ dữ liệu là giả (bất biến 9).
"""
from datetime import timedelta
from decimal import Decimal
import hashlib
import io
import os
import re
import tempfile
from unittest import mock

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.catalog.models import Item, ItemGroup, ItemPrice, PriceList
from apps.common.tests.fixtures import make_confirming_note
from apps.delivery.models import ConfirmationTask
from apps.inventory.batches import services as batch_services
from apps.inventory.models import Warehouse
from apps.purchasing.models import Supplier
from apps.sales.models import SalesOrder
from apps.sales.orders import services as order_services


class IssueOsinPortalKeyCommandTests(TestCase):
    def test_issue_key_prints_matching_key_and_hash_writes_no_files_and_authenticates(self):
        """02b §2.2, §8: issue_osin_portal_key in mã gốc 43 ký tự + SHA-256 khớp nhau, không tạo file, dùng gọi cổng được."""
        out1 = io.StringIO()
        out2 = io.StringIO()
        prev_cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as tmpdir:
            try:
                os.chdir(tmpdir)
                call_command("issue_osin_portal_key", stdout=out1)
                call_command("issue_osin_portal_key", stdout=out2)
                created_files = os.listdir(tmpdir)
            finally:
                os.chdir(prev_cwd)

        self.assertEqual(created_files, [])

        text1 = out1.getvalue()
        text2 = out2.getvalue()
        key_match_1 = re.search(r"OSIN_PORTAL_KEY=([A-Za-z0-9_-]{40,100})", text1)
        hash_match_1 = re.search(r"OSIN_PORTAL_KEY_SHA256=([0-9a-f]{64})", text1)
        self.assertIsNotNone(key_match_1, text1)
        self.assertIsNotNone(hash_match_1, text1)

        raw_key_1 = key_match_1.group(1)
        sha_1 = hash_match_1.group(1)
        self.assertEqual(len(raw_key_1), 43)
        self.assertEqual(hashlib.sha256(raw_key_1.encode("utf-8")).hexdigest(), sha_1)

        key_match_2 = re.search(r"OSIN_PORTAL_KEY=([A-Za-z0-9_-]{40,100})", text2)
        self.assertIsNotNone(key_match_2)
        self.assertNotEqual(raw_key_1, key_match_2.group(1))

        with override_settings(OSIN_PORTAL_KEY_SHA256=[sha_1], OSIN_PORTAL_ENV="staging", SEPAY_ENV="SANDBOX"):
            resp = APIClient().get(
                "/api/osin/v1/health",
                HTTP_AUTHORIZATION=f"Bearer {raw_key_1}",
            )
            self.assertEqual(resp.status_code, 200)


class HeartbeatResilienceAndJobHealthTests(TestCase):
    def setUp(self):
        cache.clear()
        g = ItemGroup.objects.create(name="Cá Lệnh")
        self.item = Item.objects.create(code="CA-CMD-01", name="Cá lệnh", item_group=g)
        pl = PriceList.objects.create(name="Lẻ lệnh", is_default=True)
        ItemPrice.objects.create(
            price_list=pl,
            item=self.item,
            rate=Decimal("100000"),
            valid_from=timezone.localdate() - timedelta(days=1),
        )
        b = batch_services.create_batch(
            item=self.item,
            supplier=Supplier.objects.create(name="Đầu mối Lệnh"),
            warehouse=Warehouse.objects.create(name="Kho Lệnh"),
            received_date=timezone.localdate(),
            qty=Decimal("30"),
            purchase_rate=Decimal("55000"),
        )
        batch_services.publish_batch(batch=b, actor=None)

    def tearDown(self):
        cache.clear()

    @override_settings(INTERNAL_SERVICE_TOKEN="cmd-tick-token-0123456789abcdef")
    def test_cache_failure_in_mark_job_run_never_breaks_jobs(self):
        """02b §3.1a, §7: cache.set lỗi không bao giờ làm hỏng cancel_unpaid_expired, process_confirmation_deadlines hay periodic-tick."""
        order = order_services.create_order(
            customer_phone="0900000555",
            customer_name="Khách Giả Lệnh",
            delivery_address="Số 5 Đường Giả",
            phone="0900000555",
            lines=[{"item_code": "CA-CMD-01", "qty": Decimal("1")}],
        )
        order.booked_expires_at = timezone.now() - timedelta(minutes=15)
        order.save(update_fields=["booked_expires_at"])

        with mock.patch.object(cache, "set", side_effect=RuntimeError("cache write down")):
            cancelled_n = order_services.cancel_unpaid_expired()
            self.assertEqual(cancelled_n, 1)

            out = io.StringIO()
            call_command("process_confirmation_deadlines", stdout=out)
            self.assertIn("Đã chuyển Quản lý", out.getvalue())

            tick_resp = APIClient().post(
                "/api/internal/jobs/periodic-tick/",
                format="json",
                HTTP_X_INTERNAL_TOKEN="cmd-tick-token-0123456789abcdef",
            )
            self.assertEqual(tick_resp.status_code, 200)
            self.assertIs(tick_resp.json()["confirmation_ok"], True)

        order.refresh_from_db()
        self.assertEqual(order.status, SalesOrder.Status.AUTO_CANCELLED)

    @override_settings(CONFIRMATION_AUTO_CANCEL_ENABLED=True)
    def test_job_health_commands_preserve_exit_codes_and_messages_after_extraction(self):
        """02b §3.1a, §8: check_ttl_job_health và check_confirmation_job_health giữ nguyên exit code và thông điệp."""
        out_ttl = io.StringIO()
        call_command("check_ttl_job_health", "--grace-minutes", "5", stdout=out_ttl)
        self.assertIn("Job huỷ TTL khoẻ", out_ttl.getvalue())

        stale_order = order_services.create_order(
            customer_phone="0900000556",
            customer_name="Khách Giả Treo",
            delivery_address="Số 6 Đường Giả",
            phone="0900000556",
            lines=[{"item_code": "CA-CMD-01", "qty": Decimal("1")}],
        )
        stale_order.booked_expires_at = timezone.now() - timedelta(minutes=20)
        stale_order.save(update_fields=["booked_expires_at"])

        with self.assertLogs("cangca.sales.ttl", level="ERROR"):
            with self.assertRaises(SystemExit) as ttl_exit:
                call_command("check_ttl_job_health", "--grace-minutes", "5", stderr=io.StringIO())
        self.assertEqual(ttl_exit.exception.code, 1)

        # Kiểm tra check_confirmation_job_health với cả nhánh ESCALATED quá hạn khi cờ tự huỷ bật
        out_conf = io.StringIO()
        call_command("check_confirmation_job_health", stdout=out_conf)
        self.assertIn("khoẻ", out_conf.getvalue())

        _, _, note = make_confirming_note("SO261228-CMDESC", "0900000557")
        task = note.confirmation
        task.state = ConfirmationTask.State.ESCALATED
        task.escalation_reason = ConfirmationTask.EscalationReason.UNREACHABLE
        task.escalated_at = timezone.now() - timedelta(minutes=60)
        task.save(update_fields=["state", "escalation_reason", "escalated_at", "updated_at"])

        with self.assertLogs("cangca.delivery.confirmation", level="ERROR"):
            with self.assertRaises(SystemExit) as conf_exit:
                call_command("check_confirmation_job_health", stderr=io.StringIO())
        self.assertEqual(conf_exit.exception.code, 1)
