# Đổi tên và chia lại danh mục Shop (Hot deal, Tươi sống, Ngâm tương) — User stories

```mermaid
flowchart TD
  S1["S1: Lộc dựng cây hai cấp có thứ tự trong ERP"] --> S2["S2: Khách bấm mục cha, thấy cả mục con"]
  S1 --> S3["S3: Lộc bật hoặc tắt Hot deal cho món"]
  S3 --> S4["S4: Khách xem mục Hot deal trên Shop"]
  S2 --> S4
  S2 --> S5["S5: Combo chỉ một cách lọc"]
  S1 --> S6["S6: ERP nhắc khi gắn món vào mục cha"]
  S4 --> S7["S7: Dựng cây và chuyển món trên staging"]
  S5 --> S7
  S6 --> S7
  S7 --> Q{"Lộc chốt tên mục Tươi sống?"}
  Q -- "chốt" --> D{"Duy duyệt lên thật?"}
  D -- "duyệt" --> P["Làm lại trên production"]
```

> PO · 2026-12-12 · Nguồn: `01-analysis.md` (BA 12/12) · Trạng thái: **CHỜ DUYỆT**
>
> **Lưu ý:** `01-analysis.md` **chưa được Duy duyệt**. Điều phối viên giao viết trước để Duy duyệt hai file cùng lúc. Ba câu 🔴
> (Q1, Q2, Q3) đang dùng phương án BA khuyên làm **giả định chờ Duy**. Duy chọn khác thì PO sửa lại các story bị ảnh hưởng
> (ghi ở mục "Giả định chờ Duy").

## Giả định chờ Duy

| Câu | Giả định PO dùng để viết story | Story bị ảnh hưởng nếu Duy chọn khác |
|---|---|---|
| Q1 🔴 Hàng có thật là "tươi sống"? | **Giả định chờ Duy:** tên nhóm là **dữ liệu** Lộc tự gõ trong ERP; code **không** viết cứng chữ "Tươi sống" ở bất kỳ đâu. Story dùng "Tươi sống" làm tên tạm. Bước làm trên production (S7) **chặn** cho tới khi Lộc xác nhận tên (giữ "Tươi sống" nếu có hàng tươi thật, ghi (L); nếu cấp đông thì đổi tên mục cấp 1). | Chỉ S7 (dữ liệu). S1 tới S6 không đổi. |
| Q2 🔴 Hot deal là nhóm hay nhãn? | **Giả định chờ Duy:** **nhãn** trên món, Lộc bật tay, có ngày kết thúc tuỳ chọn; món vẫn ở nhóm gốc (BR-DM-37). | Chọn "nhóm" thì **bỏ S3, S4**; Hot deal thành một nhóm cấp 1 thường, dựng bằng S1, S7. |
| Q3 🔴 Hot deal có giảm giá thật? | **Giả định chờ Duy:** v1 Hot deal **chỉ là chỗ hiển thị**: giá là giá hiệu lực hiện hành, không giá gạch, không "% giảm", không tự lấy từ lô cận hạn (BR-DM-38). | Muốn gạch giá thì thêm story mới, có `legal-vn` soát; S4-AC6 đổi. |
| Q4 🟡 | Ngâm tương chưa có món thì **không hiện**. | S2-AC5 |
| Q5 🟡 | Nhóm cũ giữ, không xoá, rỗng nên tự ẩn; không data migration cứng tên. | S7 |
| Q6 🟡 | Cho gắn món thẳng vào nhóm cha, ERP nhắc. | S6 |
| Q7 🟡 | Link nhóm cũ rỗng ra trang trống có gợi ý (đã có); **không** viết cứng slug cũ về Hải sản ở v1. | S2-AC6 |
| Q8 🟡 | Món ngâm tương sau này là hàng mua về, bán theo kg; v1 chỉ tạo mục. | Không story nào bán món ngâm tương. |
| Q9 🟡 | Mọi combo đặt vào nhóm "Combo"; Shop lọc combo theo **nhóm**. | S5 |

## Mục tiêu & thước đo

**Vì sao:** Lộc muốn Shop chia mục theo cách vựa bán (**Hot deal · Tươi sống · Ngâm tương**, trong Tươi sống có
**Combo · Cá · Hải sản**) và tự xếp món trong ERP, không nhờ IT (BR-DM-34, nhãn (L)).

**Đo thành công:**
- Trên staging rồi production, Shop hiện đúng thứ tự mục cấp 1 và cấp 2 như BR-DM-34 sau khi Lộc dựng xong, **không cần sửa code
  hay deploy thêm** để đổi tên, thứ tự, nhóm của món.
- Cả 6 món đang bán (`CA-THU`, `CA-HOI-NU`, `TOM-SU-1`, `MUC-ONG`, `BACH-TUOC`, `GHE-XANH`) nằm trong mục mới; 0 món "lạc" ở
  nhóm cũ.
