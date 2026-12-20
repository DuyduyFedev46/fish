# Ghi chú triển khai FE — ERP ẩn "AI của tôi" khi bật AI (LD-3)

```mermaid
flowchart TD
  A["Người dùng mở menu tài khoản hoặc trang Tài khoản"] --> B{"Giao diện AI đang bật?"}
  B -- "không" --> C["Ẩn mục AI của tôi"]
  B -- "có" --> D{"Mục nằm trong danh sách menu gọn?"}
  D -- "không" --> C
  D -- "có" --> E{"Vai trò có quyền xem?"}
  E -- "không" --> C
  E -- "có" --> F["Hiện mục AI của tôi"]
  G["Người dùng gõ thẳng địa chỉ cài đặt AI"] --> H{"Giao diện AI bật và vai trò có quyền?"}
  H -- "có" --> I["Mở trang cài đặt AI như cũ"]
  H -- "không" --> J["Chặn theo quyền hoặc báo không tìm thấy"]
```

## FE (`LD-3` — Ẩn "AI của tôi" ở menu avatar và trang Tài khoản khi mục `ai-settings` đang tạm ẩn)

**Lệch thiết kế:** không có.

### Đã thực hiện
1. **Hàm kiểm tra danh sách menu gọn (`erp-console/shared/lib/nav.ts`)**:
   - Thêm hàm `isNavActive(key: ViewKey): boolean` kiểm tra `ACTIVE_NAV_KEYS.has(key)` và dùng lại trong `visibleNav()`.
   - Giữ nguyên `canView()` để khi bật giao diện AI, người có quyền gõ thẳng `/ai/settings/` vẫn mở được màn cài đặt AI như trước (`LD-3-AC1`, `EM-1-AC4`).
   - Cập nhật chú thích của `ACTIVE_NAV_KEYS`: khi cần bật lại `"ai-settings"`, chỉ cần thêm khoá vào một danh sách hằng số duy nhất này (`EM-1-AC5`).
2. **Menu avatar trên khung console (`erp-console/shared/ui/shell/Shell.tsx`)**:
   - Tại `aiSettingsHref`, thêm điều kiện `isNavActive("ai-settings")`: `aiVisible(viewer) && isNavActive("ai-settings") && canView(viewer, "ai-settings") ? AI_SETTINGS_HREF : undefined`.
   - Giữ `aiVisible(viewer)` đứng đầu biểu thức `&&` để bundler tiếp tục gấp hằng khi cờ build AI tắt (`check-ai-chunks.mjs` xanh).
3. **Trang Tài khoản (`erp-console/features/auth/components/AccountScreen.tsx`)**:
   - Tại biến `aiSettings`, đổi từ `canView(me, "ai-settings")` sang `aiVisible(me) && isNavActive("ai-settings") && canView(me, "ai-settings")` để ẩn dòng `"AI của tôi · Mở cài đặt AI"` khi `ai-settings` không nằm trong `ACTIVE_NAV_KEYS`.
4. **Kiểm thử đơn vị (`LD-3-AC2`)**:
   - `erp-console/shared/lib/nav.test.ts`: bổ sung kiểm tra `isNavActive` trả `true` cho 16 khoá thuộc `ACTIVE_NAV_KEYS` và `false` cho 14 khoá tạm ẩn (gồm `ai-settings`).
   - `erp-console/shared/ui/shell/Shell.test.ts`: kiểm tra `Shell` ẩn/hiện `aiSettingsHref` trên menu avatar theo đủ tổ hợp bật/tắt cờ build `NEXT_PUBLIC_AI_FEATURES`, bật/tắt `ai_features_enabled` từ máy chủ, có/không có `ai-settings` trong `ACTIVE_NAV_KEYS`, phân quyền các vai (`owner`, `manager`, `warehouse_staff`, `delivery_staff`) và tiêu đề khi gõ thẳng `/ai/settings/`.
   - `erp-console/features/auth/components/AccountScreen.test.ts`: kiểm tra `AccountScreen` ẩn/hiện dòng `data-row="ai"` (`"AI của tôi · Mở cài đặt AI"`) theo đủ tổ hợp bật/tắt AI, có/không có `ai-settings` trong `ACTIVE_NAV_KEYS` và từng vai, đồng thời xác nhận `canView` không đổi.

### File đã sửa & tạo mới
- Sửa:
  - `erp-console/shared/lib/nav.ts`
  - `erp-console/shared/ui/shell/Shell.tsx`
  - `erp-console/features/auth/components/AccountScreen.tsx`
  - `erp-console/shared/lib/nav.test.ts`
- Mới:
  - `erp-console/shared/ui/shell/Shell.test.ts`
  - `erp-console/features/auth/components/AccountScreen.test.ts`
  - `doc/features/2026-12-20-low-debt-cleanup/03-dev-notes-erp.md`

### API ngoài đã dùng (đối chiếu file nguồn)
- `Set`, `ReadonlySet`, `Set.prototype.add`, `Set.prototype.delete`, `Set.prototype.has`: `erp-console/node_modules/typescript/lib/lib.es2015.collection.d.ts:89,93,100,108,121,123`
- `createElement` (`react`): `erp-console/node_modules/@types/react/index.d.ts:529`
- `renderToStaticMarkup` (`react-dom/server`): `erp-console/node_modules/@types/react-dom/server.d.ts:92`
- `afterEach`, `describe`, `expect`, `it`, `vi` (`vi.mock`, `vi.stubEnv`, `vi.unstubAllEnvs`, `vi.resetModules`) (`vitest`): `erp-console/node_modules/vitest/dist/index.d.ts:3,645,809,817,824,1074`

