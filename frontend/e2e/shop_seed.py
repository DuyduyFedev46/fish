"""
Dữ liệu giả bổ sung cho e2e Shop (chạy bằng `manage.py shell < frontend/e2e/shop_seed.py`, sau `seed_demo` và `seed_qa`).
Do run_shop_e2e.py gọi, không chạy tay trên DB thật. Idempotent. SHOP-7-01, CR-2, CR-4.

Dựng cây danh mục 2 cấp (02c lô A-SHOP) và 2 kỳ khuyến mãi Hot deal (02c lô C-SHOP, phương án B điều phối duyệt):
- Tươi sống (thứ tự 1, có mô tả mục) › Combo (1), Cá (2), Hải sản (3)
- Cấp đông (thứ tự 2): CA-HOI-NU
- Ngâm tương (thứ tự 3, có mô tả mục CR-11-AC2): HU-CA-HOI (Sắp có, đơn vị hũ) và HU-GHE-NGAM (Đang bán, 195.000 đ/hũ), cùng 2 món thành phẩm SIMPLE không có giá niêm yết (ẩn trên Shop, CR-10-AC5).
- Nhóm cũ (Tôm, Mực và bạch tuộc, Ghẹ): để rỗng cho ca link cũ `/shop/?group=tom` (CR-2-AC6) và ẩn nhóm rỗng (CR-2-AC5).
- Kỳ khuyến mãi Hot deal:
  + `GHE-XANH`: giá niêm yết 310.000 giữ nguyên ≥ 7 ngày, khuyến mãi 248.000 (−20%, có giá gạch).
  + `TOM-SU-1`: đổi giá niêm yết 4 ngày trước (400.000 → 420.000), khuyến mãi 357.000 (không giá gạch, CR-7-AC4; hết hàng nên xếp cuối, CR-7-AC11).
  + `CA-THU` giữ nguyên giá niêm yết 165.000 trong seed chung để không ảnh hưởng các suite khác; ca khuyến mãi `CA-THU` tạo kỳ riêng trong từng bài test.
Tồn: CA-THU, CA-HOI-NU, GHE-XANH, BACH-TUOC còn nhiều; MUC-ONG sắp hết (2 kg); TOM-SU-1 hết;
2 combo (COMBO-BEP-NHA còn nhiều, COMBO-TOM-MUC hết vì tôm sú hết). Chỉ dùng dữ liệu giả.
"""
from datetime import timedelta
from decimal import Decimal as D

from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.catalog.models import Item, ItemGroup, ItemPrice, ItemPromotion, PriceList
from apps.catalog.models.items import BundleLine
from apps.inventory.models import Batch

Item.objects.filter(code__startswith="QA-").update(is_active=False)

# Đơn giữ chỗ của seed_demo/seed_qa hết hạn dần theo đồng hồ; kéo hạn ra 7 ngày để tồn "sắp hết/hết" không đổi trong lúc chạy e2e.
from apps.sales.models import SalesOrder
SalesOrder.objects.filter(status=SalesOrder.Status.BOOKED).update(booked_expires_at=timezone.now() + timedelta(days=7))

group_fields = {f.name for f in ItemGroup._meta.get_fields()}


def upsert_group(name, *, parent=None, sort_order=0, description=""):
    g, _ = ItemGroup.objects.get_or_create(name=name)
    g.parent = parent
    if "sort_order" in group_fields:
        g.sort_order = sort_order
    if "description" in group_fields:
        g.description = description
    g.save()
    return g


fresh_group = upsert_group(
    "Tươi sống",
    parent=None,
    sort_order=1,
    description="Hải sản tươi, chưa cấp đông, giữ lạnh từ lúc về vựa tới khi giao.",
)
frozen_group = upsert_group("Cấp đông", parent=None, sort_order=2, description="")
marinated_group = upsert_group(
    "Ngâm tương",
    parent=None,
    sort_order=3,
    description="Các món ngâm tương do Cá Về tự làm sẽ mở bán sớm. Hiện chưa nhận đặt.",
)

combo_group = upsert_group("Combo", parent=fresh_group, sort_order=1, description="")
fish_group = upsert_group("Cá", parent=fresh_group, sort_order=2, description="")
seafood_group = upsert_group("Hải sản", parent=fresh_group, sort_order=3, description="")

