"""
Đơn hàng (P-05 giữ chỗ, TTL; P-07 huỷ đơn đã thanh toán) — TÀI CHÍNH + KHO.

Chữ ký hàm bám BUILD-PLAN.md "Contract A". Biến động kho đi qua
inventory.batches/stock services (không viết lại chọn lô FEFO/giữ chỗ/sổ). Lỗi nghiệp vụ ->
BusinessError. actor=None nghĩa là Hệ thống.

- create_order          : 7.1 gộp Customer theo phone (customers.services); BR-DM-02 giá
                          ItemPrice hiệu lực; BR-DM-08 áp DUY NHẤT 1 PricingRule lợi nhất;
                          BR-BH-05/06 FEFO + phân bổ lô; BR-BH-07 BUNDLE giữ chỗ đồng thời
                          mọi thành phần; BR-BH-08/DM-07 đóng băng giá & công thức.
                          Mã giảm giá (SHOP-3b-04, BR-DM-17…21): tối đa 1 mã/đơn, KHÔNG cộng dồn với PricingRule (lấy
                          lợi hơn; hoà thì giữ ưu đãi tự động -> VOUCHER_INVALID BETTER_PROMO), giữ 1 lượt khi tạo đơn.
                          OS-1 (BR-BH-37): kiểm cờ tạm ngưng nhận đơn ở đầu hàm và cuối transaction.
- cancel_unpaid_expired : job TTL BR-BH-03/04 — idempotent, actor=None; nhả lượt mã của đơn hết giờ (BR-DM-20);
                          OS-2 (BR-BH-03 sửa): giữ lại đơn đã có tiền về (kiểm dưới khoá đơn).
- cancel_underpaid_order: OS-2-AC5 — huỷ đơn giữ chỗ đã chuyển thiếu, nhả giữ chỗ + lượt mã, lập phiếu hoàn tiền PENDING.
- cancel_paid_order     : hoàn kho lô gốc (CANCEL_RESTORE), audit (BR-HT-05).
"""
import datetime
import logging
from dataclasses import dataclass
from decimal import Decimal

from django.conf import settings
from django.db import IntegrityError, OperationalError, transaction
from django.utils import timezone

from apps.catalog.items import services as catalog_stock
from apps.catalog.models import Item, PricingRule, Voucher
from apps.catalog.pricing.selling import selling_prices
from apps.catalog.vouchers import services as voucher_services
from apps.common.audit import note_marker, record_audit
from apps.common.exceptions import BusinessError
from apps.common.pii import has_long_digit_run
from apps.delivery.models import DeliveryNote
from apps.inventory.batches import services as batches
from apps.inventory.models import Batch, StockLedgerEntry
from apps.inventory.stock import services as stock
from apps.sales.credit_notes import services as credit_note_services
from apps.sales.customers import services as customers
from apps.sales.models import SalesOrder, SalesOrderLine, SalesOrderLineBatch
from apps.sales.orders import voucher_redemptions
from apps.sales.shop_ordering import services as shop_ordering_services
from apps.sales.orders.consent import resolve_privacy_consent
from apps.sales.orders.discount_cap import cap_order_discount, scale_line_discounts
from apps.sales.orders.shop_errors import (
    LEVEL_OUT,
    LEVEL_SHORT,
    REASON_PRICE_UPDATED,
    REASON_PROMOTION_ENDED,
    InvalidQtyError,
    OrderLineTooLargeError,
    OrderTooLargeError,
    OutOfStockError,
    PriceChangedError,
    TooManyOpenOrdersError,
    VoucherInvalidError,
    validation_error,
)
from apps.sales.utils import ZERO
from apps.sales.utils import gen_code as _gen_code
from apps.sales.utils import money as _q
from apps.sales.utils import money_str
from apps.sales.utils import money_vnd as _q_vnd
from apps.sales.utils import now as _now


# --- giá & ưu đãi -----------------------------------------------------------

def _resolve_selling_prices(resolved, now):
    """Tính giá bán hôm nay (một nguồn `selling_prices`) cho các mặt hàng trong giỏ tại cùng mốc `now` (02b §2.2)."""
    return selling_prices([item for _raw, item, _qty in resolved if item is not None], now=now)


def _is_sellable_item(item, prices_by_id) -> bool:
    return item is not None and item.is_active and prices_by_id.get(item.pk) is not None


def _rule_discount(rule, base):
    """Số tiền giảm của một rule trên `base` (đã làm tròn, không vượt base)."""
    if rule.discount_type == PricingRule.DiscountType.PERCENT:
        d = _q(base * rule.discount_value / Decimal("100"))
    else:  # AMOUNT
        d = _q(rule.discount_value)
    return min(d, _q(base))


def _rule_active(rule, on_date):
    if not rule.is_active:
        return False
    if rule.valid_from and on_date < rule.valid_from:
        return False
    if rule.valid_upto and on_date > rule.valid_upto:
        return False
    return True


def _best_pricing_rule(lines_data, on_date):
    """
    BR-DM-08: nhiều PricingRule cùng khớp -> áp DUY NHẤT rule có lợi nhất cho khách,
    KHÔNG cộng dồn. Trả (rule, {line_index: discount_amount}) hoặc None.

    lines_data: list[dict] mỗi phần tử {"item": Item, "qty": Decimal, "gross": Decimal}.
    - Rule ITEM: khớp dòng có item trùng và qty >= min_qty; giảm trên gross của dòng đó.
    - Rule ORDER: khớp khi tổng gross >= min_amount; giảm trên tổng, phân bổ theo tỉ lệ gross.
    """
    gross_total = sum((ld["gross"] for ld in lines_data), ZERO)
    if gross_total <= ZERO:
        return None

    candidates = []  # (total_discount, rule.pk, rule, {idx: discount})
    for rule in PricingRule.objects.all():
        if not _rule_active(rule, on_date):
            continue

        if rule.apply_on == PricingRule.ApplyOn.ITEM:
            per_line = {}
            for idx, ld in enumerate(lines_data):
                if ld["item"].pk != rule.item_id:
                    continue
                if rule.min_qty is not None and ld["qty"] < rule.min_qty:
                    continue
                d = _rule_discount(rule, ld["gross"])
                if d > ZERO:
                    per_line[idx] = d
            total = sum(per_line.values(), ZERO)
            if total > ZERO:
                candidates.append((total, rule.pk, rule, per_line))

        else:  # ORDER
            if rule.min_amount is None or gross_total < rule.min_amount:
                continue
            total = _rule_discount(rule, gross_total)
            if total <= ZERO:
                continue
            per_line = _distribute(total, lines_data, gross_total)
            candidates.append((total, rule.pk, rule, per_line))

    if not candidates:
        return None
    # Lợi nhất cho khách = giảm nhiều nhất; hoà thì rule pk nhỏ hơn (ổn định).
    best = max(candidates, key=lambda c: (c[0], -c[1]))
    return best[2], best[3]


