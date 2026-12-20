# Đổi tên và chia lại danh mục Shop (Hot deal, Tươi sống, Cấp đông, Ngâm tương) — User stories

```mermaid
flowchart TD
  A["Lộc dựng cây mục trong ERP"] --> B["Khách bấm mục cha thấy cả mục con"]
  A --> C["ERP nhắc khi gắn món vào mục cha"]
  B --> D["Combo chỉ lọc theo mục Combo"]
  A --> E["Lộc đặt giá khuyến mãi có hạn"]
  E --> F["Chỉ người xem được giá vốn thấy cảnh báo bán lỗ"]
  E --> G["Shop có mục Hot deal, giá gạch, phần trăm giảm, ngày kết thúc"]
  G --> H["Giỏ và đơn dùng giá khuyến mãi, báo khi giá đổi"]
  H --> I["Mã giảm giá cộng được, tổng giảm không quá nửa giá"]
  D --> J["Hũ ngâm tương bán theo hũ"]
  J --> K["Món ngâm tương ở trạng thái Sắp có"]
  B --> L["Sửa chữ cấp đông trên web"]
  I --> M["Dựng cây, chuyển món trên staging"]
  K --> M
  L --> M
  C --> M
  F --> M
  M --> N{"Duy duyệt story?"}
  N -- "duyệt" --> O["Tech Lead sửa thiết kế, giao lô"]
  M --> P{"Duy duyệt lên thật?"}
  P -- "duyệt" --> Q["Làm lại cây và món trên production"]
```

> PO · 2026-12-20 (viết lại toàn bộ bản 12/12) · Nguồn: `01-analysis.md` **ĐÃ DUYỆT** (mục "Duy chốt 20/12"), `05-phap-ly.md`
> (`legal-vn` 20/12), `doc/decisions.md` mục 2026-12-20 · Trạng thái: **ĐÃ DUYỆT** (Duy 20/12 tối: "đêm nay anh duyệt hết"; 3 câu 🟡 lấy theo PO đề xuất)

## Đổi gì so với bản 12/12

| Bản 12/12 | Bản này | Lý do |
|---|---|---|
| S3, S4: Hot deal là **nhãn bật tay**, không đổi giá, không gạch giá | **Bỏ hẳn.** Thay bằng CR-5…CR-9: giá khuyến mãi có hạn (PA-A), Hot deal tự gom, giá gạch, % giảm, trần tổng | Lộc chọn giảm giá thật; Duy chốt N3, N4 |
| Không có field `is_hot_deal`, `hot_deal_until` trên `Item` | Không thêm hai field này | 01-analysis mục 7.1 |
| S2-AC5: "Ngâm tương" rỗng thì ẩn | Ngâm tương có món ở trạng thái **"Sắp có"** (CR-11) | Duy chốt N6 |
| S5: Combo lọc theo nhóm là giả định | CR-4: đã chốt, có thêm ca hũ ngâm tương không lọt vào Combo | Duy chốt N7 |
| S7: chặn production chờ Lộc chốt tên "Tươi sống" | CR-13: tên đã chốt; cá hồi Na Uy vào **"Cấp đông"** | Duy chốt N1, Q-L1 |
| Chưa có | CR-10 đơn vị "hũ", CR-12 chữ công khai "cấp đông" | Duy chốt N5, N2 |

Mã story cũ S1…S7 **không dùng nữa**. Bảng đối chiếu cho `02b`/`02c`: S1 → CR-1 · S2 → CR-2 · S5 → CR-4 · S6 → CR-3 · S7 → CR-13 ·
S3, S4 → bỏ.

## Mục tiêu & thước đo

**Vì sao:** Lộc muốn Shop chia mục theo cách vựa bán (**Hot deal · Tươi sống · Cấp đông · Ngâm tương**, trong Tươi sống là
**Combo · Cá · Hải sản**), mỗi ngày tự ghim vài món giảm giá thật cho khách săn, và đưa hũ ngâm tương tự làm lên web, tự làm
trong ERP, không nhờ IT (BR-DM-34, 37, 38, nhãn (L)).

**Đo thành công:**
- Shop staging rồi production hiện đúng thứ tự mục BR-DM-34 sau khi Lộc dựng xong, **không sửa code, không deploy thêm** để đổi
  tên, thứ tự, nhóm của món.
- Lộc đặt được một kỳ khuyến mãi trong ERP mà không cần IT; trong kỳ, giá món giống nhau ở 5 chỗ: thẻ món mục Hot deal, thẻ món
  nhóm gốc, trang món, giỏ, dòng đơn (test e2e kiểm cả 5).
- Lãi lỗ theo lô của đơn bán theo khuyến mãi tính đúng `qty × giá khuyến mãi` (test BE), báo cáo kỳ đã qua không đổi số.
- 0 khoá giá vốn, mã lô, ngày nhập, hạn dùng, số kg tồn trong phản hồi API Shop (test liệt kê đúng tập khoá).
- 0 đơn tạo được cho món "Sắp có" (test gọi thẳng API).

## Phạm vi

**Trong:** cây nhóm 2 cấp có thứ tự và câu mô tả mục; Shop bấm cha thấy con; Combo lọc theo nhóm; ERP nhắc gắn món vào nhóm cha;
kỳ giá khuyến mãi (đặt, lên lịch, sửa có lợi cho khách, kết thúc sớm, lịch sử, AuditLog); cảnh báo dưới giá vốn theo `view_cost`;
nhắc khi giảm > 50%; giá bán hôm nay dùng chung Shop và đơn; mục Hot deal tự gom; giá gạch tự lấy; % giảm; ngày kết thúc; báo
"giá đã đổi" lúc đặt; dòng đơn chụp giá niêm yết; mã giảm giá trên giá khuyến mãi với trần tổng 50%; đơn vị hiển thị "hũ" cho
combo; trạng thái "Sắp có"; sửa chữ công khai "cấp đông"; mục "Hot deal" trong Chính sách thanh toán; dựng dữ liệu staging rồi
production.

**Ngoài (01-analysis mục 9):** quy trình chế biến (nguyên liệu → thành phẩm); khuyến mãi tự động theo lô cận hạn, tồn; khuyến mãi
theo giờ, đồng hồ đếm ngược; mua 2 tặng 1; cột giá khuyến mãi trong file Excel hàng bán; xoá, gộp nhóm cũ; `TEST-5K`; ô "Báo tôi
khi có hàng" (thu SĐT, cần lô riêng); thủ tục an toàn thực phẩm, tự công bố, nhãn hũ (việc của Lộc).

## Definition of Done (chung, không lặp trong từng story)

- Test BE xanh (`Ran N tests … OK`, `makemigrations --check` sạch); migration chỉ thêm, có mặc định; không data migration chứa tên
  nhóm hay mã món.
- `frontend` và `erp-console`: `npm ci` sạch, `tsc`, build sạch; mock FE (`frontend/features/*/mock.ts`) và e2e
  (`frontend/e2e/run_shop_e2e.py`) cập nhật cùng lô, không để e2e đỏ.
- QA report APPROVED. AC đánh dấu **📷** cần Playwright hoặc ảnh **360 px + 1280 px**; mọi AC nghiệp vụ có ca ngoài đường thuận
  (đã viết sẵn trong bảng).
- Không rò giá vốn (bất biến 1): test bằng token từng Group. Không rò dữ liệu cá nhân khách (bất biến 9): đợt này không đọc hay
  ghi tên, SĐT, địa chỉ; test, ảnh, doc chỉ dùng dữ liệu giả.
- `check_naming.py` sạch (định danh tiếng Anh: `promotion`, `sale_price`, `list_price`, `coming_soon`… Tech Lead chốt ở 02b).
- Giờ: ngày khuyến mãi tính theo giờ Việt Nam (`today_in_vietnam()`), DB lưu UTC; tiền là số nguyên đồng.
- Đề xuất cập nhật `doc/business-process-spec.md` với BR-DM-34…44 và sửa BR-DM-01 (BR-DM-43): **hỏi Duy trước khi ghi**.

## Luật chốt áp vào story (đọc trước khi làm)

| # | Chốt | Nguồn |
|---|---|---|
| L1 | Hot deal là **mục ảo**, không phải nhóm: gom mọi món đang bán có kỳ khuyến mãi hiệu lực hôm nay; luôn đứng đầu khi có món | BR-DM-34, 38 |
| L2 | Kỳ khuyến mãi theo **ngày giờ VN**: hiệu lực từ 00:00 "từ ngày" tới **23:59** "tới ngày"; "tới ngày" **bắt buộc** | N8, 05-phap-ly §1.5 |
| L3 | Giảm > 50% giá niêm yết: ERP **nhắc, không chặn** (Duy chốt N10/Q-L3, thay chữ "không quá 50%" ở BR-DM-39) | Duy chốt 20/12 |
| L4 | **Giá gạch** = giá niêm yết hiệu lực ngày ngay trước "từ ngày", hệ thống tự lấy, không nhập tay; chỉ hiện khi trong **7 ngày liền** ngay trước "từ ngày" món đã bán đúng giá đó (giá niêm yết không đổi, không có kỳ khuyến mãi nào khác). Không đủ điều kiện → nhãn "Hot deal", giá hiện tại, ngày kết thúc, **không gạch, không %** | Q-L4, 05-phap-ly §1.4, §1.5 |
| L5 | % giảm = (giá gạch − giá khuyến mãi) / giá gạch, **làm tròn xuống** số nguyên | BR-DM-38 |
| L6 | Mã giảm giá dùng được cùng khuyến mãi; **tổng giảm của đơn ≤ 50% tiền hàng tính theo giá niêm yết**, phần vượt cắt vào mã/PricingRule; trần 50% riêng của mã giữ | N3, Q-L2, BR-DM-40, 21 |
| L7 | Kết thúc sớm: được; ERP **bắt chọn lý do** ("Hết hàng" hoặc "Lý do khác" + ghi chú), ghi AuditLog | 05-phap-ly §1.5, BR-DM-44 |
| L8 | Món "Sắp có": không giá, không nút giỏ, không chọn số lượng, không đặt trước, **server chặn tạo đơn**; không câu công dụng, không thu SĐT | N6, 05-phap-ly §3.4 |
| L9 | Không dùng chữ "rẻ nhất", "giá sốc nhất thị trường", "giá gốc", "xả kho", "cận hạn" ở bất kỳ chữ công khai nào của đợt này | 05-phap-ly §1.5 |

---