- Báo cáo lãi lỗ, tồn kho, giá bán của 6 món **giống hệt** trước và sau khi chuyển (đổi nhóm không đổi tiền).
- 0 field giá vốn, lô, số kg tồn trong phản hồi API Shop (test tự động).

## Phạm vi

**Trong:** cây nhóm hàng tối đa 2 cấp có thứ tự (ERP + Shop); bấm mục cha thấy cả mục con; nhãn Hot deal trên món (ERP) và
mục Hot deal (Shop); thống nhất cách lọc Combo; ERP nhắc khi gắn món vào nhóm cha; dựng cây và chuyển món bằng ERP/file
trên staging rồi production.

**Ngoài (theo `01-analysis.md` mục 9):** quy trình chế biến ngâm tương, bán theo hũ/hộp; giá gạch, "% giảm", đếm ngược;
Hot deal tự động theo lô cận hạn hoặc tồn; cột Hot deal trong file Excel; xoá, gộp nhóm, đổi slug hàng loạt; món `TEST-5K`;
thủ tục pháp lý hàng ngâm tương (việc của Lộc).

## Definition of Done (chung, không lặp trong từng story)

Test BE xanh (`Ran N tests … OK`, `makemigrations --check` sạch); `frontend` và `erp-console` `npm ci` sạch, `tsc` và build
sạch; mock FE và ca e2e đang giả định nhóm Cá/Tôm/Mực cập nhật theo cây mới; QA report APPROVED (AC giao diện có Playwright
hoặc ảnh 360 + 1280); không rò giá vốn; không rò dữ liệu cá nhân của khách (story này không đụng dữ liệu khách, test chỉ dùng
dữ liệu giả); `check_naming.py` sạch; đề xuất cập nhật `doc/business-process-spec.md` với BR-DM-34…38 (hỏi Duy trước khi ghi).

---

## S1 — Lộc dựng cây danh mục hai cấp, có thứ tự, trong ERP  · Must · BE+FE

**Là** Chủ (Lộc), **tôi muốn** tạo mục cha, mục con và đặt thứ tự hiển thị trong màn Nhóm hàng, **để** tự chia danh mục Shop
theo cách vựa bán mà không nhờ IT.

Bối cảnh: UC-1. `ItemGroup` đã có `parent`, `slug`; thiếu thứ tự hiển thị (hiện sắp theo tên) và chưa giới hạn số cấp. AuditLog
`update_itemgroup` hiện chỉ ghi khi đổi slug (SHOP-2b-02), cần mở rộng cho tên, nhóm cha, thứ tự. Rule: BR-DM-35, BR-DM-36.
**Ưu tiên Must:** mọi story khác dựa trên cây và thứ tự này.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| S1-AC1 | Chủ đăng nhập ERP, chưa có nhóm "Tươi sống" | tạo nhóm "Tươi sống" không chọn nhóm cha, thứ tự 2 | lưu thành nhóm cấp 1, slug tự sinh `tuoi-song`, `sort_order` = 2 | BR-DM-35 |
| S1-AC2 | đã có nhóm "Cá" slug `ca` không có cha | Chủ sửa nhóm "Cá", chọn nhóm cha "Tươi sống", thứ tự 2 | nhóm "Cá" thành cấp 2 dưới "Tươi sống"; **slug vẫn là `ca`** | BR-DM-35 |
| S1-AC3 | có Tươi sống (thứ tự 2), Ngâm tương (3), con của Tươi sống: Combo (1), Cá (2), Hải sản (3); nhóm cũ Tôm thứ tự 0 | Chủ mở màn Nhóm hàng | danh sách hiện dạng cây: mỗi nhóm cấp 1 theo `sort_order` tăng dần (bằng nhau thì theo tên), con thụt lề ngay dưới cha cũng theo `sort_order` rồi tên | BR-DM-35 |
| S1-AC4 (lỗi, cấp 3) | "Cá" là con của "Tươi sống" | Chủ tạo hoặc sửa nhóm "Cá biển" với nhóm cha là "Cá" | 400, ô nhóm cha báo "Danh mục Shop chỉ có hai cấp."; không lưu | BR-DM-35 |
| S1-AC5 (lỗi, cấp 3 ngược) | "Tươi sống" đang có con "Cá" | Chủ sửa "Tươi sống", chọn nhóm cha là "Ngâm tương" | 400, cùng thông báo "Danh mục Shop chỉ có hai cấp."; không lưu | BR-DM-35 |
| S1-AC6 (lỗi, vòng) | "Cá" là con của "Tươi sống" | Chủ chọn nhóm cha của "Tươi sống" là "Cá", hoặc chọn chính nó | 400, bị chặn như hiện nay (N13-3); không lưu | |
| S1-AC7 (lỗi, trùng tên) | đã có nhóm "Hải sản" (vd nhóm demo trên staging) | Chủ tạo nhóm mới tên "Hải sản" | 400, báo "Tên nhóm đã có."; không tạo nhóm thứ hai | |
| S1-AC8 (lỗi, chữ công khai) | Chủ tạo hoặc đổi tên nhóm | tên chứa số điện thoại (vd "Cá gọi 0900000000") hoặc giá (vd "Cá 150k") | 400, báo theo luật chữ công khai như ô chữ món (cùng hàm kiểm BR-DM-25); không lưu | BR-DM-36, BR-DM-25 |
| S1-AC9 (lỗi, thứ tự) | Chủ sửa nhóm | nhập thứ tự là số âm, số lẻ hoặc chữ | 400, báo "Thứ tự phải là số nguyên từ 0 trở lên."; không lưu | |
| S1-AC10 (nhật ký) | nhóm "Cá" chưa có cha, thứ tự 0 | Chủ đổi nhóm cha sang "Tươi sống" và thứ tự 2 | có 1 dòng AuditLog `update_itemgroup` ghi trước → sau của `parent`, `sort_order` (chỉ trường đã đổi); lưu mà không đổi gì thì **không** ghi | BR-PQ-04 |
| S1-AC11 (quyền) | Quản lý, NV kho, NV giao, Nhân viên gọi xác nhận đăng nhập | gọi POST hoặc PATCH `/api/catalog/item-groups/` (tạo, đổi tên, đổi cha, đổi thứ tự) | 403, dữ liệu nhóm không đổi, không có AuditLog; trên ERP không thấy nút Thêm/Sửa nhóm | BR-PQ, Q3 26/09 |
| S1-AC12 (dữ liệu cũ) | DB có sẵn nhóm trước khi chạy migration | chạy migration thêm `sort_order` | mọi nhóm cũ có `sort_order` = 0; Shop vẫn sắp theo tên như cũ cho tới khi Lộc đặt thứ tự; migration chỉ thêm field, có mặc định | bất biến 8 |
| S1-AC13 (giá vốn) | Chủ và Quản lý gọi GET `/api/catalog/item-groups/` | đọc phản hồi | mỗi dòng chỉ có các khoá trong contract dưới đây; không có khoá giá, giá vốn, lô, tồn (serializer liệt kê field tường minh) | bất biến 1 |

