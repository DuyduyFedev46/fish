# Ghi chú triển khai — Đổi tên và chia lại danh mục Shop

```mermaid
flowchart TD
  A["Nhận việc theo từng lô đã duyệt"] --> B["Viết kiểm thử đỏ trước theo hợp đồng"]
  B --> C["Hiện thực mã nguồn trong đúng phạm vi file"]
  C --> D{"Cổng kiểm chứng xanh?"}
  D -- "chưa" --> C
  D -- "đạt" --> E["Ghi ghi chú lô ở cuối tài liệu này và lưu nhánh"]
  E --> F["Điều phối chạy lại kiểm chứng, soát mã và kiểm thử tự động"]
  F --> G{"Duy duyệt lên thật?"}
  G -- "duyệt" --> H["Lên môi trường thật"]
```

> Hồ sơ: `doc/features/2026-12-12-shop-category-rename/` · Nhiều lô cùng ghi vào file này, mỗi lô chỉ nối mục riêng ở cuối file.

---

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
