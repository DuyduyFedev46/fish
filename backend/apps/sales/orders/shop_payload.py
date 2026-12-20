"""
Khối JSON dùng chung của tạo đơn và tra đơn Shop (02b §3.3, §3.4). Dict dựng tường minh, KHÔNG serializer back-office.

Không bao giờ có: tên, SĐT, địa chỉ khách, `cancel_note`, ghi chú nhân viên, mã lô, ngày nhập, giá vốn (bất biến 1 và 9).
"""
from django.conf import settings

from apps.catalog.items.services import sale_unit
from apps.common.formatting import iso_utc
from apps.sales.models import SalesOrder
from apps.sales.utils import ZERO, money_str, money_vnd

from .lookup_token import make_token


def _line_unit(line):
    snapshot = line.bundle_snapshot if isinstance(line.bundle_snapshot, dict) else {}
    return snapshot.get("display_unit") or sale_unit(line.item)


def lines_payload(order):
    """
    `amount` là thành tiền GỘP (qty × đơn giá, trước giảm) — khớp 02b §3.3.
    `rate` (TD-05) là đơn giá BÁN niêm yết đã đóng băng trên dòng đơn (`SalesOrderLine.rate`), không phải giá vốn.
    """
    rows = []
    for line in order.lines.select_related("item").order_by("pk"):
        rows.append(
            {
                "item_code": line.item.code,
                "name": line.item.name,
                "unit": _line_unit(line),
                "qty": money_str(line.qty),
                "rate": money_str(money_vnd(line.rate)),
                "amount": money_str(money_vnd(line.amount + line.discount_amount)),
            }
        )
    return rows


def _discount_source(order, lines):
    """
    Nguồn giảm SUY RA, không thêm cột dòng (02b §4): dòng có `pricing_rule` -> "promo"; đơn có lượt mã -> "voucher" kèm mã
    (BR-DM-18 bảo đảm một nguồn/đơn). Lượt đã nhả (đơn hết giờ) vẫn là mã vì giá đã đóng băng. Trả (source, code).
    """
    if any(line.pricing_rule_id is not None for line in lines):
        return "promo", None
    redemption = getattr(order, "voucher_redemption", None)
    if redemption is not None:
        return "voucher", redemption.code
    return "promo", None


def money_block(order):
    """`subtotal`, `discount`, `total_amount` nguyên đồng. `discount.amount` = subtotal − total nên cộng trừ luôn khớp."""
    lines = list(order.lines.all())
    subtotal = money_vnd(sum((l.amount + l.discount_amount for l in lines), ZERO))
    total = money_vnd(order.total_amount)
    discount = max(subtotal - total, ZERO)
    source, code = _discount_source(order, lines) if discount > ZERO else (None, None)
    return {
        "subtotal": money_str(subtotal),
        "discount": {"source": source, "code": code, "amount": money_str(discount)},
        "total_amount": money_str(total),
    }


def booked_expires_payload(order):
    """Chỉ khi còn `BOOKED` (không rò TTL của đơn đã chốt)."""
    if order.status == SalesOrder.Status.BOOKED:
        return iso_utc(order.booked_expires_at)
    return None


def create_payload(order, *, now):
    return {
        "order_code": order.code,
        "status": order.status,
        **money_block(order),
        "booked_expires_at": booked_expires_payload(order),
        "server_now": iso_utc(now),
        "hold_minutes": settings.SALES_ORDER_TTL_MINUTES,
        "lines": lines_payload(order),
        "lookup_token": make_token(order.code),
    }
