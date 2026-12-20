# Ghi chú phát triển FE — LD-4, LD-5: Form đặt hàng (SĐT lạ sau điền sẵn, truy cập ô nhớ, hiển thị 360 px)

```mermaid
flowchart TD
  A["Mở trang đặt hàng có người nhận đã lưu"] --> B["Tự điền người gần nhất, bật ô nhớ, hiện dải đã điền"]
  B --> C{"Khách gõ đủ số điện thoại khác?"}
  C -- "Trùng số đang điền" --> D["Giữ nguyên nội dung trên form"]
  C -- "Khớp người đã lưu khác" --> E["Điền người đó, tôn trọng lựa chọn bỏ tick của khách"]
  C -- "Số lạ chưa lưu" --> F{"Khách đã sửa ô nào sau khi điền?"}
  F -- "Chưa sửa" --> G["Xoá tên, địa chỉ, số nhà, ẩn dải đã điền, bỏ tick trừ khi khách tự tick"]
  F -- "Đã sửa" --> D
  B --> H["Bấm Xoá thông tin đã lưu"]
  H --> I["Xoá ngay trên máy, hiện thông báo nổi trên thanh Đặt hàng"]
```

## 1. Phạm vi hiện thực (`LD-4-AC1…AC3`, `LD-5-AC1…AC2`, bất biến 9)

### LD-4 — Xoá thông tin điền sẵn khi gõ đủ SĐT lạ trên form còn nguyên, giữ nguyên bản sửa B1
- `frontend/features/checkout/savedRecipients.ts`:
  - Giữ nguyên hàm `resolvePhoneMatchAutofill` (`savedRecipients.ts:320`) cho tương thích ngược với bản sửa B1 (`ae42382`).
  - Thêm kiểu `PrefilledRecipientSnapshot` (`savedRecipients.ts:337`), hàm so khớp địa chỉ hành chính `isSameAddressSelection` (`savedRecipients.ts:343`), hàm kiểm form còn nguyên như lúc điền sẵn `isPrefilledFormUnmodified` (`savedRecipients.ts:357`) và hàm quyết định thuần `resolvePhoneChangeDecision` (`savedRecipients.ts:395`):
    - SĐT chưa đủ 10 chữ số hợp lệ: trả `{ action: "none" }` (không xoá sớm khi khách đang gõ dở).
    - SĐT đủ 10 chữ số khớp bản lưu trùng `lastAppliedPhone`: trả `{ action: "none" }` (bản sửa B1: không ghi đè nội dung vừa sửa, không tự xoá form của chính người đang điền).
    - SĐT đủ 10 chữ số khớp người đã lưu khác (`B`): trả `{ action: "autofill", recipient, shouldCheckRemember: !userUncheckedRemember }` (`LD-4-AC2`, `RC-1-AC4`).
    - SĐT đủ 10 chữ số không có trong bản lưu: nếu form đang ở trạng thái điền sẵn và chưa bị sửa ô họ tên / địa chỉ hành chính / số nhà thì trả `{ action: "clear_prefilled", shouldCheckRemember: Boolean(userCheckedRememberAfterAutofill) }` (`LD-4-AC1`); ngược lại trả `{ action: "none" }` giữ nguyên nội dung khách đang gõ (`LD-4-AC2`).
