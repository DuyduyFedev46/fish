# Giao việc — Đổi tên và chia lại danh mục Shop (Hot deal, Tươi sống, Cấp đông, Ngâm tương)

```mermaid
flowchart TD
    A["Story và thiết kế đã duyệt"] --> L0["Lô 0: thêm cột mới vào kho dữ liệu"]
    L0 --> M0["Lên staging, chạy thêm cột một lần"]
    M0 --> LA["Lô A: cây mục, Shop bấm cha thấy con, Combo lọc theo mục"]
    M0 --> LB["Lô B: Lộc đặt kỳ khuyến mãi, cảnh báo bán lỗ"]
    M0 --> E1["Lô E: soạn chữ cấp đông và mục Hot deal, Lộc xác nhận"]
    LA --> LC["Lô C: giá khuyến mãi mọi chỗ, báo giá đổi, trần giảm"]
    LB --> LC
    LA --> LDE["Lô D phần ERP: đơn vị hũ, trạng thái Sắp có"]
    LB --> LDE
    LC --> LD["Lô D phần máy chủ và Shop: hũ, Sắp có, chặn đặt"]
    LC --> K["Mỗi lô: điều phối chạy lại kiểm chứng, soát code"]
    LD --> K
    LDE --> K
    E1 --> K
    K --> R{"QA kiểm thật, đạt?"}
    R -->|"Chưa"| LC
    R -->|"Đạt"| S["Gộp main, lên staging cho anh test"]
    S --> F["Lô F: dựng cây, chuyển món, món mẫu trên staging"]
    F --> Q["QA tổng trên staging"]
    Q --> D{"Duy duyệt lên thật?"}
    D -->|"Duyệt"| P["Lên production, Lộc dựng cây và món thật"]
```

> Claude (Tech Lead) · 2026-12-21 (viết lại toàn bộ bản 12/12) · Trạng thái: **SẴN SÀNG CODE** (Duy duyệt story 20/12 tối, "đêm nay anh duyệt hết")
> Người hiện thực: worker Orca `be-dev`, `fe-dev`, `mkt-brand` (Gemini `agy`), `techlead` review, `qa-tester` (Sonnet) từng lô, QA tổng
> (Opus) trước production, theo quy trình lô trong `AGENTS.md`. Điều phối viên tự chạy lại kiểm chứng và tự soát chỗ nhạy cảm trước QA.
> Nhánh: nhánh lô của điều phối viên `claude/shop-category-<lô>` tách từ `origin/main`; worker làm trong worktree Orca riêng. QA APPROVED thì
> commit theo pathspec, gộp `main`, push, deploy staging.

## Điều kiện đầu vào

- `01-analysis.md`, `02-stories.md`, `02b-tech-design.md`: **ĐÃ DUYỆT** (Duy 20/12). Mã story cũ S1…S7 không dùng.
- **Bảng việc** `doc/ops/bang-viec.md`: điều phối viên nhận từng lô (cột Phạm vi file lấy đúng cột "Được sửa" dưới đây) trước khi giao.
  Hai lô đang làm không trùng file; lô nào chạm file của lô khác đang mở thì chờ.
- Migration trên `origin/main`: `catalog` ở `0010`, `sales` ở `0024`, `accounts` ở `0019`. **Chỉ lô 0 tạo migration** (`02b` §4). Lô khác
  thấy cần field mới thì ghi "Lệch thiết kế" trong `03-dev-notes.md` và dừng.
- Việc "App cài từ link" và các hồ sơ 20/12 khác đang giữ `frontend/app/`, `frontend/public/`, `frontend/firebase*.json`,
  `frontend/features/install-prompt/`, `frontend/features/checkout/savedRecipients.ts`: **không** lô nào ở đây sửa các file đó.

## Lô

Ký hiệu cột "Làm sau": lô phải đã **gộp `main`** trước khi bắt đầu. Đường dẫn gốc: `be/` = `backend/apps/`, `shop/` = `frontend/`,
`erp/` = `erp-console/features/`.

