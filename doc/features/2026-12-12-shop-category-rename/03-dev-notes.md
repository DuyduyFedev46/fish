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

## Lô A-BE — Cây danh mục hai cấp ERP & Shop, hồi quy nhập Excel và lọc nhóm Combo (CR-1, CR-2, CR-3 (test), CR-4 (hồi quy))

> Vai: `be-dev` (Gemini 4 Carbon) · Ngày: 2026-12-21 · Story/AC phụ trách: **CR-1** (AC1…AC13, AC15), **CR-2** (AC1, AC2, AC4, AC5, AC8, AC9, AC10, AC13), **CR-3** (AC4…AC7), **CR-4** (hồi quy `group.slug`) (`02c-giao-viec.md:52, 152-164`).

### 1. Tệp đã thêm / sửa

- `backend/apps/catalog/items/serializers.py` (**chỉ** `ItemGroupSerializer` và trường phụ trợ `GroupSortOrderField`, không đụng `BundleLineSerializer` hay `ItemSerializer`):
  - Trả tường minh đúng **9 khoá** (`02b` §3.5): `id`, `name`, `slug`, `parent`, `parent_name`, `sort_order`, `description`, `child_count`, `item_count`.
  - `name`: `UniqueValidator` với thông điệp `"Tên nhóm đã có."` (`CR-1-AC8`); chặn tên trùng mục ảo `"Hot deal"` không phân biệt hoa thường và khoảng trắng thừa (`CR-1-AC9`); khi tạo hoặc đổi tên kiểm `public_text_error` rồi `public_claim_error` (`CR-1-AC10`, L9).
  - `description`: chuỗi ≤ 200 ký tự (`"Mô tả tối đa 200 ký tự."`, `CR-1-AC11`), mặc định `""`, kiểm `public_text_error` và `public_claim_error` (`CR-1-AC4`, `AC10`).
  - `sort_order` (`GroupSortOrderField`): số nguyên `0…9999`, mặc định `0`; chặn số âm, số lẻ/thập phân, chữ, `bool`, `null` với `"Thứ tự phải là số nguyên từ 0 trở lên."` và `> 9999` với `"Thứ tự tối đa là 9999."` (`CR-1-AC11`, `02b` §3.5).
  - `parent`: kiểm vòng `N13-3` trước (`CR-1-AC7`), sau đó chặn độ sâu > 2 cấp cả chiều xuôi (`parent.parent_id is not None`, `CR-1-AC5`) và chiều ngược (`self.instance.children.exists()`, `CR-1-AC6`) với `"Danh mục Shop chỉ có hai cấp."`.
- `backend/apps/catalog/items/api.py` (**chỉ** `ItemGroupViewSet`, không đụng `ItemViewSet` hay `BundleLineViewSet`):
  - Annotate `item_count=Count("items", distinct=True)`, `child_count=Count("children", distinct=True)` (không N+1), cùng `root_sort=Coalesce("parent__sort_order", "sort_order")`, `root_name=Coalesce("parent__name", "name")`, `root_id=Coalesce("parent_id", "id")`, `is_child=Case(When(parent__isnull=True, then=Value(0)), default=Value(1))`, sắp theo `("root_sort", "root_name", "root_id", "is_child", "sort_order", "name", "id")`, giữ nguyên `ItemGroup.Meta.ordering` (`CR-1-AC3`, `02b` §3.5).
  - `perform_update`: ghi `AuditLog` `update_itemgroup` với `changes = {field: {"from", "to"}}` cho đúng các trường đã đổi trong `name`, `slug`, `parent` (id), `sort_order`, `description`; không đổi thì không ghi (`CR-1-AC12`).
- `backend/apps/catalog/items/shop_api.py`:
  - `GET /api/shop/catalog/` dựng mảng phẳng `groups[]` đúng **6 khoá** (`slug`, `name`, `parent_slug`, `sort_order`, `description`, `item_count`): nhóm cấp 1 sắp theo `(sort_order, name, slug)`, theo sau là các nhóm con không rỗng cùng quy tắc; `item_count` nhóm cha cộng món riêng + mọi nhóm con; ẩn nhóm rỗng (`CR-2-AC1, AC2, AC4, AC5, AC9`).
  - Xử lý dữ liệu cũ an toàn (`02b` §3.1): nhóm sâu > 2 cấp gom về tổ tiên cấp 1; đi chuỗi cha có tập `seen` (gặp vòng cũ coi là cấp 1, không treo); `description` và `short_note`/ô chữ chi tiết đi qua `_safe_text` (`public_text_error` + `public_claim_error`).
  - `items[]` giữ 11 khoá của lô A với `group` đúng **3 khoá** (`slug`, `name`, `parent_slug`), sắp theo vị trí nhóm trong `groups` rồi `item_code`; `GET /api/shop/catalog/<item_code>/` dùng chung `_item_public` nên đồng bộ `group.parent_slug`.
- `backend/apps/catalog/items/README.md`: cập nhật tài liệu contract cây nhóm ERP 9 khoá và Shop 6 khoá.
- Kiểm thử mới (TDD — đỏ trước, xanh sau, tổng 28 test mới):
  - `backend/apps/catalog/items/tests/test_item_group_tree.py` (14 test: `CR-1-AC1…AC15`).
  - `backend/apps/catalog/items/tests/test_shop_category_tree.py` (10 test: `CR-2-AC1, AC2, AC4, AC5, AC8, AC9, AC10, AC13`, dữ liệu cũ 3 cấp/vòng/mô tả bẩn, hồi quy `CR-4`).
  - `backend/apps/catalog/item_files/tests/test_group_tree_import.py` (4 test: `CR-3-AC4…AC7`).
- Kiểm thử cũ đã sửa (chỉ ở chỗ tập khoá đổi theo contract mới):
  - `backend/apps/catalog/items/tests/test_shop_catalog.py`:
    - `CatalogShapeTests.test_contract_shape_groups_and_items` (`groups[]` 3 → 6 khoá, `row["group"]` 2 → 3 khoá).
    - `CatalogShapeTests.test_inactive_and_unpriced_items_hidden_and_not_counted` (`groups[]` 3 → 6 khoá).
  - `backend/apps/catalog/pricing/tests/test_r14_pricing.py`:
    - `ItemGroupTests.test_r14_parent_name_and_item_count` (nhóm ERP 6 → 9 khoá).
  - (`test_shop_api.py` và `test_r14_items.py` không gán cứng tập khoá cũ nên giữ nguyên, xanh 100%).

### 2. Endpoint & contract thực tế

- **Migration:** Không (dùng nền lô 0).
- **Lệch thiết kế:** Không.
- **ERP — `GET / POST / PATCH /api/catalog/item-groups/` (`BusinessModelPermissions`):**
```json
{
  "id": 12,
  "name": "Cá",
  "slug": "ca",
  "parent": 30,
  "parent_name": "Tươi sống",
  "sort_order": 2,
  "description": "",
  "child_count": 0,
  "item_count": 1
}
```
- **Shop công khai — `GET /api/shop/catalog/` (`AllowAny`, chỉ GET; lô A gốc 2 khoá `groups`, `items`):**
```json
{
  "groups": [
    {
      "slug": "tuoi-song",
      "name": "Tươi sống",
      "parent_slug": null,
      "sort_order": 1,
      "description": "Hải sản tươi, chưa cấp đông, giữ lạnh từ lúc về vựa tới khi giao.",
      "item_count": 6
    },
    {
      "slug": "ca",
      "name": "Cá",
      "parent_slug": "tuoi-song",
      "sort_order": 2,
      "description": "",
      "item_count": 1
    }
  ],
  "items": [
    {
      "item_code": "CA-THU",
      "name": "Cá thu",
      "item_type": "SIMPLE",
      "unit": "kg",
      "price": "200000",
      "stock_level": "in",
      "min_qty": "0.5",
      "qty_step": "0.5",
      "group": {"slug": "ca", "name": "Cá", "parent_slug": "tuoi-song"},
      "short_note": "",
      "image": null
    }
  ]
}
```
- **Business rule & bất biến đã cài / kiểm:** `BR-DM-25`, `BR-DM-27…33`, `BR-DM-34`, `BR-DM-35`, `BR-DM-36`, `BR-DM-38`, `BR-BH-01`, `BR-BH-23`, `BR-PQ`, `BR-PQ-04`, `SHOP-2-01`, `SHOP-2b-02`, `L9`; bất biến 1 (không rò giá vốn/lô/số kg tồn), bất biến 2 (phân quyền 3 tầng), bất biến 8 (tương thích dữ liệu cũ), bất biến 9 (không rò dữ liệu cá nhân khách, chỉ dùng dữ liệu giả).

### 3. API ngoài & hàm trong repo đã đối chiếu (`file:line`)

- Repo:
  - `apps.catalog.models.ItemGroup`, `Item`, `BundleLine`: `backend/apps/catalog/models/items.py:12`, `50`, `110`
  - `apps.catalog.items.public_text.public_text_error`, `public_claim_error`: `backend/apps/catalog/items/public_text.py:28`, `74`
  - `apps.catalog.items.services.sale_unit`, `qty_rule`, `stock_level`: `backend/apps/catalog/items/services.py:60`, `65`, `86`
  - `apps.catalog.pricing.services.effective_price`: `backend/apps/catalog/pricing/services.py:42`
  - `apps.catalog.images.serializers.serialize_item_image_public`: `backend/apps/catalog/images/serializers.py:51`
  - `apps.common.api.BusinessModelPermissions`: `backend/apps/common/api.py:36`
  - `apps.common.audit.record_audit`: `backend/apps/common/audit.py:96`
  - `apps.common.slugs.SLUG_MAX_LENGTH`, `slugify_vi`, `unique_slug`: `backend/apps/common/slugs.py:11`, `16`, `25`
  - `apps.sales.utils.money_str`: `backend/apps/sales/utils.py:44`
- Django (`Django==5.2.18` trong `backend/.venv/lib/python3.11/site-packages/`):
  - `Count`: `django/db/models/aggregates.py:159`
  - `Value`, `When`, `Case`: `django/db/models/expressions.py:1141`, `1573`, `1650`
  - `IntegerField`: `django/db/models/fields/__init__.py:2062`
  - `Coalesce`: `django/db/models/functions/comparison.py:70`
- Django REST Framework (`djangorestframework==3.18.3` trong `backend/.venv/lib/python3.11/site-packages/`):
  - `Field`, `CharField`, `SerializerMethodField`: `rest_framework/fields.py:283`, `718`, `1913`
  - `ModelSerializer`: `rest_framework/serializers.py:919`
  - `ValidationError`: `rest_framework/exceptions.py:143`
  - `UniqueValidator`: `rest_framework/validators.py:69`
  - `ModelViewSet`: `rest_framework/viewsets.py:243`
  - `APIView`: `rest_framework/views.py:105`
  - `AllowAny`: `rest_framework/permissions.py:133`
  - `Response`: `rest_framework/response.py:14`

### 4. Kết quả cổng kiểm chứng (20 dòng cuối từng lệnh)

- `cd backend && DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py collectstatic --noinput`:
```text
0 static files copied to '/Users/dangthiduyen/orca/workspaces/loc/claude-cr-a-be/backend/staticfiles', 154 unmodified, 403 post-processed.
```

- `cd backend && DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py test --parallel 1`:
```text
..................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................Finished: executed 0, downgraded 0, overdue escalated 0.
.................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................QA-INFO thiếu no-store (200): ['/api/sales/payments/']
...QA-INFO DELETE khach co don -> 409
....QA-LO2 escalate lần 2 -> 201 AiAction cùng bước: 2
.......QA-LO2 batch.retrieve theo Group: {'chu': 200, 'ql': 200, 'kho': 200, 'giao': 404, 'cskh': 404, 'direct': 404} rò-giá-vốn: {'chu': ['purchase_rate', 'landed_unit_cost', '110000'], 'ql': [], 'kho': []}
.....................................................................................................................................................................................................................................................................CẢNH BÁO: 1 đơn BOOKED quá hạn > 5 phút chưa bị huỷ — job huỷ TTL có thể đã chết (BR-BH-04). Hàng đang bị khoá vô hình.
CẢNH BÁO: 1 đơn BOOKED quá hạn > 5 phút chưa bị huỷ — job huỷ TTL có thể đã chết (BR-BH-04). Hàng đang bị khoá vô hình.
Job huỷ TTL khoẻ (không có đơn BOOKED quá hạn treo).
...................................................................................................................................................................................................................................................Error auto-confirming txn TXN-L7-EXACT -> order SO261221-DC9F2A: ValueError
......DW-26: không có người dùng nhóm owner đang hoạt động, bỏ qua chuyển Chủ txn QA-ORPH2
....DW-26: không có người dùng nhóm owner đang hoạt động, bỏ qua chuyển Chủ txn QA-ORPH
DW-26: không có người dùng nhóm owner đang hoạt động, bỏ qua chuyển Chủ txn QA-ORPH
.............................................................................................................  accounts: đã đổi tên 5 Group (giữ id)
  accounts: đã đổi tên 5 Group (giữ id)
...........s......................ss...........................................................................ssss.ss.......ssssssssss.......
----------------------------------------------------------------------
Ran 4244 tests in 270.414s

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

- Lô `C-BE`: mở rộng `shop_api.py` sang `selling_prices` + `hot_deal_count` ở gốc và 5 khoá khuyến mãi trên `items[]` (`compare_at_price`, `discount_percent`, `is_hot_deal`, `hot_deal_rank`, `promotion_ends_at`); `PRICE_CHANGED` và trần tổng giảm 50%.
- Lô `D-BE`: thêm `availability` (`"available"` / `"coming_soon"`) và `display_unit` trên `shop_api.py` và `ItemSerializer` (tổng đủ 17 khoá `items[]`).

## Lô A-ERP — Cây danh mục hai cấp, thứ tự, mô tả mục và câu nhắc nhóm cha trong ERP (`CR-1`, `CR-3`)

**Vai:** `fe-dev` · **Trạng thái:** Hoàn tất trên mock khớp hợp đồng `02b-tech-design.md` §3.5 & §6.2.
**Lệch thiết kế:** Không có.

### 1. Đã thực hiện

1. **Kiểu dữ liệu & tầng gọi API (`erp-console/features/catalog/types.ts`, `api.ts`)**:
   - Mở rộng `ItemGroup` đủ đúng 9 khoá theo `02b` §3.5 (`id`, `name`, `slug`, `parent`, `parent_name`, `sort_order`, `description`, `child_count`, `item_count`), không chứa khoá giá bán, giá vốn, lô hay tồn kho (`CR-1-AC15`).
   - Mở rộng `ItemGroupInput` (thêm `sort_order`, `description`) và `ItemGroupPatch` (`Partial` cho `name`, `parent`, `sort_order`, `description`, `slug`) để `PATCH /api/catalog/item-groups/{id}/` chỉ gửi trường đã đổi.
2. **Hàm thuần mô hình & thông điệp tiếng Việt (`erp-console/features/catalog/catalogModel.ts`, `messages.ts`)**:
   - `sortGroupsAsTree`: sắp danh sách nhóm thành cây 2 cấp khớp thứ tự BE (`root_sort`, `root_name`, `root_id`, cha trước con, rồi `sort_order`, `name`, `id`), có tập `seen` an toàn với dữ liệu cũ có vòng cha-con (`CR-1-AC3`).
   - `eligibleParentGroups` & `isGroupParentLocked`: lọc ô chọn nhóm cha chỉ gồm nhóm cấp 1 (`parent === null`) khác chính nhóm đang sửa; khoá ô cha khi `child_count > 0` kèm câu giải thích `"Nhóm này đang có nhóm con nên phải là nhóm cấp 1."` (`02b` §6.2).
   - `validateGroupName`, `validateGroupSortOrder`, `validateGroupDescription`, `groupDescriptionCountText`, `validateGroupDraft`: kiểm bắt buộc/độ dài tên (≤ 120), chặn đặt tên trùng mục ảo `"Hot deal"` (gộp khoảng trắng, không phân biệt hoa thường — `CR-1-AC9`), kiểm `sort_order` nguyên `0..9999` (`CR-1-AC11`), đếm và giới hạn mô tả ≤ 200 ký tự (`CR-1-AC4`, `CR-1-AC11`).
   - `groupInputOf`, `groupPatchOf`, `groupServerErrors`: dựng thân `POST`/`PATCH` chỉ gồm trường thay đổi (không bao giờ phát `parent` khi nhóm đang có con — `CR-1-AC2`, `CR-1-AC12`) và ánh xạ lỗi trường DRF 400 về từng ô trên hộp thoại.
   - `formatGroupOptionLabel`, `groupSelectOptions`, `parentGroupNotice`: hiển thị nhãn `"Cha › Con"` theo thứ tự cây (`CR-3-AC1`); sinh câu nhắc `"Món này chỉ hiện khi khách bấm <Cha>, không hiện ở <Con 1, Con 2…>."` khi chọn nhóm có nhóm con (`CR-3-AC2`) và trả `null` khi nhóm không có con (`CR-3-AC3`).
3. **Mock khớp hợp đồng BE (`erp-console/features/catalog/mock.ts`)**:
   - Dựng dữ liệu mẫu cây 2 cấp và trả đúng 9 khoá ở `GET/POST/PATCH /api/catalog/item-groups/`, sắp thứ tự cây và hỗ trợ lọc `?parent=`.
   - Mô phỏng đầy đủ kiểm tra của `02b` §3.5 & §8 R7: phân quyền (`owner` ghi được, các vai `manager`, `warehouse_staff`, `delivery_staff`, `customer_service` nhận `403`, không token `401`), kiểm vòng cha-con trước rồi giới hạn 2 cấp xuôi/ngược (`"Danh mục Shop chỉ có hai cấp."`), trùng tên (`"Tên nhóm đã có."`), trùng `"Hot deal"`, `public_text_error` + `public_claim_error` (chặn số điện thoại, giá, mã lô, nguồn tàu và các cụm L9 `"rẻ nhất"`, `"giá sốc nhất thị trường"`, `"giá gốc"`, `"xả kho"`, `"cận hạn"` không dấu/không hoa thường theo ranh giới từ), `sort_order` nguyên `0..9999`, `description` ≤ 200 ký tự, `DELETE` trả `405`.
4. **Giao diện ERP (`ItemGroupList.tsx`, `ItemGroupModal.tsx`, `ItemForm.tsx`, `catalog.module.css`)**:
   - `ItemGroupList.tsx`: hiển thị cây 2 cấp theo thứ tự, nhóm con thụt lề kèm nhánh nối CSS dùng token (`var(--border-strong)`), thêm cột số `"Thứ tự"` (`tabular-nums`, căn phải), ẩn nút `"Thêm nhóm hàng"` và cột `"Sửa"` với vai không có quyền (`CR-1-AC3`, `CR-1-AC13`).
   - `ItemGroupModal.tsx`: hỗ trợ tạo mới và sửa đầy đủ `name`, `parent`, `sort_order`, `slug`, `description` (có bộ đếm ký tự `/200` của `Field`); khoá ô `Nhóm cha` kèm câu giải thích khi `child_count > 0`; chỉ gửi trường đổi qua `PATCH` (nếu không đổi trường nào thì đóng hộp, không gọi mạng); tự đưa tiêu điểm về ô lỗi đầu tiên (`[aria-invalid="true"]`).
   - `ItemForm.tsx`: đổi ô chọn `Nhóm hàng` sang danh sách cây `"Cha › Con"` và hiển thị `FormAlert` cảnh báo (`kind="warn"`, `role="status"`) ngay dưới ô khi chọn nhóm cha đang có nhóm con mà vẫn cho phép lưu bình thường (`CR-3-AC1..AC3`).
   - Toàn bộ CSS chỉ dùng token từ `erp-console/shared/ui/tokens.css`, không có mã màu hex rời; không viết cứng tên nhóm dữ liệu ngoài `mock.ts` và `catalog.test.ts` (`02b` §8 R7).
5. **Kiểm thử đơn vị TDD & tài liệu module (`catalog.test.ts`, `README.md`)**:
   - Viết 13 ca kiểm thử đỏ trước rồi làm xanh trong `erp-console/features/catalog/catalog.test.ts` (tổng 57/57 test trong file, toàn bộ `erp-console` 1425/1425 test xanh), phủ `CR-1-AC1..AC13, AC15` và `CR-3-AC1..AC3`.
   - Cập nhật `erp-console/features/catalog/README.md`.

### 2. Giả định

- Không có giả định ngoài thiết kế đã duyệt (`02b-tech-design.md` §3.5, §6.2, §8 R7, §11). Khi người dùng bấm Lưu ở hộp `"Sửa nhóm hàng"` mà không thay đổi trường nào (`groupPatchOf` rỗng), hộp thoại đóng ngay không gửi `PATCH` rỗng để tránh ghi/gọi thừa (`CR-1-AC12`).

### 3. API ngoài & hàm dùng chung đã đối chiếu (`file:line`)

- React (`erp-console/node_modules/@types/react/index.d.ts`): `useState` (`:1883`), `useRef` (`:2008`), `useEffect` (`:2045`), `useMemo` (`:2077`), `useId` (`:2158`).
- Next.js (`erp-console/node_modules/next/dist/client/components/navigation.d.ts`): `useSearchParams` (`:24`), `useRouter` (`:62`).
- Vitest (`erp-console/node_modules/vitest/dist/index.d.ts`): `describe`, `expect`, `it` (`:1074`).
- Shared ERP (`erp-console/shared/`):
  - `apiFetch`, `ApiError`, `loadErrorText`, `Paginated` (`erp-console/shared/lib/http.ts:20,38,208,306`).
  - `fold`, `matches` (`erp-console/shared/lib/search.ts:4,15`).
  - `Field` — `as="select"`, `as="textarea"`, `type="number"`, `counter`, `maxLength` (`erp-console/shared/ui/form/Field.tsx:25,36,47,54,154`).
  - `FormAlert` (`erp-console/shared/ui/form/FormAlert.tsx:11`), `FormPage` (`erp-console/shared/ui/form/FormPage.tsx:51`), `FormSection`, `FormGrid` (`erp-console/shared/ui/form/FormSection.tsx:13,27`).
  - `useSubmit`, `primaryLabel`, `fieldErrorsOf` (`erp-console/shared/ui/form/useSubmit.ts:51,62,73`).
  - `Modal` (`erp-console/shared/ui/overlay/Modal.tsx:30`), `useToast` (`erp-console/shared/ui/overlay/Toast.tsx:37`).
  - `DataTable`, `Column` (`erp-console/shared/ui/list/DataTable.tsx:13,112`), `FilterBar` (`erp-console/shared/ui/list/FilterBar.tsx:62`), `ListPage` (`erp-console/shared/ui/list/ListPage.tsx:33`).
  - `Icon` (`erp-console/shared/ui/Icon.tsx:2`), `NoPermission` (`erp-console/shared/ui/states/NoPermission.tsx:8`), `Switch` (`erp-console/shared/ui/form/Choice.tsx:18`).
- Catalog nội bộ (`erp-console/features/catalog/`):
  - `catalogAbility`, `CATALOG_PERM` (`erp-console/features/catalog/permissions.ts:4,53`).
  - `useItemGroups` (`erp-console/features/catalog/useCatalogList.ts:29`).
  - `useGroupOptions`, `useItemOptions` (`erp-console/features/catalog/useCatalogOptions.ts:58,63`).

### 4. File đã sửa & tạo mới (lô A-ERP)

- Sửa:
  - `erp-console/features/catalog/types.ts`
  - `erp-console/features/catalog/api.ts`
  - `erp-console/features/catalog/mock.ts`
  - `erp-console/features/catalog/catalogModel.ts`
  - `erp-console/features/catalog/messages.ts`
  - `erp-console/features/catalog/catalog.test.ts`
  - `erp-console/features/catalog/catalog.module.css`
  - `erp-console/features/catalog/README.md`
  - `erp-console/features/catalog/components/ItemGroupList.tsx`
  - `erp-console/features/catalog/components/ItemGroupModal.tsx`
  - `erp-console/features/catalog/components/ItemForm.tsx`
- Mới:
  - `doc/features/2026-12-12-shop-category-rename/03-dev-notes.md`

### 5. Kết quả cổng kiểm chứng (20 dòng cuối mỗi lệnh)

#### 5.1 `cd erp-console && npm ci`
```text
added 204 packages, and audited 205 packages in 4s

