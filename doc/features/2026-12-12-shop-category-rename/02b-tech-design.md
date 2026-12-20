# Đổi tên và chia lại danh mục Shop (Hot deal, Tươi sống, Cấp đông, Ngâm tương) — Thiết kế kỹ thuật

```mermaid
flowchart TD
  A["Thêm cột mới vào kho dữ liệu, chỉ thêm, không đổi cột cũ"] --> B["Lộc dựng cây mục và câu mô tả trong ERP"]
  A --> C["Lộc đặt kỳ giá khuyến mãi trong ERP"]
  C --> W["Chỉ người xem được giá vốn thấy cảnh báo bán lỗ"]
  B --> D["Một hàm tính giá bán hôm nay cho Shop, giỏ và đơn"]
  C --> D
  D --> E["Shop: mục Hot deal, giá gạch, phần trăm giảm, ngày kết thúc"]
  D --> F["Đặt hàng: giá vừa đổi thì báo, không tạo đơn ngầm"]
  F --> G["Mã giảm giá cắt bớt để tổng giảm không quá nửa giá niêm yết"]
  D --> H["Món Sắp có: không giá, máy chủ chặn đặt"]
  H --> I["Hũ ngâm tương bán theo hũ"]
  E --> J["Lên staging theo thứ tự: máy chủ trước, Shop sau"]
  G --> J
  I --> J
  J --> K{"Duy duyệt lên thật?"}
  K -- "duyệt" --> L["Lên production, Lộc dựng cây và món thật"]
```

> Tech Lead · 2026-12-21 (viết lại toàn bộ bản 12/12) · Trạng thái: **ĐÃ DUYỆT** (Duy 20/12 tối: "đêm nay anh duyệt hết", không có
> điểm dừng; câu kỹ thuật 🔴 đã chọn phương án an toàn, ghi ở §9)
> Nguồn: `01-analysis.md` ĐÃ DUYỆT, `02-stories.md` ĐÃ DUYỆT (CR-1…CR-13), `05-phap-ly.md`, `doc/decisions.md` mục 2026-12-20.
> Bản 12/12 (nhãn Hot deal bật tay, field `is_hot_deal`, `hot_deal_until`) **bỏ hẳn**. Contract ở §3 **thay**
> `doc/features/2026-10-06-shop-giao-dien-moi/02b-tech-design.md` §3.1–3.3 cho `GET /api/shop/catalog/`, `POST /api/shop/orders/`,
> `POST /api/shop/vouchers/check/`: **chỉ thêm khoá**, không bỏ, không đổi kiểu khoá cũ (trừ `price` nay là giá bán hôm nay, §2.2).

## 0. Hiện trạng đã đọc (file:dòng)

| Chỗ | Hiện trạng | Hệ quả cho thiết kế |
|---|---|---|
| `backend/apps/catalog/models/items.py:12-44` | `ItemGroup` có `name` unique, `parent` (PROTECT, `related_name="children"`), `slug`; `ordering = ["name"]`; chưa có thứ tự, mô tả | Thêm `sort_order`, `description` (§4) |
| `backend/apps/catalog/models/items.py:47-90` | `Item` có `item_type` SIMPLE/BUNDLE, `is_active`, 5 ô chữ công khai; không có trạng thái bán, đơn vị hiển thị | Thêm `sale_status`, `display_unit`, 2 ô bản tự công bố (§4) |
| `backend/apps/catalog/models/pricing.py:28-74` | `ItemPrice` (`rate` 14,2, `valid_from`, `valid_upto`), `PricingRule` 1 tầng | Không đổi; kỳ khuyến mãi là model riêng (PA-A, N4) |
| `backend/apps/catalog/pricing/services.py:26-44` | `current_item_price` / `effective_price(item, on_date)` theo `EFFECTIVE_ORDER` (bảng mặc định trước) | Giữ nguyên, là **giá niêm yết**. Hàm mới "giá bán hôm nay" gọi nó (§2) |
| `backend/apps/sales/orders/services.py:62-78, 284-289` | Đơn tự tính giá bằng `_effective_price` riêng (trùng logic, ném lỗi khi thiếu giá) | Thay bằng hàm chung (§2), xoá bản trùng |
| `backend/apps/sales/orders/services.py:223, 260, 315, 347` | `listed_price(item, today)` quyết "món còn bán" ở trần đơn, hết hàng, báo giá giỏ, kiểm mã | Đổi sang hàm chung: món "Sắp có" thành "không còn bán" ở **mọi** đường (§7) |
| `backend/apps/sales/orders/services.py:403-534` | Thứ tự: số lượng → đồng ý chính sách → trần đơn → kiểm mã nhanh → (atomic) hết hàng → tạo đơn → dòng `rate` → PricingRule hoặc mã | Chèn bước so giá (`PRICE_CHANGED`) sau kiểm mã nhanh, trước hết hàng; chèn trần tổng 50% (§5, §6) |
| `backend/apps/sales/models/orders.py:113-150` | `SalesOrderLine.rate` là ảnh chụp giá lúc đặt, `bundle_snapshot` JSON | `rate` = giá bán hôm nay (giá khuyến mãi); thêm `list_rate` nullable (§4) |
| `backend/apps/reports/services.py:26-51` | Lãi lỗ lô: đơn không mã = `qty × rate`; đơn có mã `USED` = `amount` chia theo kg | Không sửa: `rate` đã là giá khuyến mãi nên CR-8-AC8 đúng tự nhiên; chỉ thêm test |
| `backend/apps/catalog/vouchers/services.py:99-137` | `compute_discount` trần riêng mã 50% (`VOUCHER_MAX_PERCENT`, `config/settings.py:429`); `evaluate_voucher` so với PricingRule | Giữ; trần **tổng** đơn là bước sau, ở `sales/orders` (§6) |
| `backend/apps/catalog/vouchers/shop_api.py:40-81` | Kiểm mã dùng `quote_cart` cùng hàm với tạo đơn | Thêm khoá `cap_applied`, số đã cắt (§3.4) |
| `backend/apps/catalog/items/shop_api.py:30-74` | `groups` phẳng sắp theo tên (`:49-56`); chỉ món `is_active` có giá; `price = effective_price` | Viết lại dựng cây; giá theo hàm chung; thêm món "Sắp có" (§3.1) |
| `backend/apps/catalog/items/services.py:60-62` | `sale_unit`: BUNDLE → "combo", còn lại "kg" | Đọc `display_unit` của combo (§7.2) |
| `backend/apps/catalog/items/serializers.py:33-80` | `ItemGroupSerializer` fields tường minh 6 khoá; chặn vòng N13-3 (`:63-75`) | Thêm khoá, luật 2 cấp, chữ công khai (§3.5) |
| `backend/apps/catalog/items/api.py:15-27, 36-43` | `ItemGroupViewSet.perform_update` chỉ ghi AuditLog khi đổi slug; `ItemViewSet.perform_update` ghi tên trường | Mở rộng (§3.5, §7.3) |
| `backend/apps/catalog/items/public_text.py:27-38` | `public_text_error` chặn SĐT, giá, mã lô, nguồn nhập | Thêm hàm kiểm chữ cấm L9 và chữ công dụng (§8 R7) |
| `backend/apps/accounts/capabilities/registry.py:86-93` | Năng lực `set_price` gồm `add/change_itemprice`, `add/change_pricingrule`, **`owner_only=True`** | Thêm `add/change_itempromotion` vào `set_price`. `owner_only` nghĩa là **không uỷ được** (`capabilities/services.py:337`) → §9 TL-1 |
| `backend/apps/accounts/capabilities/registry.py:95` | `view_cost` = `inventory.view_costprice` | Điều kiện có khoá `below_cost_warning` (§3.6) |
| `backend/apps/common/api.py:36-66` | `BusinessModelPermissions`: GET cần `view_*`, POST `add_*`, PATCH `change_*`; method không có handler → 405 | Dùng cho API kỳ khuyến mãi; action riêng dùng `required_perms` |
| `backend/apps/sales/orders/api.py:117` | `SalesOrderViewSet` là `ReadOnlyModelViewSet`: ERP **không có** đường tạo đơn | CR-11-AC4 phần "đơn ERP": chặn nằm trong `create_order` (đường duy nhất), test 405 |
| `backend/apps/sales/orders/shop_payload.py:27-29` | Dòng đơn Shop trả `unit = sale_unit(line.item)` (đọc món hiện tại) | Đọc đơn vị đã chụp trong `bundle_snapshot` (§7.2) |
| `backend/config/api_urls.py:73-80, 158-164` | Router `catalog/*`, route Shop | Thêm `catalog/item-promotions` (§3.6) |
| `frontend/lib/types.ts:8, 25-48` | `SaleUnit = "kg" \| "combo"`; `CatalogGroup` 3 khoá; `CatalogItem` 11 khoá | Mở rộng kiểu (§3.1) |
| `frontend/components/catalog/PriceTag.tsx:6-15` | Đã có prop `previousAmount` vẽ giá cũ gạch ngang | Dùng lại cho giá gạch |
| `frontend/lib/format.ts:29-33` | `formatPriceVnd(null)` trả "—" | Shop cũ gặp `price: null` không vỡ (§10) |
| `frontend/features/cart/reconcile.ts:52-80` | Giỏ đã so giá với catalog và đánh dấu `price-changed` | Dùng lại cho CR-8 phía giỏ |
| `frontend/features/catalog/catalogView.ts:16, 36-45` | `?type=combo` lọc theo BUNDLE; ảnh đại diện "combo" lấy BUNDLE hoặc nhóm `combo` | Bỏ, lọc theo nhóm (CR-4) |

