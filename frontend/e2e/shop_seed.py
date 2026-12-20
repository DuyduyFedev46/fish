"""
Dữ liệu giả bổ sung cho e2e Shop (chạy bằng `manage.py shell < frontend/e2e/shop_seed.py`, sau `seed_demo` và `seed_qa`).
Do run_shop_e2e.py gọi, không chạy tay trên DB thật. Idempotent. SHOP-7-01, CR-2, CR-4.

Dựng cây danh mục 2 cấp (02c lô A-SHOP):
- Tươi sống (thứ tự 1, có mô tả mục) › Combo (1), Cá (2), Hải sản (3)
- Cấp đông (thứ tự 2): CA-HOI-NU
- Ngâm tương (thứ tự 3): rỗng ở lô A (CR-2-AC5; lô D thêm hũ mẫu)
- Nhóm cũ (Tôm, Mực và bạch tuộc, Ghẹ): để rỗng cho ca link cũ `/shop/?group=tom` (CR-2-AC6).
Tồn: CA-THU, CA-HOI-NU, GHE-XANH, BACH-TUOC còn nhiều; MUC-ONG sắp hết (2 kg); TOM-SU-1 hết;
2 combo (COMBO-BEP-NHA còn nhiều, COMBO-TOM-MUC hết vì tôm sú hết). Chỉ dùng dữ liệu giả.
"""
from datetime import timedelta
from decimal import Decimal as D

from django.utils import timezone

from apps.catalog.models import Item, ItemGroup, ItemPrice, PriceList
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
marinated_group = upsert_group("Ngâm tương", parent=None, sort_order=3, description="")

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
print("shop_seed ok:", {i.code: i.item_group.slug for i in Item.objects.filter(is_active=True)})