## CR-1 — Lộc dựng cây danh mục hai cấp, có thứ tự và câu mô tả mục, trong ERP · Must · BE+FE

**Là** Chủ (Lộc), **tôi muốn** tạo mục cha, mục con, đặt thứ tự hiển thị và một câu mô tả ngắn cho mục, **để** tự chia danh mục
Shop theo cách vựa bán mà không nhờ IT.

Bối cảnh: UC-1. `ItemGroup` đã có `parent`, `slug` (`backend/apps/catalog/models/items.py:12-28`); thiếu thứ tự (đang sắp theo tên)
và chưa giới hạn số cấp. **Câu mô tả mục** là yêu cầu của `05-phap-ly.md` §2 mục 3 và §3.4 mục 5 (dưới tiêu đề "Tươi sống",
"Ngâm tương"): làm thành **dữ liệu** Lộc gõ, không viết cứng chữ trong code. Tech Lead xác nhận thêm field ở 02b (migration chỉ thêm).
Rule: BR-DM-34, 35, 36. **Must:** mọi story khác dựa vào cây này.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| CR-1-AC1 | Chủ đăng nhập ERP, chưa có "Tươi sống" | tạo nhóm "Tươi sống", không chọn nhóm cha, thứ tự 1 | lưu thành nhóm cấp 1, slug tự sinh `tuoi-song`, `sort_order` = 1 | BR-DM-35 |
| CR-1-AC2 | có nhóm "Cá" slug `ca`, không có cha | Chủ sửa "Cá": nhóm cha "Tươi sống", thứ tự 2 | "Cá" thành cấp 2 dưới "Tươi sống"; **slug vẫn `ca`** | BR-DM-35 |
| CR-1-AC3 | có Tươi sống (1), Cấp đông (2), Ngâm tương (3); con của Tươi sống: Combo (1), Cá (2), Hải sản (3); nhóm cũ "Tôm" thứ tự 0 | Chủ mở màn Nhóm hàng | hiện dạng cây: cấp 1 theo `sort_order` tăng dần (bằng nhau theo tên), con thụt lề ngay dưới cha cũng theo `sort_order` rồi tên | BR-DM-34, 35 |
| CR-1-AC4 | như AC1 | Chủ nhập mô tả mục "Hải sản tươi, chưa cấp đông, giữ lạnh từ lúc về vựa tới khi giao." (≤ 200 ký tự) | lưu; GET nhóm trả đúng câu đó | BR-DM-36 |
| CR-1-AC5 (lỗi, cấp 3) | "Cá" là con của "Tươi sống" | tạo/sửa nhóm "Cá biển" với cha là "Cá" | 400 `{"parent": ["Danh mục Shop chỉ có hai cấp."]}`; không lưu | BR-DM-35 |
| CR-1-AC6 (lỗi, cấp 3 ngược) | "Tươi sống" đang có con | sửa "Tươi sống", chọn cha "Ngâm tương" | 400 cùng câu như AC5; không lưu | BR-DM-35 |
| CR-1-AC7 (lỗi, vòng) | "Cá" là con của "Tươi sống" | chọn cha của "Tươi sống" là "Cá", hoặc chọn chính nó | 400, bị chặn như hiện nay (N13-3); không lưu | |
| CR-1-AC8 (lỗi, trùng tên) | đã có "Hải sản" | tạo nhóm mới tên "Hải sản" | 400 `{"name": ["Tên nhóm đã có."]}`; không tạo bản thứ hai | |
| CR-1-AC9 (lỗi, trùng mục ảo) | — | tạo hoặc đổi tên nhóm thành "Hot deal" (không phân biệt hoa thường, có/không dấu cách thừa) | 400 `{"name": ["Hot deal tự gom món đang giảm giá, không cần tạo nhóm."]}`; không lưu | BR-DM-38 |
| CR-1-AC10 (lỗi, chữ công khai) | — | tên hoặc mô tả chứa SĐT ("Cá gọi 0900000000"), giá ("Cá 150k"), hoặc chữ ở L9 ("xả kho", "cận hạn") | 400 theo hàm kiểm chữ công khai BR-DM-25 dùng cho ô chữ món; không lưu | BR-DM-36, 25 |
| CR-1-AC11 (lỗi, thứ tự, độ dài) | — | thứ tự âm, số lẻ hoặc chữ; mô tả > 200 ký tự | 400 `{"sort_order": ["Thứ tự phải là số nguyên từ 0 trở lên."]}` / `{"description": ["Mô tả tối đa 200 ký tự."]}`; không lưu | |
| CR-1-AC12 (nhật ký) | "Cá" chưa có cha, thứ tự 0 | đổi cha sang "Tươi sống", thứ tự 2 | 1 dòng AuditLog `update_itemgroup` ghi trước → sau của `parent`, `sort_order` (chỉ trường đã đổi); lưu mà không đổi gì thì **không** ghi | BR-PQ-04 |
| CR-1-AC13 (quyền) | Quản lý, NV kho, NV giao, Nhân viên gọi xác nhận | POST/PATCH `/api/catalog/item-groups/` | 403, dữ liệu không đổi, không AuditLog; ERP không hiện nút Thêm/Sửa nhóm | BR-PQ, Q3 26/09 |
| CR-1-AC14 (dữ liệu cũ) | DB có nhóm trước migration | chạy migration | mọi nhóm cũ `sort_order` = 0, mô tả rỗng; Shop vẫn sắp theo tên cho tới khi Lộc đặt thứ tự | bất biến 8 |
| CR-1-AC15 (giá vốn) | Chủ, Quản lý gọi GET `/api/catalog/item-groups/` | đọc phản hồi | chỉ các khoá trong contract; không có khoá giá, giá vốn, lô, tồn (serializer liệt kê field tường minh) | bất biến 1 |

**Contract dự kiến (Tech Lead chốt ở 02b):**

```http
PATCH /api/catalog/item-groups/12/
{"name": "Cá", "parent": 30, "sort_order": 2, "description": ""}
```
```json
200
{"id": 12, "name": "Cá", "slug": "ca", "parent": 30, "parent_name": "Tươi sống",
 "sort_order": 2, "description": "", "child_count": 0, "item_count": 1}
```
- `GET /api/catalog/item-groups/` thêm `sort_order`, `description`, `child_count`; sắp theo cây. `?parent=` giữ như hiện nay.
- Lỗi: định dạng lỗi trường DRF như hiện nay (các câu ở AC5…AC11); `403` cho vai không có `add/change_itemgroup`.

Ghi chú dev: `ItemGroupList.tsx` hiện dạng cây; `ItemGroupModal.tsx` thêm ô "Thứ tự", "Mô tả trên Shop"; ô nhóm cha chỉ cho chọn
nhóm cấp 1 không có cha (FE lọc trước, BE vẫn chặn).

---

## CR-2 — Khách bấm mục cha trên Shop, thấy món của cả các mục con · Must · BE+FE

**Là** Khách, **tôi muốn** thấy mục cấp 1 theo thứ tự vựa đặt và bấm "Tươi sống" là thấy mọi món Combo, Cá, Hải sản kèm chip con,
**để** tìm món theo cách vựa bán.

Bối cảnh: UC-3. API Shop đang trả `groups` phẳng sắp theo tên, bỏ qua `parent` (`backend/apps/catalog/items/shop_api.py:50-57`).
Rule: BR-DM-34, 35, SHOP-2-01, BR-BH-23. Phụ thuộc: CR-1.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| CR-2-AC1 📷 | dữ liệu như CR-1-AC3; Cá 1 món, Hải sản 4 món, Cấp đông 1 món, đều đang bán có giá; chưa có kỳ khuyến mãi | Khách mở trang chủ và `/shop/` | ô cấp 1 theo `sort_order` của Lộc: Tươi sống · Cấp đông (không theo chữ cái); nhóm cấp 2 **không** thành ô cấp 1; không có ô Hot deal | BR-DM-34, 35 |
| CR-2-AC2 📷 | như AC1 | bấm "Tươi sống" (`/shop/?group=tuoi-song`) | thấy đủ 5 món của Cá và Hải sản (cộng món gắn thẳng vào Tươi sống nếu có); chip con theo thứ tự Cá · Hải sản; dưới tiêu đề hiện **mô tả mục** của Tươi sống nếu có | BR-DM-35, 36 |
| CR-2-AC3 | như AC1 | bấm chip "Cá" (`/shop/?group=ca`) | chỉ món nhóm Cá; chip "Cá" đang chọn | BR-DM-35 |
| CR-2-AC4 | như AC1, thêm 1 món gắn thẳng vào "Tươi sống" | GET `/api/shop/catalog/` | `item_count`: `tuoi-song` = 6 (1 + 4 + 1), `ca` = 1, `hai-san` = 4 | BR-DM-35 |
| CR-2-AC5 (rỗng) | "Combo" chưa có combo đang bán; một nhóm cấp 1 không có món nào | Khách mở Shop | không có chip "Combo"; nhóm rỗng không thành ô; API không trả hai nhóm này trong `groups` | SHOP-2-01 |
| CR-2-AC6 (link cũ) | nhóm cũ "Tôm" slug `tom` đã rỗng | mở `/shop/?group=tom` | trang trống có gợi ý các mục cấp 1 hiện có và "Liên hệ chúng tôi" (như SHOP-2-03 AC8); không lỗi trang | Q7 |
| CR-2-AC7 (lỗi mạng) | API catalog lỗi hoặc mất mạng | mở `/shop/?group=tuoi-song` | ErrorState như hiện nay, có nút thử lại; không trắng trang | |
| CR-2-AC8 (hết hàng) | trong Hải sản 1 món `stock_level` = `out` | bấm "Tươi sống" | món hết hàng cuối danh sách, nút "Liên hệ chúng tôi"; chỉ 3 mức tồn, không số kg | BR-BH-23 |
| CR-2-AC9 (giá vốn) | lô các món có giá mua, giá vốn, hạn dùng, ngày nhập | GET `/api/shop/catalog/` không đăng nhập | `groups[]` chỉ có `slug`, `name`, `parent_slug`, `sort_order`, `description`, `item_count`; `items[]` chỉ có khoá trong contract CR-7; không khoá giá vốn, mã lô, ngày nhập, hạn dùng, số kg tồn (test liệt kê đúng tập khoá) | bất biến 1, BR-BH-01 |
| CR-2-AC10 (quyền) | Khách không đăng nhập | POST, PATCH, DELETE `/api/shop/catalog/` | 405, không đổi dữ liệu | |
| CR-2-AC11 (biểu tượng) | có slug `tuoi-song`, `cap-dong`, `ngam-tuong` và slug lạ `xyz` | mở trang chủ | mỗi ô có biểu tượng; slug lạ dùng biểu tượng mặc định, không lỗi console | |
| CR-2-AC12 📷 (360) | màn 360 px, Tươi sống có 3 chip con | bấm "Tươi sống" | chip con cuộn ngang hoặc xuống dòng trong khung, trang không có thanh cuộn ngang | |
| CR-2-AC13 (không đụng khách) | — | GET `/api/shop/catalog/` | không có tên, SĐT, địa chỉ khách nào | bất biến 9 |