def _distribute(total, lines_data, gross_total):
    """Phân bổ `total` (giảm giá theo đơn) về từng dòng theo tỉ lệ gross; dư dồn dòng cuối."""
    per_line = {}
    allocated = ZERO
    n = len(lines_data)
    for idx, ld in enumerate(lines_data):
        if idx == n - 1:
            per_line[idx] = _q(total - allocated)
        else:
            share = _q(total * ld["gross"] / gross_total)
            per_line[idx] = share
            allocated += share
    return per_line


def _bundle_components(item, line_qty):
    """
    Nổ BUNDLE thành [(component_item, qty_kg)] theo BundleLine (định mức × số combo).
    Trả thêm snapshot công thức và đơn vị hiển thị để đóng băng trên dòng đơn (BR-BH-08 / BR-DM-07 / BR-DM-43).
    """
    bundle_lines = list(item.bundle_lines.select_related("component"))
    if not bundle_lines:
        raise BusinessError(f"Combo {item.code} chưa có công thức thành phần.")
    components = []
    snapshot = {
        "item_type": "BUNDLE",
        "display_unit": catalog_stock.sale_unit(item),
        "components": [],
    }
    for bl in bundle_lines:
        comp_qty = bl.qty_per_bundle * line_qty
        components.append((bl.component, comp_qty))
        snapshot["components"].append(
            {
                "component_code": bl.component.code,
                "component_name": bl.component.name,
                "qty_per_bundle": str(bl.qty_per_bundle),
            }
        )
    return components, snapshot


# --- SHOP-2-02: kiểm số lượng và tồn trước khi giữ chỗ -----------------------------------

BR_NOT_ENOUGH_STOCK = "BR-BH-02"
DEADLOCK_SQLSTATE = "40P01"
MAX_DEADLOCK_RETRIES = 1
ORDER_BUSY_CODE = "ORDER_BUSY"
ORDER_BUSY_DETAIL = "Hệ thống đang xử lý nhiều đơn cùng lúc. Vui lòng thử lại."

logger = logging.getLogger(__name__)


def _is_deadlock_error(exc: OperationalError) -> bool:
    """Kiểm tra `OperationalError` có phải deadlock Postgres (`40P01`) không (`sqlstate` của psycopg3 hoặc `pgcode`)."""
    for candidate in (exc, getattr(exc, "__cause__", None)):
        if candidate is None:
            continue
        code = getattr(candidate, "sqlstate", None) or getattr(candidate, "pgcode", None)
        if code == DEADLOCK_SQLSTATE:
            return True
    return False


def _out_of_stock_for_items(items) -> OutOfStockError:
    """Dựng `OutOfStockError` theo thứ tự giỏ (không trùng, không lộ mã lô hay số kg — BR-BH-24)."""
    seen = set()
    rows = []
    for it in items:
        if it.pk in seen:
            continue
        seen.add(it.pk)
        level = (
            LEVEL_OUT
            if catalog_stock.stock_level(it) == catalog_stock.STOCK_OUT
            else LEVEL_SHORT
        )
        rows.append({"item_code": it.code, "stock_level": level})
    return OutOfStockError(rows)


def _resolve_lines(lines):
    """[(raw_line, item hoặc None, qty Decimal)] — mã không tồn tại cho item = None (xử lý như hết hàng)."""
    codes = {raw["item_code"] for raw in lines}
    items = {it.code: it for it in Item.objects.filter(code__in=codes)}
    return [(raw, items.get(raw["item_code"]), Decimal(str(raw["qty"]))) for raw in lines]


def _check_line_quantities(resolved):
    """BR-BH-22: liệt kê MỌI dòng sai mức tối thiểu/bước, trước khi ghi DB hay giữ chỗ."""
    bad = []
    for raw, item, qty in resolved:
        if item is not None and not catalog_stock.validate_line_qty(item, qty):
            min_qty, qty_step = catalog_stock.qty_rule(item)
            bad.append(
                {"item_code": item.code, "min_qty": money_str(min_qty), "qty_step": money_str(qty_step)}
            )
    if bad:
        raise InvalidQtyError(bad)


def _check_order_caps(resolved, prices_by_id):
    """
    BR-BH-31: trần mỗi dòng (kg / combo) và tổng tạm tính trước giảm của đơn đặt online (theo giá bán hôm nay, 02b §3.2).
    Chạy TRƯỚC kiểm tồn, trước mọi ghi DB hay giữ chỗ, để lỗi thiếu hàng không còn dùng dò số tồn.
    Món lạ/không giá/Sắp có bỏ qua (đã đi đường "hết hàng").
    """
    too_big, total = [], ZERO
    for _raw, item, qty in resolved:
        if item is None:
            continue
        cap = Decimal(settings.SHOP_MAX_LINE_COMBO) if item.is_bundle else Decimal(settings.SHOP_MAX_LINE_KG)
        if qty > cap:
            too_big.append({"item_code": item.code, "max_qty": money_str(cap)})
        sp = prices_by_id.get(item.pk)
        if sp is not None:
            total += qty * sp.rate
    if too_big:
        raise OrderLineTooLargeError(too_big)
    if total > Decimal(settings.SHOP_MAX_ORDER_VND):
        raise OrderTooLargeError()


def _check_open_order_caps(*, phone, client_ip_hash, now):
    """BR-BH-31: số đơn đang giữ chỗ (BOOKED, còn hạn) cùng SĐT / cùng dấu vân IP không vượt trần."""
    open_orders = SalesOrder.objects.filter(status=SalesOrder.Status.BOOKED, booked_expires_at__gt=now)
    if open_orders.filter(phone=phone).count() >= settings.SHOP_MAX_OPEN_ORDERS_PER_PHONE:
        raise TooManyOpenOrdersError()
    if client_ip_hash and open_orders.filter(client_ip_hash=client_ip_hash).count() >= settings.SHOP_MAX_OPEN_ORDERS_PER_IP:
        raise TooManyOpenOrdersError()


def _demand_parts(item, qty):
    """[(thành phần, kg cần)] của một dòng; None nếu combo chưa có công thức (không bán được)."""
    if not item.is_bundle:
        return [(item, qty)]
    lines = list(item.bundle_lines.select_related("component"))
    if not lines:
        return None
    return [(bl.component, bl.qty_per_bundle * qty) for bl in lines]


