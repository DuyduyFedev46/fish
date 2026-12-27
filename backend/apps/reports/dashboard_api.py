"""
API tổng hợp cho bảng điều hành (dashboard Cá Về).

Trả về dữ liệu THẬT từ DB trong một lần gọi: KPI, đơn gần đây, tồn theo lô,
cảnh báo cận hạn và dòng hoạt động. Chỉ cho người có quyền `reports.view_dashboard` (S6).
Giá vốn (landed_unit_cost) là field nhạy cảm — chỉ đính kèm khi user có quyền
`inventory.view_costprice` (chủ vựa / Tầng 1-2).
C1 (PV-03 hoãn, 02b §1.5): số đơn, đơn gần đây, đơn giữ chỗ sắp hết hạn theo D1 của người gọi (`scope_orders_for`); doanh thu
hôm nay theo D2 (`scope_invoices_for`), phiếu đảo chỉ trừ phần của hoá đơn trong phạm vi. Phạm vi `all` (Chủ, Quản lý, NV kho)
không đổi số liệu nào.
"""
from datetime import timedelta

from django.conf import settings
from django.db.models import DecimalField, F, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.ai.declare import AiMeta
from apps.inventory.batches.services import FEFO_ORDER, SELLABLE_STATUSES, sellable_batches
from apps.inventory.models import Batch, StockLedgerEntry
from apps.sales.models import SalesCreditNote, SalesInvoice, SalesOrder
from apps.sales.orders.reasons import order_reason
from apps.sales.orders.scope import scope_orders_for
from apps.sales.payments.invoice_list import scope_invoices_for
from apps.sales.payments.services import is_order_held_for_payment, received_payment_exists

PENDING = [SalesOrder.Status.BOOKED, SalesOrder.Status.PAID, SalesOrder.Status.PROCESSING]
ACTIVE_BATCH = [Batch.Status.SELLING, Batch.Status.NEAR_EXPIRY, Batch.Status.DRAFT]


def _money(v):
    return float(v or 0)


VIEW_DASHBOARD_PERM = "reports.view_dashboard"


class CanViewDashboard(BasePermission):
    """S6: Tổng quan chỉ cho người có `reports.view_dashboard` (chu/quan_ly/nv_kho).

    Chưa đăng nhập → 401 (DRF tự đổi khi không có user); thiếu quyền → 403 (BR-PQ-12).
    """

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.has_perm(VIEW_DASHBOARD_PERM))


