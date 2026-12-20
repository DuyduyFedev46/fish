# Đổi tên và chia lại danh mục Shop (Hot deal, Tươi sống, Ngâm tương) — Phân tích nghiệp vụ

```mermaid
flowchart TD
  A["Lộc trả lời 8 câu hỏi ngày 20/12"] --> B{"Hàng đang bán là tươi hay cấp đông?"}
  B -- "tươi trong ngày, tủ mát" --> C["Xếp món vào Tươi sống: Combo, Cá, Hải sản"]
  B -- "còn hàng cấp đông" --> B1["Món cấp đông chờ mục Cấp đông, sửa chữ trên web"]
  C --> D["Lộc đặt giá khuyến mãi có hạn cho món muốn đẩy bán"]
  D --> E["Trong hạn: giá giảm áp ở mọi chỗ, Shop gạch giá gốc"]
  E --> F["Mục Hot deal tự gom mọi món đang có giá giảm"]
  F --> G{"Hết hạn hoặc Lộc gỡ?"}
  G -- "có" --> H["Về giá niêm yết, món rời Hot deal, đơn cũ giữ giá"]
  C --> K["Ngâm tương: món tự làm, bán theo hũ"]
  K --> K1["Tạo vài món mẫu như món cá thường"]
  H --> I{"Duy duyệt phân tích?"}
  K1 --> I
  B1 --> I
  I -- "duyệt" --> J["PO sửa story, Tech Lead sửa thiết kế"]
  I -- "sửa" --> A
```

> BA · 2026-12-12, cập nhật 2026-12-20 sau câu trả lời của Lộc · Trạng thái: **ĐÃ DUYỆT** (Duy 20/12, xem mục "Duy chốt 20/12")

## 0. Câu trả lời của Lộc 20/12

Duy chuyển nguyên văn trong chat ngày 20/12. Nhãn **(L)**: ý của Lộc, không tự sửa.

| # | Câu hỏi đã gửi | Lộc trả lời (nguyên văn) |
|---|---|---|
| 1 | Tên mục "Tươi sống" (Q1 cũ) | "là tươi sống đánh bắt trong ngày bỏ tủ mát nha, còn hiện tại sau này mình sẽ có một mục cấp đông. do lộc chưa bán nên lộc chưa đề xuất bỏ thêm trường đó vào" |
| 2 | Hot deal (a) chỉ hiển thị hay (b) giảm giá thật (Q2, Q3 cũ) | "Lộc lại đang nghiêng về những mục mình đang muốn đẩy bán và giảm giá. kiểu mỗi ngày sẽ có những mã hàng để khách có thể săn sale mình ghim lên đó như kiểu chương trình khuyến mãi. như một cái filter tổng tất cả sản phẩm đang được giảm giá" |
| 3 | Món Hot deal vẫn ở nhóm gốc và hiện thêm ở Hot deal (Q2 cũ) | "Lộc nghĩ những món nằm ở trên hot deal là highlight giá giảm và đồng thời trong những phần Combo, cá, hải sản thì sản phẩm cũng sẽ đúng giá như trong hot deal. còn khi mình tháo cái sản phẩm trên hot deal thì mình có thể chỉnh lại giá khác. Nói chung sản phẩm trên hot deal khi lộc set thì auto các thành phần giá trong các mục tương ứng cũng sẽ nhảy giá" |
| 4 | Ngâm tương (Q4, Q8 cũ) | "Lộc đang định bán những hũ như cá hồi ngâm tương, ghẹ ngâm tương, tôm ngâm tương vv.... tự sản xuất và giấy tờ an toàn vệ sinh thực phẩm sẽ làm (duy cứ cho nó hiện và móc vài sản phẩm như những mục cá bình thường nhé)" |
| 5 | Xếp món: cá thu, cá hồi Na Uy vào Tươi sống > Cá; tôm sú, mực ống, bạch tuộc, ghẹ xanh vào Tươi sống > Hải sản; combo vào Combo (bảng 7.2) | "Đúng nhé" |
| 6 | Thứ tự: Hot deal, Tươi sống, Ngâm tương; trong Tươi sống là Combo, Cá, Hải sản (BR-DM-34) | "Đúng nha Duy" |

### Câu hỏi cũ Q1–Q11 sau câu trả lời

| # cũ | Tình trạng | Hệ quả |
|---|---|---|
| Q1 Tươi sống | ✅ Lộc trả lời (1) | Giữ tên "Tươi sống" (L), nghĩa là **hàng đánh bắt trong ngày, bảo quản tủ mát**. Mâu thuẫn với decisions và chữ công khai hiện có → mục 3.3, câu mới N1, N2. Mục "Cấp đông" sau này: ghi nhận, ngoài phạm vi. |
| Q2 nhóm hay nhãn | ✅ Lộc trả lời (2), (3) | Không phải nhóm, cũng không phải nhãn tay: Hot deal là **bộ lọc tự động** mọi món đang có giá khuyến mãi. Món vẫn ở nhóm gốc. Bỏ phương án "nhãn bật tay" cũ. |
| Q3 giảm giá thật | ✅ Lộc chọn (b) | Hot deal là **giảm giá thật**, giá giảm áp ở mọi chỗ trên Shop. Cần rule mới về giá khuyến mãi có hạn → BR-DM-37…42 mới. |
| Q4 Ngâm tương rỗng | ✅ thay bằng (4) | Duy muốn **hiện và có vài món**. Không còn là mục rỗng. Cách bán → mục 5 UC-5, câu N5, N6. |
| Q5 nhóm cũ | 🟡 giữ mặc định | Giữ nhóm cũ trong ERP, không xoá, rỗng thì tự ẩn. Không data migration cứng tên. |
| Q6 gắn món vào nhóm cha | 🟡 giữ mặc định | Cho, ERP nhắc. Món ngâm tương gắn thẳng vào "Ngâm tương". |
| Q7 link cũ | 🟡 giữ mặc định | Trang trống có gợi ý; slug cũ đã biết đưa về Hải sản nếu dễ. |
| Q8 ngâm tương mua về hay tự làm | ✅ Lộc trả lời (4) | **Tự sản xuất, bán theo hũ.** Mặc định cũ "mua về, bán theo kg" bị bỏ. |
| Q9 combo theo nhóm hay loại | 🟡 nay **phải chốt** | Nếu món ngâm tương bán theo hũ bằng cơ chế combo (PA ở N5) thì lối tắt `?type=combo` sẽ kéo cả hũ ngâm tương vào mục Combo. Khuyên: mục Combo lọc **theo nhóm**, bỏ lọc theo loại → N7. |
| Q10 cột Hot deal trong Excel | 🟢 | Để sau (nay là cột giá khuyến mãi). |
| Q11 cảnh báo dưới giá vốn | ✅ nhập vào rule | Thành BR-DM-41 (chỉ người có quyền xem giá vốn thấy). |
| — Xếp món, thứ tự | ✅ Lộc trả lời (5), (6) | BR-DM-34 và bảng 7.2 thành (L). |