def _out_of_stock_lines(resolved, prices_by_id):
    """
    BR-BH-24: các dòng không đủ hàng, chỉ gồm mã hàng và mức "out" | "short" (không số kg, không mã lô).
    Cộng nhu cầu kg THEO THÀNH PHẦN của mọi dòng (SIMPLE = chính nó; BUNDLE = định mức × số combo) rồi so với
    tồn bán được của thành phần. Món ngưng bán, Sắp có, không giá hiệu lực hoặc không có mã -> "out".
    """
    per_line = []        # (item_code, item hoặc None, parts hoặc None)
    demand = {}          # pk thành phần -> [thành phần, tổng kg cần]
    for raw, item, qty in resolved:
        sellable = _is_sellable_item(item, prices_by_id)
        parts = _demand_parts(item, qty) if sellable else None
        per_line.append((raw["item_code"], item, parts))
        for component, kg in parts or ():
            demand.setdefault(component.pk, [component, ZERO])[1] += kg
    shortage = {
        pk for pk, (component, kg) in demand.items() if kg > catalog_stock.simple_sellable_qty(component)
    }
    result = []
    for code, item, parts in per_line:
        if parts is None:
            result.append({"item_code": code, "stock_level": LEVEL_OUT})
        elif any(component.pk in shortage for component, _kg in parts):
            level = LEVEL_OUT if catalog_stock.stock_level(item) == catalog_stock.STOCK_OUT else LEVEL_SHORT
            result.append({"item_code": code, "stock_level": level})
    return result


# --- SHOP-3b-03/04 & CR-8/CR-9: báo giá giỏ, ưu đãi tự động, mã giảm giá, trần tổng 50% ----------------

def _build_lines_data(resolved, prices_by_id, today):
    """Bước 1 của tạo đơn: dòng + giá bán hôm nay + giá niêm yết hôm nay + thành tiền GỘP (chưa giảm mã)."""
    lines_data = []
    for _raw, item, qty in resolved:
        sp = prices_by_id.get(item.pk) if item is not None else None
        if sp is None:
            code = item.code if item is not None else "?"
            raise BusinessError(f"Không có giá bán hiệu lực cho {code} tại {today} (BR-DM-02).")
        lines_data.append(
            {
                "item": item,
                "qty": qty,
                "rate": sp.rate,
                "list_rate": sp.list_rate,
                "gross": _q(qty * sp.rate),
                "list_gross": _q(qty * sp.list_rate),
            }
        )
    return lines_data


def _auto_discount(lines_data, today):
    """(rule hoặc None, {idx: giảm}, tổng giảm) của ưu đãi tự động lợi nhất (BR-DM-08, chưa cắt trần tổng)."""
    best = _best_pricing_rule(lines_data, today)
    if best is None:
        return None, {}, ZERO
    rule, per_line = best
    return rule, per_line, sum(per_line.values(), ZERO)


@dataclass
class CartQuote:
    """
    Giá giỏ trước/sau ưu đãi tự động (V-11, CR-9). `subtotal` là tổng gộp theo giá bán hôm nay; `auto_discount` giữ mức
    chưa cắt trần để `evaluate_voucher` so công bằng trước trần (BR-DM-18, 02b §3.3), còn `capped_auto_discount` là số sau trần.
    """

    lines_data: list
    subtotal: Decimal
    auto_discount: Decimal
    list_total: Decimal = ZERO
    capped_auto_discount: Decimal = ZERO
    auto_cap_applied: bool = False


def quote_cart(lines, today=None, *, now=None):
    """
    Báo giá giỏ cho `POST /api/shop/vouchers/check/` (02b §3.4): kiểm số lượng (INVALID_QTY), món không còn bán / Sắp có
    (VALIDATION `items`), rồi tính tổng gộp + ưu đãi tự động + trần tổng 50%. KHÔNG kiểm tồn (kiểm mã không phụ thuộc kho).
    """
    if now is None:
        if today is not None:
            now = datetime.datetime.combine(today, datetime.time(12, 0), tzinfo=timezone.get_current_timezone())
        else:
            now = _now()
            today = timezone.localdate(now)
    else:
        today = timezone.localdate(now)
    resolved = _resolve_lines(lines)
    _check_line_quantities(resolved)
    prices_by_id = _resolve_selling_prices(resolved, now)
    if any(not _is_sellable_item(item, prices_by_id) for _raw, item, _qty in resolved):
        raise validation_error(items="Có món không còn bán. Quay lại giỏ để cập nhật.")
    lines_data = _build_lines_data(resolved, prices_by_id, today)
    _rule, _per_line, auto_total = _auto_discount(lines_data, today)
    subtotal = sum((ld["gross"] for ld in lines_data), ZERO)
    list_total = sum((ld["list_gross"] for ld in lines_data), ZERO)
    capped_auto, auto_capped = cap_order_discount(
        list_total=list_total,
        sale_subtotal=subtotal,
        discount=auto_total,
    )
    return CartQuote(
        lines_data=lines_data,
        subtotal=subtotal,
        auto_discount=auto_total,
        list_total=list_total,
        capped_auto_discount=capped_auto,
        auto_cap_applied=auto_capped,
    )


def _evaluate_code(code, *, lines_data, auto_total, now, lock):
    """Tìm mã (khoá dòng khi `lock`, KHÔNG select_related) rồi tính bằng `evaluate_voucher` (đếm lượt bằng truy vấn mới)."""
    qs = Voucher.objects.select_for_update() if lock else Voucher.objects
    voucher = qs.filter(code=code).first()
    committed = voucher_services.committed_count(voucher) if voucher is not None else 0
    subtotal = sum((ld["gross"] for ld in lines_data), ZERO)
    result = voucher_services.evaluate_voucher(
        voucher=voucher, subtotal=subtotal, auto_discount=auto_total, now=now, committed=committed,
    )
    return voucher, result


def check_voucher(code, quote, *, now=None):
    """Kiểm mã với giỏ đã báo giá (không khoá, chỉ đọc): trả `(voucher hoặc None, VoucherEvaluation)`."""
    return _evaluate_code(
        code, lines_data=quote.lines_data, auto_total=quote.auto_discount, now=now or _now(), lock=False,
    )