- `frontend/features/checkout/components/CheckoutScreen.tsx`:
  - Lưu bản chụp `prefilledSnapshotRef` khi `applySavedRecipient` chạy (cập nhật cả phần `selection` khi `verifySavedRecipientAddress` trả về bất đồng bộ cùng `ticket`), kèm cờ `editedSinceAutofillRef` khi khách sửa họ tên (`onChange`), đổi kiểu/tỉnh/quận/phường (`changeSelection`), sửa số nhà (`onStreet`) hoặc xác nhận tìm địa chỉ (`onMapConfirm`), và cờ `userCheckedRememberAfterAutofillRef` khi khách chủ động tick ô nhớ.
  - Trong `handlePhoneChange` (`CheckoutScreen.tsx:387`), khi `decision.action === "clear_prefilled"` thì gọi `clearPrefilledFields`: huỷ `ticket` kiểm địa giới đang treo, đặt `lastAppliedPhoneRef` và `prefilledSnapshotRef` về `null`, xoá họ tên, địa chỉ hành chính, số nhà, ẩn banner `"Đã điền thông tin lần trước"`, cập nhật ô nhớ theo `decision.shouldCheckRemember` (mặc định bỏ tick, giữ tick nếu khách đã chủ động tự tick, và cho phép khách tự tick lại sau khi xoá).

### LD-5 — Truy cập `aria-describedby` trên `Checkbox` dùng chung, banner 360 px và vị trí `Toast`
- `frontend/components/ui/Checkbox.tsx` (`LD-5-AC1`):
  - Bổ sung prop tuỳ chọn `describedBy?: string` vào `CheckboxProps` (`Checkbox.tsx:17`), ghép `[error ? errorId : null, describedBy?.trim() || null]` thành `aria-describedby` trên `<input type="checkbox">` (`Checkbox.tsx:36-48`), đồng bộ quy ước với `TextField.tsx:34,74`.
  - Các ô tick khác (như `#f-consent` không truyền `describedBy`) giữ nguyên hành vi cũ: không sinh `aria-describedby` khi chưa lỗi, trỏ `f-consent-error` khi có lỗi.
  - Ở `CheckoutScreen.tsx` (`CheckoutScreen.tsx:869`), truyền trực tiếp `describedBy="f-remember-recipient-hint"` vào `<Checkbox id="f-remember-recipient">`, bỏ `useEffect` gán DOM thủ công trước đây.
- `frontend/features/checkout/components/CheckoutScreen.module.css` & `CheckoutScreen.tsx` (`LD-5-AC2`):
  - Bọc `.prefilledBanner` trong `.prefilledBannerContainer` (`container-type: inline-size`) kèm `@container (min-width: 380px)` và fallback `@media (min-width: 560px) and (max-width: 767px), (min-width: 960px)`: ở mọi khung hẹp (360 px, 390 px điện thoại và cột trái hẹp ở 768–959 px), dải điền sẵn xếp 2 dòng gọn và ẩn `.prefilledDot` (`display: none`) để dấu `·` không bao giờ treo cuối dòng; ở khung rộng (≥ 380 px như 1280 px) hiện một hàng kèm dấu `·`.
  - Đo chiều cao thực tế của thanh tóm tắt đơn dính đáy `[data-cart-summary]` qua `ResizeObserver` (`CheckoutScreen.tsx:334-354`), gán biến `--checkout-summary-height` trên `document.body` và đặt `bottom: calc(var(--checkout-summary-height, calc(168px + env(safe-area-inset-bottom))) + var(--space-3))` cho vùng `Toast` trên màn `< 768px` (`CheckoutScreen.module.css:271-275`), đảm bảo `Toast` luôn nổi cách trên thanh tóm tắt / nút `"Đặt hàng"` tối thiểu 12 px kể cả khi có dòng giảm giá hoặc thông báo lỗi.
  - Toàn bộ CSS chỉ dùng token của `DESIGN.md` (0 mã màu hex rời, 0 `transition: all`, tôn trọng `prefers-reduced-motion`).