## 1. Yêu cầu gốc

> "Đặt tên và chia lại danh mục như sau: Hot deal, Tươi sống, ngâm tương. Trong Tươi sống bao gồm: + Combo + Cá + Hải sản"

Nguồn: Lộc, sheet FIX WEB dòng 11 (web bán hàng), Duy chuyển cho đội ngày 12/12; Lộc trả lời câu hỏi ngày 20/12 (mục 0).

## 2. Tóm tắt

**Khách mua online** cần thấy danh mục Shop theo cách Lộc bán (**Hot deal · Tươi sống · Ngâm tương**, trong Tươi sống có
**Combo · Cá · Hải sản**), và **săn được món đang giảm giá** ở một chỗ; **Lộc** cần tự xếp món, tự đặt giá khuyến mãi có
hạn cho món muốn đẩy bán, và đưa món ngâm tương tự làm lên web, đều trong ERP, không nhờ IT.

## 3. Bối cảnh trong hệ thống

### 3.1 Hiện trạng code (đọc lại 20/12)

| Chỗ | Đang làm gì | Nguồn |
|---|---|---|
| Model `ItemGroup` | `name` (duy nhất), `parent` (tự trỏ, `PROTECT`), `slug` (duy nhất, không đổi khi đổi tên). **Không có** trường thứ tự; sắp theo tên. | `backend/apps/catalog/models/items.py:12-28` |
| `Item` | Mỗi món thuộc **đúng một** nhóm. `stock_uom` luôn Kg (`items.py:62`, BR-DM-01). `shelf_life_in_days` mặc định **365 ngày** (`items.py:63`). Không có cờ deal, không có giá gốc. | `items.py:47-73` |
| Đơn vị bán | SIMPLE bán theo **kg** (tối thiểu, bước đọc từ settings, hiện 0,5 kg); BUNDLE bán theo **combo**, số nguyên từ 1. Chữ đơn vị cố định "kg"/"combo". | `backend/apps/catalog/items/services.py:60-69` |
| `ItemPrice` | Giá niêm yết theo ngày hiệu lực, không chồng lấn trên cùng món + bảng giá (BR-DM-03). Giá đã áp vào đơn thì không sửa được (`PRICE_USED_BY_ORDERS`). | `backend/apps/catalog/models/pricing.py:28-72`, `backend/apps/catalog/pricing/services.py:16-20, 36-45` |
| `PricingRule` | Ưu đãi một tầng theo món (bắt buộc **số kg tối thiểu**) hoặc theo đơn (bắt buộc giá trị đơn tối thiểu); giảm tiền hoặc %; có ngày hiệu lực. Chỉ tính **trong giỏ/đơn**, không đổi giá hiện trên danh sách món. Nhiều rule khớp → chọn một rule lợi nhất. | `pricing.py:75-131`, `backend/apps/sales/orders/services.py:81-143` |
| Mã giảm giá `Voucher` | Mã công khai, một mã/đơn, **không cộng dồn với PricingRule** (tính cả hai, áp cái giảm nhiều hơn), trần 50% tổng tiền hàng, đóng băng lúc tạo đơn. Quyền `manage_voucher`. | `backend/apps/catalog/models/vouchers.py`, BR-DM-17…24 |
| Dòng đơn | Lưu `rate` = ảnh chụp giá lúc đặt, `pricing_rule`, `discount_amount`, `amount`. Không lưu giá niêm yết riêng khi có giảm. | `backend/apps/sales/models/orders.py:116-142` |
| Lãi lỗ theo lô | Đơn **không có mã** tính doanh thu lô = `qty × rate`, **kể cả đơn có PricingRule** (giảm của PricingRule không trừ vào doanh thu lô). Chỉ đơn có mã mới tính theo tiền thực thu. | `backend/apps/reports/services.py:29-46` |
| Kiểm giá lúc đặt | Đơn lấy giá hiệu lực tại lúc tạo đơn (BR-DM-02). **Chưa có** bước báo khách khi giá đổi giữa lúc xem giỏ và lúc đặt (chỉ có cho mã giảm giá, BR-DM-19). | `orders/services.py:284`, grep `PRICE_CHANGED` không thấy |
| Quyền giá | Năng lực `set_price` "Sửa giá bán" gồm `add/change_itemprice`, `add/change_pricingrule`, mặc định Chủ, uỷ được. `view_cost` = `inventory.view_costprice`. | `backend/apps/accounts/capabilities/registry.py:86-94` |
| API Shop catalog | Trả `groups` phẳng và món có `price` = giá niêm yết hiệu lực; không trả giá gốc/giá giảm. | `backend/apps/catalog/items/shop_api.py:30-90` |
| Shop lọc combo | `?type=combo` lọc theo **loại BUNDLE**; ô danh mục slug `combo` lấy BUNDLE **hoặc** nhóm `combo`. | `frontend/features/catalog/catalogView.ts:16, 36-45` |

Món đang bán trên Shop production (GUI-09, 15/11): `CA-THU`, `CA-HOI-NU`, `TOM-SU-1`, `MUC-ONG`, `BACH-TUOC`, `GHE-XANH`
(cùng `TEST-5K`, món thử). **Không có món ngâm tương nào** trong code, seed, mock.

### 3.2 Định vị trong spec

- Quy trình **P-01** (danh mục, giá, combo, ưu đãi), phần hiển thị của **P-05** (Shop), và **P-02** (nhập lô) cho hàng tự làm.
- Rule liên quan: BR-DM-01 (đơn vị bán), BR-DM-02/03 (giá niêm yết), BR-DM-04…07 (combo), BR-DM-08 và BR-DM-17…24 (ưu đãi,
  mã giảm giá), BR-DM-25 (chữ công khai), BR-DM-27…33 (file hàng bán), BR-BH-08 (giá đóng băng lúc đặt), BR-BH-23 (3 mức tồn).
- Quyết định ràng buộc: decisions **2026-09-09** "Hàng hoá là đông lạnh" (`doc/decisions.md:14-19`), **2026-11-14** "hàng trên
  web đã là hải sản cấp đông… Không thêm loại hàng hay đơn vị bán mới" (`doc/decisions.md:282`), **2026-10-10** mã giảm giá một
  tầng, trần 50%, không cộng dồn (`doc/decisions.md:98`, BR-DM-18, 21), **2026-10-10/11** Shop không lộ ngày nhập, mã lô, tồn kg.