def _resolve_discounts_and_cap(lines_data, *, code, today, now, lock):
    """
    02b §3.3: (1) PricingRule lợi nhất trên `sale_subtotal`; (2) `evaluate_voucher` so chưa cắt với PricingRule;
    (3) cái thắng đi qua `cap_order_discount`; (4) chia vào dòng. Mã bị cắt về 0đ không gắn mã, không giữ lượt (TL-3).
    """
    sale_subtotal = sum((ld["gross"] for ld in lines_data), ZERO)
    list_total = sum((ld["list_gross"] for ld in lines_data), ZERO)
    rule, per_line_discount, auto_total = _auto_discount(lines_data, today)

    if code:
        voucher, result = _evaluate_code(
            code, lines_data=lines_data, auto_total=auto_total, now=now, lock=lock,
        )
        if not result.valid:
            raise VoucherInvalidError(result.reason_code, result.missing_amount)
        capped_discount, _was_capped = cap_order_discount(
            list_total=list_total,
            sale_subtotal=sale_subtotal,
            discount=result.discount,
        )
        if capped_discount <= ZERO:
            return None, {}, None, ZERO
        shares = voucher_services.allocate_whole_vnd(capped_discount, [ld["gross"] for ld in lines_data])
        return None, dict(enumerate(shares)), voucher, capped_discount

    if rule is not None and auto_total > ZERO:
        capped_auto, was_capped = cap_order_discount(
            list_total=list_total,
            sale_subtotal=sale_subtotal,
            discount=auto_total,
        )
        if capped_auto <= ZERO:
            return None, {}, None, ZERO
        if was_capped:
            scaled = scale_line_discounts(per_line_discount, capped=capped_auto, uncapped=auto_total)
            return rule, scaled, None, ZERO
        return rule, per_line_discount, None, ZERO

    return None, {}, None, ZERO


def _precheck_voucher(resolved, code, prices_by_id, today, now):
    """
    Thứ tự lỗi 02b §3.2: VOUCHER_INVALID (#6) đứng TRƯỚC PRICE_CHANGED (#7) và OUT_OF_STOCK (#8).
    Kiểm nhanh KHÔNG khoá ở đây; kết quả có thẩm quyền là lần kiểm dưới khoá trong `create_order`.
    Giỏ có món không bán được thì bỏ qua (OUT_OF_STOCK sẽ báo).
    """
    if any(not _is_sellable_item(item, prices_by_id) for _raw, item, _qty in resolved):
        return
    lines_data = _build_lines_data(resolved, prices_by_id, today)
    _rule, _per_line, auto_total = _auto_discount(lines_data, today)
    _voucher, result = _evaluate_code(code, lines_data=lines_data, auto_total=auto_total, now=now, lock=False)
    if not result.valid:
        raise VoucherInvalidError(result.reason_code, result.missing_amount)


def _check_price_changed(resolved, *, code, prices_by_id, today, now):
    """
    02b §3.2 bước 7 (BR-DM-41, CR-8): với mỗi dòng có `expected_rate`, so với `SellingPrice.rate` (nguyên đồng).
    Món không có giá bán (Sắp có, ngừng bán) bỏ qua để bước 8 báo `OUT_OF_STOCK` (CR-8-AC7).
    """
    if any(not _is_sellable_item(item, prices_by_id) for _raw, item, _qty in resolved):
        return
    changed_lines = []
    for raw, item, _qty in resolved:
        expected_rate = raw.get("expected_rate")
        if expected_rate is None:
            continue
        sp = prices_by_id[item.pk]
        new_rate_vnd = _q_vnd(sp.rate)
        if expected_rate != new_rate_vnd:
            reason = (
                REASON_PROMOTION_ENDED
                if (sp.promotion is None and expected_rate < new_rate_vnd)
                else REASON_PRICE_UPDATED
            )
            changed_lines.append(
                {
                    "item_code": item.code,
                    "old_price": money_str(expected_rate),
                    "new_price": money_str(new_rate_vnd),
                    "reason": reason,
                }
            )
    if not changed_lines:
        return

    lines_data = _build_lines_data(resolved, prices_by_id, today)
    _rule, per_line_discount, _voucher, _voucher_discount = _resolve_discounts_and_cap(
        lines_data,
        code=code,
        today=today,
        now=now,
        lock=False,
    )
    total = sum((_q(ld["gross"] - per_line_discount.get(idx, ZERO)) for idx, ld in enumerate(lines_data)), ZERO)
    raise PriceChangedError(lines=changed_lines, new_total=_q_vnd(total))


# --- P-05: tạo đơn (giữ chỗ) ------------------------------------------------

