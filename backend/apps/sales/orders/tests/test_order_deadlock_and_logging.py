"""
Kiểm thử cho LT-2 (sửa sau chịu tải):
- LT-2-AC1 (B1): khoá và giữ chỗ lô theo thứ tự cố định tăng dần `Batch.pk` (gom cùng lô của nhiều dòng),
  giữ nguyên FEFO, thứ tự `SalesOrderLine` như giỏ, ảnh chụp `unit_cost`, thiếu thành phần rollback cả đơn (BR-BH-02/05/07).
- LT-2-AC2 (B1 dự phòng): bắt `OperationalError` deadlock `40P01`, thử lại transaction tạo đơn tối đa 1 lần;
  vẫn lỗi thì trả lỗi nghiệp vụ có mã để khách thử lại, không trả 500 thô.
- LT-2-AC3 (B3): cấu hình `LOGGING` xuất traceback lỗi 500 ra stderr cho `django.request` (ERROR) và root (WARNING),
  không ghi `request.data`/header/body/biến cục bộ (bất biến 9), im lặng khi chạy test.
Dữ liệu khách trong test hoàn toàn là dữ liệu giả.
"""
import datetime
import io
import json
import logging
import sys
import threading
from decimal import Decimal
from unittest import mock, skipUnless

import psycopg.errors
from django.conf import settings
from django.core.handlers.exception import convert_exception_to_response
from django.db import IntegrityError, OperationalError, connection
from django.test import RequestFactory, TransactionTestCase, override_settings
from django.utils import timezone

from apps.catalog.models import BundleLine, Item, ItemGroup, ItemPrice, PriceList
from apps.common.tests.postgres_race import PostgresRaceFixtureMixin
from apps.inventory.batches import services as batch_services
from apps.inventory.models import Batch, Warehouse
from apps.purchasing.models import Supplier
from apps.sales.models import SalesOrder, SalesOrderLine, SalesOrderLineBatch
from apps.sales.orders import services

from .test_shop_create import FAKE_ADDRESS, FAKE_NAME, FAKE_PHONE, ShopCreateBase

JOIN_TIMEOUT_SECONDS = 15
RACE_ROUNDS = 10


def _make_psycopg_deadlock_error() -> OperationalError:
    """Dựng `django.db.OperationalError` bọc `psycopg.errors.DeadlockDetected` (`sqlstate == '40P01'`)."""
    pg_exc = psycopg.errors.DeadlockDetected("deadlock detected")
    dj_exc = OperationalError("deadlock detected")
    dj_exc.__cause__ = pg_exc
    return dj_exc


def _make_pgcode_deadlock_error() -> OperationalError:
    """Dựng `django.db.OperationalError` gắn trực tiếp `pgcode = '40P01'`."""
    dj_exc = OperationalError("deadlock detected")
    dj_exc.pgcode = "40P01"
    return dj_exc


