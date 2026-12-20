# Ghi chú triển khai — Đổi tên và chia lại danh mục Shop (Hot deal, Tươi sống, Cấp đông, Ngâm tương)

```mermaid
flowchart TD
  A["Nhận việc theo từng lô đã duyệt"] --> B["Viết kiểm thử và hiện thực đúng phạm vi tệp"]
  B --> C{"Cổng kiểm chứng đạt?"}
  C -- "chưa" --> B
  C -- "đạt" --> D["Ghi mục của lô vào cuối tệp ghi chú này"]
  D --> E["Điều phối chạy lại kiểm chứng, soát mã và kiểm thử"]
  E --> F{"Duy duyệt lên thật?"}
  F -- "duyệt" --> G["Đưa lên môi trường thật, Lộc dựng cây và món thật"]
```

> Hồ sơ: `doc/features/2026-12-12-shop-category-rename/` · Nhiều lô cùng ghi vào tệp này — mỗi lô chỉ thêm mục riêng của mình ở cuối tệp.

---

## Lô E1 — Soạn lại chữ công khai "cấp đông" và mục "Hot deal" Chính sách thanh toán (`CR-12` phần soạn)

> Vai: `mkt-brand` (Gemini 4 Carbon) · Ngày: 2026-12-21 · Story/AC phụ trách: **CR-12-AC1**, **CR-12-AC3** (`02c-giao-viec.md:63, 189, 191`).

### 1. Đã làm gì

- Tạo mới `doc/features/2026-12-12-shop-category-rename/06-marketing.md` (có khối `mermaid` ngay dưới tiêu đề, trạng thái `CHỜ DUYỆT`):
  - **Cập nhật thông điệp & giọng văn** sang *"hải sản tươi và cấp đông, mua theo lô tại cảng"* theo quyết định `doc/decisions.md:320-323` và chốt N2 (`01-analysis.md:365`), không gõ cụm `"tươi sống"` hay `"cá tươi"` trong thân bài CMS để không kích hoạt `DEFAULT_BLOCKED_CLAIMS` (`backend/apps/content/body/scan.py:82-93`) và `BLOCKED` của E2E (`frontend/e2e/shop_content_pages.py:22`).
  - **Bảng Trước → Sau trỏ đúng từng `file:dòng` của `CR-12` (`CR-12-AC1`):**
    - `backend/apps/content/management/shop_content/pages.json:9, 32, 56, 58, 64, 68, 76, 78, 282, 289, 297, 302` (12 vị trí; bổ sung dòng `:68` `"2. **Giữ đông theo lô.**"` → `"2. **Giữ lạnh theo lô.**"` ngay trong trang `gioi-thieu` để `/about/` không sót khẳng định mọi lô đều giữ đông).
    - `backend/apps/content/management/shop_content/categories.json:7, 12` (giữ dòng `:7` chuyên mục `Rã đông`; đổi dòng `:12` chuyên mục `Món hấp`).
    - `backend/apps/content/management/shop_content/posts.json:10, 12, 26, 36, 46, 56, 58, 75, 78, 96, 99` (giữ 5 dòng thuộc 2 bài mẹo rã đông cá/tôm `:10, 12, 26, 36, 46` theo `CR-12-AC2`; đổi `seo_description` `:56, 75, 96` và bổ sung 3 dòng thân bài/nguyên liệu tương ứng `:58, 78, 99` của 3 bài nấu mực ống, cá thu nay thuộc mục Tươi sống).
    - Chữ giao diện cứng FE: `frontend/features/home/homeBlocks.ts:148`, `frontend/features/home/components/HomeScreen.tsx:38`, `frontend/features/content/components/KitchenListView.tsx:25, 27`.
    - Bản dữ liệu giả đồng bộ 1–1: `frontend/features/content/mock.ts:20, 25, 40, 199, 270, 271, 281, 315, 365, 376, 791, 814, 1396, 1410, 1509, 1531, 1596, 1618, 1632, 1700, 1721, 1797, 1818, 1892, 1893, 1898, 1907, 1908, 1916` (29 dòng cụ thể tách từ dải dòng trong `CR-12`).
    - Mọi dòng đều có ô `[ ] Chờ (L) — ngày: …` để Lộc xác nhận trước khi chạy lô E2, E3 và lô F.
  - **Soạn mục mới `## 6. Hot deal` trong trang `thanh-toan` (`CR-12-AC3`):** bám nguyên văn khung `05-phap-ly.md` §1.5 (`:119`), `BR-DM-41` và câu bắt buộc ở `CR-12-AC3` (*"Mã giảm giá dùng được cùng Hot deal; tổng giảm của đơn tối đa 50% giá niêm yết."*), kèm làm rõ chữ *"ưu đãi tự động khác"* tại `pages.json:158` (`## 5. Mã giảm giá`), đánh số lại `## 7. Hoá đơn`, viết sẵn cả đoạn JSON cho `pages.json` lẫn khối thân bài cho `frontend/features/content/mock.ts`.
  - **Tổng hợp câu mô tả mục ERP** (`Tươi sống`, `Cấp đông`, `Ngâm tương`) và bảng đối chiếu câu giao diện Hot deal / Ngâm tương (`CR-7`, `CR-8`, `CR-9`, `CR-11`) kèm quy trình sửa tay qua màn Nội dung ERP không ghi đè bài đã sửa (`CR-12-AC4`).

