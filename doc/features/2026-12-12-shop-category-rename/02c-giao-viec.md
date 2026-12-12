# Giao việc — Đổi tên và chia lại danh mục Shop (Hot deal, Tươi sống, Ngâm tương)

```mermaid
flowchart TD
    A{"Duy duyệt phân tích, story và thiết kế?"} -->|"Duyệt"| L1["Lô 1: Lộc dựng cây nhóm hai cấp có thứ tự trong ERP"]
    L1 --> K1["Điều phối chạy lại kiểm chứng, Tech Lead soát code"]
    K1 --> R1{"QA kiểm thật, đạt?"}
    R1 -->|"Chưa"| L1
    R1 -->|"Đạt"| L2["Lô 2: Shop hiện mục cha, mục con, Combo một cách lọc"]
    R1 -->|"Đạt"| L3["Lô 3: ERP bật Hot deal, đổi nhóm món, câu nhắc"]
    L2 --> R2{"QA lô 2 đạt?"}
    L3 --> R3{"QA lô 3 đạt?"}
    R2 -->|"Chưa"| L2
    R3 -->|"Chưa"| L3
    R2 -->|"Đạt"| L4["Lô 4: Shop hiện mục Hot deal"]
    R3 -->|"Đạt"| L4
    L4 --> R4{"QA lô 4 đạt?"}
    R4 -->|"Chưa"| L4
    R4 -->|"Đạt"| S7["Dựng cây và chuyển món trên staging"]
    S7 --> D{"Lộc chốt tên mục, Duy duyệt lên thật?"}
    D -->|"Duyệt"| X["Làm lại trên production, đánh dấu xong"]
```

> Claude (Tech Lead) · 2026-12-12 · Trạng thái: **NHÁP** (chờ Duy duyệt `01`, `02`, `02b`)
> Người hiện thực: worker Orca `be-dev` ∥ `fe-dev` (Gemini `agy`), `techlead` review, `qa-tester` (Sonnet) theo quy trình lô
> trong `AGENTS.md`. Điều phối viên tự chạy lại kiểm chứng và tự soát chỗ nhạy cảm trước QA.
> Nhánh: nhánh lô của điều phối viên `claude/shop-category-rename-lo-<n>` tách từ `origin/main`; worker làm trong worktree Orca
> riêng. QA APPROVED thì commit theo pathspec, gộp `main`, push.

## Điều kiện đầu vào

- `01-analysis.md`, `02-stories.md`, `02b-tech-design.md`: **ĐÃ DUYỆT** (chưa; cả ba đang CHỜ DUYỆT). Duy chọn khác giả định Q2
  hoặc Q9 thì sửa lô theo `02b` §8 trước khi giao.
- **Bảng việc** (`doc/ops/bang-viec.md`, dòng "Đổi tên và chia lại danh mục Shop"): sửa cột Phạm vi file thành
  `backend/apps/catalog/`, `erp-console/features/catalog/`, `frontend/features/{catalog,home}/`, `frontend/components/`
  (shopLinks, ShopFrame, ShopHeader, catalog/SideFilter, catalog/ProductCard), `frontend/lib/{types,mock}.ts`,
  `frontend/scripts/test-catalog-view.mjs`, `frontend/e2e/{shop_seed,shop_full_flow,shop_general_rules}.py`. Bỏ
  `backend/apps/content/public/` (không cần). **Không** đụng `frontend/app/`, `frontend/public/`, `frontend/firebase*.json`
  (việc "App cài từ link" đang giữ).
- Migration app `catalog` trên `origin/main` đang kết thúc ở `0010_grant_manage_voucher`. Lô 1 lấy `0011`, lô 3 lấy `0012`
  (`02b` §3). Có việc khác chiếm số trước thì lấy số kế tiếp và báo Tech Lead sửa `02b`.

## Lô