### 3.3 Mâu thuẫn do câu trả lời "Tươi sống" (Duy cần quyết, câu N1, N2)

Lộc định nghĩa **Tươi sống = đánh bắt trong ngày, bỏ tủ mát** (L). Chỗ đang nói ngược:

**Quyết định đã ghi**

| Chỗ | Đang ghi |
|---|---|
| `doc/decisions.md:14-19` (2026-09-09) | Hàng "tươi nhưng cấp đông, **không phải tươi sống bán trong ngày**"; hạn dùng nội bộ 3 tháng/lô. |
| `doc/decisions.md:282` (2026-11-14) | "hàng trên web **đã là hải sản cấp đông**… Không thêm loại hàng hay đơn vị bán mới." |
| `backend/apps/catalog/models/items.py:63` | Hạn dùng mặc định món 365 ngày (hợp hàng đông, không hợp hàng tủ mát). |

**Chữ công khai đang nói "cấp đông" (CMS nạp sẵn, `backend/apps/content/management/shop_content/`)**

| File:dòng | Chữ |
|---|---|
| `pages.json:9` | "Năm bước đặt hải sản cấp đông ở Cá Về…" (SEO trang cách mua) |
| `pages.json:32` | "Hải sản cấp đông, mua theo từng lô tại cảng. Nhận hàng xong, bạn cất ngay vào ngăn đá nếu chưa nấu." |
| `pages.json:56, 58, 64` | "…bán hàng cấp đông theo kg…" (trang giới thiệu: tóm tắt, SEO, đoạn đầu) |
| `pages.json:76, 78` | "## Cấp đông theo lô, rã đông là nấu" · "Cất ngay vào ngăn đá nếu chưa nấu." |
| `pages.json:282, 289` | "Hải sản cấp đông theo lô · mua từ {min_qty_kg} kg · giao tận nhà" · "Hải sản cấp đông, giá theo kg…" |
| `pages.json:297, 302` | "Cấp đông theo lô, giao tận nhà…" · "**Cấp đông theo lô** Mua tại cảng…" |
| `categories.json:7, 12` | Chuyên mục Góc bếp: "Cách rã đông từng loại hải sản cấp đông…", "Món hấp đơn giản từ cá, mực, tôm cấp đông." |
| `posts.json:10, 12, 26, 36, 46, 56, 75, 96` | Bài Góc bếp về rã đông cá, tôm; mực ống, cá thu "cắt khúc cấp đông". (Bài mẹo rã đông vẫn đúng nếu sau có mục Cấp đông.) |

**Chữ công khai cứng trong `frontend/features/`**

| File:dòng | Chữ |
|---|---|
| `frontend/features/home/homeBlocks.ts:148` | "Hải sản cấp đông theo lô · mua từ ${kg} kg · giao tận nhà" (chữ dự phòng dải tin) |
| `frontend/features/home/components/HomeScreen.tsx:38` | Tiêu đề banner mặc định "Cá Về: hải sản cấp đông theo lô" |
| `frontend/features/content/components/KitchenListView.tsx:25, 27` | "Mẹo rã đông và cách nấu hải sản cấp đông." (lời dẫn và SEO Góc bếp) |
| `frontend/features/content/mock.ts:20, 25, 40, 199, 270-281, 365, 1396-1916` | Bản mock của các chữ CMS trên (không ra production, phải sửa theo khi đổi CMS). |

Chỉ comment (`HomeScreen.tsx:345`) không hiện cho khách. CMS production có thể đã được Lộc/Duy sửa tay sau khi nạp:
đội phải đối chiếu trên ERP trước khi sửa, không chạy lại lệnh nạp đè bài đã đăng.

**Chỗ cần hỏi thêm:** cá hồi Na Uy là hàng nhập khẩu, khó là "đánh bắt trong ngày"; Lộc vẫn xác nhận xếp vào Tươi sống
(5). Nếu hôm nay 6 món đang bán là cấp đông (như decisions 14/11 ghi) thì treo chúng dưới chữ "Tươi sống" là ghi sai về
hàng hoá (BR-DM-36). Câu N1.

## 4. Tác nhân và quyền

| Tác nhân | Group | Làm được gì | Quyền cần |
|---|---|---|---|
| Khách | (không đăng nhập) | Xem danh mục, mục Hot deal, giá gốc gạch ngang và giá giảm, đặt món theo giá giảm | `AllowAny`, chỉ đọc |
| Chủ (Lộc) | `owner` | Dựng cây nhóm, đặt thứ tự; chuyển món; **đặt, sửa, gỡ giá khuyến mãi**; tạo món ngâm tương; nhập lô hàng tự làm | `add/change_itemgroup`, `change_item`; giá khuyến mãi theo năng lực **`set_price`** (PA, như giá niêm yết); nhập lô theo quyền phiếu nhập hiện có |
| Quản lý | `manager` | Đặt giá khuyến mãi **chỉ khi Chủ uỷ** `set_price`; thấy cảnh báo dưới giá vốn chỉ khi có `view_cost` | Không mở quyền mới (PA) |
| NV kho, NV giao, NV gọi xác nhận | `warehouse_staff`, `delivery_staff`, `customer_service` | Không đổi giá, không thấy giá vốn | — |
| Hệ thống | — | Tự gom món có giá khuyến mãi hiệu lực vào Hot deal; tự về giá niêm yết khi hết hạn; ẩn nhóm rỗng | — |

## 5. Use case

### UC-1 Lộc dựng cây danh mục mới trong ERP
Giữ như bản 12/12, trừ phần Hot deal:
- **Luồng chính:** Lộc tạo nhóm cấp 1 "Tươi sống", "Ngâm tương"; nhóm cấp 2 "Combo", "Cá", "Hải sản" với cha "Tươi sống";
  đặt thứ tự Tươi sống → Ngâm tương; trong Tươi sống là Combo → Cá → Hải sản (L). **Không tạo nhóm "Hot deal"**: Hot deal là
  mục ảo, luôn đứng đầu trên Shop (BR-DM-34, 38).
- **Ngoại lệ:** tên trùng; cấp 3 bị chặn (BR-DM-35); vòng cha-con bị chặn (N13-3); tên có SĐT/giá/nhà cung cấp bị chặn (BR-DM-36);
  Lộc tạo nhóm tên "Hot deal" → ERP nhắc "Hot deal tự gom món đang giảm giá, không cần tạo nhóm" và chặn tên trùng mục ảo (PA).

### UC-2 Lộc chuyển món cũ sang nhóm mới
Giữ như bản 12/12 (bảng 7.2 nay là (L)). Thêm ngoại lệ: món đang bán là hàng cấp đông → **không** chuyển vào Tươi sống cho tới
khi Duy quyết N1.