81 packages are looking for funding
  run `npm fund` for details

found 0 vulnerabilities
```

#### 5.2 `cd erp-console && npx tsc --noEmit`
```text
(exit 0, không có lỗi kiểu)
```

#### 5.3 `cd erp-console && npm test`
```text
     ✓ BE trả limits phẳng {kg, vnd} (chuỗi); ô hiện đúng giá trị của người dùng 546ms
     ✓ lưu qua API với kg để trống: 200, ngưỡng kg biến mất, vnd giữ 517ms
     ✓ BE từ chối chuỗi rỗng ở ngưỡng (mock giống BE: số không hợp lệ -> 400) 506ms
   ✓ SR-AIS-03: lưu không làm mất cấu hình nhóm (6)
     ✓ nền: nhóm Thu mua OFF làm mọi lệnh của nhóm OFF 754ms
     ✓ đổi 1 lệnh rồi lưu bằng buildMyConfigPayload: mọi lệnh khác giữ nguyên mức, nhóm vẫn OFF 1263ms
     ✓ không đổi gì rồi lưu: không lệnh nào đổi mức (đặc biệt không OFF -> C/A) 1258ms
     ✓ ghi lại đủ cả nhóm chưa cấu hình: giá trị gửi bằng đúng giá trị mặc định nên mức không đổi 755ms
     ✓ tái hiện lỗi cũ: lưu KHÔNG kèm groups thì BE đặt lại group_levels = {} và lệnh OFF thành C 1260ms
   ✓ B1: ô ngưỡng theo cờ supports_limits, không theo việc limits đang có khoá (5)
     ✓ xoá cả hai ô rồi lưu qua mock: BE trả limits null nhưng supports_limits vẫn true nên ô còn để nhập lại 538ms
   ✓ B2: thông báo lỗi lưu nêu rõ lệnh nào (5)
     ✓ qua mock thật: lệnh ngoài quyền gửi lên -> 400 BR-AI-19, thông báo nêu id lệnh sai (mock trải errors như BE) 505ms

 Test Files  123 passed (123)
      Tests  1425 passed (1425)
   Start at  00:26:31
   Duration  8.57s (tests 58%, transform 26%, import 14%, worker 2%)

    Isolate  123 workers spawned · ~98ms startup each (spawn + environment, per file)
             at least ~1.62s faster with isolate: false — reuses workers across files instead of one per file
```

#### 5.4 `cd erp-console && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build`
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
├ ○ /stocktake/edit                        142 B         131 kB
├ ○ /stocktake/new                         143 B         131 kB
├ ○ /suppliers                           9.68 kB         135 kB
├ ○ /suppliers/detail                    5.29 kB         150 kB
├ ○ /vouchers                            6.78 kB         149 kB
├ ○ /vouchers/edit                         208 B         150 kB
└ ○ /vouchers/new                          208 B         150 kB
+ First Load JS shared by all             103 kB
  ├ chunks/1255-1886d13c927fe969.js      46.4 kB
  ├ chunks/4bd1b696-100b9d70ed4e49c1.js  54.2 kB
  └ other shared chunks (total)          2.78 kB

○  (Static)  prerendered as static content
```

#### 5.5 `python3 scripts/check_naming.py && python3 scripts/sync_ai_workspace.py --check && python3 scripts/test_ai_guard.py`
```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemGroupModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
sync_ai_workspace: OK - 0 file, 21 liên kết khớp .claude/.
48/48 ca đúng, định dạng Claude và Antigravity đúng
```

### 6. Việc còn lại & câu hỏi 🔴

- **Câu hỏi 🔴:** Không có.
- **Việc còn lại sau khi gộp:** Điều phối viên và `qa-tester` đối chiếu với API thật của lô `A-BE` (`NEXT_PUBLIC_USE_MOCK=0`) và chụp ảnh màn hình cây Nhóm hàng (`CR-1-AC3`) cùng câu nhắc chọn nhóm cha ở form mặt hàng (`CR-3-AC1, AC2`) trên cổng 3100 (theo đặc tả lô A-ERP: worker không bật cổng 8000/3000/3100).

## Lô A-SHOP — `fe-dev` (CR-2, CR-4)

> Vai: `fe-dev` (Gemini 4 Carbon) · Ngày: 2026-12-21 · Story: **CR-2, CR-4** (`02-stories.md`, `02b-tech-design.md`, `02c-giao-viec.md`).

### 1. Những gì đã thực hiện

- **Hợp đồng kiểu dữ liệu & mock 2 cấp (`frontend/lib/types.ts`, `frontend/lib/mock.ts`)**:
  - Mở rộng `GroupIcon` thêm `"snowflake" | "package"` (dùng sẵn nét vẽ trong `components/ui/Icon.tsx`).
  - Cập nhật `CatalogGroup` đủ 6 khoá hợp đồng lô A (`slug`, `name`, `parent_slug`, `sort_order`, `description`, `item_count`) và `CatalogItem.group` đủ 3 khoá (`slug`, `name`, `parent_slug`).
  - Cập nhật dữ liệu giả trong `lib/mock.ts` sang cây 2 cấp (`Tươi sống` (1, có mô tả) › `Combo` (1), `Cá` (2), `Hải sản` (3); `Cấp đông` (2); `Ngâm tương` (3, có món `BUNDLE` dạng hũ `HU-CA-HOI` không thuộc nhóm `combo`); giữ nhóm `Tôm` rỗng để kiểm thử nhánh nhóm 0 món / link cũ).
- **Hàm thuần cây danh mục, lọc nhóm cha–con & biểu tượng (`frontend/features/catalog/catalogView.ts`, `groupIcon.ts`, `README.md`, `frontend/components/shopLinks.ts`)**:
  - `groupHref(slug)` thống nhất trả `/shop/?group=<slug>` cho mọi nhóm kể cả `combo` (bỏ nhánh `?type=combo` theo CR-4-AC1, AC5).
  - Bổ sung `matchesGroup`, `topLevelGroups`, `childGroupsOf`, `activeRootGroupSlug`, `resolveCatalogQuery`:
    - Chọn nhóm cha (`?group=tuoi-song`) lấy món thuộc chính nhóm cha và mọi nhóm con (`parent_slug === "tuoi-song"`), vẫn đưa món hết hàng (`stock_level === "out"`) xuống cuối (CR-2-AC2, AC8).
    - Chọn nhóm con (`?group=combo`, `?group=hai-san`) chỉ lấy món của nhóm con đó; món `BUNDLE` thuộc nhóm khác (`ngam-tuong`) không lọt vào `combo` (CR-2-AC3, CR-4-AC1, AC4, CR-10-AC7).
    - Link cũ `/shop/?type=combo`: khi danh mục có nhóm `combo` thì báo `redirectHref` sang `/shop/?group=combo` (giữ nguyên `q`, `sort`); khi không có nhóm `combo` thì trả trạng thái trống kèm danh sách nhóm cấp 1 gợi ý, không lọc theo `item_type === "BUNDLE"` (CR-4-AC2, AC3).
    - Link nhóm không tồn tại hoặc đã ẩn (`?group=khong-co`, `?group=tom` rỗng) trả trạng thái `unknownGroup` / `empty` để màn hình gợi ý các nhóm cấp 1 đang có hàng (CR-2-AC6).
  - `groupIconOf(slug)`: ánh xạ `cap-dong*` → `"snowflake"`, `ngam-tuong*` → `"package"`, `tom*`/`hai-san*` → `"shrimp"`, `muc*`/`bach-tuoc*` → `"squid"`, `cua*`/`ghe*` → `"crab"`, `combo*` → `"combo"`, `ca*` và slug mới chưa có trong bảng (`xyz`) → `"fish"` an toàn không lỗi giao diện (CR-2-AC11).
  - Cập nhật `frontend/features/catalog/README.md` có sơ đồ Mermaid đầu file.
- **Khung điều hướng, trang chủ, danh mục & chi tiết món**:
  - `frontend/components/{ShopFrame.tsx, ShopHeader.tsx, ShopHeader.module.css}`: thanh điều hướng máy tính dựng từ `topLevelGroups` kèm danh sách `children`; nhóm cấp 1 có nhóm con có nút mũi tên mở `Popover` nhóm con khi rê chuột hoặc bấm bàn phím (`aria-expanded`, `aria-controls` chỉ gắn khi mở để đạt chuẩn `axe-core`, đóng bằng `Escape`).
  - `frontend/features/home/components/{HomeScreen.tsx, HomeScreen.module.css}` & `frontend/components/catalog/CategoryTile.module.css`: dải danh mục đầu trang chủ chỉ vẽ các nhóm cấp 1 theo thứ tự API trả về (`repeat(auto-fit, minmax(60px, 1fr))` trên điện thoại để co giãn đẹp với 3–6 nhóm cấp 1, `text-wrap: balance` cho nhãn); khối `"Combo nấu nhanh"` lọc theo `matchesGroup(i, "combo")` và dẫn tới `groupHref("combo")`. Không đụng hằng `DEFAULT_BANNER_TITLE` (lô E3).
  - `frontend/features/catalog/components/{CatalogScreen.tsx, CatalogScreen.module.css}` & `frontend/components/catalog/{SideFilter.tsx, SideFilter.module.css}`:
    - Hàng chip cấp 1 (`"Tất cả"` + nhóm cấp 1); khi đang chọn nhóm cha có con hoặc một nhóm con thì hiện thêm hàng chip con ngang cuộn được trên 360 px (`Chip` `aria-pressed`) gồm chip `"Tất cả <Tên cha>"` và các nhóm con (CR-2-AC2, AC3, AC12).
    - Hiện dòng `description` của nhóm đang chọn ngay dưới tiêu đề trên cả điện thoại (360 px) và máy tính (1280 px) khi nhóm có mô tả (CR-2-AC2).
    - Chuyển hướng `router.replace` từ `/shop/?type=combo` sang `/shop/?group=combo` khi có nhóm `combo`; hiện `EmptyState` kèm các nút nhóm cấp 1 gợi ý khi nhóm không tồn tại hoặc 0 món (CR-2-AC6, CR-4-AC2, AC3).
    - `SideFilter` trên máy tính mở danh sách con thụt lề khi đang ở nhóm cha hoặc một nhóm con của nó; `Breadcrumb` hiển thị đủ cấp `Trang chủ › Hàng đang có › <Nhóm cha> › <Nhóm con>`.
  - `frontend/features/catalog/components/ItemDetailScreen.tsx`: **chỉ** cập nhật dòng liên kết nhóm ở bảng `"Thông tin sản phẩm"` (`Danh mục`) và `Breadcrumb` 2 cấp dùng `groupHref` + nhóm cha từ `getCatalog()` đã cache (CR-2-AC7).
- **Kiểm thử hàm thuần (TDD) & bộ kiểm thử tự động E2E**:
  - `frontend/scripts/test-catalog-view.mjs`: viết trước 18 ca kiểm thử mới cho CR-2 & CR-4 (chạy đỏ `31/45 đạt, 14 sai` trước khi sửa hàm, sau khi hiện thực xanh `45/45 đạt, 0 sai`).
  - `frontend/e2e/{shop_seed.py, shop_full_flow.py, shop_general_rules.py, shop_design_screens.py}`: cập nhật dữ liệu mầm cây 2 cấp theo `02c` dòng 84–86 (chuyển tôm/mực/bạch tuộc/ghẹ sang `Hải sản`, cá hồi sang `Cấp đông`, thêm hũ `BUNDLE` ở `Ngâm tương`, giữ nhóm cũ rỗng cho ca link cũ) và bổ sung kiểm thử đầy đủ cho `CR-2-AC1,2,3,6,7,8,9,10,11,12` và `CR-4-AC1..5`, màn `A2b`/`DK2b`. Đã kiểm biên dịch Python (`py_compile`) và kiểm giao diện bằng Playwright Chromium ở 360 px + 1280 px trên bản build mock cổng ngẫu nhiên (`127.0.0.1:0`, không đụng cổng `8000/3000/3100`).

### 2. Giả định & đối chiếu hợp đồng

- **Không có lệch thiết kế** so với `02b-tech-design.md`.
- Theo phân tách phạm vi giữa lô A-SHOP, C-SHOP và D-SHOP trong `02b` §3.1 và `02c` dòng 54, 58, 62: lô A-SHOP mở rộng đúng 6 khoá `CatalogGroup` và 3 khoá `CatalogItem.group` (`slug`, `name`, `parent_slug`), giữ nguyên `price: Money` và 2 khoá gốc `groups`, `items` để tương thích với các file ngoài phạm vi lô A (`CartContext.tsx`, `reconcile.ts`, `cardItem.ts`); các khoá khuyến mãi (`hot_deal_count`, 5 khoá món) thuộc lô C-SHOP và `availability` / `price: Money | null` / `SaleUnit` thuộc lô D-SHOP.
- Không chữ cứng `"Tươi sống"`, `"Cấp đông"`, `"Ngâm tương"` nào nằm trong `frontend/components` hay `frontend/features` (ngoài file mock dữ liệu giả — `02b` §8 R7). Mọi CSS chỉ dùng biến token, không mã màu hex rời, không `transition: all`.

### 3. API ngoài và module dùng tới (`file:line`)

- **Next.js 15.5.29**:
  - `Link`: `frontend/node_modules/next/dist/client/link.d.ts:100`
  - `useSearchParams`: `frontend/node_modules/next/dist/client/components/navigation.d.ts:24`
  - `usePathname`: `frontend/node_modules/next/dist/client/components/navigation.d.ts:42`
  - `useRouter`: `frontend/node_modules/next/dist/client/components/navigation.d.ts:62`
  - `AppRouterInstance.replace`: `frontend/node_modules/next/dist/shared/lib/app-router-context.shared-runtime.d.ts:118`
- **React 18**:
  - `useState`: `frontend/node_modules/@types/react/index.d.ts:1883`
  - `useRef`: `frontend/node_modules/@types/react/index.d.ts:2008`
  - `useEffect`: `frontend/node_modules/@types/react/index.d.ts:2045`
  - `useCallback`: `frontend/node_modules/@types/react/index.d.ts:2069`
  - `useMemo`: `frontend/node_modules/@types/react/index.d.ts:2077`
  - `useId`: `frontend/node_modules/@types/react/index.d.ts:2158`
- **Module nội bộ Shop (`frontend/`)**:
  - `getCatalog`, `getCatalogItem`: `frontend/lib/api.ts:93`, `frontend/lib/api.ts:135`
  - `foldVietnamese`: `frontend/lib/text.ts:19`
  - `formatPriceVnd`, `formatKg`, `todayInVietnam`: `frontend/lib/format.ts:29`, `frontend/lib/format.ts:33`, `frontend/lib/format.ts:40`
  - `formatQty`: `frontend/lib/quantity.ts:117`
  - `Icon`, `IconName` (`"snowflake"`, `"package"`): `frontend/components/ui/Icon.tsx:4`, `frontend/components/ui/Icon.tsx:38`, `frontend/components/ui/Icon.tsx:41`, `frontend/components/ui/Icon.tsx:130`
  - `Chip`: `frontend/components/ui/Chip.tsx:26`
  - `Breadcrumb`: `frontend/components/ui/Breadcrumb.tsx:19`
  - `Popover`: `frontend/components/ui/Popover.tsx:28`
  - `EmptyState`: `frontend/components/ui/EmptyState.tsx:41`
  - `ErrorState`: `frontend/components/ui/ErrorState.tsx:19`
  - `Skeleton`: `frontend/components/ui/Skeleton.tsx:13`
  - `cx`: `frontend/components/ui/cx.ts:2`
  - `SortControl`, `SortValue`: `frontend/components/catalog/SortControl.tsx:10`, `frontend/components/catalog/SortControl.tsx:26`
  - `ProductCard`: `frontend/components/catalog/ProductCard.tsx:53`
  - `toCardItem`, `itemHref`: `frontend/features/catalog/cardItem.ts:7`, `frontend/features/catalog/cardItem.ts:24`
  - `useSearchSuggest`: `frontend/features/catalog/useSearchSuggest.ts:18`
  - `useCartActions`: `frontend/features/cart/useCartActions.ts:17`

### 4. Kết quả cổng kiểm chứng (20 dòng cuối từng lệnh)

#### Lệnh 1: `cd frontend && npm ci && npx tsc --noEmit && node scripts/test-catalog-view.mjs && node scripts/test-cart-reconcile.mjs && node scripts/test-voucher.mjs && node scripts/test-quantity.mjs && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build && node scripts/check-no-mock.mjs`
```text
Route (app)                                 Size  First Load JS
┌ ○ /                                    7.39 kB         142 kB
├ ○ /_not-found                            574 B         104 kB
├ ○ /about                               4.29 kB         139 kB
├ ○ /blog                                 9.3 kB         147 kB
├ ○ /install-app                         5.58 kB         136 kB
├ ○ /pages                               5.39 kB         139 kB
├ ○ /shop                                10.5 kB         145 kB
├ ○ /shop/cart                           10.5 kB         149 kB
├ ○ /shop/checkout                       22.7 kB         157 kB
├ ○ /shop/item                           6.23 kB         141 kB
└ ○ /shop/orders                         15.8 kB         150 kB
+ First Load JS shared by all             103 kB
  ├ chunks/255-0e5ac6cd71b0e266.js       46.7 kB
  ├ chunks/4bd1b696-c023c6e3521b1417.js  54.2 kB
  └ other shared chunks (total)          2.06 kB


○  (Static)  prerendered as static content

check-no-mock: 4 file mock, 26 chuỗi seed, 75 file build (out/)
check-no-mock: XANH — không thấy seed mock nào trong bản build.
```
*(Đầu ra 4 bộ test hàm thuần ngay trước bước build trong cùng lệnh: `test-catalog-view: 45/45 đạt, 0 sai` · `test-cart-reconcile: 33/33 đạt, 0 sai` · `43/43 ca đạt` · `test-quantity: 65/65 đạt, 0 sai (lib/quantity.ts)`.)*

#### Lệnh 2: `python3 scripts/check_naming.py && python3 scripts/sync_ai_workspace.py --check && python3 scripts/test_ai_guard.py`
```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
sync_ai_workspace: OK - 0 file, 21 liên kết khớp .claude/.
48/48 ca đúng, định dạng Claude và Antigravity đúng
```

### 5. Việc còn lại & câu hỏi

- **Việc còn lại**: Sau khi gộp lô `0` + `A-BE` + `A-SHOP`, điều phối viên / `qa-tester` chạy `python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow` trên cổng `8000/3000/3100` (worker không chạy cổng cố định theo đúng spec).
- **Câu hỏi 🔴**: Không có.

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

## Lô B-ERP — Đặt kỳ giá khuyến mãi, cảnh báo dưới giá vốn theo quyền và câu nhắc giá niêm yết (CR-5, CR-6, CR-7-AC7)

### 1. Đã làm gì

- **Phân quyền giao diện**:
  - `erp-console/features/catalog/permissions.ts`: thêm `viewItemPromotion`, `addItemPromotion`, `changeItemPromotion` vào `CATALOG_PERM` và `viewPromotions`, `addPromotion`, `changePromotion` vào `CatalogAbility` / `catalogAbility`.
  - `erp-console/features/auth/mock.ts`: thêm 4 dòng quyền của migration 0013 vào `GROUP_PERMS` (`owner`: `catalog.view_itempromotion`, `catalog.add_itempromotion`, `catalog.change_itempromotion`; `manager`: `catalog.view_itempromotion`) — **đã được điều phối viên cho phép qua Orca (`msg_60857bcf19ca`)** để chế độ mock khớp quyền thật `02b` §3.6 dòng 293.
