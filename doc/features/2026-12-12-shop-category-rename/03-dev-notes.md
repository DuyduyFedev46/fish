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