### 2. Giả định & phát hiện gửi điều phối viên (không lệch thiết kế lô E1)

- Không sửa bất kỳ tệp code nào trong lô E1 (đúng quy định *"Không được đụng: mọi file code"*). Không phát sinh lệch hợp đồng API ở `02b-tech-design.md`.
- **Phát hiện cần điều phối viên lưu ý trước khi giao lô E2 / E3 (ghi chi tiết ở Mục 5 `06-marketing.md`):**
  1. `frontend/components/ShopFooter.tsx:213` đang có câu hiển thị ở chân trang F1 trên mọi màn: `"Hải sản cấp đông theo lô, giá tính theo kg, giao tận nhà."` — chưa có trong cột *"Được sửa"* của E2/E3 ở `02c:64-65`, cần mở phạm vi nếu muốn ảnh chụp `CR-12-AC2` sạch hoàn toàn câu này.
  2. `frontend/app/about/AboutScreen.tsx:272` đang có huy hiệu `"Hải sản cấp đông theo lô"` ngay trên H1 của `/about/`, cùng nhóm metadata SEO ở `frontend/app/{layout.tsx:23,27, page.tsx:7,9, about/page.tsx:10, shop/layout.tsx:6,7, install-app/page.tsx:8}` và `frontend/lib/siteUrl.ts:29`. Hiện `frontend/app/` đang khoá bởi các hồ sơ 20/12 khác (`02c:42`); đã soạn sẵn câu thay thế kèm ô `(L)` ở Mục 5.1 để sửa ngay khi hết khoá.
  3. Khi lô E2 sửa `homeBlocks.ts:148`, tệp kiểm thử `frontend/scripts/test-home-content.mjs:54, 57, 94-96, 108, 116` cần được thêm vào phạm vi *"Được sửa"* của lô E2. Khi lô E3 sửa `HomeScreen.tsx:38` (`DEFAULT_BANNER_TITLE`), tệp `frontend/e2e/shop_general_rules.py:703, 715, 716, 728` cần được cập nhật cùng.

### 3. Hàm và nguồn trong repo đã đọc để đối chiếu (`file:line`)

- Kiểm chữ công khai mặt hàng & nhóm hàng: `public_text_error` tại `backend/apps/catalog/items/public_text.py:27-38`, `has_long_digit_run` tại `backend/apps/common/pii.py:48-58`.
- Máy quét cảnh báo và cụm chặn CMS: `DEFAULT_BLOCKED_CLAIMS`, `_get_cost_keywords`, `_scan_text_for_warnings`, `scan_entry_warnings` tại `backend/apps/content/body/scan.py:64-95, 140-281`; `CONTENT_COST_KEYWORDS` tại `backend/config/settings.py:373-380`.
- Lệnh nạp nội dung CMS (cơ chế bỏ qua bài đã sửa tay & kiểm `blocked_claims`): `Command._load_categories`, `Command._check_texts`, `Command._process_one` tại `backend/apps/content/management/commands/load_shop_content.py:163-176, 252-263, 306-341`.
- Bộ dựng khối trang chủ FE: `commitmentIcon`, `parseBanner`, `parseCommitments`, `fallbackStripText` tại `frontend/features/home/homeBlocks.ts:70-149`.
- Bộ kiểm cụm cấm E2E nội dung: `BLOCKED` tại `frontend/e2e/shop_content_pages.py:22`.

### 4. Kết quả cổng kiểm chứng

1. **Kiểm khối Mermaid đầu tệp, khớp 75 dòng bảng / 72 mốc `file:dòng` với tệp nguồn thật và chạy toàn bộ câu `"Sau"` qua `public_text_error` + `_scan_text_for_warnings` + L9 + `E2E_BLOCKED`:**

```text
Mermaid header check: OK
Verified 75 table rows (72 file:line anchors): ALL file:line references and ALL public text / CMS / L9 / E2E checks PASSED!
```

2. **Chạy `python3 scripts/check_naming.py && python3 scripts/sync_ai_workspace.py --check && python3 scripts/test_ai_guard.py`:**

```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
sync_ai_workspace: OK - 0 file, 21 liên kết khớp .claude/.
48/48 ca đúng, định dạng Claude và Antigravity đúng
```

## Lô 0 — Nền dữ liệu, tham số cấu hình và kiểm chữ công khai (BE — nền CR-1, CR-5, CR-8, CR-10, CR-11)

