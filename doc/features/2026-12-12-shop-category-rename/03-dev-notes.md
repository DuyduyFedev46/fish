# Ghi chú phát triển — Đổi tên và chia lại danh mục Shop (Hot deal, Tươi sống, Cấp đông, Ngâm tương)

```mermaid
flowchart TD
  A["Tài liệu thiết kế và giao việc đã chốt"] --> B["Các lô máy chủ và giao diện làm song song trên nhánh riêng"]
  B --> C["Chạy đủ cổng kiểm chứng và kiểm tên định danh"]
  C --> D["Điều phối viên gộp nhánh, chạy lại kiểm chứng và soát chỗ nhạy cảm"]
  D --> E{"QA kiểm thật, đạt?"}
  E -- "chưa" --> B
  E -- "đạt" --> F["Đưa lên môi trường chạy thử cho anh kiểm"]
  F --> G{"Duy duyệt lên thật?"}
  G -- "duyệt" --> H["Đưa lên môi trường thật"]
```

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