**Contract API dự kiến (FE dựng mock theo đây; Tech Lead chốt ở 02b):**

```http
PATCH /api/catalog/item-groups/12/
{"name": "Cá", "parent": 30, "sort_order": 2}
```
```json
200
{"id": 12, "name": "Cá", "slug": "ca", "parent": 30, "parent_name": "Tươi sống",
 "sort_order": 2, "child_count": 0, "item_count": 2}
```
- `GET /api/catalog/item-groups/` trả thêm `sort_order`, `child_count`; mặc định sắp theo cây (cấp 1 theo `sort_order`, `name`;
  con ngay sau cha). Bộ lọc `?parent=` giữ như hiện nay.
- Lỗi (định dạng lỗi trường của DRF như hiện nay):
  - `400 {"parent": ["Danh mục Shop chỉ có hai cấp."]}`
  - `400 {"name": ["Tên nhóm đã có."]}` · `400 {"name": ["<thông báo chữ công khai BR-DM-25>"]}`
  - `400 {"sort_order": ["Thứ tự phải là số nguyên từ 0 trở lên."]}`
  - `403` cho vai không có `add/change_itemgroup`.

Ghi chú cho dev: màn `ItemGroupList.tsx` hiện dạng cây hoặc thụt lề; `ItemGroupModal.tsx` thêm ô "Thứ tự", ô nhóm cha chỉ cho
chọn nhóm cấp 1 (FE lọc trước, BE vẫn chặn).

---

## S2 — Khách bấm mục cha trên Shop, thấy món của cả các mục con  · Must · BE+FE

**Là** Khách, **tôi muốn** thấy các mục cấp 1 theo thứ tự vựa đặt và bấm "Tươi sống" là thấy mọi món Combo, Cá, Hải sản kèm
chip con, **để** tìm món nhanh theo cách vựa bán.

