"""
Các hàm dựng thân trả về theo danh sách trường cho phép (`osin.portal/v1`, S4, S10, 02b §3–§6).
Không dùng serializer model, không đọc cột dữ liệu cá nhân của khách hay cột giá vốn.
"""
from datetime import timedelta
import json
from typing import Any
from urllib.error import HTTPError, URLError
import urllib.request

from django.conf import settings
from django.core.cache import cache
from django.db import DatabaseError, connection
from django.db.models import Exists, OuterRef, Q

from apps.accounts import roles
from apps.common.formatting import iso_utc
from apps.delivery.confirmation.job_health import stale_confirmation_task_counts
from apps.delivery.models import ConfirmationTask, DeliveryNote
from apps.sales.models import PaymentTransaction, Refund, SalesOrder
from apps.sales.orders.job_health import stale_booked_order_count
from apps.sales.payments.services import is_order_held_for_payment, received_payment_exists
from apps.sales.shop_ordering import services as shop_ordering_services
from apps.sales.utils import money_str

from .heartbeat import last_job_run

PORTAL_SCHEMA = "osin.portal/v1"
ADAPTER_CACHE_KEY = "osin_portal:payment_adapter_ok"
ADAPTER_CACHE_SECONDS = 60
ADAPTER_TIMEOUT_SECONDS = 0.5

_MISMATCH_KIND_BY_STATUS = {
    PaymentTransaction.MatchStatus.UNDERPAID: "short",
    PaymentTransaction.MatchStatus.OVERPAID: "over",
    PaymentTransaction.MatchStatus.ORPHAN: "after_cancel",
    PaymentTransaction.MatchStatus.UNMATCHED: "unmatched",
}


def make_envelope(*, view_name: str, now, complete: bool, items: list[dict[str, Any]], **extra: Any) -> dict[str, Any]:
    """Dựng khung chuẩn `osin.portal/v1` cho mọi view."""
    payload: dict[str, Any] = {
        "schema": PORTAL_SCHEMA,
        "view": view_name,
        "env": settings.OSIN_PORTAL_ENV,
        "generated_at": iso_utc(now),
        "complete": complete,
        "items": items,
    }
    payload.update(extra)
    return payload


def _check_payment_adapter() -> bool | None:
    """Gọi `/healthz` của adapter với timeout 0,5 s và cache 60 s; URL rỗng -> `None` (02b §3.1)."""
    url = str(getattr(settings, "OSIN_PORTAL_ADAPTER_HEALTHZ_URL", "") or "").strip()
    if not url:
        return None
    if not url.startswith(("http://", "https://")):
        return False

    try:
        cached = cache.get(ADAPTER_CACHE_KEY)
    except Exception:
        cached = None
    if isinstance(cached, bool):
        return cached

    ok = False
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=ADAPTER_TIMEOUT_SECONDS) as resp:
            status_code = getattr(resp, "status", 200)
            raw = resp.read()
        if status_code == 200:
            parsed = json.loads(raw.decode("utf-8"))
            ok = isinstance(parsed, dict) and parsed.get("status") == "ok"
    except (HTTPError, URLError, TimeoutError, ValueError, OSError):
        ok = False

    try:
        cache.set(ADAPTER_CACHE_KEY, ok, timeout=ADAPTER_CACHE_SECONDS)
    except Exception:
        pass
    return ok


def _portal_env_matches_sepay() -> bool:
    portal_env = settings.OSIN_PORTAL_ENV
    sepay_env = str(getattr(settings, "SEPAY_ENV", "") or "").strip().upper()
    if portal_env == "production":
        return sepay_env == "PRODUCTION"
    if portal_env == "staging":
        return sepay_env == "SANDBOX"
    return False


def build_health(*, now) -> dict[str, Any]:
    """Dựng view `health` (02b §3.1): luôn trả 200 kể cả khi DB hỏng (`db: false, ok: false, complete: false`)."""
    db_ok = False
    counts_ok = False
    stale_booked = 0
    stale_pending = 0
    stale_escalated = 0

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        db_ok = True
    except Exception:
        db_ok = False

    if db_ok:
        try:
            stale_booked = stale_booked_order_count(now, settings.TTL_JOB_HEALTH_GRACE_MINUTES)
            stale_pending, stale_escalated = stale_confirmation_task_counts(now, 10)
            counts_ok = True
        except DatabaseError:
            counts_ok = False

    raw_version = str(getattr(settings, "APP_VERSION", "") or "").strip()
    complete = bool(db_ok and counts_ok)
    ok = bool(
        complete
        and stale_booked == 0
        and stale_pending == 0
        and stale_escalated == 0
        and _portal_env_matches_sepay()
    )
    checks = {
        "db": db_ok,
        "ttl_job_last_run_at": last_job_run("ttl_job"),
        "confirmation_job_last_run_at": last_job_run("confirmation_job"),
        "payment_adapter_ok": _check_payment_adapter(),
        "last_backup_at": None,
    }
    return make_envelope(
        view_name="health",
        now=now,
        complete=complete,
        items=[],
        ok=ok,
        app_version=raw_version or None,
        checks=checks,
    )