### 1. Tệp đã thêm / sửa

- `backend/apps/catalog/models/items.py`:
  - `ItemGroup`: thêm `sort_order` (`PositiveIntegerField`, mặc định `0`) và `description` (`CharField`, `max_length=200`, `blank=True`, mặc định `""`); giữ nguyên `Meta.ordering = ["name"]` để không sinh `AlterModelOptions` (`02b` §3.5, §4).
  - `Item`: thêm `SaleStatus` (`ON_SALE` / `COMING_SOON`), `sale_status` (mặc định `"ON_SALE"`), `display_unit` (`max_length=10`, mặc định `""`), `self_declaration_no` (`max_length=60`, mặc định `""`), `self_declaration_date` (`DateField`, `null=True, blank=True`).
- `backend/apps/catalog/models/promotions.py` (mới) và `backend/apps/catalog/models/__init__.py`:
  - Model `ItemPromotion` (`item` FK `PROTECT` `related_name="promotions"`, `sale_price` `Decimal(14,2)`, `start_date`, `end_date`, `ended_at`, `cancelled_at`, `end_reason` `out_of_stock`/`other`, `end_reason_note` `max_length=200` kèm validator `validate_end_reason_note` chặn dãy ≥ 9 chữ số bằng `has_long_digit_run`, `created_by` FK `PROTECT` nullable, `created_at`).
  - `Meta`: `ordering = ["-start_date", "-id"]`, `default_permissions = ("add", "change", "view")` (không có quyền xoá — bất biến 3), `indexes = [Index(fields=["item", "start_date"])]`, `verbose_name = "Giá khuyến mãi"`.
  - Ba phương thức thuần dùng chung cho lô B và lô C: `status_at(now=None) -> str` (5 trạng thái `scheduled` / `running` / `ended` / `ended_early` / `cancelled` theo ngày Việt Nam), `is_in_effect(now=None) -> bool`, `effective_end_date() -> date`.
- `backend/apps/sales/models/orders.py`:
  - `SalesOrderLine`: thêm `list_rate` (`DecimalField(14, 2)`, `null=True, blank=True`) chụp giá niêm yết lúc đặt; đơn cũ giữ `None`.
- `backend/config/settings.py`:
  - Thêm 3 tham số đọc từ biến môi trường cạnh `VOUCHER_MAX_PERCENT` (`02b` §2.2 bước 9, bất biến 7): `PROMOTION_COMPARE_AT_DAYS = 7`, `PROMOTION_WARN_DISCOUNT_PERCENT = 50`, `ORDER_MAX_TOTAL_DISCOUNT_PERCENT = 50`.
- `backend/apps/catalog/items/public_text.py`:
  - Thêm `public_claim_error(text, *, coming_soon=False)` chặn 5 cụm L9 (`"rẻ nhất"`, `"giá sốc nhất thị trường"`, `"giá gốc"`, `"xả kho"`, `"cận hạn"`) mọi lúc và chặn thêm 7 cụm công dụng/sức khoẻ (`"an toàn"`, `"sạch"`, `"đạt chuẩn"`, `"đã kiểm nghiệm"`, `"tốt cho sức khoẻ"`, `"chữa"`, `"bổ"`) khi `coming_soon=True`; so không dấu, không phân biệt hoa thường, khớp theo nguyên từ, trả `'Không dùng chữ "{cụm}" trên Shop.'` (`02b` §8 R7).
- `backend/apps/common/tests/test_auditlog_note_no_free_text.py` (đã xin phép điều phối viên qua `orca orchestration ask`, chốt phương án A):
  - Khai báo `("catalog.ItemGroup", "description")` và `("catalog.ItemPromotion", "end_reason_note")` vào `ALLOWED_UNSCRUBBED` kèm lý do rõ ràng theo mẫu `content.Category.description` và `catalog.Voucher.disabled_note` (ô `end_reason_note` ≤ 200 ký tự, validator chặn dãy ≥ 9 chữ số, `AuditLog` của thao tác `end_itempromotion` ở lô B chỉ ghi `note_marker`).
- `backend/apps/catalog/README.md`: cập nhật danh sách module `models/` và mô tả `items/`.
- Kiểm thử mới (TDD — đỏ trước, xanh sau):
  - `backend/apps/catalog/items/tests/test_public_claim.py` (7 test)
  - `backend/apps/catalog/items/tests/test_promotion_models.py` (9 test)
  - `backend/apps/catalog/items/tests/test_shop_category_migrations.py` (2 `TransactionTestCase` kiểm tiến/lùi bằng `MigrationExecutor`)

### 2. Migration của đợt (tập trung toàn bộ ở lô 0)