**Contract dự kiến** (chỉ thêm khoá, không bỏ khoá cũ; khoá món xem CR-7):

```json
GET /api/shop/catalog/  →  200
{
  "groups": [
    {"slug": "tuoi-song", "name": "Tươi sống", "parent_slug": null, "sort_order": 1,
     "description": "Hải sản tươi, chưa cấp đông, giữ lạnh từ lúc về vựa tới khi giao.", "item_count": 5},
    {"slug": "ca", "name": "Cá", "parent_slug": "tuoi-song", "sort_order": 2, "description": "", "item_count": 1}
  ],
  "hot_deal_count": 0,
  "items": ["… xem CR-7 …"]
}
```
- `groups` phẳng, đã sắp: cấp 1 theo (`sort_order`, `name`), mỗi cha theo sau là các con cùng quy tắc. Cha có mặt khi chính nó hoặc
  một con có món hiện trên Shop (gồm cả món "Sắp có", CR-11); con chỉ có mặt khi có món.
- `/shop/?group=<slug cha>` gồm món của cha và mọi con; `/shop/?group=<slug con>` chỉ con đó.

---

## CR-3 — ERP nhắc khi gắn món vào mục cha có mục con · Should · BE+FE

**Là** Chủ (Lộc), **tôi muốn** thấy nhóm dạng "Tươi sống › Cá" khi chọn và được nhắc khi đặt món thẳng vào "Tươi sống", **để**
không xếp nhầm món.

Bối cảnh: UC-2, Q6 (cho lưu nhưng nhắc). File Excel hàng bán giữ cột "Nhóm hàng" theo tên (BR-DM-27…33), cần hồi quy. **Should:**
thiếu vẫn bán được, chỉ dễ xếp nhầm. Phụ thuộc: CR-1.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| CR-3-AC1 | Tươi sống có con Combo, Cá, Hải sản | Chủ mở ô chọn nhóm ở form món | nhóm hiện "Tươi sống › Cá", theo thứ tự cây CR-1 | BR-DM-35 |
| CR-3-AC2 (nhắc) | như AC1 | chọn "Tươi sống" | câu nhắc "Món này chỉ hiện khi khách bấm Tươi sống, không hiện ở Combo, Cá, Hải sản."; vẫn Lưu được, lưu đúng | Q6 |
| CR-3-AC3 | "Ngâm tương" không có con | chọn "Ngâm tương" | không có câu nhắc | Q6 |
| CR-3-AC4 (Excel, hồi quy) | có "Hải sản" dưới Tươi sống | tải file hàng bán, cột "Nhóm hàng" = "Hải sản" cho `TOM-SU-1` | món chuyển sang Hải sản; AuditLog như hiện nay | BR-DM-27…32 |
| CR-3-AC5 (Excel, lỗi) | file ghi "Nhóm hàng" = "Hải sản tươi" (chưa có) | tải file | lỗi theo dòng, không ghi dòng nào | BR-DM-31 |
| CR-3-AC6 (Excel, combo) | file đổi nhóm của một combo | tải file | bị chặn như hiện nay; đổi ở form combo | BR-DM-33 |
| CR-3-AC7 (quyền) | Quản lý không có `change_item` | PATCH `/api/catalog/items/<id>/` đổi `item_group` | 403, nhóm không đổi | BR-PQ |

Ghi chú: câu nhắc dựa vào `child_count` (contract CR-1); BE chỉ test hồi quy file Excel, không thêm API.

---

## CR-4 — Combo chỉ lọc theo mục "Combo", hũ ngâm tương không lọt vào · Must · FE (+BE hồi quy)

**Là** Khách, **tôi muốn** bấm "Combo" ở đâu cũng ra cùng một danh sách và chỉ có combo hải sản, **để** không thấy hũ ngâm tương
lẫn vào Combo.

Bối cảnh: N7 Duy chốt lọc theo **nhóm**. Hôm nay `?type=combo` lọc theo loại BUNDLE và ô slug `combo` lấy BUNDLE **hoặc** nhóm
`combo` (`frontend/features/catalog/catalogView.ts:16, 36-45`). Hũ ngâm tương là BUNDLE (CR-10) nên lọc theo loại sẽ kéo hũ vào.
**Must** (nâng từ Should bản cũ): thiếu thì CR-10 hiện sai mục. Phụ thuộc: CR-2.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| CR-4-AC1 | nhóm `combo` dưới Tươi sống có 2 combo đang bán; nhóm Ngâm tương có 1 hũ (BUNDLE) | bấm chip "Combo" | URL `/shop/?group=combo`, thấy đúng 2 combo; **không** có hũ ngâm tương | BR-DM-34, N7 |
| CR-4-AC2 (link cũ) | như AC1 | mở `/shop/?type=combo` | đưa về `/shop/?group=combo`, thấy cùng 2 combo như AC1, không có hũ | N7 |
| CR-4-AC3 (không có nhóm Combo) | không có nhóm slug `combo` | mở `/shop/?type=combo` | trang trống có gợi ý (như CR-2-AC6), không trang lỗi, **không** lọc theo loại | N7 |
| CR-4-AC4 (lỗi dữ liệu) | một combo đang bán nằm ở nhóm "Cá" | bấm "Combo" | combo đó không ở Combo mà ở Cá (nhóm là nguồn duy nhất); CR-13 có bước kiểm để không xảy ra | BR-DM-35 |
| CR-4-AC5 📷 | như AC1 | trang chủ, ô/chip Combo ở 360 và 1280 | chip Combo nằm trong Tươi sống, không thành ô cấp 1 | BR-DM-34 |

---

## CR-5 — Lộc đặt, lên lịch, sửa và kết thúc sớm giá khuyến mãi của món trong ERP · Must · BE+FE

**Là** Chủ (Lộc), **tôi muốn** đặt cho món một giá giảm kèm từ ngày, tới ngày, xem lịch sử và kết thúc sớm khi cần, **để** mỗi
ngày ghim vài món cho khách săn sale mà giá niêm yết không bị sửa.