| ☐/☑ | Lô | Story | Vai | Được sửa | Không được đụng | Làm sau |
|---|---|---|---|---|---|---|
| ☐ | **0** | nền CR-1, 5, 8, 10, 11 | be-dev | `be/catalog/models/{items.py, promotions.py (mới), __init__.py}`, `be/catalog/migrations/{0011_itemgroup_sort_order_description, 0012_itempromotion, 0013_grant_item_promotion, 0014_item_sale_status_display_unit}.py` (mới), `be/sales/models/orders.py` (chỉ `SalesOrderLine.list_rate`), `be/sales/migrations/0025_salesorderline_list_rate.py` (mới), `backend/config/settings.py` (3 tham số `02b` §2.2 bước 9), `be/catalog/items/public_text.py` (thêm `public_claim_error`), test mới `be/catalog/items/tests/{test_public_claim.py, test_promotion_models.py, test_shop_category_migrations.py}`, `be/catalog/README.md` | serializer, view, service, `shop_api.py`, migration cũ, `be/accounts/`, `frontend/`, `erp-console/`, `doc/decisions.md` | — |
| ☐ | **A-BE** | CR-1, CR-2, CR-3 (test), CR-4 (hồi quy) | be-dev | `be/catalog/items/serializers.py` (**chỉ** `ItemGroupSerializer`), `be/catalog/items/api.py` (**chỉ** `ItemGroupViewSet`), `be/catalog/items/shop_api.py`, `be/catalog/items/README.md`, test mới `be/catalog/items/tests/{test_item_group_tree.py, test_shop_category_tree.py}`, `be/catalog/item_files/tests/test_group_tree_import.py`; sửa test cũ chỉ ở chỗ tập khoá đổi: `be/catalog/items/tests/{test_shop_catalog.py, test_shop_api.py, test_r14_items.py}`, `be/catalog/pricing/tests/test_r14_pricing.py` (ghi tên test đã sửa ở `03-dev-notes.md`) | `ItemSerializer`, `ItemViewSet`, `items/services.py`, `items/filters.py`, `models/`, `migrations/`, `pricing/`, `promotions/`, `item_files/{plan,services}.py`, `be/sales/`, `frontend/`, `erp-console/` | 0 |
| ☐ | **A-ERP** | CR-1, CR-3 (màn) | fe-dev | `erp/catalog/{types.ts, api.ts, mock.ts, catalogModel.ts, messages.ts, catalog.test.ts, catalog.module.css, README.md}`, `erp/catalog/components/{ItemGroupList.tsx, ItemGroupModal.tsx, ItemForm.tsx}` | `ItemDetailScreen.tsx`, `ItemListTab.tsx`, `SetPriceModal.tsx`, `useCatalogList.ts`, `erp/catalog/promotions/`, voucher*, itemFiles*, `erp/orders/`, `backend/`, `frontend/` | 0 (làm trên mock được ngay) |
| ☐ | **A-SHOP** | CR-2, CR-4 | fe-dev | `shop/lib/{types.ts, mock.ts}`, `shop/features/catalog/{catalogView.ts, groupIcon.ts, README.md}`, `shop/features/catalog/components/{CatalogScreen.tsx, CatalogScreen.module.css, ItemDetailScreen.tsx}` (ItemDetailScreen: **chỉ** link nhóm, breadcrumb), `shop/features/home/components/{HomeScreen.tsx, HomeScreen.module.css}`, `shop/components/{shopLinks.ts, ShopFrame.tsx, ShopHeader.tsx, ShopHeader.module.css}`, `shop/components/catalog/{SideFilter.tsx, SideFilter.module.css, CategoryTile.tsx, CategoryTile.module.css}`, `shop/scripts/test-catalog-view.mjs`, `shop/e2e/{shop_seed.py, shop_full_flow.py, shop_general_rules.py, shop_design_screens.py}` | `HomeScreen.tsx` dòng chữ banner (`DEFAULT_BANNER_TITLE`, lô E), `shop/features/home/homeBlocks.ts`, `ProductCard`, `PriceTag`, `AddToCart`, `shop/features/{cart,checkout,content}/`, `shop/lib/api.ts`, `shop/app/`, `shop/public/`, `backend/`, `erp-console/` | 0 (mock được ngay) |
| ☐ | **B-BE** | CR-5, CR-6 | be-dev | `be/catalog/promotions/` (mới: `__init__.py, services.py, serializers.py, api.py, cost_warning.py, README.md, tests/`), `backend/config/api_urls.py` (1 dòng router `catalog/item-promotions`), `be/accounts/capabilities/registry.py` (2 quyền vào `set_price`), `be/catalog/items/filters.py` (`on_promotion`), test registry có sẵn nếu cần cập nhật số quyền | `be/catalog/items/{serializers,api,shop_api,services}.py`, `models/`, `migrations/`, `pricing/`, `be/sales/`, `be/accounts/capabilities/services.py`, `frontend/`, `erp-console/` | 0 |
| ☐ | **B-ERP** | CR-5, CR-6, CR-7-AC7 (câu nhắc ERP) | fe-dev | `erp/catalog/promotions/` (mới: `types.ts, api.ts, mock.ts, promotionModel.ts, messages.ts, promotion.test.ts, promotions.module.css, components/{PromotionSection, PromotionForm, EndPromotionDialog, CancelPromotionDialog}.tsx`), `erp/catalog/components/{ItemDetailScreen.tsx, ItemListTab.tsx, SetPriceModal.tsx}`, `erp/catalog/useCatalogList.ts` (tham số `on_promotion`), `erp/catalog/permissions.ts` (đọc quyền kỳ khuyến mãi) | `erp/catalog/{types.ts, api.ts, mock.ts, catalogModel.ts, messages.ts}` (lô A; kiểu riêng khai trong `promotions/types.ts`), `ItemGroup*`, `ItemForm.tsx`, `erp/orders/`, `backend/`, `frontend/` | 0 (mock được ngay) |
| ☐ | **C-BE** | CR-7, CR-8, CR-9 | be-dev | `be/catalog/pricing/selling.py` (mới), `be/catalog/pricing/tests/test_selling_price.py` (mới), `be/catalog/items/shop_api.py`, `be/catalog/items/tests/test_shop_hot_deal.py` (mới), `be/sales/orders/{services.py, shop_api.py, shop_errors.py, discount_cap.py (mới), serializers.py (chỉ `OrderLineSerializer.list_unit_price`)}`, `be/sales/orders/tests/{test_price_changed.py, test_discount_cap.py}` (mới), `be/catalog/vouchers/shop_api.py`, `be/catalog/vouchers/tests/test_shop_check.py`, `be/reports/tests/test_promotion_pnl.py` (mới), README của `pricing/`, `sales/orders/` | `pricing/services.py` (giữ `effective_price`), `vouchers/services.py` (trần riêng mã giữ nguyên), `be/reports/services.py`, `promotions/`, `items/{serializers,api,services}.py`, `models/`, `migrations/`, `frontend/`, `erp-console/` | A-BE (bắt đầu); **gộp main** sau B-BE (e2e lô C tạo kỳ qua API) |
| ☐ | **C-SHOP** | CR-7, CR-8, CR-9 | fe-dev | `shop/lib/{types.ts, mock.ts, api.ts}`, `shop/features/catalog/{catalogView.ts, cardItem.ts, useSearchSuggest.ts}`, `shop/features/catalog/components/{CatalogScreen.tsx, CatalogScreen.module.css, ItemDetailScreen.tsx, ItemDetailScreen.module.css}`, `shop/features/home/components/{HomeScreen.tsx, HomeScreen.module.css}`, `shop/components/{ShopFrame.tsx, ShopHeader.tsx, CartContext.tsx}`, `shop/components/catalog/{ProductCard.tsx, ProductCard.module.css, PriceTag.tsx, PriceTag.module.css, SideFilter.tsx, CategoryTile.tsx}`, `shop/components/search/SearchSuggest.tsx`, `shop/features/cart/{reconcile.ts, voucherView.ts, useVoucher.ts}`, `shop/features/cart/components/{CartScreen.tsx, CartScreen.module.css}`, `shop/features/checkout/priceChanged.ts` (mới), `shop/features/checkout/components/{CheckoutScreen.tsx, CheckoutScreen.module.css}`, `shop/scripts/{test-catalog-view.mjs, test-cart-reconcile.mjs, test-voucher.mjs}`, `shop/e2e/{shop_seed.py, shop_full_flow.py, shop_general_rules.py}` | `DEFAULT_BANNER_TITLE` (lô E), `homeBlocks.ts`, `AddToCart.tsx`, `lib/quantity.ts`, `features/checkout/{savedRecipients.ts, reorder.ts}`, `features/content/`, `shop/app/`, `shop/public/`, `backend/`, `erp-console/` | A-SHOP |
| ☐ | **C-ERP** | CR-8-AC9 (Should) | fe-dev | `erp/orders/{api.ts, orderDetailModel.ts, orderDetailModel.test.ts, orders.module.css}`, `erp/orders/components/OrderDetailScreen.tsx` | `erp/catalog/`, mọi file khác của `erp/orders/`, `backend/`, `frontend/` | 0 (mock theo `02b` §3.8) |
| ☐ | **D-ERP** | CR-10, CR-11 (màn ERP) | fe-dev | `erp/catalog/{types.ts, api.ts, mock.ts, catalogModel.ts, messages.ts, catalog.test.ts, catalog.module.css}`, `erp/catalog/components/{ItemForm.tsx, ItemDetailScreen.tsx}` | `erp/catalog/promotions/`, `ItemGroup*`, `ItemListTab.tsx`, `SetPriceModal.tsx`, `erp/orders/`, `backend/`, `frontend/` | A-ERP và B-ERP (chạy song song lô C được) |
| ☐ | **D-BE** | CR-10, CR-11 | be-dev | `be/catalog/items/serializers.py` (**chỉ** `ItemSerializer`), `be/catalog/items/api.py` (**chỉ** `ItemViewSet.perform_update`), `be/catalog/items/{services.py, shop_api.py}`, `be/sales/orders/{services.py (chỉ `_bundle_components`), shop_payload.py, serializers.py (chỉ `OrderLineSerializer.unit`)}`, test mới `be/catalog/items/tests/{test_display_unit.py, test_coming_soon.py}`, README `items/` | `ItemGroupSerializer`, `pricing/selling.py` (lô C đã trả None cho "Sắp có"; cần sửa thì báo), `promotions/`, `models/`, `migrations/`, `frontend/`, `erp-console/` | C-BE |
| ☐ | **D-SHOP** | CR-10, CR-11 | fe-dev | `shop/lib/{types.ts, mock.ts, quantity.ts}`, `shop/features/catalog/{catalogView.ts, cardItem.ts, useSearchSuggest.ts}`, `shop/features/catalog/components/{ItemDetailScreen.tsx, ItemDetailScreen.module.css, CatalogScreen.tsx}`, `shop/components/catalog/{ProductCard.tsx, ProductCard.module.css, AddToCart.tsx, AddToCart.module.css, PriceTag.tsx, StockBadge.tsx}`, `shop/components/CartContext.tsx`, `shop/features/cart/{reconcile.ts, useCartActions.ts}`, `shop/features/cart/components/CartScreen.tsx`, `shop/features/checkout/reorder.ts`, `shop/features/checkout/components/CheckoutScreen.tsx`, `shop/features/content/components/ArticleItems.tsx`, `shop/features/home/components/HomeScreen.tsx` (chỉ combo nổi bật "/ combo" → `unit`), `shop/scripts/{test-quantity.mjs, test-cart-reconcile.mjs, test-catalog-view.mjs}`, `shop/e2e/{shop_seed.py, shop_full_flow.py, shop_general_rules.py}` | `DEFAULT_BANNER_TITLE`, `homeBlocks.ts`, `features/content/` khác `ArticleItems.tsx`, `features/checkout/savedRecipients.ts`, `shop/app/`, `shop/public/`, `backend/`, `erp-console/` | C-SHOP (và D-BE để chạy e2e thật) |
| ☐ | **E1** | CR-12 (soạn) | mkt-brand | `doc/features/2026-12-12-shop-category-rename/06-marketing.md` (mới: bảng trước → sau cho từng file:dòng ở CR-12, câu mục "Hot deal" Chính sách thanh toán theo `05-phap-ly` §1.5, chỗ Lộc ghi (L) + ngày) | mọi file code | — (bắt đầu ngay) |
| ☐ | **E2** | CR-12 (sửa file) | mkt-brand | `be/content/management/shop_content/{pages.json, categories.json, posts.json}`, `be/content/management/commands/load_shop_content.py` (**chỉ** nếu lệnh đang ghi đè bài đã có: thêm bỏ qua, CR-12-AC4), test của lệnh đó, `shop/features/home/homeBlocks.ts`, `shop/features/content/components/KitchenListView.tsx`, `shop/features/content/mock.ts`, `shop/e2e/shop_content_pages.py` | `HomeScreen.tsx`, `ArticleItems.tsx`, `be/catalog/`, `be/sales/`, `erp-console/`; **không** chạy lệnh nạp trên staging/production khi bài đã có | E1 có (L) của Lộc cho từng dòng |
| ☐ | **E3** | CR-12 (chữ banner) | mkt-brand | `shop/features/home/components/HomeScreen.tsx` (**chỉ** hằng `DEFAULT_BANNER_TITLE`, dòng 38) | mọi file khác | E1 (L) và D-SHOP |
| ☐ | **F** | CR-13 | vận hành (điều phối viên + Lộc) | Không code. Staging: dựng cây bằng màn Nhóm hàng; chuyển món bằng màn món/file Excel; tạo 3 hũ "Sắp có" + 1 hũ đang bán **dữ liệu giả**; 2 kỳ khuyến mãi thử (một đủ 7 ngày giá cũ, một không); chụp lãi lỗ, giá niêm yết, mức tồn 6 món trước và sau (CR-13-AC5); sửa CMS staging bằng màn CMS ERP theo `06-marketing.md`; sheet FIX WEB dòng 11 → "Ready UAT" | DB production (chờ Duy duyệt), sửa thẳng DB, data migration chứa tên nhóm/mã món, dữ liệu giả trên production | A…E đã lên staging |

