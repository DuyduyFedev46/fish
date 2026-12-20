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

## Lô B-BE — API ERP kỳ giá khuyến mãi, năng lực `set_price`, lọc `on_promotion` và cảnh báo dưới giá vốn (`CR-5`, `CR-6`)

> Vai: `be-dev` (Gemini 4 Carbon) · Ngày: 2026-12-21 · Story/AC phụ trách: **CR-5 (AC1…AC22)**, **CR-6 (AC1…AC6)** (`02c-giao-viec.md:55, 165-170`).

### 1. Tệp đã thêm / sửa

- `backend/apps/catalog/promotions/__init__.py` (mới) và `backend/apps/catalog/promotions/README.md` (mới, có sơ đồ Mermaid đầu tệp): package nghiệp vụ & API ERP kỳ giá khuyến mãi.
- `backend/apps/catalog/promotions/services.py` (mới):
  - Kiểm đầy đủ thứ tự bảng `02b` §3.6.1 khi tạo / xem trước / sửa kỳ `scheduled` (số nguyên đồng `> 0`, bắt buộc `end_date`, `end_date >= start_date`, `start_date >= hôm nay VN`, món đang mở bán `is_active` và khác `COMING_SOON`, phủ đủ giá niêm yết trên mọi đoạn đổi giá trong `[start_date, end_date]` với độ phức tạp O(số dòng `ItemPrice`), `sale_price < giá niêm yết` mọi ngày trong kỳ, không chồng kỳ khác chưa huỷ / chưa kết thúc sớm).
  - Kiểm sửa kỳ `running` (`02b` §3.6.2): chỉ cho hạ `sale_price` hoặc kéo dài `end_date`, báo lỗi đúng trường bị đổi bất lợi; chặn mọi chỉnh sửa trên kỳ `ended` / `ended_early` / `cancelled`.
  - Tính `list_price` tại `max(start_date, today)`, `discount_amount`, `discount_percent` (`ROUND_DOWN`), `over_half_warning` (`PROMOTION_WARN_DISCOUNT_PERCENT`), và `compare_at_price` theo luật 7 ngày (`PROMOTION_COMPARE_AT_DAYS`, L4).
  - Mọi thao tác ghi bọc trong `transaction.atomic` và khoá dòng `Item.objects.select_for_update()` trước khi kiểm chồng kỳ (`02b` §8 R11), sau đó khoá dòng `ItemPromotion.objects.select_for_update()` (không kèm `select_related`).
  - Ghi `AuditLog` cho 4 hành động `create_itempromotion`, `update_itempromotion`, `end_itempromotion`, `cancel_itempromotion`; riêng `end_itempromotion` chỉ ghi `note_marker(end_reason_note)`, không bao giờ chép nguyên văn ghi chú tự do hay cờ giá vốn vào `AuditLog` (bất biến 1 & 9).
- `backend/apps/catalog/promotions/cost_warning.py` (mới):
  - Chỗ duy nhất đọc `Batch.landed_unit_cost` qua `sellable_batches`: bình quân gia quyền theo `qty_available` của lô bán được còn hạn cho mặt hàng `SIMPLE`, và tổng `Σ định mức × bình quân thành phần` cho `BUNDLE` (thiếu lô → `False`). Chỉ trả `bool`, không trả con số giá vốn.
- `backend/apps/catalog/promotions/serializers.py` (mới):
  - `ItemPromotionSerializer` khai báo tường minh 19 trường theo contract `02b` §3.6; `get_fields()` gỡ hẳn khoá `below_cost_warning` khi người gọi thiếu `inventory.view_costprice` (kể cả khi không có `request` trong context — fail-closed, bất biến 1). `end_reason` trả `null` khi rỗng, `end_reason_note` trả `""`.