### UC-3 Khách duyệt danh mục mới trên Shop
- **Luồng chính:**
  1. Khách mở trang chủ hoặc `/shop/`, thấy: **Hot deal** (nếu có món đang giảm), Tươi sống, Ngâm tương.
  2. Bấm "Tươi sống" → mọi món của Combo, Cá, Hải sản cùng chip con; bấm "Cá" → chỉ món nhóm Cá.
  3. Món đang có giá khuyến mãi hiện **ở cả Hot deal và nhóm gốc, cùng một giá giảm** (L, câu 3).
- **Luồng thay thế:** 1a. Không có món nào đang giảm → không hiện Hot deal. 1b. Nhóm con rỗng → không hiện chip.
- **Ngoại lệ:** link nhóm cũ rỗng → trang trống có gợi ý (SHOP-2-03 AC8); món hết hàng → vẫn hiện, xếp cuối, "Liên hệ chúng
  tôi" (BR-BH-23), kể cả trong Hot deal.

### UC-4 Lộc đặt giá khuyến mãi có hạn (Hot deal)
- **Tiền điều kiện:** món đang kinh doanh, có giá niêm yết hiệu lực trong suốt khoảng khuyến mãi; Lộc có `set_price`.
- **Luồng chính:**
  1. Lộc mở món trong ERP, mục "Giá khuyến mãi", nhập **giá giảm**, **từ ngày**, **tới ngày** (giờ Việt Nam).
  2. ERP hiện giá niêm yết cùng kỳ, số tiền giảm và % giảm; người có `view_cost` thấy thêm cảnh báo nếu giá giảm thấp hơn giá
     vốn bình quân của lô đang bán (BR-DM-41).
  3. Lộc lưu. Hệ thống ghi AuditLog (giá giảm, khoảng ngày, người đặt).
  4. Từ "từ ngày": giá giảm là **giá bán** của món ở mọi chỗ (Hot deal, nhóm gốc, trang món, giỏ, đơn). Shop hiện giá niêm yết
     gạch ngang, % giảm, và ngày kết thúc khuyến mãi.
  5. Hết "tới ngày": món tự về giá niêm yết, tự rời Hot deal.
- **Luồng thay thế:**
  - 4a. Lộc **gỡ sớm** (L, câu 3): bấm "Kết thúc khuyến mãi" → hết hiệu lực ngay, ghi AuditLog; Lộc đặt giá mới nếu muốn
    (theo luật Đặt giá, BR-DM-02/03). Mức pháp lý của việc rút ngắn khuyến mãi đã công bố: xem `05-phap-ly.md`.
  - 4b. Lộc đặt trước cho ngày mai hay tuần sau (lịch khuyến mãi) → được, miễn không chồng khoảng (BR-DM-39).
  - 4c. Món combo: giá giảm áp cho giá combo (giá combo độc lập, BR-DM-04).
- **Ngoại lệ:**
  - Giá giảm ≥ giá niêm yết → chặn "Giá khuyến mãi phải thấp hơn giá niêm yết".
  - Giảm quá trần (PA 50% giá niêm yết, chờ `05-phap-ly.md`) → chặn.
  - Hai khoảng khuyến mãi của cùng món chồng nhau → chặn.
  - Giá niêm yết đổi giữa kỳ khuyến mãi và xuống bằng/thấp hơn giá giảm → ngày đó không còn là khuyến mãi: bán theo giá niêm yết,
    không gạch giá, không vào Hot deal; ERP nhắc Lộc khi đặt giá niêm yết mới.
  - Món ngừng kinh doanh hoặc hết giá niêm yết → không hiện ở đâu (SHOP-2-01).
- **Hậu điều kiện:** giá vốn, tồn, lô không đổi. Đơn đã đặt giữ giá lúc đặt (BR-BH-08).

### UC-5 Lộc đưa món ngâm tương tự làm lên Shop (MVP theo ý Duy)
- **Tiền điều kiện:** nhóm "Ngâm tương" đã có; Duy đã chốt N5, N6.
- **Luồng chính (PA khuyên, N5):**
  1. Lộc tạo món thành phẩm thường (SIMPLE, quản lý theo kg, theo lô), vd "Cá hồi ngâm tương", hạn dùng mặc định ngắn theo
     Lộc khai, **không hiện riêng trên Shop** (chỉ dùng làm thành phần).
  2. Lộc tạo món bán (BUNDLE) "Hũ cá hồi ngâm tương 500 g" trong nhóm "Ngâm tương", gồm 0,5 kg thành phần trên, giá niêm yết
     theo hũ, **đơn vị hiển thị "hũ"** (thay chữ "combo" cố định hôm nay, BR-DM-42).
  3. Mỗi mẻ làm xong, Lộc nhập lô thành phẩm như phiếu nhập hàng mua: số kg, hạn dùng, **giá vốn/kg Lộc tự tính** (nguyên liệu,
     gia vị, hũ), nhà cung cấp "Cá Về tự sản xuất" (PA).
  4. Shop hiện món như món cá thường: ảnh, tên, giá theo hũ, mức tồn; khách đặt theo số hũ nguyên; kho trừ theo kg thành phần,
     FEFO như mọi lô (BR-DM-06, BR-BH-07).
- **Luồng thay thế:** 1a. Chưa nhập lô nào → Shop hiện món với "Hết hàng · Liên hệ chúng tôi" (BR-BH-23), không đặt được.
- **Ngoại lệ:** cá hồi lấy từ lô đang bán để làm ngâm tương → tồn lô nguyên liệu không tự trừ; Lộc phải ghi giảm bằng kiểm kê
  hoặc điều chỉnh (P-08), giá vốn hai bên không tự chuyển (rủi ro, mục 8).
- **Hậu điều kiện:** không có quy trình chế biến trong hệ thống; giá vốn thành phẩm là số Lộc tự nhập.

## 6. Business rule

