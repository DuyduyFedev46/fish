"""
Nghiệp vụ kỳ giá khuyến mãi có hạn của mặt hàng trong ERP (CR-5, BR-DM-37/39/43/44; 02b §3.6).

- Tạo, xem trước (`preview`), sửa (`scheduled` tự do qua kiểm §3.6.1; `running` chỉ hạ giá / gia hạn), kết thúc sớm, huỷ.
- Mọi thao tác ghi khoá dòng `Item` bằng `select_for_update` trước khi kiểm chồng kỳ (02b §3.6.1, §8 R11).
- Không đọc `request`, không trả `Response`, không đọc giá vốn (giá vốn tách riêng ở `cost_warning.py`).
- `AuditLog` của `end_itempromotion` chỉ ghi `note_marker`, không bao giờ chép nguyên văn `end_reason_note` (bất biến 9).
"""
import datetime
from dataclasses import dataclass
from decimal import ROUND_DOWN, Decimal, InvalidOperation

from django.conf import settings
from django.db import transaction
from django.db.models import Prefetch
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import serializers

from apps.catalog.models import Item, ItemPrice, ItemPromotion
from apps.catalog.pricing.services import EFFECTIVE_ORDER
from apps.common.api import reject_protected_fields
from apps.common.audit import note_marker, record_audit
from apps.common.exceptions import BusinessError
from apps.common.formatting import iso_utc
from apps.common.pii import has_long_digit_run
from apps.sales.utils import money_str

ZERO = Decimal("0")
CENT = Decimal("0.01")
HUNDRED = Decimal("100")
MAX_MONEY = Decimal("1000000000000")  # khớp max_digits=14, decimal_places=2
ONE_DAY = datetime.timedelta(days=1)
NOTE_MAX_LENGTH = 200

PREFETCHED_PRICES_ATTR = "prefetched_ordered_prices"
PREFETCHED_PROMOTIONS_ATTR = "prefetched_active_promotions"

LOCKED_FIELDS = ("status", "ended_at", "cancelled_at", "end_reason", "end_reason_note")
ACTOR_FIELDS = ("created_by",)

MSG_SALE_PRICE_POSITIVE_WHOLE = "Giá khuyến mãi là số nguyên đồng lớn hơn 0."
MSG_SALE_PRICE_BELOW_LIST = "Giá khuyến mãi phải thấp hơn giá niêm yết."
MSG_START_DATE_REQUIRED = "Nhập ngày bắt đầu khuyến mãi."
MSG_START_DATE_INVALID = "Ngày bắt đầu không hợp lệ."
MSG_START_DATE_FROM_TODAY = "Ngày bắt đầu phải từ hôm nay trở đi."
MSG_START_DATE_OVERLAP = "Đã có kỳ khuyến mãi khác trong khoảng ngày này."
MSG_END_DATE_REQUIRED = "Nhập ngày kết thúc khuyến mãi."
MSG_END_DATE_INVALID = "Ngày kết thúc không hợp lệ."
MSG_END_DATE_ORDER = "Ngày kết thúc phải từ ngày bắt đầu trở đi."
MSG_END_DATE_MISSING_LIST_PRICE = "Món chưa có giá niêm yết cho cả khoảng ngày khuyến mãi."
MSG_ITEM_REQUIRED = "Chọn mặt hàng áp dụng khuyến mãi."
MSG_ITEM_NOT_FOUND = "Mặt hàng không tồn tại."
MSG_ITEM_IMMUTABLE = "Không đổi được món của kỳ khuyến mãi đã tạo."
MSG_ITEM_NOT_ON_SALE = "Món chưa mở bán, chưa đặt được khuyến mãi."
MSG_RUNNING_UNFAVORABLE = (
    "Kỳ đang chạy chỉ được hạ giá hoặc gia hạn. Muốn đổi khác thì kết thúc kỳ này và tạo kỳ mới."
)
MSG_ALREADY_FINISHED = "Kỳ khuyến mãi đã kết thúc, không sửa được."
MSG_END_REASON_REQUIRED = "Chọn lý do kết thúc sớm."
MSG_END_NOTE_REQUIRED = "Ghi lý do kết thúc sớm."
MSG_END_NOTE_TOO_LONG = "Ghi chú tối đa 200 ký tự."
MSG_END_NOTE_DIGITS = "Không ghi số điện thoại hay số tài khoản vào ghi chú."