Repo backend **không có** hàm `today_in_vietnam()`; mọi chỗ dùng `timezone.localdate()` với `TIME_ZONE = "Asia/Ho_Chi_Minh"`
(`backend/config/settings.py:135`). Thiết kế dùng `timezone.localdate()` / `timezone.localtime()`, không thêm hàm mới.

## 1. Kiến trúc

```
ERP Nhóm hàng ──PATCH /api/catalog/item-groups/<id>/──► ItemGroupSerializer (2 cấp, chữ công khai, "Hot deal") ─► AuditLog
ERP Món ── mục "Giá khuyến mãi" ──► /api/catalog/item-promotions/ (preview, create, patch, end, cancel) ─► promotions.services ─► AuditLog
                                                                     └─ below_cost_warning: chỉ khi có inventory.view_costprice
                         ┌──────────────── apps/catalog/pricing/selling.py ────────────────┐
                         │ selling_price(item, now) → SellingPrice | None                   │
                         │   giá niêm yết (effective_price) + kỳ đang chạy + giá gạch 7 ngày │
                         └──────────────▲───────────────────────────▲────────────────────────┘
Shop ──GET /api/shop/catalog/──► shop_api (cây, Hot deal, Sắp có)   │
Shop ──POST /api/shop/vouchers/check/──► quote_cart ────────────────┤ cùng một hàm, cùng `now`
Shop ──POST /api/shop/orders/──► create_order: so expected_rate → PRICE_CHANGED; trần tổng 50%; dòng đơn rate + list_rate
```

| Logic | Đặt ở | Lý do |
|---|---|---|
| Giá bán hôm nay (một nguồn) | **mới** `backend/apps/catalog/pricing/selling.py` | Cạnh `pricing/services.py`; Shop, báo giá giỏ, tạo đơn cùng gọi. Không import `inventory` (không giá vốn). |
| Kỳ khuyến mãi: kiểm, tạo, sửa, kết thúc, huỷ, trạng thái | **mới** package `backend/apps/catalog/promotions/` (`services.py`, `serializers.py`, `api.py`, `cost_warning.py`, `tests/`) | Theo mẫu `catalog/vouchers/`. Tách file để lô B không đụng file lô A. |
| Cảnh báo dưới giá vốn | `promotions/cost_warning.py` | Chỗ **duy nhất** đọc `Batch.landed_unit_cost` cho tính năng này; chỉ serializer ERP gọi, khi có quyền. |
| Trần tổng giảm 50% | **mới** `backend/apps/sales/orders/discount_cap.py` (hàm thuần) | Dùng chung cho kiểm mã và tạo đơn, test riêng được. |
| Lỗi `PRICE_CHANGED` | `backend/apps/sales/orders/shop_errors.py` (`PriceChangedError`) | Cùng phong bì lỗi Shop hiện có. |
| Cây nhóm 2 cấp, thứ tự | `ItemGroupSerializer` (kiểm) + `ItemGroupViewSet.queryset` (sắp) + `shop_api` (dựng cây công khai) | Như bản 12/12, giữ được. |
| Trạng thái "Sắp có", đơn vị "hũ" | field trên `Item`; `items/services.py` (`sale_unit`, `stock_level`); `selling.py` trả `None` cho món "Sắp có" | Một chỗ quyết "không có giá bán" là mọi đường đặt bị chặn (§7.1). |
| Chữ cấm L9, chữ công dụng | `backend/apps/catalog/items/public_text.py` (hàm mới) | Cạnh `public_text_error`, dùng cho tên/mô tả nhóm và chữ món "Sắp có". |

Không thêm app Django mới, không thêm thư viện, không job nền (kỳ hết hạn tự tính theo giờ VN, CR-5-AC17).

## 2. Hàm "giá bán hôm nay" (CR-7, CR-8, CR-11; L1, L2, L4, L5)

### 2.1 Chữ ký

```python
# backend/apps/catalog/pricing/selling.py
@dataclass(frozen=True)
class SellingPrice:
    rate: Decimal                    # giá bán hôm nay = giá khuyến mãi nếu có kỳ hiệu lực, ngược lại giá niêm yết
    list_rate: Decimal               # giá niêm yết hôm nay (effective_price)
    promotion: "ItemPromotion | None"
    compare_at: Decimal | None       # giá gạch (L4), None khi không đủ điều kiện hoặc không có kỳ
    discount_percent: int | None     # L5, None khi compare_at None
    ends_at: datetime | None         # 23:59:59 ngày end_date giờ VN (aware), None khi không có kỳ

def selling_price(item, *, now=None) -> SellingPrice | None: ...
def selling_prices(items, *, now=None) -> dict[int, SellingPrice | None]: ...   # bản lô cho danh mục, số truy vấn cố định
```

### 2.2 Luật

1. `now = now or timezone.now()`; `today = timezone.localdate(now)`. **Một lần tạo đơn chỉ lấy `now` một lần** và truyền xuống mọi
   bước (so giá, trần, dựng dòng) để biên 23:59:59 không lệch giữa các bước.
2. Trả `None` khi: `item.sale_status == COMING_SOON` **hoặc** không có giá niêm yết hiệu lực (`effective_price(item, today) is None`).
   Không xét `is_active` (các nơi gọi đã lọc như hôm nay).
3. Kỳ hiệu lực = `ItemPromotion` có `is_in_effect(now)` (phương thức model, §4), tức là kỳ của món có `cancelled_at IS NULL`, `ended_at IS NULL`, `start_date <= today <= end_date` (tối đa
   một kỳ nhờ luật không chồng kỳ §3.6; nếu dữ liệu lỗi có hai thì lấy `start_date` muộn hơn rồi `id` lớn hơn). Kỳ có
   `ended_at <= now` đã kết thúc sớm: **không** hiệu lực (CR-5-AC14, CR-7-AC9).
4. Kỳ hiệu lực **và** `promotion.sale_price < list_rate` → `rate = sale_price`. Nếu `sale_price >= list_rate` (Lộc hạ giá niêm yết
   xuống dưới giá khuyến mãi, CR-7-AC7) → ngày đó **không** là khuyến mãi: `rate = list_rate`, `promotion = None`, mọi khoá Hot deal null.
5. **Giá gạch** (L4, CR-7-AC4…AC6): `ref_day = start_date − 1`; `candidate = list_rate_on(ref_day)`. `compare_at = candidate` khi và
   chỉ khi với **mọi** ngày `d` trong `[start_date − PROMOTION_COMPARE_AT_DAYS, start_date − 1]`:
   (a) `list_rate_on(d) == candidate` (có giá và không đổi), (b) không có kỳ khuyến mãi **khác** (không huỷ) có ngày hiệu lực chứa `d`
   (kỳ kết thúc sớm tính tới hết ngày của `ended_at` giờ VN). Ngược lại `compare_at = None`. Thêm điều kiện an toàn:
   `compare_at > rate`, không thì `None`. Giá gạch tính theo lịch sử nên **cố định cả kỳ** dù giá niêm yết đổi giữa kỳ (CR-7-AC6).
   `list_rate_on(d)` dùng cùng thứ tự `EFFECTIVE_ORDER` (`pricing/services.py:26`) trên dòng `ItemPrice` đã nạp sẵn trong bộ nhớ.
6. `discount_percent = floor((compare_at − rate) × 100 / compare_at)` (L5, `ROUND_DOWN`), chỉ khi `compare_at` có.
7. `ends_at = datetime.combine(end_date, time(23, 59, 59), tzinfo=VN)`; API trả bằng `iso_utc` (`backend/apps/common/formatting.py:43`).
8. `selling_prices(items)`: 1 truy vấn kỳ (`item_id__in`, không huỷ, `end_date >= today − PROMOTION_COMPARE_AT_DAYS`) + 1 truy vấn
   `ItemPrice` cho các món có kỳ; phần còn lại tính trong bộ nhớ. Giá niêm yết hôm nay của món không có kỳ vẫn qua `effective_price`
   như hôm nay (không làm chậm hơn hiện trạng).
9. Tham số trong `config/settings.py` (bất biến 7), đọc env như `VOUCHER_MAX_PERCENT`:
   `PROMOTION_COMPARE_AT_DAYS = 7`, `PROMOTION_WARN_DISCOUNT_PERCENT = 50`, `ORDER_MAX_TOTAL_DISCOUNT_PERCENT = 50`.

### 2.3 Ai gọi (thay chỗ cũ)

| Chỗ | Trước | Sau |
|---|---|---|
| `shop_api.ShopCatalogView`, `ShopItemDetailView` | `effective_price(item)` | `selling_prices(...)` / `selling_price(item)` |
| `orders/services._build_lines_data` | `_effective_price(item, today)` (bản trùng, xoá) | `selling_price(item, now=now)`; `rate`, `list_rate` vào `lines_data` |
| `orders/services._check_order_caps`, `_out_of_stock_lines`, `quote_cart`, `_precheck_voucher` | `listed_price(item, today) is not None` | `selling_price(item, now=now) is not None` |
| `pricing/services.effective_price` | — | **Giữ nguyên** (giá niêm yết; ERP, file Excel, CMS vẫn dùng) |

## 3. Contract API

Lỗi trường ERP: định dạng DRF hiện có `400 {"<field>": ["<câu>"]}`. Lỗi Shop: phong bì `{"code","detail",...}` (`shop_errors.py:26-34`).
Tiền là chuỗi số nguyên đồng (`money_str`). Giờ là ISO UTC có `Z`.