| Mã | Nội dung | Nhãn | Mới / Sửa / Giữ |
|---|---|---|---|
| BR-DM-34 | Shop hiện cấp 1 theo thứ tự **Hot deal · Tươi sống · Ngâm tương**; trong Tươi sống là **Combo · Cá · Hải sản**. Hot deal là mục ảo (BR-DM-38), luôn đứng đầu khi có món; các nhóm thật theo thứ tự Chủ đặt. | (L) 20/12 | Mới, nay đã được Lộc xác nhận |
| BR-DM-35 | Cây nhóm tối đa 2 cấp; bấm nhóm cha hiện món cả nhóm con; mỗi món thuộc đúng một nhóm; thứ tự nhóm do Chủ đặt. | (PA) | Giữ |
| BR-DM-36 | Tên nhóm công khai theo BR-DM-25 và **đúng sự thật hàng hoá**. "Tươi sống" nghĩa là hàng đánh bắt trong ngày, bảo quản tủ mát (L); chỉ món đúng như vậy mới xếp vào Tươi sống. Hàng cấp đông vào mục Cấp đông khi có. | (L) + (PA) | Sửa (thêm định nghĩa Tươi sống) |
| BR-DM-37 | **Giá khuyến mãi có hạn**: Chủ đặt trên món một giá giảm kèm từ ngày, tới ngày (giờ VN, hết tới cuối ngày "tới ngày"). Trong thời hạn, giá khuyến mãi là **giá bán duy nhất** của món ở mọi chỗ trên Shop, trong giỏ và đơn, thay cho giá niêm yết; dòng đơn chụp giá khuyến mãi lúc đặt (BR-DM-02, BR-BH-08). Hết hạn hoặc Chủ gỡ → về giá niêm yết. Giá niêm yết **không** bị sửa khi đặt khuyến mãi. | (L) câu 2, 3 + (PA) cách làm | **Sửa hẳn** (thay "Hot deal là nhãn, không đổi giá") |
| BR-DM-38 | **Hot deal = bộ lọc tự động**: mọi món đang kinh doanh có giá khuyến mãi hiệu lực hôm nay. Không phải nhóm, không có nhãn bật tay riêng. Món vẫn ở nhóm gốc với cùng giá. Shop hiện giá niêm yết gạch ngang, % giảm (làm tròn xuống số nguyên) và ngày kết thúc. Sắp xếp trong Hot deal: % giảm lớn trước, món hết hàng cuối (PA). **Không** suy khuyến mãi tự động từ lô cận hạn, ngày nhập hay tồn (lộ thông tin lô). | (L) câu 2 + (PA) | **Sửa hẳn** (thay "v1 không hiện giá gạch") |
| BR-DM-39 | **Ràng buộc giá khuyến mãi**: giá giảm là số nguyên đồng, > 0 và **thấp hơn** giá niêm yết hiệu lực trong từng ngày của kỳ; mức giảm không quá **50%** giá niêm yết (tham số, PA chờ `05-phap-ly.md`); hai kỳ khuyến mãi cùng món không chồng nhau; ngày giá niêm yết bằng/thấp hơn giá giảm thì không tính là khuyến mãi ngày đó. Kỳ khuyến mãi không bị xoá, chỉ kết thúc (giữ lịch sử, như chứng từ). | (PA) | Mới |
| BR-DM-40 | **Quan hệ với ưu đãi khác**: tiền hàng của dòng có khuyến mãi = số lượng × giá khuyến mãi. Mã giảm giá và PricingRule tính trên tiền hàng đó và vẫn chọn một theo BR-DM-18. **Tổng giảm** (khuyến mãi + mã hoặc PricingRule) của đơn không quá 50% tiền hàng tính theo giá niêm yết; phần vượt thì mã/PricingRule bị cắt (PA, N3). Trần 50% riêng của mã (BR-DM-21) giữ nguyên. | (PA, chờ N3) | Mới, sửa cách đọc BR-DM-18, 21 |
| BR-DM-41 | **Giá đổi giữa giỏ và đặt**: giá tính lại lúc tạo đơn. Nếu khuyến mãi hết hạn hay bị gỡ sau lúc khách xem giỏ và tổng đơn khác số khách đã thấy, **không tạo đơn**; Shop báo giá mới và hỏi khách có đặt tiếp không (như BR-DM-19). Đơn đã tạo (kể cả đang giữ chỗ chờ thanh toán) giữ giá lúc tạo. | (PA) | Mới |
| BR-DM-42 | **Cảnh báo dưới giá vốn**: khi đặt giá khuyến mãi thấp hơn giá vốn bình quân lô đang bán, ERP cảnh báo (không chặn) **chỉ cho người có `view_cost`**; người không có quyền không thấy cảnh báo, kể cả dạng có/không. Không bao giờ ra Shop, log hay AuditLog. | (PA) | Mới (từ Q11 cũ) |
| BR-DM-43 | **Đơn vị bán đếm cái**: món BUNDLE có tên đơn vị hiển thị do Chủ đặt (mặc định "combo"; vd "hũ", "hộp"); số lượng vẫn nguyên từ 1, kho vẫn trừ theo kg thành phần. Món SIMPLE vẫn chỉ theo kg. | (PA, chờ N5) | **Sửa BR-DM-01** (cần Duy duyệt, đề xuất cập nhật `doc/business-process-spec.md`) |
| BR-DM-44 | Kỳ khuyến mãi: tạo, sửa, kết thúc sớm ghi **AuditLog** (giá trị trước → sau, người làm). Quyền: năng lực `set_price` (Chủ, uỷ được). Kỳ **đang chạy** chỉ sửa theo hướng có lợi cho khách (hạ giá thêm trong trần, gia hạn); muốn đổi bất lợi thì kết thúc và tạo kỳ mới (như BR-DM-22). | (PA) | Mới |
| BR-DM-25 | Chữ công khai trên Shop | (D) | Giữ (áp cho tên nhóm qua BR-DM-36; chữ "cấp đông" phải sửa theo N2) |
| BR-DM-01 | SIMPLE theo kg, BUNDLE theo combo | (D) | Sửa phần chữ đơn vị qua BR-DM-43 nếu Duy chọn |
| BR-DM-08, 17…24 | PricingRule, mã giảm giá | (D) | Giữ; cách tính trên giá khuyến mãi theo BR-DM-40 |
| BR-DM-33 | Combo không đổi nhóm bằng file | (D) | Giữ |
| BR-BH-08, BR-BH-23 | Giá đóng băng lúc đặt; 3 mức tồn | (D) | Giữ |

**Đối chiếu với `PricingRule` (vì sao không dùng lại):**

| Cách | Được | Không hợp |
|---|---|---|
| **PA-A (khuyên):** thêm "giá khuyến mãi có hạn" riêng, là giá bán thay giá niêm yết trong kỳ | Giá đúng ở mọi chỗ (L câu 3); dòng đơn chụp `rate` = giá giảm nên **lãi lỗ theo lô đúng** (`reports/services.py:29-46` tính `qty × rate`); giá gạch là giá niêm yết thật; mã giảm giá vẫn dùng được | Thêm một bảng và rule mới (BR-DM-37…44) |
| PA-B: dùng lại `ItemPrice` (đặt giá ngắn hạn) | Không thêm bảng | BR-DM-03 cấm chồng giá nên phải cắt giá niêm yết; không còn "giá gốc" để gạch; gỡ sớm bị chặn khi giá đã áp vào đơn (`PRICE_USED_BY_ORDERS`); hết hạn thì món mất giá nếu Lộc quên đặt lại |
| PA-C: dùng `PricingRule` theo món | Có sẵn ngày hiệu lực | Bắt buộc số kg tối thiểu; chỉ giảm trong giỏ, danh sách món vẫn hiện giá cũ (trái L câu 3); **đánh nhau với mã giảm giá** (chỉ một được áp, BR-DM-18) nên khách có mã mất khuyến mãi; lãi lỗ theo lô **không trừ** giảm của PricingRule nên doanh thu lô bị đếm cao |