# Giữ các nhóm cũ rỗng để kiểm tra link cũ (CR-2-AC6) và ẩn nhóm rỗng trên Shop (CR-2-AC5).
for legacy_name in ("Tôm", "Mực và bạch tuộc", "Ghẹ"):
    upsert_group(legacy_name, parent=None, sort_order=0, description="")

Item.objects.filter(code="CA-THU").update(item_group=fish_group)
Item.objects.filter(code__in=["TOM-SU-1", "MUC-ONG", "BACH-TUOC", "GHE-XANH"]).update(item_group=seafood_group)
Item.objects.filter(code="CA-HOI-NU").update(item_group=frozen_group)

# Tồn: CA-THU, CA-HOI-NU, GHE-XANH, BACH-TUOC còn nhiều; MUC-ONG sắp hết (2 kg bán được); TOM-SU-1 hết.
for batch in Batch.objects.filter(batch_id__in=["LO-0907", "LO-0903"]):
    batch.status = Batch.Status.SELLING
    if batch.batch_id == "LO-0907":
        batch.qty_available = batch.qty_reserved + D("2")
    else:
        batch.qty_available = batch.qty_reserved
        batch.status = Batch.Status.SOLD_OUT
    batch.save()

price_list = PriceList.objects.filter(is_default=True).first() or PriceList.objects.first()
today = timezone.localdate()


def make_combo(code, name, parts, price):
    combo, _ = Item.objects.get_or_create(
        code=code,
        defaults=dict(
            name=name,
            item_group=combo_group,
            item_type=Item.ItemType.BUNDLE,
            shelf_life_in_days=10,
            is_active=True,
        ),
    )
    if combo.item_group_id != combo_group.id or not combo.is_active:
        combo.item_group = combo_group
        combo.is_active = True
        combo.save(update_fields=["item_group", "is_active"])
    for comp_code, qty in parts:
        BundleLine.objects.get_or_create(
            bundle=combo,
            component=Item.objects.get(code=comp_code),
            defaults={"qty_per_bundle": D(qty)},
        )
    if not ItemPrice.objects.filter(price_list=price_list, item=combo).exists():
        ItemPrice.objects.create(price_list=price_list, item=combo, rate=D(price), valid_from=today - timedelta(days=30))
    return combo


make_combo("COMBO-BEP-NHA", "Combo bếp nhà", [("CA-THU", "1"), ("GHE-XANH", "0.5"), ("BACH-TUOC", "0.5")], 450000)
make_combo("COMBO-TOM-MUC", "Combo tôm mực", [("TOM-SU-1", "1"), ("MUC-ONG", "0.5")], 520000)

Item.objects.filter(code="CA-THU").update(
    short_note="Thịt chắc, ít xương",
    description="Cá thu cấp đông theo lô, phi lê sẵn. Dùng kho tộ, chiên hoặc hấp gừng.",
    spec="Cắt khúc dày 3 cm, đóng túi hút chân không",
    storage="Giữ ngăn đá, rã đông ngăn mát trước khi nấu",
    origin="Cảng cá Phan Thiết",
)
Item.objects.filter(code="MUC-ONG").update(short_note="Mực ống làm sạch")

# ---- Lô C-SHOP (CR-7, phương án B): 2 kỳ khuyến mãi Hot deal trên GHE-XANH (đủ 7 ngày giá cũ) và TOM-SU-1 (đổi giá 4 ngày trước) ----
owner_user = (
    get_user_model().objects.filter(username="qa_owner").first()
    or get_user_model().objects.filter(is_superuser=True).first()
)

# CA-THU không có kỳ khuyến mãi trong seed chung (kết thúc sớm nếu lần chạy trước còn sót).
ItemPromotion.objects.filter(
    item__code="CA-THU",
    ended_at__isnull=True,
    cancelled_at__isnull=True,
).update(
    ended_at=timezone.now(),
    end_reason=ItemPromotion.EndReason.OTHER,
    end_reason_note="Dọn kỳ thử trong seed",
)

# GHE-XANH: giá niêm yết 310.000 hiệu lực từ today - 30 ngày (không đổi ≥ 7 ngày) -> có giá gạch 310.000, −20%.
crab_item = Item.objects.get(code="GHE-XANH")
crab_prices = list(ItemPrice.objects.filter(price_list=price_list, item=crab_item).order_by("valid_from", "id"))
if not crab_prices:
    ItemPrice.objects.create(
        price_list=price_list,
        item=crab_item,
        rate=D("310000"),
        valid_from=today - timedelta(days=30),
        valid_upto=None,
    )
