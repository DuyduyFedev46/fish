"""
Cảnh báo bán dưới giá vốn khi đặt kỳ khuyến mãi (CR-6, BR-DM-42, bất biến 1; 02b §1, §3.6, §8 R1).

Đây là module DUY NHẤT của tính năng khuyến mãi đọc `Batch.landed_unit_cost` (qua `sellable_batches`).
Chỉ trả `bool` cho serializer ERP khi người gọi có `inventory.view_costprice`; không bao giờ trả con số giá vốn,
không ghi vào `AuditLog`, không ghi log, không ra API Shop.
"""
from decimal import Decimal

from apps.catalog.models import Item
from apps.inventory.batches.services import sellable_batches

ZERO = Decimal("0")


def _simple_average_cost(item, *, on_date=None) -> Decimal | None:
    """Giá vốn bình quân gia quyền theo `qty_available` của các lô bán được (còn hạn) cho mặt hàng SIMPLE."""
    total_qty = ZERO
    total_cost = ZERO
    for batch in sellable_batches(item=item, on_date=on_date):
        if batch.qty_available <= ZERO:
            continue
        total_qty += batch.qty_available
        total_cost += batch.qty_available * batch.landed_unit_cost
    if total_qty <= ZERO:
        return None
    return total_cost / total_qty


def average_sellable_cost(item, *, on_date=None) -> Decimal | None:
    """
    SIMPLE: bình quân gia quyền `landed_unit_cost` theo `qty_available` của `sellable_batches`.
    BUNDLE: Σ `qty_per_bundle × bình quân thành phần`; thiếu công thức hoặc có thành phần chưa có lô bán được -> `None`.
    """
    if item.item_type != Item.ItemType.BUNDLE:
        return _simple_average_cost(item, on_date=on_date)
    lines = list(item.bundle_lines.select_related("component"))
    if not lines:
        return None
    total = ZERO
    for line in lines:
        if line.qty_per_bundle <= ZERO:
            continue
        component_cost = _simple_average_cost(line.component, on_date=on_date)
        if component_cost is None:
            return None
        total += line.qty_per_bundle * component_cost
    return total if total > ZERO else None


def is_below_cost(*, item, sale_price, on_date=None) -> bool:
    """`True` khi mặt hàng có lô bán được và `sale_price` thấp hơn giá vốn bình quân (CR-6-AC1, AC2, AC5)."""
    avg_cost = average_sellable_cost(item, on_date=on_date)
    if avg_cost is None:
        return False
    return Decimal(sale_price) < avg_cost