Bối cảnh: UC-4, PA-A (Duy chốt N4): **kỳ giá khuyến mãi riêng**, không dùng `PricingRule`, không cắt `ItemPrice`. Giá niêm yết
giữ nguyên. Kỳ không bị xoá, chỉ huỷ (chưa chạy) hoặc kết thúc (đang chạy). Quyền theo năng lực `set_price`
(`backend/apps/accounts/capabilities/registry.py:86`; Tech Lead thêm quyền model mới vào năng lực này). Rule: BR-DM-37, 39, 43
(combo), 44; L2, L3, L7. Phụ thuộc: không (làm song song CR-1).

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| CR-5-AC1 | hôm nay 21/12/2026 giờ VN; `CA-THU` giá niêm yết 200.000 đ/kg hiệu lực từ 01/12, không hết hạn | Chủ mở món, mục "Giá khuyến mãi", nhập giá 150.000, từ 21/12 tới 21/12, lưu | tạo kỳ trạng thái "Đang chạy"; ERP hiện giá niêm yết 200.000, giảm 50.000 đ, −25%; **giá niêm yết không đổi**, không tạo `ItemPrice` mới | BR-DM-37, 39 |
| CR-5-AC2 (lên lịch) | như AC1 | đặt kỳ 160.000 từ 24/12 tới 26/12 | kỳ trạng thái "Sắp chạy"; hôm nay giá bán vẫn theo kỳ AC1 / giá niêm yết | BR-DM-37, 39 |
| CR-5-AC3 (combo) | combo "Combo lẩu" giá niêm yết 450.000 đ/combo | đặt kỳ 399.000 | lưu được như món thường; giá giảm áp cho giá combo, không đổi giá thành phần | BR-DM-37, BR-DM-04 |
| CR-5-AC4 (lỗi, không thấp hơn) | `CA-THU` niêm yết 200.000 | đặt giá 200.000 hoặc 210.000 | 400 `{"sale_price": ["Giá khuyến mãi phải thấp hơn giá niêm yết."]}`; không lưu | BR-DM-39 |
| CR-5-AC5 (lỗi, số tiền) | — | giá 0, âm, có phần lẻ đồng (150000.5) hoặc chữ | 400 `{"sale_price": ["Giá khuyến mãi là số nguyên đồng lớn hơn 0."]}`; không lưu | BR-DM-39 |
| CR-5-AC6 (lỗi, thiếu ngày kết thúc) | — | bỏ trống "tới ngày" | 400 `{"end_date": ["Nhập ngày kết thúc khuyến mãi."]}`; không lưu | L2 |
| CR-5-AC7 (lỗi, ngày) | hôm nay 21/12 | "tới ngày" < "từ ngày", hoặc "từ ngày" 20/12 (đã qua) | 400 `{"end_date": ["Ngày kết thúc phải từ ngày bắt đầu trở đi."]}` / `{"start_date": ["Ngày bắt đầu phải từ hôm nay trở đi."]}`; không lưu | BR-DM-39 |
| CR-5-AC8 (lỗi, chồng kỳ) | `CA-THU` có kỳ 24/12–26/12 | đặt kỳ 26/12–28/12 | 400 `{"start_date": ["Đã có kỳ khuyến mãi khác trong khoảng ngày này."]}`; không lưu | BR-DM-39 |
| CR-5-AC9 (lỗi, thiếu giá niêm yết) | `MUC-ONG` giá niêm yết hết hiệu lực từ 25/12 | đặt kỳ 23/12–27/12 | 400 `{"end_date": ["Món chưa có giá niêm yết cho cả khoảng ngày khuyến mãi."]}`; không lưu | UC-4 tiền điều kiện |
| CR-5-AC10 (nhắc > 50%, không chặn) | `CA-THU` niêm yết 200.000 | nhập giá 90.000 (−55%) | ERP hiện câu nhắc "Mức giảm trên 50% giá niêm yết. Anh kiểm lại trước khi lưu."; vẫn lưu được; API trả 201 (không 400) | L3 |
| CR-5-AC11 (sửa kỳ đang chạy, có lợi) | kỳ AC1 đang chạy 150.000, tới 21/12 | hạ giá còn 140.000, hoặc gia hạn tới 23/12 | lưu; AuditLog ghi trước → sau | BR-DM-44 |
| CR-5-AC12 (sửa kỳ đang chạy, bất lợi) | như AC11 | nâng giá lên 160.000, rút "tới ngày", hoặc đổi "từ ngày" | 400 `{"sale_price": ["Kỳ đang chạy chỉ được hạ giá hoặc gia hạn. Muốn đổi khác thì kết thúc kỳ này và tạo kỳ mới."]}`; không lưu | BR-DM-44, BR-DM-22 |
| CR-5-AC13 (sửa, huỷ kỳ sắp chạy) | kỳ 24/12–26/12 "Sắp chạy" | sửa giá/ngày tự do (vẫn qua AC4…AC9), hoặc bấm "Huỷ kỳ" | lưu; huỷ thì trạng thái "Đã huỷ", **bản ghi còn**, AuditLog ghi | BR-DM-39, 44 |
| CR-5-AC14 (kết thúc sớm) | kỳ AC1 đang chạy | bấm "Kết thúc khuyến mãi", chọn lý do "Hết hàng" | trạng thái "Đã kết thúc sớm", thời điểm kết thúc = lúc bấm; từ lúc đó giá bán về giá niêm yết, món rời Hot deal; AuditLog ghi lý do, người làm | BR-DM-37, 44, L7 |
| CR-5-AC15 (kết thúc sớm, lý do khác) | như AC14 | chọn "Lý do khác", bỏ trống ghi chú | 400 `{"end_reason_note": ["Ghi lý do kết thúc sớm."]}`; có ghi chú thì lưu | L7 |
| CR-5-AC16 (không xoá) | có kỳ bất kỳ | DELETE `/api/catalog/item-promotions/<id>/` | 405; bản ghi còn | BR-DM-39, bất biến 3 |
| CR-5-AC17 (tự hết hạn) | kỳ tới 21/12 | gọi giá bán lúc 23:59 21/12 rồi 00:00 22/12 giờ VN | lần đầu là giá khuyến mãi; lần sau giá niêm yết, kỳ hiện "Đã kết thúc"; **không cần job** sửa DB | BR-DM-37, L2 |
| CR-5-AC18 (lịch sử, danh sách) | món có 3 kỳ (đã kết thúc, đang chạy, sắp chạy) | Chủ mở mục "Giá khuyến mãi" | thấy cả 3 kỳ mới nhất trước, có trạng thái, người tạo; danh sách món ERP có lọc/cột "Đang khuyến mãi" | 7.3 |
| CR-5-AC19 (nhật ký) | — | tạo, sửa, huỷ, kết thúc sớm | mỗi việc 1 dòng AuditLog ghi giá trị trước → sau, người làm; **không** có giá vốn hay cờ dưới giá vốn trong AuditLog | BR-DM-44, 42 |
| CR-5-AC20 (quyền, không có `set_price`) | Quản lý chưa được uỷ, NV kho, NV giao, Nhân viên gọi xác nhận | POST/PATCH/kết thúc kỳ | 403, không đổi dữ liệu, không AuditLog; ERP không hiện nút đặt/sửa/kết thúc | BR-DM-44, N9 |
| CR-5-AC21 (quyền, được uỷ) | Chủ uỷ `set_price` cho Quản lý | Quản lý đặt kỳ như AC1 | lưu được; AuditLog ghi tên Quản lý | N9 |
| CR-5-AC22 (món ngừng bán, Sắp có) | món `is_active` = false, hoặc món "Sắp có" (CR-11) | đặt kỳ | 400 `{"item": ["Món chưa mở bán, chưa đặt được khuyến mãi."]}` | BR-DM-37, L8 |

**Contract dự kiến (tên khoá, đường dẫn Tech Lead chốt ở 02b):**

```http
POST /api/catalog/item-promotions/
{"item": 7, "sale_price": "150000", "start_date": "2026-12-21", "end_date": "2026-12-21"}
```
```json
201
{"id": 31, "item": 7, "sale_price": "150000", "start_date": "2026-12-21", "end_date": "2026-12-21",
 "status": "running", "list_price": "200000", "discount_amount": "50000", "discount_percent": 25,
 "over_half_warning": false, "created_by_name": "Chủ vựa", "ended_at": null, "end_reason": null}
```
- `status`: `scheduled` | `running` | `ended` | `ended_early` | `cancelled` (tính theo ngày VN và trường kết thúc, không cần job).
- `POST /api/catalog/item-promotions/31/end/` `{"end_reason": "out_of_stock" | "other", "end_reason_note": "…"}` → 200.
- `POST /api/catalog/item-promotions/32/cancel/` (chỉ `scheduled`) → 200. `DELETE` → 405.
- `GET /api/catalog/item-promotions/?item=7` lịch sử; `GET /api/catalog/items/?on_promotion=1` lọc danh sách món.
- Khoá cảnh báo dưới giá vốn: xem CR-6 (chỉ có với người có `view_cost`).

---

## CR-6 — Chỉ người có quyền xem giá vốn thấy cảnh báo "dưới giá vốn" khi đặt khuyến mãi · Must · BE+FE

**Là** Chủ (Lộc), **tôi muốn** được cảnh báo khi giá khuyến mãi thấp hơn giá vốn bình quân của lô đang bán, **để** biết mình bán
lỗ, mà nhân viên không có quyền thì không suy ra được giá vốn.

Bối cảnh: BR-DM-42 (Q11 cũ), bất biến 1. Cảnh báo **không chặn**. Người không có `view_cost` không thấy cảnh báo **kể cả dạng có/không**
(khoá không có trong phản hồi). Không bao giờ ra Shop, log, AuditLog. **Must:** đụng bất biến 1. Phụ thuộc: CR-5.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| CR-6-AC1 | `CA-THU` lô đang bán giá vốn bình quân 160.000 đ/kg (dữ liệu giả); Chủ có `view_cost` | nhập giá khuyến mãi 150.000 | ERP hiện "Giá khuyến mãi thấp hơn giá vốn bình quân lô đang bán."; vẫn lưu được; phản hồi có `below_cost_warning: true` | BR-DM-42 |
| CR-6-AC2 | như AC1 | nhập 170.000 | không cảnh báo; `below_cost_warning: false` | BR-DM-42 |
| CR-6-AC3 (không quyền) | Quản lý được uỷ `set_price` nhưng **không** có `view_cost` | đặt kỳ 150.000 như AC1 (lưu được) | phản hồi tạo/xem/lịch sử kỳ **không có khoá** `below_cost_warning` hay bất kỳ khoá giá vốn nào; ERP không hiện câu cảnh báo; test so tập khoá với AC1 khác đúng 1 khoá đó | BR-DM-42, bất biến 1 |
| CR-6-AC4 (không suy được) | như AC3 | Quản lý thử lần lượt nhiều mức giá | mọi phản hồi cùng tập khoá, cùng mã 201/200, không đổi câu chữ theo giá vốn (không có kênh suy ngược) | bất biến 1 |
| CR-6-AC5 (không có lô) | món chưa có lô đang bán | Chủ đặt kỳ | `below_cost_warning: false`, không lỗi | BR-DM-42 |
| CR-6-AC6 (không ra ngoài) | sau AC1 | soát AuditLog, log máy chủ, GET `/api/shop/catalog/` | không có giá vốn, không có cờ dưới giá vốn | BR-DM-42 |

---

## CR-7 — Khách thấy giá khuyến mãi ở mọi chỗ và mục Hot deal tự gom món đang giảm · Must · BE+FE

**Là** Khách, **tôi muốn** thấy mục "Hot deal" đứng đầu, có giá cũ gạch ngang, % giảm, ngày kết thúc, và cùng một giá ở nhóm gốc
và trang món, **để** săn món đang giảm mà không bị nhầm giá.

