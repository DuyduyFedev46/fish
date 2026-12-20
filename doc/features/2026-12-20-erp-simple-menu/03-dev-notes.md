# Ghi chú triển khai FE — Menu ERP gọn cho giai đoạn mới mở Shop (EM-1)

```mermaid
flowchart TD
  A["Người dùng đăng nhập vào màn vận hành"] --> B["Xác định trang đầu theo quyền thật"]
  B --> C["Lọc menu trái, menu đáy, ô tìm nhanh và danh sách mục ở Tài khoản theo danh sách gọn"]
  C --> D{"Khu vực trên menu còn mục nào không?"}
  D -- "còn" --> E["Hiện tiêu đề khu và các mục thuộc quyền của vai"]
  D -- "không còn" --> F["Ẩn luôn tiêu đề khu"]
  A --> G["Người dùng gõ thẳng địa chỉ trang tạm ẩn"]
  G --> H{"Người dùng có quyền xem trang đó?"}
  H -- "có" --> I["Mở trang bình thường như cũ"]
  H -- "không" --> J["Hiện màn báo không có quyền"]
```

## FE (`EM-1` — Ẩn mục ngoài danh sách gọn trong `erp-console`)

**Lệch thiết kế:** không có.

### Đã thực hiện
1. **Hằng số danh sách gọn và lọc `visibleNav()` (`erp-console/shared/lib/nav.ts`)**:
   - Thêm một hằng số duy nhất `ACTIVE_NAV_KEYS` (`ReadonlySet<ViewKey>`) chứa đúng 16 khoá thuộc cột **Giữ** trong `02-stories.md` (Tổng quan, trọn khu Bán hàng gồm cả mục con để tô sáng mục cha, Mua hàng, Kho & lô, Danh mục & giá, Mã giảm giá, Nhân sự, Phân quyền), kèm chú thích nêu rõ ngày/lý do (Duy chốt 20/12/2026 cho giai đoạn mới mở Shop) và cách bật lại từng mục (`EM-1-AC5`).
   - Giữ nguyên đủ 30 mục trong `NAV` và giữ nguyên `canView()` để gõ thẳng địa chỉ trang tạm ẩn (ví dụ `/reports/`, `/content/`, `/stocktake/`) vẫn mở và kiểm quyền như cũ (`EM-1-AC4`).
   - Cập nhật `visibleNav()` lọc theo `ACTIVE_NAV_KEYS.has(n.key) && n.visible(me)`. `menuItems()` đi qua `visibleNav()`, còn `Sidebar.tsx:29` tự ẩn tiêu đề khu không còn mục (`Kế toán`, `Website` ẩn hoàn toàn; với Quản lý ẩn thêm `Quản trị`) (`EM-1-AC1`, `EM-1-AC2`).
2. **Kiểm tra ô tìm nhanh và trang Tài khoản (`EM-1-AC3`)**:
   - `erp-console/shared/ui/shell/CommandSearch.tsx` nhận `items` từ `Shell.tsx:88,190` (`const items = menuItems(viewer)` → đi qua `visibleNav(viewer)`), không đọc `NAV` trực tiếp.
   - `erp-console/features/auth/components/AccountScreen.tsx:58` lấy danh sách mục ở phần *"Mục bạn thấy trên menu"* từ `visibleNav(me)`.
   - Cả hai tự động ẩn các mục ngoài `ACTIVE_NAV_KEYS` mà không cần sửa code hai component này.
3. **Kiểm tra và giữ an toàn `homePath()` (`EM-1-AC6`)**:
   - Trong `erp-console/shared/lib/nav.ts`, nhánh dự phòng của `homePath(me)` khi người dùng không có quyền `overview` trước đây lấy `menuItems(me)[0]`. Khi lọc menu gọn, vai/tài khoản chỉ có quyền ở các trang tạm ẩn sẽ có `menuItems(me)` rỗng và bị đẩy về `/no-role/`, trong khi `me.home !== "no-role"` khiến `NoRoleScreen.tsx:20` chuyển hướng ngược lại `homePath(me)` gây vòng lặp.
   - Đã đổi bước tìm trang đầu dự phòng trong `homePath(me)` sang xét trên `NAV` theo quyền thật (`NAV.find((n) => n.menu !== false && !n.soon && n.visible(me))`), đảm bảo vai có trang đầu là mục tạm ẩn vẫn vào đúng trang đầu như cũ và không xảy ra vòng lặp chuyển hướng.
4. **Cập nhật và bổ sung kiểm thử đơn vị**:
   - `erp-console/shared/lib/nav.test.ts`: cập nhật kỳ vọng menu của `WAREHOUSE` (ẩn `stocktake` trên menu nhưng `canView` vẫn `true`); bổ sung bộ test `EM-1` kiểm đầy đủ 6 vai (`owner`, `manager`, `warehouse_staff`, `delivery_staff`, `customer_service`, `superuser`), ẩn tiêu đề khu rỗng, giữ nguyên `canView` cho 14 mục ẩn và kiểm `homePath` khi trang đầu thuộc mục tạm ẩn.
   - `erp-console/features/auth/superuser.test.ts`: bổ sung kiểm danh sách menu gọn và quyền `canView` với trang ẩn cho `superuser` không nhóm.
   - `erp-console/features/content/content.test.ts`: cập nhật `CMS-01-AC7` theo `EM-1` (`content` và `content-categories` tạm ẩn khỏi `visibleNav`, `canView` của Quản lý vẫn là `true`).
   - `erp-console/shared/lib/aiFeatures.on.test.ts`: cập nhật kỳ vọng khi cờ AI bật (`canView` đủ 4 trang AI vẫn `true`, còn `visibleNav`/`menuItems` tạm ẩn các mục AI theo `EM-1`).