- **Module mới `erp-console/features/catalog/promotions/`** (tách rời hoàn toàn khỏi `catalog/{types,api,mock,catalogModel,messages}.ts` của lô A):
  - `types.ts`: kiểu `ItemPromotion`, `ItemPromotionPreview` (`id: number | null`, `below_cost_warning?: boolean` tuỳ chọn), `ItemPromotionInput`, `ItemPromotionPatch`, `EndPromotionInput`, `PromotionStatus`, `PromotionEndReason`, `PromotionListParams`, `CatalogListParams`.
  - `messages.ts`: toàn bộ nhãn trạng thái, cột bảng, tiêu đề hộp thoại, câu nhắc và câu lỗi khớp nguyên văn `02-stories.md` và `02b` §3.6.
  - `promotionModel.ts`: bảng nhãn trạng thái `PROMOTION_STATUS`, tính trạng thái theo ngày giờ Việt Nam `computePromotionStatus`, đọc số tiền nguyên đồng `parseSalePrice`, kiểm form `validatePromotionCreate` / `validatePromotionUpdate` (chặn nâng giá, rút ngày kết thúc, đổi ngày bắt đầu khi kỳ đang chạy), dựng `promotionPatchOf` chỉ gửi trường đổi, đọc câu nhắc `promotionWarningsOf` (`over_half_warning` và `below_cost_warning` **chỉ khi phản hồi có khoá**), kiểm kết thúc sớm `validateEndPromotion` (chặn thiếu ghi chú khi chọn "Lý do khác" và chặn dãy ≥ 9 chữ số), hàm `listPriceBelowRunningPromoWarning` cho hộp đặt giá niêm yết.
  - `api.ts`: `listPromotions`, `listAllRunningPromotions`, `createPromotion`, `previewPromotion`, `updatePromotion`, `endPromotion`, `cancelPromotion`, `listItemsWithPromotion` (`?on_promotion=1`), loại bỏ mock khỏi bản build thật khi `NEXT_PUBLIC_USE_MOCK !== "1"`.
  - `mock.ts`: mô phỏng đầy đủ `/api/catalog/item-promotions/` (`GET`, `POST`, `POST preview/`, `PATCH`, `POST <id>/end/`, `POST <id>/cancel/`, `DELETE → 405`), kiểm quyền theo từng vai, kiểm chồng kỳ / giá < niêm yết mọi ngày / món ngừng bán, tính giá gạch 7 ngày và chỉ gắn khoá `below_cost_warning` khi người gọi có `inventory.view_costprice`; bọc lọc `?on_promotion=1` trên dữ liệu mặt hàng mock.
  - `promotions.module.css`: chỉ dùng biến token trong `shared/ui/tokens.css`, 0 mã màu hex rời.
  - `components/PromotionSection.tsx`: khối "Giá khuyến mãi" trên trang chi tiết món, lịch sử kỳ mới nhất trước, ẩn nút đặt/sửa/kết thúc/huỷ khi thiếu quyền.
  - `components/PromotionForm.tsx`: hộp thoại đặt/sửa kỳ khuyến mãi; khi tạo mới gọi `POST /api/catalog/item-promotions/preview/` có debounce 280 ms (huỷ bằng `AbortController`), hiện mức giảm + %, báo trước Shop có gạch giá cũ không, hiện câu nhắc giảm > 50% (CR-5-AC10, không chặn lưu) và cảnh báo dưới giá vốn chỉ khi phản hồi có khoá `below_cost_warning === true` (CR-6-AC1..AC4).
  - `components/EndPromotionDialog.tsx`: hộp kết thúc sớm kỳ đang chạy, bắt chọn lý do ("Hết hàng" / "Lý do khác" + ghi chú ≤ 200 ký tự, không chứa số điện thoại).
  - `components/CancelPromotionDialog.tsx`: hộp xác nhận huỷ kỳ sắp chạy (chuyển trạng thái "Đã huỷ", giữ bản ghi).
  - `promotion.test.ts`: 22 ca kiểm thử Vitest (viết đỏ trước theo TDD) phủ quyền, nhãn trạng thái, kiểm form, dựng PATCH, chặn sửa bất lợi, câu nhắc > 50%, tách khoá `below_cost_warning`, câu nhắc `SetPriceModal`, hợp đồng mock và wire JSON khi gọi mạng thật.
- **Tích hợp màn hiện có**:
  - `erp-console/features/catalog/useCatalogList.ts`: mở rộng `useCatalogList` nhận `onPromotion`, thêm `useItemPromotions` và `useRunningPromotions` (dùng chung cache `useResource` cho danh sách món và hộp đặt giá).
  - `erp-console/features/catalog/components/ItemDetailScreen.tsx`: gắn `PromotionSection` khi người dùng có `viewPromotions`.
  - `erp-console/features/catalog/components/ItemListTab.tsx`: thêm bộ lọc `on_promotion=1` và cột huy hiệu "Đang khuyến mãi" (dựa trên một lần tải `?status=running` khớp theo `item`), ẩn hoàn toàn với vai không có `viewPromotions` (như nhân viên kho).
  - `erp-console/features/catalog/components/SetPriceModal.tsx`: hiện câu nhắc `"Giá niêm yết mới thấp hơn giá khuyến mãi đang chạy."` (không chặn lưu, CR-7-AC7) khi món đang chọn có kỳ `running` với giá khuyến mãi ≥ giá niêm yết mới.

### 2. Lệch thiết kế / Giả định

- **Lệch thiết kế**: Không có (bám sát 100% contract `02b-tech-design.md` §3.6 và §6.2).
- **Giả định**: Khi đang **sửa** một kỳ đã tồn tại (`running` hoặc `scheduled`), `PromotionForm` tính hiển thị tạm mức giảm từ `list_price` công khai của kỳ đó thay vì gọi `POST /preview/` (vì `POST /preview/` theo `02b` §3.6 chạy cùng luật `POST` tạo mới nên sẽ báo chồng kỳ với chính bản ghi đang sửa); riêng `below_cost_warning` tuyệt đối không bao giờ tự tính ở FE mà chỉ đọc khi khoá có sẵn từ phản hồi máy chủ.

### 3. API trong repo đã đọc và sử dụng (`file:line`)

- `erp-console/shared/lib/http.ts:20` (`ApiError`), `:38` (`Paginated`), `:208` (`apiFetch`), `:306` (`loadErrorText`)
- `erp-console/shared/lib/format.ts:13` (`vnd`), `:83` (`todayInVietnam`), `:100` (`dateKeyInVietnam`), `:106` (`dateOnly`)
- `erp-console/shared/lib/moneyInput.ts:23` (`splitFraction`), `:94` (`formatMoneyInput`)
- `erp-console/shared/lib/enums.ts:8` (`EnumEntry`), `:9` (`EnumTable`), `:345` (`enumOf`), `:351` (`enumLabel`)
- `erp-console/shared/lib/usePagedList.ts:30` (`usePagedList`)
- `erp-console/shared/lib/useResource.ts:76` (`useResource`)
- `erp-console/shared/ui/Chip.tsx:10` (`Chip`)
- `erp-console/shared/ui/Icon.tsx:2` (`Icon`)
- `erp-console/shared/ui/detail/Section.tsx:20` (`Section`)
- `erp-console/shared/ui/list/DataTable.tsx:13` (`Column`), `:112` (`DataTable`)
- `erp-console/shared/ui/form/Field.tsx:54` (`Field`)
- `erp-console/shared/ui/form/FormAlert.tsx:11` (`FormAlert`)
- `erp-console/shared/ui/form/Choice.tsx:39` (`RadioGroup`)
- `erp-console/shared/ui/form/SummaryBlock.tsx:5` (`SummaryRow`), `:16` (`SummaryBlock`)
- `erp-console/shared/ui/form/useSubmit.ts:62` (`primaryLabel`), `:73` (`useSubmit`)
- `erp-console/shared/ui/overlay/Modal.tsx:30` (`Modal`)
- `erp-console/shared/ui/overlay/ConfirmModal.tsx:39` (`ConfirmModal`)
- `erp-console/features/auth/components/AuthProvider.tsx:276` (`useAuth`)
- `erp-console/features/auth/mock.ts:229` (`mockUsers`), `:241` (`saveMockUsers`), `:436` (`MOCK_UNAUTHORIZED`), `:453` (`mockRequireUser`), `:480` (`mockLogin`)
- `erp-console/features/catalog/api.ts:58` (`itemListQuery`), `:79` (`listItems`)
- `erp-console/features/catalog/catalogModel.ts:23` (`moneyDigits`), `:38` (`AMOUNT_MAX_DIGITS`), `:78` (`addDays`), `:86` (`CURRENCY_UNIT`), `:127` (`priceInfo`)
- `erp-console/features/catalog/voucherModel.ts:78` (`hasLongDigitRun`)
- `erp-console/features/catalog/mock.ts:737` (`mockCatalogApi`)

### 4. Bằng chứng cổng kiểm chứng (20 dòng cuối từng lệnh)

- **`cd erp-console && npm ci && npx tsc --noEmit`**:
  ```text
  added 204 packages, and audited 205 packages in 3s

  81 packages are looking for funding
    run `npm fund` for details

  found 0 vulnerabilities
  (tsc --noEmit exit 0)
  ```
- **`cd erp-console && npm test`**:
  ```text
     ✓ SR-AIS-03: lưu không làm mất cấu hình nhóm (6)
       ✓ nền: nhóm Thu mua OFF làm mọi lệnh của nhóm OFF 759ms
       ✓ đổi 1 lệnh rồi lưu bằng buildMyConfigPayload: mọi lệnh khác giữ nguyên mức, nhóm vẫn OFF 1260ms
       ✓ không đổi gì rồi lưu: không lệnh nào đổi mức (đặc biệt không OFF -> C/A) 1258ms
       ✓ ghi lại đủ cả nhóm chưa cấu hình: giá trị gửi bằng đúng giá trị mặc định nên mức không đổi 753ms
       ✓ tái hiện lỗi cũ: lưu KHÔNG kèm groups thì BE đặt lại group_levels = {} và lệnh OFF thành C 1257ms
     ✓ B1: ô ngưỡng theo cờ supports_limits, không theo việc limits đang có khoá (5)
       ✓ xoá cả hai ô rồi lưu qua mock: BE trả limits null nhưng supports_limits vẫn true nên ô còn để nhập lại 504ms
     ✓ B2: thông báo lỗi lưu nêu rõ lệnh nào (5)
       ✓ qua mock thật: lệnh ngoài quyền gửi lên -> 400 BR-AI-19, thông báo nêu id lệnh sai (mock trải errors như BE) 503ms

   Test Files  124 passed (124)
        Tests  1434 passed (1434)
     Start at  00:29:05
     Duration  8.28s (tests 58%, transform 24%, import 16%, worker 3%)
  ```
- **`cd erp-console && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build && node scripts/check-no-mock.mjs`**:
  ```text
  ├ ○ /returns                             2.73 kB         138 kB
  ├ ○ /returns/detail                      7.12 kB         149 kB
  ├ ○ /set-password                        2.84 kB         116 kB
  ├ ○ /staff                               8.96 kB         143 kB
  ├ ○ /staff/detail                        7.09 kB         148 kB
  ├ ○ /stocktake                           9.61 kB         130 kB
  ├ ○ /stocktake/detail                    9.81 kB         146 kB
  ├ ○ /stocktake/edit                        141 B         131 kB
  ├ ○ /stocktake/new                         143 B         131 kB
  ├ ○ /suppliers                           9.68 kB         135 kB
  ├ ○ /suppliers/detail                    5.29 kB         150 kB
  ├ ○ /vouchers                            7.63 kB         148 kB
  ├ ○ /vouchers/edit                         210 B         149 kB
  └ ○ /vouchers/new                          211 B         149 kB
  + First Load JS shared by all             103 kB
    ├ chunks/1255-1886d13c927fe969.js      46.4 kB
    ├ chunks/4bd1b696-100b9d70ed4e49c1.js  54.2 kB
    └ other shared chunks (total)          2.79 kB

  ○  (Static)  prerendered as static content

  check-no-mock: 33 file mock, 208 chuỗi seed, 270 file build (out/)
  check-no-mock: XANH — không thấy seed mock nào trong bản build.
  ```
- **`python3 scripts/check_naming.py && python3 scripts/sync_ai_workspace.py --check && python3 scripts/test_ai_guard.py`**:
  ```text
  check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
  check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
  check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
  check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
  check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
  sync_ai_workspace: OK - 0 file, 21 liên kết khớp .claude/.
  48/48 ca đúng, định dạng Claude và Antigravity đúng
  ```

### 5. Việc còn lại

- Chạy kiểm thử tích hợp với backend thật (`NEXT_PUBLIC_USE_MOCK=0`) và chụp ảnh màn ERP 360 px / 1280 px trên cổng 3100/8000 sau khi điều phối viên gộp nhánh `B-BE` và `B-ERP` (theo quy định trong spec: worker không tự bật/chiếm cổng 8000/3000/3100).
- Không có câu hỏi 🔴 mở.

## Lô C-BE — Giá bán hôm nay dùng chung, mục ảo Hot deal trên Shop, `PRICE_CHANGED`, trần tổng giảm 50% và lãi lỗ khuyến mãi (CR-7, CR-8, CR-9)

> Vai: `be-dev` (Gemini 4 Carbon) · Ngày: 2026-12-21 · Story/AC phụ trách: **CR-7** (AC1…AC9, AC11…AC14), **CR-8** (AC1…AC10), **CR-9** (AC1…AC10), **CR-6-AC6** (phần Shop) (`02c-giao-viec.md:57, 170-182`).

### 1. Tệp đã thêm / sửa

- `backend/apps/catalog/pricing/selling.py` (mới):
  - `SellingPrice` (`frozen=True` dataclass: `rate`, `list_rate`, `promotion`, `compare_at`, `discount_percent`, `ends_at`), `selling_price(item, *, now=None)` và `selling_prices(items, *, now=None)` (số truy vấn cố định: 1 truy vấn `ItemPrice` theo `EFFECTIVE_ORDER` + 1 truy vấn `ItemPromotion` chưa huỷ theo `("-start_date", "-id")`; không import `apps.inventory`, không chứa giá vốn).
  - Trả `None` khi món chưa có giá niêm yết hiệu lực hoặc `sale_status == Item.SaleStatus.COMING_SOON` (`02b` §2.2 bước 2).
  - Kỳ hiệu lực dùng `ItemPromotion.is_in_effect(now)` của lô 0; ngày giá niêm yết `<= sale_price` thì không tính là khuyến mãi (`CR-7-AC7`).
  - Giá gạch `compare_at` theo L4 (`PROMOTION_COMPARE_AT_DAYS` = 7 ngày liền trước `start_date` bán đúng một giá niêm yết và không có kỳ khuyến mãi chưa huỷ nào khác chạm khoảng ngày đó qua `effective_end_date()`, giữ cố định cả kỳ — `CR-7-AC4..AC6`); `discount_percent` làm tròn xuống số nguyên (`ROUND_DOWN`, L5); `ends_at` = `23:59:59` ngày `end_date` theo múi giờ Việt Nam.
- `backend/apps/catalog/items/shop_api.py`:
  - Chuyển `ShopCatalogView` và `ShopItemDetailView` sang dùng một mốc `now` duy nhất với `selling_prices` / `selling_price`.
  - Gốc `GET /api/shop/catalog/` trả đúng **3 khoá** (`groups`, `hot_deal_count`, `items`).
  - **Ghi chú bàn giao rõ cho lô `D-BE` (theo chốt của điều phối viên & bảng `02b` §3.1):** ở lô `C-BE`, mỗi phần tử `items[]` chỉ thêm **5 khoá khuyến mãi** (`compare_at_price`, `discount_percent`, `is_hot_deal`, `hot_deal_rank`, `promotion_ends_at`), tập khoá món hiện là **16 khoá**, **chưa trả `availability`**. Lô `D-BE` sẽ thêm khoá `availability` (`"available"` / `"coming_soon"`) và nâng kiểm thử tập khoá món lên **17 khoá** (ở `test_shop_hot_deal.py`, `test_shop_catalog.py`, `test_shop_category_tree.py` và `test_coming_soon.py`).
  - `hot_deal_rank` (`1…n`, `None` khi không Hot deal): xếp món hết hàng (`stock_level == "out"`) xuống cuối, rồi tỉ lệ giảm `(list_rate - rate) / list_rate` lớn trước (tính cả món không đủ điều kiện hiện giá gạch, không làm lộ `list_rate` ra JSON), rồi `name`, `code` (`02b` §3.1, §9 TL-7); đồng nhất giữa `GET /api/shop/catalog/` và `GET /api/shop/catalog/<item_code>/`.
- `backend/apps/sales/orders/discount_cap.py` (mới):
  - `cap_order_discount(*, list_total, sale_subtotal, discount) -> tuple[Decimal, bool]`: chặn tổng giảm của đơn không vượt `floor(list_total × ORDER_MAX_TOTAL_DISCOUNT_PERCENT / 100)`; khuyến mãi mặt hàng giữ nguyên, phần vượt cắt vào mã giảm giá hoặc `PricingRule` (`CR-9-AC1..AC6`).
  - `scale_line_discounts`: chia lại giảm giá `PricingRule` theo tỉ lệ `capped / uncapped` nguyên đồng, dư dồn dòng cuối có giảm mà không dòng nào vượt mức giảm gốc.
  - `format_cap_note`: dựng câu ghi chú giỏ từ số tiền sau cắt và tham số `ORDER_MAX_TOTAL_DISCOUNT_PERCENT` (`"Mã giảm còn 100.000đ vì tổng giảm của đơn tối đa 50% giá niêm yết."`).
- `backend/apps/sales/orders/shop_errors.py`:
  - Thêm hằng `PRICE_CHANGED`, `REASON_PROMOTION_ENDED`, `REASON_PRICE_UPDATED` và `PriceChangedError` (`400`, chỉ mã hàng + giá bán công khai + `new_total`, không dữ liệu khách, không giá vốn/tồn).
- `backend/apps/sales/orders/shop_api.py`:
  - `parse_lines`: đọc tuỳ chọn `items[].expected_rate` (chuỗi số nguyên đồng `>= 0`); thiếu thì bỏ qua bước so giá cho dòng đó (`CR-8-AC6`); sai kiểu/định dạng trả `400 VALIDATION` `fields.items = "Giá trong giỏ chưa hợp lệ."` (`02b` §3.2).
- `backend/apps/sales/orders/services.py`:
  - Xoá `_effective_price` trùng lặp; mọi bước (`_check_order_caps`, `_out_of_stock_lines`, `quote_cart`, `_precheck_voucher`, `_check_price_changed`, `_build_lines_data`) dùng `selling_prices` tại một mốc `now` duy nhất cho mỗi lượt tạo đơn / báo giá giỏ (`02b` §2.2, §2.3).
  - Chèn bước kiểm `PRICE_CHANGED` (`#7`) sau `VOUCHER_INVALID` (`#6`) và trước `OUT_OF_STOCK` (`#8`); món không còn bán / `COMING_SOON` bỏ qua bước `#7` để bước `#8` trả `OUT_OF_STOCK` (`stock_level = "out"`, `CR-8-AC7`).
  - Áp trần tổng 50% sau bước so chưa cắt giữa mã và `PricingRule` (`BR-DM-18`, `CR-9-AC6`); mã bị cắt về `0đ` không gắn mã và không giữ lượt `VoucherRedemption` (`02b` §3.3, §9 TL-3).
  - `SalesOrderLine` đóng băng cả `rate = SellingPrice.rate` và `list_rate = SellingPrice.list_rate` (`CR-8-AC1, AC5`).
- `backend/apps/sales/orders/serializers.py` (**chỉ** `OrderLineSerializer.list_unit_price`):
  - Thêm `list_unit_price = MoneyField(source="line.list_rate")` cho chi tiết đơn ERP (`None` cho đơn cũ, `CR-8-AC9`, `02b` §3.8).
- `backend/apps/catalog/vouchers/shop_api.py`:
  - `POST /api/shop/vouchers/check/` trả đủ 12 khoá (10 khoá cũ + `cap_applied`, `cap_note`), các số `discount_amount`, `applied.amount`, `auto_discount_amount`, `total_after` đều là số sau trần tổng 50%, khớp tuyệt đối với `create_order` (`02b` §3.4).
- `backend/apps/catalog/pricing/README.md`, `backend/apps/sales/orders/README.md`: cập nhật tài liệu module.
- Kiểm thử mới / mở rộng (TDD — đỏ trước, xanh sau, tổng **+48 test mới**, toàn bộ backend tăng từ 4244 lên **4292 test**):
  - `backend/apps/catalog/pricing/tests/test_selling_price.py` (mới, 12 test)
  - `backend/apps/catalog/items/tests/test_shop_hot_deal.py` (mới, 4 test)
  - `backend/apps/sales/orders/tests/test_discount_cap.py` (mới, 13 test: 5 test hàm thuần + 8 test tạo đơn `CR-9-AC1..AC9`)
  - `backend/apps/sales/orders/tests/test_price_changed.py` (mới, 10 test: `CR-8-AC1..AC7, AC9, AC10`, thứ tự lỗi & trần đơn)
  - `backend/apps/catalog/vouchers/tests/test_shop_check.py` (thêm 5 test lớp `PromotionVoucherCapCheckTests`: `CR-9-AC1..AC4, AC10`, `COMING_SOON`)
  - `backend/apps/reports/tests/test_promotion_pnl.py` (mới, 4 test: `CR-8-AC8`, `CR-9-AC9`, huỷ đơn khuyến mãi, phân quyền 403/401 API lãi lỗ)
- Kiểm thử cũ đã sửa (đã xin phép điều phối viên qua `orca orchestration ask`, chỉ sửa đúng dòng assert tập khoá phản hồi đổi theo contract `02b`):
  - `backend/apps/catalog/items/tests/test_shop_catalog.py`:
    - `CatalogShapeTests.test_contract_shape_groups_and_items` (gốc 2 → 3 khoá thêm `hot_deal_count`; món 11 → 16 khoá thêm 5 khoá khuyến mãi).
    - `CatalogShapeTests.test_empty_catalog` (thêm `"hot_deal_count": 0`).
  - `backend/apps/catalog/items/tests/test_shop_category_tree.py`:
    - `EXPECTED_PUBLIC_ITEM_KEYS` (11 → 16 khoá) và `ShopCategoryTreeTests.test_cr2_ac9_exact_group_and_item_keys_and_no_cost_or_batch_leak` (gốc 2 → 3 khoá thêm `hot_deal_count`).
  - `backend/apps/sales/orders/tests/test_s10_api.py`:
    - `S10DetailTests.test_s10_chi_tiet_day_du_tien_giao_hoan` (dòng `body["lines"][0]` thêm `"list_unit_price": "270000"` theo `02b` §3.8).

### 2. Endpoint, contract JSON thực tế & quy tắc nghiệp vụ