| ☐/☑ | Lô | Story | BE / FE | Được sửa (thư mục/file) | Không được đụng | Commit |
|---|---|---|---|---|---|---|
| ☐ | 1 | S1 | BE ∥ FE (ERP) | **BE:** `backend/apps/catalog/models/items.py` (chỉ `ItemGroup`: thêm `sort_order`), `backend/apps/catalog/migrations/0011_itemgroup_sort_order.py` (mới), `backend/apps/catalog/items/serializers.py` (chỉ `ItemGroupSerializer`), `backend/apps/catalog/items/api.py` (chỉ `ItemGroupViewSet`), `backend/apps/catalog/items/tests/test_item_group_tree.py` (mới), `backend/apps/catalog/items/tests/test_itemgroup_sort_order_migration.py` (mới), `backend/apps/catalog/pricing/tests/test_r14_pricing.py` (chỉ 2 test ghi ở `02b` §6), `backend/apps/catalog/items/README.md`. **FE:** `erp-console/features/catalog/{types.ts, api.ts, mock.ts, catalogModel.ts, messages.ts, catalog.test.ts, catalog.module.css, README.md}`, `erp-console/features/catalog/components/{ItemGroupList.tsx, ItemGroupModal.tsx}` | `Item` model, `ItemSerializer`, `ItemViewSet`, `shop_api.py`, migration `0001`–`0010`, `accounts/migrations`, `frontend/`, `ItemForm.tsx`, `ItemDetailScreen.tsx`, `doc/decisions.md` | — |
| ☐ | 2 | S2, S5 | BE ∥ FE (Shop) | **BE:** `backend/apps/catalog/items/shop_api.py`, `backend/apps/catalog/items/tests/test_shop_category_tree.py` (mới), `backend/apps/catalog/items/tests/test_shop_catalog.py` (chỉ 3 test ghi ở `02b` §6), `backend/apps/catalog/items/README.md`. Trả `hot_deal_count: 0`, `is_hot_deal: false` cố định (lô 4 điền). **FE:** `frontend/lib/{types.ts, mock.ts}`, `frontend/features/catalog/{catalogView.ts, groupIcon.ts, README.md}`, `frontend/features/catalog/components/{CatalogScreen.tsx, CatalogScreen.module.css, ItemDetailScreen.tsx}`, `frontend/features/home/components/{HomeScreen.tsx, HomeScreen.module.css}`, `frontend/components/{shopLinks.ts, ShopFrame.tsx, ShopHeader.tsx}`, `frontend/components/catalog/SideFilter.tsx` (+ CSS module của nó), `frontend/scripts/test-catalog-view.mjs`, `frontend/e2e/{shop_seed.py, shop_full_flow.py, shop_general_rules.py}` | `models/`, `migrations/`, `serializers.py`, `api.py`, `services.py` (lô 4), `erp-console/`, `frontend/app/`, `frontend/features/{cart,checkout}/`, `ProductCard` (lô 4), `doc/decisions.md` | — |
| ☐ | 3 | S3, S6 | BE ∥ FE (ERP) | **BE:** `backend/apps/catalog/models/items.py` (chỉ `Item`: `is_hot_deal`, `hot_deal_until`), `backend/apps/catalog/migrations/0012_item_hot_deal.py` (mới), `backend/apps/catalog/items/serializers.py` (chỉ `ItemSerializer`), `backend/apps/catalog/items/tests/test_item_hot_deal.py` (mới), `backend/apps/catalog/item_files/tests/test_group_tree_import.py` (mới), `backend/apps/catalog/items/README.md`. `api.py` chỉ sửa nếu `perform_update` không tự ghi đủ trường (ghi lý do ở `03-dev-notes.md`). **FE:** `erp-console/features/catalog/{types.ts, api.ts, mock.ts, catalogModel.ts, messages.ts, catalog.test.ts, catalog.module.css, README.md}`, `erp-console/features/catalog/components/{ItemForm.tsx, ItemDetailScreen.tsx, ItemListTab.tsx, ItemPlacementModal.tsx (mới)}` | `ItemGroup` code (lô 1 đã xong), `shop_api.py` (lô 2, 4), `item_files/plan.py` và `services.py` (chỉ thêm test, không đổi luật file), migration cũ, `frontend/`, `doc/decisions.md` | — |
| ☐ | 4 | S4 | BE ∥ FE (Shop) | **BE:** `backend/apps/catalog/items/services.py` (thêm `is_hot_deal_active`), `backend/apps/catalog/items/shop_api.py`, `backend/apps/catalog/items/tests/test_shop_hot_deal.py` (mới), `backend/apps/catalog/items/README.md`. **FE:** `frontend/lib/{types.ts, mock.ts}`, `frontend/features/catalog/{catalogView.ts, cardItem.ts}`, `frontend/features/catalog/components/{CatalogScreen.tsx, CatalogScreen.module.css}`, `frontend/features/home/components/{HomeScreen.tsx, HomeScreen.module.css}`, `frontend/components/{ShopFrame.tsx, ShopHeader.tsx}`, `frontend/components/catalog/{SideFilter.tsx, ProductCard.tsx}` (+ CSS module), `frontend/scripts/test-catalog-view.mjs`, `frontend/e2e/{shop_seed.py, shop_full_flow.py}` | `models/`, `migrations/`, `serializers.py`, `api.py`, `apps/inventory/`, `apps/catalog/pricing/`, `erp-console/`, `frontend/app/`, `doc/decisions.md` | — |
| ☐ | S7 | S7 | Vận hành | Không code. Điều phối viên + Lộc dựng cây trên staging bằng ERP (màn Nhóm hàng, hộp "Đổi nhóm, Hot deal") hoặc file Excel; chụp số trước sau (S7-AC4); sheet FIX WEB dòng 11 → "Ready UAT" | DB production (chặn tới khi Lộc chốt Q1 và Duy duyệt), sửa thẳng DB, data migration chứa tên nhóm | — |