else:
    primary_crab = crab_prices[0]
    primary_crab.rate = D("310000")
    primary_crab.valid_from = today - timedelta(days=30)
    primary_crab.valid_upto = None
    primary_crab.save()

# TOM-SU-1: đổi giá niêm yết 4 ngày trước (400.000 từ today-30..today-5, 420.000 từ today-4) -> không đủ 7 ngày giá cũ (CR-7-AC4).
shrimp_item = Item.objects.get(code="TOM-SU-1")
shrimp_old_start = today - timedelta(days=30)
shrimp_old_end = today - timedelta(days=5)
shrimp_new_start = today - timedelta(days=4)
existing_shrimp_prices = list(ItemPrice.objects.filter(price_list=price_list, item=shrimp_item).order_by("valid_from", "id"))
if len(existing_shrimp_prices) == 1:
    first_price = existing_shrimp_prices[0]
    first_price.rate = D("400000")
    first_price.valid_from = shrimp_old_start
    first_price.valid_upto = shrimp_old_end
    first_price.save()
    ItemPrice.objects.create(
        price_list=price_list,
        item=shrimp_item,
        rate=D("420000"),
        valid_from=shrimp_new_start,
        valid_upto=None,
    )
elif len(existing_shrimp_prices) >= 2:
    first_price, second_price = existing_shrimp_prices[0], existing_shrimp_prices[-1]
    first_price.rate = D("400000")
    first_price.valid_from = shrimp_old_start
    first_price.valid_upto = shrimp_old_end
    first_price.save()
    second_price.rate = D("420000")
    second_price.valid_from = shrimp_new_start
    second_price.valid_upto = None
    second_price.save()
else:
    ItemPrice.objects.create(
        price_list=price_list,
        item=shrimp_item,
        rate=D("400000"),
        valid_from=shrimp_old_start,
        valid_upto=shrimp_old_end,
    )
    ItemPrice.objects.create(
        price_list=price_list,
        item=shrimp_item,
        rate=D("420000"),
        valid_from=shrimp_new_start,
        valid_upto=None,
    )


def ensure_seed_promotion(target_item, *, sale_price, end_days_ahead):
    active_promo = (
        ItemPromotion.objects.filter(
            item=target_item,
            cancelled_at__isnull=True,
            ended_at__isnull=True,
            start_date__lte=today,
            end_date__gte=today,
        )
        .order_by("-start_date", "-id")
        .first()
    )
    if active_promo is not None:
        active_promo.sale_price = D(sale_price)
        active_promo.start_date = today
        active_promo.end_date = today + timedelta(days=end_days_ahead)
        active_promo.save(update_fields=["sale_price", "start_date", "end_date"])
        return active_promo
    return ItemPromotion.objects.create(
        item=target_item,
        sale_price=D(sale_price),
        start_date=today,
        end_date=today + timedelta(days=end_days_ahead),
        created_by=owner_user,
    )


ensure_seed_promotion(crab_item, sale_price="248000", end_days_ahead=2)
ensure_seed_promotion(shrimp_item, sale_price="357000", end_days_ahead=1)

# ---- Lô D-SHOP (CR-10, CR-11): thành phẩm SIMPLE không giá niêm yết + hũ "Sắp có" (HU-CA-HOI) + hũ đang bán (HU-GHE-NGAM) ----
item_fields = {f.name for f in Item._meta.get_fields()}


def upsert_marinated_component(code, name):
    comp, _ = Item.objects.get_or_create(
        code=code,
        defaults=dict(
            name=name,
            item_group=marinated_group,
            item_type=Item.ItemType.SIMPLE,
            shelf_life_in_days=7,
            is_active=True,
        ),
    )
    comp.name = name
    comp.item_group = marinated_group
    comp.item_type = Item.ItemType.SIMPLE
    comp.is_active = True
    if "sale_status" in item_fields:
        comp.sale_status = Item.SaleStatus.ON_SALE
    if "display_unit" in item_fields:
        comp.display_unit = ""
    comp.save()
    # CR-10-AC5: thành phẩm SIMPLE không có giá niêm yết -> không hiện riêng trên Shop.
    ItemPrice.objects.filter(item=comp).delete()
    return comp