Bối cảnh: UC-3, UC-4; L1, L4, L5, L9; 05-phap-ly §1.4, §1.5. Cần **một hàm "giá bán hôm nay"** dùng chung cho Shop và đơn (thay
`effective_price` ở `shop_api.py:62` và giá ở `orders/services.py`), để giá không lệch giữa các chỗ. Shop không suy khuyến mãi từ lô.
Phụ thuộc: CR-2 (cây), CR-5 (kỳ).

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| CR-7-AC1 📷 | hôm nay 21/12; `CA-THU` (Cá) niêm yết 200.000 không đổi từ 01/12, kỳ 150.000 21/12–21/12; `GHE-XANH` (Hải sản) niêm yết 300.000 từ 01/12, kỳ 240.000 21/12–23/12 | Khách mở trang chủ | ô "Hot deal" đứng **đầu** dãy ô cấp 1; `hot_deal_count` = 2; câu đầu mục "Hot deal hôm nay: món đang giảm giá, giá áp dụng tới giờ ghi trên từng món. Số lượng có hạn." | BR-DM-34, 38 |
| CR-7-AC2 📷 | như AC1 | bấm "Hot deal" (`/shop/?deal=hot`) | đúng 2 món, xếp `CA-THU` (−25%) trước `GHE-XANH` (−20%); mỗi thẻ: giá mới đậm, giá cũ gạch, "−25%", dòng nhỏ "Đến 23:59 21/12" | BR-DM-38, L5 |
| CR-7-AC3 📷 (cùng giá mọi chỗ) | như AC1 | xem `CA-THU` ở Hot deal, ở Tươi sống › Cá, ở trang món | cùng giá 150.000 đ/kg, cùng giá gạch 200.000, cùng "Đến 23:59 21/12"; trang món có câu "Giá Hot deal áp dụng tới 23:59 21/12. Giá cũ 200.000đ là giá bán ngay trước đợt giảm." | BR-DM-37, 38 |
| CR-7-AC4 (không đủ 7 ngày) | `TOM-SU-1` niêm yết đổi từ 180.000 sang 200.000 ngày 17/12; kỳ 170.000 từ 21/12 | xem món | nhãn "Hot deal", giá 170.000, "Đến 23:59 dd/mm"; **không** giá gạch, **không** %; API `compare_at_price` = null, `discount_percent` = null; món vẫn ở mục Hot deal | L4 |
| CR-7-AC5 (kỳ liền trước) | `MUC-ONG` có kỳ 14/12–18/12, kỳ mới từ 21/12 | xem món | như AC4: không gạch giá (trong 7 ngày trước có bán theo giá khác giá niêm yết) | L4 |
| CR-7-AC6 (giá gạch cố định cả kỳ) | như AC1 với `GHE-XANH`; ngày 22/12 Lộc nâng giá niêm yết lên 320.000 | xem `GHE-XANH` ngày 22/12 | giá gạch vẫn 300.000 (giá trước đợt), % vẫn −20%; không gạch theo 320.000 | L4, 05-phap-ly §1.4 |
| CR-7-AC7 (giá niêm yết xuống thấp) | kỳ `GHE-XANH` 240.000; ngày 22/12 Lộc hạ niêm yết còn 230.000 | xem món ngày 22/12 | ngày đó **không** là khuyến mãi: giá 230.000, không gạch, không Hot deal; ERP khi Lộc đặt giá niêm yết đó nhắc "Giá niêm yết mới thấp hơn giá khuyến mãi đang chạy." | BR-DM-39 |
| CR-7-AC8 (hết hạn) | kỳ `CA-THU` tới 21/12 | gọi API lúc 23:59 21/12, rồi 00:00 22/12 giờ VN | lần đầu `is_hot_deal` = true, `price` 150000; lần sau `is_hot_deal` = false, `price` 200000, không còn ở Hot deal | BR-DM-37, L2 |
| CR-7-AC9 (kết thúc sớm) | Lộc kết thúc sớm kỳ `CA-THU` lúc 10:00 | Khách tải lại Shop sau 10:00 | giá 200.000, không gạch, không ở Hot deal | BR-DM-37 |
| CR-7-AC10 (rỗng) | không món nào có kỳ hiệu lực | mở trang chủ, rồi `/shop/?deal=hot` | không có ô Hot deal; trang `/shop/?deal=hot` trống có gợi ý mục cấp 1 và "Liên hệ chúng tôi" | BR-DM-38 |
| CR-7-AC11 (hết hàng) | món có kỳ, `stock_level` = `out` | mở Hot deal | món cuối danh sách, nút "Liên hệ chúng tôi"; vẫn hiện giá khuyến mãi | BR-BH-23, BR-DM-38 |
| CR-7-AC12 (ngừng bán, kỳ sắp chạy) | món có kỳ nhưng `is_active` = false; món khác chỉ có kỳ "Sắp chạy" | GET catalog | món ngừng bán không có trong `items`; món kỳ sắp chạy hiện giá niêm yết, `is_hot_deal` = false; cả hai không đếm vào `hot_deal_count` | SHOP-2-01 |
| CR-7-AC13 (không suy từ lô) | `TOM-SU-1` **không** có kỳ nhưng có lô cận hạn, tồn nhiều | GET catalog | `is_hot_deal` = false; đổi lô không đổi cờ (test); không khoá hạn dùng, ngày nhập, mã lô, giá vốn | BR-DM-38, bất biến 1 |
| CR-7-AC14 (giá vốn, khoá) | như AC1 | GET `/api/shop/catalog/` và `/api/shop/catalog/CA-THU/` | `items[]` chỉ có khoá trong contract dưới; không khoá giá vốn, lô, `below_cost_warning`, người tạo kỳ, lý do kết thúc | bất biến 1, BR-DM-42 |
| CR-7-AC15 (chữ cấm) | — | soát chữ Shop mới thêm | không có "rẻ nhất", "giá sốc nhất thị trường", "giá gốc", "xả kho", "cận hạn" | L9 |
| CR-7-AC16 📷 (360) | như AC1 | thẻ món Hot deal ở 360 px và 1280 px | giá mới, giá gạch, %, ngày kết thúc không tràn, không chồng chữ; không thanh cuộn ngang | |
| CR-7-AC17 (lỗi mạng) | API lỗi | mở `/shop/?deal=hot` | ErrorState có nút thử lại | |

**Contract dự kiến** (`GET /api/shop/catalog/`, `GET /api/shop/catalog/<mã>/`; chỉ thêm khoá):

```json
{"item_code": "CA-THU", "name": "Cá thu", "item_type": "STOCK", "unit": "kg",
 "price": "150000", "compare_at_price": "200000", "discount_percent": 25,
 "is_hot_deal": true, "promotion_ends_at": "2026-12-21T23:59:59+07:00",
 "availability": "available", "stock_level": "in", "min_qty": "1", "qty_step": "0.5",
 "group": {"slug": "ca", "name": "Cá", "parent_slug": "tuoi-song"}, "short_note": "", "image": null}
```
- `price` = **giá bán hôm nay** (đã tính khuyến mãi). `compare_at_price`, `discount_percent` = null khi không đủ điều kiện L4 hoặc
  không có kỳ. `promotion_ends_at` = null khi không có kỳ hiệu lực; có kỳ thì là 23:59:59 ngày "tới ngày" giờ VN. Kỳ kết thúc sớm thì
  từ lúc đó món không còn kỳ hiệu lực (khoá về null), Shop không hiện giờ kết thúc cũ.
- `hot_deal_count` ở gốc phản hồi. URL mục: `/shop/?deal=hot` (không dùng `?group=hot-deal`, dễ trùng slug nhóm thật).
- Sắp xếp mục Hot deal: % giảm so với giá niêm yết lớn trước (tính cả món không hiện %), bằng nhau theo tên; hết hàng cuối.

---

## CR-8 — Giỏ và đơn dùng giá khuyến mãi, báo khi giá đổi, đơn giữ giá lúc đặt · Must · BE+FE

**Là** Khách, **tôi muốn** trả đúng số tiền đã thấy trong giỏ, hoặc được báo trước khi đặt nếu khuyến mãi vừa hết, **để** không
bị tính số khác mà không biết; **là** Chủ, **tôi muốn** đơn ghi rõ dòng nào bán theo khuyến mãi, **để** lãi lỗ đúng.

Bối cảnh: BR-DM-41 (mới), BR-BH-08, BR-DM-02. Hiện chưa có bước báo khi giá đổi (grep `PRICE_CHANGED` không thấy); body tạo đơn
`POST /api/shop/orders/` chưa có tổng khách thấy (`backend/apps/sales/orders/shop_api.py:102-160`). Dòng đơn chụp `rate` = giá khuyến
mãi; chụp thêm **giá niêm yết lúc đặt** (migration chỉ thêm, đơn cũ để trống). Lãi lỗ lô đơn không mã = `qty × rate`
(`backend/apps/reports/services.py:29-46`). Phụ thuộc: CR-7.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| CR-8-AC1 | `CA-THU` giá bán hôm nay 150.000 (khuyến mãi), niêm yết 200.000 | Khách thêm 2 kg vào giỏ, đặt đơn | giỏ và trang đặt hàng hiện 150.000 đ/kg gạch 200.000, tạm tính 300.000; dòng đơn `rate` = 150000, giá niêm yết lúc đặt = 200000, `amount` = 300000 | BR-DM-37, BR-BH-08 |
| CR-8-AC2 (hết hạn giữa chừng) | Khách xem giỏ lúc 23:58 21/12 với giá 150.000 | bấm Đặt hàng lúc 00:01 22/12 | **không tạo đơn**; 400 `PRICE_CHANGED` kèm dòng đổi giá; Shop báo "Giá món Cá thu đã đổi vì Hot deal kết thúc lúc 23:59." và hiện giá mới, nút "Đặt tiếp với giá mới"; bấm thì tạo đơn theo 200.000 | BR-DM-41 |
| CR-8-AC3 (kết thúc sớm giữa chừng) | Lộc kết thúc sớm lúc 10:00, Khách đã thêm giỏ lúc 09:50 | đặt lúc 10:05 | như AC2 | BR-DM-41 |
| CR-8-AC4 (giá giảm thêm) | Khách thấy 150.000, Lộc hạ còn 140.000 trước khi Khách đặt | đặt | không tạo đơn ngầm theo số khác; báo giá mới 140.000 như AC2 (tổng khác số khách thấy là báo, kể cả có lợi) | BR-DM-41 |
| CR-8-AC5 (đơn đã tạo giữ giá) | đơn tạo 23:50 21/12 theo 150.000, đang giữ chỗ chờ thanh toán | khuyến mãi hết 23:59; Khách quét QR lúc 00:05 | đơn vẫn 150.000; số tiền QR không đổi; thanh toán đúng | BR-BH-08, BR-DM-41 |
| CR-8-AC6 (Shop cũ) | client không gửi tổng khách thấy (bản Shop cũ còn cache) | tạo đơn | tạo theo giá bán lúc tạo như hôm nay, không lỗi (tương thích) | |
| CR-8-AC7 (Sắp có, hết bán) | giỏ có món vừa chuyển "Sắp có" hoặc ngừng bán | đặt | lỗi `OUT_OF_STOCK` dòng đó `stock_level` = `out` như hiện nay (không lộ lý do) | BR-BH-24, L8 |
| CR-8-AC8 (lãi lỗ) | đơn AC1 không có mã, đã giao, lô `CA-THU` giá vốn giả 120.000 | Chủ mở lãi lỗ theo lô kỳ hiện tại | doanh thu lô = 2 × 150.000 = 300.000 (không phải 400.000); báo cáo kỳ đã qua không đổi số | bất biến 1, BR-BC |
| CR-8-AC9 (ERP đơn) · Should | đơn AC1 | Chủ, Quản lý mở chi tiết đơn ERP | dòng hiện giá 150.000, giá niêm yết 200.000, "Khuyến mãi −50.000 đ/kg"; đơn cũ (giá niêm yết trống) hiện như hiện nay | 7.3 |
| CR-8-AC10 (giá vốn, dữ liệu khách) | — | phản hồi `PRICE_CHANGED`, phản hồi tạo đơn | chỉ có mã hàng và giá bán công khai (cũ/mới); không giá vốn, tồn, lô; không lặp lại tên, SĐT, địa chỉ khách; log không ghi body có dữ liệu khách | bất biến 1, 9 |
| CR-8-AC11 📷 | AC2 | thông báo giá đổi ở 360 và 1280 | hiện rõ món, giá mới, nút đặt tiếp và nút quay lại giỏ; không mất dữ liệu form đã nhập | |

**Contract dự kiến:**
- `POST /api/shop/orders/` thêm khoá tuỳ chọn `expected_total` (chuỗi số nguyên đồng, tổng sau mã khách thấy) hoặc `items[].expected_rate`
  (Tech Lead chọn một ở 02b). Thiếu thì bỏ qua bước so (AC6).