class DashboardSummaryView(APIView):
    ai = AiMeta(keywords=("báo cáo tồn kho",))
    permission_classes = [CanViewDashboard]

    def get(self, request):
        user = request.user
        today = timezone.localdate()
        now = timezone.now()
        near_days = getattr(settings, "BATCH_NEAR_EXPIRY_DAYS", 14)
        near_cutoff = today + timedelta(days=near_days)
        can_cost = user.has_perm("inventory.view_costprice")

        # ---- KPI ----
        orders_in_scope = scope_orders_for(user, SalesOrder.objects.all())  # D1 (C1)
        invoices_in_scope = scope_invoices_for(user, SalesInvoice.objects.all())  # D2 (C1)
        revenue_today = invoices_in_scope.filter(
            status=SalesInvoice.Status.ISSUED, issued_at__date=today
        ).aggregate(s=Coalesce(Sum("amount"), 0, output_field=DecimalField()))["s"]
        # BR-HT-10: trừ chứng từ đảo doanh thu lập hôm nay (đơn đã thanh toán bị huỷ), chỉ của hoá đơn trong phạm vi.
        revenue_today -= SalesCreditNote.objects.filter(
            issued_at__date=today, sales_invoice__in=invoices_in_scope.values("pk"),
        ).aggregate(s=Coalesce(Sum("amount"), 0, output_field=DecimalField()))["s"]

        pending_count = orders_in_scope.filter(status__in=PENDING).count()
        booked_soon = (
            orders_in_scope.filter(
                status=SalesOrder.Status.BOOKED,
                booked_expires_at__isnull=False,
                booked_expires_at__lte=now + timedelta(minutes=10),
            )
            .exclude(received_payment_exists())
            .count()
        )

        active_batches = Batch.objects.filter(status__in=ACTIVE_BATCH)
        # R6 (code review): cận hạn = lô BÁN ĐƯỢC (cùng tiêu chí S1 — còn hạn, không DRAFT)
        # có hạn trong cửa sổ BATCH_NEAR_EXPIRY_DAYS. Lô quá hạn/nháp không cảnh báo cận hạn.
        near_expiry = sellable_batches(on_date=today).filter(expiry_date__lte=near_cutoff)
        near_expiry_count = near_expiry.count()

        # ---- Đơn gần đây ----
        # SR-17 (bất biến 9): KHÔNG trả tên/SĐT khách — dashboard xem bởi nhiều nhóm, mở đơn ở màn Đơn hàng.
        # Lô 17a (TL15-dash): `id` để FE mở dòng; `reason` là NHÃN cố định (cùng shape cột Lý do của `/orders/`),
        # không bao giờ chữ tự do như ghi chú huỷ. Prefetch để không phát sinh truy vấn theo từng đơn.
        # PV-QĐ: lấy từ `orders_in_scope` (phạm vi D1/D2 của nhánh), không đọc SalesOrder.objects trần.
        orders = (
            orders_in_scope.select_related("invoice")
            .prefetch_related("payments", "invoice__credit_notes", "invoice__delivery_notes")
            .annotate(_has_countable_payment=received_payment_exists())
            .order_by("-created_at", "-id")[:8]
        )
        recent_orders = [{
            "id": o.pk,
            "code": o.code,
            "amount": _money(o.total_amount),
            "status": o.status,
            "status_label": o.get_status_display(),
            "expires_at": o.booked_expires_at.isoformat() if o.booked_expires_at else None,
            "reason": order_reason(o),
            "held_for_payment": is_order_held_for_payment(o, now=now),
        } for o in orders]

        # ---- Tồn theo lô: theo thứ tự xuất FEFO (BR-BH-05, cùng khoá với sellable_batches) ----
        batches = (
            active_batches.select_related("item", "warehouse", "supplier")
            .order_by(*FEFO_ORDER)[:20]
        )
        batch_rows = []
        for b in batches:
            near = b.status in SELLABLE_STATUSES and today <= b.expiry_date <= near_cutoff
            row = {
                "id": b.pk,
                "batch_id": b.batch_id,
                "item": b.item.name,
                "warehouse": b.warehouse.name,
                "supplier": b.supplier.name,
                "qty_available": _money(b.qty_available),
                "qty_reserved": _money(b.qty_reserved),
                "received_date": b.received_date.isoformat(),
                "expiry_date": b.expiry_date.isoformat(),
                "status": b.status,
                "status_label": b.get_status_display(),
                "near_expiry": near,
            }
            if can_cost:
                row["unit_cost"] = _money(b.landed_unit_cost)
            batch_rows.append(row)

        # ---- Cảnh báo cận hạn ----
        alerts = [{
            "id": b.pk,
            "batch_id": b.batch_id,
            "item": b.item.name,
            "expiry_date": b.expiry_date.isoformat(),
            "days_left": (b.expiry_date - today).days,
            "qty": _money(b.qty_available),
        } for b in near_expiry.select_related("item").order_by("expiry_date")[:6]]

        # ---- Dòng hoạt động (sổ kho gần đây) ----
        ledger = (
            StockLedgerEntry.objects.select_related("batch")
            .order_by("-created_at", "-id")[:8]
        )
        activity = [{
            "type": e.movement_type,
            "type_label": e.get_movement_type_display(),
            "batch_id": e.batch.batch_id,
            "qty_change": _money(e.qty_change),
            "reference": e.reference,
            "at": e.created_at.isoformat(),
        } for e in ledger]

        kpis = {
            "revenue_today": _money(revenue_today),
            "pending_orders": pending_count,
            "booked_soon": booked_soon,
            "near_expiry": near_expiry_count,
        }
        if can_cost:
            # Giá trị tồn = Σ qty × landed_unit_cost → giá vốn: thiếu quyền thì KHÔNG có key.
            kpis["inventory_value"] = _money(active_batches.aggregate(
                v=Coalesce(Sum(F("qty_available") * F("landed_unit_cost")), 0,
                           output_field=DecimalField())
            )["v"])

        return Response({
            "as_of": now.isoformat(),
            "near_expiry_days": near_days,  # R6: FE hiện "cận hạn N ngày" theo cấu hình
            "user": {"username": user.username, "can_cost": can_cost},
            "kpis": kpis,
            "recent_orders": recent_orders,
            "batches": batch_rows,
            "alerts": alerts,
            "activity": activity,
        })