### Cổng kiểm chứng (20 dòng cuối mỗi lệnh)

#### 1. `cd erp-console && npm ci`
```text
added 204 packages, and audited 205 packages in 3s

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
 ✓ features/ai/settings/settingsPayload.test.ts (27 tests) 8110ms
   ✓ SR-AIS-02: limits phẳng (5)
     ✓ BE trả limits phẳng {kg, vnd} (chuỗi); ô hiện đúng giá trị của người dùng 454ms
     ✓ lưu qua API với kg để trống: 200, ngưỡng kg biến mất, vnd giữ 515ms
     ✓ BE từ chối chuỗi rỗng ở ngưỡng (mock giống BE: số không hợp lệ -> 400) 509ms
   ✓ SR-AIS-03: lưu không làm mất cấu hình nhóm (6)
     ✓ nền: nhóm Thu mua OFF làm mọi lệnh của nhóm OFF 758ms
     ✓ đổi 1 lệnh rồi lưu bằng buildMyConfigPayload: mọi lệnh khác giữ nguyên mức, nhóm vẫn OFF 1261ms
     ✓ không đổi gì rồi lưu: không lệnh nào đổi mức (đặc biệt không OFF -> C/A) 1263ms
     ✓ ghi lại đủ cả nhóm chưa cấu hình: giá trị gửi bằng đúng giá trị mặc định nên mức không đổi 758ms
     ✓ tái hiện lỗi cũ: lưu KHÔNG kèm groups thì BE đặt lại group_levels = {} và lệnh OFF thành C 1265ms
   ✓ B1: ô ngưỡng theo cờ supports_limits, không theo việc limits đang có khoá (5)
     ✓ xoá cả hai ô rồi lưu qua mock: BE trả limits null nhưng supports_limits vẫn true nên ô còn nhập lại 512ms
   ✓ B2: thông báo lỗi lưu nêu rõ lệnh nào (5)
     ✓ qua mock thật: lệnh ngoài quyền gửi lên -> 400 BR-AI-19, thông báo nêu id lệnh sai (mock trải errors như BE) 508ms

 Test Files  123 passed (123)
      Tests  1412 passed (1412)
   Start at  22:16:48
   Duration  8.33s (tests 62%, transform 22%, import 14%, worker 2%)
```

#### 4. `cd erp-console && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build`
```text
├ ○ /purchasing/new                      12.9 kB         137 kB
├ ○ /reports                             11.7 kB         132 kB
├ ○ /returns                             2.73 kB         138 kB
├ ○ /returns/detail                      7.11 kB         149 kB
├ ○ /set-password                        2.84 kB         116 kB
├ ○ /staff                               8.96 kB         143 kB
├ ○ /staff/detail                        7.09 kB         148 kB
├ ○ /stocktake                           9.61 kB         130 kB
├ ○ /stocktake/detail                    9.81 kB         146 kB
├ ○ /stocktake/edit                        142 B         131 kB
├ ○ /stocktake/new                         144 B         131 kB
├ ○ /suppliers                           9.68 kB         135 kB
├ ○ /suppliers/detail                    5.29 kB         150 kB
├ ○ /vouchers                            6.77 kB         147 kB
├ ○ /vouchers/edit                         205 B         148 kB
└ ○ /vouchers/new                          205 B         148 kB
+ First Load JS shared by all             103 kB
  ├ chunks/1255-1886d13c927fe969.js      46.4 kB
  ├ chunks/4bd1b696-100b9d70ed4e49c1.js  54.2 kB
  └ other shared chunks (total)          2.78 kB

○  (Static)  prerendered as static content
```

#### 5. `cd erp-console && NEXT_PUBLIC_AI_FEATURES=1 NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build`
```text
├ ○ /purchasing/new                      12.9 kB         136 kB
├ ○ /reports                             11.7 kB         132 kB
├ ○ /returns                             2.73 kB         138 kB
├ ○ /returns/detail                      7.11 kB         149 kB
├ ○ /set-password                        2.84 kB         116 kB
├ ○ /staff                               8.96 kB         143 kB
├ ○ /staff/detail                        7.09 kB         148 kB
├ ○ /stocktake                           9.61 kB         129 kB
├ ○ /stocktake/detail                    9.81 kB         146 kB
├ ○ /stocktake/edit                        142 B         131 kB
├ ○ /stocktake/new                         144 B         131 kB
├ ○ /suppliers                           9.68 kB         135 kB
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

#### 6. `python3 scripts/check_naming.py`
```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
```

### Giả định & việc còn lại
- Giả định: không có.
- Việc còn lại: QA kiểm tra trên bản build bật cờ AI (`NEXT_PUBLIC_AI_FEATURES=1`) để xác nhận menu avatar và trang Tài khoản không còn hiện "AI của tôi" trong khi gõ thẳng `/ai/settings/` vẫn mở được.