- Lỗi: `400 {"code": "PRICE_CHANGED", "detail": "Giá một số món vừa đổi.", "lines": [{"item_code": "CA-THU", "old_price": "150000",
  "new_price": "200000", "reason": "PROMOTION_ENDED"}], "new_total": "400000"}`. `reason`: `PROMOTION_ENDED` | `PRICE_UPDATED`.
- Không có endpoint mới; bước so nằm cùng thứ tự kiểm lỗi hiện có (sau `VoucherInvalidError`, trước `OutOfStockError`, Tech Lead chốt).

---

## CR-9 — Mã giảm giá dùng được trên giá khuyến mãi, tổng giảm của đơn không quá 50% giá niêm yết · Must · BE+FE

**Là** Khách, **tôi muốn** dùng mã giảm giá cả khi món đang Hot deal, **để** được thêm ưu đãi; **là** Chủ, **tôi muốn** tổng giảm
không quá nửa tiền hàng theo giá niêm yết, **để** không lỗ ngoài ý muốn.

Bối cảnh: Duy chốt N3/Q-L2, BR-DM-40, decisions 2026-10-10 (mã một tầng, trần 50%, không cộng dồn với PricingRule). Tiền hàng dòng
= số lượng × giá bán hôm nay. Mã và PricingRule tính trên số đó, vẫn chọn một (BR-DM-18). Phần vượt trần tổng **cắt vào mã/PricingRule**,
không cắt khuyến mãi; khách không phải chọn. Phụ thuộc: CR-8.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| CR-9-AC1 | `CA-THU` 2 kg, niêm yết 200.000, khuyến mãi 150.000 (tiền hàng 300.000, niêm yết 400.000); mã `GIAM10` giảm 10% | áp mã, đặt | mã giảm 30.000; tổng giảm = 100.000 + 30.000 = 130.000 ≤ 200.000; khách trả 270.000 | BR-DM-40 |
| CR-9-AC2 (cắt trần tổng) | như AC1, mã `GIAM50` giảm 50% (trần riêng mã 50%) | áp mã | mã theo trần riêng = 150.000, nhưng tổng 250.000 > 200.000 → mã cắt còn 100.000; khách trả 200.000; giỏ ghi "Mã giảm còn 100.000đ vì tổng giảm của đơn tối đa 50% giá niêm yết." | BR-DM-40, 21 |
| CR-9-AC3 (khuyến mãi đã > 50%) | món niêm yết 200.000, khuyến mãi 90.000 (Lộc đã được nhắc, CR-5-AC10) | áp mã bất kỳ | mã giảm 0, giỏ ghi câu như AC2 với số 0đ; khuyến mãi **không** bị cắt; khách trả theo 90.000 | BR-DM-40, L3 |
| CR-9-AC4 (đơn trộn) | đơn có 1 món khuyến mãi và 1 món giá niêm yết | áp mã 20% | trần tổng tính trên tổng niêm yết của **cả đơn**; số tiền mã, tổng đơn khớp giữa `/api/shop/vouchers/check/`, trang đặt hàng và đơn đã tạo | BR-DM-40 |
| CR-9-AC5 (PricingRule) | `CA-THU` có kỳ khuyến mãi và một PricingRule theo món (≥ 2 kg) đang chạy | đặt 2 kg không mã | PricingRule tính trên 300.000; vẫn chịu trần tổng như AC2 | BR-DM-40, 18 |
| CR-9-AC6 (mã và PricingRule) | như AC5, có mã | áp mã | vẫn chọn một cái lợi hơn như BR-DM-18, rồi áp trần tổng | BR-DM-18, 40 |
| CR-9-AC7 (hết hạn giữa chừng, có mã) | khách đã kiểm mã khi khuyến mãi còn | khuyến mãi hết trước lúc đặt | `PRICE_CHANGED` (CR-8-AC2) với `new_total` đã tính lại mã và trần; nếu mã không còn hợp lệ thì `VOUCHER_INVALID` như hiện nay | BR-DM-19, 41 |
| CR-9-AC8 (đóng băng) | đơn đã tạo với mã cắt trần | khuyến mãi hết, mã hết hạn | số tiền đơn không đổi | BR-DM-20, BR-BH-08 |
| CR-9-AC9 (lãi lỗ có mã) | đơn AC2 đã giao | lãi lỗ theo lô | tính theo tiền thực thu như quy tắc đơn có mã hiện nay (200.000) | BR-BC, bất biến 1 |
| CR-9-AC10 (chữ Shop, giá vốn) | — | phản hồi kiểm mã | chỉ số tiền giảm công khai và câu ở AC2; không giá vốn, không số lượt còn lại của mã | bất biến 1, BR-DM-19 |

---

## CR-10 — Hũ ngâm tương bán theo hũ, Shop hiện "đ/hũ" · Must · BE+FE

**Là** Chủ (Lộc), **tôi muốn** bán hũ ngâm tương theo số hũ với chữ "hũ", **để** khách không nhầm "đ/kg" hay "combo".

Bối cảnh: Duy chốt N5, BR-DM-43 (sửa phần chữ của BR-DM-01; đề xuất cập nhật `business-process-spec.md`, hỏi Duy trước). Cơ chế combo
một thành phần: thành phẩm là món SIMPLE nhập lô theo kg; hũ là món BUNDLE gồm 0,5 kg thành phẩm, có **tên đơn vị hiển thị** do Chủ đặt
(mặc định "combo"). Hôm nay `sale_unit` cố định "kg"/"combo" (`backend/apps/catalog/items/services.py:60-62`). Kho vẫn trừ theo kg
thành phần, FEFO (BR-DM-06, BR-BH-07). Phụ thuộc: CR-4.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| CR-10-AC1 | món SIMPLE "Cá hồi ngâm tương" (thành phẩm), món BUNDLE "Hũ cá hồi ngâm tương 500 g" gồm 0,5 kg thành phẩm, nhóm Ngâm tương | Chủ đặt "Đơn vị hiển thị" = "hũ" ở form combo, lưu | lưu; API Shop `unit` = "hũ"; các combo khác vẫn "combo" | BR-DM-43 |
| CR-10-AC2 📷 | AC1, hũ đang bán, giá 180.000 | Khách xem thẻ món, trang món, giỏ, đơn | "180.000 đ/hũ", giỏ "2 hũ", trang tra đơn và ERP đơn "2 hũ" | BR-DM-43 |
| CR-10-AC3 (số lượng) | AC1 | đặt 1,5 hũ hoặc 0 hũ qua API | `INVALID_QTY` như combo hiện nay (số nguyên từ 1) | BR-DM-43, BR-BH-22 |
| CR-10-AC4 (kho) | lô thành phẩm 3 kg | đặt 2 hũ, đơn xác nhận và xuất | trừ 1 kg thành phẩm theo FEFO; giá vốn dòng theo lô thành phẩm | BR-DM-06, BR-BH-07 |
| CR-10-AC5 (thành phần không hiện riêng) | thành phẩm SIMPLE không có giá niêm yết | Khách mở Shop, Ngâm tương | chỉ thấy món hũ, không thấy món thành phẩm; `item_count` không đếm thành phẩm | UC-5 |
| CR-10-AC6 (lỗi đơn vị) | — | đơn vị rỗng khi lưu, > 10 ký tự, chứa số hoặc SĐT, đặt cho món SIMPLE | rỗng → lưu "combo"; còn lại 400 `{"display_unit": ["Đơn vị hiển thị 1 tới 10 chữ, chỉ cho combo."]}` | BR-DM-43, 25 |
| CR-10-AC7 (không lọt Combo) | AC1 | bấm chip Combo | không có hũ (CR-4-AC1) | N7 |
| CR-10-AC8 (quyền) | Quản lý không có `change_item`, NV kho | PATCH đơn vị hiển thị | 403, không đổi | BR-PQ |

---

## CR-11 — Món ngâm tương ở trạng thái "Sắp có", Lộc bật mở bán khi có giấy · Must · BE+FE

**Là** Chủ (Lộc), **tôi muốn** cho khách thấy mục Ngâm tương và vài món "Sắp có" mà chưa nhận đặt, **để** giới thiệu món mới mà
không bán khi chưa có giấy an toàn thực phẩm.

Bối cảnh: Duy chốt N6, L8, `05-phap-ly.md` §3.4 (bán trước khi tự công bố: phạt 40–50 triệu, đình chỉ 1–3 tháng). Trạng thái bán của
món: "Đang bán" (mặc định) / "Sắp có". Món "Sắp có" hiện trên Shop **dù không có giá niêm yết** (khác luật hôm nay chỉ hiện món có giá).
Server chặn ở **mọi** đường đặt: tạo đơn Shop, kiểm mã, tạo đơn ERP. Ô số/ngày bản tự công bố khi mở bán là đề xuất của `legal-vn`
(Should). Phụ thuộc: CR-2, CR-10.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| CR-11-AC1 | hũ AC1 CR-10, Chủ đặt trạng thái "Sắp có" | lưu | API Shop trả món với `availability` = `coming_soon`, `price` = null, `compare_at_price` = null, `is_hot_deal` = false | L8 |
| CR-11-AC2 📷 | AC1, nhóm Ngâm tương có mô tả "Các món ngâm tương do Cá Về tự làm sẽ mở bán sớm. Hiện chưa nhận đặt." | Khách mở Ngâm tương, trang món | thẻ: ảnh (nhãn "Ảnh minh hoạ" nếu không phải ảnh hũ thật), tên, nhãn "Sắp có"; **không** giá, **không** nút giỏ, **không** chọn số lượng, không ô "Báo tôi khi có hàng"; mô tả mục hiện dưới tiêu đề | L8 |
| CR-11-AC3 (server chặn) | AC1 | gọi thẳng `POST /api/shop/orders/` có món đó | 400 `OUT_OF_STOCK`, dòng đó `stock_level` = `out`; không tạo đơn, không giữ chỗ | L8, BR-BH-24 |
| CR-11-AC4 (server chặn, nơi khác) | AC1 | gọi `/api/shop/vouchers/check/` có món đó; nhân viên tạo đơn ERP có món đó | kiểm mã không tính món đó (hoặc lỗi dòng), đơn ERP bị chặn "Món chưa mở bán."; không đơn nào tạo được | L8 |
| CR-11-AC5 (giỏ cũ) | món đã ở giỏ khách khi còn "Đang bán", nay "Sắp có" | khách mở giỏ | dòng hiện "Sắp có, chưa nhận đặt", không tính vào tạm tính; đặt thì như AC3 | L8 |
| CR-11-AC6 (mở bán) · Should ô tự công bố | Lộc có giấy; món có giá niêm yết | Chủ đổi "Sắp có" → "Đang bán", nhập số và ngày bản tự công bố | lưu; Shop hiện giá "đ/hũ", nút giỏ; AuditLog ghi trạng thái trước → sau, số/ngày bản tự công bố | N6 |
| CR-11-AC7 (lỗi mở bán) | món chưa có giá niêm yết hiệu lực | đổi sang "Đang bán" | 400 `{"sale_status": ["Đặt giá niêm yết trước khi mở bán."]}` | N6 |
| CR-11-AC8 (chữ cấm) | món "Sắp có" | soát mô tả món, mô tả mục trên Shop | không câu công dụng, sức khoẻ, "an toàn", "sạch", "đạt chuẩn", "đã kiểm nghiệm"; ERP chặn lưu các chữ đó ở ô chữ công khai của món "Sắp có" | 05-phap-ly §3.4 |
| CR-11-AC9 (quyền) | Quản lý không có `change_item`, NV kho, NV giao, NV gọi xác nhận | PATCH trạng thái bán | 403, không đổi | BR-PQ |
| CR-11-AC10 (đếm nhóm) | Ngâm tương chỉ có 3 món "Sắp có" | GET catalog | nhóm Ngâm tương có trong `groups`, `item_count` = 3; `hot_deal_count` không đếm | BR-DM-34 |
| CR-11-AC11 (giá vốn) | — | GET catalog cho món "Sắp có" | không khoá giá vốn, lô, số bản tự công bố (số đó chỉ ở ERP) | bất biến 1 |

