# Đổi tên và chia lại danh mục Shop (Hot deal, Tươi sống, Ngâm tương) — Phân tích nghiệp vụ

```mermaid
flowchart TD
  A["Lộc gửi yêu cầu trên sheet FIX WEB dòng 11"] --> B{"Hàng có thật là tươi sống không?"}
  B -- "chưa rõ" --> B1["Hỏi Lộc, chưa đặt tên Tươi sống"]
  B -- "Lộc xác nhận" --> C["Dựng cây hai cấp trong ERP"]
  C --> C1["Tươi sống gồm Combo, Cá, Hải sản"]
  C --> C2["Ngâm tương là nhóm riêng, chưa có món"]
  C1 --> D["Chuyển món cũ sang nhóm mới"]
  D --> E{"Hot deal là nhóm hay nhãn?"}
  E -- "nhãn, khuyên dùng" --> F["Lộc tự chọn món đang có deal, món vẫn ở nhóm gốc"]
  E -- "nhóm" --> G["Món chỉ ở một nhóm, rời khỏi Tươi sống"]
  F --> H["Shop hiện ba mục theo thứ tự Lộc muốn"]
  G --> H
  H --> I{"Duy duyệt phân tích?"}
  I -- "duyệt" --> J["PO viết story"]
  I -- "sửa" --> A
```

> BA · 2026-12-12 · Trạng thái: **CHỜ DUYỆT**

## 1. Yêu cầu gốc

> "Đặt tên và chia lại danh mục như sau: Hot deal, Tươi sống, ngâm tương. Trong Tươi sống bao gồm: + Combo + Cá + Hải sản"

Nguồn: Lộc, sheet FIX WEB dòng 11 (web bán hàng), Duy chuyển cho đội ngày 12/12. Nhãn **(L)**: tên và cách chia là yêu cầu
thật của Lộc, không tự sửa; chỉ hỏi lại chỗ mơ hồ hoặc chỗ đụng luật.

## 2. Tóm tắt

**Khách mua online** cần thấy danh mục Shop chia theo cách Lộc bán hàng (**Hot deal · Tươi sống · Ngâm tương**, trong
Tươi sống có **Combo · Cá · Hải sản**) để tìm món nhanh hơn; **Lộc** cần tự xếp món vào các mục đó trong ERP mà không
nhờ IT.

## 3. Bối cảnh trong hệ thống

### 3.1 Hiện trạng code (đã đọc, 12/12)

| Chỗ | Đang làm gì | Nguồn |
|---|---|---|
| Model `ItemGroup` | Có sẵn `name` (duy nhất), `parent` (nhóm cha, tự trỏ, `PROTECT`) và `slug` (duy nhất, tự sinh từ tên, **không đổi khi đổi tên**). **Không có** trường thứ tự hiển thị; sắp theo tên. | `backend/apps/catalog/models/items.py` |
| `Item.item_group` | Mỗi món thuộc **đúng một** nhóm (FK bắt buộc, `PROTECT`). | như trên |
| API Shop `GET /api/shop/catalog/` | Trả `groups` **phẳng** (`slug`, `name`, `item_count`), chỉ nhóm có ít nhất 1 món đang bán có giá, sắp theo tên; mỗi món trả `group {slug, name}` của chính nhóm nó. **Bỏ qua `parent`.** | `backend/apps/catalog/items/shop_api.py` (không nằm ở `apps/content/public`, nơi đó chỉ phục vụ CMS) |
| API ERP `item-groups` | CRUD nhóm, có `parent`, `parent_name`, `item_count`, sửa slug (SHOP-2b-02), chống vòng cha-con (N13-3). **Không giới hạn số cấp.** | `backend/apps/catalog/items/serializers.py` |
| ERP màn Nhóm hàng | Danh sách có cột "Nhóm cha", lọc theo nhóm cha; form tạo/sửa có chọn nhóm cha và slug. | `erp-console/features/catalog/components/ItemGroupList.tsx`, `ItemGroupModal.tsx` |
| File Excel hàng bán | Cột "Nhóm hàng" theo **tên**; nhóm chưa có thì báo lỗi, không tự tạo; combo không đổi nhóm bằng file. | `backend/apps/catalog/item_files/plan.py`, BR-DM-27…33 |
| Shop trang chủ và `/shop/` | Ô danh mục và chip lấy từ `groups`; lọc `/shop/?group=<slug>` **khớp đúng slug nhóm của món** (không gồm nhóm con). Riêng slug `combo` đi `/shop/?type=combo` (lọc theo loại BUNDLE, không theo nhóm). Biểu tượng suy từ tiền tố slug (`ca*`, `tom*`, `muc*`, `cua*`/`ghe*`, `combo*`). | `frontend/features/catalog/catalogView.ts`, `groupIcon.ts`, `components/shopLinks.ts`, `features/home/components/HomeScreen.tsx` |
| Báo cáo lãi lỗ, kho, đơn | **Không** dùng nhóm hàng trong code nghiệp vụ (chỉ trong test). Đổi nhóm không đổi số liệu tiền hay tồn. | grep `item_group` ở `reports`, `sales`, `inventory`, `purchasing` |
| Khuyến mãi hiện có | `PricingRule` (ưu đãi một tầng theo món hoặc theo đơn) và `Voucher` (mã giảm giá). **Không có** trường "giá gốc / giá gạch", không có cờ "nổi bật/deal" trên món. | `backend/apps/catalog/models/pricing.py`, `vouchers.py` |