### Song song và thứ tự

```
0 ──► A-BE ──┬──────────────► C-BE ──► D-BE
  │          │                  (gộp sau B-BE)
  ├─► B-BE ──┘
  ├─► A-ERP ─┬─► D-ERP   (song song lô C)
  ├─► B-ERP ─┘
  ├─► A-SHOP ──► C-SHOP ──► D-SHOP ──► E3
  ├─► C-ERP
E1 ─► E2 (song song mọi lô) ; F sau khi A…E lên staging
```

- Chạy được cùng lúc sau lô 0: **A-BE ∥ B-BE ∥ A-ERP ∥ B-ERP ∥ A-SHOP ∥ C-ERP ∥ E1/E2** (phạm vi file tách rời, đã soát chéo bảng trên).
- FE không chờ BE: dựng trên mock theo `02b` §3, rồi chạy lại `NEXT_PUBLIC_USE_MOCK=0` trên worktree điều phối khi BE cùng story đã gộp.
- e2e Shop dùng cổng cố định 8000/3000/3100: **một lúc một worker** (A-SHOP, C-SHOP, D-SHOP, E2 xếp hàng).
- `shop_seed.py`: A-SHOP dựng cây mới (Tươi sống 1 › Combo 1, Cá 2, Hải sản 3; Cấp đông 2; Ngâm tương 3), chuyển `TOM-SU-1`, `MUC-ONG`,
  `BACH-TUOC`, `GHE-XANH` sang Hải sản, `CA-HOI-NU` sang Cấp đông, để nhóm cũ rỗng (ca link cũ CR-2-AC6). C-SHOP thêm 2 kỳ khuyến mãi
  (CA-THU đủ 7 ngày giá cũ, TOM-SU-1 đổi giá niêm yết 4 ngày trước). D-SHOP thêm hũ "Sắp có" và hũ đang bán (dữ liệu giả).

