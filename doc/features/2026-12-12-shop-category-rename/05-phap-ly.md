# Pháp lý danh mục Shop: Hot deal giảm giá thật, chữ "Tươi sống", hàng ngâm tương tự sản xuất

```mermaid
flowchart TD
  A["Lộc trả lời 6 câu ngày 20/12"] --> B["Hot deal giảm giá thật"]
  A --> C["Mục Tươi sống"]
  A --> D["Ngâm tương tự làm, bán theo hũ"]
  B --> B1["Không cần báo Sở Công Thương"]
  B1 --> B2["Hiện rõ giá cũ, giá mới, hạn kết thúc"]
  B2 --> B3["Giá gạch phải là giá đã bán thật ngay trước đó"]
  C --> C1{"Món có thật đánh bắt trong ngày, giữ mát?"}
  C1 -- "đúng" --> C2["Được xếp vào Tươi sống, kèm câu giải thích"]
  C1 -- "không, như cá hồi nhập hay hàng cấp đông" --> C3["Để mục khác, không ghi tươi sống"]
  D --> D1{"Lộc đã có giấy an toàn thực phẩm và tự công bố?"}
  D1 -- "chưa" --> D2["Chỉ hiện mục và món ở trạng thái Sắp có, không giá, không nhận đặt"]
  D1 -- "có" --> D3["Mở bán, nhãn hũ và trang món đủ thông tin"]
  B3 --> E{"Duy chốt các câu hỏi đỏ?"}
  C2 --> E
  D2 --> E
  E -- "chốt" --> F["PO và Tech Lead cập nhật story, thiết kế"]
```

> `legal-vn` · kiểm chứng ngày 20/12/2026 · Memo của bên IT, **không thay ý kiến luật sư**. Ô ⚠ là chỗ chưa đọc được
> nguyên văn bản gốc hoặc nguồn còn vênh nhau, cần luật sư hoặc cơ quan quản lý xác nhận trước khi dựa vào.

## 0. Kết luận nhanh

| # | Việc | Kết luận | Điều kiện chính |
|---|---|---|---|
| 1 | Hot deal **giảm giá thật** trên web tự chủ | **ĐẠT kèm điều kiện** | Không phải thông báo Sở Công Thương. Không còn trần 50% và trần 120 ngày/năm theo luật từ 26/6/2026, nhưng **giữ luật nội bộ** (mã giảm trần 50%, không cộng dồn). Giá gạch phải là giá đã bán thật ngay trước đợt, hệ thống tự lấy, không nhập tay. Hiện ngày giờ kết thúc. Không nâng giá trước khi giảm. |
| 2 | Chữ **"Tươi sống"** cho hàng đánh bắt trong ngày, giữ tủ mát | **ĐẠT kèm điều kiện** | Đúng nghĩa luật (thực phẩm chưa qua chế biến). Chỉ món **thật sự** đánh bắt trong ngày và **không cấp đông** mới vào mục này. **Cá hồi Na Uy** là hàng nhập, không thể "đánh bắt trong ngày" → không xếp vào đây nếu mục có câu "đánh bắt trong ngày" (🔴 Q-L1). Thêm câu mô tả mục. |
| 3a | Ngâm tương: **hiện mục và vài món "Sắp có"** trước khi có giấy | **ĐẠT kèm điều kiện** | Không giá, không nút giỏ, không đặt trước, không thu SĐT "báo khi có hàng", không câu công dụng. Server chặn đặt hàng, không chỉ ẩn nút. |
| 3b | Ngâm tương: **nhận đặt, bán** trước khi có giấy | **KHÔNG** | Sản xuất, kinh doanh thực phẩm chế biến bao gói sẵn mà chưa tự công bố: phạt 40–50 triệu, đình chỉ 1–3 tháng (NĐ 115/2018 Đ.20 k4, k5). Không có GCN cơ sở đủ điều kiện: 30–40 triệu (Đ.18 k2). |
| 4 | Cộng mã giảm giá lên giá Hot deal | **ĐẠT về luật, cần Duy quyết** | Luật không còn trần. Quyết định nội bộ 2026-10-10 ("không cộng dồn, lấy lợi hơn"; trần 50%) phải được Duy nói rõ có áp cho giá Hot deal hay không (🔴 Q-L2). |

## 1. Hot deal giảm giá thật

### 1.1 Lộc muốn gì (nguyên văn 20/12, tóm lại)

Mỗi ngày Lộc ghim một số món đang giảm giá lên mục Hot deal, như một bộ lọc "món đang giảm". Khi Lộc đặt giá Hot deal thì
giá món **ở mọi mục** (Combo, Cá, Hải sản) đều nhảy theo. Tháo khỏi Hot deal thì Lộc chỉnh giá lại. → Đây là **một giá bán duy
nhất cho món trong một khoảng thời gian**, có giá trước đó để so. Về luật, đó là **khuyến mại bằng hình thức giảm giá** khi
Shop trình bày là "giảm" (gạch giá, "% giảm", "Hot deal tới …"). Nếu Lộc chỉ hạ giá vĩnh viễn và không nói "giảm" thì là
**đổi giá niêm yết** bình thường, không phải khuyến mại.

### 1.2 Có phải thông báo, đăng ký Sở Công Thương không → **Không**

- Luật Thương mại 2005 Đ.88, Đ.92: giảm giá là một hình thức khuyến mại.
- NĐ 81/2018/NĐ-CP Đ.10 (tên điều hiện hành): "Bán hàng, cung ứng dịch vụ với giá thấp hơn giá bán hàng, cung ứng dịch vụ
  trước đó, được áp dụng trong thời gian khuyến mại đã thông báo (khuyến mại bằng hình thức giảm giá)".