class OrderBatchLockOrderTests(ShopCreateBase):
    """LT-2-AC1 (B1): đơn vị kiểm thứ tự khoá lô luôn tăng dần `Batch.pk` và gom cùng lô của nhiều dòng."""

    def setUp(self):
        super().setUp()
        self.item_first = self._item("CA-THU", price="200000")
        self.batch_low_pk = self._stocked_batch(self.item_first, "30", rate="110000")
        self.item_second = self._item("MUC-LA", price="250000")
        self.batch_high_pk = self._stocked_batch(self.item_second, "30", rate="140000")
        self.assertLess(self.batch_low_pk.pk, self.batch_high_pk.pk)

    @override_settings(SHOP_MAX_OPEN_ORDERS_PER_PHONE=10, SHOP_MAX_OPEN_ORDERS_PER_IP=10)
    def test_reserve_locks_batches_in_ascending_pk_order_regardless_of_cart_order(self):
        """LT-2-AC1: giỏ xuôi hay ngược đều gọi `reserve` theo `Batch.pk` tăng dần; dòng đơn vẫn theo thứ tự giỏ."""
        real_reserve = batch_services.reserve

        for cart, expected_line_codes in (
            ([("CA-THU", "1"), ("MUC-LA", "1.5")], ["CA-THU", "MUC-LA"]),
            ([("MUC-LA", "1.5"), ("CA-THU", "1")], ["MUC-LA", "CA-THU"]),
        ):
            locked_calls = []

            def spy_reserve(*, batch, qty):
                locked_calls.append((batch.pk, qty))
                return real_reserve(batch=batch, qty=qty)

            with mock.patch.object(batch_services, "reserve", side_effect=spy_reserve):
                resp = self.post(cart)

            self.assertEqual(resp.status_code, 201, resp.content)
            self.assertEqual(
                locked_calls,
                [
                    (self.batch_low_pk.pk, Decimal("1")),
                    (self.batch_high_pk.pk, Decimal("1.5")),
                ],
            )
            order = SalesOrder.objects.get(code=resp.json()["order_code"])
            line_codes = list(order.lines.order_by("pk").values_list("item__code", flat=True))
            self.assertEqual(line_codes, expected_line_codes)
            costs_by_batch = dict(
                SalesOrderLineBatch.objects.filter(order_line__order=order).values_list("batch_id", "unit_cost")
            )
            self.assertEqual(costs_by_batch[self.batch_low_pk.pk], Decimal("110000.00"))
            self.assertEqual(costs_by_batch[self.batch_high_pk.pk], Decimal("140000.00"))

    def test_shared_component_across_simple_and_bundle_lines_merges_same_batch_and_preserves_fefo(self):
        """LT-2-AC1: món lẻ và combo chung thành phần -> FEFO chuẩn xuyên dòng, gom cùng lô chỉ khoá 1 lần theo pk tăng dần."""
        part_x = self._item("TOM-THE", price="180000")
        # Lô pk nhỏ nhưng hạn xa (ra sau theo FEFO)
        batch_x_far_low_pk = self._stocked_batch(part_x, "5", rate="95000", received=self.today)
        Batch.objects.filter(pk=batch_x_far_low_pk.pk).update(
            expiry_date=self.today + datetime.timedelta(days=60)
        )
        # Lô pk lớn hơn nhưng hạn sớm (ra trước theo FEFO), chỉ có 2 kg
        batch_x_soon_high_pk = self._stocked_batch(part_x, "2", rate="82000", received=self.today)
        Batch.objects.filter(pk=batch_x_soon_high_pk.pk).update(
            expiry_date=self.today + datetime.timedelta(days=10)
        )
        batch_x_far_low_pk.refresh_from_db()
        batch_x_soon_high_pk.refresh_from_db()

        part_y = self._item("NGHEU", price="90000")
        batch_y = self._stocked_batch(part_y, "10", rate="45000")
        self.combo("COMBO-HAI-SAN", [(part_x, "1"), (part_y, "1")], price="260000")

        # Dòng 0 cần 1.5 kg TOM-THE; Dòng 1 (combo) cần 1.0 kg TOM-THE + 1.0 kg NGHEU.
        # Tổng TOM-THE = 2.5 kg -> FEFO lấy hết 2.0 kg từ batch_x_soon_high_pk + 0.5 kg từ batch_x_far_low_pk.
        real_reserve = batch_services.reserve
        locked_calls = []

        def spy_reserve(*, batch, qty):
            locked_calls.append((batch.pk, qty))
            return real_reserve(batch=batch, qty=qty)

        with mock.patch.object(batch_services, "reserve", side_effect=spy_reserve):
            resp = self.post([("COMBO-HAI-SAN", "1"), ("TOM-THE", "1.5")])

        self.assertEqual(resp.status_code, 201, resp.content)
        locked_pks = [pk for pk, _qty in locked_calls]
        # Mỗi lô chỉ được khoá và giữ chỗ đúng 1 lần, theo thứ tự pk tăng dần nghiêm ngặt.
        self.assertEqual(locked_pks, sorted(set(locked_pks)))
        self.assertEqual(
            dict(locked_calls),
            {
                batch_x_far_low_pk.pk: Decimal("0.5"),
                batch_x_soon_high_pk.pk: Decimal("2.0"),
                batch_y.pk: Decimal("1.0"),
            },
        )

        order = SalesOrder.objects.get(code=resp.json()["order_code"])
        lines = list(SalesOrderLine.objects.filter(order=order).order_by("pk"))
        self.assertEqual([ln.item.code for ln in lines], ["COMBO-HAI-SAN", "TOM-THE"])

        # Dòng 0 (combo): 1.0 kg TOM-THE lấy từ lô hạn sớm + 1.0 kg NGHEU
        combo_allocs = list(
            SalesOrderLineBatch.objects.filter(order_line=lines[0]).order_by("pk").values_list(
                "component_item__code", "batch_id", "qty", "unit_cost"
            )
        )
        self.assertEqual(
            combo_allocs,
            [
                ("TOM-THE", batch_x_soon_high_pk.pk, Decimal("1.000"), Decimal("82000.00")),
                ("NGHEU", batch_y.pk, Decimal("1.000"), Decimal("45000.00")),
            ],
        )
        # Dòng 1 (món lẻ TOM-THE 1.5 kg): vét 1.0 kg còn lại của lô hạn sớm + 0.5 kg của lô hạn xa
        simple_allocs = list(
            SalesOrderLineBatch.objects.filter(order_line=lines[1]).order_by("pk").values_list(
                "component_item__code", "batch_id", "qty", "unit_cost"
            )
        )
        self.assertEqual(
            simple_allocs,
            [
                ("TOM-THE", batch_x_soon_high_pk.pk, Decimal("1.000"), Decimal("82000.00")),
                ("TOM-THE", batch_x_far_low_pk.pk, Decimal("0.500"), Decimal("95000.00")),
            ],
        )