### Deploy staging và migrate

| Lô gộp main | Migrate staging | Thứ tự deploy |
|---|---|---|
| 0 | **Có**: `catalog 0011–0014`, `sales 0025` (một lần) | API |
| A, B, C, D | Không | API trước → Shop → ERP (lô nào không đổi Shop/ERP thì bỏ bước đó) |
| E2 | Không (sửa CMS staging bằng màn CMS ERP, không chạy lệnh nạp đè) | Shop |
| E3 | Không | Shop |
| **Production** (sau QA tổng APPROVED và Duy duyệt) | Có: 5 migration trên | migrate → API → Shop → ERP → F trên production (Lộc, tài khoản Chủ) |

Shop cũ còn cache gặp API mới không vỡ (`02b` §8 R10, §10). Tạo kỳ khuyến mãi và món "Sắp có" trên production chỉ sau khi Shop mới đã lên.

## Mỗi lô: điều kiện xong

**Lệnh kiểm chứng** (worker dán 20 dòng cuối vào `03-dev-notes.md`; điều phối viên chạy lại trước QA):

```bash
# BE (lô 0, A-BE, B-BE, C-BE, D-BE, E2 nếu sửa lệnh nạp)
cd backend && DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py collectstatic --noinput   # một lần
cd backend && DJANGO_SECRET_KEY=test .venv/bin/python manage.py test apps.catalog apps.sales apps.reports --parallel 1   # nhanh, khi đang làm
cd backend && DJANGO_SECRET_KEY=test .venv/bin/python manage.py test --parallel 1 && .venv/bin/python manage.py makemigrations --check --dry-run
# phải thấy "Ran N tests ... OK" và "No changes detected"

# ERP (A-ERP, B-ERP, C-ERP, D-ERP)
cd erp-console && npm ci && npx tsc --noEmit && npm test && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build

# Shop (A-SHOP, C-SHOP, D-SHOP, E2, E3)
cd frontend && npm ci && npx tsc --noEmit && node scripts/test-catalog-view.mjs && node scripts/test-cart-reconcile.mjs \
  && node scripts/test-voucher.mjs && node scripts/test-quantity.mjs \
  && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build
python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow     # E2 thêm --suite content_pages

# Mọi lô
python3 scripts/check_naming.py && python3 scripts/sync_ai_workspace.py --check && python3 scripts/test_ai_guard.py
```