- **Migration:** Không (dùng nền lô 0: `ItemPromotion`, `Item.sale_status`, `SalesOrderLine.list_rate` và 3 tham số `settings.py`).
- **Lệch thiết kế:** Không.
- **Shop danh mục — `GET /api/shop/catalog/` (gốc 3 khoá, món 16 khoá ở lô `C-BE`):**
```json
{
  "groups": [
    {"slug": "tuoi-song", "name": "Tươi sống", "parent_slug": null, "sort_order": 1, "description": "", "item_count": 1},
    {"slug": "ca", "name": "Cá", "parent_slug": "tuoi-song", "sort_order": 2, "description": "", "item_count": 1}
  ],
  "hot_deal_count": 1,
  "items": [
    {
      "item_code": "CA-THU",
      "name": "Cá thu",
      "item_type": "SIMPLE",
      "unit": "kg",
      "price": "150000",
      "compare_at_price": "200000",
      "discount_percent": 25,
      "is_hot_deal": true,
      "hot_deal_rank": 1,
      "promotion_ends_at": "2026-12-21T16:59:59Z",
      "stock_level": "in",
      "min_qty": "0.5",
      "qty_step": "0.5",
      "group": {"slug": "ca", "name": "Cá", "parent_slug": "tuoi-song"},
      "short_note": "",
      "image": null
    }
  ]
}
```
- **Shop tạo đơn báo đổi giá — `POST /api/shop/orders/` (`400 PRICE_CHANGED`):**
```json
{
  "code": "PRICE_CHANGED",
  "detail": "Giá một số món vừa đổi.",
  "lines": [
    {"item_code": "CA-THU", "old_price": "150000", "new_price": "200000", "reason": "PROMOTION_ENDED"}
  ],
  "new_total": "400000"
}
```
- **Shop kiểm mã giảm giá — `POST /api/shop/vouchers/check/` (`200`, 12 khoá):**
```json
{
  "code": "GIAM50",
  "valid": true,
  "reason_code": null,
  "subtotal": "300000",
  "auto_discount_amount": "0",
  "discount_amount": "100000",
  "missing_amount": null,
  "applied": {"source": "voucher", "amount": "100000"},
  "total_after": "200000",
  "terms": {
    "kind": "PERCENT",
    "value": "50",
    "max_discount": "500000",
    "min_order_amount": "0",
    "starts_at": "2026-12-20T17:00:00Z",
    "ends_at": "2026-12-27T17:00:00Z",
    "customer_terms": "Áp dụng cho đơn từ 300.000đ."
  },
  "cap_applied": true,
  "cap_note": "Mã giảm còn 100.000đ vì tổng giảm của đơn tối đa 50% giá niêm yết."
}
```
- **ERP chi tiết đơn — `GET /api/sales/orders/{id}/` (`lines[]`):** thêm `"list_unit_price": "200000"` (`null` cho đơn cũ).
- **Business rule & bất biến đã cài / kiểm:** `BR-DM-02`, `BR-DM-08`, `BR-DM-18`, `BR-DM-19`, `BR-DM-20`, `BR-DM-21`, `BR-DM-34`, `BR-DM-37`, `BR-DM-38`, `BR-DM-39`, `BR-DM-40`, `BR-DM-41`, `BR-DM-42`, `BR-BH-08`, `BR-BH-23`, `BR-BH-24`, `BR-BH-31`, `BR-BC-01..04`, `SHOP-2-01`, `L1`, `L2`, `L4`, `L5`, `L6`, `L8`; bất biến 1 (không rò giá vốn, lô, `below_cost_warning`, người tạo kỳ, ghi chú kết thúc sớm, không lộ `list_rate` khi không có giá gạch), bất biến 2 (phân quyền 3 tầng), bất biến 3 (đơn đã tạo đóng băng giá, báo cáo kỳ đã qua không đổi số), bất biến 7 (tham số từ `settings`), bất biến 9 (`PRICE_CHANGED` và log không chứa tên, SĐT, địa chỉ khách; toàn bộ test dùng dữ liệu giả).

### 3. API ngoài & hàm trong repo đã đối chiếu (`file:line`)

- Repo:
  - `apps.catalog.models.Item`, `ItemGroup`, `BundleLine`: `backend/apps/catalog/models/items.py:12`, `50`, `110`
  - `apps.catalog.models.PriceList`, `ItemPrice`, `PricingRule`: `backend/apps/catalog/models/pricing.py:13`, `28`, `77`
  - `apps.catalog.models.ItemPromotion` (`is_in_effect`, `effective_end_date`): `backend/apps/catalog/models/promotions.py:27`, `98`, `108`
  - `apps.catalog.pricing.services.ONE_DAY`, `EFFECTIVE_ORDER`: `backend/apps/catalog/pricing/services.py:21`, `26`
  - `apps.catalog.items.services.sale_unit`, `qty_rule`, `stock_level`, `validate_line_qty`, `simple_sellable_qty`: `backend/apps/catalog/items/services.py:60`, `65`, `86`, `100`, `35`
  - `apps.catalog.items.public_text.public_text_error`, `public_claim_error`: `backend/apps/catalog/items/public_text.py:28`, `74`
  - `apps.catalog.images.serializers.serialize_item_image_public`: `backend/apps/catalog/images/serializers.py:51`
  - `apps.catalog.vouchers.services.normalize_code`, `committed_count`, `evaluate_voucher`, `allocate_whole_vnd`: `backend/apps/catalog/vouchers/services.py:56`, `63`, `112`, `135`
  - `apps.common.formatting.iso_utc`: `backend/apps/common/formatting.py:43`
  - `apps.common.exceptions.BusinessError`: `backend/apps/common/exceptions.py:8`
  - `apps.common.api.NoStoreMixin`: `backend/apps/common/api.py:106`
  - `apps.common.throttling.body_dict`, `ShopVoucherCheckThrottle`, `ShopOrderCreateThrottle`: `backend/apps/common/throttling.py:22`, `84`, `92`
  - `apps.sales.utils.ZERO`, `money`, `money_vnd`, `money_str`, `kg_str`, `now`: `backend/apps/sales/utils.py:9`, `13`, `17`, `22`, `44`, `54`
  - `apps.sales.orders.voucher_redemptions.hold`, `release`: `backend/apps/sales/orders/voucher_redemptions.py:20`, `35`
  - `apps.sales.orders.consent.resolve_privacy_consent`, `ensure_shop_open`: `backend/apps/sales/orders/consent.py:39`, `68`
  - `apps.reports.services.batch_pnl`, `period_pnl`: `backend/apps/reports/services.py:57`, `184`
  - `apps.accounts.roles.OWNER..CUSTOMER_SERVICE`: `backend/apps/accounts/roles.py:9-13`
  - `apps.common.tests.fixtures.make_user`: `backend/apps/common/tests/fixtures.py:17`
  - `apps.inventory.batches.services.create_batch`, `publish_batch`: `backend/apps/inventory/batches/services.py:54`, `176`
- Django (`Django==5.2.18` trong `backend/.venv/lib/python3.11/site-packages/`):
  - `LazySettings` (`django.conf.settings`): `django/conf/__init__.py:45`
  - `transaction.atomic`: `django/db/transaction.py:316`
  - `QuerySet.get`, `create`, `first`, `update`, `filter`, `select_for_update`, `select_related`, `order_by`, `distinct`: `django/db/models/query.py:611`, `649`, `1099`, `1227`, `1489`, `1583`, `1599`, `1721`, `1730`
  - `timezone.get_current_timezone`, `localdate`, `now`: `django/utils/timezone.py:64`, `187`, `200`
  - `get_user_model`: `django/contrib/auth/__init__.py:278`
  - `SimpleTestCase`, `TestCase`: `django/test/testcases.py:204`, `1366`
  - `override_settings`, `CaptureQueriesContext`: `django/test/utils.py:468`, `703`
- Django REST Framework (`djangorestframework==3.18.3` trong `backend/.venv/lib/python3.11/site-packages/`):
  - `APIView`: `rest_framework/views.py:105`
  - `AllowAny`: `rest_framework/permissions.py:133`
  - `Response`: `rest_framework/response.py:14`
  - `Field`: `rest_framework/fields.py:283`
  - `Serializer`, `Serializer.to_representation`: `rest_framework/serializers.py:352`, `530`
  - `APIClient`: `rest_framework/test.py:267`

### 4. Kết quả cổng kiểm chứng (20 dòng cuối từng lệnh)

- `cd backend && DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py collectstatic --noinput`:
```text
0 static files copied to '/Users/dangthiduyen/orca/workspaces/loc/claude-cr-c-be/backend/staticfiles', 154 unmodified, 403 post-processed.
```

- `cd backend && DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py test --parallel 1`:
```text
..................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................Finished: executed 0, downgraded 0, overdue escalated 0.
.............................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................QA-INFO thiếu no-store (200): ['/api/sales/payments/']
...QA-INFO DELETE khach co don -> 409
....QA-LO2 escalate lần 2 -> 201 AiAction cùng bước: 2
.......QA-LO2 batch.retrieve theo Group: {'chu': 200, 'ql': 200, 'kho': 200, 'giao': 404, 'cskh': 404, 'direct': 404} rò-giá-vốn: {'chu': ['purchase_rate', 'landed_unit_cost', '110000'], 'ql': [], 'kho': []}
...............................................................................................................................................................................................................................................................................CẢNH BÁO: 1 đơn BOOKED quá hạn > 5 phút chưa bị huỷ — job huỷ TTL có thể đã chết (BR-BH-04). Hàng đang bị khoá vô hình.
CẢNH BÁO: 1 đơn BOOKED quá hạn > 5 phút chưa bị huỷ — job huỷ TTL có thể đã chết (BR-BH-04). Hàng đang bị khoá vô hình.
Job huỷ TTL khoẻ (không có đơn BOOKED quá hạn treo).
...................................................................................................................................................................................................................................................Error auto-confirming txn TXN-L7-EXACT -> order SO261221-91C3D0: ValueError
......DW-26: không có người dùng nhóm owner đang hoạt động, bỏ qua chuyển Chủ txn QA-ORPH2
....DW-26: không có người dùng nhóm owner đang hoạt động, bỏ qua chuyển Chủ txn QA-ORPH
DW-26: không có người dùng nhóm owner đang hoạt động, bỏ qua chuyển Chủ txn QA-ORPH
.............................................................................................................  accounts: đã đổi tên 5 Group (giữ id)
  accounts: đã đổi tên 5 Group (giữ id)
...........s......................ss...........................................................................ssss.ss............ssssssssss.......
----------------------------------------------------------------------
Ran 4292 tests in 232.060s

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
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemGroupModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
sync_ai_workspace: OK - 0 file, 21 liên kết khớp .claude/.
48/48 ca đúng, định dạng Claude và Antigravity đúng
```

### 5. Việc còn lại & câu hỏi 🔴

- **Câu hỏi 🔴:** Không có.
- **Việc còn lại cho lô sau (`D-BE`) và điều phối viên:**
  - Lô `D-BE`: thêm khoá `availability` (`"available"` / `"coming_soon"`) và đơn vị hiển thị `display_unit` trên `shop_api.py`, `ItemSerializer`, `OrderLineSerializer.unit`, đồng thời nâng kiểm thử tập khoá món `GET /api/shop/catalog/` từ **16 → 17 khoá** (hàm `selling_price` của lô `C-BE` đã trả sẵn `None` cho món `COMING_SOON` nên `create_order` và `vouchers/check` đã chặn sẵn ở máy chủ).
  - Gộp `C-BE` lên `main` sau `B-BE` (theo `02c` dòng 57) để e2e lô `C-SHOP` tạo kỳ khuyến mãi qua API ERP `/api/catalog/item-promotions/`.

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

## Lô C-SHOP — `fe-dev` (CR-7, CR-8, CR-9)

> Vai: `fe-dev` (Gemini 4 Carbon) · Ngày: 2026-12-21 · Story: **CR-7, CR-8, CR-9** (`02-stories.md`, `02b-tech-design.md`, `02c-giao-viec.md`, `05-phap-ly.md`).

### 1. Những gì đã thực hiện

- **Hợp đồng kiểu dữ liệu, API client & mock (`frontend/lib/{types.ts, api.ts, mock.ts}`)**:
  - `CatalogResponse` thêm `hot_deal_count: number`; `CatalogItem` thêm đủ 5 khoá khuyến mãi công khai của lô C (`compare_at_price`, `discount_percent`, `is_hot_deal`, `hot_deal_rank`, `promotion_ends_at`). Không có bất kỳ khoá giá vốn, mã lô, tồn kg hay `below_cost_warning` nào.
  - `CreateOrderItemInput` thêm `expected_rate?: Money`; khai báo `PriceChangedReason`, `PriceChangedLine`, `PriceChangedErrorData` cho lỗi `400 PRICE_CHANGED`; `VoucherCheckResult` thêm `cap_applied: boolean`, `cap_note: string | null`.
  - `lib/mock.ts`: thêm 2 món khuyến mãi mẫu theo `02b` §6.1 (`CA-THU-KHUC` giá 150.000, giá gạch 200.000, `−25%`, `hot_deal_rank = 1`; `TOM-SU-TUOI` giá 220.000, `compare_at_price = null`, `discount_percent = null`, `hot_deal_rank = 2`), trả `hot_deal_count`, thêm mã mẫu `GIAM50` kèm công thức cắt trần tổng giảm 50% giá niêm yết ở `mockCheckVoucher` / `mockCreateOrder` (mã bị cắt về `0đ` không gắn vào đơn theo `TL-3`), và kiểm `items[].expected_rate` ở `mockCreateOrder` theo đúng thứ tự `02b` §3.2 (sau `VOUCHER_INVALID`, trước `OUT_OF_STOCK`).
- **Logic thuần TDD (`frontend/features/catalog/{catalogView.ts, cardItem.ts, useSearchSuggest.ts}`, `frontend/features/cart/{reconcile.ts, voucherView.ts}`, `frontend/features/checkout/priceChanged.ts`)**:
  - `catalogView.ts`: bổ sung `isHotDealQuery`, `HOT_DEAL_*`, lọc `?deal=hot` chỉ lấy món `is_hot_deal` và xếp theo `hot_deal_rank` tăng dần (món `stock_level === "out"` luôn cuối danh sách, giá trị `deal` lạ bị bỏ qua), `formatPromotionDeadline` / `promotionEndsLabel` (`"Đến 23:59 dd/mm"` theo giờ Việt Nam qua `lib/format.ts`), `promotionDetailNote` (chỉ trả câu giải thích giá cũ khi có `compare_at_price`), `hotDealRepresentativeImage`, `emptyCatalogSuggestions`.
  - `reconcile.ts`: tách bạch `compareAtUnitPrice` (giá gạch niêm yết của món khuyến mãi khi `status === "ok"`) với `previousUnitPrice` (khi `status === "price-changed"`).
  - `voucherView.ts`: bổ sung `capNoteOf(quote)` trả nguyên văn `cap_note` khi `cap_applied === true` (kể cả khi `discount_amount === "0"`).
  - `priceChanged.ts` (mới): `buildOrderItemsWithExpectedRate`, `parsePriceChangedError` (dựng đúng câu `"Giá món {tên} đã đổi vì Hot deal kết thúc lúc 23:59."` cho `PROMOTION_ENDED` và câu giá mới cho `PRICE_UPDATED`), `applyPriceChangedToCart`.
- **Giao diện Shop, giỏ hàng & đặt hàng (360 px + 1280 px)**:
  - `PriceTag`, `ProductCard`, `SearchSuggest`, `ItemDetailScreen`: hỗ trợ chế độ `previousKind="compare"` (giá bán đậm đứng trước, `<del>` giá cũ + huy hiệu `−X%`, hoặc huy hiệu `"Hot deal"` không gạch/không `%` khi `compare_at_price === null`, kèm dòng `"Đến 23:59 dd/mm"`); trang chi tiết món hiện câu `"Giá Hot deal áp dụng tới 23:59 dd/mm. Giá cũ ... là giá bán ngay trước đợt giảm."` chỉ khi có `compare_at_price`.
  - `ShopFrame`, `HomeScreen`, `CatalogScreen`: hiện mục ảo `"Hot deal"` (`/shop/?deal=hot`) đứng đầu menu máy tính, dải ô danh mục trang chủ, dải chip `/shop/` và `SideFilter` khi `hot_deal_count > 0` (ẩn hoàn toàn khi `hot_deal_count === 0`); trang chủ có thêm dải món `"Hot deal"` kèm câu đầu mục chuẩn `CR-7-AC1`; trang `/shop/?deal=hot` trống gợi ý các mục cấp 1 hiện có và nút `"Liên hệ chúng tôi"` (`CR-7-AC10`). Không đụng `DEFAULT_BANNER_TITLE` (lô E3).
  - `CartLine`, `CartSummary`, `CartScreen`: hiện giá gạch `compare_at_price` cho dòng `status === "ok"`, giữ nguyên dòng `price-changed`; hiện `cap_note` (`data-testid="voucher-cap-note"`) trong khối mã giảm giá khi `cap_applied === true` (`CR-9-AC2, AC3`).
  - `CheckoutScreen`: hiện giá gạch của món khuyến mãi ở cả 360 px và 1280 px (`CR-8-AC1`), gửi `items[].expected_rate` khi tạo đơn, bắt lỗi `400 PRICE_CHANGED` mở `Dialog` (`role="dialog"`, `aria-modal="true"`) liệt kê từng món đổi giá, tổng mới, nút `"Đặt tiếp với giá mới"` (cập nhật giá giỏ, sinh `client_request_id` mới bằng `renewRequestId` và gửi lại với `expected_rate` mới) và `"Quay lại giỏ"`, giữ nguyên toàn bộ dữ liệu form khách đã nhập (`CR-8-AC2..AC4, AC11`).
- **Kiểm thử hàm thuần (TDD) & E2E**:
  - Viết test đỏ trước trong `test-catalog-view.mjs` (+12 ca), `test-cart-reconcile.mjs` (+15 ca), `test-voucher.mjs` (+4 ca); xác nhận RED (`10 sai`, `7 sai`, `4 sai`) rồi mới hiện thực lên GREEN (`57/57`, `49/49`, `47/47`).
  - Cập nhật `frontend/e2e/{shop_seed.py, shop_full_flow.py, shop_general_rules.py}` và kiểm tra khói thực tế trên trình duyệt Chromium (Playwright) ở 360 px + 1280 px trên cổng ngẫu nhiên `127.0.0.1:0` (không đụng cổng `8000/3000/3100`).

### 2. Lệch thiết kế & giả định (đã được điều phối viên duyệt — `msg_a60ede00928d`)

1. **Mở thêm 2 file trình bày giỏ hàng (`CartLine.tsx`, `CartSummary.tsx`)**:
   - `CartLine.tsx` trước đó chỉ truyền `previousAmount` khi `status === "price-changed"`, còn `CartSummary.tsx` khai `lines[].unitText?: string`.
   - Điều phối viên đã duyệt mở phạm vi `frontend/components/cart/CartLine.tsx` và `frontend/components/cart/CartSummary.tsx` **chỉ** để hiển thị giá gạch `compare_at_price` theo `CR-8-AC1` và `02b` §6.1; dòng `status === "price-changed"` giữ nguyên hành vi cũ, có test thuần cho cả hai trường hợp trong `frontend/scripts/test-cart-reconcile.mjs`.
2. **Lệch so với `02c-giao-viec.md` dòng 85–86 ở `frontend/e2e/shop_seed.py` (chọn Phương án B theo duyệt của điều phối viên)**:
   - Kết quả grep toàn bộ `frontend/e2e/` và `scripts/guide_video/sessions/`:
     - `CA-THU` bị gán cứng giá `165.000đ` ở 4 suite khác (`frontend/e2e/shop_content_pages.py:111,131`, `frontend/e2e/shop_formats_timezones.py:66`, `frontend/e2e/shop_footer_consent.py:37`, `frontend/e2e/shop_install_app.py:632,1182`).
     - `GHE-XANH` (`310.000`) và `TOM-SU-1` (`420.000`): **0** suite nào trong `frontend/e2e/` hay `scripts/guide_video/sessions/` gán cứng giá (`scripts/guide_video/sessions/s2_checkout.py:34` chỉ bấm thêm giỏ không kiểm giá; `frontend/e2e/shop_erp_flow.py:146-175` chỉ sửa `short_note`; `frontend/e2e/shop_design_screens.py` đọc giá động từ `CATALOG` và `order["total_amount"]`).
   - Theo quyết định của điều phối viên: `shop_seed.py` **không** đặt kỳ khuyến mãi chung lên `CA-THU` (giữ `CA-THU` ở `165.000đ`), mà đặt 2 kỳ Hot deal lên `GHE-XANH` (`310.000 → 248.000`, đủ ≥ 7 ngày giá cũ nên có giá gạch `−20%`) và `TOM-SU-1` (đổi giá niêm yết 4 ngày trước `400.000 → 420.000`, khuyến mãi `357.000` không có giá gạch theo `CR-7-AC4`, hết hàng nên xếp cuối theo `CR-7-AC11`). Các kịch bản cần kỳ khuyến mãi trên `CA-THU` (`CR-8` kết thúc sớm → `PRICE_CHANGED`, `CR-9-AC3` khuyến mãi > 50%) tạo kỳ riêng trong `promotion_checkout_and_discount_cap` của `shop_full_flow.py` và dọn sạch trong `finally`.
3. **Phân tách với lô D-SHOP**: Giữ `CatalogItem.price: Money` và `SaleUnit = "kg" | "combo"` ở lô C-SHOP vì các file chịu `price: null` và đơn vị `"hũ"` (`AddToCart.tsx`, `lib/quantity.ts`, `reorder.ts`, `ArticleItems.tsx`) nằm trong mục "Không được đụng" của C-SHOP và thuộc phạm vi lô D-SHOP (`02c` dòng 58, 62).

### 3. API ngoài và module dùng tới (`file:line`)

- **Next.js 15.5.29**:
  - `Link`: `frontend/node_modules/next/link.d.ts:3` (`frontend/node_modules/next/dist/client/link.d.ts:100`)
  - `dynamic`: `frontend/node_modules/next/dynamic.d.ts:3`
  - `useSearchParams`: `frontend/node_modules/next/dist/client/components/navigation.d.ts:24`
  - `usePathname`: `frontend/node_modules/next/dist/client/components/navigation.d.ts:42`
  - `useRouter`: `frontend/node_modules/next/dist/client/components/navigation.d.ts:62`
- **React 18**:
  - `useState`: `frontend/node_modules/@types/react/index.d.ts:1883`
  - `useRef`: `frontend/node_modules/@types/react/index.d.ts:1993`
  - `useEffect`: `frontend/node_modules/@types/react/index.d.ts:2045`
  - `useCallback`: `frontend/node_modules/@types/react/index.d.ts:2069`
  - `useMemo`: `frontend/node_modules/@types/react/index.d.ts:2077`
- **Module nội bộ Shop & Backend (chỉ đọc đối chiếu contract)**:
  - `getCatalog`, `getCatalogItem`, `createOrder`, `checkVoucher`: `frontend/lib/api.ts:93`, `frontend/lib/api.ts:135`, `frontend/lib/api.ts:159`, `frontend/lib/api.ts:214`
  - `formatPriceVnd`, `formatDate`, `formatTime`, `todayInVietnam`: `frontend/lib/format.ts:29`, `frontend/lib/format.ts:72`, `frontend/lib/format.ts:78`, `frontend/lib/format.ts:91`
  - `parseQtyRule`, `isValidQty`, `snapUp`, `qtyToApiString`, `formatQty`: `frontend/lib/quantity.ts:22`, `frontend/lib/quantity.ts:38`, `frontend/lib/quantity.ts:59`, `frontend/lib/quantity.ts:66`, `frontend/lib/quantity.ts:72`
  - `foldVietnamese`: `frontend/lib/text.ts:11`
  - `cartFingerprint`, `getRequestId`, `renewRequestId`, `clearRequestId`: `frontend/features/checkout/requestId.ts:23`, `frontend/features/checkout/requestId.ts:50`, `frontend/features/checkout/requestId.ts:59`, `frontend/features/checkout/requestId.ts:66`
  - `readVoucherCode`, `writeVoucherCode`, `clearVoucherCode`: `frontend/features/cart/voucherStorage.ts:7`, `frontend/features/cart/voucherStorage.ts:16`, `frontend/features/cart/voucherStorage.ts:24`
  - `Dialog`, `Button`, `Banner`, `Breadcrumb`, `Chip`, `EmptyState`, `ErrorState`, `Icon`, `cx`: `frontend/components/ui/Dialog.tsx:48`, `frontend/components/ui/Button.tsx:44`, `frontend/components/ui/Banner.tsx:26`, `frontend/components/ui/Breadcrumb.tsx:11`, `frontend/components/ui/Chip.tsx:17`, `frontend/components/ui/EmptyState.tsx:27`, `frontend/components/ui/ErrorState.tsx:23`, `frontend/components/ui/Icon.tsx:130`, `frontend/components/ui/cx.ts:2`
  - `ItemPromotion` (đối chiếu model trong `shop_seed.py`): `backend/apps/catalog/models/promotions.py:27`, `backend/apps/catalog/models/pricing.py:28`

