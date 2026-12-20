# Ghi chú phát triển FE — RC-1: Nhớ thông tin người nhận trên máy khách

```mermaid
flowchart TD
  A["Mở trang đặt hàng"] --> B{"Trên máy có bản lưu hợp lệ?"}
  B -- "Không hoặc bản hỏng, cũ" --> C["Xoá bản hỏng nếu có, form để trống, ô nhớ chưa tick"]
  B -- "Có" --> D["Điền người gần nhất, bật ô nhớ, hiện dải Đã điền thông tin lần trước"]
  D --> E{"Mã tỉnh hoặc phường còn trong danh mục?"}
  E -- "Còn đủ" --> F["Điền cả kiểu địa chỉ, tỉnh, quận nếu có, phường và số nhà"]
  E -- "Không còn" --> G["Chỉ điền họ tên, số điện thoại và số nhà"]
  F --> H{"Khách thao tác tiếp?"}
  G --> H
  C --> H
  H -- "Gõ đủ 10 số khớp người đã lưu khác" --> D
  H -- "Bấm Xoá thông tin đã lưu" --> I["Xoá ngay khoá trên máy, làm trống form, hiện thông báo đã xoá"]
  H -- "Bấm Đặt hàng và tạo đơn thành công" --> K{"Ô nhớ đang tick?"}
  K -- "Đang tick" --> L["Lưu hoặc cập nhật lên đầu danh sách, giữ tối đa 3 người"]
  K -- "Bỏ tick" --> M["Xoá bản lưu của số điện thoại đó"]
```

## 1. Phạm vi đã hiện thực (FE — `RC-1`, AC1…AC10 + điều kiện pháp lý `05-phap-ly.md` mục 2)