`npm ci` phải sạch (không `--legacy-peer-deps`). Không sửa `adapter/` nên không chạy `pytest` adapter.

**Test bắt buộc** (chi tiết theo AC ở `02b` §11, rủi ro ở `02b` §8):
- Phân quyền theo từng vai (`manager`, `warehouse_staff`, `delivery_staff`, `customer_service`, user không Group → 403; khách → 401; dữ
  liệu và AuditLog không đổi): nhóm (A-BE), kỳ khuyến mãi gồm `preview`, `end`, `cancel` (B-BE), `sale_status`, `display_unit` (D-BE).
- Không rò giá vốn: tập khoá chính xác của `/api/shop/catalog/` (gốc 3, nhóm 6, món 17, `group` 3); `below_cost_warning` chỉ khi có
  `inventory.view_costprice`, tập khoá khác đúng 1 khoá (B-BE); `FORBIDDEN_KEYS` mọi độ sâu; AuditLog không có giá vốn.
- Không rò dữ liệu cá nhân: `PRICE_CHANGED` và catalog không có tên, SĐT, địa chỉ; ghi chú kết thúc sớm chặn dãy số giống SĐT; test,
  mock, e2e chỉ dữ liệu giả.
- Ca ngoài đường thuận đã ghi trong từng AC (cấp 3 xuôi/ngược, vòng, trùng tên, "Hot deal", chữ cấm; giá ≥ niêm yết, số lẻ, thiếu ngày,
  ngày qua, chồng kỳ, thiếu niêm yết; sửa bất lợi kỳ đang chạy; biên 23:59:59 giờ VN; giá đổi giữa giỏ và đặt; mã bị cắt về 0; món
  "Sắp có" gọi thẳng API; Shop cũ không gửi `expected_rate`; lỗi mạng).