---

## CR-12 — Sửa chữ công khai "cấp đông" và thêm mục "Hot deal" vào Chính sách thanh toán · Must · mkt-brand (BE nội dung + FE chữ)

**Là** Khách, **tôi muốn** chữ trên web nói đúng hàng hoá (có tươi và cấp đông) và luật Hot deal, **để** không được hướng dẫn sai
cách bảo quản hay hiểu sai giá.

Bối cảnh: Duy chốt N2: `mkt-brand` soạn câu chung kiểu "hải sản tươi và cấp đông, mua theo lô tại cảng", bỏ câu "cất ngay vào ngăn đá"
dùng cho mọi hàng, giữ bài mẹo rã đông; **Lộc xác nhận đúng sự thật** trước khi lên (BR-DM-25). CMS production có thể đã sửa tay: đối
chiếu trên ERP trước, **không chạy lại lệnh nạp đè** bài đã đăng. Danh sách chỗ phải soát (01-analysis mục 3.3):

| Chỗ | File:dòng |
|---|---|
| CMS nạp sẵn | `backend/apps/content/management/shop_content/pages.json:9, 32, 56, 58, 64, 76, 78, 282, 289, 297, 302` · `categories.json:7, 12` · `posts.json:10, 12, 26, 36, 46, 56, 75, 96` |
| Chữ cứng FE | `frontend/features/home/homeBlocks.ts:148` · `frontend/features/home/components/HomeScreen.tsx:38` · `frontend/features/content/components/KitchenListView.tsx:25, 27` |
| Mock (sửa theo) | `frontend/features/content/mock.ts:20, 25, 40, 199, 270-281, 365, 1396-1916` |

Phụ thuộc: không về code; lên production cùng CR-13. Câu chữ Hot deal lấy từ 05-phap-ly §1.5.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| CR-12-AC1 | bản `0X-marketing.md` có bảng trước → sau cho từng file:dòng ở trên | Lộc xác nhận (ghi (L) và ngày) | mới được sửa file; dòng Lộc chưa xác nhận giữ nguyên | BR-DM-25, 36 |
| CR-12-AC2 📷 | đã sửa | Khách mở trang chủ (dải tin, banner mặc định), `/about/`, trang cách mua, Góc bếp ở 360 và 1280 | không còn câu khẳng định **mọi** hàng là cấp đông; không còn "cất ngay vào ngăn đá" áp cho mọi hàng; bài mẹo rã đông còn | BR-DM-36 |
| CR-12-AC3 | trang Chính sách thanh toán (CMS) | thêm mục "Hot deal" theo 05-phap-ly §1.5, kèm câu "Mã giảm giá dùng được cùng Hot deal; tổng giảm của đơn tối đa 50% giá niêm yết." | Khách đọc được trước khi đặt; Lộc xác nhận | Q-L2, BR-DM-40 |
| CR-12-AC4 (không đè) | CMS production có bài đã sửa tay khác bản nạp | triển khai | sửa bằng màn CMS ERP từng bài theo bảng đã duyệt; không chạy lệnh nạp ghi đè; lệnh nạp (nếu sửa) bỏ qua bài đã có | 3.3 |
| CR-12-AC5 (chữ công khai) | — | soát chữ mới | qua hàm kiểm BR-DM-25; không chữ ở L9; không ghi nhiệt độ cụ thể; không tên tàu, ngày nhập lô | BR-DM-25, 05-phap-ly §2 |
| CR-12-AC6 (mock, e2e) | — | chạy e2e Shop | mock và e2e dùng chữ mới, xanh | |

---

## CR-13 — Dựng cây, chuyển món, tạo món mẫu trên staging rồi production · Must · Vận hành (điều phối viên + Lộc, không code)

**Là** Chủ (Lộc), **tôi muốn** cây danh mục mới có đủ món thật, **để** khách thấy đúng Hot deal · Tươi sống · Cấp đông · Ngâm tương.

Bối cảnh: UC-1, UC-2, bảng 7.2 cập nhật theo Duy chốt N1. **Không** data migration cứng tên nhóm hay mã món; làm bằng màn ERP hoặc
file Excel. Làm **staging trước**, Duy test (Ready UAT), Duy duyệt rồi mới production. Phụ thuộc: CR-1…CR-12 đã lên staging.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| CR-13-AC1 📷 | CR-1…CR-12 trên staging | dựng: Tươi sống (1) › Combo (1) · Cá (2, slug `ca` giữ) · Hải sản (3); Cấp đông (2); Ngâm tương (3); mô tả mục Tươi sống và Ngâm tương theo 05-phap-ly | Shop staging: ô cấp 1 lần lượt (Hot deal nếu có kỳ) · Tươi sống · Cấp đông · Ngâm tương | BR-DM-34 |
| CR-13-AC2 | AC1 | chuyển món | Cá: `CA-THU`; Hải sản: `TOM-SU-1`, `MUC-ONG`, `BACH-TUOC`, `GHE-XANH`; Cấp đông: `CA-HOI-NU`; mọi combo hải sản → Combo; 0 món đang bán ở nhóm cũ | BR-DM-36, N1 |
| CR-13-AC3 (món mẫu, chỉ staging) | AC1 | tạo 3 hũ **dữ liệu giả** (cá hồi, ghẹ, tôm ngâm tương) theo CR-10, trạng thái "Sắp có"; thêm 1 hũ "Đang bán" có lô giả để test đặt theo hũ | Shop staging: 3 món "Sắp có" không đặt được; 1 hũ đặt được theo "đ/hũ" | N6 |
| CR-13-AC4 (kỳ khuyến mãi thử) | staging | Chủ đặt 2 kỳ (một đủ 7 ngày giá cũ, một không) | Hot deal hiện đúng CR-7-AC2 và CR-7-AC4 | BR-DM-38, L4 |
| CR-13-AC5 (tiền không đổi) | chụp lãi lỗ kỳ hiện tại, giá niêm yết, mức tồn của 6 món **trước** khi chuyển | chuyển xong, chụp lại | mọi số bằng nhau; ảnh chỉ ở môi trường có quyền, không có dữ liệu khách | bất biến 1, BR-BC |
| CR-13-AC6 (nhóm cũ) | nhóm Tôm; Mực, bạch tuộc; Cua ghẹ đã rỗng | mở ERP và Shop | nhóm cũ còn trong ERP (không xoá), không hiện trên Shop | Q5 |
| CR-13-AC7 (không migration cứng tên) | diff CR-1…CR-12 | soát | không migration dữ liệu chứa tên nhóm hay mã món | bất biến 8 |
| CR-13-AC8 (production) | Duy chưa duyệt | — | không làm trên production; sheet FIX WEB dòng 11 để "Ready UAT" | quy trình |
| CR-13-AC9 (production, ngâm tương) | Duy duyệt lên thật | dựng cây như AC1, AC2 trên production | món ngâm tương trên production chỉ ở "Sắp có" với tên, ảnh Lộc gửi; **không** dùng dữ liệu giả staging; chỉ mở bán khi Lộc gửi giấy (CR-11-AC6) | N6, L8 |
| CR-13-AC10 (quyền) | — | làm trên production | bằng tài khoản Chủ (hoặc Duy dùng tài khoản Chủ theo quy trình vận hành); không sửa thẳng DB | BR-PQ |

---

## Truy vết BR-DM-34…44 → AC