- **[savedRecipients.ts](file:///Users/dangthiduyen/orca/workspaces/loc/claude-remember-customer-fe/frontend/features/checkout/savedRecipients.ts)** (mới):
  - Quản lý duy nhất khoá `localStorage` `shop_saved_recipients_v1` dạng `{ version: 1, recipients: [...] }`, tối đa 3 người nhận.
  - Mỗi bản lưu gồm đúng 9 trường: `name`, `phone` (chuẩn hoá bằng `normalizeVnPhone`), `scheme`, `provinceCode`, `districtCode`, `wardCode`, `street`, `savedAt` (ISO UTC), `consentVersion` (`"2026-12-20"`). Không lưu mã đơn, giỏ, mã giảm giá, toạ độ hay ghi chú.
  - Hằng số câu chữ gom một chỗ tại `REMEMBER_RECIPIENT_COPY` (nhãn ô tick, dòng giải thích pháp lý bên dưới, câu banner điền sẵn, nhãn nút xoá, câu Toast khi xoá). Mặc định `REMEMBER_RECIPIENT_DEFAULT = false`.
  - Mọi thao tác đọc/ghi/xoá bọc `try/catch`; dữ liệu sai JSON, sai `version`, dư trường lạ hoặc thiếu trường bắt buộc bị xoá ngay và trả `[]`. Bản lưu có `consentVersion` khác hằng hiện hành bị loại bỏ ngay khi đọc.
  - Hàm `findSavedRecipientByPhone`: chỉ khớp khi gõ đủ 10 chữ số hợp lệ sau chuẩn hoá, không gợi ý theo vài số đầu.
  - Hàm `verifySavedRecipientAddress`: kiểm tuần tự `province` → `[district]` → `ward` qua `getAdministrativeUnits` để không phát sinh HTTP 400 khi mã cha đã bị gỡ khỏi danh mục; mã không còn thì trả `null` để form chỉ điền tên, SĐT và số nhà.
- **[CheckoutScreen.tsx](file:///Users/dangthiduyen/orca/workspaces/loc/claude-remember-customer-fe/frontend/features/checkout/components/CheckoutScreen.tsx)** & **[CheckoutScreen.module.css](file:///Users/dangthiduyen/orca/workspaces/loc/claude-remember-customer-fe/frontend/features/checkout/components/CheckoutScreen.module.css)**:
  - Cập nhật chú thích đầu file nêu rõ ngoại lệ lưu cục bộ khi có đồng ý của khách (quyết định 2026-12-20).
  - Thêm khối `<section>` tách riêng cho ô tick `#f-remember-recipient` kèm dòng giải thích pháp lý `#f-remember-recipient-hint`, đặt ngay dưới khối người nhận & địa chỉ giao hàng và tách khỏi ô đồng ý chính sách đặt hàng (`#f-consent`) bởi khối phương thức thanh toán. Không tick không sinh lỗi, không chặn nút "Đặt hàng", không vào khối "Còn N chỗ cần sửa".
  - Tự điền người nhận gần nhất khi mở form (chỉ bật ô tick khi đọc được bản lưu hợp lệ); đổi người nhận khi khách gõ đủ SĐT khớp bản lưu khác; hiện banner `Đã điền thông tin lần trước · Xoá thông tin đã lưu` (vùng chạm nút xoá ≥ 44 px) và hiện `Toast` `"Đã xoá thông tin đã lưu trên máy này"` khi xoá.
  - Chỉ ghi `saveRecipient` sau khi `createOrder` thành công; nếu khách bỏ tick và `createOrder` thành công thì gọi `removeSavedRecipientByPhone` xoá bản lưu của SĐT đó. Đơn lỗi hoặc hết hàng không ghi.
  - Toàn bộ màu sắc, khoảng cách, bo góc, thời lượng dùng biến CSS từ `DESIGN.md` (0 mã màu hex rời, 0 `transition: all`).
- **[README.md](file:///Users/dangthiduyen/orca/workspaces/loc/claude-remember-customer-fe/frontend/features/checkout/README.md)**: cập nhật danh sách tệp và mục Quy tắc dữ liệu cá nhân cho ngoại lệ có đồng ý của `RC-1`.
- **Kiểm thử**:
  - **[test-saved-recipients.mjs](file:///Users/dangthiduyen/orca/workspaces/loc/claude-remember-customer-fe/frontend/scripts/test-saved-recipients.mjs)** (mới): 67 kiểm chứng hàm thuần (hằng số câu chữ, chuẩn hoá SĐT, cập nhật trùng SĐT, giới hạn 3 người, khớp đủ 10 số, xoá theo SĐT, xoá toàn bộ, lọc `consentVersion`, 10 dạng dữ liệu hỏng, storage ném `SecurityError`, kiểm mã tỉnh/quận/phường còn hay mất).
  - **[shop_saved_recipients.py](file:///Users/dangthiduyen/orca/workspaces/loc/claude-remember-customer-fe/frontend/e2e/shop_saved_recipients.py)** (mới): kịch bản Playwright kiểm trọn luồng đặt 2+ lần bằng dữ liệu giả ở 360 px và 1280 px với API giả lập (tự phục vụ `frontend/out` trên cổng ngẫu nhiên `127.0.0.1:0`, không đụng cổng cố định 8000/3000/3100), chụp ảnh `shots/rc1-prefilled-{360,1280}.png` và `shots/rc1-after-clear-{360,1280}.png`.

## 2. Hàm API / tiện ích trong repo đã dùng

- `normalizeVnPhone`, `validName`, `validPhone`, `validStreet`, `INITIAL_SELECTION`, `STREET_MAX` tại `frontend/features/checkout/formRules.ts:9-55`
- `getAdministrativeUnits`, `createOrder`, `startCheckoutSession`, `checkVoucher`, `getCatalog` tại `frontend/lib/api.ts:93-222`
- `Checkbox` tại `frontend/components/ui/Checkbox.tsx:23`
- `Banner` tại `frontend/components/ui/Banner.tsx:26`
- `useToast` tại `frontend/components/ui/Toast.tsx:119`
- `focusSoon` tại `frontend/components/ui/focusSoon.ts:4`

## 3. Sửa phản hồi QA lần 1 (`04-qa-report.md` — B1, Quan sát 2, Quan sát 4)

- **B1 (chặn — sửa lại chính SĐT đang điền làm mất họ tên/địa chỉ vừa sửa và tự tick lại ô nhớ):**
  - Thêm hàm thuần `resolvePhoneMatchAutofill` trong `savedRecipients.ts` cùng hai ref `lastAppliedPhoneRef` và `userUncheckedRememberRef` trong `CheckoutScreen.tsx`.
  - `handlePhoneChange` chỉ điền lại khi SĐT chuẩn hoá vừa gõ khớp một bản lưu **khác** SĐT của bản lưu vừa áp dụng gần nhất (`lastAppliedPhoneRef`). Xoá rồi gõ lại đúng SĐT đang điền giữ nguyên toàn bộ họ tên, tỉnh/quận/phường và số nhà khách vừa sửa.
  - Khi khách chủ động bỏ tick ô nhớ trong phiên mở form (`userUncheckedRememberRef = true`), mọi lần điền tự động sau đó trong cùng lần mở form không tự bật lại ô tick.
  - Bổ sung 5 ca unit test trong `test-saved-recipients.mjs` (tổng 72 ca) và 4 ca e2e tái hiện trực tiếp B1 (cả nhánh giữ tick, nhánh bỏ tick và nhánh đổi sang SĐT bản lưu khác sau khi bỏ tick) ở 360 px + 1280 px trong `shop_saved_recipients.py`.
- **Quan sát 2 (Low — `aria-describedby`):** gắn `aria-describedby="f-remember-recipient-hint"` cho `#f-remember-recipient` bằng `useEffect` ngay trong `CheckoutScreen.tsx` (không đụng `Checkbox.tsx` dùng chung).
- **Quan sát 4 (Low — dấu `·` treo ở 360 px & Toast che nút Đặt hàng):**
  - Ở màn hẹp (`< 560 px`), `.prefilledBanner` xếp gọn 2 dòng và ẩn `.prefilledDot` (`display: none`) để không còn dấu `·` treo cuối dòng 1; từ `560 px` trở lên hiện lại một dòng có dấu `·`.
  - Đẩy vùng Toast nổi phía trên thanh tóm tắt dính đáy khi đang ở màn đặt hàng (`:global(body):has(.layout)` với `bottom: calc(168px + env(safe-area-inset-bottom))` ở `< 768 px`) ngay trong `CheckoutScreen.module.css`, không che nút "Đặt hàng".

## 4. Lệch contract / việc còn lại ngoài phạm vi lượt này

- Không có lệch contract API (tính năng hoàn toàn ở trình duyệt khách, không thêm/sửa endpoint).
- `RC-1-AC11` (cập nhật đoạn thông báo nhớ trên máy vào trang Chính sách quyền riêng tư trên CMS): theo spec không làm ở lượt FE này (xử lý theo memo `legal-vn` ở lô nội dung/CMS).
- Chạy e2e tích hợp trên bộ cổng cố định `8000/3000/3100` (`run_shop_e2e.py --suite general_rules --suite full_flow`): dành cho bước điều phối viên / QA theo quy định cổng cố định.

## 5. RC-1-AC11 — Cập nhật mục 5 trang Quyền riêng tư trong nguồn nạp CMS (`mkt-brand`)

- `backend/apps/content/management/shop_content/pages.json` (`slug: quyen-rieng-tu`): thay 2 phần tử của mục `## 5. Lưu trên trình duyệt của bạn` bằng nguyên văn 5 dòng Duy đã duyệt ngày 20/12 (`05-phap-ly.md` §4, dòng 120–124) — nêu rõ cờ gợi ý cài app, nhớ thông tin người nhận khi khách tick (tối đa 3 người, xoá được ngay), cam kết khi đặt hộ người khác và không dùng cookie quảng cáo/theo dõi hành vi.
- `backend/apps/content/tests/test_load_shop_content.py`: thêm ca kiểm `test_privacy_policy_section_5_covers_remembered_recipient_and_app_install_prompt` trong `LoadShopContentPolicyTextTests` xác minh nội dung mới sau `load_shop_content` và không còn đoạn cũ phủ nhận lưu họ tên/SĐT/địa chỉ.
- Việc chạy lệnh nạp CMS (`load_shop_content`) lên staging/production do điều phối viên thực hiện trước khi `RC-1` lên production.
- Kiểm chứng: `json.load` (`JSON_OK`), `collectstatic --noinput` (exit 0), `manage.py test apps.content --parallel 1` (`Ran 222 tests in 21.659s — OK`), `makemigrations --check --dry-run` (`No changes detected`), `check_naming.py` (`OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới`).