def create_order(
    *,
    customer_phone,
    customer_name,
    delivery_address,
    phone,
    lines,
    privacy_consent=None,
    client_request_id=None,
    voucher_code=None,
    client_ip_hash="",
    enforce_caps=False,
    address_parts=None,
):
    """
    Tạo đơn ở trạng thái BOOKED — do Hệ thống tạo (BR-PQ-11). TẤT CẢ trong 1 transaction:
    thiếu tồn 1 thành phần bất kỳ -> cả đơn fail (BR-BH-02/07).

    lines: list[{"item_code": str, "qty": Decimal}]. `qty` của combo là SỐ COMBO (nguyên), của món thường là kg.

    Lỗi Shop có cấu trúc (02b §3.3, đều xảy ra trước khi ghi DB hoặc giữ chỗ, rollback cả đơn):
    `InvalidQtyError` (BR-BH-22), `PolicyChanged` (BR-BH-17), `VoucherInvalidError` (BR-DM-19) rồi `OutOfStockError`
    (BR-BH-24).

    `voucher_code` (SHOP-3b-04): tối đa một mã, không cộng dồn với PricingRule. Thứ tự khoá: đơn -> mã -> lô (02b §2.2).
    Mã không hợp lệ dưới khoá (kể cả hết lượt khi đua) -> rollback cả đơn, không giữ chỗ, không giữ lượt.

    `address_parts` (STA-02, BR-BH-29/34): `StructuredAddress` đã kiểm; khi có thì `delivery_address` phải đúng
    `address_parts.full_text` và 5 trường cấu trúc được ghi. Không có = địa chỉ tự do (BR-BH-35).

    `client_request_id` (BR-BH-27): ghi vào đơn; unique ở DB. Hai request cùng mã: request sau bị chặn ở unique index
    và nhận `IntegrityError` — `place_order` bắt NGOÀI `atomic` này và trả đơn đã có.
    """
    if not delivery_address:
        raise BusinessError("Địa chỉ giao bắt buộc (BR-BH-09).")
    if address_parts is not None and delivery_address != address_parts.full_text:
        raise BusinessError("Địa chỉ giao không khớp phần tách (BR-BH-29).")
    if not lines:
        raise BusinessError("Đơn hàng phải có ít nhất một dòng.")

    # OS-1 (BR-BH-37, 02b §3.1): kiểm sớm trước _resolve_lines (sau bước tra đơn cũ của place_order).
    shop_ordering_services.ensure_ordering_open()

    # BR-BH-22: kiểm số lượng ở máy chủ, trước giữ chỗ và trước mọi ghi DB.
    resolved = _resolve_lines(lines)
    _check_line_quantities(resolved)

    # 02b §2.2 bước 1: một lần tạo đơn chỉ lấy `now` một lần và truyền xuống mọi bước.
    now = _now()
    today = timezone.localdate(now)
    order_phone = phone or customer_phone

    # Kiểm tra đồng ý chính sách bảo mật trước khi giữ chỗ hoặc ghi DB (GL-03, BR-BH-17)
    policy_version = resolve_privacy_consent(privacy_consent)

    prices_by_id = _resolve_selling_prices(resolved, now)

    # BR-BH-31: trần đặt online (chỉ đường Shop công khai), sau POLICY_CHANGED, trước voucher/tồn/ghi DB.
    if enforce_caps:
        _check_order_caps(resolved, prices_by_id)
        _check_open_order_caps(phone=order_phone, client_ip_hash=client_ip_hash, now=now)

    code = voucher_services.normalize_code(voucher_code)
    if code:
        _precheck_voucher(resolved, code, prices_by_id, today, now)

    _check_price_changed(resolved, code=code, prices_by_id=prices_by_id, today=today, now=now)

    for attempt in range(MAX_DEADLOCK_RETRIES + 1):
        try:
            with transaction.atomic():
                prices_by_id = _resolve_selling_prices(resolved, now)
                _check_price_changed(resolved, code=code, prices_by_id=prices_by_id, today=today, now=now)

                # BR-BH-24: kiểm đủ hàng theo thành phần trước khi ghi gì (chưa khoá; `reserve` bên dưới mới là nguồn quyết định).
                out_of_stock = _out_of_stock_lines(resolved, prices_by_id)
                if out_of_stock:
                    raise OutOfStockError(out_of_stock)

                # 7.1 — gộp/khởi tạo Customer theo số điện thoại (khoá tự nhiên).
                customer = customers.get_or_create_by_phone(
                    phone=customer_phone, name=customer_name, default_address=delivery_address,
                )
                if enforce_caps:
                    # Hai request song song cùng SĐT: khoá khách rồi đếm lại để không lọt trần (BR-BH-31).
                    type(customer).objects.select_for_update().get(pk=customer.pk)
                    _check_open_order_caps(phone=order_phone, client_ip_hash="", now=now)

                order = SalesOrder.objects.create(
                    code=_gen_code("SO", SalesOrder),
                    customer=customer,
                    status=SalesOrder.Status.BOOKED,
                    delivery_address=delivery_address,
                    address_scheme=address_parts.scheme if address_parts else "",
                    province_code=address_parts.province_code if address_parts else "",
                    district_code=address_parts.district_code if address_parts else "",
                    ward_code=address_parts.ward_code if address_parts else "",
                    street_address=address_parts.street if address_parts else "",
                    phone=phone or customer_phone,
                    total_amount=ZERO,
                    booked_expires_at=now
                    + timezone.timedelta(minutes=settings.SALES_ORDER_TTL_MINUTES),
                    privacy_consent_at=now if policy_version else None,
                    privacy_policy_version=policy_version,
                    client_request_id=client_request_id,
                    client_ip_hash=client_ip_hash or "",
                )

                # Bước 1: dựng dữ liệu dòng + giá bán & giá niêm yết (đóng băng), chưa áp ưu đãi.
                lines_data = _build_lines_data(resolved, prices_by_id, today)

                # Bước 2 & 2b (SHOP-3b-04, CR-9, 02b §3.3): khoá mã SAU khi chèn đơn, TRƯỚC khi khoá lô; so chưa cắt với
                # PricingRule, áp trần tổng 50% giá niêm yết; mã cắt về 0đ không gắn mã, không giữ lượt (TL-3).
                rule, per_line_discount, voucher, voucher_discount = _resolve_discounts_and_cap(
                    lines_data,
                    code=code,
                    today=today,
                    now=now,
                    lock=True,
                )
                if voucher is not None and voucher_discount > ZERO:
                    voucher_redemptions.hold(order=order, voucher=voucher, discount=voucher_discount)

                # Bước 3 (LT-2-AC1, BR-BH-02/05/07): tính trước mọi phân bổ FEFO của mọi dòng/thành phần,
                # gom cùng lô của nhiều dòng rồi khoá & giữ chỗ theo thứ tự cố định tăng dần `Batch.pk` để triệt deadlock.
                line_plans = []
                demand_by_component = {}
                for idx, ld in enumerate(lines_data):
                    item = ld["item"]
                    discount = per_line_discount.get(idx, ZERO)
                    amount = _q(ld["gross"] - discount)
                    if item.is_bundle:
                        components, snapshot = _bundle_components(item, ld["qty"])
                    else:
                        components, snapshot = [(item, ld["qty"])], {}
                    line_plans.append(
                        {
                            "ld": ld,
                            "item": item,
                            "discount": discount,
                            "amount": amount,
                            "components": components,
                            "snapshot": snapshot,
                            "allocations": [None] * len(components),
                        }
                    )
                    for comp_idx, (component_item, comp_qty) in enumerate(components):
                        entry = demand_by_component.get(component_item.pk)
                        if entry is None:
                            entry = {
                                "component": component_item,
                                "total_qty": ZERO,
                                "requests": [],
                                "line_items": [],
                            }
                            demand_by_component[component_item.pk] = entry
                        entry["total_qty"] += comp_qty
                        entry["requests"].append((idx, comp_idx, comp_qty))
                        entry["line_items"].append(item)

                batch_reservations = {}
                for entry in demand_by_component.values():
                    component_item = entry["component"]
                    try:
                        pool = batches.allocate_fefo(item=component_item, qty=entry["total_qty"])
                    except OutOfStockError:
                        raise
                    except BusinessError as exc:
                        if exc.code != BR_NOT_ENOUGH_STOCK:
                            raise
                        raise _out_of_stock_for_items(entry["line_items"]) from None

                    pool_idx = 0
                    pool_batch, pool_remaining = pool[0] if pool else (None, ZERO)
                    for line_idx, comp_idx, needed in entry["requests"]:
                        line_item = line_plans[line_idx]["item"]
                        comp_alloc = []
                        rem = needed
                        while rem > ZERO:
                            if pool_remaining <= ZERO:
                                pool_idx += 1
                                if pool_idx >= len(pool):
                                    raise _out_of_stock_for_items(entry["line_items"])
                                pool_batch, pool_remaining = pool[pool_idx]
                            take = min(pool_remaining, rem)
                            comp_alloc.append((pool_batch, take))
                            pool_remaining -= take
                            rem -= take

                            b_entry = batch_reservations.get(pool_batch.pk)
                            if b_entry is None:
                                b_entry = {"batch": pool_batch, "total_qty": ZERO, "line_items": []}
                                batch_reservations[pool_batch.pk] = b_entry
                            b_entry["total_qty"] += take
                            b_entry["line_items"].append(line_item)

                        line_plans[line_idx]["allocations"][comp_idx] = comp_alloc

                locked_batches = {}
                for batch_pk in sorted(batch_reservations):
                    b_entry = batch_reservations[batch_pk]
                    try:
                        reserved = batches.reserve(batch=b_entry["batch"], qty=b_entry["total_qty"])
                    except OutOfStockError:
                        raise
                    except BusinessError as exc:
                        if exc.code != BR_NOT_ENOUGH_STOCK:
                            raise
                        raise _out_of_stock_for_items(b_entry["line_items"]) from None
                    locked_batches[batch_pk] = (
                        reserved if isinstance(reserved, Batch) else Batch.objects.get(pk=batch_pk)
                    )

                total = ZERO
                for plan in line_plans:
                    ld = plan["ld"]
                    discount = plan["discount"]
                    amount = plan["amount"]
                    order_line = SalesOrderLine.objects.create(
                        order=order,
                        item=plan["item"],
                        qty=ld["qty"],
                        rate=ld["rate"],
                        list_rate=ld["list_rate"],
                        bundle_snapshot=plan["snapshot"],
                        pricing_rule=rule if discount > ZERO else None,
                        discount_amount=discount,
                        amount=amount,
                    )
                    for (component_item, _comp_qty), comp_alloc in zip(plan["components"], plan["allocations"]):
                        for batch, take in comp_alloc:
                            SalesOrderLineBatch.objects.create(
                                order_line=order_line,
                                batch=batch,
                                component_item=component_item,
                                qty=take,
                                unit_cost=locked_batches[batch.pk].landed_unit_cost,
                            )
                    total += amount

                # OS-1-AC3 (02b §3.1): kiểm lại cuối transaction — nếu vừa bấm tạm ngưng thì rollback cả đơn, giữ chỗ và lượt mã.
                shop_ordering_services.ensure_ordering_open()

                # BR-BH-15 (Q6): tổng đơn là số NGUYÊN ĐỒNG, half-up — dòng đơn vẫn giữ 2 chữ số
                # thập phân (_q) như trước; chỉ tổng cuối cùng làm tròn để khớp số gửi cổng SePay.
                order.total_amount = _q_vnd(total)
                order.save(update_fields=["total_amount"])

                return order
        except OperationalError as exc:
            if not _is_deadlock_error(exc):
                raise
            if attempt < MAX_DEADLOCK_RETRIES:
                logger.warning("create_order deadlock 40P01 detected, retrying once")
                continue
            logger.warning("create_order deadlock 40P01 persisted after retry")
            raise BusinessError(ORDER_BUSY_DETAIL, code=ORDER_BUSY_CODE) from None