### File đã sửa & tạo mới
- Sửa:
  - `erp-console/shared/lib/nav.ts`
  - `erp-console/shared/lib/nav.test.ts`
  - `erp-console/features/auth/superuser.test.ts`
  - `erp-console/features/content/content.test.ts`
  - `erp-console/shared/lib/aiFeatures.on.test.ts`
- Mới:
  - `doc/features/2026-12-20-erp-simple-menu/03-dev-notes.md`

### API ngoài đã dùng (đối chiếu file nguồn)
- `Set`, `ReadonlySet`, `Set.prototype.has`: `erp-console/node_modules/typescript/lib/lib.es2015.collection.d.ts:89,108,121,140`
- `describe`, `expect`, `it` (`vitest`): `erp-console/node_modules/vitest/dist/index.d.ts:1074`

### Cổng kiểm chứng (20 dòng cuối mỗi lệnh)

#### 1. `cd erp-console && npm ci`
```text
added 204 packages, and audited 205 packages in 4s

81 packages are looking for funding
  run `npm fund` for details

found 0 vulnerabilities
```

#### 2. `cd erp-console && npx tsc --noEmit`
```text
(exit 0, không có lỗi kiểu)
```

#### 3. `cd erp-console && npm test`
```text
 ✓ features/ai/settings/settingsPayload.test.ts (27 tests) 8165ms
   ✓ SR-AIS-02: limits phẳng (5)
     ✓ BE trả limits phẳng {kg, vnd} (chuỗi); ô hiện đúng giá trị của người dùng 496ms
     ✓ lưu qua API với kg để trống: 200, ngưỡng kg biến mất, vnd giữ 532ms
     ✓ BE từ chối chuỗi rỗng ở ngưỡng (mock giống BE: số không hợp lệ -> 400) 508ms
   ✓ SR-AIS-03: lưu không làm mất cấu hình nhóm (6)
     ✓ nền: nhóm Thu mua OFF làm mọi lệnh của nhóm OFF 761ms
     ✓ đổi 1 lệnh rồi lưu bằng buildMyConfigPayload: mọi lệnh khác giữ nguyên mức, nhóm vẫn OFF 1258ms
     ✓ không đổi gì rồi lưu: không lệnh nào đổi mức (đặc biệt không OFF -> C/A) 1262ms
     ✓ ghi lại đủ cả nhóm chưa cấu hình: giá trị gửi bằng đúng giá trị mặc định nên mức không đổi 759ms
     ✓ tái hiện lỗi cũ: lưu KHÔNG kèm groups thì BE đặt lại group_levels = {} và lệnh OFF thành C 1263ms
   ✓ B1: ô ngưỡng theo cờ supports_limits, không theo việc limits đang có khoá (5)
     ✓ xoá cả hai ô rồi lưu qua mock: BE trả limits null nhưng supports_limits vẫn true nên ô còn để nhập lại 508ms
   ✓ B2: thông báo lỗi lưu nêu rõ lệnh nào (5)
     ✓ qua mock thật: lệnh ngoài quyền gửi lên -> 400 BR-AI-19, thông báo nêu id lệnh sai (mock trải errors như BE) 509ms

 Test Files  121 passed (121)
      Tests  1403 passed (1403)
   Start at  15:58:48
   Duration  8.50s (tests 52%, transform 29%, import 16%, worker 3%)
```

#### 4. `cd erp-console && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build`
```text
├ ○ /purchasing/new                      12.9 kB         137 kB
├ ○ /reports                             11.7 kB         132 kB
├ ○ /returns                             2.73 kB         138 kB
├ ○ /returns/detail                      7.12 kB         149 kB
├ ○ /set-password                        2.84 kB         116 kB
├ ○ /staff                               8.96 kB         143 kB
├ ○ /staff/detail                         7.1 kB         148 kB
├ ○ /stocktake                           9.62 kB         130 kB
├ ○ /stocktake/detail                    9.82 kB         146 kB
├ ○ /stocktake/edit                        143 B         131 kB
├ ○ /stocktake/new                         145 B         131 kB
├ ○ /suppliers                           9.67 kB         135 kB
├ ○ /suppliers/detail                    5.29 kB         150 kB
├ ○ /vouchers                            6.77 kB         147 kB
├ ○ /vouchers/edit                         205 B         148 kB
└ ○ /vouchers/new                          205 B         148 kB
+ First Load JS shared by all             103 kB
  ├ chunks/1255-1886d13c927fe969.js      46.4 kB
  ├ chunks/4bd1b696-100b9d70ed4e49c1.js  54.2 kB
  └ other shared chunks (total)          2.79 kB

○  (Static)  prerendered as static content
```

#### 5. `python3 scripts/check_naming.py`
```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
```

### Giả định & việc còn lại
- Giả định: không có.
- Việc còn lại: bước QA chụp ảnh giao diện thực tế menu 1280 px và ngăn kéo 360 px trên trình duyệt theo Definition of Done trong `02-stories.md`.