### 3.1 `GET /api/shop/catalog/` — công khai (`AllowAny`), chỉ GET (405 khác), lô A + C + D

```json
200
{
  "groups": [
    {"slug": "tuoi-song", "name": "Tươi sống", "parent_slug": null, "sort_order": 1,
     "description": "Hải sản tươi, chưa cấp đông, giữ lạnh từ lúc về vựa tới khi giao.", "item_count": 6},
    {"slug": "ca", "name": "Cá", "parent_slug": "tuoi-song", "sort_order": 2, "description": "", "item_count": 1}
  ],
  "hot_deal_count": 1,
  "items": [
    {"item_code": "CA-THU", "name": "Cá thu", "item_type": "SIMPLE", "unit": "kg",
     "price": "150000", "compare_at_price": "200000", "discount_percent": 25,
     "is_hot_deal": true, "hot_deal_rank": 1, "promotion_ends_at": "2026-12-21T16:59:59Z",
     "availability": "available", "stock_level": "in", "min_qty": "0.5", "qty_step": "0.5",
     "group": {"slug": "ca", "name": "Cá", "parent_slug": "tuoi-song"}, "short_note": "", "image": null},
    {"item_code": "HU-CA-HOI", "name": "Hũ cá hồi ngâm tương 500 g", "item_type": "BUNDLE", "unit": "hũ",
     "price": null, "compare_at_price": null, "discount_percent": null,
     "is_hot_deal": false, "hot_deal_rank": null, "promotion_ends_at": null,
     "availability": "coming_soon", "stock_level": "out", "min_qty": "1", "qty_step": "1",
     "group": {"slug": "ngam-tuong", "name": "Ngâm tương", "parent_slug": null}, "short_note": "", "image": null}
  ]
}
```

| Khoá | Luật | Lô |
|---|---|---|
| gốc | Đúng 3 khoá `groups`, `hot_deal_count`, `items` | A (2 khoá) → C (thêm `hot_deal_count`) |
| `groups[]` | Đúng 6 khoá `slug`, `name`, `parent_slug`, `sort_order`, `description`, `item_count`. Phẳng, đã sắp: cấp 1 theo (`sort_order`, `name`, `slug`), mỗi cha theo sau là con cùng khoá. Nhóm sâu hơn 2 cấp (dữ liệu cũ) gom về tổ tiên cấp 1; đi chuỗi cha có tập `seen` (vòng cũ → coi là cấp 1). `description` qua `_safe_text` | A |
| có mặt trong `groups` | Con khi `item_count > 0`; cha khi tổng (món riêng + con) > 0. Món "Sắp có" được đếm (CR-11-AC10) | A, D |
| `item_count` | Con: số món của nó trong `items`; cha: món riêng + mọi con (CR-2-AC4: 1 + 4 + 1 = 6) | A |
| `hot_deal_count` | Số `items` có `is_hot_deal = true` (món ngừng bán, "Sắp có", kỳ sắp chạy không đếm, CR-7-AC12) | C |
| `items[]` | Đúng **17 khoá**: 11 khoá cũ + `compare_at_price`, `discount_percent`, `is_hot_deal`, `hot_deal_rank`, `promotion_ends_at`, `availability`; `group` đúng 3 khoá (`slug`, `name`, `parent_slug`). Thứ tự: theo vị trí nhóm trong `groups`, rồi `item_code` | A (`group.parent_slug`) → C (5 khoá giá) → D (`availability`) |
| món có mặt | `is_active = true` **và** (có giá bán hôm nay **hoặc** `sale_status = COMING_SOON`). Món SIMPLE thành phần không có giá niêm yết thì không hiện (CR-10-AC5, như hôm nay) | D |
| `price` | `SellingPrice.rate` (đã tính khuyến mãi). `null` khi `availability = coming_soon` | C, D |
| `compare_at_price`, `discount_percent` | Theo §2.2 bước 5, 6; `null` khi không đủ điều kiện hoặc không có kỳ | C |
| `is_hot_deal` | `SellingPrice.promotion is not None` (§2.2 bước 3, 4). **Không** đọc lô, hạn dùng, tồn (CR-7-AC13) | C |
| `hot_deal_rank` | Số thứ tự 1…n trong mục Hot deal, `null` khi không Hot deal. Xếp: `stock_level == "out"` cuối; rồi `(list_rate − rate) / list_rate` lớn trước (tính cả món không hiện %); rồi `name`. Shop sắp theo khoá này, **không** cần biết giá niêm yết khi không có giá gạch | C |
| `promotion_ends_at` | `iso_utc(SellingPrice.ends_at)`; `null` khi không có kỳ hiệu lực (kết thúc sớm → null ngay) | C |
| `availability` | `"available"` \| `"coming_soon"`. Món "Sắp có": `price` và 5 khoá giá null/false, `stock_level = "out"` (Shop cũ hiện "—" và nút liên hệ, §10) | D |
| `unit` | `sale_unit(item)`: SIMPLE `"kg"`; BUNDLE `display_unit` hoặc `"combo"` (§7.2) | D |
| không bao giờ có | giá vốn, mã lô, ngày nhập, hạn dùng, số kg tồn, nhà cung cấp, người tạo kỳ, lý do kết thúc, `below_cost_warning`, số/ngày bản tự công bố, `list_rate` khi không có giá gạch, dữ liệu khách | mọi lô |

`GET /api/shop/catalog/<item_code>/` dùng chung `_item_public` nên có cùng khoá món (+ 4 ô chữ, `bundle_components` như cũ).
Món "Sắp có" trả 200 (không còn 404 vì thiếu giá); món ngừng bán, không có mã, hoặc không giá mà không "Sắp có" vẫn 404 `ITEM_NOT_FOUND`.
`bundle_components[].unit` giữ `sale_unit(component)` (thành phần SIMPLE → "kg").

### 3.2 `POST /api/shop/orders/` — công khai, lô C (+ D không đổi contract)

Body hiện có + **tuỳ chọn** `items[].expected_rate` (chuỗi số nguyên đồng, giá/đơn vị khách thấy trong giỏ):

```json
{"items": [{"item_code": "CA-THU", "qty": "2", "expected_rate": "150000"}], "voucher_code": "GIAM10", "...": "các khoá cũ"}
```

- Thiếu `expected_rate` ở một dòng thì bỏ qua bước so cho dòng đó (Shop cũ, CR-8-AC6). Sai kiểu (không phải chuỗi số nguyên ≥ 0) →
  `VALIDATION` `fields.items = "Giá trong giỏ chưa hợp lệ."` (cùng bước gom lỗi ở `shop_api._parse_create_body`).
- **Thứ tự kiểm** (giữ `shop_api.py:162-183` và `services.py:403-422`, chèn bước 6):
  1 `SHOP_CLOSED` · 2 `VALIDATION` · 3 `INVALID_QTY` · 4 `POLICY_CHANGED` · 5 trần đơn (`ORDER_*`, tính theo **giá bán hôm nay**) ·
  6 `VOUCHER_INVALID` (kiểm nhanh) · **7 `PRICE_CHANGED`** · 8 `OUT_OF_STOCK` (món "Sắp có" rơi vào đây) · tạo đơn.
  Món không có giá bán (Sắp có, ngừng bán) bỏ qua bước 7 cho dòng đó (bước 8 báo `out`, CR-8-AC7, CR-11-AC3).
- Bước 7: với mỗi dòng có `expected_rate`, so với `SellingPrice.rate` (làm tròn nguyên đồng). Khác ở bất kỳ dòng nào (kể cả giá
  giảm thêm, CR-8-AC4) → **không tạo đơn, không giữ chỗ, không giữ lượt**:

```json
400
{"code": "PRICE_CHANGED", "detail": "Giá một số món vừa đổi.",
 "lines": [{"item_code": "CA-THU", "old_price": "150000", "new_price": "200000", "reason": "PROMOTION_ENDED"}],
 "new_total": "400000"}
```

  `reason = "PROMOTION_ENDED"` khi món **không** còn kỳ hiệu lực và `expected_rate < new_price`; còn lại `"PRICE_UPDATED"`.
  `new_total` = tổng sau PricingRule/mã và trần 50% tính bằng cùng hàm với đơn thật (nguyên đồng). `lines` chỉ có mã hàng và giá
  công khai (CR-8-AC10). Shop gửi lại với `expected_rate` mới khi khách bấm "Đặt tiếp với giá mới".
- Dòng đơn: `rate = SellingPrice.rate`, `list_rate = SellingPrice.list_rate` (mới), `amount`, `discount_amount` như cũ. Đơn đã tạo
  giữ giá, QR không đổi (BR-BH-08, CR-8-AC5): không có code nào tính lại giá đơn BOOKED.
- Phản hồi 201/200 không đổi khoá (`shop_payload.create_payload`).

### 3.3 Trần tổng giảm 50% (CR-9; L6, BR-DM-40)

```python
# backend/apps/sales/orders/discount_cap.py
def cap_order_discount(*, list_total, sale_subtotal, discount) -> tuple[Decimal, bool]:
    """(số giảm sau trần, đã cắt?). Trần = floor(list_total × ORDER_MAX_TOTAL_DISCOUNT_PERCENT / 100) − (list_total − sale_subtotal), tối thiểu 0."""
```

- `list_total = Σ qty × list_rate`, `sale_subtotal = Σ qty × rate` (đều là `gross` trước mã). Khuyến mãi **không** bị cắt; phần vượt cắt
  vào mã hoặc PricingRule (CR-9-AC2, AC3, AC5).