@dataclass(frozen=True)
class PromotionMetrics:
    status: str
    list_price: Decimal | None
    discount_amount: Decimal | None
    discount_percent: int | None
    compare_at_price: Decimal | None
    over_half_warning: bool


# --- Nạp dữ liệu & tính giá niêm yết / giá gạch trong bộ nhớ (không N+1) --------------------------------------


def with_pricing_context(queryset):
    """Nạp kèm `item`, `created_by__staff_profile`, các dòng `ItemPrice` và kỳ khuyến mãi khác để dựng danh sách O(1) truy vấn."""
    return queryset.select_related("item", "created_by", "created_by__staff_profile").prefetch_related(
        Prefetch(
            "item__prices",
            queryset=ItemPrice.objects.select_related("price_list").order_by(*EFFECTIVE_ORDER),
            to_attr=PREFETCHED_PRICES_ATTR,
        ),
        Prefetch(
            "item__promotions",
            queryset=ItemPromotion.objects.filter(cancelled_at__isnull=True),
            to_attr=PREFETCHED_PROMOTIONS_ATTR,
        ),
    )


def filter_by_status(queryset, status: str, *, now=None):
    """Lọc `queryset` theo đúng 5 trạng thái của `ItemPromotion.status_at(now)` bằng ngày Việt Nam."""
    current = timezone.now() if now is None else now
    today = timezone.localdate(current)
    if status == ItemPromotion.Status.CANCELLED:
        return queryset.filter(cancelled_at__isnull=False)
    queryset = queryset.filter(cancelled_at__isnull=True)
    if status == ItemPromotion.Status.ENDED_EARLY:
        return queryset.filter(ended_at__isnull=False)
    queryset = queryset.filter(ended_at__isnull=True)
    if status == ItemPromotion.Status.ENDED:
        return queryset.filter(end_date__lt=today)
    if status == ItemPromotion.Status.SCHEDULED:
        return queryset.filter(end_date__gte=today, start_date__gt=today)
    return queryset.filter(start_date__lte=today, end_date__gte=today)


def ordered_item_prices(item) -> list[ItemPrice]:
    """Danh sách `ItemPrice` của `item` theo `EFFECTIVE_ORDER` (ưu tiên bản đã prefetch)."""
    prefetched = getattr(item, PREFETCHED_PRICES_ATTR, None)
    if prefetched is not None:
        return list(prefetched)
    return list(ItemPrice.objects.filter(item=item).select_related("price_list").order_by(*EFFECTIVE_ORDER))


def list_rate_on(prices: list[ItemPrice], on_date: datetime.date) -> Decimal | None:
    """Giá niêm yết hiệu lực tại `on_date` trên danh sách `prices` đã sắp theo `EFFECTIVE_ORDER`."""
    for price in prices:
        if price.valid_from <= on_date and (price.valid_upto is None or price.valid_upto >= on_date):
            return price.rate
    return None


def list_rates_over_range(
    prices: list[ItemPrice], start_date: datetime.date, end_date: datetime.date
) -> list[Decimal | None]:
    """
    Tập giá niêm yết hiệu lực trên mọi đoạn con của `[start_date, end_date]`.
    Xét tại mọi điểm đổi trạng thái (`start_date`, `valid_from`, `valid_upto + 1 ngày`) nên độ phức tạp O(số dòng giá)
    thay vì lặp từng ngày (02b §3.6.1).
    """
    change_points = {start_date}
    for price in prices:
        if start_date < price.valid_from <= end_date:
            change_points.add(price.valid_from)
        if price.valid_upto is not None:
            day_after = price.valid_upto + ONE_DAY
            if start_date < day_after <= end_date:
                change_points.add(day_after)
    return [list_rate_on(prices, day) for day in sorted(change_points)]