### Kiểm thử (`LD-4-AC3`, `LD-5-AC1`, `LD-5-AC2`)
- `frontend/scripts/test-saved-recipients.mjs`: nâng từ 72 lên **92/92** kiểm chứng hàm thuần — thêm 16 ca cho `LD-4` (`isSameAddressSelection`, `isPrefilledFormUnmodified`, `resolvePhoneChangeDecision`: form nguyên + SĐT lạ 10 số / `+84`, tự tick ô nhớ sau khi điền, gõ dở 9 số, gõ lại cùng SĐT A, sửa tên/số nhà/phường rồi gõ SĐT lạ, form trống chưa điền sẵn, gõ SĐT của B) và 4 ca render tĩnh `Checkbox` kiểm `aria-describedby` cho `LD-5-AC1`. Dữ liệu 100% giả.
- `frontend/e2e/shop_saved_recipients.py`: bổ sung các ca kiểm trên trình duyệt ở cả 360 px và 1280 px cho `LD-4-AC1` (gõ dở 9 số chưa xoá, đủ 10 số SĐT lạ xoá tên/địa chỉ/số nhà/banner/bỏ tick, tôn trọng khách tự tick), `LD-4-AC2` (đã sửa tên + SĐT lạ giữ nguyên, gõ SĐT người B điền B), `LD-5-AC1` (`#f-remember-recipient` luôn có `aria-describedby`, `#f-consent` chỉ có khi báo lỗi) và `LD-5-AC2` (kiểm khung `Toast` không chồng lên nút `"Đặt hàng"` ở cả 360 px lẫn 1280 px). Chỉ dùng dữ liệu giả, không chạy trên cổng cố định `8000/3000/3100`.

## 2. API / hàm trong repo và thư viện đã dùng (`file:line`)

- `normalizeVnPhone`, `validName`, `validPhone`, `validStreet`, `INITIAL_SELECTION`, `STREET_MAX`, `selectScheme`, `selectProvince`, `selectDistrict`, `selectWard`, `validateForm`, `errorSummary`, `mapServerFields` — `frontend/features/checkout/formRules.ts:9-125`
- `Checkbox`, `CheckboxProps` — `frontend/components/ui/Checkbox.tsx:7-60` (tham chiếu quy ước `describedBy` của `frontend/components/ui/TextField.tsx:34,74`)
- `Banner` — `frontend/components/ui/Banner.tsx:26-54`
- `ToastProvider`, `useToast` (vùng `div[role="status"][aria-live="polite"]` trực thuộc `body` qua `frontend/app/layout.tsx:66`) — `frontend/components/ui/Toast.tsx:39-123` và `frontend/components/ui/Toast.module.css:2-25,89-101`
- `CartSummary` (`data-cart-summary=""`) — `frontend/components/cart/CartSummary.tsx:87` và `frontend/components/cart/CartSummary.module.css:1-12`
- `focusSoon` — `frontend/components/ui/focusSoon.ts:4`
- `getAdministrativeUnits`, `createOrder`, `startCheckoutSession`, `checkVoucher`, `getCatalog` — `frontend/lib/api.ts:93-222`
- `React.createElement` (`react`), `renderToStaticMarkup` (`react-dom/server`), `ts.transpileModule` (`typescript`) — `frontend/package.json:13-21` (dùng trong `frontend/scripts/test-saved-recipients.mjs:9,785-797`)

## 3. Kết quả cổng kiểm chứng

- `cd frontend && npm ci`: sạch, `added 92 packages, and audited 93 packages`, `found 0 vulnerabilities`.
- `cd frontend && node scripts/test-saved-recipients.mjs`: `test-saved-recipients: 92/92 đạt` (exit 0).
- `cd frontend && npx tsc --noEmit`: sạch (exit 0).
- `cd frontend && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build`: xuất tĩnh 13/13 route thành công (exit 0); `node scripts/check-no-mock.mjs` xanh.
- `python3 -m py_compile frontend/e2e/shop_saved_recipients.py`: sạch (exit 0).
- `python3 scripts/check_naming.py`: `check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.` (exit 0).

## 4. Việc còn lại

- Chạy bộ e2e trình duyệt trên cổng cố định `8000/3000/3100` (`run_shop_e2e.py` và `shop_saved_recipients.py`): dành cho bước điều phối viên / QA theo quy định cổng cố định trong spec.