def _countable_payment_exists_for_tx_order() -> Exists:
    """Subquery Exists kiểm tra đơn gắn với `PaymentTransaction` có tiền thật đang tính (chống N+1, 02b §3.2)."""
    active_refunds = Refund.objects.filter(
        payment_transaction=OuterRef("pk"),
        status__in=(Refund.Status.PENDING, Refund.Status.REFUNDED),
    )
    return Exists(
        PaymentTransaction.objects.filter(
            sales_order=OuterRef("sales_order_id"),
            match_status__in=(
                PaymentTransaction.MatchStatus.MATCHED,
                PaymentTransaction.MatchStatus.UNDERPAID,
            ),
        )
        .exclude(resolution=PaymentTransaction.Resolution.REFUNDED)
        .exclude(Exists(active_refunds))
    )


def build_payment_mismatches(*, now) -> dict[str, Any]:
    """Dựng view `payment_mismatches` từ các khoản tiền lệch `resolution_status = OPEN` (02b §3.2)."""
    max_items = int(settings.OSIN_PORTAL_MAX_ITEMS)
    qs = (
        PaymentTransaction.objects.filter(resolution_status=PaymentTransaction.ResolutionStatus.OPEN)
        .select_related("sales_order")
        .annotate(_order_has_countable_payment=_countable_payment_exists_for_tx_order())
        .only(
            "id",
            "amount",
            "match_status",
            "duplicate_warning",
            "received_at",
            "sales_order_id",
            "sales_order__id",
            "sales_order__code",
            "sales_order__total_amount",
            "sales_order__status",
            "sales_order__booked_expires_at",
        )
        .order_by("received_at", "id")
    )
    rows = list(qs[: max_items + 1])
    complete = True
    if len(rows) > max_items:
        rows = rows[:max_items]
        complete = False

    items: list[dict[str, Any]] = []
    for tx in rows:
        if tx.match_status == PaymentTransaction.MatchStatus.MATCHED:
            complete = False
            continue
        if tx.duplicate_warning != "":
            kind = "duplicate"
        elif tx.match_status in _MISMATCH_KIND_BY_STATUS:
            kind = _MISMATCH_KIND_BY_STATUS[tx.match_status]
        else:
            complete = False
            continue

        order = tx.sales_order
        if order is not None:
            order._has_countable_payment = bool(getattr(tx, "_order_has_countable_payment", False))
            if order.status == SalesOrder.Status.BOOKED and not is_order_held_for_payment(order, now=now):
                hold_expires_at = iso_utc(order.booked_expires_at)
            else:
                hold_expires_at = None
            order_code = order.code
            expected_amount = money_str(order.total_amount)
            order_state = order.status
        else:
            order_code = None
            expected_amount = None
            order_state = None
            hold_expires_at = None

        items.append(
            {
                "order_code": order_code,
                "kind": kind,
                "expected_amount": expected_amount,
                "received_amount": money_str(tx.amount),
                "received_at": iso_utc(tx.received_at),
                "order_state": order_state,
                "hold_expires_at": hold_expires_at,
            }
        )

    return make_envelope(view_name="payment_mismatches", now=now, complete=complete, items=items)