def compute_compare_at_price(*, promotion: ItemPromotion, prices=None, other_promotions=None) -> Decimal | None:
    """
    Giá gạch Shop sẽ hiện theo luật 7 ngày (L4, 02b §2.2 bước 5, §3.6):
    `candidate = list_rate_on(start_date - 1)` khi trong `[start_date - PROMOTION_COMPARE_AT_DAYS, start_date - 1]`
    mọi ngày đều có đúng giá niêm yết `candidate` và không giao với kỳ khuyến mãi khác (chưa huỷ).
    """
    window_days = int(settings.PROMOTION_COMPARE_AT_DAYS)
    if window_days <= 0:
        return None
    item_prices = ordered_item_prices(promotion.item) if prices is None else prices
    ref_day = promotion.start_date - ONE_DAY
    window_start = promotion.start_date - datetime.timedelta(days=window_days)
    candidate = list_rate_on(item_prices, ref_day)
    if candidate is None or candidate <= promotion.sale_price:
        return None
    if any(rate != candidate for rate in list_rates_over_range(item_prices, window_start, ref_day)):
        return None

    if other_promotions is None:
        prefetched = getattr(promotion.item, PREFETCHED_PROMOTIONS_ATTR, None)
        candidates = (
            prefetched
            if prefetched is not None
            else list(ItemPromotion.objects.filter(item=promotion.item, cancelled_at__isnull=True))
        )
    else:
        candidates = other_promotions

    for other in candidates:
        if other.cancelled_at is not None:
            continue
        if promotion.pk is not None and other.pk == promotion.pk:
            continue
        other_end = other.effective_end_date()
        if other.start_date <= other_end and other.start_date <= ref_day and other_end >= window_start:
            return None
    return candidate


def compute_promotion_metrics(promotion: ItemPromotion, *, now=None) -> PromotionMetrics:
    """Các chỉ số hiển thị trên ERP (02b §3.6): `status`, `list_price`, `discount_amount`, `discount_percent`, `compare_at_price`, `over_half_warning`."""
    current = timezone.now() if now is None else now
    today = timezone.localdate(current)
    status = promotion.status_at(current)
    prices = ordered_item_prices(promotion.item)
    ref_date = max(promotion.start_date, today)
    list_rate = list_rate_on(prices, ref_date)
    if list_rate is None and today > promotion.end_date:
        list_rate = list_rate_on(prices, promotion.end_date)

    if list_rate is not None and list_rate > ZERO:
        discount_amount = max(ZERO, list_rate - promotion.sale_price)
        discount_percent = int(((discount_amount * HUNDRED) / list_rate).to_integral_value(rounding=ROUND_DOWN))
        over_half_warning = bool(
            discount_amount * HUNDRED > list_rate * Decimal(settings.PROMOTION_WARN_DISCOUNT_PERCENT)
        )
    else:
        discount_amount = None
        discount_percent = None
        over_half_warning = False

    compare_at = compute_compare_at_price(promotion=promotion, prices=prices)
    return PromotionMetrics(
        status=status,
        list_price=list_rate,
        discount_amount=discount_amount,
        discount_percent=discount_percent,
        compare_at_price=compare_at,
        over_half_warning=over_half_warning,
    )


# --- Kiểm dữ liệu đầu vào (02b §3.6.1, §3.6.2) ----------------------------------------------------------------


def _parse_positive_item_id(raw) -> int | None:
    if raw is None or isinstance(raw, (bool, list, dict)):
        return None
    text = str(raw).strip()
    if not text.isdigit():
        return None
    pk = int(text)
    return pk if pk > 0 else None