- `backend/apps/catalog/promotions/api.py` (mới) và `backend/config/api_urls.py`:
  - `ItemPromotionViewSet` (`GET`, `POST`, `POST preview/`, `PATCH <id>/`, `POST <id>/end/`, `POST <id>/cancel/`, chặn `DELETE`/`PUT` bằng `405` cho người đã đăng nhập và `401` cho khách chưa đăng nhập), phân trang `StandardPagination`, lọc `?item=<id>` và `?status=scheduled|running|ended|ended_early|cancelled`.
  - Đăng ký `router.register("catalog/item-promotions", ItemPromotionViewSet)` ở `backend/config/api_urls.py`.
- `backend/apps/accounts/capabilities/registry.py` và `backend/apps/accounts/capabilities/tests/test_registry.py`:
  - Thêm `"catalog.add_itempromotion"`, `"catalog.change_itempromotion"` vào năng lực `set_price` (giữ `owner_only=True`, `02b` §5, §9 TL-1) + bổ sung `SetPricePromotionCapabilityTests`.
- `backend/apps/catalog/items/filters.py`:
  - Thêm bộ lọc `on_promotion=1|0` trên `apply_item_filters` bằng `Exists` subquery theo ngày Việt Nam (O(1) truy vấn, sai giá trị → `400 INVALID_FILTER` không lặp lại chuỗi người gọi gửi).
- `backend/apps/ai/policy/rules.py` và `backend/apps/ai/registry/tests/test_forbidden_prefixes.py` (đã xin phép và được điều phối viên duyệt phương án A qua `orca orchestration ask`):
  - Thêm `"/api/catalog/item-promotions/"` vào `FORBIDDEN_PREFIXES` (tương tự `"/api/catalog/vouchers/"`) kèm `ItemPromotionForbiddenForAiTests` để AI không tự gọi thao tác sửa giá có cờ nhạy cảm `below_cost_warning` và giữ nguyên snapshot chỉ mục lệnh AI.
- Kiểm thử mới (TDD — đỏ trước, xanh sau, tổng cộng +30 ca kiểm thử mới):
  - `backend/apps/catalog/promotions/tests/__init__.py`
  - `backend/apps/catalog/promotions/tests/test_promotion_status.py` (3 ca)
  - `backend/apps/catalog/promotions/tests/test_promotion_api.py` (19 ca phủ toàn bộ CR-5-AC1…AC22, R6, R8, R9, R11)
  - `backend/apps/catalog/promotions/tests/test_cost_warning.py` (5 ca phủ toàn bộ CR-6-AC1…AC6, combo, lô hết hạn, R1)
  - `backend/apps/accounts/capabilities/tests/test_registry.py` (+1 ca `SetPricePromotionCapabilityTests`)
  - `backend/apps/ai/registry/tests/test_forbidden_prefixes.py` (+2 ca `ItemPromotionForbiddenForAiTests`)

### 2. Endpoint mới, JSON mẫu & migration

- **Migration:** Không sinh migration mới (dùng nền migration `catalog 0012–0014` của lô 0; `makemigrations --check --dry-run` báo `No changes detected`).
- **Lệch thiết kế:** Không.
- **Endpoint mới:**
  - `GET /api/catalog/item-promotions/?item=<id>&status=<status>` (`catalog.view_itempromotion`)
  - `GET /api/catalog/item-promotions/<id>/` (`catalog.view_itempromotion`)
  - `POST /api/catalog/item-promotions/` (`catalog.add_itempromotion`) → `201`
  - `POST /api/catalog/item-promotions/preview/` (`catalog.add_itempromotion`) → `200` (`id: null`, không ghi DB, không `AuditLog`)
  - `PATCH /api/catalog/item-promotions/<id>/` (`catalog.change_itempromotion`) → `200`
  - `POST /api/catalog/item-promotions/<id>/end/` (`catalog.change_itempromotion`, body `{"end_reason": "out_of_stock" | "other", "end_reason_note": "..."}`) → `200`
  - `POST /api/catalog/item-promotions/<id>/cancel/` (`catalog.change_itempromotion`) → `200`
  - `GET /api/catalog/items/?on_promotion=1|0` (bộ lọc danh sách mặt hàng ERP đang có kỳ `running` hôm nay)
- **JSON mẫu (`201` cho Chủ có `inventory.view_costprice`; với Quản lý không có `inventory.view_costprice` thì không có khoá `below_cost_warning`):**