- `backend/apps/catalog/migrations/0011_itemgroup_sort_order_description.py`: thêm `ItemGroup.description`, `ItemGroup.sort_order`.
- `backend/apps/catalog/migrations/0012_itempromotion.py`: tạo bảng `ItemPromotion` (kèm validator `validate_end_reason_note` và index `(item, start_date)`).
- `backend/apps/catalog/migrations/0013_grant_item_promotion.py`: `RunPython(grant, revoke)` cấp `add/change/view_itempromotion` cho `owner` và `view_itempromotion` cho `manager` (phụ thuộc `accounts.0013_rename_groups_to_english` và `catalog.0012_itempromotion`).
- `backend/apps/catalog/migrations/0014_item_sale_status_display_unit.py`: thêm `Item.display_unit`, `Item.sale_status`, `Item.self_declaration_date`, `Item.self_declaration_no`.
- `backend/apps/sales/migrations/0025_salesorderline_list_rate.py`: thêm `SalesOrderLine.list_rate`.
- Toàn bộ migration chỉ thêm cột/bảng có giá trị mặc định an toàn, lùi được, không có data migration chứa tên nhóm hay mã món (CR-1-AC14, CR-13-AC7, bất biến 8).

### 3. Endpoint & quy tắc nghiệp vụ

- **Endpoint mới / thay đổi hành vi API:** Không (lô 0 giữ nguyên hành vi mọi API hiện hành để triển khai và chạy `migrate` trước trên staging hoàn toàn tương thích).
- **Lệch thiết kế:** Không.
- **Business rule / bất biến đã cài nền:** BR-DM-34, BR-DM-35, BR-DM-36, BR-DM-37, BR-DM-38, BR-DM-39, BR-DM-40, BR-DM-43, BR-DM-44, L8, L9; bất biến 1 (không rò giá vốn), bất biến 2 (phân quyền Group `owner`/`manager`), bất biến 3 (`ItemPromotion` không có quyền `delete`), bất biến 7 (tham số trong `settings.py`), bất biến 8 (migration chỉ thêm), bất biến 9 (chặn dãy số giống SĐT trên `end_reason_note`, chỉ dùng dữ liệu giả).

### 4. API ngoài & hàm trong repo đã đối chiếu (`file:line`)

- Repo:
  - `apps.common.pii.has_long_digit_run`: `backend/apps/common/pii.py:48`
  - `apps.common.slugs.slugify_vi`, `unique_slug`: `backend/apps/common/slugs.py:16`, `backend/apps/common/slugs.py:25`
  - `apps.accounts.roles.OWNER..ALL_ROLES`: `backend/apps/accounts/roles.py:9-16`
  - `apps.sales.models.Customer`, `SalesOrder`, `SalesOrderLine`: `backend/apps/sales/models/customers.py:7`, `backend/apps/sales/models/orders.py:10`, `backend/apps/sales/models/orders.py:113`
- Django (`Django==5.2.18` trong `backend/.venv/lib/python3.11/site-packages/`):
  - `models.Model`, `Model.full_clean`: `django/db/models/base.py:461`, `django/db/models/base.py:1634`
  - `models.TextChoices`: `django/db/models/enums.py:107`
  - `models.CharField`, `DateField`, `DateTimeField`, `DecimalField`, `PositiveIntegerField`: `django/db/models/fields/__init__.py:1205`, `1423`, `1558`, `1699`, `2378`
  - `models.ForeignKey`: `django/db/models/fields/related.py:958`
  - `models.Index`: `django/db/models/indexes.py:13`
  - `models.ProtectedError`, `models.PROTECT`: `django/db/models/deletion.py:10`, `django/db/models/deletion.py:34`
  - `ValidationError`: `django/core/exceptions.py:134`
  - `timezone.localdate`, `timezone.now`: `django/utils/timezone.py:187`, `django/utils/timezone.py:200`
  - `migrations.Migration`, `AddField`, `CreateModel`, `RunPython`: `django/db/migrations/migration.py:9`, `django/db/migrations/operations/fields.py:75`, `django/db/migrations/operations/models.py:41`, `django/db/migrations/operations/special.py:138`
  - `MigrationExecutor`, `MigrationExecutor.migrate`, `MigrationLoader.build_graph`, `MigrationLoader.project_state`, `MigrationGraph.leaf_nodes`: `django/db/migrations/executor.py:10`, `django/db/migrations/executor.py:94`, `django/db/migrations/loader.py:222`, `django/db/migrations/loader.py:354`, `django/db/migrations/graph.py:253`
  - `create_permissions`: `django/contrib/auth/management/__init__.py:38`
  - `apps.get_app_config`: `django/apps/registry.py:150`
  - `get_user_model`: `django/contrib/auth/__init__.py:278`
  - `SimpleTestCase`, `TransactionTestCase`, `TestCase`: `django/test/testcases.py:204`, `1094`, `1366`

### 5. Kết quả cổng kiểm chứng (20 dòng cuối từng lệnh)