@skipUnless(connection.vendor == "postgresql", "Cần PostgreSQL: select_for_update không có tác dụng trên SQLite.")
class OrderReverseCartPostgresRaceTests(PostgresRaceFixtureMixin, TransactionTestCase):
    """LT-2-AC1 (B1): hai luồng thật đặt giỏ ngược thứ tự (gồm cả combo) đồng thời trên PostgreSQL không deadlock."""

    def setUp(self):
        today = timezone.localdate()
        group = ItemGroup.objects.create(name="Hải sản thử đua")
        self.item_a = Item.objects.create(code="RACE-A", name="Cá A", item_group=group)
        self.item_b = Item.objects.create(code="RACE-B", name="Cá B", item_group=group)
        self.item_c = Item.objects.create(code="RACE-C", name="Cá C", item_group=group)
        self.combo = Item.objects.create(
            code="RACE-COMBO", name="Combo BC", item_group=group, item_type=Item.ItemType.BUNDLE
        )
        BundleLine.objects.create(bundle=self.combo, component=self.item_b, qty_per_bundle=Decimal("0.5"))
        BundleLine.objects.create(bundle=self.combo, component=self.item_c, qty_per_bundle=Decimal("0.5"))

        price_list = PriceList.objects.create(name="Bán lẻ", is_default=True)
        for it, rate in (
            (self.item_a, "100000"),
            (self.item_b, "120000"),
            (self.item_c, "140000"),
            (self.combo, "250000"),
        ):
            ItemPrice.objects.create(
                price_list=price_list,
                item=it,
                rate=Decimal(rate),
                valid_from=today - datetime.timedelta(days=1),
            )
        supplier = Supplier.objects.create(name="Đầu mối giả")
        warehouse = Warehouse.objects.create(name="Kho giả")
        self.batches = {}
        for it in (self.item_a, self.item_b, self.item_c):
            b = batch_services.create_batch(
                item=it,
                supplier=supplier,
                warehouse=warehouse,
                received_date=today,
                qty=Decimal("100"),
                purchase_rate=Decimal("70000"),
            )
            batch_services.publish_batch(batch=b, actor=None)
            self.batches[it.code] = b

    def test_two_threads_with_reverse_carts_and_bundle_succeed_without_deadlock(self):
        """LT-2-AC1: 10 vòng × 2 luồng đặt ngược thứ tự [RACE-A, RACE-COMBO] vs [RACE-COMBO, RACE-A] -> cả hai thành công."""
        forward_lines = [
            {"item_code": "RACE-A", "qty": Decimal("1")},
            {"item_code": "RACE-COMBO", "qty": Decimal("1")},
        ]
        reverse_lines = [
            {"item_code": "RACE-COMBO", "qty": Decimal("1")},
            {"item_code": "RACE-A", "qty": Decimal("1")},
        ]

        for round_idx in range(RACE_ROUNDS):
            with self.subTest(round=round_idx):
                barrier = threading.Barrier(2)
                outcomes = []

                def worker(lines, phone_num):
                    try:
                        barrier.wait(JOIN_TIMEOUT_SECONDS)
                        services.create_order(
                            customer_phone=phone_num,
                            customer_name="Khách giả",
                            delivery_address="1 Đường Thử",
                            phone=phone_num,
                            lines=lines,
                        )
                        outcomes.append("ok")
                    except Exception as exc:  # noqa: BLE001
                        outcomes.append(f"ERROR {type(exc).__name__}: {exc}")
                    finally:
                        connection.close()

                t1 = threading.Thread(target=worker, args=(forward_lines, f"09007{round_idx:04d}1"))
                t2 = threading.Thread(target=worker, args=(reverse_lines, f"09007{round_idx:04d}2"))
                t1.start()
                t2.start()
                for t in (t1, t2):
                    t.join(JOIN_TIMEOUT_SECONDS)
                    self.assertFalse(t.is_alive(), "luồng bị treo quá hạn (nghi deadlock)")
                self.assertEqual(outcomes, ["ok", "ok"], outcomes)

        for code, expected_reserved in (
            ("RACE-A", Decimal(RACE_ROUNDS * 2)),
            ("RACE-B", Decimal(RACE_ROUNDS)),
            ("RACE-C", Decimal(RACE_ROUNDS)),
        ):
            self.batches[code].refresh_from_db()
            self.assertEqual(self.batches[code].qty_reserved, expected_reserved)