```json
{
  "id": 31,
  "item": 7,
  "item_code": "CA-THU",
  "sale_price": "150000",
  "start_date": "2026-12-21",
  "end_date": "2026-12-21",
  "status": "running",
  "list_price": "200000",
  "discount_amount": "50000",
  "discount_percent": 25,
  "compare_at_price": "200000",
  "over_half_warning": false,
  "below_cost_warning": true,
  "created_by_name": "Chủ vựa",
  "created_at": "2026-12-21T02:00:00Z",
  "ended_at": null,
  "end_reason": null,
  "end_reason_note": "",
  "cancelled_at": null
}
```

- **Business rule & bất biến đã cài:** BR-DM-37, BR-DM-39, BR-DM-42, BR-DM-43, BR-DM-44, L2, L3, L4, L5, L7; bất biến 1 (không rò giá vốn, tách khoá `below_cost_warning` theo `inventory.view_costprice`), bất biến 2 (phân quyền 3 tầng + `set_price` `owner_only`), bất biến 3 (không xoá kỳ khuyến mãi, `DELETE` → `405`), bất biến 5 (`AuditLog` đủ 4 thao tác), bất biến 7 (đọc `PROMOTION_COMPARE_AT_DAYS`, `PROMOTION_WARN_DISCOUNT_PERCENT` từ `settings`), bất biến 9 (chặn dãy số giống SĐT trong `end_reason_note`, `AuditLog` chỉ ghi `note_marker`, chỉ dùng dữ liệu giả).

### 3. API ngoài & hàm trong repo đã đối chiếu (`file:line`)

- Repo:
  - `ItemPromotion`, `ItemPromotion.status_at`, `is_in_effect`, `effective_end_date`: `backend/apps/catalog/models/promotions.py:27`, `84`, `98`, `108`
  - `Item`, `Item.SaleStatus`, `BundleLine`: `backend/apps/catalog/models/items.py:50`, `57`, `110`
  - `EFFECTIVE_ORDER`: `backend/apps/catalog/pricing/services.py:26`
  - `bool_param`, `choice_param`, `id_param`, `apply_item_filters`: `backend/apps/catalog/items/filters.py:22`, `33`, `45`, `55`
  - `sellable_batches`: `backend/apps/inventory/batches/services.py:38`
  - `Batch.landed_unit_cost`, `Batch.qty_available`: `backend/apps/inventory/models/batches.py:42`, `56`
  - `display_name`: `backend/apps/accounts/capabilities/services.py:74`
  - `Capability`, `CAPABILITIES`: `backend/apps/accounts/capabilities/registry.py:32`, `41`
  - `VIEW_COSTPRICE_PERM`, `BusinessModelPermissions`, `StandardPagination`, `reject_protected_fields`: `backend/apps/common/api.py:33`, `36`, `119`, `203`
  - `note_marker`, `record_audit`: `backend/apps/common/audit.py:35`, `96`
  - `BusinessError`: `backend/apps/common/exceptions.py:8`
  - `iso_utc`: `backend/apps/common/formatting.py:43`
  - `has_long_digit_run`: `backend/apps/common/pii.py:48`
  - `money_str`: `backend/apps/sales/utils.py:44`
  - `FORBIDDEN_PREFIXES`, `is_url_forbidden`: `backend/apps/ai/policy/rules.py:8`, `135`
- Django (`Django==5.2.18` trong `backend/.venv/lib/python3.11/site-packages/`):
  - `transaction.atomic`: `django/db/transaction.py:316`
  - `QuerySet.filter`, `exclude`, `select_for_update`, `select_related`, `prefetch_related`: `django/db/models/query.py:1489`, `1497`, `1583`, `1599`, `1623`
  - `OuterRef`, `Exists`: `django/db/models/expressions.py:977`, `1793`
  - `Prefetch`: `django/db/models/query.py:2221`
  - `timezone.localdate`, `timezone.now`: `django/utils/timezone.py:187`, `200`
  - `parse_date`: `django/utils/dateparse.py:67`