Món đang bán trên Shop production (theo GUI-09, 15/11): `CA-THU` Cá thu, `CA-HOI-NU` Cá hồi Na Uy, `TOM-SU-1` Tôm sú
loại 1, `MUC-ONG` Mực ống, `BACH-TUOC` Bạch tuộc, `GHE-XANH` Ghẹ xanh (cùng `TEST-5K`, món thử). Nhóm trên Shop theo
người giao việc: **Cá · Tôm · Mực, bạch tuộc · Cua ghẹ** (tên nhóm là dữ liệu, chưa đối chiếu trực tiếp DB production;
staging còn nhóm demo "Hải sản" do `seed_demo` tạo, chứa cả 6 món).

**Không có món "ngâm tương" nào** trong code, seed, mock hay danh sách ảnh của đợt Shop.

**Ghi chú về URL:** `?chuyen-muc=` là lọc chuyên mục **bài viết** kiểu cũ (nay `/blog/?category=`), không phải danh mục
hàng. Danh mục hàng dùng `/shop/?group=<slug>` (SHOP-2-01, SHOP-2-03).

### 3.2 Định vị trong spec

- Quy trình **P-01** (danh mục, giá, combo) và phần hiển thị của **P-05** (Shop).
- Rule liên quan: BR-DM-01 (đơn vị bán kg/combo), BR-DM-02 (giá chỉ từ Item Price), BR-DM-04…06 (combo), BR-DM-08 và
  BR-DM-17…24 (ưu đãi, mã giảm giá), BR-DM-25 (chữ công khai trên Shop), BR-DM-27…33 (file hàng bán), BR-BH-23 (3 mức tồn).
- Quyết định ràng buộc:
  - decisions **2026-11-14**: "Hàng trên web **đã là hải sản cấp đông**, gốc vấn đề là Shop thiếu nhóm hàng… Không thêm
    loại hàng hay đơn vị bán mới." → **Mâu thuẫn với tên "Tươi sống"** (xem Q1).
  - decisions **2026-10-10/11**: Shop không hiện ngày nhập, mã lô, số kg tồn; chữ công khai theo BR-DM-25; URL Shop
    tiếng Anh, slug là dữ liệu.
  - decisions **2026-10-10**: mã giảm giá một tầng, trần 50%, không cộng dồn (giữ nguyên, Hot deal không được lách luật này).

## 4. Tác nhân và quyền

| Tác nhân | Group | Làm được gì | Quyền cần |
|---|---|---|---|
| Khách | (không đăng nhập) | Xem danh mục, bấm mục cha/con, lọc món | `AllowAny`, chỉ đọc |
| Chủ (Lộc) | `owner` | Tạo, đổi tên, đổi nhóm cha, đổi thứ tự nhóm; chuyển món sang nhóm khác; chọn món vào Hot deal | Tầng 1 `add/change_itemgroup`, `change_item` (hiện chỉ Chủ). Nếu Hot deal kèm hạ giá: "Sửa giá bán" hoặc tạo `PricingRule` (Chủ, uỷ được) |
| Quản lý | `manager` | Xem nhóm; **không** đổi nhóm của món (giữ ranh giới Q3 26/09: Quản lý không sửa tên, ẩn/hiện, giá) | Theo phân quyền hiện có, không mở thêm (PA) |
| NV kho, NV giao, NV gọi xác nhận | `warehouse_staff`, `delivery_staff`, `customer_service` | Không đổi gì | — |
| Hệ thống | — | Ẩn nhóm không có món đang bán; gộp món nhóm con khi khách bấm nhóm cha | — |