- Giao diện 📷: Playwright hoặc ảnh 360 + 1280 cho CR-2-AC1, AC2, AC12 · CR-4-AC5 · CR-7-AC1, AC2, AC3, AC16 · CR-8-AC11 · CR-10-AC2 ·
  CR-11-AC2 · CR-12-AC2 · CR-13-AC1; ERP: ảnh màn Nhóm hàng dạng cây (CR-1-AC3), form khuyến mãi có nhắc và cảnh báo (CR-5-AC10, CR-6-AC1).

**Soát và QA:**
- Điều phối viên tự soát diff: giá vốn (`cost_warning.py` là chỗ duy nhất đọc `landed_unit_cost`), dữ liệu cá nhân, phân quyền
  (`registry.py`, migration 0013), migration chỉ thêm, lệch `02b`; grep "Tươi sống", "Cấp đông", "Ngâm tương" ngoài test/mock/e2e/CMS
  JSON phải rỗng (`02b` R7).
- `techlead` review diff, ghi REVIEW PASS/FAIL ở `02b` §12; `qa-tester` APPROVED ở `04-qa-report.md` (không PASS bằng đọc code).
- QA đạt + gộp `main` → điều phối viên deploy staging (thứ tự bảng trên). Trước production: **QA tổng** (worker Opus, vai `qa-tester`)
  hồi quy toàn bộ trên staging sau lô F.

