# Ghi chú triển khai — Đổi tên và chia lại danh mục Shop

```mermaid
flowchart TD
  A["Nhận đặc tả từng lô đã duyệt"] --> B["Viết kiểm thử đỏ trước theo tiêu chí nghiệm thu"]
  B --> C["Hiện thực mã nguồn và dữ liệu mẫu đúng hợp đồng"]
  C --> D{"Cổng kiểm chứng tự động đạt?"}
  D -- "chưa" --> C
  D -- "đạt" --> E["Ghi ghi chú triển khai và lưu nhánh lô"]
  E --> F["Điều phối viên gộp nhánh, kiểm chứng lại và chuyển kiểm thử"]
```

---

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