def find_by_client_request_id(client_request_id):
    if client_request_id is None:
        return None
    return SalesOrder.objects.filter(client_request_id=client_request_id).first()


def place_order(*, client_request_id=None, **kwargs):
    """
    Tạo đơn Shop chống trùng (BR-BH-27). Trả `(order, created)`; `created=False` khi `client_request_id` đã có đơn
    (kể cả hai request song song: request thua đua nhận `IntegrityError` ngoài transaction rồi đọc đơn đã commit).
    Gửi lại KHÔNG giữ chỗ hay lượt thêm. Request đầu rollback (hết hàng...) thì request sau chạy bình thường.
    """
    existing = find_by_client_request_id(client_request_id)
    if existing is not None:
        return existing, False
    try:
        return create_order(client_request_id=client_request_id, **kwargs), True
    except IntegrityError:
        existing = find_by_client_request_id(client_request_id)
        if existing is None:
            raise
        return existing, False


# --- P-05: job TTL nhả giữ chỗ ----------------------------------------------

def cancel_unpaid_expired(*, now=None):
    """
    Quét đơn BOOKED quá booked_expires_at -> AUTO_CANCELLED + nhả mọi giữ chỗ (chỉ đơn chưa có tiền về, OS-2 BR-BH-03).
    IDEMPOTENT (BR-BH-04): chạy lại không huỷ nhầm đơn đã xử lý. Actor = Hệ thống (None).
    Trả số đơn đã huỷ trong lần chạy này.
    """
    from apps.sales.payments import services as payment_services

    now = now or _now()
    cancelled = 0
    expired_ids = list(
        SalesOrder.objects.filter(
            status=SalesOrder.Status.BOOKED, booked_expires_at__lt=now
        ).values_list("pk", flat=True)
    )
    for pk in expired_ids:
        with transaction.atomic():
            o = SalesOrder.objects.select_for_update().get(pk=pk)
            if o.status != SalesOrder.Status.BOOKED:
                continue  # đã bị xử lý bởi lần chạy khác — idempotent
            if payment_services.has_received_payment(o):  # OS-2: kiểm dưới khoá đơn
                continue  # giữ hàng cho đơn chuyển thiếu, không ghi AuditLog
            for line in o.lines.all():
                for res in line.batch_allocations.select_related("batch"):
                    batches.release(batch=res.batch, qty=res.qty)
            o.status = SalesOrder.Status.AUTO_CANCELLED
            o.save(update_fields=["status"])
            voucher_redemptions.release(order=o)  # BR-DM-20: nhả lượt mã cùng giao dịch với nhả giữ chỗ
            record_audit("cancel_unpaid_expired", actor=None, obj=o)
            cancelled += 1
    from apps.osin_portal.heartbeat import mark_job_run

    mark_job_run("ttl_job")
    return cancelled


# --- P-07: huỷ đơn đã thanh toán --------------------------------------------

# S14 (BR-GH-07): lý do huỷ đơn đã thanh toán. OTHER bắt buộc `note` đi kèm (kiểm ở API).
CANCEL_REASON_LABELS = {
    "CUSTOMER_CHANGED_MIND": "Khách đổi ý",
    "DAMAGED_WHEN_PACKING": "Hàng hư lúc soạn hàng",
    "GIVE_UP_AFTER_FAILED": "Giao thất bại, không giao lại",
    "UNREACHABLE": "Không liên lạc được khách",
    "OTHER": "Lý do khác",
}
CANCEL_REASON_CODES = set(CANCEL_REASON_LABELS)