| BR | Nội dung ngắn | AC phủ |
|---|---|---|
| BR-DM-34 | Thứ tự Hot deal · Tươi sống (Combo · Cá · Hải sản) · …; Hot deal luôn đầu | CR-1-AC3, CR-2-AC1, CR-4-AC1, CR-4-AC5, CR-7-AC1, CR-11-AC10, CR-13-AC1 |
| BR-DM-35 | Tối đa 2 cấp, cha thấy con, một món một nhóm, thứ tự Chủ đặt | CR-1-AC1…AC6, CR-2-AC2…AC4, CR-3-AC1, CR-4-AC4 |
| BR-DM-36 | Tên nhóm đúng sự thật; Tươi sống chỉ hàng trong ngày, tủ mát | CR-1-AC4, CR-1-AC10, CR-2-AC2, CR-12-AC1, CR-12-AC2, CR-13-AC2 |
| BR-DM-37 | Giá khuyến mãi có hạn là giá bán duy nhất mọi chỗ; giá niêm yết không bị sửa; hết/gỡ về niêm yết | CR-5-AC1…AC3, CR-5-AC14, CR-5-AC17, CR-5-AC22, CR-7-AC3, CR-7-AC8, CR-7-AC9, CR-8-AC1 |
| BR-DM-38 | Hot deal tự gom; giá gạch, % giảm, ngày kết thúc; sắp xếp; không suy từ lô | CR-1-AC9, CR-7-AC1, CR-7-AC2, CR-7-AC10, CR-7-AC11, CR-7-AC13, CR-13-AC4 |
| BR-DM-39 | Ràng buộc giá (nguyên đồng, < niêm yết từng ngày, không chồng kỳ, ngày niêm yết ≤ giá giảm không tính); không xoá kỳ. Trần 50% thành **nhắc** (L3) | CR-5-AC4…AC9, CR-5-AC10, CR-5-AC13, CR-5-AC16, CR-7-AC7 |
| BR-DM-40 | Mã/PricingRule tính trên giá khuyến mãi; tổng giảm ≤ 50% giá niêm yết, cắt vào mã | CR-9-AC1…AC6, CR-12-AC3 |
| BR-DM-41 | Giá đổi giữa giỏ và đặt → không tạo đơn, báo giá mới; đơn đã tạo giữ giá | CR-8-AC2…AC5, CR-9-AC7 |
| BR-DM-42 | Cảnh báo dưới giá vốn chỉ cho `view_cost`, không ra Shop/log/AuditLog | CR-6-AC1…AC6, CR-5-AC19, CR-7-AC14 |
| BR-DM-43 | Đơn vị hiển thị cho combo ("hũ"), số nguyên từ 1, kho trừ kg | CR-10-AC1…AC6, CR-5-AC3 |
| BR-DM-44 | AuditLog kỳ; quyền `set_price`; kỳ đang chạy chỉ sửa có lợi cho khách | CR-5-AC11, CR-5-AC12, CR-5-AC14, CR-5-AC19…AC21 |

Luật khác đã phủ: L4 giá gạch 7 ngày (CR-7-AC4…AC6), L7 lý do kết thúc sớm (CR-5-AC14, AC15), L8 "Sắp có" (CR-11), L9 chữ cấm
(CR-1-AC10, CR-7-AC15, CR-12-AC5), BR-BH-08 (CR-8-AC5, CR-9-AC8), bất biến 1 (CR-1-AC15, CR-2-AC9, CR-6, CR-7-AC14, CR-8-AC8,
CR-11-AC11), bất biến 9 (CR-2-AC13, CR-8-AC10).

## AC cần ảnh 360 + 1280 (📷)

CR-2-AC1, AC2, AC12 · CR-4-AC5 · CR-7-AC1, AC2, AC3, AC16 · CR-8-AC11 · CR-10-AC2 · CR-11-AC2 · CR-12-AC2 · CR-13-AC1.

## Bảng story · ưu tiên · ai làm

| Story | Tiêu đề | MoSCoW | BE | FE | Dữ liệu/khác | Lý do ưu tiên |
|---|---|---|---|---|---|---|
| CR-1 | Cây 2 cấp, thứ tự, mô tả mục (ERP) | Must | model, migration, API, kiểm chữ | ERP màn Nhóm hàng | — | nền cho mọi story |
| CR-2 | Shop cha thấy con | Must | API Shop cây | Shop trang chủ, `/shop/` | mock | phần khách thấy của yêu cầu Lộc |
| CR-3 | ERP nhắc gắn món vào cha | Should | test hồi quy Excel | ERP form món | — | thiếu vẫn bán được |
| CR-4 | Combo lọc theo nhóm | Must | hồi quy | Shop lọc | — | không thì hũ lọt vào Combo |
| CR-5 | Đặt, lịch, kết thúc sớm khuyến mãi | Must | model, migration, API, quyền, AuditLog | ERP form món, danh sách | — | lõi Hot deal |
| CR-6 | Cảnh báo dưới giá vốn theo quyền | Must | serializer tách quyền | ERP câu cảnh báo | — | bất biến 1 |
| CR-7 | Giá khuyến mãi mọi chỗ, mục Hot deal | Must | hàm giá bán hôm nay, API Shop | Shop thẻ, trang món, Hot deal | mock | phần khách săn sale |
| CR-8 | Giỏ/đơn, báo giá đổi, lãi lỗ | Must | đơn, `PRICE_CHANGED`, dòng đơn chụp giá niêm yết | Shop giỏ, đặt hàng; ERP đơn (Should) | e2e | tiền đúng, pháp lý giá |
| CR-9 | Mã trên giá khuyến mãi, trần tổng | Must | tính mã, kiểm mã | Shop câu cắt mã | — | Duy chốt N3, chống lỗ |
| CR-10 | Đơn vị "hũ" | Must | field, `sale_unit` | Shop, ERP | — | Duy chốt N5 |
| CR-11 | Trạng thái "Sắp có" | Must | field, chặn đơn, API Shop | Shop thẻ, ERP | — | pháp lý ATTP |
| CR-12 | Chữ "cấp đông", mục Hot deal ở chính sách | Must | CMS (`mkt-brand`) | chữ cứng, mock (`mkt-brand`) | Lộc xác nhận | sự thật hàng hoá |
| CR-13 | Dữ liệu staging → production | Must | — | — | điều phối + Lộc | không có dữ liệu thì khách không thấy |

## Thứ tự làm và chia lô đề xuất

```
Lô A  CR-1 → (CR-2 ∥ CR-3) → CR-4          BE ∥ FE theo contract CR-1, CR-2
Lô B  CR-5 → CR-6                          BE ∥ ERP FE; song song Lô A (khác file: kỳ khuyến mãi vs nhóm)
Lô C  CR-7 → CR-8 → CR-9                    sau A + B; BE ∥ Shop FE theo contract CR-7, CR-8
Lô D  CR-10 → CR-11                         sau A (CR-4); song song C nếu Tech Lead tách file `shop_api.py`
Lô E  CR-12 (mkt-brand)                     song song bất kỳ lúc nào; lên production cùng F
Lô F  CR-13 vận hành staging → Ready UAT → Duy duyệt → production
```

Lý do: A là nền hiển thị; B không phụ thuộc A nên chạy song song; C cần cả cây (A) và kỳ (B); D cần lọc Combo theo nhóm (A) để hũ
không lọt; E không đụng code nghiệp vụ. Migration app `catalog` có ở A (nhóm), B (kỳ khuyến mãi), D (đơn vị, trạng thái bán), app `sales`
ở C (giá niêm yết dòng đơn): **Tech Lead xếp số migration trước** để lô song song không xung đột. `shop_api.py` bị A, C, D cùng sửa:
02c phải tách phạm vi file hoặc làm nối tiếp (luật bảng việc: hai việc không trùng file).

## Phụ thuộc giữa story

| Story | Cần trước |
|---|---|
| CR-2, CR-3 | CR-1 |
| CR-4 | CR-2 |
| CR-6 | CR-5 |
| CR-7 | CR-2, CR-5 |
| CR-8 | CR-7 |
| CR-9 | CR-8 |
| CR-10 | CR-4 |
| CR-11 | CR-2, CR-10 (và CR-5-AC22 chặn khuyến mãi cho món "Sắp có") |
| CR-12 | không (chữ Hot deal ở chính sách nên lên cùng CR-7) |
| CR-13 | CR-1…CR-12 trên staging |

## Rủi ro / phụ thuộc

- **Giá gạch 7 ngày và "mỗi ngày một deal":** nếu Lộc cho cùng món giảm liên tục, kỳ sau trong 7 ngày có kỳ trước nên **không** hiện giá
  gạch (L4, CR-7-AC5), chỉ nhãn Hot deal. Đúng memo pháp lý, nhưng Lộc có thể thấy lạ → cần nói trước với Lộc (câu 🟡 1).
- **Hết hạn giữa giỏ và đặt** xảy ra thật quanh nửa đêm: thiếu CR-8 là khách trả số khác đã thấy. CR-7 và CR-8 nên lên staging cùng nhau.
- **Lỗ ngoài ý muốn:** khuyến mãi > 50% vẫn lưu (L3); mã bị cắt về 0 (CR-9-AC3) nên tổng giảm không vượt mức khuyến mãi đó.
- **Hàng tự làm:** tồn lô nguyên liệu không tự trừ khi làm ngâm tương; giá vốn thành phẩm là số Lộc nhập (01-analysis UC-5, N11). Không
  có story code; nhắc Lộc điều chỉnh tồn. Hạn dùng món tươi/thành phẩm Lộc phải khai ngắn (mặc định 365 ngày).
- **Câu mô tả mục** (CR-1-AC4) là field mới không có ở 01-analysis mục 7.1, thêm để đáp ứng 05-phap-ly §2, §3.4. Tech Lead xác nhận ở 02b;
  nếu không thêm field thì phải tìm chỗ dữ liệu khác, **không** viết cứng chữ trong code.
- **Trạng thái "Sắp có"** đổi luật "chỉ hiện món có giá" của API Shop: mọi chỗ đọc `price` ở Shop FE phải chịu `null` (giỏ, tìm kiếm,
  trang chủ, sitemap/SEO nếu có). Tech Lead liệt kê ở 02b.
- Mock FE và e2e đang giả định nhóm Cá/Tôm/Mực và giá không đổi: Lô A, C, D sửa cùng lúc.
- `02b-tech-design.md` và `02c-giao-viec.md` đang theo bản 12/12 (nhãn Hot deal): phải viết lại trước khi giao dev.

## Câu hỏi cho Duy

| # | Mức | Câu hỏi | PO đề xuất |
|---|---|---|---|
| 1 | 🟡 | Món giảm liên tục nhiều kỳ sẽ mất giá gạch từ kỳ thứ hai (luật 7 ngày). Anh chấp nhận, hay muốn cho phép gia hạn kỳ đang chạy thay vì tạo kỳ mới (gia hạn thì giá gạch giữ nguyên)? | Giữ đúng luật 7 ngày; hướng dẫn Lộc **gia hạn** kỳ đang chạy (CR-5-AC11) khi muốn giảm tiếp cùng mức. |
| 2 | 🟡 | Kỳ khuyến mãi đặt được cho ngày đã qua không? | Không (CR-5-AC7): giá đã bán không được sửa lùi, như kỳ báo cáo cũ. |
| 3 | 🟡 | CR-3 để Should, CR-8-AC9 (ERP đơn hiện giá niêm yết) để Should, CR-11-AC6 ô số bản tự công bố để Should. Anh đồng ý? | Đồng ý; các phần Must khác đủ để lên thật. |

Không còn câu 🔴: mọi câu 🔴 của 01-analysis và 05-phap-ly đã được Duy chốt 20/12.