### 4. Kết quả cổng kiểm chứng (20 dòng cuối từng lệnh)

#### Lệnh 1: `cd frontend && npm ci && npx tsc --noEmit && node scripts/test-catalog-view.mjs && node scripts/test-cart-reconcile.mjs && node scripts/test-voucher.mjs && node scripts/test-quantity.mjs && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build && node scripts/check-no-mock.mjs`
```text
Route (app)                                 Size  First Load JS
┌ ○ /                                    7.79 kB         144 kB
├ ○ /_not-found                            574 B         104 kB
├ ○ /about                               4.43 kB         140 kB
├ ○ /blog                                6.07 kB         150 kB
├ ○ /install-app                         5.58 kB         138 kB
├ ○ /pages                               5.39 kB         141 kB
├ ○ /shop                                7.79 kB         148 kB
├ ○ /shop/cart                             11 kB         151 kB
├ ○ /shop/checkout                       21.6 kB         160 kB
├ ○ /shop/item                           6.46 kB         142 kB
└ ○ /shop/orders                           13 kB         152 kB
+ First Load JS shared by all             103 kB
  ├ chunks/255-0e5ac6cd71b0e266.js       46.7 kB
  ├ chunks/4bd1b696-c023c6e3521b1417.js  54.2 kB
  └ other shared chunks (total)          2.05 kB


○  (Static)  prerendered as static content

check-no-mock: 4 file mock, 26 chuỗi seed, 76 file build (out/)
check-no-mock: XANH — không thấy seed mock nào trong bản build.
```
*(Đầu ra 4 bộ test hàm thuần ngay trước bước build trong cùng lệnh: `test-catalog-view: 57/57 đạt, 0 sai` · `test-cart-reconcile: 49/49 đạt, 0 sai` · `47/47 ca đạt` · `test-quantity: 65/65 đạt, 0 sai (lib/quantity.ts)`.)*

#### Lệnh 2: `python3 scripts/check_naming.py && python3 scripts/sync_ai_workspace.py --check && python3 scripts/test_ai_guard.py`
```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemGroupModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
sync_ai_workspace: OK - 0 file, 21 liên kết khớp .claude/.
48/48 ca đúng, định dạng Claude và Antigravity đúng
```

### 5. Việc còn lại & câu hỏi

- **Việc còn lại**: Sau khi gộp lô `B-BE` + `C-BE` + `C-SHOP`, điều phối viên / `qa-tester` chạy `python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow` trên cổng cố định `8000/3000/3100` để thu bộ ảnh chụp 360 px và 1280 px trên BE thật (`01b-hot-deal`, `01c-hot-deal-detail`, `40-cr8-price-changed`, `41-cr9-voucher-capped`).
- **Câu hỏi 🔴**: Không có.

## Lô D-BE — Đơn vị hiển thị combo ("hũ") và trạng thái "Sắp có" chặn đặt ở máy chủ (CR-10, CR-11)

> Vai: `be-dev` (Gemini 4 Carbon) · Ngày: 2026-12-21 · Story/AC phụ trách: **CR-10** (AC1…AC6, AC8), **CR-11** (AC1, AC3, AC4, AC6…AC11), **CR-8-AC7** (phần "Sắp có") (`02c-giao-viec.md:61, 178, 183-188`).

### 1. Tệp đã thêm / sửa

- `backend/apps/catalog/items/services.py`:
  - `sale_unit(item)`: `SIMPLE` trả `"kg"`; `BUNDLE` trả `(item.display_unit or "").strip() or "combo"` (`BR-DM-43`, `CR-10-AC1, AC6`).
  - `stock_level(item)`: trả `"out"` ngay cho món `sale_status == Item.SaleStatus.COMING_SOON` trước khi tính tồn (`02b` §7.1, `CR-8-AC7`, `CR-11-AC1`).
- `backend/apps/catalog/items/serializers.py` (**chỉ** `ItemSerializer`, không đụng `ItemGroupSerializer` hay `BundleLineSerializer`):
  - Thêm 4 khoá vào `ItemSerializer.Meta.fields` (`02b` §3.7): `sale_status`, `display_unit`, `self_declaration_no`, `self_declaration_date`.
  - `validate_display_unit` & `validate`: chuẩn hoá Unicode `NFC` + cắt khoảng trắng; rỗng → lưu `""` (Shop hiển thị `"combo"`); có giá trị mà mặt hàng không phải `BUNDLE`, dài `> 10` ký tự, hoặc chứa chữ số/ký tự khác chữ cái và khoảng trắng → `400 {"display_unit": ["Đơn vị hiển thị 1 tới 10 chữ, chỉ cho combo."]}` (`CR-10-AC6`, `02b` §7.2); kiểm thêm `public_claim_error`.
  - `validate`: chặn chuyển từ `COMING_SOON` sang `ON_SALE` khi mặt hàng chưa có giá niêm yết hiệu lực hôm nay (`current_item_price(self.instance) is None`) với `400 {"sale_status": ["Đặt giá niêm yết trước khi mở bán."]}` (`CR-11-AC7`, `02b` §7.1); tạo mới mặt hàng thường (`POST`, trước khi đặt giá) vẫn trả `201`.
  - `_validate_public_text`, `validate_name` & `validate`: kiểm cụm chữ cấm L9 (`public_claim_error`) trên mọi mặt hàng và khi trạng thái cuối là `COMING_SOON` chặn thêm chữ công dụng/sức khoẻ (`public_claim_error(..., coming_soon=True)`) trên cả 6 trường chữ công khai (`name`, `short_note`, `spec`, `storage`, `origin`, `description`), kể cả khi đổi món đang `ON_SALE` có sẵn chữ đó sang `COMING_SOON` (`CR-11-AC8`, `02b` §7.1 & §8 R7).
- `backend/apps/catalog/items/api.py` (**chỉ** `ItemViewSet.perform_update`):
  - Giữ `changes["fields"]` (chỉ ghi tên trường để không bao giờ chép chữ tự do vào `AuditLog`, bất biến 9), đồng thời ghi thêm `{"from", "to"}` cho `sale_status`, `self_declaration_no`, `self_declaration_date` (định dạng ngày ISO) khi các trường đó thay đổi (`CR-11-AC6`, `02b` §7.1).
- `backend/apps/catalog/items/shop_api.py`:
  - Hoàn tất tập **17 khoá** món công khai trên `GET /api/shop/catalog/` và `GET /api/shop/catalog/<item_code>/` theo bảng giao việc `02b` §3.1 (thêm khoá `availability`: `"available"` | `"coming_soon"`).
  - Hiển thị mặt hàng `is_active=True` có giá bán hôm nay **hoặc** `sale_status == COMING_SOON` (món `SIMPLE` thành phần không có giá niêm yết vẫn ẩn và không đếm vào `item_count` — `CR-10-AC5`); món `COMING_SOON` trả `200` ở cả danh sách và chi tiết với `availability = "coming_soon"`, `price = null`, `compare_at_price = null`, `discount_percent = null`, `is_hot_deal = false`, `hot_deal_rank = null`, `promotion_ends_at = null`, `stock_level = "out"`, được đếm vào `groups[].item_count` nhưng không đếm vào `hot_deal_count` (`CR-11-AC1, AC10`), che chữ công dụng cũ qua `_safe_text(..., coming_soon=True)` (`CR-11-AC8`), và tuyệt đối không trả `self_declaration_no` / `self_declaration_date` (`CR-11-AC11`).
- `backend/apps/sales/orders/services.py` (**chỉ** `_bundle_components`), `backend/apps/sales/orders/shop_payload.py`, `backend/apps/sales/orders/serializers.py` (**chỉ** `OrderLineSerializer.unit`):
  - `_bundle_components` chụp thêm `"display_unit": catalog_stock.sale_unit(item)` vào `SalesOrderLine.bundle_snapshot` (`02b` §7.2, §9 TL-9).
  - `shop_payload.lines_payload` (tạo đơn & tra đơn Shop) và `OrderLineSerializer.unit` (chi tiết đơn ERP) đọc `line.bundle_snapshot.get("display_unit") or sale_unit(line.item)` để đơn đã đặt giữ nguyên đơn vị hiển thị lúc đặt và tương thích ngược với đơn cũ (`CR-10-AC2`, `02b` §3.8, §7.2).
- `backend/apps/catalog/items/README.md`: cập nhật tài liệu module cho `CR-10`, `CR-11`.
- Kiểm thử mới (TDD — đỏ trước, xanh sau, tổng **+16 test mới**):
  - `backend/apps/catalog/items/tests/test_display_unit.py` (6 test: `CR-10-AC1, AC2, AC3, AC4, AC5, AC6, AC8`).
  - `backend/apps/catalog/items/tests/test_coming_soon.py` (10 test trong 8 phương thức + subTest: `CR-11-AC1, AC3, AC4, AC6, AC7, AC8, AC9, AC10, AC11`, `CR-8-AC7`, `CR-5-AC22`).
- Kiểm thử cũ đã sửa (đã xin phép điều phối viên qua `orca orchestration ask` — `msg_9c0056a149fc`, chỉ sửa đúng dòng assert tập khoá):
  - `backend/apps/catalog/items/tests/test_shop_catalog.py`:
    - `CatalogShapeTests.test_contract_shape_groups_and_items` (tập khoá món 16 → 17 thêm `"availability"`).
  - `backend/apps/catalog/items/tests/test_shop_category_tree.py`:
    - `EXPECTED_PUBLIC_ITEM_KEYS` / `ShopCategoryTreeTests.test_cr2_ac9_exact_group_and_item_keys_and_no_cost_or_batch_leak` (16 → 17 khoá thêm `"availability"`).
  - `backend/apps/catalog/items/tests/test_shop_hot_deal.py`:
    - `EXPECTED_ITEM_KEYS_C_BE` / `ShopHotDealApiTests.test_cr7_ac14_and_cr6_ac6_exact_keys_and_zero_cost_or_internal_promotion_leak` (16 → 17 khoá thêm `"availability"`).
  - `backend/apps/sales/orders/tests/test_s10_api.py`:
    - `S10DetailTests.test_s10_chi_tiet_day_du_tien_giao_hoan` (`body["lines"][0]` thêm `"unit": "kg"` theo `02b` §3.8 & §7.2).

### 2. Endpoint, contract JSON thực tế & quy tắc nghiệp vụ

- **Migration:** Không (dùng nền lô 0: `catalog 0014_item_sale_status_display_unit`).
- **Lệch thiết kế:** Không.
- **Shop danh mục & chi tiết món — `GET /api/shop/catalog/`, `GET /api/shop/catalog/<item_code>/` (đủ 17 khoá món):**
```json
{
  "item_code": "HU-CA-HOI",
  "name": "Hũ cá hồi ngâm tương 500 g",
  "item_type": "BUNDLE",
  "unit": "hũ",
  "price": null,
  "compare_at_price": null,
  "discount_percent": null,
  "is_hot_deal": false,
  "hot_deal_rank": null,
  "promotion_ends_at": null,
  "availability": "coming_soon",
  "stock_level": "out",
  "min_qty": "1",
  "qty_step": "1",
  "group": {"slug": "ngam-tuong", "name": "Ngâm tương", "parent_slug": null},
  "short_note": "",
  "image": null
}
```
- **ERP mặt hàng — `GET / POST / PATCH /api/catalog/items/`:** thêm `"sale_status": "ON_SALE" | "COMING_SOON"`, `"display_unit": "" | "hũ" | …`, `"self_declaration_no": ""`, `"self_declaration_date": null | "YYYY-MM-DD"`.
- **ERP chi tiết đơn — `GET /api/sales/orders/{id}/` (`lines[]`):** thêm `"unit": "hũ" | "combo" | "kg"` (đọc từ `bundle_snapshot["display_unit"]` hoặc `sale_unit(line.item)`).
- **Business rule & bất biến đã cài / kiểm:** `BR-DM-06`, `BR-DM-07`, `BR-DM-25`, `BR-DM-34`, `BR-DM-37`, `BR-DM-43`, `BR-BH-07`, `BR-BH-08`, `BR-BH-22`, `BR-BH-23`, `BR-BH-24`, `BR-PQ`, `BR-PQ-04`, `L8`, `L9`, `N5`, `N6`; bất biến 1 (không rò giá vốn, mã lô, tồn kg, không lộ số/ngày bản tự công bố ra Shop), bất biến 2 (phân quyền 3 tầng — chỉ `owner` sửa `display_unit` / `sale_status` / `self_declaration_*`), bất biến 3 (đóng băng đơn vị trên dòng đơn đã đặt), bất biến 9 (`AuditLog` `update_item` không chép chữ tự do; chỉ dùng dữ liệu giả).

### 3. API ngoài & hàm trong repo đã đối chiếu (`file:line`)

- Repo:
  - `apps.catalog.models.Item`, `ItemGroup`, `BundleLine`: `backend/apps/catalog/models/items.py:12`, `50`, `110`
  - `apps.catalog.models.PriceList`, `ItemPrice`: `backend/apps/catalog/models/pricing.py:13`, `28`
  - `apps.catalog.models.ItemPromotion`: `backend/apps/catalog/models/promotions.py:27`
  - `apps.catalog.models.Voucher`: `backend/apps/catalog/models/vouchers.py:13`
  - `apps.catalog.pricing.services.current_item_price`: `backend/apps/catalog/pricing/services.py:36`
  - `apps.catalog.pricing.selling.selling_prices`, `selling_price`: `backend/apps/catalog/pricing/selling.py:86`, `151`
  - `apps.catalog.items.public_text.PUBLIC_TEXT_LIMITS`, `public_text_error`, `public_claim_error`: `backend/apps/catalog/items/public_text.py:12`, `28`, `74`
  - `apps.catalog.images.serializers.serialize_item_image`, `serialize_item_image_public`: `backend/apps/catalog/images/serializers.py:34`, `51`
  - `apps.common.audit.record_audit`: `backend/apps/common/audit.py:96`
  - `apps.common.formatting.iso_utc`: `backend/apps/common/formatting.py:43`
  - `apps.common.tests.fixtures.make_user`, `client_for`: `backend/apps/common/tests/fixtures.py:17`, `27`
  - `apps.accounts.roles.OWNER..CUSTOMER_SERVICE`: `backend/apps/accounts/roles.py:9-13`
  - `apps.accounts.models.AuditLog`: `backend/apps/accounts/models.py:55`
  - `apps.inventory.models.Batch`, `Warehouse`, `StockLedgerEntry`: `backend/apps/inventory/models/batches.py:24`, `backend/apps/inventory/models/warehouses.py:6`, `backend/apps/inventory/models/stock.py:8`
  - `apps.inventory.batches.services.create_batch`, `publish_batch`: `backend/apps/inventory/batches/services.py:54`, `176`
  - `apps.sales.models.SalesOrder`, `SalesOrderLine`, `SalesOrderLineBatch`, `SalesInvoiceLineBatch`: `backend/apps/sales/models/orders.py:10`, `113`, `162`, `backend/apps/sales/models/invoices.py:72`
  - `apps.sales.orders.services.create_order`: `backend/apps/sales/orders/services.py:482`
  - `apps.sales.payments.services.confirm_payment`: `backend/apps/sales/payments/services.py:134`
  - `apps.sales.utils.money_vnd`, `money_str`, `kg_str`: `backend/apps/sales/utils.py:17`, `44`, `54`
- Django (`Django==5.2.18` trong `backend/.venv/lib/python3.11/site-packages/`):
  - `LazySettings` (`django.conf.settings`): `django/conf/__init__.py:45`
  - `CacheHandler` (`django.core.cache.cache`): `django/core/cache/__init__.py:39`
  - `QuerySet.get`, `first`, `update`, `filter`, `select_related`, `order_by`, `distinct`: `django/db/models/query.py:611`, `1099`, `1227`, `1489`, `1599`, `1721`, `1730`
  - `timezone.localdate`, `timezone.now`: `django/utils/timezone.py:187`, `200`
  - `get_user_model`: `django/contrib/auth/__init__.py:278`
  - `TestCase`, `override_settings`: `django/test/testcases.py:1366`, `django/test/utils.py:468`
- Django REST Framework (`djangorestframework==3.18.3` trong `backend/.venv/lib/python3.11/site-packages/`):
  - `CharField`, `IntegerField`, `SerializerMethodField`: `rest_framework/fields.py:718`, `883`, `1913`
  - `Serializer`, `ModelSerializer`: `rest_framework/serializers.py:352`, `919`
  - `ValidationError`: `rest_framework/exceptions.py:143`
  - `ModelViewSet`: `rest_framework/viewsets.py:243`
  - `APIView`: `rest_framework/views.py:105`
  - `AllowAny`: `rest_framework/permissions.py:133`
  - `Response`: `rest_framework/response.py:14`
  - `APIClient`: `rest_framework/test.py:267`

### 4. Kết quả cổng kiểm chứng (20 dòng cuối từng lệnh)

- `cd backend && DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py collectstatic --noinput`:
```text
0 static files copied to '/Users/dangthiduyen/orca/workspaces/loc/claude-cr-d-be/backend/staticfiles', 154 unmodified, 403 post-processed.
```

- `cd backend && DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py test --parallel 1`:
```text
.............................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................QA-INFO thiếu no-store (200): ['/api/sales/payments/']
...QA-INFO DELETE khach co don -> 409
....QA-LO2 escalate lần 2 -> 201 AiAction cùng bước: 2
.......QA-LO2 batch.retrieve theo Group: {'chu': 200, 'ql': 200, 'kho': 200, 'giao': 404, 'cskh': 404, 'direct': 404} rò-giá-vốn: {'chu': ['purchase_rate', 'landed_unit_cost', '110000'], 'ql': [], 'kho': []}
...............................................................................................................................................................................................................................................................................CẢNH BÁO: 1 đơn BOOKED quá hạn > 5 phút chưa bị huỷ — job huỷ TTL có thể đã chết (BR-BH-04). Hàng đang bị khoá vô hình.
CẢNH BÁO: 1 đơn BOOKED quá hạn > 5 phút chưa bị huỷ — job huỷ TTL có thể đã chết (BR-BH-04). Hàng đang bị khoá vô hình.
Job huỷ TTL khoẻ (không có đơn BOOKED quá hạn treo).
...................................................................................................................................................................................................................................................Error auto-confirming txn TXN-L7-EXACT -> order SO261221-452628: ValueError
......DW-26: không có người dùng nhóm owner đang hoạt động, bỏ qua chuyển Chủ txn QA-ORPH2
....DW-26: không có người dùng nhóm owner đang hoạt động, bỏ qua chuyển Chủ txn QA-ORPH
DW-26: không có người dùng nhóm owner đang hoạt động, bỏ qua chuyển Chủ txn QA-ORPH
.............................................................................................................  accounts: đã đổi tên 5 Group (giữ id)
  accounts: đã đổi tên 5 Group (giữ id)
...........s......................ss...........................................................................ssss.ss............ssssssssss.......
----------------------------------------------------------------------
Ran 4338 tests in 265.275s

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
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemGroupModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
sync_ai_workspace: OK - 0 file, 21 liên kết khớp .claude/.
48/48 ca đúng, định dạng Claude và Antigravity đúng
```

### 5. Việc còn lại & câu hỏi 🔴

- **Câu hỏi 🔴:** Không có.
- **Việc còn lại cho lô sau & điều phối viên:**
  - Lô `D-SHOP` (giao diện Shop cho món `"Sắp có"` với `price = null` và hiển thị đơn vị `"hũ"` kèm e2e trên backend thật sau khi gộp `D-BE` và `D-ERP`).
  - Lô `F`: dựng cây danh mục, chuyển món và tạo các hũ ngâm tương mẫu ở trạng thái `"Sắp có"` trên staging trước QA tổng.

## Lô D-ERP — Đơn vị hiển thị combo ("hũ"), trạng thái bán "Sắp có" và hồ sơ tự công bố trên ERP (`CR-10`, `CR-11`)

> Vai: `fe-dev` (Gemini 4 Carbon) · Ngày: 2026-12-21 · Story/AC phụ trách: **CR-10** (AC1, AC2, AC6, AC8 phần ERP), **CR-11** (AC1, AC6, AC7, AC8, AC9, AC11 phần ERP) (`02c-giao-viec.md:60, 183-188`; `BR-DM-25`, `BR-DM-43`, `BR-PQ`, `L8`, `L9`).

### 1. Đã làm gì