## 7. Tác động dữ liệu và tích hợp

### 7.1 Model và field (mức nghiệp vụ)

- `ItemGroup`: thêm trường thứ tự hiển thị (giữ như bản 12/12). Migration chỉ thêm.
- **Bỏ** trường nhãn Hot deal trên `Item` (phương án cũ).
- **Thêm** "kỳ giá khuyến mãi" gắn với món: giá giảm, từ ngày, tới ngày, trạng thái (đang/đã kết thúc sớm), người tạo, lý do
  kết thúc (tuỳ chọn). Không xoá, chỉ kết thúc. Tech Lead quyết bảng riêng hay gắn bảng giá (02b).
- `SalesOrderLine`: nên chụp thêm **giá niêm yết lúc đặt** (hoặc tham chiếu kỳ khuyến mãi) để ERP, hoá đơn và báo cáo biết dòng
  nào bán theo khuyến mãi và giảm bao nhiêu. `rate` vẫn là giá bán thật (giá giảm). Migration chỉ thêm, đơn cũ để trống.
- `Item` (BUNDLE): thêm **tên đơn vị hiển thị** nếu Duy chọn N5 = PA khuyên. Món SIMPLE cho hàng tươi cần Lộc đặt
  `shelf_life_in_days` ngắn (dữ liệu, không đổi model).
- Nhà cung cấp "Cá Về tự sản xuất" cho lô thành phẩm: là **dữ liệu** tạo trong ERP, không đổi model (PA).
- Không đổi `Batch`, `StockLedgerEntry`, công thức giá vốn, báo cáo kỳ cũ.

### 7.2 Bảng ánh xạ món cũ sang nhóm mới — (L) 20/12

| Nhóm cũ | Món | Nhóm mới |
|---|---|---|
| Cá | `CA-THU` Cá thu, `CA-HOI-NU` Cá hồi Na Uy | Tươi sống > **Cá** (giữ slug `ca`) — *chỉ khi đúng là hàng tươi, N1* |
| Tôm | `TOM-SU-1` Tôm sú loại 1 | Tươi sống > **Hải sản** — *như trên* |
| Mực, bạch tuộc | `MUC-ONG` Mực ống, `BACH-TUOC` Bạch tuộc | Tươi sống > **Hải sản** — *như trên* |
| Cua ghẹ | `GHE-XANH` Ghẹ xanh | Tươi sống > **Hải sản** — *như trên* |
| (combo) | mọi món loại Combo (trừ hũ ngâm tương) | Tươi sống > **Combo** |
| — | hũ ngâm tương mẫu (UC-5) | **Ngâm tương** |
| — | món đang có giá khuyến mãi | **Hot deal** tự hiện, món vẫn ở nhóm trên |
| `TEST-5K` | món thử | Ngoài phạm vi (việc vận hành riêng) |

### 7.3 API và màn hình bị ảnh hưởng

| Chỗ | Việc cần (mức "cái gì") |
|---|---|
| API Shop catalog (`shop_api.py`) | Trả cây nhóm có thứ tự; mỗi món trả **giá bán hôm nay** (đã tính khuyến mãi), **giá niêm yết** và **ngày kết thúc** khi đang giảm; danh sách/cờ Hot deal; tên đơn vị hiển thị. Không trả giá vốn, lô, tồn kg. |
| API giỏ, báo giá, tạo đơn (`sales/orders/services.py`) | Giá dòng = giá khuyến mãi nếu hiệu lực; tính mã/PricingRule trên đó; trần tổng (BR-DM-40); báo "giá đã đổi" khi tổng khác số khách thấy (BR-DM-41). |
| Shop trang chủ, `/shop/`, trang món, giỏ | Mục Hot deal đầu tiên; giá gạch + % giảm + "đến hết ngày dd/mm" ở thẻ món, trang món, giỏ; thông báo giá đổi; chữ đơn vị "hũ". |
| Lọc Combo | Bỏ lọc `?type=combo` theo loại, dùng nhóm "Combo" (N7) để hũ ngâm tương không lọt vào Combo. |
| ERP form món | Mục "Giá khuyến mãi" (đặt, lịch, kết thúc sớm, lịch sử); cảnh báo dưới giá vốn cho người có `view_cost`; ô đơn vị hiển thị cho combo. |
| ERP danh sách món | Cột hoặc lọc "Đang khuyến mãi". |
| ERP màn Nhóm hàng | Thứ tự, chặn cấp 3, hiện dạng cây (giữ). |
| ERP đơn, hoá đơn | Dòng bán theo khuyến mãi hiện giá niêm yết và mức giảm (nếu chụp giá niêm yết). |
| CMS và chữ cứng FE | Sửa chữ "cấp đông" theo N2 (mục 3.3), việc của `mkt-brand`. |
| File Excel hàng bán | Không đổi v1 (🟢: cột giá khuyến mãi để sau). |
| Mock FE và e2e | Mock catalog thêm món khuyến mãi, hũ ngâm tương; ca e2e giá đổi giữa giỏ và đặt. |
| Bên thứ ba | Không. |

## 8. Rủi ro Cá Về