def _parse_whole_positive_vnd(raw) -> Decimal | None:
    if raw is None or isinstance(raw, (bool, list, dict)):
        return None
    text = str(raw).strip()
    if not text:
        return None
    try:
        value = Decimal(text)
    except InvalidOperation:
        return None
    if not value.is_finite() or value <= ZERO or value != value.to_integral_value() or value >= MAX_MONEY:
        return None
    return value.quantize(CENT)


def _parse_date_value(raw) -> tuple[datetime.date | None, bool]:
    """Trả `(date, is_empty)`."""
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return None, True
    if isinstance(raw, datetime.date) and not isinstance(raw, datetime.datetime):
        return raw, False
    if isinstance(raw, str):
        try:
            return parse_date(raw.strip()), False
        except ValueError:
            return None, False
    return None, False


def _has_overlapping_promotion(*, item: Item, start_date: datetime.date, end_date: datetime.date, exclude_pk=None) -> bool:
    """Chồng với kỳ khác chưa huỷ và chưa kết thúc sớm của cùng mặt hàng (02b §3.6.1, §9 TL-5)."""
    qs = ItemPromotion.objects.filter(
        item=item,
        cancelled_at__isnull=True,
        ended_at__isnull=True,
        start_date__lte=end_date,
        end_date__gte=start_date,
    )
    if exclude_pk is not None:
        qs = qs.exclude(pk=exclude_pk)
    return qs.exists()


def _validate_create_or_scheduled(
    data: dict, *, today: datetime.date, item: Item | None = None, exclude_pk=None
) -> dict:
    """Kiểm đầy đủ theo thứ tự bảng 02b §3.6.1 cho tạo mới, xem trước và sửa kỳ `scheduled`."""
    errors: dict[str, list[str]] = {}

    sale_price = _parse_whole_positive_vnd(data.get("sale_price"))
    if sale_price is None:
        errors["sale_price"] = [MSG_SALE_PRICE_POSITIVE_WHOLE]

    start_date, start_empty = _parse_date_value(data.get("start_date"))
    if start_empty:
        errors["start_date"] = [MSG_START_DATE_REQUIRED]
    elif start_date is None:
        errors["start_date"] = [MSG_START_DATE_INVALID]

    end_date, end_empty = _parse_date_value(data.get("end_date"))
    if end_empty:
        errors["end_date"] = [MSG_END_DATE_REQUIRED]
    elif end_date is None:
        errors["end_date"] = [MSG_END_DATE_INVALID]

    if start_date is not None and end_date is not None and end_date < start_date:
        errors["end_date"] = [MSG_END_DATE_ORDER]
    if start_date is not None and "start_date" not in errors and start_date < today:
        errors["start_date"] = [MSG_START_DATE_FROM_TODAY]

    if item is None:
        raw_item = data.get("item")
        if raw_item is None or (isinstance(raw_item, str) and not raw_item.strip()):
            errors["item"] = [MSG_ITEM_REQUIRED]
        else:
            item_id = _parse_positive_item_id(raw_item)
            item = Item.objects.filter(pk=item_id).first() if item_id is not None else None
            if item is None:
                errors["item"] = [MSG_ITEM_NOT_FOUND]

    if item is not None and "item" not in errors:
        if not item.is_active or item.sale_status == Item.SaleStatus.COMING_SOON:
            errors["item"] = [MSG_ITEM_NOT_ON_SALE]

    dates_valid_order = start_date is not None and end_date is not None and end_date >= start_date
    if item is not None and dates_valid_order:
        prices = ordered_item_prices(item)
        rates = list_rates_over_range(prices, start_date, end_date)
        if "end_date" not in errors and any(rate is None for rate in rates):
            errors["end_date"] = [MSG_END_DATE_MISSING_LIST_PRICE]
        if sale_price is not None and "sale_price" not in errors and any(
            rate is not None and sale_price >= rate for rate in rates
        ):
            errors["sale_price"] = [MSG_SALE_PRICE_BELOW_LIST]
        if "start_date" not in errors and _has_overlapping_promotion(
            item=item, start_date=start_date, end_date=end_date, exclude_pk=exclude_pk
        ):
            errors["start_date"] = [MSG_START_DATE_OVERLAP]

    if errors:
        raise serializers.ValidationError(errors)

    return {
        "item": item,
        "sale_price": sale_price,
        "start_date": start_date,
        "end_date": end_date,
    }