Ghi chú phụ thuộc:
- Lô 2 và lô 3 chỉ bắt đầu khi lô 1 đã gộp `main`. Hai lô này **được chạy song song** (phạm vi file tách rời: lô 2 là
  `shop_api.py` + `frontend/`, lô 3 là `Item` + `ItemSerializer` + `erp-console/`).
- Lô 4 chỉ bắt đầu khi **cả** lô 2 và lô 3 đã gộp `main` (cần `shop_api` dạng cây và hai field Hot deal).
- e2e Shop (lô 2, lô 4) dùng cổng cố định 8000/3000/3100: một lúc một worker.
- Lô 2 FE sửa `shop_seed.py` theo cây mới: tạo "Tươi sống" (thứ tự 2), "Ngâm tương" (3, rỗng), gắn "Combo" (1), "Cá" (2), "Hải sản"
  (3) làm con của "Tươi sống" (dùng lại nhóm demo "Hải sản" nếu đã có), chuyển TOM-SU-1, MUC-ONG, BACH-TUOC, GHE-XANH sang "Hải sản";
  để nhóm cũ "Tôm", "Mực và bạch tuộc", "Ghẹ" rỗng (ca link cũ S2-AC6). Ca GUI-07 dùng catalog giả: giữ nhóm phẳng (`parent_slug`
  null) hoặc hạ ngưỡng số ảnh theo số ô cấp 1 mới, ghi lý do. Ca "lọc nhóm Cá" ở `shop_full_flow.py`: bấm "Tươi sống" rồi chip "Cá".
- Lô 4 FE sửa `shop_seed.py`: bật nhãn cho CA-THU (không ngày) và GHE-XANH (ngày = hôm nay + 7, giờ VN).

## Mỗi lô: điều kiện xong

**Lệnh kiểm chứng** (worker dán output vào `03-dev-notes.md`; điều phối viên chạy lại trước QA):