- `cd backend && DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py collectstatic --noinput`:
```text
0 static files copied to '/Users/dangthiduyen/orca/workspaces/loc/claude-cr-0/backend/staticfiles', 154 unmodified, 403 post-processed.
```

- `cd backend && DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py test --parallel 1`:
```text
.................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................QA-INFO thiếu no-store (200): ['/api/sales/payments/']
...QA-INFO DELETE khach co don -> 409
....QA-LO2 escalate lần 2 -> 201 AiAction cùng bước: 2
.......QA-LO2 batch.retrieve theo Group: {'chu': 200, 'ql': 200, 'kho': 200, 'giao': 404, 'cskh': 404, 'direct': 404} rò-giá-vốn: {'chu': ['purchase_rate', 'landed_unit_cost', '110000'], 'ql': [], 'kho': []}
.....................................................................................................................................................................................................................................................................CẢNH BÁO: 1 đơn BOOKED quá hạn > 5 phút chưa bị huỷ — job huỷ TTL có thể đã chết (BR-BH-04). Hàng đang bị khoá vô hình.
CẢNH BÁO: 1 đơn BOOKED quá hạn > 5 phút chưa bị huỷ — job huỷ TTL có thể đã chết (BR-BH-04). Hàng đang bị khoá vô hình.
Job huỷ TTL khoẻ (không có đơn BOOKED quá hạn treo).
...................................................................................................................................................................................................................................................Error auto-confirming txn TXN-L7-EXACT -> order SO261221-EA5B67: ValueError
......DW-26: không có người dùng nhóm owner đang hoạt động, bỏ qua chuyển Chủ txn QA-ORPH2
....DW-26: không có người dùng nhóm owner đang hoạt động, bỏ qua chuyển Chủ txn QA-ORPH
DW-26: không có người dùng nhóm owner đang hoạt động, bỏ qua chuyển Chủ txn QA-ORPH
.............................................................................................................  accounts: đã đổi tên 5 Group (giữ id)
  accounts: đã đổi tên 5 Group (giữ id)
...........s......................ss...........................................................................ssss.ss.......ssssssssss.......
----------------------------------------------------------------------
Ran 4216 tests in 249.349s

OK (skipped=19)
Destroying test database for alias 'default'...
```

- `cd backend && DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py makemigrations --check --dry-run`:
```text
System check identified some issues:

WARNINGS:
?: (content.W001) Thiếu cấu hình người bán: SELLER_NAME, SELLER_BUSINESS_TYPE, SELLER_REG_NO, SELLER_TAX_CODE, SELLER_ADDRESS, SELLER_PHONE, SELLER_EMAIL
	HINT: Đặt các biến SELLER_* trong môi trường hoặc .env trước khi go-live.
No changes detected
```

- `python3 scripts/check_naming.py && python3 scripts/sync_ai_workspace.py --check && python3 scripts/test_ai_guard.py`:
```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
sync_ai_workspace: OK - 0 file, 21 liên kết khớp .claude/.
48/48 ca đúng, định dạng Claude và Antigravity đúng
```

### 6. Điều còn nợ cho các lô sau

- Lô A (`A-BE`, `A-ERP`, `A-SHOP`): serializer/API cây nhóm 2 cấp, Shop bấm mục cha thấy mục con, Combo lọc theo mục.
- Lô B (`B-BE`, `B-ERP`): API/service kỳ khuyến mãi `/api/catalog/item-promotions/` (ghi `AuditLog` `end_itempromotion` chỉ dùng `note_marker`, không ghi nguyên văn `end_reason_note`), năng lực `set_price`, cảnh báo `below_cost_warning` theo `inventory.view_costprice`.
- Lô C (`C-BE`, `C-SHOP`, `C-ERP`): hàm `selling_price`, mục Hot deal, `PRICE_CHANGED`, trần tổng giảm 50%, chi tiết đơn ERP.
- Lô D (`D-BE`, `D-ERP`, `D-SHOP`): đơn vị hiển thị combo (`display_unit`), trạng thái `COMING_SOON` chặn đặt ở máy chủ.

---

## Lô C-ERP — Chi tiết đơn ERP hiện giá khuyến mãi, giá niêm yết và mức giảm theo đơn vị (`CR-8-AC9` Should)

> Vai: `fe-dev` (Gemini 4 Carbon) · Ngày: 2026-12-21 · Story/AC phụ trách: **CR-8-AC9 (Should)**, hỗ trợ sẵn trường `unit` theo `02b` §3.8 & §6.2 / **CR-10-AC2** (`BR-DM-37`, `BR-DM-43`).

### 1. Đã làm gì