## 5. Use case

### UC-1 Lộc dựng cây danh mục mới trong ERP
- **Tiền điều kiện:** Lộc đăng nhập vai Chủ; Q1, Q2 đã có câu trả lời.
- **Luồng chính:**
  1. Lộc mở màn Nhóm hàng, tạo nhóm cấp 1 "Tươi sống" và "Ngâm tương" (không chọn nhóm cha).
  2. Lộc tạo hoặc sửa nhóm cấp 2 "Combo", "Cá", "Hải sản" với nhóm cha "Tươi sống".
  3. Lộc đặt thứ tự hiển thị: cấp 1 là Hot deal → Tươi sống → Ngâm tương; trong Tươi sống là Combo → Cá → Hải sản.
  4. Hệ thống lưu, ghi AuditLog như mọi lần sửa danh mục.
- **Luồng thay thế:** 2a. Đã có nhóm "Cá" thì chỉ gắn nhóm cha "Tươi sống", **giữ nguyên slug `ca`** để link cũ còn sống.
- **Ngoại lệ:**
  - Tên trùng nhóm khác (kể cả nhóm demo "Hải sản" trên staging) → báo "Tên nhóm đã có", Lộc chọn đổi tên nhóm cũ hoặc dùng lại nhóm đó.
  - Chọn nhóm cha là nhóm cấp 2 (thành 3 cấp) → chặn, báo "Danh mục Shop chỉ có hai cấp" (BR-DM-35, PA).
  - Chọn chính nó hoặc nhóm con làm cha → chặn (đã có, N13-3).
  - Tên nhóm có SĐT, giá, tên nhà cung cấp → chặn như chữ công khai (BR-DM-36, PA).
- **Hậu điều kiện:** Cây danh mục có tối đa 2 cấp, có thứ tự; Shop chưa đổi gì cho tới khi có món trong nhóm mới.

### UC-2 Lộc chuyển món cũ sang nhóm mới
- **Tiền điều kiện:** UC-1 xong.
- **Luồng chính:**
  1. Lộc sửa từng món (form ERP) hoặc tải file Excel hàng bán, đổi cột "Nhóm hàng" theo bảng ánh xạ mục 7.2.
  2. Hệ thống lưu nhóm mới cho món, ghi AuditLog (trước → sau).
  3. Shop lần tải sau hiện món dưới nhóm mới.
- **Luồng thay thế:** 1a. Combo không đổi nhóm bằng file (BR-DM-33) → đổi ở form combo.
- **Ngoại lệ:**
  - Gắn món vào nhóm cha có nhóm con (vd thẳng vào "Tươi sống") → **cho lưu** nhưng ERP nhắc "Món này chỉ hiện khi khách bấm Tươi sống, không hiện ở Combo, Cá, Hải sản" (PA, Q6).
  - File ghi tên nhóm chưa có → lỗi theo dòng, không ghi dòng nào (BR-DM-31, giữ).
- **Hậu điều kiện:** Nhóm cũ (Tôm; Mực, bạch tuộc; Cua ghẹ) còn trong ERP nhưng không còn món → **tự ẩn khỏi Shop**. Không xoá nhóm (PA, Q5).

### UC-3 Khách duyệt danh mục mới trên Shop
- **Tiền điều kiện:** Có ít nhất một món đang bán, có giá, trong nhóm.
- **Luồng chính:**
  1. Khách mở trang chủ hoặc `/shop/`, thấy các mục cấp 1 theo thứ tự Lộc đặt (Hot deal, Tươi sống, Ngâm tương).
  2. Khách bấm "Tươi sống" → thấy **mọi món của Combo, Cá, Hải sản** cùng các chip con Combo · Cá · Hải sản.
  3. Khách bấm "Cá" → chỉ món nhóm Cá.
  4. Số món cạnh mỗi mục đếm đúng (mục cha = tổng món các nhóm con + món gắn thẳng vào cha).