- NĐ 81/2018 Đ.17 k2 điểm a (bản hợp nhất sau NĐ 239/2026): các hình thức ở **Đ.8, 9, 10, 11, 14 không phải thông báo**.
  Đ.17 k1 chỉ bắt thông báo cho hình thức ở Đ.12 (phiếu dự thi). Đăng ký chỉ áp cho khuyến mại mang tính may rủi.
- Nguồn: [Văn bản hợp nhất 55/VBHN-BCT, Đ.17 (LawPlayer, đồng bộ từ Công báo 09/7/2026)](https://lawplayer.com/vn/article/vn-congbao-469977/e0017) ·
  [KPMG: NĐ 239/2026](https://kpmg.com/vn/vi/insights/2026/07/decree-239-on-sales-promotion.html) ·
  [thuvienphapluat: VBHN 55/VBHN-BCT](https://thuvienphapluat.vn/van-ban/Thuong-mai/Van-ban-hop-nhat-55-VBHN-BCT-2026-Nghi-dinh-huong-dan-Luat-thuong-mai-ve-xuc-tien-thuong-mai-713549.aspx).
- Khớp với kết luận memo cũ `doc/features/2026-10-06-shop-giao-dien-moi/05-phap-ly.md` mục 7 (mã giảm giá không phải thông báo).

### 1.3 Trần % giảm và thời gian tối đa → **Luật không còn trần từ 26/6/2026; giữ trần nội bộ**

| Giới hạn | Trước 26/6/2026 | Từ 26/6/2026 (NĐ 239/2026/NĐ-CP, ký và hiệu lực 26/6/2026) | Nguồn |
|---|---|---|---|
| Mức giảm tối đa | 50% giá ngay trước thời gian khuyến mại (NĐ 81 Đ.7 k2, sửa bởi NĐ 128/2024, hiệu lực 01/12/2024; Thông tư 39/2025/TT-BCT, hiệu lực 01/7/2025). Ngoại lệ không áp trần: hàng **thực phẩm tươi sống**, hàng bình ổn giá, DN giải thể/đổi ngành | **Đ.7 "(được bãi bỏ)"** theo k1 Đ.11 NĐ 239/2026. Đ.10 k1 còn dẫn chiếu Đ.7 → dẫn chiếu treo | [VBHN 55 Đ.7](https://lawplayer.com/vn/article/vn-congbao-469977/e0007) · [VBHN 55 Đ.10](https://lawplayer.com/vn/article/vn-congbao-469977/e0010) · [vnen: bảng so sánh](https://vnen.vn/bai-viet/khuyen-mai-2026-bo-tran-giam-gia-50-phan-tram) · [lsvn: ngoại lệ tươi sống, NĐ 128/2024](https://lsvn.vn/giam-gia-khuyen-mai-hang-hoa-dich-vu-khong-duoc-vuot-qua-50-gia-ban-a148560.html) · [Bộ Công Thương: TT 39/2025](https://moit.gov.vn/van-ban-phap-luat/thong-tu-quy-dinh-han-muc-toi-da-ve-gia-tri-cua-hang-hoa-dich-vu-dung-de-khuyen-mai-muc-giam-gia-toi-da-doi-voi-hang-hoa.html) |
| Tổng thời gian giảm giá trong năm | 120 ngày/năm (NĐ 81 Đ.10 k5) | **Đ.10 k5 "(được bãi bỏ)"** | [VBHN 55 Đ.10](https://lawplayer.com/vn/article/vn-congbao-469977/e0010) · [KPMG](https://kpmg.com/vn/vi/insights/2026/07/decree-239-on-sales-promotion.html) |
| Một đợt tối đa bao nhiêu ngày | Không thấy quy định riêng | Không thấy quy định | (không có nguồn nào nêu) |
| Còn cấm | — | Không giảm giá hàng Nhà nước định giá cụ thể (Đ.10 k2); không thấp hơn giá tối thiểu Nhà nước quy định (k3); **cấm lợi dụng để bán phá giá** (k4). Hải sản không thuộc diện định giá | [VBHN 55 Đ.10](https://lawplayer.com/vn/article/vn-congbao-469977/e0010) |

**Đánh giá:**
- Ngay cả trước 26/6/2026, **thực phẩm tươi sống đã được miễn trần 50%**. Hải sản tươi của Cá Về không bị trần theo cả luật cũ lẫn luật mới.
- Thông tư 39/2025/TT-BCT hướng dẫn Đ.6, Đ.7. Hai điều đó đã bị bãi bỏ, nên thông tư **mất căn cứ**. ⚠ Chưa thấy văn bản bãi bỏ
  thông tư; một vài nguồn tư vấn vẫn coi trần 50% "còn song song". Ý kiến của em: rủi ro thấp với hàng tươi sống vì đã được miễn
  từ trước. Với **hàng ngâm tương** (chế biến, không phải tươi sống) thì đây là chỗ nên nhờ luật sư xác nhận nếu sau này giảm quá 50%.
- **Đề xuất (không lật quyết định):** giữ trần nội bộ BR-DM-21 (mã giảm ≤ 50%) như hiện nay. Với giá Hot deal, ERP **nhắc** (không
  chặn) khi giá Hot deal thấp hơn 50% giá trước đó. Muốn chặn hay không là Duy quyết (🔴 Q-L3).
- Bán dưới giá vốn để đẩy hàng sắp hết hạn tự nó **không phải** "bán phá giá" bị cấm theo nghĩa Luật Cạnh tranh và Luật Giá
  (hai luật này nhắm doanh nghiệp có vị trí thống lĩnh hoặc mục đích loại đối thủ) ⚠ chưa kiểm nguyên văn. Cảnh báo giá thấp hơn giá
  vốn là việc nội bộ, chỉ người có quyền xem giá vốn thấy (BA Q11, bất biến 1), không bao giờ ra Shop.

### 1.4 Giá gạch phải là giá thật → **bắt buộc**

- Luật BVQLNTD 2023 (Luật 19/2023/QH15, hiệu lực 01/7/2024) Đ.10 k1 điểm a: cấm "lừa dối hoặc gây nhầm lẫn cho người tiêu
  dùng thông qua việc cung cấp thông tin sai lệch" về sản phẩm, nội dung giao dịch. [hethongphapluat: Đ.10](https://hethongphapluat.com/luat-bao-ve-quyen-loi-nguoi-tieu-dung-2023/dieu-10)
- Luật Thương mại 2005 Đ.100: cấm khuyến mại gian dối. Luật Quảng cáo 2012 Đ.19 (sửa bởi Luật 75/2025/QH15, hiệu lực 01/01/2026):
  nội dung quảng cáo phải trung thực, không gây nhầm lẫn. [luatvietnam: Luật Quảng cáo sửa đổi 75/2025](https://luatvietnam.vn/thuong-mai/luat-quang-cao-sua-doi-2025-so-75-2025-qh15-404208-d1.html)
- NĐ 81 Đ.10 định nghĩa giảm giá là giá thấp hơn **"giá bán … trước đó"**. Sau khi bỏ Đ.7, luật **không còn câu định nghĩa** giá
  trước đó là bao lâu ⚠ ([VBHN 55 Đ.10](https://lawplayer.com/vn/article/vn-congbao-469977/e0010)). Nâng giá rồi giảm để tạo
  mức giảm ảo bị nhiều nguồn coi là vi phạm, phạt theo NĐ 98/2020 Đ.33 (sửa bởi NĐ 24/2025) ⚠ mức tiền nguồn vênh nhau (10–20
  hay 20–40 triệu), chưa đọc nguyên văn bản hợp nhất. [thuvienphapluat: tăng giá trước khuyến mại](https://thuvienphapluat.vn/phap-luat-doanh-nghiep/cau-hoi-thuong-gap/co-duoc-phep-tang-gia-hang-hoa-dich-vu-truoc-dot-khuyen-mai-khong-2468.html)

**Quy tắc đề xuất cho hệ thống (để không phụ thuộc vào trí nhớ của Lộc):**
1. **Giá gạch = giá bán đang hiệu lực ngay trước lúc bật Hot deal**, hệ thống tự lấy từ lịch sử Item Price. Lộc **không nhập tay** giá gạch.
2. Giá đó phải đã áp dụng **ít nhất 7 ngày liền** trước đợt. Món mới hoặc giá vừa đổi trong 7 ngày → không hiện giá gạch, chỉ hiện
   nhãn "Hot deal" và giá hiện tại. Con số 7 ngày là **đề xuất thận trọng của em, không phải luật Việt Nam** (EU dùng 30 ngày
   thấp nhất trước đó). Duy chọn số ngày (🔴 Q-L4).
3. Không cho **tăng** giá món trong 7 ngày trước khi bật Hot deal (hoặc nếu có tăng thì giá gạch lấy giá **thấp nhất** trong 7 ngày).
4. % giảm hiện trên Shop tính từ hai giá đó, làm tròn **xuống** (không thổi phồng).
5. AuditLog ghi bật/tắt Hot deal, giá trước, giá deal, giờ bắt đầu, kết thúc (đã có thói quen AuditLog cho giá).

### 1.5 Web phải hiện gì

- Luật Thương mại Đ.97 k1: chương trình khuyến mại phải công khai tên, giá hàng, thời gian bắt đầu và kết thúc, điều kiện nếu có.
  [thuvienphapluat: Đ.97](https://thuvienphapluat.vn/hoi-dap-phap-luat/thuong-nhan-co-quyen-lua-chon-hinh-thuc-khuyen-mai-khong-thong-tin-phai-thong-bao-cong-khai-khi-thu-138014718.html)
- NĐ 248/2026 Đ.6 k1 điểm d (đã dẫn trong memo 06/10 mục 7): cung cấp thông tin khuyến mại cho người mua **trước khi đặt hàng**.
- Vì vậy: **Hot deal phải có giờ kết thúc** (bắt buộc nhập trong ERP, không để trống). Lộc nói "mỗi ngày" → mặc định 23:59 cùng ngày, Lộc
  đổi được. Hết giờ → giá về giá trước đó **tự động** (Lộc muốn chỉnh tay thì chỉnh sau), món rời mục Hot deal. Như vậy câu "tới
  23:59" trên Shop luôn đúng.
- Tắt Hot deal sớm hơn giờ đã hiện mà không vì hết hàng là rủi ro "không thực hiện đúng khuyến mại đã công bố" (giống mã giảm giá,
  memo 06/10 mục 7) ⚠. Cho phép tắt sớm khi **hết hàng**; tắt vì lý do khác thì ERP hỏi lý do, ghi AuditLog.
- Khách đã đặt (đơn đã tạo, đang chờ thanh toán) trong giờ deal thì giữ giá deal cho đơn đó, kể cả khi deal hết giờ lúc khách đang quét QR.

**Câu chữ đề xuất (mkt-brand soát giọng văn, FE đặt chỗ):**

| Vị trí | Câu |
|---|---|
| Đầu mục Hot deal | "Hot deal hôm nay: món đang giảm giá, giá áp dụng tới giờ ghi trên từng món. Số lượng có hạn." |
| Thẻ món có giá gạch | Giá mới đậm · giá cũ gạch ngang · "−[x]%" · dòng nhỏ "Đến 23:59 dd/mm" |
| Thẻ món không đủ điều kiện gạch giá | Nhãn "Hot deal" · giá hiện tại · "Đến 23:59 dd/mm" (không gạch, không %) |
| Trang món, dưới giá | "Giá Hot deal áp dụng tới [hh:mm dd/mm]. Giá cũ [x]đ là giá bán ngay trước đợt giảm." |
| Giỏ, đặt hàng | Giá dòng là giá deal; nếu deal hết giờ trước khi khách bấm Đặt hàng: "Giá món [tên] đã đổi vì Hot deal kết thúc lúc [hh:mm]." |
| Trang Chính sách thanh toán (CMS), mục mới "Hot deal" | "Hot deal là giá giảm của từng món trong thời gian ghi kèm món. Giá cũ hiển thị là giá Cá Về bán ngay trước đợt giảm. Đơn đặt trong thời gian Hot deal giữ giá Hot deal. [Mã giảm giá áp dụng / không áp dụng cùng Hot deal — theo Q-L2]." |

Không dùng chữ "rẻ nhất", "giá sốc nhất thị trường", "giá gốc" (gợi giá vốn), "xả kho", "cận hạn" (lộ tuổi lô, trái decisions 10–11/10).

### 1.6 Quan hệ với mã giảm giá đang có

- Luật: không còn trần tổng (Đ.6, Đ.7 bỏ). Cộng Hot deal + mã **không trái luật** nếu công khai rõ.
- Quyết định nội bộ đang hiệu lực: mã ≤ 50% giá trị hàng, mỗi đơn 1 mã; PricingRule "không cộng dồn, lấy lợi hơn" (decisions
  2026-09-10, 2026-10-10). Hot deal theo cách Lộc mô tả **là đổi giá bán** (Item Price), nên mã giảm giá sẽ tính trên giá đã giảm.
  Ví dụ: giá trước 200.000đ, Hot deal 120.000đ (−40%), mã 50% → khách trả 60.000đ, tức −70% so với giá trước. Luật cho phép; câu
  hỏi là Lộc có muốn không (lỗ ngoài ý muốn).
- **Đề xuất mặc định:** mã giảm giá **vẫn dùng được** cùng Hot deal (đơn giản, khách dễ hiểu), trần 50% tính trên giá đang bán; nếu
  Lộc không muốn thì mã có tuỳ chọn "không áp cho món Hot deal" và Shop phải ghi rõ câu đó ở giỏ khi mã không áp. Duy chọn (🔴 Q-L2).
  Không đổi quyết định 2026-10-10 khi Duy chưa chốt.

## 2. Chữ "Tươi sống"

- Luật ATTP 55/2010/QH12 Đ.2 k21: "**Thực phẩm tươi sống** là thực phẩm chưa qua chế biến bao gồm thịt, trứng, cá, thuỷ hải sản,
  rau, củ, quả tươi và các thực phẩm khác chưa qua chế biến". [hethongphapluat: Luật ATTP Đ.2](https://hethongphapluat.com/luat-an-toan-thuc-pham-2010/dieu-2)
  Luật ATTP sửa đổi **chưa thông qua**, lùi sang Kỳ họp 3 (dự kiến 5/2027). [danviet](https://danviet.vn/quoc-hoi-thong-nhat-lui-thoi-diem-xem-xet-thong-qua-5-du-an-luat-co-luat-an-toan-thuc-pham-sua-doi-d1476735.html)
- → Hải sản đánh bắt trong ngày, giữ tủ mát, chưa chế biến **đúng là thực phẩm tươi sống theo luật**. Dùng chữ "Tươi sống" **ĐẠT**.
- Rủi ro nằm ở **cách người mua hiểu**: nhiều người hiểu "tươi sống" là còn sống hoặc chưa từng cấp đông. Ghi sai thì vướng Luật BVQLNTD
  Đ.10 k1 điểm a (thông tin sai lệch về sản phẩm). Nên:
  1. **Chỉ món đúng mô tả** mới vào mục Tươi sống. Hàng cấp đông (decisions 14/11 ghi hàng web từng là cấp đông) để mục "Cấp đông" riêng
     như Lộc định làm sau. Cần Lộc xác nhận **6 món hiện tại** đang bán tươi, không phải cấp đông (🔴 Q-L1).
  2. **Cá hồi Na Uy** (`CA-HOI-NU`) là hàng nhập khẩu, không thể "đánh bắt trong ngày". Nếu giữ trong mục Tươi sống thì câu mô tả mục
     **không được** ghi "đánh bắt trong ngày" cho cả mục, mà ghi theo từng món; hoặc chuyển cá hồi sang mục khác (🔴 Q-L1).
  3. Câu mô tả mục (dưới tiêu đề "Tươi sống"), đề xuất: **"Hải sản tươi, chưa cấp đông, giữ lạnh từ lúc về vựa tới khi giao."**
     Nếu từng món thật sự đánh bắt trong ngày thì thêm ở trang món: "Đánh bắt trong ngày tại [vùng biển/cảng]" (BR-DM-25: nguồn hàng ghi vùng
     biển hoặc cảng, không ghi tên tàu, ngày nhập lô).
  4. Không ghi nhiệt độ cụ thể ("0–4°C") khi vựa chưa đo và giữ được thật.
  5. Câu "bảo quản" trên trang món nên ghi cách khách giữ sau khi nhận (vd "Giữ ngăn mát, dùng trong [x] ngày") — con số do Lộc xác nhận.
- Ghi chú: BR-DM-36 (BA đề xuất) "không khẳng định trạng thái hàng trái sự thật" là đúng hướng; memo này là căn cứ pháp lý cho rule đó.

## 3. Ngâm tương tự sản xuất, bán theo hũ

### 3.1 Văn bản đang áp dụng (kiểm 20/12/2026)

- **NĐ 15/2018/NĐ-CP** (hướng dẫn Luật ATTP) **đang được áp dụng lại**: NĐ 46/2026/NĐ-CP (thay NĐ 15) bị **tạm ngưng** bởi Nghị quyết
  15/2026/NQ-CP ngày 06/4/2026, tới khi Luật ATTP sửa đổi và nghị định hướng dẫn có hiệu lực.
  [VCCI](https://www.vcci.com.vn/tin-tuc/chinh-thuc-tam-ngung-hieu-luc-nghi-dinh-so-46-2026-nd-cp) ·
  [thuvienphapluat: NQ 15/2026](https://thuvienphapluat.vn/van-ban/Bo-may-hanh-chinh/Resolution-15-2026-NQ-CP-suspension-of-effect-of-Decree-46-2026-ND-CP-700751.aspx) ·
  [Cần Thơ PBGDPL](https://pbgdpl.cantho.gov.vn/tam-ngung-hieu-luc-nghi-dinh-so-462026nd-cp-den-khi-co-luat-an-toan-thuc-pham-sua-doi)
- **NĐ 115/2018/NĐ-CP** (xử phạt ATTP, sửa bởi NĐ 124/2021) còn hiệu lực; có dự thảo sửa đổi 10/2025, chưa thấy ban hành ⚠.
- **NĐ 43/2017/NĐ-CP** về nhãn hàng hoá, sửa bởi **NĐ 111/2021/NĐ-CP** (hiệu lực 15/02/2022).
  [thuvienphapluat: NĐ 111/2021](https://thuvienphapluat.vn/van-ban/thuong-mai/Nghi-dinh-111-2021-ND-CP-sua-doi-Nghi-dinh-43-2017-ND-CP-497099.aspx)

### 3.2 Lộc cần những giấy gì

| Việc | Căn cứ | Áp cho ngâm tương | Ghi chú |
|---|---|---|---|
| **Tự công bố sản phẩm** | NĐ 15/2018 Đ.4 k1: thực phẩm **đã qua chế biến bao gói sẵn** phải tự công bố. Đ.5 k1: bản tự công bố (Mẫu 01 Phụ lục I) + **phiếu kiểm nghiệm** trong 12 tháng, của phòng được chỉ định hoặc ISO 17025. Đ.5 k2: đăng công khai (web hoặc niêm yết trụ sở) và nộp 1 bản cho cơ quan UBND tỉnh chỉ định; **ngay sau khi tự công bố được sản xuất, kinh doanh** | **Có**: hũ cá hồi, ghẹ, tôm ngâm tương có nhãn là thực phẩm chế biến bao gói sẵn (Luật ATTP Đ.2 k27) | Mỗi loại (cá hồi, ghẹ, tôm…) là một sản phẩm, mỗi loại một bản công bố + kiểm nghiệm. Đổi tên, thành phần → công bố lại (Đ.5 k4). [Đ.4](https://hethongphapluat.com/nghi-dinh-15-2018-nd-cp-huong-dan-luat-an-toan-thuc-pham/dieu-4) · [Đ.5](https://hethongphapluat.com/nghi-dinh-15-2018-nd-cp-huong-dan-luat-an-toan-thuc-pham/dieu-5) |
| **Giấy chứng nhận cơ sở đủ điều kiện ATTP** | NĐ 15/2018 Đ.12 k1 liệt kê cơ sở **không** phải cấp: sản xuất ban đầu nhỏ lẻ; không địa điểm cố định; **sơ chế** nhỏ lẻ; **kinh doanh** thực phẩm nhỏ lẻ; kinh doanh thực phẩm bao gói sẵn; … ; cơ sở đã có HACCP/ISO 22000/… | **Khả năng cao là phải có**: ngâm tương là **chế biến**, không phải sơ chế; danh sách miễn không có "sản xuất thực phẩm chế biến nhỏ lẻ" ⚠ | Cơ sở được miễn vẫn phải giữ điều kiện ATTP (Đ.12 k2) và thường ký **bản cam kết** với địa phương. [Đ.12](https://hethongphapluat.com/nghi-dinh-15-2018-nd-cp-huong-dan-luat-an-toan-thuc-pham/dieu-12) |
| **Cơ quan quản lý** | NĐ 15/2018 chia theo ngành (thuỷ sản và sản phẩm thuỷ sản → Bộ Nông nghiệp, nay **Bộ Nông nghiệp và Môi trường**; thực phẩm hỗn hợp nhiều ngành có quy tắc riêng) | ⚠ Hũ hải sản + nước tương là sản phẩm hỗn hợp. **Lộc hỏi** Chi cục/Sở phụ trách ATTP của tỉnh nơi đặt cơ sở sản xuất xem nộp ở đâu | Em chưa đọc được nguyên văn Phụ lục phân công ngành |
| **Nhãn hũ** | NĐ 43/2017 Đ.10 + Phụ lục I (thay bởi NĐ 111/2021), nhóm thực phẩm | Bắt buộc bằng tiếng Việt: **tên sản phẩm**; **tên, địa chỉ tổ chức chịu trách nhiệm** (cơ sở sản xuất); **định lượng** (khối lượng tịnh); **ngày sản xuất**; **hạn sử dụng**; **thành phần** (cả phụ gia, chất gây dị ứng nên ghi: giáp xác, đậu nành, lúa mì trong nước tương); **xuất xứ**; **hướng dẫn bảo quản** (ngăn mát/đông, nhiệt độ); **hướng dẫn sử dụng**, **cảnh báo** (vd "hải sản sống ngâm, không dành cho phụ nữ mang thai, trẻ nhỏ" nếu là đồ sống) ⚠ danh sách theo hiểu biết của em, chưa đọc nguyên văn Phụ lục I | Nhãn phải khớp bản tự công bố. Trang món trên web nên hiện **cùng thông tin** với nhãn (NĐ 248/2026 bắt công khai thông tin hàng hoá trước khi chào bán ⚠ chưa đọc điều cụ thể) |
| **Đăng ký ngành nghề** | Luật Doanh nghiệp | Cá Về là doanh nghiệp (decisions 11/10 S-14) → bổ sung ngành **chế biến, bảo quản thuỷ sản** nếu chưa có | Việc của Lộc + kế toán |
| Giấy khám sức khoẻ, tập huấn ATTP cho người làm | Luật ATTP + NĐ 15/2018 | Có, cho người trực tiếp làm | Thường nằm trong hồ sơ xin GCN |

**Lưu ý an toàn (không phải luật, là rủi ro thật):** đồ "ngâm tương" kiểu Hàn thường là **hải sản sống** ngâm. Nguy cơ ký sinh trùng,
vi sinh cao; nếu khách ngộ độc thì trách nhiệm bồi thường của người bán (Luật BVQLNTD 2023, phần trách nhiệm với sản phẩm khuyết tật ⚠ chưa ghi số điều) và xử lý hình sự khi nghiêm trọng (BLHS Đ.317).
Kiểm nghiệm và hạn dùng thật ngắn là bắt buộc, không phải hình thức.

### 3.3 Mức phạt nếu bán trước khi có giấy (NĐ 115/2018)

| Hành vi | Mức (cá nhân) | Điều |
|---|---|---|
| Sản xuất sản phẩm thuộc diện tự công bố mà **không có bản tự công bố** | **40–50 triệu**, đình chỉ hoạt động **1–3 tháng**, buộc thu hồi | Đ.20 k4, k5, k6 · [nguồn](https://hethongphapluat.com/nghi-dinh-115-2018-nd-cp-quy-dinh-xu-phat-vi-pham-hanh-chinh-ve-an-toan-thuc-pham/dieu-20) |
| Không đăng tải, niêm yết, nộp bản tự công bố; không lưu hồ sơ | 15–20 triệu | Đ.20 k1 |
| Dùng phiếu kiểm nghiệm hết hạn, sai phòng, thiếu chỉ tiêu | 20–30 triệu | Đ.20 k2 |
| Sản xuất, kinh doanh thực phẩm **không có GCN cơ sở đủ điều kiện** (khi thuộc diện phải có) | **30–40 triệu**, buộc thu hồi/tiêu huỷ | Đ.18 k2, k4 · [nguồn](https://hethongphapluat.com/nghi-dinh-115-2018-nd-cp-quy-dinh-xu-phat-vi-pham-hanh-chinh-ve-an-toan-thuc-pham/dieu-18) |
| Nhãn sai, thiếu nội dung bắt buộc | ⚠ chưa xác minh điều và mức | NĐ 115/2018 hoặc NĐ 119/2017 (sửa bởi NĐ 126/2021) |

⚠ Mức trên đọc từ bản đăng trên hethongphapluat (không ghi rõ đã cập nhật NĐ 124/2021). NĐ 115 quy định mức ở Chương II là mức cho
cá nhân, **tổ chức (như doanh nghiệp Cá Về) thường gấp 2 lần** ⚠ chưa đọc nguyên văn điều về mức phạt tổ chức. Luật sư/kế toán xác nhận.

### 3.4 Có được hiện trên web trước khi có giấy không

- **Nhận đặt, nhận tiền, nhận "đặt trước" → KHÔNG.** Đó là kinh doanh sản phẩm chưa tự công bố.
- **Hiện mục và món ở trạng thái "Sắp có" → ĐẠT kèm điều kiện** (rủi ro thấp, vùng xám nhỏ: chào hàng cụ thể có thể bị coi là quảng cáo
  thực phẩm, mà quảng cáo phải phù hợp bản công bố — NĐ 15/2018 Đ.27 ⚠). Điều kiện:
  1. Thẻ món: ảnh (nhãn "Ảnh minh hoạ" nếu không phải ảnh hũ thật), tên, nhãn **"Sắp có"**. **Không giá, không nút "Thêm vào giỏ", không
     chọn số lượng.**
  2. **Không** câu công dụng, sức khoẻ, "an toàn", "sạch", "đạt chuẩn", "đã kiểm nghiệm" cho tới khi có giấy thật.
  3. **Không** ô "Báo tôi khi có hàng" thu SĐT/email: thu dữ liệu cá nhân mới, cần mục đích, đồng ý và chính sách riêng (Luật BVDLCN 91/2025,
     bất biến 9). Muốn có thì làm lô riêng sau.
  4. **Server chặn**: API Shop không trả giá cho món "Sắp có"; API tạo đơn từ chối món đó kể cả khi có ai gọi thẳng API (không chỉ ẩn nút).
  5. Dòng mô tả mục Ngâm tương: **"Các món ngâm tương do Cá Về tự làm sẽ mở bán sớm. Hiện chưa nhận đặt."**
     Không ghi "đang làm giấy tờ" (không cần, và dễ gây lo ngại); không hẹn ngày cụ thể nếu chưa chắc.
  6. Lộc/Duy bật "mở bán" từng món **chỉ sau khi** có bản tự công bố (và GCN nếu phải có). ERP nên có ô ghi **số/ngày bản tự công bố** khi
     chuyển món từ "Sắp có" sang "Đang bán" — đề xuất cho Tech Lead, không bắt buộc về luật nhưng giúp không mở bán nhầm.
- Khi mở bán: trang món hiện đủ thông tin như nhãn (mục 3.2), **hạn dùng và cách bảo quản**; hũ bán theo **hũ** (lệch BR-DM-01 "kg/combo"
  → việc của BA/PO, BA đã ghi Q8).

## 4. Việc của ai

**Lộc (thủ tục, IT chỉ nhắc):**
- [ ] Xác nhận 6 món hiện tại là tươi, chưa cấp đông; cá hồi Na Uy xếp ở đâu (Q-L1).
- [ ] Ngâm tương: hỏi cơ quan ATTP địa phương nộp hồ sơ ở đâu; xin GCN cơ sở đủ điều kiện (hoặc được xác nhận thuộc diện miễn + ký cam kết);
      kiểm nghiệm từng loại; tự công bố từng sản phẩm; in nhãn đủ nội dung; bổ sung ngành nghề chế biến thuỷ sản nếu thiếu.
- [ ] Gửi IT số/ngày bản tự công bố và ảnh nhãn thật trước khi bật mở bán.
- [ ] Hot deal: chỉ đặt giá deal thấp hơn giá **đang bán thật**; không tăng giá trước rồi giảm.

**IT (Duy + đội):**
- [ ] Hot deal: giờ kết thúc bắt buộc; giá gạch hệ thống tự lấy, điều kiện số ngày (Q-L4); hết giờ tự về giá trước; đơn đã tạo giữ giá;
      AuditLog; câu chữ mục 1.5; mục "Hot deal" trong Chính sách thanh toán (CMS).
- [ ] Quy tắc mã giảm giá với món Hot deal theo Q-L2; câu ở giỏ nếu mã không áp.
- [ ] Tươi sống: câu mô tả mục (mục 2), xếp món theo trả lời Q-L1.
- [ ] Ngâm tương: trạng thái "Sắp có" (không giá, không đặt, server chặn), câu mô tả mục, không thu SĐT.
- [ ] PO/Tech Lead cập nhật `02-stories.md`, `02b-tech-design.md` theo memo này (BA đã ghi BR-DM-37/38 "không gạch giá v1": nay Lộc chọn
      giảm giá thật nên cần sửa, không phải việc của memo này).

**Không chặn production** nếu Hot deal chưa gạch giá (chỉ nhãn + giá hiện tại + giờ kết thúc). **Chặn mở bán ngâm tương** tới khi Lộc có giấy.

## 5. Câu hỏi 🔴 cho Duy

| # | Câu hỏi | Em đề xuất |
|---|---|---|
| Q-L1 | 6 món hiện tại có đúng tươi, chưa cấp đông không? Cá hồi Na Uy (hàng nhập) có để trong "Tươi sống" không? | Câu mô tả mục không ghi "đánh bắt trong ngày" cho cả mục; ghi ở từng món đúng sự thật. Cá hồi giữ trong Tươi sống nếu là cá tươi ướp lạnh nhập về, không cấp đông. |
| Q-L2 | Mã giảm giá có dùng cùng món Hot deal không? | Có, trần 50% tính trên giá đang bán; mã có tuỳ chọn "không áp cho món Hot deal" để Lộc tự tắt khi cần. |
| Q-L3 | ERP có **chặn** giá Hot deal thấp hơn 50% giá trước không? | Chỉ nhắc, không chặn (luật đã bỏ trần; hàng tươi sống đã miễn từ trước). |
| Q-L4 | Giá gạch cần món đã bán ở giá đó bao nhiêu ngày liền trước đợt? | 7 ngày; ít hơn thì không gạch giá. |

## 6. Ô ⚠ cần luật sư xác nhận (không chặn đợt này)

1. Thông tư 39/2025/TT-BCT còn hiệu lực sau khi Đ.6, Đ.7 NĐ 81 bị bãi bỏ không (chỉ quan trọng khi giảm hàng **không** tươi sống quá 50%).
2. Mức phạt hiện hành cho tăng giá trước khuyến mại, khuyến mại gian dối (NĐ 98/2020 sửa bởi NĐ 24/2025).
3. Cơ sở chế biến ngâm tương quy mô nhỏ có thuộc diện miễn GCN không, cơ quan nào quản lý sản phẩm hỗn hợp thuỷ sản + nước tương.
4. Danh sách nội dung nhãn bắt buộc cho nhóm thực phẩm (Phụ lục I NĐ 111/2021) và mức phạt nhãn.
5. Mức phạt NĐ 115/2018 sau NĐ 124/2021 và hệ số cho tổ chức.

## Nguồn (truy cập 20/12/2026)

- Khuyến mại: [VBHN 55/VBHN-BCT toàn văn (LawPlayer)](https://lawplayer.com/vn/act/vn-congbao-469977) · [Đ.7](https://lawplayer.com/vn/article/vn-congbao-469977/e0007) · [Đ.10](https://lawplayer.com/vn/article/vn-congbao-469977/e0010) · [Đ.17](https://lawplayer.com/vn/article/vn-congbao-469977/e0017) · [thuvienphapluat: VBHN 55](https://thuvienphapluat.vn/van-ban/Thuong-mai/Van-ban-hop-nhat-55-VBHN-BCT-2026-Nghi-dinh-huong-dan-Luat-thuong-mai-ve-xuc-tien-thuong-mai-713549.aspx) · [KPMG: NĐ 239/2026](https://kpmg.com/vn/vi/insights/2026/07/decree-239-on-sales-promotion.html) · [PwC: NĐ 239](https://www.pwc.com/vn/vn/publications/news-brief/260716-decree-239-promotion-schemes.html) · [vnen: bỏ trần 50%](https://vnen.vn/bai-viet/khuyen-mai-2026-bo-tran-giam-gia-50-phan-tram) · [ketoan.man: điểm mới NĐ 239](https://ketoan.man.net.vn/diem-moi-nghi-dinh-239-2026-nd-cp/) · [lsvn: NĐ 128/2024, ngoại lệ tươi sống](https://lsvn.vn/giam-gia-khuyen-mai-hang-hoa-dich-vu-khong-duoc-vuot-qua-50-gia-ban-a148560.html) · [Bộ Công Thương: TT 39/2025](https://moit.gov.vn/van-ban-phap-luat/thong-tu-quy-dinh-han-muc-toi-da-ve-gia-tri-cua-hang-hoa-dich-vu-dung-de-khuyen-mai-muc-giam-gia-toi-da-doi-voi-hang-hoa.html) · [thuvienphapluat: Đ.97 Luật Thương mại](https://thuvienphapluat.vn/hoi-dap-phap-luat/thuong-nhan-co-quyen-lua-chon-hinh-thuc-khuyen-mai-khong-thong-tin-phai-thong-bao-cong-khai-khi-thu-138014718.html) · [thuvienphapluat: tăng giá trước khuyến mại](https://thuvienphapluat.vn/phap-luat-doanh-nghiep/cau-hoi-thuong-gap/co-duoc-phep-tang-gia-hang-hoa-dich-vu-truoc-dot-khuyen-mai-khong-2468.html) · [NĐ 24/2025 sửa NĐ 98/2020](https://english.luatvietnam.vn/cong-nghiep/decree-24-2025-nd-cp-penalties-on-administrative-violations-in-commercial-activities-390766-d1.html)
- Người tiêu dùng, quảng cáo: [Luật BVQLNTD 2023 Đ.10](https://hethongphapluat.com/luat-bao-ve-quyen-loi-nguoi-tieu-dung-2023/dieu-10) · [Luật Quảng cáo sửa đổi 75/2025](https://luatvietnam.vn/thuong-mai/luat-quang-cao-sua-doi-2025-so-75-2025-qh15-404208-d1.html)
- ATTP: [Luật ATTP 2010 Đ.2](https://hethongphapluat.com/luat-an-toan-thuc-pham-2010/dieu-2) · [NĐ 15/2018 Đ.4](https://hethongphapluat.com/nghi-dinh-15-2018-nd-cp-huong-dan-luat-an-toan-thuc-pham/dieu-4) · [Đ.5](https://hethongphapluat.com/nghi-dinh-15-2018-nd-cp-huong-dan-luat-an-toan-thuc-pham/dieu-5) · [Đ.12](https://hethongphapluat.com/nghi-dinh-15-2018-nd-cp-huong-dan-luat-an-toan-thuc-pham/dieu-12) · [NĐ 115/2018 Đ.18](https://hethongphapluat.com/nghi-dinh-115-2018-nd-cp-quy-dinh-xu-phat-vi-pham-hanh-chinh-ve-an-toan-thuc-pham/dieu-18) · [Đ.20](https://hethongphapluat.com/nghi-dinh-115-2018-nd-cp-quy-dinh-xu-phat-vi-pham-hanh-chinh-ve-an-toan-thuc-pham/dieu-20) · [VCCI: tạm ngưng NĐ 46/2026](https://www.vcci.com.vn/tin-tuc/chinh-thuc-tam-ngung-hieu-luc-nghi-dinh-so-46-2026-nd-cp) · [NQ 15/2026/NQ-CP](https://thuvienphapluat.vn/van-ban/Bo-may-hanh-chinh/Resolution-15-2026-NQ-CP-suspension-of-effect-of-Decree-46-2026-ND-CP-700751.aspx) · [Luật ATTP sửa đổi lùi sang Kỳ họp 3](https://danviet.vn/quoc-hoi-thong-nhat-lui-thoi-diem-xem-xet-thong-qua-5-du-an-luat-co-luat-an-toan-thuc-pham-sua-doi-d1476735.html) · [NĐ 111/2021 sửa NĐ 43/2017 về nhãn](https://thuvienphapluat.vn/van-ban/thuong-mai/Nghi-dinh-111-2021-ND-CP-sua-doi-Nghi-dinh-43-2017-ND-CP-497099.aspx)
- Memo cũ đối chiếu: `doc/features/2026-10-06-shop-giao-dien-moi/05-phap-ly.md` mục 7 (mã giảm giá; memo đó còn ghi "chưa xác minh bản gốc NĐ 239" — nay VBHN 55 xác nhận Đ.7 bị bãi bỏ).