def _validate_running_update(data: dict, *, promotion: ItemPromotion, item: Item, today: datetime.date) -> dict:
    """
    Kiểm sửa kỳ `running` (CR-5-AC11, AC12; 02b §3.6.2):
    chỉ được hạ `sale_price` (vẫn > 0, < giá niêm yết mọi ngày còn lại) hoặc kéo dài `end_date` (đủ giá niêm yết, không chồng kỳ).
    """
    errors: dict[str, list[str]] = {}

    if "item" in data:
        sent_item_id = _parse_positive_item_id(data.get("item"))
        if sent_item_id != promotion.item_id:
            errors["item"] = [MSG_ITEM_IMMUTABLE]

    new_sale_price = promotion.sale_price
    if "sale_price" in data:
        parsed_price = _parse_whole_positive_vnd(data.get("sale_price"))
        if parsed_price is None:
            errors["sale_price"] = [MSG_SALE_PRICE_POSITIVE_WHOLE]
        elif parsed_price > promotion.sale_price:
            errors["sale_price"] = [MSG_RUNNING_UNFAVORABLE]
        else:
            new_sale_price = parsed_price

    if "start_date" in data:
        parsed_start, start_empty = _parse_date_value(data.get("start_date"))
        if start_empty or parsed_start is None:
            errors["start_date"] = [MSG_START_DATE_INVALID]
        elif parsed_start != promotion.start_date:
            errors["start_date"] = [MSG_RUNNING_UNFAVORABLE]

    new_end_date = promotion.end_date
    if "end_date" in data:
        parsed_end, end_empty = _parse_date_value(data.get("end_date"))
        if end_empty:
            errors["end_date"] = [MSG_END_DATE_REQUIRED]
        elif parsed_end is None:
            errors["end_date"] = [MSG_END_DATE_INVALID]
        elif parsed_end < promotion.end_date:
            errors["end_date"] = [MSG_RUNNING_UNFAVORABLE]
        else:
            new_end_date = parsed_end

    if not errors:
        prices = ordered_item_prices(item)
        remaining_start = max(today, promotion.start_date)
        rates = list_rates_over_range(prices, remaining_start, new_end_date)
        if any(rate is None for rate in rates):
            errors["end_date"] = [MSG_END_DATE_MISSING_LIST_PRICE]
        if any(rate is not None and new_sale_price >= rate for rate in rates):
            errors["sale_price"] = [MSG_SALE_PRICE_BELOW_LIST]
        if _has_overlapping_promotion(
            item=item, start_date=promotion.start_date, end_date=new_end_date, exclude_pk=promotion.pk
        ):
            errors["start_date"] = [MSG_START_DATE_OVERLAP]

    if errors:
        raise serializers.ValidationError(errors)

    return {
        "sale_price": new_sale_price,
        "start_date": promotion.start_date,
        "end_date": new_end_date,
    }


def _format_audit_field(field_name: str, value):
    if field_name == "sale_price":
        return money_str(value)
    if isinstance(value, datetime.date):
        return value.isoformat()
    return value


# --- Các thao tác nghiệp vụ ERP -------------------------------------------------------------------------------


def preview_promotion(*, actor, data: dict, now=None) -> ItemPromotion:
    """Xem trước kỳ khuyến mãi khi gõ giá (02b §3.6): cùng kiểm như tạo mới, không ghi DB, không ghi AuditLog."""
    reject_protected_fields(data, locked=LOCKED_FIELDS, actor=ACTOR_FIELDS)
    current = timezone.now() if now is None else now
    clean = _validate_create_or_scheduled(data, today=timezone.localdate(current))
    return ItemPromotion(
        item=clean["item"],
        sale_price=clean["sale_price"],
        start_date=clean["start_date"],
        end_date=clean["end_date"],
        created_by=actor,
    )