salmon_comp = upsert_marinated_component("CA-HOI-NGAM-TP", "Cá hồi ngâm tương thành phẩm")
crab_comp = upsert_marinated_component("GHE-NGAM-TP", "Ghẹ ngâm tương thành phẩm")

sample_batch = Batch.objects.filter(status=Batch.Status.SELLING).first() or Batch.objects.first()
if sample_batch is not None:
    Batch.objects.update_or_create(
        batch_id="LO-GHE-NGAM-01",
        defaults=dict(
            item=crab_comp,
            supplier=sample_batch.supplier,
            warehouse=sample_batch.warehouse,
            received_date=today - timedelta(days=1),
            expiry_date=today + timedelta(days=7),
            qty_received=D("12"),
            qty_available=D("12"),
            qty_reserved=D("0"),
            purchase_rate=D("120000"),
            landed_unit_cost=D("125000"),
            status=Batch.Status.SELLING,
        ),
    )


def upsert_jar_bundle(
    code,
    name,
    component,
    *,
    sale_status,
    price_rate=None,
    self_declaration_no="",
    self_declaration_date=None,
    short_note="",
    spec="",
    storage="",
    origin="",
    description="",
):
    jar, _ = Item.objects.get_or_create(
        code=code,
        defaults=dict(
            name=name,
            item_group=marinated_group,
            item_type=Item.ItemType.BUNDLE,
            shelf_life_in_days=7,
            is_active=True,
        ),
    )
    jar.name = name
    jar.item_group = marinated_group
    jar.item_type = Item.ItemType.BUNDLE
    jar.is_active = True
    jar.short_note = short_note
    jar.spec = spec
    jar.storage = storage
    jar.origin = origin
    jar.description = description
    if "display_unit" in item_fields:
        jar.display_unit = "hũ"
    if "sale_status" in item_fields:
        jar.sale_status = sale_status
    if "self_declaration_no" in item_fields:
        jar.self_declaration_no = self_declaration_no
    if "self_declaration_date" in item_fields:
        jar.self_declaration_date = self_declaration_date
    jar.save()
    BundleLine.objects.update_or_create(
        bundle=jar,
        component=component,
        defaults={"qty_per_bundle": D("0.5")},
    )
    if price_rate is None:
        ItemPrice.objects.filter(item=jar).delete()
    else:
        existing_jar_prices = list(ItemPrice.objects.filter(price_list=price_list, item=jar).order_by("valid_from", "id"))
        if not existing_jar_prices:
            ItemPrice.objects.create(
                price_list=price_list,
                item=jar,
                rate=D(price_rate),
                valid_from=today - timedelta(days=30),
                valid_upto=None,
            )
        else:
            p0 = existing_jar_prices[0]
            p0.rate = D(price_rate)
            p0.valid_from = today - timedelta(days=30)
            p0.valid_upto = None
            p0.save()
    return jar


upsert_jar_bundle(
    "HU-CA-HOI",
    "Hũ cá hồi ngâm tương 500 g",
    salmon_comp,
    sale_status=Item.SaleStatus.COMING_SOON,
    price_rate=None,
    short_note="Hũ thuỷ tinh 500 g",
    spec="Hũ 500 g",
    storage="Giữ ngăn mát tủ lạnh",
    origin="Chế biến tại bếp Cá Về",
    description="Cá hồi cắt lát ngâm nước tương nấu chín để nguội.",
)

upsert_jar_bundle(
    "HU-GHE-NGAM",
    "Hũ ghẹ ngâm tương 500 g",
    crab_comp,
    sale_status=Item.SaleStatus.ON_SALE,
    price_rate="195000",
    self_declaration_no="01/CAVE/2026",
    self_declaration_date=today - timedelta(days=10),
    short_note="Hũ thuỷ tinh 500 g",
    spec="Hũ 500 g",
    storage="Giữ ngăn mát tủ lạnh, dùng trong 5 ngày",
    origin="Ghẹ xanh Phan Thiết, chế biến tại bếp Cá Về",
    description="Ghẹ xanh sơ chế kỹ, ngâm nước tương nấu chín để nguội.",
)

print("shop_seed ok:", {i.code: i.item_group.slug for i in Item.objects.filter(is_active=True)})