1. **TDD (đỏ trước, xanh sau — `erp-console/features/catalog/catalog.test.ts`):**
   - Viết bộ ca kiểm thử đỏ trước (xác nhận 6 ca đỏ đúng `AssertionError` trước khi viết mã sản phẩm), mở rộng lên 8 nhóm kiểm thử mới (tổng `catalog.test.ts` **65/65** test xanh, toàn bộ `erp-console` **124/124** file — **1461/1461** test xanh), bao phủ:
     - `priceUnit`, `priceCell`, `priceInfo`: `SIMPLE` luôn trả `"kg"` (kể cả khi truyền `display_unit`); `BUNDLE` mặc định `"combo"` khi `display_unit` rỗng và trả `"hũ"` khi đặt `display_unit = "hũ"` (`"180.000 đ/hũ"`, `"180.000 đ / hũ"` — `CR-10-AC1, AC2`).
     - Kiểm form & dựng thân gửi (`emptyItemDraft`, `validateItem`, `itemInputOf`, `validateDisplayUnit`, `validateSelfDeclarationNo`, `validateSelfDeclarationDate`): rỗng lưu `""`; chặn `display_unit` `> 10` ký tự, có chữ số, chứa số điện thoại, ký tự đặc biệt hoặc đặt trên `SIMPLE` với đúng câu `"Đơn vị hiển thị 1 tới 10 chữ, chỉ cho combo."` (`CR-10-AC6`); kiểm `self_declaration_no <= 60` và `self_declaration_date` là ngày thực trên lịch `YYYY-MM-DD`.
     - Kiểm `saleStatusPatchOf` (chỉ gửi các trường thật sự đổi trong `sale_status`, `self_declaration_no`, `self_declaration_date`; không đổi gì trả `{}`) và `saleStatusModalBannerError` (không nhân đôi lỗi ô của hộp thoại, nhưng vẫn đẩy lỗi trường khác như `description` lên banner đầu hộp).
     - Mock `/api/catalog/items/` (`POST`, `PATCH`, `GET`): tạo/sửa combo với `display_unit = "hũ"`, xoá trống về `""`, giữ nguyên các combo khác (`""`); chặn mở bán (`COMING_SOON` → `ON_SALE`) khi chưa có giá niêm yết hiệu lực với `400 {"sale_status": ["Đặt giá niêm yết trước khi mở bán."]}` (`CR-11-AC7`); cho phép mở bán kèm số và ngày bản tự công bố sau khi đặt giá niêm yết và ghi vào dòng thời gian (`CR-11-AC6`); liên thông với `mockPromotionApi` của lô `B-ERP` chặn đặt khuyến mãi trên món `"Sắp có"` (`CR-5-AC22`).
     - Kiểm chữ công khai (`publicClaimError`, `CR-11-AC8`, `L9`, `02b` §8 R7): chặn 5 cụm `L9` mọi lúc và chặn thêm 7 cụm công dụng/sức khoẻ (`"an toàn"`, `"sạch"`, `"đạt chuẩn"`, `"đã kiểm nghiệm"`, `"tốt cho sức khoẻ"`, `"chữa"`, `"bổ"`) khi trạng thái cuối là `"COMING_SOON"` (kể cả khi món đang `"ON_SALE"` đã có sẵn chữ `"tốt cho sức khỏe"` rồi mới `PATCH` chuyển sang `"COMING_SOON"`).
     - Phân quyền & bất biến giá vốn (`CR-10-AC8`, `CR-11-AC9, AC11`): các vai `ql1` (`manager`), `kho1` (`warehouse_staff`), `giao1` (`delivery_staff`), `cs2` (`customer_service`), `nogroup1` đều nhận `403` khi `PATCH` `display_unit` / `sale_status` / `self_declaration_no`; phản hồi không chứa bất kỳ khoá giá vốn nào (`purchase_rate`, `landed_unit_cost`, `below_cost_warning`).
     - Kết xuất `<Chip table={ITEM_SALE_STATUS} />` và kiểm wire JSON của `createItem` / `updateItem` khi chạy `NEXT_PUBLIC_USE_MOCK=0`.
2. **Kiểu dữ liệu, tầng gọi API & thông điệp (`types.ts`, `api.ts`, `messages.ts`):**
   - Khai báo `ItemSaleStatus = "ON_SALE" | "COMING_SOON"` và bổ sung đủ 4 khoá vào `CatalogItem`, `ItemInput`, `ItemPatch` theo `02b` §3.7: `sale_status`, `display_unit`, `self_declaration_no`, `self_declaration_date`.
   - Thêm các chuỗi tiếng Việt chuẩn vào `CATALOG_MSG` (không mã `BR-*`, không thuật ngữ kỹ thuật); đồng bộ nhãn công tắc `is_active` trên form tạo mới thành `"Đang kinh doanh"` khớp `ENUMS.itemActive` để tách bạch rõ với `"Trạng thái bán"` (`"Đang bán"` / `"Sắp có"`).
3. **Mô hình thuần & mock (`catalogModel.ts`, `mock.ts`):**
   - Hiện thực `ITEM_SALE_STATUS`, `SALE_STATUS_OPTIONS`, `priceUnit`, `publicClaimError` (khớp 1–1 `_fold_claim_words` ở `backend/apps/catalog/items/public_text.py:62-83`), `validateDisplayUnit`, `isValidIsoCalendarDate` (dùng `Date.UTC` và `getUTC*`, tuân thủ `noLocalTime.test.ts`), `validateSelfDeclarationNo`, `validateSelfDeclarationDate`, `draftOfSaleStatus`, `validateSaleStatusDraft`, `saleStatusPatchOf`, `saleStatusModalBannerError`.
   - Cập nhật `mock.ts`: bổ sung 3 mặt hàng mẫu dữ liệu giả trong nhóm `Ngâm tương` (`CA-HOI-NT` thành phẩm `SIMPLE` không giá niêm yết, `HU-CA-HOI` `BUNDLE` `display_unit: "hũ"` ở trạng thái `COMING_SOON`, `HU-TOM-NT` `BUNDLE` `display_unit: "hũ"` đang bán giá `180.000 đ/hũ` kèm hồ sơ tự công bố giả `01/CAVE/2026`); mô phỏng đầy đủ kiểm tra `02b` §3.7, §7.1, §7.2, §8 R6 & R7 và ghi dòng thời gian khi đổi đơn vị hiển thị, trạng thái bán, số/ngày tự công bố.
4. **Giao diện ERP (`components/ItemForm.tsx`, `components/ItemDetailScreen.tsx`, `catalog.module.css`):**
   - `ItemForm.tsx`: thêm ô chọn `"Trạng thái bán"` (`Đang bán` / `Sắp có`), ô `"Đơn vị hiển thị"` (chỉ hiện cho combo, placeholder `"combo"`, tối đa 10 ký tự), và cặp ô `"Số bản tự công bố"` / `"Ngày bản tự công bố"` khi trạng thái bán là `"Đang bán"`.
   - `ItemDetailScreen.tsx`:
     - Header hiện thêm chip `"Sắp có"` cạnh chip `"Đang kinh doanh"` khi mặt hàng ở trạng thái `COMING_SOON`.
     - Lưới `Thông tin mặt hàng` hiện `"Trạng thái bán"` (kèm nút `"Mở bán mặt hàng"` / `"Đổi trạng thái bán"` **chỉ khi có `catalog.change_item`** — tức chỉ Chủ), `"Đơn vị hiển thị"` cho combo (sửa tại chỗ cho Chủ, hiện mặc định `"combo"` khi trống; chỉ đọc với vai khác), và `"Số bản tự công bố"` / `"Ngày bản tự công bố"` (sửa tại chỗ cho Chủ khi đang bán; chỉ đọc với vai khác).
     - Hộp thoại `SaleStatusModal` cho phép Chủ chuyển `"Sắp có"` ↔ `"Đang bán"` kèm nhập số và ngày bản tự công bố trong cùng một lượt `PATCH` (`CR-11-AC6`), hiện đúng lỗi `"Đặt giá niêm yết trước khi mở bán."` dưới ô và đổi nút thành `"Thử lại"` khi món chưa có giá niêm yết (`CR-11-AC7`).
   - Đã dựng bản tĩnh mock tạm trên cổng ngẫu nhiên ngoài `8000/3000/3100` và kiểm trực tiếp bằng Playwright Chromium ở **1280 px & 360 px × sáng & tối × Chủ (`loc`) & Quản lý (`ql1`)**: không tràn ngang (`scrollWidth <= innerWidth`), 0 lỗi console/pageerror, Quản lý chỉ xem và không có bất kỳ nút đổi trạng thái hay bút chì sửa nào. Sau khi kiểm xong đã tắt server tạm, xoá sạch `.next` / `out` và chạy lại bản build thật `NEXT_PUBLIC_USE_MOCK=0`.

### 2. Lệch thiết kế / Giả định & lưu ý gửi điều phối viên

- **Lệch thiết kế:** Không có (bám sát 100% contract `02b-tech-design.md` §3.7, §4, §5, §6.2, §7.1, §7.2, §8 R6/R7).
- **Giả định nhỏ (trong phạm vi thiết kế):**
  - Hồ sơ tự công bố (`self_declaration_no`, `self_declaration_date`) là trường không bắt buộc (`blank=True` / `null=True` theo `02b` §4 & `05-phap-ly.md` §3.4 mục 6) vì mặt hàng hải sản tươi không thuộc diện tự công bố; khi tạo mới ở trạng thái `"Sắp có"`, form ẩn 2 ô này và gửi `""` / `null`, đến khi Chủ mở bán (`"Đang bán"`) thì nhập kèm trong hộp `"Trạng thái bán"` hoặc sửa tại chỗ trên trang chi tiết.
  - Ràng buộc `"Đặt giá niêm yết trước khi mở bán."` (`CR-11-AC7`, `02b` §7.1) áp dụng khi **đổi sang** `ON_SALE` trên mặt hàng đã tồn tại (`PATCH` từ `COMING_SOON` → `ON_SALE`), không chặn `POST` tạo mặt hàng mới mặc định `ON_SALE` (vì trong ERP giá niêm yết luôn được đặt sau khi mặt hàng đã có `id`).
- **Lưu ý phát hiện trên `main` ngoài phạm vi file của lô D-ERP (để điều phối viên biết trước QA):**
  - Khi chạy thử thêm `node scripts/check-no-mock.mjs` sau `NEXT_PUBLIC_USE_MOCK=0 npm run build`, script báo `erp-console/features/orders/api.ts` (từ lô `C-ERP`, ngoài phạm vi sửa của lô `D-ERP`) kéo chuỗi mock của `orders/mock.ts` vào một chunk, và từ `"Hải sản"` (`name: "Hải sản"` ở `catalog/mock.ts` lô `A-ERP`) trùng với chữ giao diện `"Hải sản"` trên trang in tem `app/print/label`. Toàn bộ chuỗi đặc trưng của lô `D-ERP` trong `catalog/mock.ts` (`cave_erp_mock_catalog_mode`, `HU-CA-HOI`, `HU-TOM-NT`, `01/CAVE/2026`) đã kiểm bằng `grep` trên `erp-console/out/` là **0 kết quả** (tree-shake sạch 100%).

### 3. API ngoài & hàm trong repo đã đối chiếu (`file:line`)

- **Thư viện ngoài (`erp-console/node_modules/`):**
  - `react` (`erp-console/node_modules/@types/react/index.d.ts`): `createElement` (`:529`), `useState` (`:1883`), `useRef` (`:2008`), `useMemo` (`:2077`), `useId` (`:2158`).
  - `react-dom/server` (`erp-console/node_modules/@types/react-dom/server.d.ts`): `renderToStaticMarkup` (`:92`).
  - `next/navigation` (`erp-console/node_modules/next/dist/client/components/navigation.d.ts`): `useSearchParams` (`:24`), `useRouter` (`:62`).
  - `vitest` (`erp-console/node_modules/vitest/dist/index.d.ts`): `afterEach` (`:3`), `describe` (`:978`, `:1074`), `it` (`:1001`, `:1074`), `expect` (`:1074`), `vi` (`:1074`).
- **Trong repo (`erp-console/` & đối chiếu nguồn `backend/`):**
  - `backend/apps/catalog/models/items.py:57-91` (`Item.SaleStatus`, `sale_status`, `display_unit`, `self_declaration_no`, `self_declaration_date`).
  - `backend/apps/catalog/items/public_text.py:28-83` (`public_text_error`, `ALWAYS_BANNED_CLAIMS`, `COMING_SOON_BANNED_CLAIMS`, `_fold_claim_words`, `public_claim_error`).
  - `backend/apps/catalog/items/serializers.py:184-261` (`ItemSerializer`).
  - `erp-console/shared/lib/http.ts:20, 38, 208, 306` (`ApiError`, `Paginated`, `apiFetch`, `loadErrorText`).
  - `erp-console/shared/lib/format.ts:5, 13, 19, 83, 100, 106` (`money`, `vnd`, `kg`, `todayInVietnam`, `dateKeyInVietnam`, `dateOnly`).
  - `erp-console/shared/lib/enums.ts:9, 19, 345` (`EnumTable`, `ENUMS`, `enumOf`).
  - `erp-console/shared/lib/search.ts:4, 15` (`fold`, `matches`).
  - `erp-console/shared/ui/Chip.tsx:10` (`Chip`).
  - `erp-console/shared/ui/Icon.tsx:2` (`Icon`).
  - `erp-console/shared/ui/detail/DetailPage.tsx:15` (`DetailPage`), `DetailHeader.tsx:21` (`DetailHeader`), `InfoGrid.tsx:16` (`InfoGrid`), `InfoField.tsx:49` (`InfoField`), `Section.tsx:18` (`Section`), `Timeline.tsx:15` (`Timeline`).
  - `erp-console/shared/ui/form/Field.tsx:54` (`Field`), `Choice.tsx:18, 39` (`Switch`, `RadioGroup`), `FormAlert.tsx:11` (`FormAlert`), `FormPage.tsx:51` (`FormPage`), `FormSection.tsx:13, 27` (`FormSection`, `FormGrid`), `useSubmit.ts:51, 62, 73` (`fieldErrorsOf`, `primaryLabel`, `useSubmit`).
  - `erp-console/shared/ui/overlay/Modal.tsx:30` (`Modal`), `Toast.tsx:37` (`useToast`).
  - `erp-console/features/catalog/permissions.ts:4, 60` (`CATALOG_PERM`, `catalogAbility`).
  - `erp-console/features/catalog/promotions/mock.ts:305-309, 361` (`validateRangeAndPrice` đọc `item.sale_status`, `mockPromotionApi`).

### 4. Kết quả cổng kiểm chứng (20 dòng cuối từng lệnh)

- `cd erp-console && npm ci`:
```text
added 204 packages, and audited 205 packages in 4s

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
     ✓ nền: nhóm Thu mua OFF làm mọi lệnh của nhóm OFF 758ms
     ✓ đổi 1 lệnh rồi lưu bằng buildMyConfigPayload: mọi lệnh khác giữ nguyên mức, nhóm vẫn OFF 1265ms
     ✓ không đổi gì rồi lưu: không lệnh nào đổi mức (đặc biệt không OFF -> C/A) 1264ms
     ✓ ghi lại đủ cả nhóm chưa cấu hình: giá trị gửi bằng đúng giá trị mặc định nên mức không đổi 760ms
     ✓ tái hiện lỗi cũ: lưu KHÔNG kèm groups thì BE đặt lại group_levels = {} và lệnh OFF thành C 1260ms
   ✓ B1: ô ngưỡng theo cờ supports_limits, không theo việc limits đang có khoá (5)
     ✓ xoá cả hai ô rồi lưu qua mock: BE trả limits null nhưng supports_limits vẫn true nên ô còn để nhập lại 508ms
   ✓ B2: thông báo lỗi lưu nêu rõ lệnh nào (5)
     ✓ qua mock thật: lệnh ngoài quyền gửi lên -> 400 BR-AI-19, thông báo nêu id lệnh sai (mock trải errors như BE) 505ms

 Test Files  124 passed (124)
      Tests  1461 passed (1461)
   Start at  02:10:31
   Duration  8.36s (tests 59%, transform 24%, import 15%, worker 2%)

    Isolate  124 workers spawned · ~94ms startup each (spawn + environment, per file)
             at least ~1.58s faster with isolate: false — reuses workers across files instead of one per file
```

- `cd erp-console && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build`:
```text
├ ○ /returns                             2.73 kB         138 kB
├ ○ /returns/detail                      7.12 kB         149 kB
├ ○ /set-password                        2.84 kB         116 kB
├ ○ /staff                               8.96 kB         143 kB
├ ○ /staff/detail                        7.09 kB         148 kB
├ ○ /stocktake                           9.62 kB         130 kB
├ ○ /stocktake/detail                    9.81 kB         146 kB
├ ○ /stocktake/edit                        141 B         131 kB
├ ○ /stocktake/new                         142 B         131 kB
├ ○ /suppliers                           9.68 kB         135 kB
├ ○ /suppliers/detail                    5.29 kB         150 kB
├ ○ /vouchers                            7.63 kB         151 kB
├ ○ /vouchers/edit                         208 B         152 kB
└ ○ /vouchers/new                          208 B         152 kB
+ First Load JS shared by all             103 kB
  ├ chunks/1255-1886d13c927fe969.js      46.4 kB
  ├ chunks/4bd1b696-100b9d70ed4e49c1.js  54.2 kB
  └ other shared chunks (total)          2.81 kB


○  (Static)  prerendered as static content
```

- `python3 scripts/check_naming.py && python3 scripts/sync_ai_workspace.py --check && python3 scripts/test_ai_guard.py`:
```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemGroupModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
sync_ai_workspace: OK - 0 file, 21 liên kết khớp .claude/.
48/48 ca đúng, định dạng Claude và Antigravity đúng
```

### 5. Còn lại gì & câu hỏi 🔴

- **Còn lại:** Sau khi điều phối viên gộp `D-BE` và `D-ERP` (cùng `D-SHOP`), chạy kiểm thử tích hợp end-to-end với backend thật (`NEXT_PUBLIC_USE_MOCK=0`) trên cổng `8000/3000/3100` theo `02c-giao-viec.md`.
- **Câu hỏi mở 🔴:** Không có.

## Lô D-SHOP — Đơn vị hiển thị "hũ" và trạng thái "Sắp có" trên Shop (`CR-10`, `CR-11`)

> Vai: `fe-dev` (Gemini 4 Carbon) · Ngày: 2026-12-24 · Story/AC phụ trách: **CR-10** (AC1, AC2, AC3, AC5, AC7), **CR-11** (AC1, AC2, AC3, AC4, AC5, AC8, AC10, AC11) (`02-stories.md`, `02b-tech-design.md` §3.1, §6.1, §7, `02c-giao-viec.md` dòng 62, 183–187, `05-phap-ly.md` §3.4).

### 1. Những gì đã thực hiện

- **Hợp đồng kiểu dữ liệu, quy tắc số lượng & mock (`frontend/lib/{types.ts, quantity.ts, mock.ts}`)**:
  - `types.ts`: mở rộng `SaleUnit = "kg" | "combo" | (string & {})`, thêm `ItemAvailability = "available" | "coming_soon"`, đổi `CatalogItem.price` sang `Money | null` và thêm `availability: ItemAvailability` (đủ 17 khoá `items[]` theo `02b` §3.1). Không chứa bất kỳ khoá giá vốn, mã lô, tồn kg hay số bản tự công bố nào.
  - `quantity.ts`: `parseQtyRule` coi mọi đơn vị khác `"kg"` (như `"combo"`, `"hũ"`) đếm theo số nguyên từ `1`, bước `1` (`BR-DM-43`, `02b` §6.1).
  - `mock.ts`: thêm mô tả mục Ngâm tương chuẩn `05-phap-ly.md` §3.4, dựng 1 hũ `"Sắp có"` (`HU-CA-HOI`: `availability: "coming_soon"`, `price: null`, `stock_level: "out"`, `unit: "hũ"`, nhãn `"Ảnh minh hoạ"`) và 1 hũ đang bán (`HU-GHE-NGAM`: `availability: "available"`, `price: "195000"`, `unit: "hũ"`), không thêm bất kỳ câu công dụng/sức khoẻ nào (`CR-11-AC8`); `mockCheckVoucher` và `mockCreateOrder` chặn món `"Sắp có"` đúng thứ tự `02b` §3.2 & §3.4 (bỏ qua bước 7 `PRICE_CHANGED`, bước 8 trả `400 OUT_OF_STOCK` với `stock_level = "out"`, kiểm mã trả `400 VALIDATION`).
- **Mô hình thuần danh mục, giỏ hàng & đặt lại (`frontend/features/catalog/{catalogView.ts, cardItem.ts, useSearchSuggest.ts}`, `frontend/components/CartContext.tsx`, `frontend/features/cart/{reconcile.ts, useCartActions.ts}`, `frontend/features/checkout/reorder.ts`)**:
  - `catalogView.ts`: thêm `isComingSoon` (`availability === "coming_soon" || price === null`), `capitalizeSaleUnit` (`"kg" → "Kg"`, `"combo" → "Combo"`, `"hũ" → "Hũ"`), đưa món `"Sắp có"` xuống cuối trong `rankItems` và cả hai chiều sắp theo giá (`compareItemPrice`, `null` luôn đứng cuối), loại món `"Sắp có"` khỏi mục Hot deal và `promotionDetailNote`.
  - `cardItem.ts` & `useSearchSuggest.ts`: truyền `availability`, giữ `price: null` cho thẻ món `"Sắp có"`, chỉ bật huy hiệu `isCombo` khi `item_type === "BUNDLE" && unit === "combo"` (hũ bán theo `"hũ"` không bị gắn chữ `"Combo"`), gợi ý tìm kiếm hiện `"Sắp có"` thay cho giá.
  - `CartContext.tsx`, `useCartActions.ts`: `parseStoredCart` giữ nguyên đơn vị hiển thị mới như `"hũ"` (vẫn chuẩn hoá `"Kg"` / `"Combo"` cũ), `addItem` và `useCartActions.add` chặn thêm món không có giá hoặc `"Sắp có"`.
  - `reconcile.ts`: thêm trạng thái dòng giỏ `"coming-soon"` và bộ đếm `comingSoonCount` cho giỏ cũ còn món nay chuyển sang `"Sắp có"` (`CR-11-AC5`) — không coi `price: null` là `price-changed`, không cộng vào `subtotal`, tăng `outCount` để chặn sang bước đặt hàng tới khi khách bỏ món ra, đồng bộ lại `unit` từ catalog.
  - `reorder.ts`: `mergeOrderIntoCart` bỏ qua món không còn bán hoặc đã chuyển sang `"Sắp có"` (`price: null`), giữ nguyên đơn vị `"hũ"` cho món đang bán.
- **Giao diện trình bày & các màn Shop (`ProductCard`, `PriceTag`, `StockBadge`, `AddToCart`, `ItemDetailScreen`, `CatalogScreen`, `CartLine`, `CartScreen`, `CheckoutScreen`, `SoldOutSheet`, `ArticleItems`, `HomeScreen`)**:
  - `StockBadge.tsx`, `PriceTag.tsx`, `AddToCart.tsx`, `ProductCard.tsx` (+ `.module.css`): món `"Sắp có"` hiện nhãn `"Sắp có"` (và `"Ảnh minh hoạ"` từ `ImageFrame` khi `is_illustration`), ẩn hẳn `PriceTag`, không nút `"Thêm …"`, không nút `"Chọn mua"`, không nút `"Liên hệ chúng tôi"`, không bộ tăng giảm số lượng; món đang bán theo `"hũ"` hiện `"195.000đ / hũ"`, `"Thêm 1 hũ"`, trang chi tiết hiện `"Số hũ"` và `"Tối thiểu 1 hũ"`.
  - `ItemDetailScreen.tsx` (+ `.module.css`): dòng `"Đơn vị bán"` dùng `capitalizeSaleUnit(item.unit)` thay vì cứng `"Combo"`; món `"Sắp có"` ẩn giá, ẩn khối chọn số lượng và thanh mua dính đáy (`.pageNoBar`), hiện `Banner` `"Món này sắp mở bán, hiện chưa nhận đặt."`, không có ô thu SĐT/email `"Báo tôi khi có hàng"`.
  - `CartLine.tsx` (+ `.module.css`), `CartScreen.tsx`, `CheckoutScreen.tsx`, `SoldOutSheet.tsx`: giỏ cũ còn món `"Sắp có"` hiện nhãn `"Sắp có, chưa nhận đặt"` kèm `"… hũ · không tính vào tổng"` và nút `"Bỏ khỏi giỏ"`, hộp tóm tắt nhắc `"Bỏ món chưa nhận đặt để đặt hàng."` (hoặc câu gộp khi vừa có món hết vừa có món sắp có), loại dòng `"coming-soon"` khỏi `voucherItems`; mở thẳng `/shop/checkout/` khi giỏ còn món `"Sắp có"` tự đưa về `/shop/cart/`; `SoldOutSheet` nhận `unit: SaleUnit`.
  - `CatalogScreen.tsx`, `ArticleItems.tsx`: suy icon dự phòng cho dòng giỏ có đơn vị khác `"kg"` là `"BUNDLE"`.
  - `HomeScreen.tsx`: khối combo nổi bật dùng `/ {view.featuredCombo.unit}` thay vì cứng `/ combo` và bỏ qua món `"Sắp có"` (`price === null`); giữ nguyên `DEFAULT_BANNER_TITLE` cho lô E3.
  - Toàn bộ CSS chỉ dùng biến token từ `DESIGN.md` / `globals.css` (0 mã màu hex rời, 0 `transition: all`), không viết cứng tên nhóm DB ngoài `mock.ts` và kiểm thử.
