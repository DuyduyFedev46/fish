"""
Một nguồn tính "giá bán hôm nay" dùng chung cho danh mục Shop, báo giá giỏ và tạo đơn (CR-7, CR-8, CR-11;
BR-DM-37/38/39; L1, L2, L4, L5; 02b §2.1, §2.2).

KHÔNG import `apps.inventory`, KHÔNG chứa giá vốn (bất biến 1). `pricing/services.effective_price` giữ nguyên là giá niêm yết.
"""
import datetime
from dataclasses import dataclass
from decimal import ROUND_DOWN, Decimal

from django.conf import settings
from django.utils import timezone

from apps.catalog.models import Item, ItemPrice, ItemPromotion
from apps.catalog.pricing.services import EFFECTIVE_ORDER, ONE_DAY

HUNDRED = Decimal("100")
ONE = Decimal("1")
END_OF_DAY = datetime.time(23, 59, 59)


@dataclass(frozen=True)
class SellingPrice:
    rate: Decimal
    list_rate: Decimal
    promotion: ItemPromotion | None
    compare_at: Decimal | None
    discount_percent: int | None
    ends_at: datetime.datetime | None


def _list_rate_on(price_rows, on_date: datetime.date) -> Decimal | None:
    """Lấy giá niêm yết hiệu lực ngày `on_date` từ danh sách `ItemPrice` đã sắp theo `EFFECTIVE_ORDER`."""
    for row in price_rows:
        if row.valid_from <= on_date and (row.valid_upto is None or row.valid_upto >= on_date):
            return row.rate
    return None


def _active_promotion(promo_rows, current_now: datetime.datetime) -> ItemPromotion | None:
    """Kỳ đang hiệu lực tại `current_now` (`promo_rows` đã sắp `-start_date, -id` theo 02b §2.2 bước 3)."""
    for promo in promo_rows:
        if promo.is_in_effect(current_now):
            return promo
    return None


def _compare_at_for(
    promo: ItemPromotion,
    *,
    rate: Decimal,
    price_rows,
    promo_rows,
) -> Decimal | None:
    """
    Giá gạch L4 (02b §2.2 bước 5, 05-phap-ly §1.4): giá niêm yết ngày `start_date - 1`, chỉ hiện khi suốt
    `PROMOTION_COMPARE_AT_DAYS` ngày liền trước `start_date` món bán đúng một giá niêm yết đó và không có
    kỳ khuyến mãi khác (chưa huỷ) phủ bất kỳ ngày nào trong khoảng.
    """
    days = int(settings.PROMOTION_COMPARE_AT_DAYS)
    if days < 1:
        return None
    ref_day = promo.start_date - ONE_DAY
    candidate = _list_rate_on(price_rows, ref_day)
    if candidate is None or candidate <= rate:
        return None
    other_windows = [
        (other.start_date, other.effective_end_date())
        for other in promo_rows
        if other.pk != promo.pk
    ]
    for offset in range(1, days + 1):
        day = promo.start_date - datetime.timedelta(days=offset)
        if _list_rate_on(price_rows, day) != candidate:
            return None
        if any(start <= day <= end for start, end in other_windows):
            return None
    return candidate


def _discount_percent_for(compare_at: Decimal, rate: Decimal) -> int:
    """L5 (BR-DM-38, 02b §2.2 bước 6): làm tròn xuống số nguyên."""
    return int(((compare_at - rate) * HUNDRED / compare_at).quantize(ONE, rounding=ROUND_DOWN))


def selling_prices(items, *, now=None) -> dict[int, SellingPrice | None]:
    """Tính `SellingPrice` theo lô với số truy vấn cố định (1 truy vấn `ItemPrice` + 1 truy vấn `ItemPromotion`)."""
    items_list = [item for item in items if item is not None and item.pk is not None]
    if not items_list:
        return {}

    current_now = timezone.now() if now is None else now
    today = timezone.localdate(current_now)
    tz = timezone.get_current_timezone()

    result: dict[int, SellingPrice | None] = {item.pk: None for item in items_list}
    eligible_ids = [
        item.pk
        for item in items_list
        if item.sale_status != Item.SaleStatus.COMING_SOON
    ]
    if not eligible_ids:
        return result

    price_rows_by_item: dict[int, list[ItemPrice]] = {}
    for row in ItemPrice.objects.filter(item_id__in=eligible_ids).order_by(*EFFECTIVE_ORDER):
        price_rows_by_item.setdefault(row.item_id, []).append(row)

    promo_rows_by_item: dict[int, list[ItemPromotion]] = {}
    for promo in (
        ItemPromotion.objects.filter(item_id__in=eligible_ids, cancelled_at__isnull=True)
        .order_by("-start_date", "-id")
    ):
        promo_rows_by_item.setdefault(promo.item_id, []).append(promo)

    for item_id in eligible_ids:
        price_rows = price_rows_by_item.get(item_id, ())
        list_rate = _list_rate_on(price_rows, today)
        if list_rate is None:
            continue

        promo_rows = promo_rows_by_item.get(item_id, ())
        promo = _active_promotion(promo_rows, current_now)
        if promo is None or promo.sale_price >= list_rate:
            result[item_id] = SellingPrice(
                rate=list_rate,
                list_rate=list_rate,
                promotion=None,
                compare_at=None,
                discount_percent=None,
                ends_at=None,
            )
            continue

        rate = promo.sale_price
        compare_at = _compare_at_for(promo, rate=rate, price_rows=price_rows, promo_rows=promo_rows)
        discount_percent = _discount_percent_for(compare_at, rate) if compare_at is not None else None
        ends_at = datetime.datetime.combine(promo.end_date, END_OF_DAY, tzinfo=tz)
        result[item_id] = SellingPrice(
            rate=rate,
            list_rate=list_rate,
            promotion=promo,
            compare_at=compare_at,
            discount_percent=discount_percent,
            ends_at=ends_at,
        )

    return result


def selling_price(item, *, now=None) -> SellingPrice | None:
    """Giá bán hôm nay của một mặt hàng (02b §2.1)."""
    if item is None or item.pk is None:
        return None
    return selling_prices([item], now=now).get(item.pk)