- **TDD (đỏ trước, xanh sau):** viết 6 nhóm ca kiểm thử thuần trong `erp-console/features/orders/orderDetailModel.test.ts` (xác nhận chạy đỏ 4 lỗi `AssertionError` trước khi viết logic), bao phủ:
  - Dòng có `list_unit_price > unit_price` (ví dụ `150000` vs `200000`) trả đủ giá bán `"150.000 đ"`, giá niêm yết `"200.000 đ"` và nhãn `"Khuyến mãi −50.000 đ/kg"` (dấu trừ chuẩn Unicode `U+2212` `−` theo `02-stories.md:374` và `02b:446`).
  - Đơn cũ (`list_unit_price` là `null` hoặc thiếu khoá) và dòng bán đúng giá niêm yết (`list_unit_price === unit_price`) không bật cờ khuyến mãi, giữ hiển thị y hệt hiện nay.
  - Ca ngoài đường thuận: `list_unit_price <= unit_price`, chuỗi rỗng/khoảng trắng, số âm, chuỗi rác đều không coi là khuyến mãi.
  - Đơn trộn (1 dòng khuyến mãi + 1 dòng giá thường): bảng bật cột khuyến mãi ở cấp đơn, chỉ dòng có `list_unit_price > unit_price` mới hiện giá niêm yết gạch ngang và nhãn `"Khuyến mãi −…"`, dòng còn lại hiện `"—"`.
  - Hỗ trợ đơn vị chụp trên dòng đơn (`unit`: `"kg"`, `"hũ"`, `"combo"` theo `02b` §3.8 & §6.2, `CR-10-AC2`): định dạng `"150.000 đ/hũ"`, `"180.000 đ/hũ"`, `"Khuyến mãi −30.000 đ/hũ"`, số lượng `"2 hũ"` ở dòng đầu (dòng lô phụ để trống tránh cộng trùng), và cột Lô ghi kèm số kg rút từ lô thành phần `"CA-HOI-NT-01 (1 kg)"` (đơn vị `"kg"` giữ nguyên mã lô).
  - Kiểm mock theo vai Chủ (`loc`) và Quản lý (`ql1`): cả hai đều thấy `list_unit_price` và mức giảm khuyến mãi trên đơn mẫu `105`; Quản lý tuyệt đối không có khoá `unit_cost` trong `allocations` (bất biến 1); đơn thường `101` có `list_unit_price === unit_price`; đơn cũ `112` có `list_unit_price === null`.
- **Mô hình thuần (`erp-console/features/orders/orderDetailModel.ts`):**
  - Khai báo `OrderLineWithPricing`, `OrderDetailView`, `OrderLinePricingView` mở rộng từ `OrderLine` / `OrderDetail` (tương thích ngược hoàn toàn mà không đụng `types.ts`).
  - Hiện thực `normalizeLineUnit`, `orderLinePricing`, `hasOrderPromotionLines`, `orderRowQuantityText`, `orderRowBatchText` (mọi định dạng tiền/số lượng đi qua `vnd()` và `kg()` của `shared/lib/format.ts`, tuân thủ SR-25 `noLocalTime.test.ts`).
- **Tầng API & mock (`erp-console/features/orders/api.ts`):**
  - Hiện thực `enrichMockOrderDetail` và `mockOrderDetailApi` bọc `mockOrdersApi` bên trong `getOrder` khi `NEXT_PUBLIC_USE_MOCK === "1"` theo `02b` §3.8: đơn mẫu `102`, `105` có dòng đầu bán theo khuyến mãi (`list_unit_price = unit_price + 50.000`), đơn `101` bán giá niêm yết (`list_unit_price = unit_price`), các đơn cũ khác `list_unit_price = null`, dòng đã có sẵn `list_unit_price`/`unit` được giữ nguyên. Khi `NEXT_PUBLIC_USE_MOCK=0`, `getOrder` gọi thẳng `GET /api/sales/orders/{id}/` của backend.
- **Giao diện & CSS (`erp-console/features/orders/components/OrderDetailScreen.tsx`, `erp-console/features/orders/orders.module.css`):**
  - Bảng `"Hàng & phân bổ lô"` chỉ thêm 2 cột `"Giá niêm yết"` (gạch ngang màu `--ink-3`, `tabular-nums`) và `"Khuyến mãi"` (nhãn nền `--good-soft`, chữ `--good`, `tabular-nums`, phần số tiền và đơn vị bọc `.nowrap`) khi `hasOrderPromotionLines(o.lines)` là `true`; đơn cũ hoặc đơn không có dòng khuyến mãi giữ nguyên đúng 7 cột như hiện nay.
  - Giữ `<DataTable>` làm con trực tiếp của `<Section flush className={hasPromotion ? s.promotionSection : undefined}>` để không lồng khung thẻ (`.flush > :global(.lt-card)`), mỗi `<td>` chỉ chứa đúng một giá trị không xuống dòng (`UI-RULES.md` §1.1), chỉ dùng token `DESIGN.md` / `tokens.css` (0 mã màu hex cứng).
  - Đã bật bản xuất tĩnh tạm trên cổng ngẫu nhiên ngoài 8000/3000/3100 để kiểm giao diện thật bằng Playwright ở 1280px & 360px × sáng/tối × Chủ (`loc`) & Quản lý (`ql1`): không tràn ngang (`scrollWidth <= viewportWidth`), mọi con số tiền và tiêu đề cột hiển thị trọn vẹn không cắt `"…"`, Quản lý không thấy cột/khoá `Giá vốn`.