class OrderDeadlockRetryTests(ShopCreateBase):
    """LT-2-AC2 (B1 dự phòng): thử lại tối đa 1 lần khi gặp `OperationalError` deadlock `40P01`."""

    def setUp(self):
        super().setUp()
        self.item = self._item("CA-BOP", price="220000")
        self.batch = self._stocked_batch(self.item, "20", rate="130000")

    def test_deadlock_40p01_first_attempt_retries_once_and_succeeds(self):
        """LT-2-AC2: lần đầu gặp `OperationalError` có `__cause__.sqlstate == '40P01'` -> thử lại thành công, không nhân đôi."""
        real_reserve = batch_services.reserve
        calls = {"n": 0}

        def flaky_reserve(*, batch, qty):
            calls["n"] += 1
            if calls["n"] == 1:
                raise _make_psycopg_deadlock_error()
            return real_reserve(batch=batch, qty=qty)

        with mock.patch.object(batch_services, "reserve", side_effect=flaky_reserve):
            resp = self.post([("CA-BOP", "2")])

        self.assertEqual(resp.status_code, 201, resp.content)
        self.assertEqual(calls["n"], 2)
        self.assertEqual(SalesOrder.objects.count(), 1)
        self.batch.refresh_from_db()
        self.assertEqual(self.batch.qty_reserved, Decimal("2"))

    def test_deadlock_with_pgcode_attribute_retries_once_and_succeeds(self):
        """LT-2-AC2: `OperationalError` mang thuộc tính `pgcode = '40P01'` lần đầu -> lần hai thành công."""
        real_reserve = batch_services.reserve
        calls = {"n": 0}

        def flaky_reserve(*, batch, qty):
            calls["n"] += 1
            if calls["n"] == 1:
                raise _make_pgcode_deadlock_error()
            return real_reserve(batch=batch, qty=qty)

        with mock.patch.object(batch_services, "reserve", side_effect=flaky_reserve):
            resp = self.post([("CA-BOP", "1.5")])

        self.assertEqual(resp.status_code, 201, resp.content)
        self.assertEqual(calls["n"], 2)
        self.assertEqual(SalesOrder.objects.count(), 1)
        self.batch.refresh_from_db()
        self.assertEqual(self.batch.qty_reserved, Decimal("1.5"))

    def test_deadlock_40p01_twice_returns_business_error_with_code_not_500(self):
        """LT-2-AC2: deadlock 2 lần liền -> dừng sau 1 lần thử lại, trả lỗi nghiệp vụ có mã (HTTP 400), không 500, DB sạch."""
        calls = {"n": 0}

        def always_deadlock(*, batch, qty):
            calls["n"] += 1
            raise _make_psycopg_deadlock_error()

        before = self.snapshot()
        with mock.patch.object(batch_services, "reserve", side_effect=always_deadlock):
            resp = self.post([("CA-BOP", "2")])

        self.assertEqual(calls["n"], 2)  # lần đầu + đúng 1 lần thử lại
        self.assertEqual(resp.status_code, 400, resp.content)
        body = resp.json()
        self.assertEqual(body["code"], "ORDER_BUSY")
        self.assertTrue(isinstance(body.get("detail"), str) and body["detail"])
        self.assertEqual(self.snapshot(), before)
        raw = resp.content.decode()
        for forbidden in (FAKE_PHONE, FAKE_NAME, "Đường Thử", "40P01", "deadlock", self.batch.batch_id):
            self.assertNotIn(forbidden, raw)

    def test_non_deadlock_operational_error_is_not_retried(self):
        """LT-2-AC2 (ngoài đường thuận): `OperationalError` khác `40P01` không được thử lại hay đổi thành lỗi nghiệp vụ."""
        calls = {"n": 0}

        def connection_lost(*, batch, qty):
            calls["n"] += 1
            pg_exc = psycopg.errors.ConnectionFailure("connection lost")
            dj_exc = OperationalError("connection lost")
            dj_exc.__cause__ = pg_exc
            raise dj_exc

        with mock.patch.object(batch_services, "reserve", side_effect=connection_lost):
            with self.assertRaises(OperationalError):
                services.create_order(
                    customer_phone=FAKE_PHONE,
                    customer_name=FAKE_NAME,
                    delivery_address=FAKE_ADDRESS,
                    phone=FAKE_PHONE,
                    lines=[{"item_code": "CA-BOP", "qty": Decimal("1")}],
                )
        self.assertEqual(calls["n"], 1)