- Thứ tự: (1) PricingRule lợi nhất trên `sale_subtotal` (`_best_pricing_rule`, như hôm nay); (2) mã: `evaluate_voucher` như hôm nay
  (so **chưa cắt** với PricingRule, BR-DM-18, CR-9-AC6); (3) cái thắng đi qua `cap_order_discount`; (4) chia vào dòng bằng
  `allocate_whole_vnd` (mã) hoặc chia lại tỉ lệ (PricingRule: dòng giảm theo tỉ lệ `capped / uncapped`, làm tròn xuống, dư dồn dòng
  cuối có giảm).
- Mã bị cắt về **0đ** (CR-9-AC3): đơn tạo **không** gắn mã, **không** giữ lượt (`voucher_redemptions.hold` không gọi), dòng không giảm.
  Kiểm mã vẫn trả `valid: true`, `discount_amount: "0"`, `cap_applied: true` (§9 TL-3).
- Đơn đã tạo: số tiền đóng băng (CR-9-AC8). Lãi lỗ: đơn có lượt mã `USED` tính `amount` như hôm nay (CR-9-AC9), mã cắt về 0 thì không
  có lượt nên tính `qty × rate`.

### 3.4 `POST /api/shop/vouchers/check/` — công khai, lô C

Thêm đúng 2 khoá (giữ 10 khoá cũ `vouchers/shop_api.py:68-81`):

```json
{"...": "khoá cũ", "discount_amount": "100000", "total_after": "200000",
 "cap_applied": true, "cap_note": "Mã giảm còn 100.000đ vì tổng giảm của đơn tối đa 50% giá niêm yết."}
```

- `subtotal` vẫn là tổng theo **giá bán hôm nay** (đã gồm khuyến mãi). `discount_amount`, `applied.amount`, `auto_discount_amount`,
  `total_after` là số **sau trần**. `cap_applied` false thì `cap_note` null. Câu `cap_note` dựng từ tham số và số tiền (không viết cứng 50).
- Món "Sắp có" trong giỏ → `VALIDATION items` "Có món không còn bán. Quay lại giỏ để cập nhật." như hôm nay (`services.py:315`, CR-11-AC4).
- Không có số lượt còn lại, giá vốn (CR-9-AC10).

### 3.5 `GET/POST/PATCH /api/catalog/item-groups/` — ERP, `BusinessModelPermissions`, lô A

```http
PATCH /api/catalog/item-groups/12/
{"parent": 30, "sort_order": 2}
```
```json
200
{"id": 12, "name": "Cá", "slug": "ca", "parent": 30, "parent_name": "Tươi sống",
 "sort_order": 2, "description": "", "child_count": 0, "item_count": 1}
```

| Khoá / luật | Chi tiết |
|---|---|
| Khoá trả về | Đúng 9 khoá: `id`, `name`, `slug`, `parent`, `parent_name`, `sort_order`, `description`, `child_count`, `item_count` (`fields` tường minh) |
| Quyền | GET `view_itemgroup`; POST `add_itemgroup`; PATCH `change_itemgroup` (chỉ `owner` như hiện nay, không mở thêm). Khách 401; vai khác 403 |
| Thứ tự list | annotate `root_sort = Coalesce("parent__sort_order", "sort_order")`, `root_name = Coalesce("parent__name", "name")`, `root_id = Coalesce("parent_id", "id")`, `is_child`; `order_by(root_sort, root_name, root_id, is_child, "sort_order", "name")`. Không đổi `Meta.ordering` (tránh `AlterModelOptions`) |
| Đếm | `Count("items", distinct=True)`, `Count("children", distinct=True)` (hai Count cùng câu phải `distinct`). Test số truy vấn có sẵn vẫn xanh |
| `parent` | Vòng → câu N13-3 cũ (kiểm trước). Cha đã có cha, hoặc nhóm đang có con mà gán cha → `{"parent": ["Danh mục Shop chỉ có hai cấp."]}` |
| `name` | Trùng → `{"name": ["Tên nhóm đã có."]}` (`UniqueValidator(message=…)`). `normalize(name).casefold() == "hot deal"` (gộp khoảng trắng) → `{"name": ["Hot deal tự gom món đang giảm giá, không cần tạo nhóm."]}`. Tạo hoặc đổi tên: `public_text_error` rồi `public_claim_error` (§8 R7) |
| `description` | Chuỗi ≤ 200 ký tự, mặc định "". Quá dài → `{"description": ["Mô tả tối đa 200 ký tự."]}`. Kiểm `public_text_error` + `public_claim_error` |
| `sort_order` | Số nguyên 0…9999, mặc định 0. Sai (âm, số lẻ, chữ, bool) → `{"sort_order": ["Thứ tự phải là số nguyên từ 0 trở lên."]}`; > 9999 → `["Thứ tự tối đa là 9999."]` |
| AuditLog | `update_itemgroup`, `changes = {field: {"from","to"}}` cho trường **đã đổi** trong `name`, `slug`, `parent` (id), `sort_order`, `description`. Không đổi → không ghi. Giữ định dạng `slug` test SHOP-2b-02 đang kiểm |

### 3.6 `/api/catalog/item-promotions/` — ERP, lô B

Model `ItemPromotion` (§4). ViewSet `mixins.List/Retrieve/Create/Update` + `GenericViewSet`, `http_method_names = ["get","post","patch","head","options"]`
(DELETE → 405, CR-5-AC16), `permission_classes = [BusinessModelPermissions]`, phân trang `StandardPagination` (`apps/common/api.py:119`).

| Endpoint | Quyền | Ghi chú |
|---|---|---|
| `GET ?item=<id>` / `?status=running` | `catalog.view_itempromotion` (Chủ, Quản lý) | Lịch sử mới nhất trước (`-start_date`, `-id`). `status` lọc tính trong Python sau khi nạp (bảng nhỏ) hoặc bằng Q theo ngày VN |
| `POST` | `catalog.add_itempromotion` | Tạo. 201 |
| `POST preview/` | `catalog.add_itempromotion` | Cùng kiểm như POST, **không ghi DB, không AuditLog**, trả cùng khoá (id null). ERP gọi khi gõ giá (debounce) để hiện −%, nhắc > 50%, cảnh báo giá vốn |
| `PATCH <id>/` | `catalog.change_itempromotion` | Sửa theo §3.6.2 |
| `POST <id>/end/` | `required_perms = ("catalog.change_itempromotion",)` | `{"end_reason": "out_of_stock" \| "other", "end_reason_note": "…"}` → 200. Chỉ kỳ `running` |
| `POST <id>/cancel/` | `required_perms = ("catalog.change_itempromotion",)` | Chỉ kỳ `scheduled` → 200 |
| `GET /api/catalog/items/?on_promotion=1` | như danh sách món | Lọc món có kỳ `running` hôm nay (`items/filters.py`) |

```json
201
{"id": 31, "item": 7, "item_code": "CA-THU", "sale_price": "150000", "start_date": "2026-12-21", "end_date": "2026-12-21",
 "status": "running", "list_price": "200000", "discount_amount": "50000", "discount_percent": 25,
 "compare_at_price": "200000", "over_half_warning": false, "below_cost_warning": true,
 "created_by_name": "Chủ vựa", "created_at": "2026-12-21T02:00:00Z",
 "ended_at": null, "end_reason": null, "end_reason_note": "", "cancelled_at": null}
```

- `status` (không lưu, tính theo ngày VN và trường kết thúc): `cancelled` nếu `cancelled_at`; `ended_early` nếu `ended_at`; `ended` nếu
  `today > end_date`; `scheduled` nếu `today < start_date`; còn lại `running` (CR-5-AC17, không job).
- `list_price` = giá niêm yết tại `max(start_date, today)`; `discount_amount = list_price − sale_price`; `discount_percent` = floor %
  so với `list_price` (số hiện ở ERP); `compare_at_price` = giá gạch Shop sẽ hiện (§2.2 bước 5) để Lộc biết trước có gạch hay không.
- `over_half_warning` = `discount_amount × 100 > list_price × PROMOTION_WARN_DISCOUNT_PERCENT` (L3, CR-5-AC10: nhắc, 201 vẫn trả).
- `below_cost_warning`: **chỉ có khoá** khi `request.user.has_perm("inventory.view_costprice")` (`get_fields` gỡ khoá, mẫu
  `items/serializers.py:146-150`). Xem §8 R1.
- `end_reason_note` trả cho người có `view_itempromotion` (chữ nội bộ, không ra Shop).

#### 3.6.1 Kiểm khi tạo (và khi sửa kỳ `scheduled`)

| Lỗi | Câu (đúng story) |
|---|---|
| `sale_price` không phải số nguyên đồng > 0 (0, âm, `150000.5`, chữ, bool) | `{"sale_price": ["Giá khuyến mãi là số nguyên đồng lớn hơn 0."]}` |
| `end_date` trống | `{"end_date": ["Nhập ngày kết thúc khuyến mãi."]}` |
| `end_date < start_date` | `{"end_date": ["Ngày kết thúc phải từ ngày bắt đầu trở đi."]}` |
| `start_date < timezone.localdate()` | `{"start_date": ["Ngày bắt đầu phải từ hôm nay trở đi."]}` |
| Món `is_active = false` hoặc `sale_status = COMING_SOON` | `{"item": ["Món chưa mở bán, chưa đặt được khuyến mãi."]}` |
| Có ngày trong `[start, end]` không có giá niêm yết | `{"end_date": ["Món chưa có giá niêm yết cho cả khoảng ngày khuyến mãi."]}` |
| Có ngày trong khoảng mà `sale_price >= giá niêm yết ngày đó` | `{"sale_price": ["Giá khuyến mãi phải thấp hơn giá niêm yết."]}` |
| Chồng với kỳ khác của món (không `cancelled`, không `ended_early`) | `{"start_date": ["Đã có kỳ khuyến mãi khác trong khoảng ngày này."]}` |