Bối cảnh: UC-3. API Shop hiện trả `groups` phẳng, sắp theo tên, bỏ qua `parent`; FE lọc `?group=` khớp đúng slug của món.
Rule: BR-DM-34, BR-DM-35, SHOP-2-01, BR-BH-23. **Ưu tiên Must:** đây là phần khách nhìn thấy của yêu cầu Lộc.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| S2-AC1 | dữ liệu như S1-AC3, Cá có 2 món, Hải sản có 4 món đang bán có giá | Khách mở trang chủ và `/shop/` | ô danh mục cấp 1 hiện theo `sort_order` của Lộc (không theo chữ cái); nhóm cấp 2 **không** hiện thành ô cấp 1 | BR-DM-34, BR-DM-35 |
| S2-AC2 | như AC1 | Khách bấm "Tươi sống" (`/shop/?group=tuoi-song`) | thấy đủ 6 món của Cá và Hải sản (cộng món gắn thẳng vào Tươi sống nếu có); thấy chip con theo thứ tự: Cá · Hải sản | BR-DM-35 |
| S2-AC3 | như AC1 | Khách bấm chip "Cá" (`/shop/?group=ca`) | chỉ thấy 2 món nhóm Cá; chip "Cá" ở trạng thái đang chọn | BR-DM-35 |
| S2-AC4 | như AC1, thêm 1 món gắn thẳng vào "Tươi sống" | gọi GET `/api/shop/catalog/` | `item_count` của `tuoi-song` = 7 (2 + 4 + 1); của `ca` = 2; của `hai-san` = 4 | BR-DM-35 |
| S2-AC5 (rỗng) | "Ngâm tương" chưa có món; "Combo" chưa có combo đang bán | Khách mở Shop | không có ô "Ngâm tương"; không có chip "Combo"; API không trả hai nhóm này trong `groups` | SHOP-2-01, Q4 |
| S2-AC6 (link cũ) | nhóm "Tôm" slug `tom` đã rỗng sau khi chuyển món | Khách mở `/shop/?group=tom` | trang trống có gợi ý các mục cấp 1 hiện có và nút "Liên hệ chúng tôi" (như SHOP-2-03 AC8); không lỗi trang | Q7 |
| S2-AC7 (lỗi mạng) | API catalog lỗi hoặc mất mạng | Khách mở `/shop/?group=tuoi-song` | hiện ErrorState như hiện nay, có nút thử lại; không trắng trang | |
| S2-AC8 (hết hàng) | trong Hải sản có 1 món `stock_level` = `out` | Khách bấm "Tươi sống" | món hết hàng nằm cuối danh sách, nút "Liên hệ chúng tôi"; chỉ hiện 3 mức tồn, không số kg | BR-BH-23 |
| S2-AC9 (giá vốn) | lô của các món có `purchase_rate`, `landed_unit_cost`, hạn dùng, ngày nhập | gọi GET `/api/shop/catalog/` không đăng nhập | mỗi `groups[]` chỉ có `slug`, `name`, `parent_slug`, `sort_order`, `item_count`; mỗi `items[]` chỉ có các khoá trong contract; không có khoá giá vốn, mã lô, ngày nhập, hạn dùng, số kg tồn (test liệt kê đúng tập khoá) | bất biến 1, BR-BH-01 |
| S2-AC10 (quyền) | Khách không đăng nhập | gọi POST, PATCH, DELETE `/api/shop/catalog/` | 405, không đổi dữ liệu | |
| S2-AC11 (biểu tượng) | có nhóm slug `tuoi-song`, `hai-san`, `ngam-tuong` và một slug lạ `xyz` | Khách mở trang chủ | mỗi ô có biểu tượng; slug không nhận ra dùng biểu tượng mặc định, không lỗi console | |
| S2-AC12 (giao diện 360) | màn rộng 360px, Tươi sống có 3 chip con | Khách bấm "Tươi sống" | chip con cuộn ngang hoặc xuống dòng trong khung, trang không có thanh cuộn ngang; ảnh chụp 360 và 1280 đính kèm QA | |
| S2-AC13 (không đụng khách) | — | gọi GET `/api/shop/catalog/` | không có tên, SĐT, địa chỉ của khách nào (phản hồi chỉ là danh mục) | bất biến 9 |

**Contract API dự kiến (giữ tương thích: chỉ thêm khoá, không bỏ khoá cũ):**

```http
GET /api/shop/catalog/
```
```json
200
{
  "groups": [
    {"slug": "tuoi-song", "name": "Tươi sống", "parent_slug": null, "sort_order": 2, "item_count": 6},
    {"slug": "ca", "name": "Cá", "parent_slug": "tuoi-song", "sort_order": 2, "item_count": 2},
    {"slug": "hai-san", "name": "Hải sản", "parent_slug": "tuoi-song", "sort_order": 3, "item_count": 4}
  ],
  "hot_deal_count": 0,
  "items": [
    {"item_code": "CA-THU", "name": "Cá thu", "item_type": "STOCK", "unit": "kg", "price": "150000",
     "stock_level": "in", "min_qty": "1", "qty_step": "0.5",
     "group": {"slug": "ca", "name": "Cá", "parent_slug": "tuoi-song"},
     "is_hot_deal": false, "short_note": "", "image": null}
  ]
}
```
- `groups` phẳng, đã sắp: cấp 1 theo (`sort_order`, `name`), mỗi cha theo sau là các con của nó cùng quy tắc. Nhóm cha có mặt
  khi chính nó hoặc một con có món đang bán có giá; con chỉ có mặt khi có món.