- **Luồng thay thế:**
  - 1a. Ngâm tương chưa có món → **không hiện** mục Ngâm tương (giữ luật hiện nay "chỉ nhóm có món") (PA, Q4).
  - 1b. Hot deal không có món nào đang deal → không hiện mục Hot deal.
  - 2a. Nhóm con nào không có món thì không hiện chip đó.
- **Ngoại lệ:**
  - Link cũ `/shop/?group=tom` (nhóm đã rỗng) → trang trống có gợi ý các mục còn lại và "Liên hệ chúng tôi" (đã có, SHOP-2-03 AC8). Khuyên thêm: slug cũ đã biết thì đưa về mục Hải sản (Q7).
  - Catalog lỗi mạng → ErrorState như hiện nay.
  - Món hết hàng → vẫn hiện trong mục, ở cuối, nút "Liên hệ chúng tôi" (BR-BH-23, giữ).
- **Hậu điều kiện:** Không đổi giỏ, đơn, giá, tồn.

### UC-4 Lộc đưa món vào hoặc rút khỏi Hot deal (theo phương án khuyên ở Q2: nhãn)
- **Tiền điều kiện:** Món đang bán, có giá hiệu lực.
- **Luồng chính:**
  1. Lộc mở món trong ERP, bật "Hot deal" (tuỳ chọn ngày kết thúc, Q3).
  2. Hệ thống lưu, ghi AuditLog.
  3. Shop hiện món ở mục Hot deal **và vẫn ở nhóm gốc** (vd Cá thu vừa ở Hot deal vừa ở Tươi sống > Cá).
- **Luồng thay thế:** 1a. Muốn hạ giá thật thì Lộc dùng công cụ sẵn có: đặt giá mới (BR-DM-02/03) hoặc tạo `PricingRule`. Hot deal **không** tự đổi giá.
- **Ngoại lệ:**
  - Hết ngày kết thúc deal → món tự rời mục Hot deal, giá không đổi.
  - Món ngừng bán hoặc hết giá hiệu lực → không hiện ở đâu trên Shop (giữ luật SHOP-2-01).
  - Shop **không** hiện giá gạch hay "% giảm" khi chưa có giá trước khuyến mãi thật (Q3, cần `legal-vn` nếu muốn hiện).
- **Hậu điều kiện:** Giá, giá vốn, tồn không đổi; chỉ đổi chỗ hiển thị.

## 6. Business rule

| Mã | Nội dung | Nhãn | Mới / Sửa / Giữ |
|---|---|---|---|
| BR-DM-34 | Danh mục Shop gồm cấp 1: **Hot deal · Tươi sống · Ngâm tương** (theo thứ tự này); trong Tươi sống có cấp 2: **Combo · Cá · Hải sản** (theo thứ tự này). Tên hiển thị đúng chữ Lộc đặt (viết hoa chữ đầu: "Ngâm tương"). | (L) | Mới |
| BR-DM-35 | Cây nhóm hàng **tối đa 2 cấp**. Bấm nhóm cha hiện món của nhóm cha và mọi nhóm con. Mỗi món vẫn thuộc **đúng một** nhóm. Thứ tự nhóm do Chủ đặt trong ERP, không theo chữ cái. | (PA) | Mới |
| BR-DM-36 | Tên nhóm hàng hiện công khai trên Shop theo luật chữ công khai BR-DM-25 (không giá, SĐT, nhà cung cấp, tên tàu, ngày nhập, mã lô) và **không khẳng định trạng thái hàng trái sự thật** (vd "Tươi sống" khi hàng là cấp đông). | (PA) | Mới (mở rộng BR-DM-25 sang tên nhóm) |
| BR-DM-37 | **Hot deal là nhãn trên món, không phải nhóm.** Món có nhãn vẫn ở nhóm gốc. Nhãn chỉ đổi chỗ hiển thị, **không đổi giá**; muốn giảm giá dùng Item Price hoặc PricingRule hoặc mã giảm giá (BR-DM-02, 08, 17…24). Bật/tắt nhãn: Chủ, ghi AuditLog. | (PA, chờ Q2) | Mới |
| BR-DM-38 | Shop chỉ hiện giá gạch hoặc "% giảm" khi có giá trước khuyến mãi thật trong hệ thống; v1 không hiện. Nhãn Hot deal **không** được suy tự động từ lô cận hạn, ngày nhập hay tồn kho (lộ thông tin lô, trái decisions 10–11/10). | (PA) | Mới |
| BR-DM-25 | Chữ công khai trên Shop | (D) | Giữ (áp thêm cho tên nhóm qua BR-DM-36) |
| BR-DM-01 | Món thường bán theo kg, combo theo combo; không thêm đơn vị bán | (D) | Giữ (món ngâm tương cũng theo luật này, Q8) |
| BR-DM-33 | Combo không đổi nhóm bằng file | (D) | Giữ |
| BR-BH-23 | Shop chỉ 3 mức tồn | (D) | Giữ |
| SHOP-2-01 | API Shop chỉ trả nhóm có món đang bán | (D) | Giữ, mở rộng: trả kèm nhóm cha và thứ tự |