### 2. Giả định & đối chiếu thiết kế

- **Lệch thiết kế:** Không.
- Vì `erp-console/features/orders/{types.ts, mock.ts, messages.ts}` nằm trong nhóm tệp khoá của lô C-ERP, kiểu mở rộng `OrderLineWithPricing` / `OrderDetailView` được đặt tại `orderDetailModel.ts` và lớp làm giàu dữ liệu giả đặt tại `api.ts` (`mockOrderDetailApi`), vẫn khớp 1–1 khoá `list_unit_price` và `unit` của `OrderLineSerializer` ở `02b` §3.8.
- Tách `"Giá niêm yết"` và `"Khuyến mãi"` thành cột có điều kiện thay vì gộp nhiều dòng trong một ô `<td>` để tuân thủ `doc/design/erp/UI-RULES.md` §1.1 (*"Mỗi ô / mỗi trường chỉ một giá trị"*) và không chạm vào cột `"Giảm giá"` vốn dành cho mã giảm giá / quy tắc giá theo sản lượng (`CR-9`).

### 3. API ngoài & hàm trong repo đã đối chiếu (`file:line`)

- **Trong repo:**
  - `backend/apps/sales/orders/serializers.py:83-102` (`OrderLineSerializer`, `AllocationSerializer`)
  - `erp-console/features/orders/types.ts:46, 57, 135` (`OrderLine`, `OrderAllocation`, `OrderDetail`)
  - `erp-console/features/orders/mock.ts:788, 1102` (`detail`, `mockOrdersApi`)
  - `erp-console/shared/lib/http.ts:47, 55, 59, 208, 306` (`MockRequest`, `MockResponse`, `MockHandler`, `apiFetch`, `loadErrorText`)
  - `erp-console/shared/lib/format.ts:5, 13, 19, 53` (`money`, `vnd`, `kg`, `dateTime`)
  - `erp-console/shared/lib/enums.ts:19, 345` (`ENUMS`, `enumOf`)
  - `erp-console/shared/lib/nav.ts:90, 627` (`PERM`, `canView`)
  - `erp-console/shared/ui/list/DataTable.tsx:13, 112` (`Column`, `DataTable`)
  - `erp-console/shared/ui/detail/Section.tsx:18` (`Section`) & `erp-console/shared/ui/detail/Section.module.css:9-12` (`.flush > :global(.lt-card)`)
- **Thư viện ngoài (`erp-console/node_modules/`):**
  - `react` (`erp-console/node_modules/@types/react/index.d.ts`): `useState` (`:1883`), `useRef` (`:1993`), `useEffect` (`:2045`), `useMemo` (`:2077`)
  - `next/link` (`erp-console/node_modules/next/dist/client/link.d.ts`): `Link` (`:100`)
  - `next/navigation` (`erp-console/node_modules/next/dist/client/components/navigation.d.ts`): `useRouter` (`:62`)
  - `vitest` (`erp-console/node_modules/vitest/dist/index.d.ts`): `expect` (`:84`, `:1074`), `describe` (`:978`), `it` (`:1001`)

### 4. Kết quả cổng kiểm chứng (20 dòng cuối từng lệnh)

- `cd erp-console && npm ci`:
```text
added 204 packages, and audited 205 packages in 11s

81 packages are looking for funding
  run `npm fund` for details

found 0 vulnerabilities
```

- `cd erp-console && npx tsc --noEmit`:
```text
(exit code 0, 0 dòng lỗi)
```

- `cd erp-console && npm test`:
```text
   ✓ SR-AIS-03: lưu không làm mất cấu hình nhóm (6)
     ✓ nền: nhóm Thu mua OFF làm mọi lệnh của nhóm OFF 755ms
     ✓ đổi 1 lệnh rồi lưu bằng buildMyConfigPayload: mọi lệnh khác giữ nguyên mức, nhóm vẫn OFF 1261ms
     ✓ không đổi gì rồi lưu: không lệnh nào đổi mức (đặc biệt không OFF -> C/A) 1262ms
     ✓ ghi lại đủ cả nhóm chưa cấu hình: giá trị gửi bằng đúng giá trị mặc định nên mức không đổi 760ms
     ✓ tái hiện lỗi cũ: lưu KHÔNG kèm groups thì BE đặt lại group_levels = {} và lệnh OFF thành C 1268ms
   ✓ B1: ô ngưỡng theo cờ supports_limits, không theo việc limits đang có khoá (5)
     ✓ xoá cả hai ô rồi lưu qua mock: BE trả limits null nhưng supports_limits vẫn true nên ô còn để nhập lại 506ms
   ✓ B2: thông báo lỗi lưu nêu rõ lệnh nào (5)
     ✓ qua mock thật: lệnh ngoài quyền gửi lên -> 400 BR-AI-19, thông báo nêu id lệnh sai (mock trải errors như BE) 506ms

 Test Files  123 passed (123)
      Tests  1418 passed (1418)
   Start at  01:19:44
   Duration  8.20s (tests 63%, import 23%, transform 9%, worker 4%)

    Isolate  123 workers spawned · ~128ms startup each (spawn + environment, per file)
             at least ~2.12s faster with isolate: false — reuses workers across files instead of one per file
```