| Mảng | Đánh giá |
|---|---|
| **Sự thật hàng hoá** | **Rủi ro lớn nhất.** Lộc định nghĩa Tươi sống là hàng trong ngày, tủ mát; decisions và toàn bộ chữ công khai đang nói hàng **cấp đông** (mục 3.3). Nếu 6 món đang bán là cấp đông mà xếp vào "Tươi sống", Shop ghi sai về hàng hoá; nếu là hàng tươi mà trang giới thiệu vẫn bảo "cất ngăn đá, cấp đông theo lô" thì khách được hướng dẫn sai. Phải chốt N1, N2 trước khi chuyển món. |
| Hàng tươi tủ mát (vận hành) | Hạn dùng tính bằng ngày thay vì tháng; hạn mặc định món đang 365 ngày. Lộc phải khai hạn lô đúng, nếu không FEFO và cảnh báo cận hạn sai. Giữ chỗ 30 phút và giao trong ngày vẫn hợp. |
| **Giá vốn (bất biến 1)** | Cảnh báo dưới giá vốn chỉ cho `view_cost` (BR-DM-42). Shop chỉ thấy giá niêm yết và giá giảm, không thấy giá vốn. % giảm không suy được giá vốn. Không suy khuyến mãi từ lô cận hạn. |
| Tiền và lãi lỗ | PA-A chụp giá giảm vào `rate` nên lãi lỗ theo lô đúng. Nếu chọn PA-C (PricingRule) thì doanh thu lô bị đếm cao (`reports/services.py:29-46`). Giảm sâu kèm mã có thể bán lỗ: trần tổng 50% (BR-DM-40). Báo cáo kỳ cũ không đổi số. |
| Khuyến mãi và pháp lý | Giá gạch phải là giá thật đang bán; kỳ khuyến mãi, mức giảm tối đa, có phải thông báo khuyến mại, rút ngắn kỳ đã công bố: **chờ `legal-vn` ở `05-phap-ly.md`**, BA không kết luận. Trần 50% là tham số để chỉnh theo memo. |
| Mã giảm giá cộng dồn | decisions 10/10 cấm cộng dồn **giữa mã và PricingRule**; giá khuyến mãi là giá bán chứ không phải ưu đãi, nên mã vẫn dùng được trên giá giảm. Đây là cách hiểu mới, cần Duy chốt (N3), không tự lật quyết định. |
| Giá đổi giữa giỏ và đặt | Hiện hệ thống chưa báo khi giá đổi. Hot deal theo ngày làm việc này xảy ra thật (khách để giỏ qua nửa đêm). Thiếu BR-DM-41 thì khách trả số khác số đã thấy. |
| Hàng ngâm tương tự làm | Hệ thống không có chế biến: giá vốn thành phẩm là số Lộc tự nhập, tồn lô nguyên liệu không tự trừ (lệch tồn, lệch lãi lỗ nếu Lộc quên điều chỉnh). Hạn dùng ngắn. **An toàn thực phẩm, tự công bố, nhãn hũ là việc của Lộc**; mức pháp lý để rao bán khi giấy chưa xong: `05-phap-ly.md`. |
| Dữ liệu cá nhân (bất biến 9) | Không đụng. AuditLog khuyến mãi chỉ ghi người làm phía nội bộ. |
| Phân quyền | Giá khuyến mãi theo `set_price` (không mở quyền mới). Cảnh báo giá vốn theo `view_cost`. |
| Chứng từ, AuditLog | Kỳ khuyến mãi không xoá, chỉ kết thúc; mọi thay đổi ghi AuditLog. Nhóm cũ không xoá. |
| Link khách đã lưu | Như bản 12/12: slug không đổi, nhóm rỗng ra trang trống có gợi ý. |

## 9. Ngoài phạm vi

- Mục **"Cấp đông"** (Lộc nói sẽ có sau, chưa bán): chỉ ghi nhận; khi Lộc bán thì tạo nhóm cấp 1 như dữ liệu, có thể kèm việc
  chữ công khai.
- Quy trình chế biến (nguyên liệu → thành phẩm, chuyển giá vốn giữa lô).
- Khuyến mãi tự động theo lô cận hạn, tồn nhiều; giảm theo khung giờ trong ngày; đồng hồ đếm ngược.
- Khuyến mãi theo số lượng mua (mua 2 tặng 1, giảm theo mức kg): đã có PricingRule, không đổi.
- Cột giá khuyến mãi trong file Excel hàng bán.
- Xoá, gộp nhóm cũ; món `TEST-5K`.
- Thủ tục an toàn thực phẩm, tự công bố, nhãn hũ ngâm tương, thông báo khuyến mại với cơ quan (việc của Lộc; IT chỉ nhắc).

## 10. Câu hỏi mở mới (Duy cần quyết)

| # | Mức | Câu hỏi | Phương án khuyên |
|---|---|---|---|
| N1 | 🔴 | **6 món đang bán hôm nay (cá thu, cá hồi Na Uy, tôm sú, mực ống, bạch tuộc, ghẹ xanh) là hàng tươi trong ngày bỏ tủ mát, hay vẫn là cấp đông như decisions 14/11 ghi?** Lộc xác nhận xếp chúng vào Tươi sống, nhưng cá hồi Na Uy là hàng nhập, khó là "đánh bắt trong ngày". | **Khuyên:** anh hỏi Lộc đúng câu này cho từng món. Món tươi thật → Tươi sống. Món cấp đông → tạo luôn nhóm cấp 1 "Cấp đông" (chỉ là dữ liệu, không tốn code) thay vì treo dưới Tươi sống. Duy cập nhật decisions 2026-09-09 và 2026-11-14 ("hàng trên web là cấp đông") theo câu trả lời. |
| N2 | 🔴 | **Chữ công khai đang nói "cấp đông" ở trang giới thiệu, cách mua, dải tin, banner, Góc bếp (mục 3.3) sửa thế nào?** | **Khuyên:** nếu bán cả hai loại thì đổi thành câu chung "hải sản tươi và cấp đông, mua theo lô tại cảng"; bỏ câu "cất ngay vào ngăn đá"; ghi bảo quản theo từng món (ô "Bảo quản"); giữ bài mẹo rã đông. Giao `mkt-brand` soạn, Lộc xác nhận đúng sự thật (BR-DM-25). |
| N3 | 🔴 | **Món đang Hot deal có được dùng thêm mã giảm giá không?** | **Khuyên: có, nhưng tổng giảm của đơn không quá 50% tiền hàng theo giá niêm yết** (BR-DM-40), số vượt thì cắt mã; khách không phải chọn. Phương án khác: món khuyến mãi không tính vào mã (khách hay thấy khó hiểu, code phức tạp hơn). Chờ `05-phap-ly.md` về trần. |
| N4 | 🔴 | **Duy duyệt cách làm Hot deal = "giá khuyến mãi có hạn" riêng (PA-A, mục 6)** thay vì dùng PricingRule hay đặt giá niêm yết ngắn hạn? | **Khuyên: PA-A.** Đúng ý Lộc (giá nhảy ở mọi chỗ, gỡ là về giá cũ), lãi lỗ đúng, không đánh nhau với mã. |
| N5 | 🔴 | **Hũ ngâm tương bán thế nào?** BR-DM-01 chỉ có kg và combo, decisions 14/11 ghi "không thêm đơn vị bán mới". | **Khuyên (MVP, UC-5):** dùng cơ chế combo một thành phần: thành phẩm nhập lô theo kg, hũ là món combo có **chữ đơn vị "hũ"** (BR-DM-43, sửa nhỏ BR-DM-01). Không cần đơn vị kho mới. Phương án khác: (a) tạm bán theo kg, khách thấy "đ/kg" cho hũ, dễ nhầm; (b) thêm đơn vị kho "cái/hũ" thật, sửa nhiều chỗ, để sau. |
| N6 | 🔴 | **Món ngâm tương mẫu: dữ liệu ở đâu, khi nào lên production?** Chưa có tên, giá, quy cách hũ, hạn dùng, ảnh thật; giấy an toàn thực phẩm "sẽ làm". | **Khuyên:** staging tạo 3 món nháp bằng dữ liệu giả (cá hồi, ghẹ, tôm ngâm tương) để anh test; production chỉ lên khi Lộc gửi tên, giá, quy cách hũ, hạn dùng, ảnh và `05-phap-ly.md` cho biết được rao bán chưa. Trước lúc đó có thể hiện món ở trạng thái "Hết hàng · Liên hệ" nếu memo pháp lý cho phép. |
| N7 | 🟡 | Mục Combo lọc theo nhóm hay theo loại? | **Theo nhóm "Combo"**, bỏ lọc `?type=combo` theo loại (để hũ ngâm tương không lọt vào Combo); link cũ `?type=combo` đưa về nhóm Combo. |
| N8 | 🟡 | Khuyến mãi theo ngày hay theo giờ? | **Theo ngày** (giờ VN, như giá niêm yết), đủ cho "mỗi ngày có món săn sale". Theo giờ để sau. |
| N9 | 🟡 | Ai được đặt giá khuyến mãi? | Năng lực `set_price` (Chủ, uỷ được Quản lý như giá bán). |
| N10 | 🟡 | Trần giảm của một kỳ khuyến mãi? | 50% giá niêm yết, là tham số, chỉnh theo `05-phap-ly.md`. |
| N11 | 🟡 | Giá thành phẩm ngâm tương ghi giá vốn thế nào? | Lộc tự nhập giá vốn/kg mỗi mẻ khi nhập lô, nhà cung cấp "Cá Về tự sản xuất"; nguyên liệu lấy từ lô đang bán thì Lộc điều chỉnh tồn lô đó. |