## 7. Tác động dữ liệu và tích hợp

### 7.1 Model và field (mức nghiệp vụ, không thiết kế chi tiết)

- `ItemGroup`: **đã có** `parent` và `slug` → dựng được cây 2 cấp không cần đổi nghĩa field nào. **Cần thêm** một trường
  thứ tự hiển thị (vì thứ tự Lộc muốn không theo chữ cái). Migration chỉ thêm, có mặc định, không đổi nghĩa field cũ (bất biến 8).
- `Item`: theo phương án khuyên ở Q2, **thêm** trường nhãn Hot deal (bật/tắt, có thể kèm ngày kết thúc). Migration chỉ thêm.
  Nếu Duy chọn Hot deal là nhóm thì không cần field mới ở `Item`.
- **Không** dùng data migration viết cứng tên nhóm để chuyển món: tên nhóm trên production và staging khác nhau (staging có
  nhóm demo "Hải sản"). Dựng cây và chuyển 6 món bằng ERP hoặc file Excel hàng bán, làm trên staging trước rồi production (PA, Q5).
- Không đụng `Batch`, `PurchaseReceipt*`, `SalesOrder*`, `StockLedgerEntry`, giá vốn, báo cáo.

### 7.2 Bảng ánh xạ món cũ sang nhóm mới (PA, chờ Lộc xác nhận ở Q1)

| Nhóm cũ | Món | Nhóm mới |
|---|---|---|
| Cá | `CA-THU` Cá thu, `CA-HOI-NU` Cá hồi Na Uy | Tươi sống > **Cá** (giữ nhóm cũ, giữ slug `ca`) |
| Tôm | `TOM-SU-1` Tôm sú loại 1 | Tươi sống > **Hải sản** |
| Mực, bạch tuộc | `MUC-ONG` Mực ống, `BACH-TUOC` Bạch tuộc | Tươi sống > **Hải sản** |
| Cua ghẹ | `GHE-XANH` Ghẹ xanh | Tươi sống > **Hải sản** |
| (combo, nếu có) | mọi món loại Combo | Tươi sống > **Combo** |
| — | (chưa có món) | **Ngâm tương** |
| — | món Lộc chọn | **Hot deal** (nhãn, món vẫn ở nhóm trên) |
| `TEST-5K` | món thử | Lộc/Duy quyết ngừng bán hay để nhóm riêng không hiện (ngoài phạm vi) |

### 7.3 API và màn hình bị ảnh hưởng

| Chỗ | Việc cần (mức "cái gì") |
|---|---|
| API Shop catalog (`apps/catalog/items/shop_api.py`) | Trả nhóm có cấp cha/con và thứ tự; đếm món nhóm cha gồm nhóm con; trả danh sách hoặc cờ Hot deal. Vẫn chỉ trả field công khai (không tồn kg, không giá vốn, không lô). |
| Shop trang chủ, `/shop/` | Ô danh mục cấp 1 theo thứ tự; bấm nhóm cha hiện cả nhóm con và chip con; mục Hot deal; biểu tượng cho slug mới (`hot-deal`, `tuoi-song`, `ngam-tuong`, `hai-san` hiện rơi vào biểu tượng cá mặc định). |
| Lối tắt `combo` → `/shop/?type=combo` | Khi đã có nhóm "Combo" thật (slug `combo`) thì lối tắt này lọc theo **loại** chứ không theo **nhóm**; hai cách phải ra cùng kết quả, hoặc chọn một (Tech Lead quyết, ghi 02b). |
| ERP màn Nhóm hàng | Thêm cột/ô thứ tự; chặn cấp 3; hiện dạng cây hoặc thụt lề cho dễ nhìn. |
| ERP form món | Ô bật Hot deal (nếu chọn phương án nhãn); nhắc khi gắn món vào nhóm cha có nhóm con. |
| File Excel hàng bán | Giữ cột "Nhóm hàng" theo tên; tên nhóm cấp 2 là duy nhất nên không mơ hồ. Cột Hot deal: để sau (🟢). |
| Mock FE và e2e | Mock catalog và ca e2e đang giả định nhóm Cá/Tôm/Mực phải cập nhật. |
| Bên thứ ba | Không. |