Thứ tự kiểm theo bảng (lỗi trường gom như DRF). Kiểm giá theo ngày bằng dòng `ItemPrice` nạp một lần, không truy vấn từng ngày. Tạo và
sửa chạy trong `transaction.atomic` có `Item.objects.select_for_update().get(pk=item.pk)` trước khi kiểm chồng kỳ (hai Lộc bấm cùng lúc
không lọt hai kỳ chồng nhau). `item` không đổi được sau khi tạo.

#### 3.6.2 Sửa, kết thúc, huỷ (BR-DM-44)

| Trạng thái | Được | Bị chặn (400) |
|---|---|---|
| `scheduled` | sửa tự do `sale_price`, `start_date`, `end_date` (vẫn qua §3.6.1); `cancel` | `end` |
| `running` | hạ `sale_price` (vẫn > 0, < niêm yết mọi ngày còn lại); kéo dài `end_date` (vẫn qua kiểm giá niêm yết, chồng kỳ); `end` | nâng giá, rút `end_date`, đổi `start_date` → `{"sale_price": ["Kỳ đang chạy chỉ được hạ giá hoặc gia hạn. Muốn đổi khác thì kết thúc kỳ này và tạo kỳ mới."]}` (khoá lỗi theo trường bị đổi bất lợi); `cancel` |
| `ended`, `ended_early`, `cancelled` | — | mọi sửa → `{"detail": "Kỳ khuyến mãi đã kết thúc, không sửa được."}` |

- `end`: `end_reason` bắt buộc trong 2 giá trị; `other` mà `end_reason_note` trống → `{"end_reason_note": ["Ghi lý do kết thúc sớm."]}`;
  ghi chú ≤ 200 ký tự, chặn chuỗi số giống SĐT bằng `has_long_digit_run` (`apps/common/pii.py:48`). Ghi `ended_at = timezone.now()`.
- `cancel`: ghi `cancelled_at = timezone.now()`. Bản ghi còn (bất biến 3).
- **AuditLog** (`record_audit`, `apps/common/audit.py:96`): `create_itempromotion` (`item_code`, `sale_price`, `start_date`, `end_date`),
  `update_itempromotion` (`{field: {"from","to"}}` trường đã đổi), `end_itempromotion` (`end_reason` + `note_marker(note)` (`apps/common/audit.py:35`), chữ gốc chỉ
  nằm ở model, như `orders/services.py:616` `_cancel_audit_note`), `cancel_itempromotion`. **Không** có giá vốn, `below_cost_warning` trong
  AuditLog (CR-5-AC19, CR-6-AC6). Ngày ghi chuỗi ISO.

### 3.7 `GET/PATCH /api/catalog/items/` — ERP, lô D (thêm khoá)

Thêm 4 khoá vào `ItemSerializer.Meta.fields`: `sale_status` (`"ON_SALE"` \| `"COMING_SOON"`), `display_unit` (chuỗi, "" = mặc định),
`self_declaration_no`, `self_declaration_date`. Ghi bằng `change_item` (Chủ). Luật ở §7.

### 3.8 ERP chi tiết đơn (CR-8-AC9, Should) — lô C

`OrderLineSerializer` (`sales/orders/serializers.py:83-90`) thêm `list_unit_price = MoneyField(source="line.list_rate")` (null cho đơn
cũ; dev kiểm `MoneyField` nhận None, không thì dùng `SerializerMethodField`) và `unit` (đơn vị đã chụp, §7.2). Không đổi quyền xem đơn.

## 4. Model và migration (chỉ thêm, có mặc định)

`origin/main` hiện tại: `catalog` kết thúc ở `0010_grant_manage_voucher`, `sales` ở `0024_salesorder_structured_address`,
`accounts` ở `0019_cache_table`. **Toàn bộ migration của đợt làm trong lô 0** (một be-dev, một nhánh) để các lô sau chạy song song
không tranh số. Không data migration nào chứa tên nhóm hay mã món (CR-13-AC7).

| Số | File | Nội dung | Story |
|---|---|---|---|
| catalog **0011** | `0011_itemgroup_sort_order_description.py` | `AddField ItemGroup.sort_order = PositiveIntegerField("Thứ tự hiển thị", default=0)`; `AddField ItemGroup.description = CharField("Mô tả trên Shop", max_length=200, blank=True, default="")` | CR-1 |
| catalog **0012** | `0012_itempromotion.py` | `CreateModel ItemPromotion` (bảng dưới) | CR-5 |
| catalog **0013** | `0013_grant_item_promotion.py` | `RunPython(grant, revoke)` theo mẫu `0010_grant_manage_voucher.py`: `owner` ← `add/change/view_itempromotion`; `manager` ← `view_itempromotion` (như `view_itemprice`). Phụ thuộc `("accounts", "0013_rename_groups_to_english")`, `("catalog", "0012_itempromotion")` | CR-5 |
| catalog **0014** | `0014_item_sale_status_display_unit.py` | `AddField Item.sale_status = CharField("Trạng thái bán", max_length=12, choices=ON_SALE/COMING_SOON, default="ON_SALE")`; `display_unit = CharField("Đơn vị hiển thị", max_length=10, blank=True, default="")`; `self_declaration_no = CharField("Số bản tự công bố", max_length=60, blank=True, default="")`; `self_declaration_date = DateField("Ngày bản tự công bố", null=True, blank=True)` | CR-10, CR-11 |
| sales **0025** | `0025_salesorderline_list_rate.py` | `AddField SalesOrderLine.list_rate = DecimalField("Giá niêm yết lúc đặt", max_digits=14, decimal_places=2, null=True, blank=True)`; đơn cũ null | CR-8 |

`ItemPromotion` (file mới `backend/apps/catalog/models/promotions.py`, xuất ở `models/__init__.py`):

| Field | Kiểu |
|---|---|
| `item` | FK `Item`, `on_delete=PROTECT`, `related_name="promotions"` |
| `sale_price` | `DecimalField(max_digits=14, decimal_places=2)`; nguyên đồng kiểm ở service |
| `start_date`, `end_date` | `DateField` (bắt buộc cả hai) |
| `ended_at`, `cancelled_at` | `DateTimeField(null=True, blank=True)` |
| `end_reason` | `CharField(max_length=20, choices=out_of_stock/other, blank=True, default="")` |
| `end_reason_note` | `CharField(max_length=200, blank=True, default="")` |
| `created_by` | FK `settings.AUTH_USER_MODEL`, `PROTECT`, `null=True`, `related_name="+"` |
| `created_at` | `DateTimeField(auto_now_add=True)` |
| Phương thức (một nguồn, lô 0) | `status_at(now) -> str` (5 trạng thái §3.6) và `is_in_effect(now) -> bool` (`cancelled_at` null, `ended_at` null hoặc `> now`, `start_date <= localdate(now) <= end_date`); `effective_end_date() -> date` (`end_date`, hoặc ngày VN của `ended_at`). `selling.py` (lô C) và `promotions/` (lô B) đều gọi, không tự viết lại |
| Meta | `ordering = ["-start_date", "-id"]`; `default_permissions = ("add", "change", "view")` (không có quyền xoá); `indexes = [Index(fields=["item", "start_date"])]`; `verbose_name = "Giá khuyến mãi"` |

- Settings mới (lô 0, `backend/config/settings.py` cạnh `VOUCHER_MAX_PERCENT`): `PROMOTION_COMPARE_AT_DAYS`, `PROMOTION_WARN_DISCOUNT_PERCENT`,
  `ORDER_MAX_TOTAL_DISCOUNT_PERCENT` (§2.2 bước 9).
- Lô 0 chỉ thêm model (kèm 3 phương thức thuần của `ItemPromotion`), field, migration, settings, hằng số và hàm thuần ở `public_text.py`; **không** đổi hành vi API nào (deploy lô 0 lên
  staging/production là vô hại với Shop đang chạy).
- Đường lùi: 0011, 0014, 0025 là `AddField` (lùi được); 0012 `CreateModel` (lùi xoá bảng mới, chỉ khi chưa có dữ liệu thật); 0013 có `revoke`.
- Trước khi `makemigrations`, be-dev lô 0 `git fetch` và xem `migrations/` trên `origin/main`; số đã bị việc khác chiếm thì lấy số kế
  tiếp, sửa bảng này và báo điều phối viên.

## 5. Phân quyền (bất biến 2)

| Việc | Quyền | Ai mặc định | Ghi chú |
|---|---|---|---|
| Dựng/sửa nhóm | `add/change_itemgroup` | Chủ | Không đổi |
| Đổi nhóm món, đơn vị hiển thị, trạng thái bán | `change_item` | Chủ | Không đổi |
| Xem kỳ khuyến mãi | `view_itempromotion` (mới) | Chủ, Quản lý | Cấp ở 0013 |
| Tạo, sửa, kết thúc, huỷ kỳ | `add/change_itempromotion` (mới) | Chủ | Thêm vào năng lực `set_price` (`registry.py:86-93`). `set_price` là `owner_only` → **không uỷ được** qua màn Phân quyền (§9 TL-1) |
| Thấy cảnh báo dưới giá vốn | `inventory.view_costprice` (`view_cost`) | Chủ | Không đổi |

Test registry có sẵn ("perms rời nhau", `owner_only`) phải xanh sau khi thêm 2 quyền vào `set_price`; Chủ có đủ 6 quyền nhờ 0013 nên năng
lực `set_price` vẫn hiện "bật".