- **Kiểm thử thuần TDD & E2E (`frontend/scripts/{test-quantity.mjs, test-catalog-view.mjs, test-cart-reconcile.mjs}`, `frontend/e2e/{shop_seed.py, shop_full_flow.py, shop_general_rules.py}`)**:
  - Mở rộng `test-quantity.mjs` (`65 → 83` ca), `test-catalog-view.mjs` (`57 → 67` ca, gồm render tĩnh `ProductCard`, `StockBadge`, `AddToCart`), `test-cart-reconcile.mjs` (`49 → 63` ca, gồm `reconcileCart`, `parseStoredCart`, `mergeOrderIntoCart` và render tĩnh `CartLine`, `PriceTag`).
  - `shop_seed.py`, `shop_full_flow.py`, `shop_general_rules.py`: thêm dữ liệu giả mục Ngâm tương (`CA-HOI-NGAM-TP`, `GHE-NGAM-TP` không giá niêm yết bị ẩn theo `CR-10-AC5`; `HU-CA-HOI` `"Sắp có"`; `HU-GHE-NGAM` đang bán `195.000 đ/hũ` có `self_declaration_no` nội bộ không lộ ra API Shop theo `CR-11-AC11`), kiểm tập khoá món Shop đủ **17 khoá** (có `availability`), luồng giỏ cũ còn món `"Sắp có"`, đặt & thanh toán đơn `2 hũ`, kiểm `axe-core`, quét chữ công dụng cấm `CR-11-AC8`, và sửa biểu thức báo lỗi `geo_hits` tại `shop_general_rules.py` chỉ giữ `{k: v[:3] for k, v in geo_hits.items() if v}`.

### 2. Giả định & phạm vi tệp mở rộng (đã được điều phối viên duyệt — `msg_4aec8a473108`)

- **Lệch thiết kế**: Không có (khớp 100% contract `02b-tech-design.md` §3.1, §6.1, §7).
- **Phạm vi tệp được điều phối viên duyệt mở thêm**: `frontend/components/cart/CartLine.tsx`, `frontend/components/cart/CartLine.module.css` (để hiển thị trạng thái `"Sắp có, chưa nhận đặt"` cho giỏ cũ theo `CR-11-AC5`) và `frontend/features/checkout/components/SoldOutSheet.tsx` (đổi kiểu `SoldOutLine.unit` từ `"kg" | "combo"` sang `SaleUnit`).

### 3. API ngoài và module trong repo dùng tới (`file:line`)

- **React 18 (`frontend/node_modules/@types/react/index.d.ts` & `@types/react-dom/server.d.ts`)**:
  - `createContext`: `frontend/node_modules/@types/react/index.d.ts:782`
  - `useContext`: `frontend/node_modules/@types/react/index.d.ts:1876`
  - `useState`: `frontend/node_modules/@types/react/index.d.ts:1883`
  - `useRef`: `frontend/node_modules/@types/react/index.d.ts:1993`
  - `useEffect`: `frontend/node_modules/@types/react/index.d.ts:2045`
  - `useCallback`: `frontend/node_modules/@types/react/index.d.ts:2069`
  - `useMemo`: `frontend/node_modules/@types/react/index.d.ts:2077`
  - `useId`: `frontend/node_modules/@types/react/index.d.ts:2158`
  - `renderToStaticMarkup` (trong script test thuần): `frontend/node_modules/@types/react-dom/server.d.ts:92`
- **Next.js 15.5.29 & TypeScript (`frontend/node_modules/`)**:
  - `Link`: `frontend/node_modules/next/dist/client/link.d.ts:100`
  - `useSearchParams`, `useRouter`: `frontend/node_modules/next/dist/client/components/navigation.d.ts:24`, `:62`
  - `ts.transpileModule` (trong script test thuần): `frontend/node_modules/typescript/lib/typescript.d.ts:11397`
- **Module nội bộ Shop & Backend (chỉ đọc đối chiếu contract / seed E2E)**:
  - `getCatalog`, `getCatalogItem`, `createOrder`, `checkVoucher`: `frontend/lib/api.ts:93`, `:135`, `:159`, `:214`
  - `formatPriceVnd`, `formatDateTime`, `todayInVietnam`: `frontend/lib/format.ts:29`, `:66`, `:91`
  - `foldVietnamese`: `frontend/lib/text.ts:11`
  - `groupIconOf`: `frontend/features/catalog/groupIcon.ts:7`
  - `useVoucher`: `frontend/features/cart/useVoucher.ts:40`
  - `CART_HREF`, `contactTarget`: `frontend/components/shopLinks.ts:5`, `:24`
  - `Button`, `Banner`, `Breadcrumb`, `Icon`, `BottomSheet`, `useToast`, `focusSoon`, `cx`: `frontend/components/ui/Button.tsx:44`, `frontend/components/ui/Banner.tsx:26`, `frontend/components/ui/Breadcrumb.tsx:11`, `frontend/components/ui/Icon.tsx:130`, `frontend/components/ui/Sheet.tsx:29`, `frontend/components/ui/Toast.tsx:119`, `frontend/components/ui/focusSoon.ts:5`, `frontend/components/ui/cx.ts:2`
  - `ItemGroup`, `Item` (`ItemType`, `SaleStatus`), `BundleLine`, `ItemPrice`, `Batch` (đối chiếu model trong `shop_seed.py`): `backend/apps/catalog/models/items.py:12`, `:50`, `:53`, `:57`, `:110`, `backend/apps/catalog/models/pricing.py:28`, `backend/apps/inventory/models/batches.py:11`

### 4. Kết quả cổng kiểm chứng (20 dòng cuối từng lệnh)

#### Lệnh 1: `cd frontend && npm ci && npx tsc --noEmit && node scripts/test-catalog-view.mjs && node scripts/test-cart-reconcile.mjs && node scripts/test-voucher.mjs && node scripts/test-quantity.mjs && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build && node scripts/check-no-mock.mjs`
```text
Route (app)                                 Size  First Load JS
┌ ○ /                                    7.94 kB         144 kB
├ ○ /_not-found                            572 B         104 kB
├ ○ /about                               4.56 kB         141 kB
├ ○ /blog                                6.13 kB         150 kB
├ ○ /install-app                         5.57 kB         138 kB
├ ○ /pages                               5.39 kB         141 kB
├ ○ /shop                                7.86 kB         148 kB
├ ○ /shop/cart                           11.3 kB         152 kB
├ ○ /shop/checkout                       21.6 kB         161 kB
├ ○ /shop/item                           6.62 kB         143 kB
└ ○ /shop/orders                           13 kB         152 kB
+ First Load JS shared by all             103 kB
  ├ chunks/255-0e5ac6cd71b0e266.js       46.7 kB
  ├ chunks/4bd1b696-c023c6e3521b1417.js  54.2 kB
  └ other shared chunks (total)          2.05 kB


○  (Static)  prerendered as static content

check-no-mock: 4 file mock, 28 chuỗi seed, 76 file build (out/)
check-no-mock: XANH — không thấy seed mock nào trong bản build.
```
*(Đầu ra 4 bộ test hàm thuần ngay trước bước build trong cùng lệnh: `test-catalog-view: 67/67 đạt, 0 sai` · `test-cart-reconcile: 63/63 đạt, 0 sai` · `47/47 ca đạt` · `test-quantity: 83/83 đạt, 0 sai (lib/quantity.ts)`.)*

#### Lệnh 2: `python3 scripts/check_naming.py && python3 scripts/sync_ai_workspace.py --check && python3 scripts/test_ai_guard.py`
```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemGroupModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
sync_ai_workspace: OK - 0 file, 21 liên kết khớp .claude/.
48/48 ca đúng, định dạng Claude và Antigravity đúng
```

### 5. Việc còn lại & câu hỏi

- **Việc còn lại**: Sau khi điều phối viên gộp `D-BE` + `D-SHOP`, chạy `python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow` trên cổng cố định `8000/3000/3100` để kiểm E2E tích hợp trên backend thật và thu bộ ảnh chụp 360 px + 1280 px (`02c-marinated-group`, `02d-coming-soon-detail`, `02e-jar-on-sale-detail`, `42-cr11-cart-coming-soon`, `43-cr10-order-jar-unit`).
- **Câu hỏi 🔴**: Không có.

## Lô E2 — Hiện thực chữ công khai "hải sản tươi và cấp đông", mục "Hot deal" Chính sách thanh toán và giữ bản đăng sửa tay CMS (`CR-12` phần sửa file)

> Vai: `mkt-brand` (Gemini 4 Carbon) · Ngày: 2026-12-21 · Story/AC phụ trách: **CR-12-AC2**, **CR-12-AC3** (bản nạp sẵn & dữ liệu giả), **CR-12-AC4**, **CR-12-AC5**, **CR-12-AC6** (`02c-giao-viec.md:64, 190-192`).

### 1. Đã làm gì (TDD: đỏ trước, xanh sau)

- **Bước RED trước khi sửa nội dung/mã nguồn:**
  - Cập nhật và viết mới kiểm thử ở `backend/apps/content/tests/test_load_shop_content.py` (`LoadShopContentHomeBlockTests` và `LoadShopContentCategoryRenameCopyTests` phủ `CR-12-AC2…AC5`), `frontend/scripts/test-home-content.mjs` (45 ca, phủ cả đồng bộ 1–1 `features/content/mock.ts`), `frontend/e2e/shop_content_pages.py` (kiểm ở cả `360` và `1280` cho `/`, `/about/`, `/pages/?slug=cach-mua-hang`, `/pages/?slug=thanh-toan`, `/blog/`).
  - Xác nhận chạy đỏ đúng lý do trước khi sửa code/JSON (`test_load_shop_content.py`: 5 ca FAIL đúng câu chữ cũ và lỗ hổng ghi đè bản đã đăng khi nháp khôi phục về v1; `test-home-content.mjs`: 10/45 ca FAIL đúng câu chữ cũ).
- **Áp đúng bảng chữ đã duyệt ở `06-marketing.md` (Mục 2, Mục 3, Mục 5.1) theo từng `file:dòng` sau sửa:**
  - `backend/apps/content/management/shop_content/pages.json`:
    - `:9` (`cach-mua-hang.seo_description`), `:32` (`cach-mua-hang` hỏi đáp *"Cá Về bán hàng gì?"* — tách ngăn mát / ngăn đá, bỏ *"cất ngay vào ngăn đá"*).
    - `:56, 58, 64, 68, 76, 78` (`gioi-thieu` — *"hải sản tươi và cấp đông"*, *"2. **Giữ lạnh theo lô.**"*, *"## Bảo quản theo từng loại hàng"*, tách ngăn mát / ngăn đá, giữ nguyên thẻ *"### Rã đông đúng"* ở `:79-80`).
    - `:158` (`thanh-toan` mục `## 5. Mã giảm giá` làm rõ *"ưu đãi tự động khác"* + dẫn mục 6), `:162-163` (thêm mục `## 6. Hot deal` kèm câu bắt buộc *"Mã giảm giá dùng được cùng Hot deal; tổng giảm của đơn tối đa 50% giá niêm yết."* theo `05-phap-ly.md` §1.5, `BR-DM-40`), `:164` (đánh số lại `## 7. Hoá đơn`).
    - `:284, 291` (`home-banner.excerpt` và câu phụ slide 1), `:299, 304` (`home-commitments.excerpt` và mục đầu `"- **Tươi và cấp đông** Mua theo lô tại cảng, mỗi lô có hạn dùng riêng."`).
  - `backend/apps/content/management/shop_content/categories.json`: giữ nguyên `:7` (`Rã đông`), đổi `:12` (`Món hấp` → *"Món hấp đơn giản từ cá, mực, tôm tươi và cấp đông."*).
  - `backend/apps/content/management/shop_content/posts.json`: giữ nguyên 2 bài mẹo rã đông `ra-dong-ca-dung-cach` (`:10, 12, 26`) và `ra-dong-tom` (`:36, 46`); cập nhật 3 bài món nấu `muc-ong-hap-chien-hay-xao` (`:56, 58`), `ca-thu-hap-gung-hanh` (`:75, 78`), `ca-thu-chien-sa-ot` (`:96, 99`).
  - `backend/apps/content/management/commands/load_shop_content.py:321` (`CR-12-AC4`): bổ sung điều kiện `or (entry.published_version_id is not None and entry.published_version.content_hash != last_hash)` vào biến `edited` trong `Command._process_one`, chặn trường hợp bài đã sửa tay và đăng phiên bản mới trên ERP nhưng bản nháp tình cờ được khôi phục về hash lần nạp đầu của cùng `--author` bị lệnh `load_shop_content --publish` (không `--overwrite`) ghi đè bản đang đăng.
  - Chữ giao diện, chân trang, `/about/` và metadata SEO trên Shop FE:
    - `frontend/features/home/homeBlocks.ts:148` (`fallbackStripText`).
    - `frontend/features/content/components/KitchenListView.tsx:25, 27` (`LEAD`, `LIST_DESCRIPTION`).
    - `frontend/components/ShopFooter.tsx:213` (câu giới thiệu chân trang F1).
    - `frontend/app/about/AboutScreen.tsx:272` (huy hiệu trên tiêu đề H1 `/about/`).
    - `frontend/app/layout.tsx:23, 27`, `frontend/app/page.tsx:7, 9`, `frontend/app/about/page.tsx:10`, `frontend/app/shop/layout.tsx:6, 7`, `frontend/app/install-app/page.tsx:8`, `frontend/lib/siteUrl.ts:29` (chỉ sửa chuỗi metadata/SEO và `alt` ảnh OG mặc định; mọi `title` ≤ 60 ký tự, `description` ≤ 160 ký tự).
  - Đồng bộ dữ liệu giả 1–1 tại `frontend/features/content/mock.ts:25, 40, 199, 270, 271, 281, 315, 365, 376, 791, 814-827, 1631, 1645, 1713, 1734, 1810, 1831, 1905, 1906, 1911, 1920, 1921, 1929` (giữ nguyên các dòng bài/chuyên mục rã đông `:20, 1409, 1423, 1522, 1544, 1609`).
  - Không chạy lệnh nạp CMS trên staging hay production.

### 2. Giả định, đối chiếu thiết kế và ghi chú `shop_general_rules.py` cho điều phối viên

- **Lệch thiết kế:** Không.
- **Ghi chú bàn giao `frontend/e2e/shop_general_rules.py` (lô E2 KHÔNG đụng tệp này vì lô C-SHOP đang giữ):**
  Trên nhánh hiện tại (sau khi `A-SHOP` gộp), đoạn kiểm banner trang chủ `GUI-10` trước đây ở dòng `~703–728` nay nằm ở **`frontend/e2e/shop_general_rules.py:747, 759, 760, 772`**. Trong lô E2 bộ `general_rules` vẫn chạy xanh `207/207` vì `DEFAULT_BANNER_TITLE` thuộc lô E3; khi chạy **lô E3** (sửa `frontend/features/home/components/HomeScreen.tsx:38`), điều phối viên / dev lô E3 cần đổi 4 dòng sau trong `frontend/e2e/shop_general_rules.py`:
  1. Dòng **`747`** (`GUI-10` ca CMS 404):
     - Cũ: `and "Cá Về: hải sản cấp đông theo lô" in h1_404.inner_text()`
     - Mới: `and "Cá Về: hải sản tươi và cấp đông theo lô" in h1_404.inner_text()`
  2. Dòng **`759`** (`GUI-10` ca slide có ảnh — mock `banner_with_img["description"]`):
     - Cũ: `"description": "Hải sản cấp đông theo lô · mua từ 0,5 kg · giao tận nhà",`
     - Mới: `"description": "Hải sản tươi và cấp đông theo lô · mua từ 0,5 kg · giao tận nhà",`
  3. Dòng **`760`** (`GUI-10` ca slide có ảnh — mock `banner_with_img["excerpt"]`):
     - Cũ: `"excerpt": "Hải sản cấp đông theo lô · mua từ 0,5 kg · giao tận nhà",`
     - Mới: `"excerpt": "Hải sản tươi và cấp đông theo lô · mua từ 0,5 kg · giao tận nhà",`
  4. Dòng **`772`** (`GUI-10` ca slide có ảnh — mock đoạn câu phụ slide 1):
     - Cũ: `{"type": "paragraph", "children": [{"text": "Hải sản cấp đông, giá theo kg, mua từ 0,5 kg."}]},`
     - Mới: `{"type": "paragraph", "children": [{"text": "Hải sản tươi và cấp đông, giá theo kg, mua từ 0,5 kg."}]},`

### 3. API ngoài & hàm trong repo đã đối chiếu (`file:line`)

- **Trong repo:**
  - `apps.content.models.entries.Entry`, `EntryVersion`: `backend/apps/content/models/entries.py:8`, `backend/apps/content/models/entries.py:95`
  - `apps.content.models.categories.Category`: `backend/apps/content/models/categories.py:4`
  - `apps.content.entries.services.GOLIVE_PAGE_ROLES`, `calculate_content_hash`, `save_draft`, `missing_fields`, `publish_entry`, `restore_entry_version`: `backend/apps/content/entries/services.py:18`, `31`, `70`, `304`, `403`, `722`
  - `apps.content.categories.services.create_category`: `backend/apps/content/categories/services.py:8`
  - `apps.content.body.scan.get_phone_allowlist`, `get_blocked_claims`, `scan_entry_warnings`: `backend/apps/content/body/scan.py:48`, `102`, `203`
  - `apps.catalog.items.public_text.public_text_error`, `public_claim_error`: `backend/apps/catalog/items/public_text.py:28`, `74`
  - `setPageMeta`, `setPageDescription`: `frontend/features/content/pageMeta.ts:19`, `37`
  - `Report`, `shots_dir`, `api`: `frontend/e2e/shop_e2e_lib.py:50`, `56`, `83`
- **Thư viện ngoài:**
  - Django (`backend/.venv/lib/python3.11/site-packages/django/`): `CommandError`, `BaseCommand` (`django/core/management/base.py:23, 191`), `call_command` (`django/core/management/__init__.py:83`), `TestCase` (`django/test/testcases.py:1366`), `override_settings` (`django/test/utils.py:468`)
  - Django REST Framework (`backend/.venv/lib/python3.11/site-packages/rest_framework/`): `APIClient` (`rest_framework/test.py:267`)
  - Next.js (`frontend/node_modules/next/`): `Metadata`, `Viewport` (`next/dist/types.d.ts:18`, `next/dist/lib/metadata/types/metadata-interface.d.ts:55`), `Link` (`next/dist/client/link.d.ts:100`)
  - React (`frontend/node_modules/@types/react/index.d.ts`): `useState` (`:1883`), `useEffect` (`:2045`), `useCallback` (`:2069`), `useId` (`:2158`)
  - TypeScript (`frontend/node_modules/typescript/lib/typescript.d.ts`): `transpileModule` (`:11397`)
  - Playwright Python (`/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/site-packages/playwright/`): `sync_playwright` (`sync_api/__init__.py:88`)

### 4. Kết quả cổng kiểm chứng (20 dòng cuối từng lệnh)

- `cd backend && DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py collectstatic --noinput`:
```text
0 static files copied to '/Users/dangthiduyen/orca/workspaces/loc/claude-cr-e2/backend/staticfiles', 154 unmodified, 403 post-processed.
```

- `cd backend && DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py test --parallel 1 && DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py makemigrations --check --dry-run`:
```text
......DW-26: không có người dùng nhóm owner đang hoạt động, bỏ qua chuyển Chủ txn QA-ORPH2
....DW-26: không có người dùng nhóm owner đang hoạt động, bỏ qua chuyển Chủ txn QA-ORPH
DW-26: không có người dùng nhóm owner đang hoạt động, bỏ qua chuyển Chủ txn QA-ORPH
.............................................................................................................  accounts: đã đổi tên 5 Group (giữ id)
  accounts: đã đổi tên 5 Group (giữ id)
...........s......................ss...........................................................................ssss.ss............ssssssssss.......
----------------------------------------------------------------------
Ran 4326 tests in 270.783s

OK (skipped=19)
Destroying test database for alias 'default'...
System check identified some issues:

WARNINGS:
?: (content.W001) Thiếu cấu hình người bán: SELLER_NAME, SELLER_BUSINESS_TYPE, SELLER_REG_NO, SELLER_TAX_CODE, SELLER_ADDRESS, SELLER_PHONE, SELLER_EMAIL
	HINT: Đặt các biến SELLER_* trong môi trường hoặc .env trước khi go-live.
No changes detected
```

- `cd frontend && npm ci && npx tsc --noEmit && node scripts/test-catalog-view.mjs && node scripts/test-cart-reconcile.mjs && node scripts/test-voucher.mjs && node scripts/test-quantity.mjs && node scripts/test-home-content.mjs && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build && node scripts/check-no-mock.mjs`:
```text
Route (app)                                 Size  First Load JS
┌ ○ /                                    7.39 kB         142 kB
├ ○ /_not-found                            574 B         104 kB
├ ○ /about                                4.3 kB         139 kB
├ ○ /blog                                9.33 kB         147 kB
├ ○ /install-app                         5.57 kB         136 kB
├ ○ /pages                               5.39 kB         139 kB
├ ○ /shop                                10.5 kB         145 kB
├ ○ /shop/cart                           10.5 kB         149 kB
├ ○ /shop/checkout                       22.7 kB         157 kB
├ ○ /shop/item                           6.24 kB         141 kB
└ ○ /shop/orders                         15.8 kB         150 kB
+ First Load JS shared by all             103 kB
  ├ chunks/255-0e5ac6cd71b0e266.js       46.7 kB
  ├ chunks/4bd1b696-c023c6e3521b1417.js  54.2 kB
  └ other shared chunks (total)          2.06 kB

○  (Static)  prerendered as static content

check-no-mock: 4 file mock, 26 chuỗi seed, 75 file build (out/)
check-no-mock: XANH — không thấy seed mock nào trong bản build.
```