SYSTEM_CANCEL_REASON_CODES = {
    "UNREACHABLE_AUTO": "Hệ thống tự huỷ: không liên lạc được khách",
}
ALL_CANCEL_REASON_CODES = set(CANCEL_REASON_LABELS) | set(SYSTEM_CANCEL_REASON_CODES)

# Trạng thái phiếu giao còn giữ hàng TẠI KHO — huỷ ở đây thì hoàn kho được ngay.
_STOCK_STILL_IN_WAREHOUSE = (
    DeliveryNote.Status.CONFIRMING,
    DeliveryNote.Status.PREPARING,
    DeliveryNote.Status.READY,
)


CANCEL_NOTE_MAX = 200

UNDERPAID_CANCEL_REASON_LABELS = {
    "CUSTOMER_NO_TOP_UP": "Khách không chuyển bù",
    "CUSTOMER_CHANGED_MIND": "Khách đổi ý",
    "UNREACHABLE": "Không liên lạc được khách",
    "OTHER": "Lý do khác",
}
UNDERPAID_CANCEL_REASON_CODES = set(UNDERPAID_CANCEL_REASON_LABELS)
UNDERPAID_CANCEL_NOT_ALLOWED_CODE = "UNDERPAID_CANCEL_NOT_ALLOWED"


def _cancel_audit_note(reason_code, cancel_note, labels=None):
    """Nhật ký chỉ ghi nhãn lý do + "có ghi chú"; chữ gốc ở `SalesOrder.cancel_note` (bất biến 9)."""
    if not reason_code:
        return ""
    label_map = CANCEL_REASON_LABELS if labels is None else labels
    text = f"Huỷ đơn: {label_map.get(reason_code, 'Không rõ')}"
    marker = note_marker(cancel_note)
    return f"{text} · {marker}" if marker else text


def cancel_underpaid_order(*, order, actor, reason_code, cancel_note="", request_id=None) -> dict:
    """
    OS-2-AC5 (BR-BH-03 sửa, 02b §4.4): huỷ đơn đang giữ chỗ đã có tiền chuyển thiếu.
    Khoá theo thứ tự đơn -> giao dịch; nhả giữ chỗ lô + lượt mã giảm giá, chuyển đơn sang CANCELLED,
    và lập phiếu hoàn tiền PENDING cho từng khoản tiền còn mở. Không lập chứng từ đảo doanh thu.
    """
    import uuid

    from apps.sales.models import PaymentTransaction
    from apps.sales.payments import services as payment_services
    from apps.sales.refunds import services as refund_services

    if reason_code not in UNDERPAID_CANCEL_REASON_CODES:
        raise BusinessError("Lý do huỷ không hợp lệ.", code="BR-HT-05")
    cancel_note = (cancel_note or "").strip()
    if len(cancel_note) > CANCEL_NOTE_MAX:
        raise BusinessError(f"Ghi chú huỷ tối đa {CANCEL_NOTE_MAX} ký tự.", code="BR-GH-19")
    if has_long_digit_run(cancel_note):
        raise BusinessError("Không ghi SĐT hay số tài khoản vào ghi chú huỷ.", code="BR-GH-19")
    parsed_request_id = refund_services.parse_request_id(request_id)

    with transaction.atomic():
        o = SalesOrder.objects.select_for_update().get(pk=order.pk)

        if parsed_request_id is not None and o.status == SalesOrder.Status.CANCELLED:
            existing_refunds = []
            for p in o.payments.order_by("pk"):
                dup = refund_services.find_duplicate(
                    request_id=uuid.uuid5(parsed_request_id, str(p.pk)),
                    payment=p,
                )
                if dup is not None:
                    existing_refunds.append(dup)
            if existing_refunds:
                return {"order": o, "refunds": existing_refunds}

        if o.status != SalesOrder.Status.BOOKED or not payment_services.has_received_payment(o):
            raise BusinessError(
                "Chỉ huỷ được đơn đang giữ chỗ đã nhận tiền chuyển thiếu.",
                code=UNDERPAID_CANCEL_NOT_ALLOWED_CODE,
            )

        countable_open = list(
            payment_services._countable_payments(o)
            .filter(resolution_status=PaymentTransaction.ResolutionStatus.OPEN)
            .order_by("pk")
            .select_for_update()
        )
        paid_total = payment_services.order_paid_total(o)

        for line in o.lines.all():
            for res in line.batch_allocations.select_related("batch"):
                batches.release(batch=res.batch, qty=res.qty)
        voucher_redemptions.release(order=o)

        old_status = o.status
        o.status = SalesOrder.Status.CANCELLED
        o.cancel_note = cancel_note
        o.save(update_fields=["status", "cancel_note"])

        reason_label = UNDERPAID_CANCEL_REASON_LABELS[reason_code]
        refunds = []
        for p in countable_open:
            remaining = refund_services.payment_refundable_amount(payment=p)
            if remaining > ZERO:
                derived_req_id = (
                    uuid.uuid5(parsed_request_id, str(p.pk))
                    if parsed_request_id is not None
                    else None
                )
                refund, _ = refund_services.create_refund_for_payment(
                    payment=p,
                    amount=remaining,
                    reason=reason_label,
                    actor=actor,
                    request_id=derived_req_id,
                    acknowledge_duplicate_warning=False,
                )
                refunds.append(refund)

        record_audit(
            "cancel_underpaid_order",
            actor=actor,
            obj=o,
            changes={
                "status": {"from": old_status, "to": o.status},
                "reason_code": reason_code,
                "refund_ids": [r.pk for r in refunds],
                "paid_total": paid_total,
            },
            note=_cancel_audit_note(reason_code, cancel_note, labels=UNDERPAID_CANCEL_REASON_LABELS),
        )
    return {"order": o, "refunds": refunds}