def build_holding_orders(*, now) -> dict[str, Any]:
    """Dựng view `holding_orders` gồm đơn `BOOKED` và đơn `AUTO_CANCELLED` vừa nhả hàng gần đây (02b §3.3)."""
    max_items = int(settings.OSIN_PORTAL_MAX_ITEMS)
    recent_minutes = int(settings.OSIN_PORTAL_RECENT_RELEASE_MINUTES)
    release_cutoff = now - timedelta(minutes=recent_minutes)

    qs = (
        SalesOrder.objects.filter(
            Q(status=SalesOrder.Status.BOOKED)
            | Q(status=SalesOrder.Status.AUTO_CANCELLED, booked_expires_at__gte=release_cutoff)
        )
        .annotate(_has_countable_payment=received_payment_exists())
        .only(
            "id",
            "code",
            "status",
            "created_at",
            "booked_expires_at",
            "payment_started_at",
            "total_amount",
        )
        .order_by("created_at", "id")
    )
    rows = list(qs[: max_items + 1])
    complete = True
    if len(rows) > max_items:
        rows = rows[:max_items]
        complete = False

    items: list[dict[str, Any]] = []
    for order in rows:
        stock_released = order.status == SalesOrder.Status.AUTO_CANCELLED
        hold_expires_at = None if is_order_held_for_payment(order, now=now) else iso_utc(order.booked_expires_at)
        items.append(
            {
                "order_code": order.code,
                "created_at": iso_utc(order.created_at),
                "hold_expires_at": hold_expires_at,
                "payment_started_at": iso_utc(order.payment_started_at),
                "amount": money_str(order.total_amount),
                "stock_released": stock_released,
            }
        )

    return make_envelope(view_name="holding_orders", now=now, complete=complete, items=items)


def build_call_tasks(*, now) -> dict[str, Any]:
    """Dựng view `call_tasks` từ 4 truy vấn có chỉ mục, gộp và sắp theo `due_at` tăng dần (`null` cuối) (02b §3.4)."""
    max_items = int(settings.OSIN_PORTAL_MAX_ITEMS)
    queue_alert_mins = int(settings.CONFIRMATION_QUEUE_ALERT_MINUTES)
    decision_mins = int(settings.CONFIRMATION_MANAGER_DECISION_MINUTES)
    refund_deadline_days = int(settings.REFUND_DEADLINE_DAYS)

    merged: list[dict[str, Any]] = []

    # 1. Việc chờ gọi (PENDING / CALLBACK) trên phiếu giao đang CONFIRMING
    confirm_tasks = (
        ConfirmationTask.objects.filter(
            state__in=(ConfirmationTask.State.PENDING, ConfirmationTask.State.CALLBACK),
            note__status=DeliveryNote.Status.CONFIRMING,
        )
        .select_related("note__sales_invoice__sales_order")
        .only(
            "id",
            "state",
            "callback_at",
            "note__id",
            "note__status",
            "note__sales_invoice__id",
            "note__sales_invoice__issued_at",
            "note__sales_invoice__sales_order__id",
            "note__sales_invoice__sales_order__code",
        )
    )
    for task in confirm_tasks:
        issued_at = task.note.sales_invoice.issued_at
        if task.state == ConfirmationTask.State.CALLBACK:
            due_dt = task.callback_at
        else:
            due_dt = issued_at + timedelta(minutes=queue_alert_mins) if issued_at is not None else None
        merged.append(
            {
                "order_code": task.note.sales_invoice.sales_order.code,
                "kind": "confirm",
                "since": iso_utc(issued_at),
                "due_at": iso_utc(due_dt),
                "assigned_role": roles.CUSTOMER_SERVICE,
            }
        )

    # 2. Việc chờ Quản lý quyết định (ESCALATED) và việc gọi báo hoàn tiền (REFUND_CALL)
    escalated_and_refund_calls = (
        ConfirmationTask.objects.filter(
            state__in=(ConfirmationTask.State.ESCALATED, ConfirmationTask.State.REFUND_CALL),
        )
        .select_related("note__sales_invoice__sales_order")
        .only(
            "id",
            "state",
            "escalated_at",
            "updated_at",
            "note__id",
            "note__sales_invoice__id",
            "note__sales_invoice__sales_order__id",
            "note__sales_invoice__sales_order__code",
        )
    )
    for task in escalated_and_refund_calls:
        order_code = task.note.sales_invoice.sales_order.code
        if task.state == ConfirmationTask.State.ESCALATED:
            due_dt = task.escalated_at + timedelta(minutes=decision_mins) if task.escalated_at is not None else None
            merged.append(
                {
                    "order_code": order_code,
                    "kind": "decision",
                    "since": iso_utc(task.escalated_at),
                    "due_at": iso_utc(due_dt),
                    "assigned_role": roles.MANAGER,
                }
            )
        else:
            merged.append(
                {
                    "order_code": order_code,
                    "kind": "refund",
                    "since": iso_utc(task.updated_at),
                    "due_at": None,
                    "assigned_role": roles.CUSTOMER_SERVICE,
                }
            )

    # 3. Phiếu giao thất bại chờ xử lý (DeliveryNote.status = FAILED)
    failed_notes = (
        DeliveryNote.objects.filter(status=DeliveryNote.Status.FAILED)
        .select_related("sales_invoice__sales_order")
        .only(
            "id",
            "status",
            "failed_at",
            "sales_invoice__id",
            "sales_invoice__sales_order__id",
            "sales_invoice__sales_order__code",
        )
    )
    for note in failed_notes:
        merged.append(
            {
                "order_code": note.sales_invoice.sales_order.code,
                "kind": "delivery_failed",
                "since": iso_utc(note.failed_at),
                "due_at": None,
                "assigned_role": roles.MANAGER,
            }
        )

    # 4. Phiếu hoàn tiền chờ chuyển (Refund.status = PENDING)
    pending_refunds = (
        Refund.objects.filter(status=Refund.Status.PENDING)
        .select_related("sales_invoice__sales_order", "payment_transaction__sales_order")
        .only(
            "id",
            "status",
            "created_at",
            "sales_invoice_id",
            "sales_invoice__id",
            "sales_invoice__sales_order__id",
            "sales_invoice__sales_order__code",
            "payment_transaction_id",
            "payment_transaction__id",
            "payment_transaction__sales_order_id",
            "payment_transaction__sales_order__id",
            "payment_transaction__sales_order__code",
        )
    )
    for refund in pending_refunds:
        if refund.sales_invoice_id is not None and refund.sales_invoice is not None:
            refund_order_code = refund.sales_invoice.sales_order.code
        elif (
            refund.payment_transaction_id is not None
            and refund.payment_transaction is not None
            and refund.payment_transaction.sales_order_id is not None
            and refund.payment_transaction.sales_order is not None
        ):
            refund_order_code = refund.payment_transaction.sales_order.code
        else:
            refund_order_code = None

        due_dt = refund.created_at + timedelta(days=refund_deadline_days) if refund.created_at is not None else None
        merged.append(
            {
                "order_code": refund_order_code,
                "kind": "refund",
                "since": iso_utc(refund.created_at),
                "due_at": iso_utc(due_dt),
                "assigned_role": roles.OWNER,
            }
        )

    merged.sort(
        key=lambda item: (
            item["due_at"] is None,
            item["due_at"] or "",
            item["since"] or "",
            item["order_code"] or "",
            item["kind"],
            item["assigned_role"],
        )
    )

    complete = True
    if len(merged) > max_items:
        merged = merged[:max_items]
        complete = False

    return make_envelope(view_name="call_tasks", now=now, complete=complete, items=merged)