- `hot_deal_count`, `is_hot_deal` do S4 điền; trước khi S4 xong BE trả `0` / `false` để FE dựng sẵn.
- Không thêm mã lỗi mới; `405` cho phương thức khác GET (như hiện nay).
- FE: `/shop/?group=<slug cha>` gồm món của cha và mọi con; `/shop/?group=<slug con>` chỉ con đó.

---

## S3 — Lộc bật hoặc tắt "Hot deal" cho từng món trong ERP  · Must · BE+FE  *(giả định chờ Duy Q2, Q3)*

**Là** Chủ (Lộc), **tôi muốn** bật nhãn Hot deal trên món (có thể đặt ngày kết thúc), **để** đưa món đáng mua lên mục Hot
deal mà món vẫn ở nhóm gốc và giá không bị đổi ngoài ý muốn.

Bối cảnh: UC-4. Thêm vào `Item` trường bật/tắt và ngày kết thúc (migration chỉ thêm). Nhãn chỉ đổi chỗ hiển thị, không đổi
giá; muốn giảm giá dùng Item Price, PricingRule, mã giảm giá như hôm nay. Rule: BR-DM-37, BR-DM-38.
**Ưu tiên Must:** Hot deal là mục cấp 1 đầu tiên Lộc yêu cầu (L).

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| S3-AC1 | Chủ đăng nhập, món `CA-THU` chưa có nhãn | bật "Hot deal", không đặt ngày kết thúc, lưu | `is_hot_deal` = true, `hot_deal_until` = null; AuditLog `update_item` ghi tên trường đã đổi `["is_hot_deal"]` | BR-DM-37, BR-PQ-04 |
| S3-AC2 | như AC1 | bật "Hot deal", ngày kết thúc 31/12/2026, lưu | `hot_deal_until` = `2026-12-31` (hiểu là hết ngày theo giờ Việt Nam) | BR-DM-37 |
| S3-AC3 | `CA-THU` đang có nhãn, ngày kết thúc 31/12 | Chủ tắt "Hot deal", lưu | `is_hot_deal` = false, `hot_deal_until` tự về null; AuditLog ghi `["is_hot_deal", "hot_deal_until"]` | BR-DM-37 |
| S3-AC4 (lỗi, ngày qua) | hôm nay 12/12/2026 giờ Việt Nam | Chủ đặt ngày kết thúc 11/12/2026 | 400, báo "Ngày kết thúc phải từ hôm nay trở đi."; không lưu | |
| S3-AC5 (lỗi, ngày không có nhãn) | món chưa bật nhãn | gửi `hot_deal_until` mà `is_hot_deal` = false | 400, báo "Chỉ đặt ngày kết thúc khi bật Hot deal."; không lưu | |
| S3-AC6 (không đổi giá) | `CA-THU` có giá hiệu lực 150.000 đ/kg và một PricingRule đang chạy | Chủ bật rồi tắt nhãn | giá hiệu lực, Item Price, PricingRule trước và sau **bằng nhau**; không tạo bản ghi giá mới | BR-DM-02, BR-DM-37 |
| S3-AC7 (combo) | có combo đang bán | Chủ bật nhãn cho combo | lưu được như món thường | BR-DM-37 |
| S3-AC8 (quyền) | Quản lý, NV kho, NV giao, Nhân viên gọi xác nhận đăng nhập | gọi PATCH `/api/catalog/items/<id>/` với `is_hot_deal` | 403, nhãn không đổi, không có AuditLog; trên ERP không thấy ô bật Hot deal ở chế độ sửa | BR-PQ, Q3 26/09 |
| S3-AC9 (giá vốn) | Quản lý (không có `view_costprice`) và Chủ gọi GET món | đọc phản hồi | phản hồi thêm đúng 2 khoá `is_hot_deal`, `hot_deal_until`; không thêm khoá giá vốn hay lô nào cho bất kỳ vai; form Hot deal không hiện giá vốn (cảnh báo dưới giá vốn là Q11, để sau) | bất biến 1 |
| S3-AC10 | có 2 món bật nhãn | Chủ mở danh sách món ERP | món có nhãn hiện huy hiệu "Hot deal" (kèm ngày kết thúc nếu có) | |

**Contract API dự kiến:**

```http
PATCH /api/catalog/items/7/
{"is_hot_deal": true, "hot_deal_until": "2026-12-31"}
```
```json
200
{"id": 7, "code": "CA-THU", "...": "các khoá hiện có giữ nguyên",
 "is_hot_deal": true, "hot_deal_until": "2026-12-31"}
```
- Lỗi: `400 {"hot_deal_until": ["Ngày kết thúc phải từ hôm nay trở đi."]}` ·
  `400 {"hot_deal_until": ["Chỉ đặt ngày kết thúc khi bật Hot deal."]}` · `403` cho vai không có `change_item`.
- "Hôm nay" tính bằng `today_in_vietnam()`.

---

## S4 — Khách xem mục Hot deal trên Shop  · Must · BE+FE  *(giả định chờ Duy Q2, Q3)*