## Bảng truy vết AC → lô

Mọi AC của story **Must** (CR-1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13) có lô phụ trách; Should (CR-3, CR-8-AC9, CR-11-AC6 phần ô tự công bố)
cũng có lô. "BE" là test Django, "FE" là test FE/e2e/ảnh.

| AC | Lô phụ trách | Ghi chú |
|---|---|---|
| CR-1-AC1, AC2, AC4…AC12, AC15 | A-BE (BE) · A-ERP (form, lỗi trường) | AC10 dùng `public_claim_error` của lô 0 |
| CR-1-AC3 | A-BE (thứ tự list) · A-ERP (cây, 📷 ERP) | |
| CR-1-AC13 | A-BE (403) · A-ERP (ẩn nút) | |
| CR-1-AC14 | 0 (migration) | |
| CR-2-AC1, AC2, AC12 (📷) | A-BE (thứ tự, mô tả) · A-SHOP (ô, chip, ảnh 360/1280) | |
| CR-2-AC3, AC6, AC7, AC11 | A-SHOP | AC6 trang trống gợi ý |
| CR-2-AC4, AC5, AC9, AC10, AC13 | A-BE | AC9 tập khoá nhóm 6; khoá món đủ 17 kiểm lại ở C-BE |
| CR-2-AC8 | A-BE (`stock_level`) · A-SHOP (cuối danh sách) | |
| CR-3-AC1…AC3 (Should) | A-ERP | |
| CR-3-AC4…AC7 (Should) | A-BE | test file Excel hồi quy |
| CR-4-AC1…AC5 | A-SHOP (lọc, chuyển `?type=combo`, 📷 AC5) · A-BE (hồi quy `group.slug`) | |
| CR-5-AC1…AC9, AC11…AC17, AC19, AC22 | B-BE · B-ERP (form, nhãn, hộp kết thúc sớm) | AC17 `mock.patch` giờ |
| CR-5-AC10 | B-BE (`over_half_warning`, 201) · B-ERP (câu nhắc) | |
| CR-5-AC18 | B-BE (`?item=`, `on_promotion`) · B-ERP (lịch sử, cột) | |
| CR-5-AC20 | B-BE (403) · B-ERP (ẩn nút) | |
| CR-5-AC21 | B-BE (user gán quyền trực tiếp) | Uỷ qua màn Phân quyền **không** làm được: `set_price` là `owner_only` (`02b` §9 TL-1); Duy quyết nếu muốn mở |
| CR-6-AC1…AC6 | B-BE (`cost_warning.py`, tập khoá) · B-ERP (câu cảnh báo chỉ khi có khoá) | AC6 phần Shop kiểm lại ở C-BE |
| CR-7-AC1…AC3, AC16 (📷) | C-BE (`hot_deal_count`, `hot_deal_rank`, giá) · C-SHOP (ô, thẻ, trang món, ảnh) | |
| CR-7-AC4…AC6, AC8, AC9, AC12, AC13 | C-BE (`selling.py`) | AC8 biên giờ |
| CR-7-AC7 | C-BE (ngày niêm yết ≤ khuyến mãi) · B-ERP (`SetPriceModal` câu nhắc) | |
| CR-7-AC10, AC11, AC17 | C-SHOP · C-BE (AC11 `stock_level`) | |
| CR-7-AC14 | C-BE (tập khoá 17) | |
| CR-7-AC15 | C-SHOP · QA soát chữ | L9 |
| CR-8-AC1…AC7, AC10 | C-BE · C-SHOP (giỏ, hộp giá đổi) | AC7 phần "Sắp có" kiểm lại ở D-BE |
| CR-8-AC8 | C-BE (`reports/tests/test_promotion_pnl.py`) | |
| CR-8-AC9 (Should) | C-BE (`list_unit_price`) · C-ERP | |
| CR-8-AC11 (📷) | C-SHOP | |
| CR-9-AC1…AC9 | C-BE (`discount_cap.py`, tạo đơn, kiểm mã) · C-SHOP (câu `cap_note`) | TL-3 mã cắt về 0 không giữ lượt |
| CR-9-AC10 | C-BE | |
| CR-10-AC1, AC3, AC4, AC5, AC6, AC8 | D-BE · D-ERP (ô đơn vị combo) | |
| CR-10-AC2 (📷) | D-BE (đơn vị chụp trên đơn) · D-SHOP · D-ERP | |
| CR-10-AC7 | A-SHOP (lọc nhóm) · D-SHOP (e2e có hũ) | |
| CR-11-AC1, AC3, AC4, AC7…AC11 | D-BE · D-ERP (trạng thái bán, lỗi) | AC3, AC4 dựa trên `selling_price` = None (C-BE) |
| CR-11-AC2, AC5 | D-SHOP | AC2 cần ảnh 📷 |
| CR-11-AC6 (Must phần mở bán; Should ô tự công bố) | D-BE · D-ERP | |
| CR-12-AC1 | E1 | Lộc ghi (L) |
| CR-12-AC2, AC5, AC6 | E2 · E3 | AC2 cần ảnh 📷 |
| CR-12-AC3 | E1 (câu) · F (sửa CMS staging/production bằng màn CMS ERP) | |
| CR-12-AC4 | E2 (lệnh nạp không ghi đè) · F | |
| CR-13-AC1…AC8, AC10 | F | AC7 điều phối viên soát diff mọi lô |
| CR-13-AC9 | F (production, sau Duy duyệt) | |

## Điểm dừng hỏi Duy

Duy đã duyệt hết đêm 20/12, không có điểm dừng thường. Chỉ dừng khi:
- Contract/thiết kế không khớp code → ghi "Lệch thiết kế" trong `03-dev-notes.md`, dừng lô, báo Tech Lead chốt (sửa code hay sửa `02b`).
- Cần migration ngoài lô 0, cần mở quyền mới (kể cả bỏ `owner_only` của `set_price` hoặc tách năng lực "Đặt giá khuyến mãi", `02b` §9 TL-1).
- Lộc chưa xác nhận câu chữ lô E (dòng đó giữ nguyên, không chặn lô khác).
- Production: chỉ sau QA tổng APPROVED và Duy duyệt; lô F trên production làm bằng tài khoản Chủ, không dùng dữ liệu giả.
- Cập nhật `doc/business-process-spec.md` với BR-DM-34…44 và sửa BR-DM-01: điều phối viên hỏi Duy trước khi ghi.