class ServerErrorLoggingTests(ShopCreateBase):
    """LT-2-AC3 (B3): `LOGGING` ghi traceback lỗi 500 ra stderr không lộ dữ liệu khách, và không ồn khi chạy test."""

    def test_logging_configuration_targets_stderr_for_django_request_and_root(self):
        """LT-2-AC3: `settings.LOGGING` khai báo handler console (stderr), `django.request` ERROR, root WARNING."""
        cfg = getattr(settings, "LOGGING", None)
        self.assertIsInstance(cfg, dict)
        self.assertEqual(cfg.get("root", {}).get("level"), "WARNING")
        self.assertIn("console", cfg.get("root", {}).get("handlers", []))
        req_cfg = cfg.get("loggers", {}).get("django.request", {})
        self.assertIn("request_console", req_cfg.get("handlers", []))
        self.assertEqual(cfg.get("handlers", {}).get("request_console", {}).get("level"), "ERROR")

        req_logger = logging.getLogger("django.request")
        req_handlers = [h for h in req_logger.handlers if getattr(h, "name", "") == "request_console"]
        self.assertEqual(len(req_handlers), 1)
        self.assertIsInstance(req_handlers[0], logging.StreamHandler)
        self.assertIs(req_handlers[0].stream, sys.stderr)
        self.assertEqual(req_handlers[0].level, logging.ERROR)

    @override_settings(DEBUG=False, TESTING=False)
    def test_uncaught_500_logs_traceback_without_pii_headers_body_or_locals(self):
        """LT-2-AC3 (bất biến 9): khi `TESTING=False, DEBUG=False`, lỗi 500 có traceback trên console nhưng không lộ PII."""
        req_logger = logging.getLogger("django.request")
        req_handler = next(h for h in req_logger.handlers if getattr(h, "name", "") == "request_console")
        root_handler = next(h for h in logging.getLogger().handlers if getattr(h, "name", "") == "console")
        req_buf = io.StringIO()
        root_buf = io.StringIO()

        def exploding_view(_request):
            local_customer_phone = "0900888777"  # noqa: F841 - kiểm biến cục bộ không bị in vào log
            local_secret_header = "Bearer-Super-Secret-999"  # noqa: F841
            raise RuntimeError("unexpected storage crash")

        wrapped = convert_exception_to_response(exploding_view)
        payload = {
            "customer": {"name": FAKE_NAME, "phone": FAKE_PHONE},
            "delivery_address": FAKE_ADDRESS,
        }
        request = RequestFactory().post(
            "/api/shop/orders/",
            data=json.dumps(payload),
            content_type="application/json",
            HTTP_AUTHORIZATION="Token secret-auth-token-123",
            HTTP_X_SECRET_KEY="sepay-header-secret-456",
        )

        old_req_stream = req_handler.setStream(req_buf)
        old_root_stream = root_handler.setStream(root_buf)
        try:
            response = wrapped(request)
        finally:
            if old_req_stream is not None:
                req_handler.setStream(old_req_stream)
            if old_root_stream is not None:
                root_handler.setStream(old_root_stream)

        self.assertEqual(response.status_code, 500)
        output = req_buf.getvalue()
        self.assertEqual(root_buf.getvalue(), "", "không được ghi trùng lần 2 ở handler root")
        self.assertIn("ERROR", output)
        self.assertIn("django.request", output)
        self.assertIn("/api/shop/orders/", output)
        self.assertIn("Traceback (most recent call last):", output)
        self.assertIn("RuntimeError: unexpected storage crash", output)
        for forbidden in (
            FAKE_PHONE,
            FAKE_NAME,
            FAKE_ADDRESS,
            "0900888777",
            "Bearer-Super-Secret-999",
            "secret-auth-token-123",
            "sepay-header-secret-456",
        ):
            self.assertNotIn(forbidden, output)

    @override_settings(DEBUG=False, TESTING=True)
    def test_console_handler_stays_quiet_during_test_runs(self):
        """LT-2-AC3: khi `TESTING=True`, các handler console không đẩy cảnh báo/traceback ra stderr làm ồn test suite."""
        req_handler = next(h for h in logging.getLogger("django.request").handlers if getattr(h, "name", "") == "request_console")
        root_handler = next(h for h in logging.getLogger().handlers if getattr(h, "name", "") == "console")
        buf = io.StringIO()

        def exploding_view(_request):
            raise RuntimeError("expected test boom")

        wrapped = convert_exception_to_response(exploding_view)
        request = RequestFactory().get("/api/shop/catalog/")

        old_req_stream = req_handler.setStream(buf)
        old_root_stream = root_handler.setStream(buf)
        try:
            response = wrapped(request)
            logging.getLogger("apps.sales.orders").warning("expected warning in test")
        finally:
            if old_req_stream is not None:
                req_handler.setStream(old_req_stream)
            if old_root_stream is not None:
                root_handler.setStream(old_root_stream)

        self.assertEqual(response.status_code, 500)
        self.assertEqual(buf.getvalue(), "")

    def test_both_console_handlers_attach_pii_redaction_filter(self):
        """LT-2-AC3 rà soát: cả 2 handler `console` và `request_console` đều gắn bộ lọc che PII."""
        cfg = settings.LOGGING
        self.assertIn("redact_pii", cfg["handlers"]["console"]["filters"])
        self.assertIn("redact_pii", cfg["handlers"]["request_console"]["filters"])

    @override_settings(DEBUG=False, TESTING=False)
    def test_request_console_redacts_detail_line_phone_and_email_while_keeping_exception_and_traceback(self):
        """LT-2-AC3 rà soát (bất biến 9): lỗi 500 có `DETAIL:`, SĐT VN và email trong exception được che sạch trên request_console."""
        req_handler = next(
            h for h in logging.getLogger("django.request").handlers if getattr(h, "name", "") == "request_console"
        )
        buf = io.StringIO()

        def db_error_view(_request):
            raise IntegrityError(
                'duplicate key value violates unique constraint "sales_customer_phone_key" '
                "for 0987654321 / +84912345678 and khach.gia@example.com\n"
                "DETAIL:  Key (phone, email, address)=(0901234567, buyer@test.vn, 99 Đường Thử) already exists."
            )

        wrapped = convert_exception_to_response(db_error_view)
        request = RequestFactory().post("/api/shop/orders/", data="{}", content_type="application/json")

        old_stream = req_handler.setStream(buf)
        try:
            response = wrapped(request)
        finally:
            if old_stream is not None:
                req_handler.setStream(old_stream)

        self.assertEqual(response.status_code, 500)
        output = buf.getvalue()
        for leaked in (
            "0987654321",
            "+84912345678",
            "912345678",
            "0901234567",
            "khach.gia@example.com",
            "buyer@test.vn",
            "99 Đường Thử",
            "Key (phone",
        ):
            self.assertNotIn(leaked, output)
        self.assertIn("DETAIL: <đã che>", output)
        self.assertIn("<sđt>", output)
        self.assertIn("<email>", output)
        self.assertIn("IntegrityError:", output)
        self.assertIn("Traceback (most recent call last):", output)
        self.assertIn("test_order_deadlock_and_logging.py", output)
        self.assertIn(", line ", output)

    @override_settings(DEBUG=False, TESTING=False)
    def test_root_console_redacts_detail_line_phone_and_email_in_message_and_traceback(self):
        """LT-2-AC3 rà soát (bất biến 9): handler `console` ở root cũng che `DETAIL:`, SĐT VN và email trong message + traceback."""
        root_handler = next(h for h in logging.getLogger().handlers if getattr(h, "name", "") == "console")
        buf = io.StringIO()
        app_logger = logging.getLogger("apps.sales.orders.redaction_probe")

        old_stream = root_handler.setStream(buf)
        try:
            try:
                raise IntegrityError(
                    "unique constraint failed for user_mail@caveve.example and 02812345678\n"
                    "DETAIL: Key (phone)=(+84909112233) already exists."
                )
            except IntegrityError:
                app_logger.error(
                    "Lỗi xử lý đơn của SĐT 0905556677 và email notify+1@shop.example",
                    exc_info=True,
                )
        finally:
            if old_stream is not None:
                root_handler.setStream(old_stream)

        output = buf.getvalue()
        for leaked in (
            "0905556677",
            "02812345678",
            "+84909112233",
            "909112233",
            "user_mail@caveve.example",
            "notify+1@shop.example",
            "Key (phone)",
        ):
            self.assertNotIn(leaked, output)
        self.assertIn("DETAIL: <đã che>", output)
        self.assertIn("<sđt>", output)
        self.assertIn("<email>", output)
        self.assertIn("IntegrityError:", output)
        self.assertIn("Traceback (most recent call last):", output)
        self.assertIn("test_order_deadlock_and_logging.py", output)
        self.assertIn(", line ", output)