- DRF (`djangorestframework==3.18.3` trong `backend/.venv/lib/python3.11/site-packages/`):
  - `serializers.Serializer`, `serializers.ModelSerializer`, `SerializerMethodField`: `rest_framework/serializers.py:352`, `919`, `rest_framework/fields.py:1913`
  - `serializers.ValidationError`, `MethodNotAllowed`: `rest_framework/exceptions.py:143`, `194`
  - `mixins.CreateModelMixin`, `ListModelMixin`, `RetrieveModelMixin`, `UpdateModelMixin`: `rest_framework/mixins.py:12`, `33`, `49`, `59`
  - `viewsets.GenericViewSet`: `rest_framework/viewsets.py:225`
  - `decorators.action`: `rest_framework/decorators.py:190`
  - `Response`: `rest_framework/response.py:14`
  - `DefaultRouter.register`: `rest_framework/routers.py:52`
  - `APIClient`: `rest_framework/test.py:267`

### 4. Kết quả cổng kiểm chứng (20 dòng cuối từng lệnh)

- `cd backend && DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py collectstatic --noinput`:
```text
0 static files copied to '/Users/dangthiduyen/orca/workspaces/loc/claude-cr-b-be/backend/staticfiles', 154 unmodified, 403 post-processed.
```

- `cd backend && DJANGO_SECRET_KEY=test .venv/bin/python manage.py test --parallel 1`:
```text
...QA-INFO DELETE khach co don -> 409
....QA-LO2 escalate lần 2 -> 201 AiAction cùng bước: 2
.......QA-LO2 batch.retrieve theo Group: {'chu': 200, 'ql': 200, 'kho': 200, 'giao': 404, 'cskh': 404, 'direct': 404} rò-giá-vốn: {'chu': ['purchase_rate', 'landed_unit_cost', '110000'], 'ql': [], 'kho': []}
.....................................................................................................................................................................................................................................................................CẢNH BÁO: 1 đơn BOOKED quá hạn > 5 phút chưa bị huỷ — job huỷ TTL có thể đã chết (BR-BH-04). Hàng đang bị khoá vô hình.
CẢNH BÁO: 1 đơn BOOKED quá hạn > 5 phút chưa bị huỷ — job huỷ TTL có thể đã chết (BR-BH-04). Hàng đang bị khoá vô hình.
Job huỷ TTL khoẻ (không có đơn BOOKED quá hạn treo).
...................................................................................................................................................................................................................................................Error auto-confirming txn TXN-L7-EXACT -> order SO261221-9D3555: ValueError
......DW-26: không có người dùng nhóm owner đang hoạt động, bỏ qua chuyển Chủ txn QA-ORPH2
....DW-26: không có người dùng nhóm owner đang hoạt động, bỏ qua chuyển Chủ txn QA-ORPH
DW-26: không có người dùng nhóm owner đang hoạt động, bỏ qua chuyển Chủ txn QA-ORPH
.............................................................................................................  accounts: đã đổi tên 5 Group (giữ id)
  accounts: đã đổi tên 5 Group (giữ id)
...........s......................ss...........................................................................ssss.ss.......ssssssssss.......
----------------------------------------------------------------------
Ran 4246 tests in 386.555s

OK (skipped=19)
Destroying test database for alias 'default'...
```

- `cd backend && DJANGO_SECRET_KEY=test .venv/bin/python manage.py makemigrations --check --dry-run`:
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

### 5. Điều còn nợ cho các lô sau

- Lô C (`C-BE`, `C-SHOP`, `C-ERP`): hàm `selling_price` dùng chung cho Shop và đơn hàng, mục ảo Hot deal, cảnh báo `PRICE_CHANGED`, trần tổng giảm 50% giá niêm yết, hiển thị `list_unit_price` trên chi tiết đơn ERP.
- Lô D (`D-BE`, `D-ERP`, `D-SHOP`): đơn vị hiển thị combo (`display_unit`), mở/tắt trạng thái `COMING_SOON` trên mặt hàng và chặn đặt ở máy chủ.