**Là** Khách, **tôi muốn** thấy mục "Hot deal" đứng đầu danh mục, **để** nhanh chóng xem các món vựa đang đẩy.

Bối cảnh: UC-3 luồng 1, UC-4. Hot deal không phải nhóm nên API trả cờ trên món và số đếm riêng; FE vẽ ô "Hot deal" đứng trước
mọi ô cấp 1. Rule: BR-DM-34, BR-DM-37, BR-DM-38, BR-BH-23.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| S4-AC1 | `CA-THU` (nhóm Cá) và `GHE-XANH` (nhóm Hải sản) bật nhãn, chưa hết hạn | Khách mở trang chủ | ô "Hot deal" đứng **đầu** dãy ô cấp 1, số món = 2; `hot_deal_count` = 2 | BR-DM-34 |
| S4-AC2 | như AC1 | Khách bấm "Hot deal" (`/shop/?deal=hot`) | thấy đúng `CA-THU`, `GHE-XANH`; mỗi món có huy hiệu "Hot deal" | BR-DM-37 |
| S4-AC3 | như AC1 | Khách bấm "Tươi sống" rồi "Cá" | `CA-THU` **vẫn có** trong cả hai danh sách (món không rời nhóm gốc) | BR-DM-37 |
| S4-AC4 (rỗng) | không món nào có nhãn còn hiệu lực | Khách mở trang chủ, rồi mở `/shop/?deal=hot` | không có ô "Hot deal"; trang `/shop/?deal=hot` trống có gợi ý các mục cấp 1 và "Liên hệ chúng tôi" | Q2 |
| S4-AC5 (hết hạn) | `CA-THU` có `hot_deal_until` = 12/12/2026 | gọi API lúc 23:59 ngày 12/12 giờ VN, rồi lúc 00:00 ngày 13/12 giờ VN (17:00 UTC ngày 12/12) | lần đầu `is_hot_deal` = true; lần sau `is_hot_deal` = false, món không còn ở mục Hot deal, giá không đổi; dữ liệu DB không cần job nào sửa | BR-DM-37 |
| S4-AC6 (không gạch giá) | `CA-THU` có nhãn, giá hiệu lực 150.000 đ/kg | Khách xem món ở mục Hot deal và ở nhóm Cá | cùng một giá 150.000 đ/kg; không có giá gạch, không chữ "% giảm"; thêm vào giỏ từ hai chỗ ra cùng giá | BR-DM-38 |
| S4-AC7 (ngừng bán) | món có nhãn nhưng ngừng bán hoặc không có giá hiệu lực | gọi API, mở Shop | món không có trong `items`, không đếm vào `hot_deal_count` | SHOP-2-01 |
| S4-AC8 (hết hàng) | món có nhãn, `stock_level` = `out` | Khách mở mục Hot deal | món nằm cuối danh sách, nút "Liên hệ chúng tôi" | BR-BH-23 |
| S4-AC9 (giá vốn, không suy từ lô) | món `TOM-SU-1` **không** bật nhãn nhưng có lô cận hạn và tồn nhiều | gọi GET `/api/shop/catalog/` | `TOM-SU-1` có `is_hot_deal` = false; phản hồi không có khoá hạn dùng, ngày nhập, mã lô, giá vốn; code tính `is_hot_deal` chỉ đọc 2 trường của `Item` (test chứng minh đổi lô không đổi cờ) | BR-DM-38, bất biến 1 |
| S4-AC10 (quyền) | Khách không đăng nhập | gọi PATCH `/api/catalog/items/<id>/` với `is_hot_deal` | 401 hoặc 403, nhãn không đổi | BR-PQ |

**Contract API dự kiến:** dùng chung `GET /api/shop/catalog/` ở S2: điền `hot_deal_count` (số món đang bán, có giá, có nhãn
còn hiệu lực) và `items[].is_hot_deal`. Nhãn còn hiệu lực = `is_hot_deal` và (`hot_deal_until` rỗng hoặc ≥ `today_in_vietnam()`).
Không thêm endpoint, không thêm mã lỗi. Chữ "Hot deal" trên Shop lấy theo BR-DM-34 (L). URL `/shop/?deal=hot` là đề xuất; Tech
Lead có thể đổi trong 02b nhưng không được dùng `?group=hot-deal` (dễ trùng slug nhóm thật).

---

## S5 — Combo chỉ một cách lọc trên Shop  · Should · BE+FE  *(giả định chờ Duy Q9)*

**Là** Khách, **tôi muốn** bấm "Combo" ở đâu cũng ra cùng một danh sách, **để** không thấy hai kết quả khác nhau cho cùng một
mục.