@transaction.atomic
def create_promotion(*, actor, data: dict, now=None) -> ItemPromotion:
    """Tạo kỳ khuyến mãi mới (CR-5-AC1…AC10, AC22; BR-DM-37/39/44). Khoá dòng `Item` trước khi kiểm chồng kỳ."""
    reject_protected_fields(data, locked=LOCKED_FIELDS, actor=ACTOR_FIELDS)
    current = timezone.now() if now is None else now
    item_id = _parse_positive_item_id(data.get("item"))
    locked_item = Item.objects.select_for_update().filter(pk=item_id).first() if item_id is not None else None
    clean = _validate_create_or_scheduled(
        data,
        today=timezone.localdate(current),
        item=locked_item,
    )
    item = clean["item"]
    promotion = ItemPromotion.objects.create(
        item=item,
        sale_price=clean["sale_price"],
        start_date=clean["start_date"],
        end_date=clean["end_date"],
        created_by=actor,
    )
    record_audit(
        "create_itempromotion",
        actor=actor,
        obj=promotion,
        changes={
            "item_code": item.code,
            "sale_price": money_str(promotion.sale_price),
            "start_date": promotion.start_date.isoformat(),
            "end_date": promotion.end_date.isoformat(),
        },
    )
    return promotion


@transaction.atomic
def update_promotion(*, promotion: ItemPromotion, actor, data: dict, now=None) -> ItemPromotion:
    """Sửa kỳ khuyến mãi (`scheduled` hoặc `running`, CR-5-AC11…AC13; BR-DM-44; 02b §3.6.2)."""
    reject_protected_fields(data, locked=LOCKED_FIELDS, actor=ACTOR_FIELDS)
    current = timezone.now() if now is None else now
    today = timezone.localdate(current)

    locked_item = Item.objects.select_for_update().get(pk=promotion.item_id)
    promotion = ItemPromotion.objects.select_for_update().get(pk=promotion.pk)
    promotion.item = locked_item

    current_status = promotion.status_at(current)
    if current_status in (
        ItemPromotion.Status.ENDED,
        ItemPromotion.Status.ENDED_EARLY,
        ItemPromotion.Status.CANCELLED,
    ):
        raise BusinessError(MSG_ALREADY_FINISHED, code="BR-DM-44")

    if current_status == ItemPromotion.Status.SCHEDULED:
        if "item" in data and _parse_positive_item_id(data.get("item")) != promotion.item_id:
            raise serializers.ValidationError({"item": [MSG_ITEM_IMMUTABLE]})
        merged = {
            "sale_price": data["sale_price"] if "sale_price" in data else money_str(promotion.sale_price),
            "start_date": data["start_date"] if "start_date" in data else promotion.start_date,
            "end_date": data["end_date"] if "end_date" in data else promotion.end_date,
        }
        clean = _validate_create_or_scheduled(
            merged,
            today=today,
            item=locked_item,
            exclude_pk=promotion.pk,
        )
    else:
        clean = _validate_running_update(data, promotion=promotion, item=locked_item, today=today)

    diff = {}
    changed_fields = []
    for field_name in ("sale_price", "start_date", "end_date"):
        old_val = getattr(promotion, field_name)
        new_val = clean[field_name]
        if new_val != old_val:
            diff[field_name] = {
                "from": _format_audit_field(field_name, old_val),
                "to": _format_audit_field(field_name, new_val),
            }
            setattr(promotion, field_name, new_val)
            changed_fields.append(field_name)

    if changed_fields:
        promotion.save(update_fields=changed_fields)
        record_audit("update_itempromotion", actor=actor, obj=promotion, changes=diff)
    return promotion