def _staff_role_alias(user) -> str | None:
    """Trả mã vai cao nhất (`owner` -> `manager` -> `staff`), không trả tên hay mã tài khoản (02b §3.5)."""
    if user is None:
        return None
    group_names = set(user.groups.values_list("name", flat=True))
    if roles.OWNER in group_names:
        return roles.OWNER
    if roles.MANAGER in group_names:
        return roles.MANAGER
    return "staff"


def build_ordering_pause(*, now) -> dict[str, Any]:
    """Dựng view `ordering_pause` từ trạng thái nhận đơn Shop hiện tại (02b §3.5)."""
    status_row = shop_ordering_services.current_status()
    if status_row is not None and status_row.is_paused:
        paused = True
        since = iso_utc(status_row.paused_at)
        reason = status_row.reason_code or None
        by_staff_alias = _staff_role_alias(status_row.paused_by)
    else:
        paused = False
        since = None
        reason = None
        by_staff_alias = None

    return make_envelope(
        view_name="ordering_pause",
        now=now,
        complete=True,
        items=[],
        paused=paused,
        since=since,
        reason=reason,
        by_staff_alias=by_staff_alias,
    )


def build_release(*, now) -> dict[str, Any]:
    """Dựng view `release` từ biến môi trường `APP_VERSION` và `SHOP_EXPECTED_VERSION` (S10, 02b §3.6)."""
    raw_backend = str(getattr(settings, "APP_VERSION", "") or "").strip()
    raw_frontend = str(getattr(settings, "SHOP_EXPECTED_VERSION", "") or "").strip()
    backend_version = raw_backend or None
    frontend_expected = (raw_frontend or raw_backend) or None

    return make_envelope(
        view_name="release",
        now=now,
        complete=bool(backend_version),
        items=[],
        backend_version=backend_version,
        frontend_version_expected=frontend_expected,
        deploying=None,
        started_at=None,
    )