Bối cảnh: `01-analysis.md` mục 7.3. Slug `combo` hiện đi `/shop/?type=combo` (lọc theo loại BUNDLE). Khi có nhóm "Combo" thật
dưới Tươi sống thì hai cách lọc có thể lệch. Giả định: lọc theo **nhóm**; link `?type=combo` cũ vẫn chạy. **Should:** chỉ lệch khi
dữ liệu xếp sai; S7 xếp mọi combo vào nhóm Combo nên v1 vẫn dùng được nếu lùi.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| S5-AC1 | có nhóm slug `combo` dưới Tươi sống chứa 2 combo đang bán | Khách bấm chip "Combo" | URL là `/shop/?group=combo`, thấy đúng 2 combo đó | BR-DM-34 |
| S5-AC2 (link cũ) | như AC1 | Khách mở `/shop/?type=combo` | thấy cùng 2 combo như AC1 (đưa về `?group=combo` hoặc lọc ra cùng tập) | |
| S5-AC3 (không có nhóm Combo) | không có nhóm slug `combo` nhưng có combo đang bán | Khách mở `/shop/?type=combo` | vẫn lọc theo loại combo như hiện nay, không trang lỗi | |
| S5-AC4 (lỗi dữ liệu) | một combo đang bán nằm ở nhóm "Cá" thay vì "Combo" | Khách bấm chip "Combo" | combo đó **không** hiện ở Combo mà hiện ở Cá (nhóm là nguồn duy nhất); S7 có bước kiểm để không xảy ra | BR-DM-35 |
| S5-AC5 (giá vốn) | — | gọi API Shop | không thêm khoá nào ngoài contract S2 | bất biến 1 |

Ghi chú: Tech Lead chốt cách làm ở 02b; nếu chọn lọc theo loại thì PO sửa AC1, AC4 trước khi dev làm.

---

## S6 — ERP nhắc khi gắn món vào mục cha có mục con  · Should · BE+FE  *(giả định chờ Duy Q6)*

**Là** Chủ (Lộc), **tôi muốn** được nhắc khi đặt món thẳng vào "Tươi sống", và thấy nhóm dạng "Tươi sống › Cá" khi chọn,
**để** không xếp nhầm món làm khách không thấy món ở mục con.

Bối cảnh: UC-2. Cho lưu nhưng nhắc. File Excel hàng bán giữ cột "Nhóm hàng" theo tên (BR-DM-27…33), cần hồi quy. **Should:**
thiếu thì vẫn bán được, chỉ dễ xếp nhầm.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| S6-AC1 | Tươi sống có con Combo, Cá, Hải sản | Chủ mở form món, mở ô chọn nhóm | nhóm hiện dạng "Tươi sống › Cá", theo thứ tự cây của S1 | BR-DM-35 |
| S6-AC2 (nhắc) | như AC1 | Chủ chọn nhóm "Tươi sống" cho món | hiện câu nhắc "Món này chỉ hiện khi khách bấm Tươi sống, không hiện ở Combo, Cá, Hải sản."; vẫn bấm Lưu được và lưu đúng | Q6 |
| S6-AC3 | "Ngâm tương" không có nhóm con | Chủ chọn "Ngâm tương" | không hiện câu nhắc | Q6 |
| S6-AC4 (file Excel, hồi quy) | có nhóm cấp 2 "Hải sản" dưới Tươi sống | Chủ tải file hàng bán, cột "Nhóm hàng" = "Hải sản" cho `TOM-SU-1` | món chuyển sang nhóm Hải sản; AuditLog ghi như hiện nay | BR-DM-27…32 |
| S6-AC5 (file Excel, lỗi) | file ghi "Nhóm hàng" = "Hải sản tươi" (chưa có) | Chủ tải file | lỗi theo dòng, không ghi dòng nào | BR-DM-31 |
| S6-AC6 (file Excel, combo) | file đổi nhóm của một combo | Chủ tải file | bị chặn như hiện nay; đổi ở form combo | BR-DM-33 |
| S6-AC7 (quyền) | Quản lý đăng nhập | gọi PATCH `/api/catalog/items/<id>/` đổi `item_group` | 403, nhóm của món không đổi | BR-PQ |

Ghi chú: câu nhắc dựa vào `child_count` (contract S1); BE chỉ cần test hồi quy file Excel, không thêm API.

---

## S7 — Dựng cây và chuyển 6 món trên staging, rồi production khi Duy duyệt  · Must · Vận hành (điều phối viên + Lộc, không code)

**Là** Chủ (Lộc), **tôi muốn** cây danh mục mới có đủ món thật, **để** khách thấy đúng Hot deal · Tươi sống · Ngâm tương.