def cancel_paid_order(*, order, actor, reason="", reason_code="", cancel_note=""):
    """
    Huỷ đơn đã thanh toán (BR-HT-05, BR-GH-07): chặn khi phiếu giao đang Đang giao
    (BR-GH-07) hoặc đã Hoàn tất (BR-GH-05, không quay lui — chỉ còn cách lập phiếu hoàn).

    Hoàn kho về ĐÚNG lô gốc theo SalesInvoiceLineBatch (record_movement CANCEL_RESTORE
    +qty) CHỈ khi hàng còn ở kho (phiếu Soạn hàng/Chờ lấy hàng). Phiếu Giao thất bại thì
    hàng đang ở người giao hoặc chờ duyệt hàng hoàn (P-08) — KHÔNG hoàn kho ở đây, để tránh
    cộng kho hai lần khi hàng hoàn đó sau này được duyệt nhập lại (Q8b).

    Kho và tiền là hai sổ tách nhau — hoàn tiền đi riêng qua create_refund/confirm_refund.
    Doanh thu đảo bằng chứng từ đảo (BR-HT-10) lập NGAY tại thời điểm huỷ, trong cùng
    transaction (lỗi thì cả lần huỷ rollback); hoá đơn gốc giữ nguyên ISSUED (BR-HT-06).
    Phiếu hoàn chỉ là dòng tiền, không đảo doanh thu. Trả dict {"order", "stock_restored", "delivery_note"}.

    Tham số `reason` không còn được dùng (chữ lý do nay là `cancel_note`, lưu ở đơn); giữ lại chỉ để
    các nơi gọi cũ (chủ yếu test) không vỡ. Luồng sản phẩm không truyền nữa.
    """
    cancel_note = (cancel_note or "").strip()
    if len(cancel_note) > CANCEL_NOTE_MAX:
        raise BusinessError(f"Ghi chú huỷ tối đa {CANCEL_NOTE_MAX} ký tự.", code="BR-GH-19")
    if has_long_digit_run(cancel_note):
        raise BusinessError("Không ghi SĐT hay số tài khoản vào ghi chú huỷ.", code="BR-GH-19")
    with transaction.atomic():
        o = SalesOrder.objects.select_for_update().get(pk=order.pk)
        if o.status == SalesOrder.Status.COMPLETED:
            # W37 S2: đơn đã Hoàn tất (giao xong thắng cuộc đua) — không quay lui, chỉ còn phiếu hoàn.
            raise BusinessError(
                "Đơn đã giao hoàn tất — chỉ còn cách lập phiếu hoàn tiền.", code="BR-GH-05",
            )
        if o.status not in (SalesOrder.Status.PAID, SalesOrder.Status.PROCESSING):
            raise BusinessError("Chỉ huỷ được đơn đã thanh toán / đang xử lý (P-07).")
        invoice = getattr(o, "invoice", None)
        if invoice is None:
            raise BusinessError("Đơn đã thanh toán nhưng chưa có hoá đơn — không thể hoàn kho.")

        note = (
            DeliveryNote.objects.select_for_update()
            .filter(sales_invoice=invoice)
            .order_by("-id")
            .first()
        )
        if note is not None:
            if note.status == DeliveryNote.Status.DELIVERING:
                raise BusinessError(
                    "Phiếu giao đang Đang giao — báo giao thất bại trước khi huỷ.",
                    code="BR-GH-07",
                )
            if note.status == DeliveryNote.Status.COMPLETED:
                raise BusinessError(
                    "Đơn đã giao hoàn tất — chỉ còn cách lập phiếu hoàn tiền.", code="BR-GH-05",
                )

        stock_restored = note is None or note.status in _STOCK_STILL_IN_WAREHOUSE
        if stock_restored:
            for inv_line in invoice.lines.all():
                for silb in inv_line.batch_allocations.select_related("batch"):
                    stock.record_movement(
                        batch=silb.batch,
                        qty_change=silb.qty,  # +qty: hoàn về lô gốc (BR-HV-01 tinh thần)
                        movement_type=StockLedgerEntry.MovementType.CANCEL_RESTORE,
                        reference=f"cancel {o.code}",
                        actor=actor,
                    )

        old_status = o.status
        o.status = SalesOrder.Status.CANCELLED
        o.cancel_note = cancel_note
        o.save(update_fields=["status", "cancel_note"])

        if note is not None:
            note.status = DeliveryNote.Status.CANCELLED
            note.save(update_fields=["status"])
            from apps.delivery.confirmation import services as confirmation_services
            confirmation_services.close_task_on_cancel(note)

        record_audit(
            "cancel_paid_order", actor=actor, obj=o,
            changes={
                "status": {"from": old_status, "to": o.status},
                "stock_restored": stock_restored,
                "reason_code": reason_code,
            },
            note=_cancel_audit_note(reason_code, cancel_note),
        )
        credit_note_services.issue_cancel_credit_note(
            invoice=invoice, actor=actor, reason_code=reason_code,
            stock_restored=stock_restored,
        )
    return {"order": o, "stock_restored": stock_restored, "delivery_note": note}


# --- S10: thao tác được phép trên đơn (luật + quyền) --------------------------

def available_actions(*, order, user):
    """
    Danh sách thao tác `user` làm được trên `order` Ở TRẠNG THÁI HIỆN TẠI (quy ước contract
    `available_actions`). Tính lại từ next_steps của khối guidance (02c Lô 1a, DW-03).
    """
    from apps.sales.orders.next_steps import get_order_next_steps

    steps = get_order_next_steps(order=order, user=user)
    return [s.key for s in steps if s.allowed]


def _cancellable_delivery_status(invoice):
    """BR-GH-07/05: không cho huỷ khi phiếu giao đang Đang giao hoặc đã Hoàn tất/Đã huỷ."""
    notes = list(invoice.delivery_notes.all())  # Meta.ordering = -created_at,-id -> mới nhất trước
    if not notes:
        return True
    return notes[0].status not in (
        DeliveryNote.Status.DELIVERING, DeliveryNote.Status.COMPLETED, DeliveryNote.Status.CANCELLED,
    )



# --- nội bộ -----------------------------------------------------------------

def update_delivery_address(order: SalesOrder, address: str) -> None:
    """
    Cập nhật địa chỉ giao hàng của đơn (CS-12, 02b §4.5).
    Chỉ ghi đè delivery_address trên SalesOrder, không sửa phone hay Customer.
    """
    clean_address = (address or "").strip()
    if not clean_address:
        raise BusinessError("Địa chỉ giao hàng không được để trống.", code="INVALID_INPUT")
    if len(clean_address) > 500:
        raise BusinessError("Địa chỉ giao hàng không được vượt quá 500 ký tự.", code="INVALID_INPUT")

    # STA-02: sửa chữ thì phần tách không còn khớp -> xoá trắng, đơn thành địa chỉ tự do (đến STA-04).
    order.delivery_address = clean_address
    order.address_scheme = ""
    order.province_code = ""
    order.district_code = ""
    order.ward_code = ""
    order.street_address = ""
    order.save(update_fields=[
        "delivery_address", "address_scheme", "province_code", "district_code", "ward_code", "street_address",
    ])