## 8. Rủi ro Cá Về

| Mảng | Đánh giá |
|---|---|
| **Chữ công khai, sự thật hàng hoá** | **Rủi ro lớn nhất.** decisions 14/11 ghi hàng trên web là **hải sản cấp đông**. Đặt mục "Tươi sống" cho hàng cấp đông là thông tin sai về hàng hoá cho người tiêu dùng; BR-DM-25 đã cấm khẳng định về cấp đông/sơ chế khi Lộc chưa xác nhận. Phải hỏi Lộc trước (Q1). Nếu Lộc giữ tên, ghi nhận là (L) và nhờ `legal-vn` xem có cần câu ghi chú. |
| Giá vốn (bất biến 1) | Thấp nếu Hot deal do Lộc chọn tay. **Cao** nếu Hot deal tự tính từ lô cận hạn hoặc giá dưới giá vốn: lộ tuổi lô và gợi ý biên lãi ra Shop. Khuyên cấm suy tự động (BR-DM-38). Serializer Shop vẫn dựng dict tường minh. |
| Khuyến mãi và pháp lý | "Hot deal" có giá gạch hoặc % giảm mà không có giá trước khuyến mãi thật dễ thành quảng cáo gây nhầm; giảm giá còn chịu trần 50% (BR-DM-21, NĐ 239/2026 chờ luật sư). V1 khuyên không gạch giá. |
| Dữ liệu cá nhân (bất biến 9) | Không đụng. Không thu field khách mới. |
| Phân quyền | Đổi nhóm của món và nhãn Hot deal là sửa món → Chủ (giữ ranh giới Q3 26/09). Không mở quyền mới cho Quản lý (PA). |
| Chứng từ, AuditLog | Không xoá nhóm cũ (dù nhóm không phải chứng từ, giữ để lịch sử AuditLog và link cũ còn nghĩa). Đổi nhóm, đổi cha, bật/tắt Hot deal ghi AuditLog. |
| FEFO, tồn | Không ảnh hưởng: nhóm hàng không tham gia giữ chỗ, xuất kho hay báo cáo. |
| Tiền | Không đổi giá, giá vốn, lãi lỗ. Hot deal không tự đổi giá. |
| Link khách đã lưu | Slug không đổi khi đổi tên. Nhóm Tôm, Mực, Cua ghẹ rỗng thì link cũ ra trang trống (đã có xử lý); khuyên chuyển về Hải sản (Q7). |
| Món ngâm tương (sau này) | Là hàng **chế biến**: có thể cần giấy an toàn thực phẩm hoặc tự công bố sản phẩm (việc của Lộc), hạn dùng ngắn, hay bán theo hũ/hộp (trái BR-DM-01), có thể vựa tự làm từ cá của lô (hệ thống **chưa có** quy trình chế biến chuyển giá vốn từ lô nguyên liệu). Không chặn việc tạo mục, nhưng chặn việc bán món (Q8). |

## 9. Ngoài phạm vi

- Quy trình chế biến (cá lô → món ngâm tương), chuyển giá vốn giữa lô; đơn vị bán theo hũ/hộp.
- Giá gạch, "% giảm", đồng hồ đếm ngược trên Shop.
- Hot deal tự động theo lô cận hạn hoặc tồn nhiều.
- Cột Hot deal trong file Excel hàng bán.
- Xoá nhóm cũ, gộp nhóm, đổi slug hàng loạt.
- Món `TEST-5K` trên production (việc vận hành riêng).
- Thủ tục pháp lý cho hàng ngâm tương (việc của Lộc; IT chỉ nhắc).

## 10. Câu hỏi mở