Các câu 🟡 giữ từ bản 12/12: Q5 (giữ nhóm cũ, không data migration cứng tên), Q6 (cho gắn món vào nhóm cha, ERP nhắc),
Q7 (link cũ ra trang trống có gợi ý). Pháp lý (giảm giá, khuyến mại, an toàn thực phẩm hàng tự làm): **xem `05-phap-ly.md`**
do `legal-vn` viết song song; phân tích này không kết luận luật.

## 11. Phải sửa ở 02-stories, 02b, 02c (chỉ liệt kê, chưa sửa)

- **02-stories.md**
  - Bỏ story/AC "nhãn Hot deal bật tay, không đổi giá, không gạch giá" (theo BR-DM-37, 38 cũ).
  - Thêm story: Chủ đặt, lên lịch, kết thúc sớm giá khuyến mãi (BR-DM-37, 39, 44); Shop hiện mục Hot deal tự gom, giá gạch,
    % giảm, ngày kết thúc (BR-DM-38); giỏ/đơn dùng giá khuyến mãi và báo khi giá đổi (BR-DM-41); mã giảm giá trên giá khuyến
    mãi với trần tổng (BR-DM-40, sau N3); cảnh báo dưới giá vốn theo `view_cost` (BR-DM-42).
  - Thêm story Ngâm tương: đơn vị "hũ" cho combo (BR-DM-43, sau N5), món mẫu (sau N6).
  - Sửa AC thứ tự cấp 1: Hot deal là mục ảo luôn đầu, không phải nhóm.
  - Sửa AC Combo: lọc theo nhóm (N7).
  - Thêm story `mkt-brand` sửa chữ "cấp đông" (sau N2).
  - AC chuyển món: điều kiện N1.
- **02b-tech-design.md**
  - Bỏ field nhãn Hot deal trên `Item`; thiết kế kỳ giá khuyến mãi (bảng, migration chỉ thêm), hàm "giá bán hôm nay" dùng
    chung cho Shop và đơn (thay `effective_price` ở `shop_api.py` và `_effective_price` ở `orders/services.py`).
  - Chụp giá niêm yết vào dòng đơn; cách tính trần tổng với mã/PricingRule; mã lỗi "giá đã đổi".
  - Contract API catalog thêm giá niêm yết, ngày kết thúc, đơn vị hiển thị, cờ/mục Hot deal.
  - Tên đơn vị hiển thị cho BUNDLE; bỏ lọc `type=combo`.
  - Test: giá vốn không lộ qua cảnh báo cho token không có `view_cost`; lãi lỗ lô với đơn khuyến mãi.
- **02c-giao-viec.md**
  - Chia lại lô: (1) cây nhóm + thứ tự (giữ), (2) giá khuyến mãi BE + ERP, (3) Shop Hot deal + giá gạch + giỏ, (4) đơn vị hũ +
    món mẫu, (5) chữ công khai (`mkt-brand`); bỏ lô/việc nhãn Hot deal cũ; lô 2–3 chờ N3, N4 và `05-phap-ly.md`; lô 4 chờ N5, N6.

## Duy chốt 20/12

| Câu | Duy chọn |
|---|---|
| N1, Q-L1 | **Cá hồi Na Uy vào nhóm cấp 1 mới "Cấp đông"**; cá thu, tôm sú, mực ống, bạch tuộc, ghẹ xanh vào Tươi sống (cá thu → Cá; 4 món còn lại → Hải sản). "Cấp đông" là dữ liệu, thứ tự do Lộc đặt; mặc định sau Tươi sống, trước Ngâm tương. |
| N3, Q-L2 | **Món Hot deal dùng thêm mã giảm giá được; tổng giảm của đơn ≤ 50% tiền hàng theo giá niêm yết**, phần vượt tự cắt (khớp decisions 2026-10-10). |
| N4 | PA-A: giá khuyến mãi có hạn riêng (theo khuyên). |
| N5 | **Hũ ngâm tương bán qua combo một thành phần, Shop hiện "đ/hũ"**; thành phẩm nhập lô theo kg, Lộc tự nhập giá vốn mỗi mẻ. |
| N6 | **Production hiện mục Ngâm tương với món mẫu ở trạng thái "Sắp có"**: không giá, không thêm giỏ, không đặt trước, server chặn tạo đơn (`05-phap-ly.md`). Mở bán khi Lộc có giấy an toàn thực phẩm và gửi tên, giá, quy cách, hạn dùng, ảnh. |
| Còn lại | Theo phương án khuyên: N2 `mkt-brand` soạn câu chung "hải sản tươi và cấp đông" cho chữ công khai, Lộc xác nhận; N7 Combo lọc theo nhóm; N8 khuyến mãi theo ngày giờ VN; N9 quyền `set_price`; N10/Q-L3 trần 50% chỉ nhắc khi đặt giá, không chặn; Q-L4 giá gạch là giá đã bán ít nhất 7 ngày ngay trước đợt (hệ thống tự lấy, không nhập tay). |