Bối cảnh: UC-1, UC-2, bảng ánh xạ `01-analysis.md` mục 7.2. **Không** viết data migration cứng tên nhóm (tên trên staging và
production khác nhau). Làm bằng màn ERP hoặc file Excel. **Production chặn** tới khi Lộc chốt tên mục cấp 1 (Q1) và Duy duyệt.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| S7-AC1 | S1 tới S6 đã lên staging | dựng cây theo BR-DM-34 và chuyển món theo bảng 7.2 | Shop staging: ô cấp 1 lần lượt Hot deal (nếu có món bật nhãn) · Tươi sống; trong Tươi sống chip Combo (nếu có combo) · Cá · Hải sản; Cá có `CA-THU`, `CA-HOI-NU`; Hải sản có `TOM-SU-1`, `MUC-ONG`, `BACH-TUOC`, `GHE-XANH` | BR-DM-34 |
| S7-AC2 | như AC1 | mở `/shop/?group=ca` | chạy như trước (slug `ca` giữ nguyên) | |
| S7-AC3 | nhóm cũ Tôm; Mực, bạch tuộc; Cua ghẹ đã rỗng | mở ERP màn Nhóm hàng và Shop | nhóm cũ vẫn còn trong ERP (không xoá); không hiện trên Shop | Q5 |
| S7-AC4 (tiền không đổi) | chụp số báo cáo lãi lỗ kỳ hiện tại, giá hiệu lực và mức tồn của 6 món **trước** khi chuyển | chuyển xong, chụp lại | mọi số **bằng nhau**; ảnh chụp chỉ ở môi trường có quyền, không đưa ra Shop, không chứa dữ liệu khách | bất biến 1, BR-BC |
| S7-AC5 (không migration cứng tên) | diff của S1 tới S6 | soát code | không có migration dữ liệu nào chứa tên nhóm hay mã món | bất biến 8 |
| S7-AC6 (chặn production) | Lộc chưa chốt tên mục cấp 1 (Q1) hoặc Duy chưa duyệt | — | không dựng cây trên production; trạng thái sheet FIX WEB dòng 11 để "Ready UAT" | Q1 |
| S7-AC7 (quyền) | người làm trên production là Chủ (hoặc Duy bằng tài khoản Chủ theo quy trình vận hành) | — | không dùng tài khoản vai khác, không sửa thẳng DB | BR-PQ |

---

## Thứ tự làm đề xuất

1. **S1** (BE ∥ FE theo contract S1). Lý do: cây và thứ tự là nền cho mọi story.
2. **S2 ∥ S3** (sau S1; mỗi story BE ∥ FE theo contract). S2 và S3 đụng file khác nhau (`shop_api.py` + Shop FE và `Item` +
   form món ERP), chỉ chung migration app `catalog` nên Tech Lead xếp số migration trước.
3. **S4** (sau S2, S3): ghép cờ Hot deal vào API và Shop.
4. **S5, S6** (Should, làm song song sau S2 / S1).
5. **S7** vận hành trên staging → Ready UAT → Lộc chốt Q1 + Duy duyệt → production.

## Để sau (ngoài phạm vi v1)

- Đưa slug cũ `tom`, `muc…`, `cua-ghe` thẳng về mục Hải sản (Q7): cần viết cứng slug là dữ liệu; trang trống có gợi ý là đủ ở v1.
- Cột Hot deal trong file Excel hàng bán (Q10).
- Cảnh báo trong ERP khi giá món Hot deal thấp hơn giá vốn, chỉ người có `view_costprice` thấy (Q11).
- Giá gạch, "% giảm", đếm ngược cho Hot deal (cần `legal-vn`, BR-DM-38).
- Bán món ngâm tương: quy trình chế biến, giá vốn từ lô nguyên liệu, đơn vị hũ/hộp, giấy tờ an toàn thực phẩm (Q8, việc Lộc).

## Rủi ro / phụ thuộc

- **01-analysis chưa duyệt.** Duy chọn "Hot deal là nhóm" thì bỏ S3, S4 (giảm khoảng 1/3 khối lượng).
- **Tên "Tươi sống" có thể sai sự thật về hàng hoá** (decisions 14/11 ghi hàng web là cấp đông). Code không viết cứng tên nên
  đổi tên không tốn code, nhưng production phải chờ Lộc (S7-AC6). Lộc giữ tên thì nên nhờ `legal-vn` xem có cần câu ghi chú.
- Mock FE và e2e (`frontend/e2e/run_shop_e2e.py`) đang giả định nhóm Cá/Tôm/Mực: S2 và S4 phải sửa cùng lúc, không để e2e đỏ.
- S2 và S3 cùng thêm migration vào app `catalog`: phải xếp thứ tự để không xung đột.
- Ranh giới quyền: Quản lý không đổi nhóm, không bật Hot deal (giữ Q3 26/09, PA). Duy muốn uỷ cho Quản lý thì là quyết định mới.

## Câu hỏi cho Duy

1. Duyệt `01-analysis.md` và ba giả định 🔴: Q1 (hỏi Lộc về "Tươi sống"), Q2 (Hot deal là **nhãn**), Q3 (không gạch giá ở v1)?
2. S5 và S6 để **Should** (làm trong đợt nếu kịp), anh đồng ý không?
3. URL mục Hot deal trên Shop là `/shop/?deal=hot`, anh có muốn chữ khác không?