## 6. Màn hình

### 6.1 Shop (`frontend/`)

| Chỗ | Việc | Lô |
|---|---|---|
| `lib/types.ts` | `CatalogGroup` + `parent_slug`, `sort_order`, `description`; `CatalogItem.group.parent_slug`; `CatalogResponse.hot_deal_count`; `CatalogItem` + 6 khoá §3.1 (`price: Money \| null`); `SaleUnit = "kg" \| "combo" \| string` (mọi chỗ coi đơn vị khác `"kg"` là đếm số nguyên); lỗi `PRICE_CHANGED`; kiểm mã + `cap_applied`, `cap_note` | A, C, D |
| Trang chủ, `/shop/`, thanh bên, menu header | Ô cấp 1 (`parent_slug === null`) theo thứ tự `groups`; hàng chip con khi mục cha (hoặc con của nó) đang chọn; cuộn ngang trong khung (CR-2-AC12). Ô "Hot deal" đứng đầu khi `hot_deal_count > 0` (chữ giao diện cố định), link `/shop/?deal=hot` | A (cây), C (Hot deal) |
| Lọc `?group=` | khớp `item.group.slug === g \|\| item.group.parent_slug === g` | A |
| `?type=combo` | catalog đã tải: có nhóm `combo` → `router.replace("/shop/?group=combo")` giữ `q`, `sort`; không có → trang trống có gợi ý mục cấp 1 + "Liên hệ chúng tôi", **không** lọc theo loại. `groupHref` bỏ nhánh riêng `combo`; `groupRepresentativeImage` bỏ nhánh BUNDLE (CR-4) | A |
| Mô tả mục | dưới tiêu đề khi `description` khác rỗng (CR-2-AC2, CR-11-AC2) | A |
| Trang trống | `?group=` rỗng/không có, `?deal=hot` rỗng: gợi ý mục cấp 1 (+ Hot deal nếu có) + "Liên hệ chúng tôi" | A, C |
| `?deal=hot` | chỉ món `is_hot_deal`, sắp theo `hot_deal_rank`; giá trị `deal` khác `hot` bỏ qua. Câu đầu mục đúng CR-7-AC1 | C |
| `ProductCard`, `ItemDetailScreen`, ray trang chủ, gợi ý tìm kiếm | `PriceTag amount={price} previousAmount={compare_at_price}`; nhãn "−25%" khi `discount_percent`; dòng "Đến 23:59 21/12" từ `promotion_ends_at` (giờ VN, `lib/format.ts`); không có giá gạch thì chỉ nhãn "Hot deal" + ngày. Trang món có câu CR-7-AC3 (chỉ khi có giá gạch) | C |
| Món "Sắp có" | thẻ và trang món: nhãn "Sắp có", **không** giá, không nút giỏ, không chọn số lượng, không ô "Báo tôi khi có hàng"; nhãn "Ảnh minh hoạ" như hiện có (`is_illustration`). Mọi chỗ đọc `price` chịu `null`: `catalogView` sắp theo giá (null cuối), `useSearchSuggest`, `cardItem`, `AddToCart`, `useCartActions`, `CartContext`, `reconcile`, `reorder`, `HomeScreen` (combo nổi bật), `ArticleItems`, `CheckoutScreen` | D |
| Giỏ | `reconcile.ts` đã có `price-changed`; thêm trạng thái "Sắp có, chưa nhận đặt" cho `availability = coming_soon` (không tính tạm tính, CR-11-AC5). Giá gạch trong giỏ khi có `compare_at_price` | C (giá), D (Sắp có) |
| Đặt hàng | gửi `expected_rate` mỗi dòng = giá đang hiện. Nhận `PRICE_CHANGED`: hộp báo theo CR-8-AC2 (câu "Giá món {tên} đã đổi vì Hot deal kết thúc lúc 23:59." khi `PROMOTION_ENDED`, câu chung khi `PRICE_UPDATED`), giá mới, nút "Đặt tiếp với giá mới" (gửi lại với giá mới, cùng `client_request_id` mới) và "Quay lại giỏ"; **giữ** dữ liệu form đã nhập; cập nhật giá giỏ | C |
| Mã giảm giá | hiện `cap_note` khi `cap_applied` (`features/cart/voucherView.ts`) | C |
| Đơn vị | `PriceTag` hiện "đ/{unit}" (đã dùng `unit`); `ItemDetailScreen` "Đơn vị bán" = `unit` viết hoa chữ đầu thay vì cứng "Combo"; `HomeScreen` combo nổi bật dùng `unit` thay "/ combo"; `parseQtyRule` nhận mọi đơn vị khác kg là số nguyên | D |
| Biểu tượng nhóm | slug lạ rơi về `fish` (CR-2-AC11); ô Hot deal dùng ảnh món Hot deal đầu tiên có ảnh, dự phòng icon `combo` | A, C |
| `lib/mock.ts` | cây mẫu (Tươi sống › Combo, Cá, Hải sản; Cấp đông; Ngâm tương), 2 món khuyến mãi (một có, một không giá gạch), 1 hũ "Sắp có", 1 hũ đang bán; mock tạo đơn trả `PRICE_CHANGED` khi `expected_rate` lệch | A, C, D |

### 6.2 ERP (`erp-console/`)

| Chỗ | Việc | Lô |
|---|---|---|
| `ItemGroupList` | dạng cây theo thứ tự BE, con thụt lề, cột "Thứ tự" | A |
| `ItemGroupModal` | sửa tên, nhóm cha, thứ tự, slug, "Mô tả trên Shop" (đếm ký tự /200). Ô cha chỉ nhóm cấp 1 khác chính nó; `child_count > 0` thì khoá ô cha kèm câu "Nhóm này đang có nhóm con nên phải là nhóm cấp 1."; PATCH chỉ gửi trường đã đổi | A |
| `ItemForm` (chọn nhóm) | nhãn "Tươi sống › Cá" theo thứ tự cây; chọn nhóm có `child_count > 0` → câu nhắc CR-3-AC2 (tên con từ danh sách nhóm), vẫn lưu | A |
| **mới** `features/catalog/promotions/` | `types.ts`, `api.ts`, `mock.ts`, `promotionModel.ts` (nhãn trạng thái, dựng PATCH, luật sửa kỳ đang chạy phía FE), `promotion.test.ts`, `messages.ts`, `components/PromotionSection.tsx` (lịch sử + nút), `PromotionForm.tsx` (giá, từ ngày, tới ngày; gọi `preview/` có debounce; hiện "giảm 50.000 đ, −25%", nhắc > 50%, cảnh báo giá vốn **chỉ khi phản hồi có khoá**, báo trước "Shop sẽ hiện/không hiện giá gạch"), `EndPromotionDialog.tsx` (bắt chọn lý do), `CancelPromotionDialog.tsx` | B |
| `ItemDetailScreen` | gắn `PromotionSection` (chỉ hiện nút khi có `add/change_itempromotion`, đọc từ `permissions.ts`) | B |
| `ItemListTab` | cột/huy hiệu "Đang khuyến mãi" + bộ lọc `on_promotion=1` (danh sách kỳ `?status=running` gọi một lần, khớp theo `item`) | B |
| `SetPriceModal` | món có kỳ đang chạy mà giá niêm yết mới ≤ giá khuyến mãi → câu "Giá niêm yết mới thấp hơn giá khuyến mãi đang chạy." (không chặn, CR-7-AC7) | B |
| `ItemForm` (combo), `ItemDetailScreen` | "Đơn vị hiển thị" cho combo (mặc định "combo"); "Trạng thái bán" Đang bán / Sắp có; ô số + ngày bản tự công bố (Should) khi mở bán | D |
| Chi tiết đơn (`features/orders/`) | dòng hiện giá, giá niêm yết, "Khuyến mãi −50.000 đ/kg" khi `list_unit_price > unit_price`; đơn cũ như hiện nay; đơn vị theo `unit` (Should) | C |

## 7. Ngâm tương: "Sắp có" và "hũ" (CR-10, CR-11)

### 7.1 Chặn đặt ở máy chủ (L8)

- `selling_price()` trả `None` cho `sale_status = COMING_SOON` (§2.2 bước 2) → mọi chỗ đang hỏi "món còn bán" (§2.3) coi là không bán:
  tạo đơn Shop `OUT_OF_STOCK` dòng đó `stock_level = "out"`, không giữ chỗ (CR-11-AC3); kiểm mã `VALIDATION items` (CR-11-AC4);
  trần đơn bỏ qua dòng. ERP không có đường tạo đơn (`orders/api.py:117`, route `config/api_urls.py:96`); test khẳng định `POST /api/sales/orders/` 405.
- `stock_level(item)` (`items/services.py:86`) trả `"out"` cho món "Sắp có" trước khi tính tồn (không lộ lý do, CR-8-AC7).
- `ItemSerializer.validate`: đổi sang `ON_SALE` khi `effective_price(item) is None` → `{"sale_status": ["Đặt giá niêm yết trước khi mở bán."]}`
  (CR-11-AC7). Món "Sắp có" (giá trị cuối) có ô chữ công khai (`description`, `spec`, `storage`, `origin`, `short_note`, `name`) chứa chữ
  công dụng → 400 từ `public_claim_error` (CR-11-AC8).
- Kỳ khuyến mãi không tạo được cho món "Sắp có" (§3.6.1). Món đang có kỳ mà chuyển sang "Sắp có": kỳ còn trong DB nhưng `selling_price`
  trả None nên Shop không có Hot deal (CR-11-AC1).
