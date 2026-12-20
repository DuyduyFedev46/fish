# Ghi chú phát triển — Đổi tên và chia lại danh mục Shop (Hot deal, Tươi sống, Cấp đông, Ngâm tương)

```mermaid
flowchart TD
  A["Thêm cột mới, bảng khuyến mãi và hàm chặn chữ cấm"] --> B["Cây nhóm hai cấp và bộ lọc mục trên cửa hàng"]
  A --> C["Đặt kỳ giá khuyến mãi và cảnh báo bán dưới giá vốn"]
  B --> D["Tính giá bán hôm nay, mục giảm giá, báo đổi giá và trần giảm"]
  C --> D
  D --> E["Đơn vị hũ và trạng thái sắp có chặn đặt từ máy chủ"]
  A --> F["Soạn lại câu chữ hàng hoá và chính sách thanh toán"]
  E --> G["Đưa lên môi trường thử nghiệm và dựng dữ liệu mẫu"]
  F --> G
  G --> H{"Duy duyệt lên thật?"}
  H -- "duyệt" --> I["Đưa lên môi trường thật, chủ vựa dựng cây và món thật"]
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