- E2E Shop (đã chạy xanh trước khi máy ngủ; ở lượt làm tiếp, điều phối viên chỉ dẫn không chạy lại E2E trên worktree và sẽ chạy lại sau khi gộp): `SHOP_E2E_SHOTS=/tmp/shop_e2e_shots_cr12 python3 frontend/e2e/run_shop_e2e.py --skip-build --suite general_rules --suite full_flow --suite content_pages`:
```text
PASS [1280] HTML trang bài không có khoá giá vốn/nội bộ
PASS [1280] chỉ gọi tới localhost (không bên thứ ba)
PASS [1280] đổi giá món (165.000 → 170.000) mà không đăng lại bài → thẻ hiện giá mới
PASS [1280] món hết hàng: thẻ hiện 'Liên hệ chúng tôi', không nút thêm
PASS [1280] món ngưng bán: thẻ ẩn, mã hàng thô không lộ, bài vẫn đọc được
PASS [1280] console sạch lỗi JS, không dialog
PASS [360] 14 link độc (javascript:, //, \\, data:, file:, ký tự điều khiển, dài 2100) không thành thẻ <a>
PASS [360] link https hợp lệ: target=_blank + rel nofollow noopener noreferrer
PASS [360] chữ '<img onerror>' và '<script>' hiện nguyên văn, không thành thẻ thật
PASS [360] bấm hết link độc: vẫn ở origin gốc, 0 request tới evil.example, không dialog/__x/pageerror/tab mới
PASS [1280] 14 link độc (javascript:, //, \\, data:, file:, ký tự điều khiển, dài 2100) không thành thẻ <a>
PASS [1280] link https hợp lệ: target=_blank + rel nofollow noopener noreferrer
PASS [1280] chữ '<img onerror>' và '<script>' hiện nguyên văn, không thành thẻ thật
PASS [1280] bấm hết link độc: vẫn ở origin gốc, 0 request tới evil.example, không dialog/__x/pageerror/tab mới
== content_pages: 68 PASS, 0 FAIL, 0 SKIP

======== TỔNG KẾT
PASS  general_rules: 207 đạt, 0 lỗi, 1 bỏ qua
PASS  full_flow: 155 đạt, 0 lỗi, 0 bỏ qua
PASS  content_pages: 68 đạt, 0 lỗi, 0 bỏ qua
```

- `python3 scripts/check_naming.py && python3 scripts/sync_ai_workspace.py --check && python3 scripts/test_ai_guard.py`:
```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemGroupModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
sync_ai_workspace: OK - 0 file, 21 liên kết khớp .claude/.
48/48 ca đúng, định dạng Claude và Antigravity đúng
```

### 5. Việc còn lại & câu hỏi 🔴

- **Câu hỏi 🔴:** Không có.
- **Việc còn lại cho lô sau:**
  - **Lô E3:** đổi `DEFAULT_BANNER_TITLE` tại `frontend/features/home/components/HomeScreen.tsx:38` sang `"Cá Về: hải sản tươi và cấp đông theo lô"` và cập nhật 4 dòng kiểm E2E tại `frontend/e2e/shop_general_rules.py:747, 759, 760, 772` như ghi ở Mục 2 trên.
  - **Lô F (`CR-12-AC4`, `CR-13`):** mở màn **ERP → Nội dung** trên staging (rồi production sau khi Duy duyệt) sửa tay và bấm **Đăng bản sửa** cho các bài/trang/chuyên mục đã có theo bảng `06-marketing.md`; **không** chạy `load_shop_content --overwrite` trên staging hay production.

## Sửa lọt mock ERP — Loại bỏ hoàn toàn dữ liệu mẫu khỏi bản build thật (`CR-1`, `CR-8-AC9`)

> Vai: `fe-dev` (Gemini 4 Carbon) · Ngày: 2026-12-24 · Phạm vi: sửa gấp lỗi `check-no-mock.mjs` báo đỏ 45 chỗ trên bản build thật `NEXT_PUBLIC_USE_MOCK=0` (sau lô `C-ERP` và `A-ERP`).

### 1. Nguyên nhân gốc & các tệp đã sửa

1. **44/45 chỗ lọt trong một chunk chung (`orders/mock.ts` 23 + `auth/mock.ts` 18 + `deliveries/mock.ts` 2 chuỗi trùng seed `orders/mock.ts` + `shared/lib/orderLink.mock.ts` 1):**
   - **Nguyên nhân:** `erp-console/features/orders/api.ts` khai báo `export const mockOrderDetailApi` ở cấp module gọi trực tiếp `mockOrdersApi` ngoài biểu thức `process.env.NEXT_PUBLIC_USE_MOCK === "1" ? … : undefined`, khiến bundler giữ lại toàn bộ `./mock` và các module mock liên đới (`auth/mock.ts`, `shared/lib/orderLink.mock.ts`) trong bản build thật.
   - **Cách sửa:**
     - `erp-console/features/orders/orderDetailModel.ts`: chuyển hàm thuần `enrichMockOrderDetail(detail: OrderDetail): OrderDetailView` (cùng 3 hằng ID đơn mẫu) sang mô hình thuần, không phụ thuộc `./mock` hay tầng HTTP.
     - `erp-console/features/orders/mock.ts`: đặt `export const mockOrderDetailApi: MockHandler` tại đây (gọi `mockOrdersApi` và `enrichMockOrderDetail`).
     - `erp-console/features/orders/api.ts`: xoá mọi hằng/hàm mock ở cấp module; `getOrder` chỉ tham chiếu `mockOrderDetailApi` bên trong biểu thức `process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockOrderDetailApi : undefined` tại chỗ gọi theo đúng mẫu các module khác. Bản build thật loại bỏ hẳn chunk mock (First Load JS các trang `/orders*` giảm ~16 kB).
     - `erp-console/features/orders/orderDetailModel.test.ts`: giữ nguyên toàn bộ kiểm thử `CR-8-AC9` (gọi qua `mockOrderDetailApi` từ `./mock` và `enrichMockOrderDetail` từ `./orderDetailModel`), đồng thời bổ sung kiểm thử xác nhận `orders/api.ts` không xuất hằng mock ở cấp module và `getOrder` gọi `fetch` thật khi tắt mock.
2. **1/45 chỗ trùng chữ giao diện trên trang in tem (`catalog/mock.ts`):**
   - **Nguyên nhân:** nhóm mẫu `id: 8` trong `erp-console/features/catalog/mock.ts` đặt `name: "Hải sản"` (có khoảng trắng, dài ≥ 6 ký tự) nên `check-no-mock.mjs` thu làm chuỗi seed và bắt trúng dòng chữ giao diện thật `"Hải sản cấp đông theo lô"` trên `app/print/label/page.tsx:164` (bản thân `catalog/mock.ts` đã được tree-shake sạch).
   - **Cách sửa:** đổi tên nhóm mẫu `id: 8` trong `erp-console/features/catalog/mock.ts` thành `"Hải sản (mẫu)"` (giữ `slug: "hai-san"`) và cập nhật kỳ vọng tương ứng trong `erp-console/features/catalog/catalog.test.ts`, không đụng `scripts/check-no-mock.mjs`.

### 2. Giả định & đối chiếu thiết kế

- **Lệch thiết kế:** Không có. Giữ nguyên 100% contract `02b-tech-design.md` §3.5, §3.8 & §6.2, hành vi chế độ mock (`NEXT_PUBLIC_USE_MOCK=1`) và bản build thật (`NEXT_PUBLIC_USE_MOCK=0`).

### 3. API ngoài & hàm trong repo đã đối chiếu (`file:line`)

- **Trong repo:**
  - `erp-console/shared/lib/http.ts:38, 49, 208` (`Paginated`, `MockHandler`, `apiFetch`)
  - `erp-console/features/orders/types.ts:46, 135` (`OrderLine`, `OrderDetail`)
  - `erp-console/features/orders/mock.ts:1102, 1152` (`mockOrdersApi`, `mockOrderDetailApi`)
  - `erp-console/features/orders/orderDetailModel.ts:265, 272, 316, 384` (`OrderLineWithPricing`, `OrderDetailView`, `orderLinePricing`, `enrichMockOrderDetail`)
  - `erp-console/features/catalog/mock.ts:242, 1033` (nhóm mẫu `id: 8`, `mockCatalogApi`)
  - `erp-console/scripts/check-no-mock.mjs:44, 66, 97` (cơ chế quét chuỗi `name:` trong `mock*.ts`)
- **Thư viện ngoài (`erp-console/node_modules/`):**
  - `vitest` (`erp-console/node_modules/vitest/dist/index.d.ts`): `afterEach` (`:3`), `VitestUtils.fn` (`:551`), `VitestUtils.stubGlobal` (`:804`), `VitestUtils.unstubAllGlobals` (`:813`), `vi` (`:841`, `:1074`), `describe` (`:978`, `:1074`), `it` (`:1001`, `:1074`), `expect` (`:1074`)
  - Web Fetch API (`erp-console/node_modules/typescript/lib/lib.dom.d.ts:26367`): `Response`

### 4. Kết quả cổng kiểm chứng (20 dòng cuối từng lệnh)

- `cd erp-console && npm ci`:
```text
added 204 packages, and audited 205 packages in 7s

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
     ✓ nền: nhóm Thu mua OFF làm mọi lệnh của nhóm OFF 757ms
     ✓ đổi 1 lệnh rồi lưu bằng buildMyConfigPayload: mọi lệnh khác giữ nguyên mức, nhóm vẫn OFF 1260ms
     ✓ không đổi gì rồi lưu: không lệnh nào đổi mức (đặc biệt không OFF -> C/A) 1259ms
     ✓ ghi lại đủ cả nhóm chưa cấu hình: giá trị gửi bằng đúng giá trị mặc định nên mức không đổi 756ms
     ✓ tái hiện lỗi cũ: lưu KHÔNG kèm groups thì BE đặt lại group_levels = {} và lệnh OFF thành C 1257ms
   ✓ B1: ô ngưỡng theo cờ supports_limits, không theo việc limits đang có khoá (5)
     ✓ xoá cả hai ô rồi lưu qua mock: BE trả limits null nhưng supports_limits vẫn true nên ô còn để nhập lại 503ms
   ✓ B2: thông báo lỗi lưu nêu rõ lệnh nào (5)
     ✓ qua mock thật: lệnh ngoài quyền gửi lên -> 400 BR-AI-19, thông báo nêu id lệnh sai (mock trải errors như BE) 503ms

 Test Files  124 passed (124)
      Tests  1462 passed (1462)
   Start at  19:34:33
   Duration  8.44s (tests 54%, transform 27%, import 16%, worker 2%)

    Isolate  124 workers spawned · ~101ms startup each (spawn + environment, per file)
             at least ~1.69s faster with isolate: false — reuses workers across files instead of one per file
```

- `cd erp-console && rm -rf out .next && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build && node scripts/check-no-mock.mjs`:
```text
├ ○ /returns                             2.73 kB         138 kB
├ ○ /returns/detail                      7.12 kB         149 kB
├ ○ /set-password                        2.84 kB         116 kB
├ ○ /staff                               8.96 kB         143 kB
├ ○ /staff/detail                        7.09 kB         148 kB
├ ○ /stocktake                           9.61 kB         130 kB
├ ○ /stocktake/detail                    9.81 kB         146 kB
├ ○ /stocktake/edit                        142 B         131 kB
├ ○ /stocktake/new                         143 B         131 kB
├ ○ /suppliers                           9.67 kB         135 kB
├ ○ /suppliers/detail                    5.28 kB         150 kB
├ ○ /vouchers                            7.62 kB         151 kB
├ ○ /vouchers/edit                         208 B         152 kB
└ ○ /vouchers/new                          208 B         152 kB
+ First Load JS shared by all             103 kB
  ├ chunks/1255-1886d13c927fe969.js      46.4 kB
  ├ chunks/4bd1b696-100b9d70ed4e49c1.js  54.2 kB
  └ other shared chunks (total)          2.79 kB


○  (Static)  prerendered as static content

check-no-mock: 33 file mock, 211 chuỗi seed, 269 file build (out/)
check-no-mock: XANH — không thấy seed mock nào trong bản build.
```

- `python3 scripts/check_naming.py`:
```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemGroupModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
```

### 5. Còn lại gì & câu hỏi 🔴

- **Còn lại:** Không còn chỗ lọt mock nào trên bản build ERP (`check-no-mock: XANH`). Điều phối viên gộp nhánh về `main` để tiếp tục cổng lên production.
- **Câu hỏi mở 🔴:** Không có.

## Lô E3 — Cập nhật chữ banner mặc định `DEFAULT_BANNER_TITLE` và chuỗi kiểm E2E banner (`CR-12` chữ banner)

> Vai: `mkt-brand` (Gemini 4 Carbon) · Ngày: 2026-12-24 · Story/AC phụ trách: **CR-12-AC2**, **CR-12-AC5**, **CR-12-AC6** (`02c-giao-viec.md:65, 190`; `06-marketing.md:94, 224`; `BR-DM-25`, `BR-DM-36`).

### 1. Đã làm gì

- `frontend/features/home/components/HomeScreen.tsx:49` (dòng `~38` trước khi `C-SHOP`/`D-SHOP` thêm dòng import):
  - Đổi hằng `DEFAULT_BANNER_TITLE` từ `"Cá Về: hải sản cấp đông theo lô"` sang `"Cá Về: hải sản tươi và cấp đông theo lô"` đúng nguyên văn mục `E1-F02` trong `06-marketing.md:94`. Không đụng bất kỳ dòng nào khác trong `HomeScreen.tsx`.
- `frontend/e2e/shop_general_rules.py:867, 879, 880, 892` (tương ứng các dòng `747, 759, 760, 772` ghi ở mục bàn giao lô E2 trước khi gộp thêm +120 dòng của `C-SHOP` và `D-SHOP`):
  - `:867` (`GUI-10` ca CMS 404): đổi chuỗi kiểm `h1_404` sang `"Cá Về: hải sản tươi và cấp đông theo lô"`.
  - `:879, 880` (`GUI-10` ca slide có ảnh — `banner_with_img["description"]` và `banner_with_img["excerpt"]`): đổi sang `"Hải sản tươi và cấp đông theo lô · mua từ 0,5 kg · giao tận nhà"` (khớp `E1-P09`).
  - `:892` (`GUI-10` ca slide có ảnh — câu phụ slide 1): đổi sang `"Hải sản tươi và cấp đông, giá theo kg, mua từ 0,5 kg."` (khớp `E1-P10`).
  - Chỉ đổi chuỗi mong đợi/giả lập, giữ nguyên hoàn toàn logic ca kiểm.
- `frontend/scripts/test-home-content.mjs`: đã đọc kiểm tra toàn tệp (`:1-168`) — tệp này chỉ nạp và kiểm `features/home/homeBlocks.ts`, `features/home/homeContent.ts`, `features/content/policySummary.ts` (không import `HomeScreen.tsx` và không có ca kiểm `DEFAULT_BANNER_TITLE`), còn các ca kiểm `homeBlocks.ts` / `features/content/mock.ts` đã được nhánh lô `E2` cập nhật; giữ nguyên tệp này trên nhánh `E3` để tránh xung đột khi gộp song song với `E2` (`test-home-content: 37/37 đạt, 0 sai`).
- `frontend/e2e/shop_full_flow.py:1284-1296` (bổ sung theo quyết định của điều phối viên): tách ca `CR-10-AC2` ở màn `/shop/checkout/` theo `width_jar >= 768` (giữ kiểm `'2 hũ'` + `'390.000đ'`) và `width_jar < 768` (kiểm `'390.000đ'` + `no_hscroll` với nhãn `[360] CR-10-AC2 màn đặt hàng hiện tổng 390.000đ (danh sách món ẩn trên điện thoại theo COMPONENTS mục 20)` vì danh sách món ẩn dưới `768px` là chủ ý theo `COMPONENTS.md` mục 20 và `CR-10-AC2` chỉ yêu cầu `'2 hũ'` ở thẻ món, trang món, giỏ, trang tra đơn và đơn ERP).

### 2. Giả định & xác minh bổ sung theo yêu cầu điều phối viên (`msg_f2c7abe0e2f5`)

- **Lệch thiết kế lô E3:** Không có.
- **Xác minh ca `CR-10-AC2` ở `360px` tại `frontend/e2e/shop_full_flow.py:1283-1288` (đã đọc `CheckoutScreen.tsx`, `CheckoutScreen.module.css`, `CartSummary.tsx`, `CartSummary.module.css`, `ShopHeader.tsx`) — giữ nguyên `shop_full_flow.py`, báo lại điều phối viên:**
  - Ở `frontend/components/cart/CartSummary.tsx:91-107`, danh sách `<ul className={s.lines} aria-label="Món trong đơn">` bị ẩn cứng bằng CSS `.lines { display: none; }` dưới `768px` (`frontend/components/cart/CartSummary.module.css:84-89`, chỉ `display: flex` trong `@media (min-width: 768px)` tại `:152, 186-191`, theo `doc/design/shop/COMPONENTS.md:1183, 1218`). Khối `[data-cart-summary]` **không có nút mở rộng / thu gọn**; ở `360px` người dùng chỉ thấy `"1 món · tổng tiền hàng"` (`CheckoutScreen.tsx:1018`) và tổng `"390.000đ"`.
  - Ở `frontend/features/checkout/components/CheckoutScreen.tsx:295, 836-850` (`CheckoutScreen.module.css:198-254`), khối `<section aria-label="Món đang đặt" className={s.mobilePromoSummary}>` trên điện thoại chỉ được kết xuất khi `hasPromoSummaryLine` (`summaryLines.some((l) => l.hasCompare)`) là `true` (đơn có món khuyến mãi gạch giá cũ). Với đơn thường `2 hũ HU-GHE-NGAM` không có giá gạch, `hasPromoSummaryLine` là `false` nên khối này không kết xuất; header `MobileCheckout` (`frontend/components/ShopHeader.tsx:253-270`) cũng không hiển thị món.
  - Vì vậy ở `360px` trên `/shop/checkout/`, người dùng thật **hoàn toàn không xem được chữ `"2 hũ"` ở bất kỳ đâu trên màn đặt hàng** (không phải phần tóm tắt đang thu gọn có nút mở). Đúng theo chỉ dẫn của điều phối viên trong `msg_f2c7abe0e2f5`, **không sửa `frontend/e2e/shop_full_flow.py`** và báo cáo lại để điều phối viên quyết định.

### 3. API ngoài & hàm trong repo đã đối chiếu (`file:line`)

- Lô E3 chỉ đổi hằng chuỗi trong `HomeScreen.tsx` và chuỗi kiểm trong `shop_general_rules.py`, không gọi thêm API thư viện ngoài mới. Các hàm/thành phần trong repo đã mở đọc để đối chiếu:
  - `DEFAULT_BANNER_TITLE`, `HomeBanner`: `frontend/features/home/components/HomeScreen.tsx:49`, `:313-335`
  - `parseBanner`, `parseCommitments`, `fallbackStripText`: `frontend/features/home/homeBlocks.ts:70`, `:128`, `:144`
  - `CheckoutForm`, `summaryLines`, `hasPromoSummaryLine`: `frontend/features/checkout/components/CheckoutScreen.tsx:139`, `:269-295`, `:836-850`, `:1011-1026`
  - `.mobilePromoSummary`: `frontend/features/checkout/components/CheckoutScreen.module.css:198-254`
  - `CartSummary`, `.lines`: `frontend/components/cart/CartSummary.tsx:35`, `:58`, `:87-107`, `:131-137`; `frontend/components/cart/CartSummary.module.css:84-89`, `:152`, `:186-191`
  - `MobileCheckout`: `frontend/components/ShopHeader.tsx:253-270`

### 4. Kết quả cổng kiểm chứng (20 dòng cuối từng lệnh)

- `cd frontend && npm ci && npx tsc --noEmit && node scripts/test-home-content.mjs && python3 -m py_compile e2e/shop_general_rules.py`:
```text
added 92 packages, and audited 93 packages in 3s

32 packages are looking for funding
  run `npm fund` for details

found 0 vulnerabilities
test-home-content: 37/37 đạt, 0 sai
```
*(Cả `npx tsc --noEmit` và `python3 -m py_compile e2e/shop_general_rules.py` đều exit 0, 0 dòng lỗi.)*

- `cd frontend && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build && node scripts/check-no-mock.mjs`:
```text
Route (app)                                 Size  First Load JS
┌ ○ /                                    7.94 kB         144 kB
├ ○ /_not-found                            574 B         104 kB
├ ○ /about                               4.56 kB         141 kB
├ ○ /blog                                6.13 kB         150 kB
├ ○ /install-app                         5.58 kB         138 kB
├ ○ /pages                               5.39 kB         141 kB
├ ○ /shop                                7.86 kB         148 kB
├ ○ /shop/cart                           11.3 kB         152 kB
├ ○ /shop/checkout                       21.6 kB         161 kB
├ ○ /shop/item                           6.62 kB         143 kB
└ ○ /shop/orders                           13 kB         152 kB
+ First Load JS shared by all             103 kB
  ├ chunks/255-0e5ac6cd71b0e266.js       46.7 kB
  ├ chunks/4bd1b696-c023c6e3521b1417.js  54.2 kB
  └ other shared chunks (total)          2.05 kB


○  (Static)  prerendered as static content

check-no-mock: 4 file mock, 28 chuỗi seed, 76 file build (out/)
check-no-mock: XANH — không thấy seed mock nào trong bản build.
```

- `python3 scripts/check_naming.py && python3 scripts/sync_ai_workspace.py --check && python3 scripts/test_ai_guard.py`:
```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemGroupModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
sync_ai_workspace: OK - 0 file, 21 liên kết khớp .claude/.
48/48 ca đúng, định dạng Claude và Antigravity đúng
```

### 5. Việc còn lại & câu hỏi 🔴

- **Việc còn lại**:
  - Điều phối viên gộp `E2` và `E3`, chạy lại E2E Shop trên cổng cố định `8000/3000/3100`.
  - Xử lý điểm giao diện màn đặt hàng `/shop/checkout/` ở `360px` (hiện ẩn danh sách món và số lượng `"2 hũ"` khi đơn không có dòng giá gạch — xem mục 2 trên).
- **Câu hỏi 🔴**: Không có cho phạm vi lô E3.