- AuditLog `update_item` hiện chỉ ghi tên trường (`items/api.py:36-43`); với `sale_status`, `self_declaration_no`, `self_declaration_date`
  ghi thêm `{"from","to"}` (CR-11-AC6; số bản tự công bố không phải dữ liệu cá nhân).

### 7.2 Đơn vị hiển thị (BR-DM-43)

- `sale_unit(item)`: SIMPLE → `"kg"`; BUNDLE → `item.display_unit or "combo"`. `qty_rule` không đổi (combo số nguyên từ 1, CR-10-AC3).
- `ItemSerializer.validate_display_unit`: rỗng → lưu ""; có giá trị mà món không phải BUNDLE, > 10 ký tự, có chữ số, hoặc không phải
  chữ cái/khoảng trắng → `{"display_unit": ["Đơn vị hiển thị 1 tới 10 chữ, chỉ cho combo."]}` (CR-10-AC6).
- Chụp đơn vị vào dòng đơn: `_bundle_components` (`orders/services.py:163-182`) thêm khoá `"display_unit": sale_unit(item)` vào
  `bundle_snapshot` (JSON có sẵn, không migration). `shop_payload.py:27` và `OrderLineSerializer.unit` đọc
  `line.bundle_snapshot.get("display_unit") or sale_unit(line.item)` (đơn cũ giữ như nay).
- Kho trừ theo kg thành phần, FEFO: không đổi (CR-10-AC4, test hồi quy).

## 8. Điểm rủi ro bắt buộc

| # | Rủi ro | Cơ chế chặn | Test bắt lỗi (lô) |
|---|---|---|---|
| R1 | **Rò giá vốn qua cảnh báo dưới giá vốn** (bất biến 1, BR-DM-42): người không có `view_cost` suy giá vốn bằng cách thử nhiều giá | Khoá `below_cost_warning` bị gỡ khỏi `fields` khi thiếu `inventory.view_costprice`; câu chữ, mã trạng thái, tập khoá không phụ thuộc giá vốn; không ghi AuditLog, log. `cost_warning.py` là chỗ duy nhất đọc `landed_unit_cost`: giá vốn bình quân theo kg của lô bán được (`sellable_batches`, trọng số `qty_available`); combo = Σ định mức × bình quân thành phần; không có lô → false (CR-6-AC5) | B: user có `add/change/view_itempromotion` nhưng không `view_costprice` (gán quyền trực tiếp cho user test) tạo/preview/xem/lịch sử nhiều mức giá → tập khoá bằng nhau, khác tập khoá của Chủ đúng 1 khoá; mã 201/200 giống nhau (CR-6-AC3, AC4); AuditLog không chứa chuỗi giá vốn giả `160000` (AC6) |
| R2 | **Rò giá vốn, lô ra Shop** qua khoá mới | `shop_api` dựng dict tường minh; `selling.py` không import `inventory`; Hot deal chỉ từ `ItemPromotion` | A: tập khoá `groups[i]` đúng 6; C: `items[i]` đúng 17, `group` đúng 3, gốc đúng 3; `FORBIDDEN_KEYS` mọi độ sâu (test có sẵn); món có lô cận hạn, tồn nhiều mà không có kỳ → `is_hot_deal` false, đổi `expiry_date`/`qty_available` không đổi cờ (CR-7-AC13); chuỗi JSON không chứa giá nhập mốc; D: món "Sắp có" không có số bản tự công bố |
| R3 | **Giá lệch giữa thẻ, trang món, giỏ, đơn** | Một hàm `selling_price`; một `now` mỗi lần tạo đơn; `PRICE_CHANGED` khi giỏ lệch | C: cùng món ở Hot deal, nhóm Cá, trang món cùng `price`/`compare_at_price`/`promotion_ends_at`; đơn `rate` = `price` catalog; e2e kiểm 5 chỗ |
| R4 | **Biên giờ VN** (kỳ hết 23:59:59) | `timezone.localdate(now)`; không job | C: `mock.patch("django.utils.timezone.now")` 16:59:59 UTC 21/12 (23:59:59 VN) → giá khuyến mãi; 17:00:00 UTC → niêm yết; DB không đổi (CR-5-AC17, CR-7-AC8); đặt hàng giữa hai mốc → `PRICE_CHANGED` (CR-8-AC2) |
| R5 | **Lỗ ngoài ý muốn**: khuyến mãi + mã + PricingRule vượt nửa giá | `cap_order_discount` sau khi chọn mã/PricingRule, trước chia dòng; dùng cùng hàm ở kiểm mã và tạo đơn | C: CR-9-AC1…AC6 với số trong story; số kiểm mã = số đơn đã tạo (AC4) |
| R6 | **Vượt phân quyền** | Không mở quyền mới ngoài 0013; `BusinessModelPermissions`; action `required_perms` | A: POST/PATCH nhóm bằng `manager`, `warehouse_staff`, `delivery_staff`, `customer_service`, user không Group → 403, khách 401, DB và AuditLog không đổi (CR-1-AC13); B: POST/PATCH/end/cancel/preview kỳ bằng 4 vai → 403, không AuditLog; `manager` GET 200; `warehouse_staff` GET 403 (CR-5-AC20); D: PATCH `sale_status`, `display_unit` bằng các vai → 403 (CR-10-AC8, CR-11-AC9) |
| R7 | **Chữ sai sự thật, chữ cấm** (L9, 05-phap-ly §1.5, §3.4) | `public_claim_error(text, *, coming_soon=False)` ở `public_text.py`: luôn chặn "rẻ nhất", "giá sốc nhất thị trường", "giá gốc", "xả kho", "cận hạn" (so không dấu, không hoa thường); `coming_soon=True` chặn thêm "an toàn", "sạch", "đạt chuẩn", "đã kiểm nghiệm", "tốt cho sức khoẻ", "chữa", "bổ". Câu lỗi: "Không dùng chữ \"{cụm}\" trên Shop." Code không viết cứng tên nhóm ("Tươi sống", "Cấp đông", "Ngâm tương") ngoài test, mock, seed e2e | lô 0: test hàm; A: tên/mô tả nhóm chứa "xả kho" → 400 (CR-1-AC10); D: món "Sắp có" có "sạch" → 400 (CR-11-AC8); review: grep "Tươi sống" trong `frontend/features`, `frontend/components`, `backend/apps` (trừ test, mock, e2e) phải rỗng; QA soát chữ Shop mới (CR-7-AC15) |
| R8 | **Dữ liệu cá nhân khách** (bất biến 9) | Đợt này không đọc/ghi tên, SĐT, địa chỉ. `PRICE_CHANGED` chỉ mã hàng, giá. Log tạo đơn giữ `sales/orders/shop_api.py:183-185` (chỉ mã đơn). Ghi chú kết thúc sớm chặn dãy số giống SĐT, AuditLog chỉ ghi `note_marker`. Test, mock, e2e chỉ dữ liệu giả (`0900000000`) | A: không khoá `phone`, `customer`, `delivery_address` trong catalog (CR-2-AC13); C: phản hồi `PRICE_CHANGED` không chứa tên/SĐT/địa chỉ đã gửi, `assertLogs` không chứa SĐT (CR-8-AC10); B: ghi chú "gọi 0900000000" → 400 |
| R9 | **Chứng từ, dữ liệu bị xoá/sửa ngược** | Kỳ không xoá (không `delete` perm, DELETE 405); đơn đã tạo không tính lại; báo cáo không sửa | B: DELETE 405, bản ghi còn (CR-5-AC16); C: đơn BOOKED giữ `total_amount` sau khi kỳ hết (CR-8-AC5); lãi lỗ kỳ đã qua không đổi (CR-8-AC8) |
| R10 | **Shop cũ (cache PWA) gặp API mới** | Chỉ thêm khoá; `price` null chỉ ở món "Sắp có" kèm `stock_level = "out"` (Shop cũ hiện "—" + "Liên hệ", `format.ts:29-33`); không gửi `expected_rate` thì không so (CR-8-AC6); `unit = "hũ"` Shop cũ vẫn dùng `min_qty`/`qty_step` từ API | C: tạo đơn không có `expected_rate` vẫn 201; D: test hợp đồng món "Sắp có" có `stock_level = "out"` |
| R11 | **Hai kỳ chồng nhau do bấm cùng lúc** | `select_for_update` dòng `Item` trong transaction tạo/sửa | B: test kiểm chồng kỳ; (Postgres trên GitHub Actions) |
| R12 | **Migration tranh số khi chạy song song** | Mọi migration ở lô 0 | `makemigrations --check` sạch ở mọi lô; review đọc 5 file migration |

## 9. Câu kỹ thuật đã tự chốt (Duy cho phép chọn phương án an toàn)

