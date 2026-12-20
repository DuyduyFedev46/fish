"""
Trần tổng giảm của đơn hàng (CR-9, BR-DM-40, L6; 02b §3.3, §3.4).

Khuyến mãi mặt hàng (`ItemPromotion`) không bị cắt; phần vượt quá `ORDER_MAX_TOTAL_DISCOUNT_PERCENT`% của tổng tiền hàng
theo giá niêm yết sẽ cắt vào mã giảm giá (`Voucher`) hoặc ưu đãi tự động (`PricingRule`).
"""
from decimal import ROUND_DOWN, Decimal

from django.conf import settings

ZERO = Decimal("0")
ONE = Decimal("1")
HUNDRED = Decimal("100")


def cap_order_discount(*, list_total, sale_subtotal, discount) -> tuple[Decimal, bool]:
    """
    Trả `(số giảm sau trần, đã cắt?)` (02b §3.3).
    Trần dành cho mã/PricingRule = `floor(list_total × ORDER_MAX_TOTAL_DISCOUNT_PERCENT / 100) − (list_total − sale_subtotal)`,
    tối thiểu 0.
    """
    discount_val = Decimal(discount)
    if discount_val <= ZERO:
        return ZERO, False

    list_val = Decimal(list_total)
    sale_val = Decimal(sale_subtotal)
    max_percent = Decimal(str(settings.ORDER_MAX_TOTAL_DISCOUNT_PERCENT))
    max_total_discount = max((list_val * max_percent / HUNDRED).quantize(ONE, rounding=ROUND_DOWN), ZERO)
    promotion_discount = max(list_val - sale_val, ZERO)
    remaining_cap = max(max_total_discount - promotion_discount, ZERO)

    if discount_val > remaining_cap:
        return remaining_cap, True
    return discount_val, False


def scale_line_discounts(per_line_discount: dict[int, Decimal], *, capped: Decimal, uncapped: Decimal) -> dict[int, Decimal]:
    """
    Chia lại giảm giá `PricingRule` theo tỉ lệ `capped / uncapped`, làm tròn xuống nguyên đồng, phần dư dồn dòng cuối có giảm,
    bảo đảm không dòng nào vượt mức giảm gốc của nó (02b §3.3 bước 4).
    """
    capped_val = Decimal(capped)
    uncapped_val = Decimal(uncapped)
    if capped_val <= ZERO or uncapped_val <= ZERO:
        return {}
    if capped_val >= uncapped_val:
        return dict(per_line_discount)

    active_indices = [idx for idx in sorted(per_line_discount) if Decimal(per_line_discount[idx]) > ZERO]
    if not active_indices:
        return {}

    scaled: dict[int, Decimal] = {}
    allocated = ZERO
    for idx in active_indices[:-1]:
        share = (Decimal(per_line_discount[idx]) * capped_val / uncapped_val).quantize(ONE, rounding=ROUND_DOWN)
        scaled[idx] = share
        allocated += share
    last_idx = active_indices[-1]
    scaled[last_idx] = capped_val - allocated

    # Chặn trường hợp biên dòng cuối rất nhỏ bị dồn phần dư vượt mức giảm gốc của nó.
    for idx in reversed(active_indices):
        line_cap = Decimal(per_line_discount[idx]).quantize(ONE, rounding=ROUND_DOWN)
        if scaled[idx] > line_cap:
            extra = scaled[idx] - line_cap
            scaled[idx] = line_cap
            for candidate in active_indices:
                room = Decimal(per_line_discount[candidate]).quantize(ONE, rounding=ROUND_DOWN) - scaled[candidate]
                move = min(room, extra)
                if move > ZERO:
                    scaled[candidate] += move
                    extra -= move
    return scaled


def format_cap_note(capped_amount: Decimal) -> str:
    """Câu ghi chú giỏ khi mã bị cắt bởi trần tổng giảm đơn (CR-9-AC2, AC3; 02b §3.4)."""
    rounded = int(Decimal(capped_amount).quantize(ONE, rounding=ROUND_DOWN))
    amount_text = f"{rounded:,}".replace(",", ".") + "đ"
    percent = Decimal(str(settings.ORDER_MAX_TOTAL_DISCOUNT_PERCENT))
    percent_text = str(int(percent)) if percent == percent.to_integral_value() else format(percent.normalize(), "f")
    return f"Mã giảm còn {amount_text} vì tổng giảm của đơn tối đa {percent_text}% giá niêm yết."