- `cd erp-console && npx vitest run features/orders/orderDetailModel.test.ts`:
```text
   ✓ confirmPaymentToast (3)
     ✓ PAID = thành công, không có địa chỉ trong câu 0ms
     ✓ thiếu / mồ côi / trùng = cảnh báo 0ms
     ✓ chuyển thừa ghi thêm số thừa 0ms
   ✓ refundSummaryLine (W37 S7-AC5) (1)
     ✓ đủ hai phần, bỏ phần bằng 0, bỏ cả dòng khi 0/0 hoặc thiếu khoá 0ms
   ✓ orderLinePricing & đơn vị dòng đơn (CR-8-AC9, CR-10-AC2, BR-DM-37, BR-DM-43) (6)
     ✓ CR-8-AC9: dòng có list_unit_price > unit_price hiện giá khuyến mãi, giá niêm yết và 'Khuyến mãi −50.000 đ/kg' 0ms
     ✓ CR-8-AC9: đơn cũ (list_unit_price null hoặc thiếu) hiện như hiện nay, không có giá niêm yết hay nhãn khuyến mãi 0ms
     ✓ ngoài đường thuận: list_unit_price bằng hoặc thấp hơn unit_price, rỗng hoặc sai dạng -> không coi là khuyến mãi 0ms
     ✓ đơn trộn 1 món khuyến mãi và 1 món giá niêm yết: bật cột khuyến mãi, chỉ dòng giảm mới có nhãn 0ms
     ✓ 02b §6.2 & CR-10-AC2 (BR-DM-43): đơn vị 'hũ' / 'combo' định dạng đúng giá, mức giảm, số lượng và lô thành phần 0ms
     ✓ mock theo 02b §3.8: Chủ và Quản lý đều thấy list_unit_price trên đơn khuyến mãi, Quản lý không lộ unit_cost, đơn cũ list_unit_price = null 4ms

 Test Files  1 passed (1)
      Tests  37 passed (37)
   Start at  01:20:07
   Duration  224ms (import 53%, transform 36%, tests 9%, worker 3%)
```

- `cd erp-console && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build`:
```text
├ ○ /purchasing/new                      12.9 kB         137 kB
├ ○ /reports                             11.7 kB         132 kB
├ ○ /returns                             2.73 kB         138 kB
├ ○ /returns/detail                      7.12 kB         149 kB
├ ○ /set-password                        2.84 kB         116 kB
├ ○ /staff                               8.96 kB         143 kB
├ ○ /staff/detail                        7.09 kB         148 kB
├ ○ /stocktake                           9.62 kB         130 kB
├ ○ /stocktake/detail                    9.81 kB         146 kB
├ ○ /stocktake/edit                        141 B         131 kB
├ ○ /stocktake/new                         143 B         131 kB
├ ○ /suppliers                           9.68 kB         135 kB
├ ○ /suppliers/detail                    5.28 kB         150 kB
├ ○ /vouchers                            6.77 kB         147 kB
├ ○ /vouchers/edit                         205 B         148 kB
└ ○ /vouchers/new                          205 B         148 kB
+ First Load JS shared by all             103 kB
  ├ chunks/1255-1886d13c927fe969.js      46.4 kB
  ├ chunks/4bd1b696-100b9d70ed4e49c1.js  54.2 kB
  └ other shared chunks (total)          2.81 kB

○  (Static)  prerendered as static content
```

- `python3 scripts/check_naming.py && python3 scripts/sync_ai_workspace.py --check && python3 scripts/test_ai_guard.py`:
```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
sync_ai_workspace: OK - 0 file, 21 liên kết khớp .claude/.
48/48 ca đúng, định dạng Claude và Antigravity đúng
```

### 5. Còn lại gì & phối hợp khi gộp

- Khi điều phối viên gộp `C-ERP` cùng `C-BE` và `D-BE`, `GET /api/sales/orders/{id}/` thật (`NEXT_PUBLIC_USE_MOCK=0`) trả `list_unit_price` và `unit` trên từng phần tử `lines` đúng tên khoá `OrderLineWithPricing` đã nối sẵn; điều phối viên chạy E2E trên cổng 8000/3000/3100 theo quy định của `02c`.
- Câu hỏi mở 🔴: Không.