| # | Mức | Điểm | Chốt | Lý do |
|---|---|---|---|---|
| TL-1 | 🔴→chốt | Story CR-5-AC21 "Chủ uỷ `set_price` cho Quản lý", nhưng `set_price` là `owner_only=True` (`registry.py:93`), màn Phân quyền chặn bật cho nhóm khác (`capabilities/services.py:337`). 01-analysis ghi "uỷ được" là đọc sai code | **Giữ `owner_only`**, chỉ thêm 2 quyền kỳ khuyến mãi vào `set_price`. CR-5-AC21 và CR-6-AC3 test bằng user được gán quyền trực tiếp (không qua màn Phân quyền). Muốn Quản lý đặt khuyến mãi thật thì Duy quyết: tách năng lực riêng "Đặt giá khuyến mãi" không `owner_only` (đổi nhỏ ở `registry.py`, không migration) | Không mở quyền tiền khi chưa có quyết định (luật "mở quyền là quyết định mới"); giá niêm yết đang là việc riêng của Chủ (spec §1.4) |
| TL-2 | 🟡 | `PRICE_CHANGED` dùng `expected_total` hay `items[].expected_rate` | `items[].expected_rate` | Cần giá cũ từng dòng để báo đúng món; tổng suy ra từ giá dòng + mã (mã đổi hợp lệ thì đã có `VOUCHER_INVALID`) |
| TL-3 | 🟡 | Mã bị trần tổng cắt về 0đ có giữ lượt không | Không giữ lượt, đơn không gắn mã; kiểm mã vẫn `valid: true`, `discount_amount: "0"`, `cap_applied: true` | Khách không mất lượt cho mã không giảm đồng nào; số lãi lỗ tính `qty × rate` đúng |
| TL-4 | 🟡 | Giá gạch lưu cố định hay tính lại | Tính lại từ lịch sử mỗi lần đọc (§2.2 bước 5) | Kỳ lên lịch trước 10 ngày rồi Lộc đổi giá trong 7 ngày trước đợt: số lưu sẵn sẽ sai luật; lịch sử ngày đã qua có đơn thì không sửa được (`pricing/services.py:169-176`) |
| TL-5 | 🟡 | Kỳ kết thúc sớm có chặn tạo kỳ mới cùng ngày | Không chặn (kỳ `ended_early`, `cancelled` không tính chồng) | CR-5-AC12 hướng dẫn "kết thúc kỳ này và tạo kỳ mới"; kỳ mới không có giá gạch (có kỳ khác trong 7 ngày) đúng L4 |
| TL-6 | 🟡 | `promotion_ends_at` dạng `+07:00` (story) hay UTC `Z` | UTC `Z` qua `iso_utc` | Quy ước API Shop hiện có (`formatting.py:43`, `frontend/lib/types.ts:68`); FE đổi sang giờ VN |
| TL-7 | 🟡 | Sắp xếp Hot deal theo % so với giá niêm yết cần giá niêm yết, nhưng không muốn lộ giá niêm yết khi không đủ điều kiện gạch | BE trả `hot_deal_rank` | Không đưa thêm con số giống "giá cũ" ra Shop khi luật 7 ngày không cho gạch |
| TL-8 | 🟢 | Món "Sắp có" nằm trong `items` hay mảng riêng | Trong `items`, `price: null`, `stock_level: "out"` | Lọc, đếm nhóm, tìm kiếm dùng chung; Shop cũ không vỡ (R10) |
| TL-9 | 🟢 | Đơn vị hiển thị trên đơn đã đặt | Chụp vào `bundle_snapshot` | Lộc đổi chữ sau này không đổi đơn cũ; không cần migration |
| TL-10 | 🟢 | Kiểm "giá khuyến mãi < niêm yết" ở một ngày hay mọi ngày | Mọi ngày trong kỳ khi tạo/sửa; ngày niêm yết bị hạ sau đó thì ngày đó không tính khuyến mãi | BR-DM-39 "nhỏ hơn niêm yết từng ngày" |

## 10. Thứ tự làm, deploy và tương thích

Chi tiết phạm vi file từng lô ở `02c-giao-viec.md`.

```
Lô 0  nền: model, migration, settings, hàm chữ cấm             (BE)        → migrate staging
Lô A  CR-1, CR-2, CR-3, CR-4  cây nhóm, Shop cha thấy con      (BE ∥ ERP FE ∥ Shop FE)   ┐ song song
Lô B  CR-5, CR-6              kỳ khuyến mãi, cảnh báo giá vốn  (BE ∥ ERP FE)             ┘
Lô C  CR-7, CR-8, CR-9        giá bán hôm nay, Hot deal, đơn, trần (BE ∥ Shop FE ∥ ERP đơn)   BE sau A-BE, Shop FE sau A-Shop; gộp main sau B
Lô D  CR-10, CR-11            hũ, Sắp có                       (ERP FE sau A + B, song song C; BE và Shop FE sau C)
Lô E  CR-12                   chữ cấp đông, chính sách Hot deal (mkt-brand; soạn ngay, sửa file theo 02c)
Lô F  CR-13                   vận hành staging → Ready UAT → Duy duyệt → production
```

- **Deploy staging mỗi lô:** API (`backend`) trước, rồi Shop, rồi ERP. Chỉ lô 0 cần `migrate` (5 migration một lần). Các lô sau
  không có migration; nếu dev phát hiện cần thêm field thì ghi "Lệch thiết kế", dừng lô.
- **Production (sau QA tổng và Duy duyệt):** migrate 5 migration → API → Shop → ERP → Lộc dựng cây, chuyển món (CR-13). Giữa lúc API mới
  và Shop cũ: Shop cũ thấy `price` là giá khuyến mãi (không gạch), món "Sắp có" hiện "—" + "Liên hệ" và không đặt được; không có lỗi.
  Dữ liệu kỳ khuyến mãi và món "Sắp có" trên production chỉ tạo **sau** khi Shop mới lên.
- FE mỗi lô làm trên mock theo contract §3 trước, rồi chạy lại với `NEXT_PUBLIC_USE_MOCK=0` trên worktree điều phối khi BE lô đó có.

## 11. Test bắt buộc theo story (be-dev, fe-dev, QA)

| Story | BE (Django `TestCase`, file mới trừ khi ghi khác) | FE |
|---|---|---|
| lô 0 | `apps/catalog/items/tests/test_public_claim.py` (chữ cấm, không dấu, hoa thường); `apps/catalog/items/tests/test_promotion_models.py` (mặc định field, không quyền xoá); migration 0011, 0014 có dữ liệu cũ → `sort_order = 0`, `description = ""`, `sale_status = "ON_SALE"` (theo mẫu `test_itemgroup_slug_migration.py`) (CR-1-AC14) | — |
| CR-1 | `items/tests/test_item_group_tree.py`: AC1–AC15. Sửa test cũ chỉ nơi tập khoá đổi (8→9 khoá) và nơi POST nhóm với cha cấp 2 nay 400 | `catalog.test.ts`: nhãn "Cha › Con", lọc ô cha, khoá khi có con, kiểm `sort_order`, đếm mô tả |
| CR-2 | `items/tests/test_shop_category_tree.py`: AC1, AC2, AC4 (6 = 1+4+1), AC5, AC8, AC9 (tập khoá), AC10 (405), AC13, dữ liệu cũ 3 cấp và vòng → 200 | `test-catalog-view.mjs`: cha gồm con, con chỉ con, dữ liệu phẳng như cũ, thứ tự; e2e AC1, AC2, AC3, AC6, AC7, AC11, AC12 (ảnh 360, 1280) |
| CR-3 | `item_files/tests/test_group_tree_import.py`: AC4–AC6; AC7 (403) | `catalog.test.ts`: câu nhắc có/không (AC2, AC3); ảnh AC1, AC2 |
| CR-4 | hồi quy: catalog có hũ BUNDLE ở Ngâm tương và combo ở nhóm `combo` → `group.slug` đúng | `test-catalog-view.mjs` + e2e: AC1–AC5 |
| CR-5 | `promotions/tests/test_promotion_api.py`: AC1–AC22 (AC17 bằng `mock.patch` giờ; AC21 bằng user gán quyền trực tiếp, §9 TL-1); `test_promotion_status.py` (5 trạng thái theo ngày VN) | `promotion.test.ts`: nhãn trạng thái, dựng PATCH, chặn sửa bất lợi phía FE, nhắc > 50%; ảnh form, hộp kết thúc sớm |
| CR-6 | `promotions/tests/test_cost_warning.py`: AC1–AC6, combo, lô hết hạn không tính | `promotion.test.ts`: không có khoá thì không hiện câu |
| CR-7 | `pricing/tests/test_selling_price.py`: L4 (AC4, AC5, AC6), AC7, AC8 (biên giờ), AC9, AC12, AC13; `items/tests/test_shop_hot_deal.py`: AC1, AC2 (`hot_deal_rank`), AC3, AC10, AC11, AC14 | `test-catalog-view.mjs`: `deal=hot`, `deal` lạ; e2e AC1, AC2, AC3, AC10, AC16, AC17 |
| CR-8 | `sales/orders/tests/test_price_changed.py`: AC1, AC2, AC3, AC4, AC5, AC6, AC7, AC10; `reports/tests/test_promotion_pnl.py`: AC8 | e2e: giỏ → kết thúc sớm kỳ bằng API → đặt → hộp `PRICE_CHANGED` → "Đặt tiếp" (AC2, AC3, AC11); `test-cart-reconcile.mjs` |
| CR-9 | `sales/orders/tests/test_discount_cap.py` (hàm thuần + tạo đơn): AC1–AC9; `vouchers/tests/test_shop_check.py` thêm AC2, AC3, AC4, AC10 | `test-voucher.mjs`: câu `cap_note` |
| CR-10 | `items/tests/test_display_unit.py`: AC1, AC3, AC4 (FEFO kg), AC5, AC6, AC8; đơn vị chụp trên đơn | `test-quantity.mjs`, e2e AC2, AC7 |
| CR-11 | `items/tests/test_coming_soon.py`: AC1, AC3, AC4 (kiểm mã; ERP `POST` đơn 405), AC6, AC7, AC8, AC9, AC10, AC11 | `test-cart-reconcile.mjs` (AC5); e2e AC2 (ảnh), AC5 |

## 12. Review code

_(Tech Lead ghi REVIEW PASS / REVIEW FAIL theo từng lô sau khi QA APPROVED.)_