```bash
# BE (lô 1–4)
cd backend && DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py collectstatic --noinput   # một lần
cd backend && DJANGO_SECRET_KEY=test .venv/bin/python manage.py test apps.catalog --parallel 1            # nhanh, khi đang làm
cd backend && DJANGO_SECRET_KEY=test .venv/bin/python manage.py test --parallel 1 && .venv/bin/python manage.py makemigrations --check --dry-run
# phải thấy "Ran N tests ... OK" và "No changes detected"

# FE ERP (lô 1, lô 3)
cd erp-console && npm ci && npx tsc --noEmit && npm test && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build

# FE Shop (lô 2, lô 4)
cd frontend && npm ci && npx tsc --noEmit && node scripts/test-catalog-view.mjs && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build
python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow

# Mọi lô
python3 scripts/check_naming.py && python3 scripts/sync_ai_workspace.py --check && python3 scripts/test_ai_guard.py
```

`npm ci` phải sạch (không `--legacy-peer-deps`). Không có sửa `adapter/` nên không chạy `pytest` adapter.

**Test bắt buộc** (chi tiết theo AC ở `02b` §6):
- Phân quyền theo từng vai: POST/PATCH nhóm và PATCH món (`item_group`, `is_hot_deal`) bằng `manager`, `warehouse_staff`,
  `delivery_staff`, `customer_service`, user không Group → 403; khách → 401; dữ liệu và AuditLog không đổi (`02b` R3).
- Không rò giá vốn: tập khoá chính xác của `/api/shop/catalog/` (3 khoá gốc, 5 khoá nhóm, 12 khoá món, 3 khoá `group`),
  `FORBIDDEN_KEYS` mọi độ sâu, `find_cost_keys` rỗng ở API ERP theo từng vai; Hot deal không suy từ lô (`02b` R1, R2).
- Không rò dữ liệu cá nhân: không khoá khách trong API Shop; tên nhóm có dãy số giống SĐT bị chặn; test/mock/e2e chỉ dữ liệu giả
  (`02b` R4).
- Ca ngoài đường thuận mỗi AC nghiệp vụ: cấp 3 xuôi và ngược, vòng, trùng tên, chữ cấm, thứ tự sai, ngày Hot deal đã qua, ngày
  không kèm nhãn, biên giờ VN lúc nửa đêm, nhóm rỗng, link nhóm cũ, `?type=combo` có và không có nhóm combo, lỗi mạng.
- Giao diện: Playwright hoặc ảnh 360 và 1280 cho S1-AC3, S2-AC1/AC2/AC12, S4-AC1/AC2, S6-AC1/AC2.

**Soát và QA:**
- Điều phối viên tự soát diff (giá vốn, dữ liệu cá nhân, phân quyền, migration chỉ `AddField`, lệch `02b`); grep chuỗi
  "Tươi sống" ngoài `tests/` và `e2e/` phải rỗng (`02b` R5).
- `techlead` review diff, ghi REVIEW PASS/FAIL ở `02b` §9; `qa-tester` APPROVED ở `04-qa-report.md` (không PASS bằng đọc code).
- QA đạt và gộp `main` → điều phối viên deploy staging. Production chỉ khi Duy duyệt, sau QA tổng (worker Opus).

## Điểm dừng hỏi Duy

- Contract/thiết kế không khớp code → ghi "Lệch thiết kế" trong `03-dev-notes.md`, dừng lô, báo Tech Lead chốt (sửa code hay sửa `02b`).
- Duy chọn Q2 = "Hot deal là nhóm" hoặc Q9 = "lọc theo loại": sửa lô theo `02b` §8 trước khi giao.
- Cần mở quyền cho Quản lý (đổi nhóm, bật Hot deal) hoặc thêm quyền Tầng 2: là quyết định mới, hỏi Duy.
- Muốn giá gạch, "% giảm", Hot deal tự động theo lô: ngoài phạm vi (BR-DM-38), cần story mới và `legal-vn`.
- S7 trên production: chỉ khi Lộc chốt tên mục cấp 1 (Q1) và Duy duyệt.
- Cập nhật `doc/business-process-spec.md` với BR-DM-34…38: điều phối viên hỏi Duy trước khi ghi.