| # | Mức | Câu hỏi | Mặc định PA đề xuất |
|---|---|---|---|
| Q1 | 🔴 | Hàng đang bán trên web có thật là **tươi sống** không? decisions 14/11 ghi "hàng trên web đã là hải sản cấp đông". Nếu là cấp đông, đặt mục "Tươi sống" là ghi sai về hàng hoá. Anh hỏi Lộc giúp em: giữ tên "Tươi sống", hay đổi thành "Hải sản" / "Tươi và cấp đông" / tên khác? | **Khuyên:** hỏi Lộc; nếu hàng là cấp đông thì đổi tên mục cấp 1 (vd "Hải sản tươi và cấp đông"), giữ nguyên cách chia bên trong. Nếu Lộc khẳng định có hàng tươi sống thật thì giữ tên, ghi (L). |
| Q2 | 🔴 | **"Hot deal" là nhóm hay nhãn?** Mỗi món chỉ thuộc một nhóm, nên nếu Hot deal là nhóm thì món vào Hot deal sẽ **rời khỏi** Tươi sống > Cá. Nếu là nhãn thì món hiện ở cả hai chỗ. | **Khuyên: nhãn** do Lộc bật tay trên từng món (có ngày kết thúc tuỳ chọn), không đổi giá, món vẫn ở nhóm gốc. Phương án B (rẻ hơn, không đổi model món): Hot deal là nhóm cấp 1 thường, chấp nhận món rời nhóm gốc. |
| Q3 | 🔴 | **Hot deal có phải là giảm giá thật không?** Có hiện giá cũ gạch ngang, "% giảm", hay chỉ là mục "món đang đáng mua"? Hệ thống chưa có giá trước khuyến mãi; ưu đãi tự động (PricingRule) và mã giảm giá đã có. | **Khuyên:** v1 Hot deal chỉ là chỗ hiển thị, giá là giá niêm yết hiện hành; muốn giảm thì Lộc đặt giá mới hoặc tạo ưu đãi như hôm nay. Không gạch giá, không tự lấy từ lô cận hạn. Muốn gạch giá thì làm sau, có `legal-vn` soát. |
| Q4 | 🟡 | Mục "Ngâm tương" chưa có món: có hiện mục rỗng (vd chữ "Sắp có") không? | Không hiện tới khi có ít nhất 1 món đang bán có giá (giữ luật hiện nay). |
| Q5 | 🟡 | Nhóm cũ Tôm; Mực, bạch tuộc; Cua ghẹ xử lý thế nào? | Giữ trong ERP, không xoá, để rỗng nên tự ẩn khỏi Shop. Dựng cây và chuyển món bằng ERP/file trên staging trước, production sau khi Duy duyệt; không viết data migration cứng tên. |
| Q6 | 🟡 | Có cho gắn món thẳng vào nhóm cha (vd "Tươi sống") không? | Cho, nhưng ERP nhắc là món chỉ hiện khi bấm nhóm cha. Món ngâm tương gắn thẳng vào "Ngâm tương" (không có nhóm con). |
| Q7 | 🟡 | Link cũ `/shop/?group=tom`, `?group=muc…`, `?group=cua-ghe` (nếu Lộc đã gửi khách qua Zalo) xử lý ra sao? | Trang trống có gợi ý như hiện nay là đủ; nếu dễ làm thì đưa slug cũ đã biết về mục Hải sản. Slug nhóm "Cá" giữ `ca`. |
| Q8 | 🟡 | Món ngâm tương: vựa **mua về** đóng sẵn hay **tự làm** từ cá của lô? Bán theo kg hay theo hũ/hộp? | Coi như hàng mua về đóng gói sẵn, có lô riêng, bán theo kg (BR-DM-01). Tự làm hoặc bán theo hũ là tính năng riêng, phải phân tích lại P-02/P-03. Giấy tờ an toàn thực phẩm là việc của Lộc. |
| Q9 | 🟡 | Combo trên Shop: lấy theo **nhóm "Combo"** hay theo **loại combo** như nút hiện nay? | Mọi món loại combo đặt vào nhóm "Combo"; Shop dùng một cách lọc thống nhất (Tech Lead chọn ở 02b). |
| Q10 | 🟢 | Thêm cột Hot deal vào file Excel hàng bán? | Để sau. |
| Q11 | 🟢 | ERP có cảnh báo cho Chủ khi giá món Hot deal thấp hơn giá vốn lô đang bán? | Để sau; nếu làm thì chỉ hiện cho người có `view_costprice`, không bao giờ ra Shop. |