@transaction.atomic
def end_promotion(
    *, promotion: ItemPromotion, actor, end_reason=None, end_reason_note="", now=None
) -> ItemPromotion:
    """Kết thúc sớm kỳ đang chạy (CR-5-AC14, AC15, L7; BR-DM-37/44; 02b §3.6.2)."""
    current = timezone.now() if now is None else now
    locked_item = Item.objects.select_for_update().get(pk=promotion.item_id)
    promotion = ItemPromotion.objects.select_for_update().get(pk=promotion.pk)
    promotion.item = locked_item

    current_status = promotion.status_at(current)
    if current_status in (
        ItemPromotion.Status.ENDED,
        ItemPromotion.Status.ENDED_EARLY,
        ItemPromotion.Status.CANCELLED,
    ):
        raise BusinessError(MSG_ALREADY_FINISHED, code="BR-DM-44")
    if current_status != ItemPromotion.Status.RUNNING:
        raise BusinessError("Chỉ kết thúc sớm được kỳ khuyến mãi đang chạy.", code="BR-DM-44")

    end_reason_code = end_reason.strip() if isinstance(end_reason, str) else ""
    errors: dict[str, list[str]] = {}
    if end_reason_code not in ItemPromotion.EndReason.values:
        errors["end_reason"] = [MSG_END_REASON_REQUIRED]

    if end_reason_note is not None and not isinstance(end_reason_note, str):
        errors["end_reason_note"] = [MSG_END_NOTE_REQUIRED]
        trimmed_note = ""
    else:
        trimmed_note = (end_reason_note or "").strip()
        if end_reason_code == ItemPromotion.EndReason.OTHER and not trimmed_note:
            errors["end_reason_note"] = [MSG_END_NOTE_REQUIRED]
        elif len(trimmed_note) > NOTE_MAX_LENGTH:
            errors["end_reason_note"] = [MSG_END_NOTE_TOO_LONG]
        elif has_long_digit_run(trimmed_note):
            errors["end_reason_note"] = [MSG_END_NOTE_DIGITS]

    if errors:
        raise serializers.ValidationError(errors)

    promotion.ended_at = current
    promotion.end_reason = end_reason_code
    promotion.end_reason_note = trimmed_note
    promotion.save(update_fields=["ended_at", "end_reason", "end_reason_note"])
    record_audit(
        "end_itempromotion",
        actor=actor,
        obj=promotion,
        changes={
            "status": {"from": ItemPromotion.Status.RUNNING, "to": ItemPromotion.Status.ENDED_EARLY},
            "ended_at": {"from": None, "to": iso_utc(current)},
            "end_reason": {"from": None, "to": end_reason_code},
            "note_marker": note_marker(end_reason_note),
        },
        note=note_marker(end_reason_note),
    )
    return promotion


@transaction.atomic
def cancel_promotion(*, promotion: ItemPromotion, actor, now=None) -> ItemPromotion:
    """Huỷ kỳ sắp chạy (CR-5-AC13; BR-DM-39/44; bất biến 3: bản ghi vẫn giữ lại)."""
    current = timezone.now() if now is None else now
    locked_item = Item.objects.select_for_update().get(pk=promotion.item_id)
    promotion = ItemPromotion.objects.select_for_update().get(pk=promotion.pk)
    promotion.item = locked_item

    current_status = promotion.status_at(current)
    if current_status in (
        ItemPromotion.Status.ENDED,
        ItemPromotion.Status.ENDED_EARLY,
        ItemPromotion.Status.CANCELLED,
    ):
        raise BusinessError(MSG_ALREADY_FINISHED, code="BR-DM-44")
    if current_status != ItemPromotion.Status.SCHEDULED:
        raise BusinessError(
            "Kỳ khuyến mãi đang chạy không huỷ được. Hãy dùng Kết thúc khuyến mãi.",
            code="BR-DM-44",
        )

    promotion.cancelled_at = current
    promotion.save(update_fields=["cancelled_at"])
    record_audit(
        "cancel_itempromotion",
        actor=actor,
        obj=promotion,
        changes={
            "status": {"from": ItemPromotion.Status.SCHEDULED, "to": ItemPromotion.Status.CANCELLED},
            "cancelled_at": {"from": None, "to": iso_utc(current)},
        },
    )
    return promotion
