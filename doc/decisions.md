# Nhật ký quyết định kiến trúc — Cảng cá Lộc

Format: bối cảnh – lựa chọn – lý do – hệ quả (5 dòng/quyết định).

**Lưu ý xuyên suốt**: Dự án này là dự án tương lai — Lộc chưa vận hành thực tế. Những gì không phải Lộc phát biểu trực tiếp về mô hình kinh doanh (B2C, đông lạnh, giao hàng...) mà liên quan đến **hành vi vận hành cụ thể** (thao tác cân hàng, sai số, quy trình chi tiết) đều là **giả định thiết kế**, cần đánh dấu rõ và kiểm chứng lại khi Lộc bắt đầu vận hành thật — không hỏi Lộc như hỏi về "hiện tại đang làm sao" vì chưa có "hiện tại" nào cả.

## 2026-09-09 — Scope B2C thuần túy — [ĐÃ CHỐT: chỉ khách cá nhân]

- **Bối cảnh**: Dự án ban đầu kế thừa tinh thần "vựa thu mua – phân phối" (có thể phục vụ cả khách lẻ lẫn khách sỉ như quán ăn, nhà hàng).
- **Lựa chọn**: B2C thuần túy. **Đã chốt cuối**: Lộc là bên mua đi bán lại, chỉ bán cho khách cá nhân — KHÔNG có quán ăn/nhà hàng.
- **Lý do**: Lộc phát biểu trực tiếp bản chất mô hình kinh doanh (dự định).
- **Hệ quả**: Customer entity giữ đơn giản (cá nhân, có địa chỉ giao hàng) — không cần field phân loại khách hàng doanh nghiệp/mã số thuế/hạn mức tín dụng. Không có công nợ.

## 2026-09-09 — Hàng hoá là đông lạnh, quản lý theo lô (batch)

- **Bối cảnh**: Từ chat thực tế với Lộc — hàng "tươi nhưng cấp đông", không phải tươi sống bán trong ngày. Nguồn hàng theo mùa đánh bắt (thời vụ, không đều).
- **Lựa chọn**: Quản lý tồn kho theo lô nhập (batch/lot), mỗi lô đơn vị kg, hạn dùng gắn theo lô — hạn dùng nội bộ 3 tháng/lô (dù kỹ thuật cấp đông có thể để 6 tháng–1 năm).
- **Lý do**: Giá vốn và hạn dùng biến động theo từng lần nhập; 3 tháng là ngưỡng bảo thủ để đảm bảo chất lượng dù hạn kỹ thuật dài hơn.
- **Hệ quả**: Theo dõi theo ngày nhập lô là đủ. Quy trình: gom hàng theo lô → publish bán → hết lô đánh dấu hết hàng.
- **Gap đã giải quyết bằng doctype**: Stock Reconciliation (kiểm kê định kỳ) đo hao hụt.

## 2026-09-09 — Level 2: mapping doctype ERPNext, đơn giản hoá tối đa

- **Lựa chọn**: Giữ Item/Item Group/UOM/Batch/Warehouse/Price List/Item Price/Stock Entry/Stock Reconciliation (Kho); Supplier/Purchase Receipt/Purchase Invoice (Mua hàng, bỏ Purchase Order); Customer/Sales Order/Sales Invoice/Delivery Note (Bán hàng, bỏ Quotation).
- **Lý do**: ERPNext có sẵn toggle cho use case nhỏ gọn — `Supplier.allow_purchase_invoice_creation_without_purchase_order`, `Item.shelf_life_in_days/has_batch_no/has_expiry_date`.
- Sơ đồ chi tiết: `doctype-mapping.md` và artifact "Doctype Cảng Cá Lộc".
- **⚠ Cảnh báo tính nhất quán (phát hiện 2026-09-10)**: `doctype-mapping.md` được viết TRƯỚC quyết định "100% giao tận nhà" và "Sales Order booked TTL 30'", nên trong đó còn ghi "Delivery Note: Bỏ" và "Sales Order: Bỏ" — **đã lỗi thời, decisions.md và URD.md mới là bản đúng**. Cần viết lại `doctype-mapping.md` trước khi dịch sang Django models.

## 2026-09-09 — Sales Order booked (TTL 30'), Purchase Invoice tách riêng, Item Price lưu lịch sử

- **Purchase Invoice**: TÁCH riêng khỏi Purchase Receipt — hai việc khác nhau (kiểm đếm vật lý vs ghi chi phí).
- **Sales Order**: GIỮ, trạng thái "Đang giữ chỗ" (booked) — giữ Batch tạm, chưa trừ kho thật. **TTL 30 phút**, quá hạn tự huỷ nhả lô.
- **Item Price**: CÓ lưu lịch sử giá theo mùa (valid_from/valid_upto).

## 2026-09-09 — Mô hình vận hành: 100% giao hàng tận nhà — [ĐÃ CHỐT: nhân viên nội bộ giao]

- **Bối cảnh**: Quyết định đầu dự án "không làm giao hàng" bị hiểu nhầm — Lộc làm rõ: không hề có quầy, 100% đơn giao tận nhà. Ý gốc chỉ là không quản lý chi phí xe cộ/điều phối phức tạp (bài học từ vụ app shipper trước).
- **Lựa chọn**: Khôi phục Delivery Note dạng đơn giản (chờ lấy → đang giao → hoàn tất). **Đã chốt cuối**: người giao hàng là **nhân viên nội bộ** (không thuê ngoài/Grab/Ahamove).
- **Hệ quả**: Field "người giao" trên Delivery Note tham chiếu thẳng Django User (staff account đã có sẵn cho đăng nhập nội bộ). ⚠ **Câu "không cần entity Driver/Employee riêng" đã bị lật một phần ngày 10/09** — vẫn giữ FK trỏ `User`, nhưng thêm `StaffProfile` mỏng vì `User` không có số điện thoại. Xem quyết định 10/09 về phân quyền.
- Luồng đầy đủ: Customer (địa chỉ giao hàng) → Sales Order (booked, TTL 30') → xác nhận qua webhook thanh toán → Sales Invoice (trừ kho + thu tiền) → Delivery Note (soạn hàng → chờ lấy → đang giao → hoàn tất, gán nhân viên nội bộ).

## 2026-09-09 — Phí giao hàng: OUTSCOPE hoàn toàn, Lộc tự quản lý (sửa lại so với quyết định gốc)

- **Bối cảnh**: Quyết định gốc đầu dự án: "phí ship nội tỉnh set sau — nhưng chừa sẵn dòng phí ship trong cấu trúc đơn." Lộc làm rõ lại: mức phí này **outscope hoàn toàn**, tự quản lý ngoài hệ thống.
- **Lựa chọn**: KHÔNG chừa field/dòng phí ship trong Sales Order/Sales Invoice cho giai đoạn này — khác với giả định ban đầu là "chừa chỗ sẵn".
- **Lý do**: Lộc tự thoả thuận phí giao với khách ngoài hệ thống.
- **Hệ quả**: Đơn giản hoá thêm Sales Order/Invoice — không cần trường phí vận chuyển. Nếu sau này Lộc muốn đưa phí ship vào hệ thống, đây là điểm cần quay lại sửa (thêm field + logic tính).

## 2026-09-09 — Thanh toán: VietQR qua SePay (chọn tạm làm đại diện)

- **Lựa chọn**: SePay — chọn tạm để đi tiếp, không chặn thiết kế. Có thể đổi sang PayOS sau vì không ảnh hưởng schema.
- **Lưu ý còn treo**: cần Duy tự xác nhận điều kiện/phí hiện tại trực tiếp với SePay trước khi ký.

## 2026-09-09 — Backend: Django làm 100% lõi; FastAPI CHỈ là adapter cho bên thứ 3 — ĐÃ CHỐT

- **Bối cảnh**: Sau khi thảo luận phương án "dùng chung ORM", Duy chốt rõ hơn: Django làm hết phần lõi, FastAPI chỉ dùng khi tích hợp bên thứ 3 (T3) gọi vào — không có bên nào khác nối thẳng vào Django.
- **Lựa chọn (kiến trúc cuối)**:
  - **Django**: 100% lõi — ORM, migration, Admin panel (back-office cho Lộc/nhân viên), API (DRF) phục vụ Next.js (Shop/Landing gọi thẳng Django).
  - **FastAPI**: lớp adapter MỎNG, chỉ nhận call từ bên thứ 3 (hiện tại: webhook SePay) → validate/transform payload → gọi vào API nội bộ của Django (KHÔNG đụng DB/ORM trực tiếp).
  - Không bên thứ 3 nào được nối thẳng vào Django — luôn phải qua FastAPI trước.
- **Lý do**: Mẫu kiến trúc "anti-corruption layer" — cô lập lõi (Django) khỏi format/quirk riêng của từng bên thứ 3 (SePay, và các bên khác nếu có sau này). Tránh hoàn toàn rủi ro lệch schema so với phương án "dùng chung ORM" đã bàn trước đó.
- **Hệ quả**: Thêm 1 lượt gọi mạng (bên thứ 3 → FastAPI → Django) so với để webhook nằm thẳng trong Django, nhưng đổi lại cô lập rủi ro dữ liệu từ bên ngoài khỏi lõi. Cần cơ chế xác thực nội bộ giữa FastAPI và Django (service token riêng, không dùng chung auth với Next.js) — chi tiết để lại lúc build, không chặn thiết kế data model.
- **Cái đắt nếu sửa sau**: nếu để bên thứ 3 nối thẳng Django ngay từ đầu (bỏ qua FastAPI), sau này khó tách ra an toàn. Giữ nguyên tắc "FastAPI luôn là cửa vào duy nhất cho bên ngoài" ngay từ đầu để không phải sửa lớn khi có thêm bên thứ 3 mới.

## 2026-09-10 — Build mới bằng Django, KHÔNG fork/clone Frappe-ERPNext — ĐÃ CHỐT

- **Bối cảnh**: Duy hỏi trực tiếp nên clone ERPNext về chỉnh hay build mới, sau khi đã tham khảo sâu doctype ERPNext ở Level 2.
- **Lựa chọn**: Build mới hoàn toàn bằng Django models, chỉ dùng ERPNext làm tài liệu tham chiếu shape dữ liệu (đã trích xuất trong `doctype-mapping.md`) — không cài/fork Frappe framework.
- **Lý do**: Frappe là framework đóng khung chặt (ORM riêng, frontend Desk/Vue riêng, job queue riêng qua Redis+RQ, hàng trăm doctype không dùng tới như Kế toán sổ cái kép/HR/Manufacturing/Assets/Projects/CRM) — muốn lấy vài doctype vẫn phải gánh cả hệ thống. Ngoài ra Frappe xung đột trực tiếp 2 quyết định đã chốt: frontend Desk (Vue) thay vì Next.js, và ưu tiên MariaDB thay vì Postgres.
- **Hệ quả**: Toàn quyền kiểm soát schema, không có module thừa cần dọn, khớp 100% với stack đã chốt (Django + Next.js + Postgres). Việc dịch từ doctype-mapping.md sang Django models cần làm thủ công (không có tool auto-convert), nhưng khối lượng nhỏ vì đã đơn giản hoá tối đa ở Level 2.
- **Cái đắt nếu sửa sau**: nếu lỡ fork Frappe rồi sau muốn thoát sang Django/Next.js riêng — gần như viết lại từ đầu vì schema/ORM/auth/admin đều khoá vào runtime Frappe, tốn hơn build mới ngay từ đầu. Ngược lại, build Django trước mà thiếu tính năng ERPNext có sẵn (kế toán sổ cái kép, đa tiền tệ...) thì bổ sung dần rẻ hơn nhiều vì không bị ràng buộc kiến trúc người khác.

## 2026-09-10 — Social: không tích hợp API, đăng tay + báo cáo số liệu qua UTM nếu cần — [ĐỀ XUẤT DUY, ĐÃ CHỐT]

- **Bối cảnh**: Yêu cầu gốc "Social chỉ đăng bài, dẫn link vào Shop, không bán trên social" chưa nói rõ đăng bằng cách nào — tự động qua API hay thủ công.
- **Lựa chọn**: Đăng bài thủ công trực tiếp trên từng nền tảng (Facebook/Zalo/TikTok...) bằng công cụ có sẵn của nền tảng đó — không tích hợp API đăng bài, không OAuth, không scheduler riêng. Social không phải là 1 app/module trong hệ thống.
- **Lý do**: Duy đề xuất — khối lượng đăng bài của 1 vựa cá không đủ lớn để cần tự động hoá; social API (Meta/TikTok/Zalo) đòi hỏi review app, OAuth, quota — chi phí kỹ thuật không tương xứng lợi ích ở quy mô này.
- **Hệ quả**: Loại hoàn toàn nhu cầu tích hợp social platform ra khỏi backend. Nếu cần đo hiệu quả sau này, dùng UTM param trên link Shop + analytics phía Shop *(đề xuất của Product Architect, chưa phải yêu cầu)* thay vì kéo số liệu từ social API — rẻ và không đụng core.
- **Cái đắt nếu sửa sau**: Không có — Social là leaf node, không module lõi nào phụ thuộc vào nó. Tự động hoá đăng bài/kéo báo cáo sau này là việc thêm thuần tuý.

## 2026-09-10 — Soạn hàng: thêm bước trong Delivery Note; số kg đặt = số kg tính tiền = số kg trừ kho — [GIẢ ĐỊNH THIẾT KẾ, dự án chưa vận hành thực tế]

- **Bối cảnh**: Duy đặt câu hỏi hàng đông lạnh cần bước soạn hàng (cân/đóng gói) trước khi giao. Khi đào sâu, phát sinh câu hỏi số kg cân thực tế lúc soạn có luôn khớp số khách đặt online không. Duy làm rõ: **Lộc chưa vận hành thực tế, đây là dự án tương lai** — nên câu hỏi này không thể hỏi "hiện Lộc làm sao", mà là một quyết định thiết kế cần đặt ra trước.
- **Lựa chọn**:
  1. Thêm trạng thái "Soạn hàng" vào Delivery Note: **Soạn hàng → Chờ lấy → Đang giao → Hoàn tất** (trước đây chỉ có 3 trạng thái, thiếu bước chuẩn bị vật lý).
  2. V1: KHÔNG tách riêng "số kg thực cân" — số kg khách đặt trên Shop là số duy nhất dùng để tính tiền (VietQR) và trừ kho. Cân đúng số đặt là ràng buộc thao tác (vận hành), không phải thứ hệ thống theo dõi/đối soát.
- **Lý do**: (1) là bổ sung rẻ, không tranh cãi. (2) là **đề xuất của Product Architect**, chọn vì: thanh toán VietQR bắt buộc chốt số tiền *trước* khi soạn hàng (không thể đợi cân xong mới thu tiền); và chưa có dữ liệu vận hành thật nào để biện minh cho việc xây cơ chế đối soát chênh lệch cân nặng ngay từ V1.
- **Hệ quả**: Sales Invoice/kho đơn giản, không có logic điều chỉnh sau cân. Rủi ro: nếu thực tế sai số cân đáng kể và không được xử lý vận hành tốt, sổ cái giá vốn theo lô sẽ trôi dần theo thời gian — cần theo dõi qua Stock Reconciliation định kỳ như một tín hiệu cảnh báo sớm.
- **Cái đắt nếu sửa sau**: Thấp — nếu vận hành thật cho thấy cần tách bạch, chỉ cần thêm field "số kg thực xuất" ở Delivery Note/Sales Invoice line, không phải đổi kiến trúc. **Cần kiểm chứng lại giả định này ngay khi Lộc bắt đầu vận hành thật** (không phải trước đó, vì chưa có cách nào biết được).

## 2026-09-10 — Combo: 3 dạng, cấu hình trong Admin — KHÔNG xây rule engine tổng quát — [DUY CHỌN "FLEX", PA GIỚI HẠN PHẠM VI]

- **Bối cảnh**: "Trả thẳng có combo" nằm trong brief gốc của Lộc từ đầu nhưng **vắng mặt hoàn toàn** ở cả 4 tài liệu (URD, doctype-mapping, ecosystem-l1, decisions) cho tới 10/09. Duy chốt hướng: "làm flex có thể setup được thay vì fix cứng scheme".
- **Lựa chọn**: Hỗ trợ 3 dạng combo bằng **2 cơ chế**, cả hai cấu hình được trong Django Admin, không cần sửa code khi thêm combo mới:
  1. **Combo dạng gói (BUNDLE)** — `Item.item_type = BUNDLE` + bảng `BundleLine` (mặt hàng thành phần, định mức kg). Bán như 1 SKU với giá niêm yết riêng; khi chốt đơn thì nổ ra thành phần và trừ kho theo FIFO từng thành phần *(đã thay FIFO bằng FEFO — xem mục 2026-09-26)*. Giá vốn combo = tổng giá vốn thành phần thực xuất.
  2. **Combo đóng gói sẵn** — không cần cơ chế mới: đó chỉ là `Item` thường (`item_type = SIMPLE`) có lô riêng, cân đóng sẵn lúc nhập.
  3. **Combo dạng ưu đãi (`PricingRule`)** — điều kiện 1 tầng (mua ≥ N kg mặt hàng X, hoặc đơn ≥ M đồng) → giảm số tiền hoặc %. Kho vẫn trừ từng mặt hàng riêng.
- **Lý do**: "Flex" được diễn giải là *cấu hình được trong Admin*, KHÔNG phải *rule engine tổng quát*. Ranh giới cố ý: PricingRule chỉ 1 tầng điều kiện, **không lồng nhau, không cộng dồn nhiều ưu đãi** (chọn rule có lợi nhất cho khách), không ngân sách khuyến mãi, không mã giảm giá *(đã lật phần mã giảm giá: xem mục 2026-10-10 (tối) "Mã giảm giá: CÓ")*. Rule engine tổng quát (DSL điều kiện, thứ tự ưu tiên, stacking) là thứ giết dự án do 1 người maintain — chi phí test tổ hợp tăng theo cấp số nhân.
- **Hệ quả**: Tồn khả dụng của BUNDLE là giá trị **tính ra**, không lưu: `min(floor(tồn khả dụng thành phần i / định mức i))`. Giữ chỗ 1 combo = giữ chỗ đồng thời tất cả thành phần; thiếu 1 thành phần thì không bán được combo. Báo cáo lãi lỗ theo lô vẫn đúng vì trừ kho ở mức thành phần.
- **Cái đắt nếu sửa sau**: Thấp nếu cần luật phức tạp hơn — thêm field vào PricingRule, hoặc thay riêng module ưu đãi (leaf node, không ai phụ thuộc). CAO nếu bây giờ xây DSL rồi bỏ. Cũng cao nếu chọn "combo = SKU độc lập" duy nhất rồi sau muốn tách thành phần — mất toàn bộ lịch sử giá vốn thành phần, không dựng lại được.

## 2026-09-10 — Huỷ đơn & hoàn tiền: có trong hệ thống, thực thi hoàn tiền là thủ công — [DUY CHỌN "1+3", PA SỬA LẠI VÌ RÀNG BUỘC NHÀ CUNG CẤP]

- **Bối cảnh**: Luồng bán hàng cho tới 10/09 chỉ có happy path — không có nhánh nào cho huỷ sau khi đã thu tiền, giao thất bại, khách từ chối nhận, hay soạn hàng phát hiện hàng hỏng. Duy chọn "1+3": vừa huỷ/hoàn kho trong hệ thống, vừa refund tự động qua cổng.
- **Lựa chọn**: Lấy (1), **loại (3) khỏi V1 vì không khả thi với nhà cung cấp đã chọn**. Thay vào đó dựng entity `Refund` (Phiếu hoàn tiền) là công dân hạng nhất, có field `method` = `MANUAL_TRANSFER` (V1) | `GATEWAY` (chỗ chừa sẵn, chưa hiện thực). Trạng thái: Chờ hoàn → Đã hoàn / Thất bại. Hỗ trợ hoàn **một phần**.
- **Lý do**: Kiểm chứng trực tiếp trang SePay và tài liệu developer — mô hình VietQR của SePay là *tiền vào thẳng tài khoản ngân hàng của người bán, không qua ví trung gian*, và SePay tự mô tả là nền tảng **giám sát/thông báo biến động số dư**. Tài liệu API của họ chỉ có webhook, tra cứu giao dịch, virtual account, IPN — **không có API hoàn tiền hay chuyển tiền đi**. Không giữ tiền thì không hoàn hộ được: hoàn tiền là một lệnh chuyển khoản từ chính tài khoản của Lộc.
- **Hệ quả**: Hệ thống chịu trách nhiệm *sổ sách* của việc hoàn (trạng thái đơn, hoàn kho, ghi nhận số tiền + mã giao dịch chuyển khoản nhập tay), còn *thao tác chuyển tiền* Lộc làm trên app ngân hàng. Sổ kho và sổ lãi lỗ vẫn đúng và truy được nguyên nhân. **Bổ sung 10/09**: quyền tách đôi — `create_refund` mở cho Quản lý, `confirm_refund` chỉ Chủ.
- **Cái đắt nếu sửa sau**: Thấp — vì `Refund` đã là entity riêng có `method`, sau này đổi sang cổng có API hoàn tiền chỉ là thêm một cách thực thi, không đụng schema đơn hàng/kho. Sẽ RẤT đắt nếu V1 không có `Refund` mà sửa kho bằng kiểm kê tay: mất dấu vết nguyên nhân, giá vốn theo lô trôi không giải thích được.

## 2026-09-10 — Chi phí phụ mua hàng gom vào giá vốn lô (landed cost) — [DUY CHỐT: CÓ]

- **Bối cảnh**: Trọng tâm dự án là "chi phí hàng hoá — giá vốn/lãi lỗ", nhưng cho tới 10/09 giá vốn chỉ gồm giá mua thuần; đá, xe từ cảng về, bốc vác không được tính vào đâu cả.
- **Lựa chọn**: Thêm chứng từ `PurchaseCost` (Chi phí mua hàng) gắn với một hoặc nhiều Purchase Receipt, có loại chi phí (đá / vận chuyển / bốc vác / khác) và phương pháp phân bổ (**theo kg** hoặc **theo giá trị**). Khi ghi nhận → cập nhật `Batch.landed_unit_cost`.
- **Lý do**: Duy chốt trực tiếp. Không gom thì lãi gộp theo lô luôn cao hơn thực tế và **không biết lệch bao nhiêu** — làm hỏng đúng thứ dự án sinh ra để đo.
- **Hệ quả**: Chi phí thường về SAU khi lô đã bán được vài kg → chấp nhận **giá vốn hồi tố**: giá vốn ghi trên đơn là ảnh chụp tại thời điểm bán, còn **báo cáo lãi lỗ theo LÔ tính lại từ `Batch.landed_unit_cost` hiện hành và là nguồn sự thật**; báo cáo theo đơn chỉ là chỉ báo. Kèm thao tác **chốt lô**. Quyền `add_purchasecost` và `close_batch` chỉ Chủ.
- **Cái đắt nếu sửa sau**: Trung bình-cao nếu bỏ qua bây giờ — thêm sau phải dựng chứng từ phân bổ *và* tính lại toàn bộ lô lịch sử (mà chứng từ chi phí cũ có thể không còn). Ngược lại nếu sau này thấy chi phí phụ không đáng kể, chỉ cần ngừng nhập `PurchaseCost`.

## 2026-09-10 — Phân quyền 3 tầng, thêm vai trò Quản lý, thêm StaffProfile — [DUY YÊU CẦU "CRUD + PROFILE + LEADER", PA NHẬN CẢ BA VỚI ĐIỀU KIỆN]

- **Bối cảnh**: Bản Level 3 v1 mô tả quyền bằng **động từ nghiệp vụ** ("được soạn hàng", "được duyệt kiểm kê") với 3 vai trò, và quyết định 09/09 đã chốt "không cần entity Driver/Employee riêng". Duy chất vấn: phải là CRUD, phải có profile, phải có leader.
- **Lựa chọn**:
  1. **Ba tầng quyền**, không phải một: (T1) CRUD theo model qua `auth.Permission` + `Group`; (T2) custom permission trong `Meta.permissions` cho các chuyển trạng thái (duyệt/chốt/huỷ/xác nhận); (T3) phạm vi dòng (`get_queryset`) và phạm vi cột (serializer/Admin tách theo Group).
  2. **Bốn Group cộng dồn** (`owner`, `manager`, `warehouse_staff`, `delivery_staff`) — không xếp bậc thang; người kiêm nhiệm gán nhiều Group. (mã đổi sang tiếng Anh ngày 2026-10-01, P8b; nội dung quyết định giữ nguyên)
  3. **`StaffProfile`** OneToOne với `User`: SĐT (bắt buộc), ngày vào làm, trạng thái, ghi chú. **Lật một phần quyết định 09/09.**
  4. **`AuditLog`** riêng cho mọi hành động T2.
- **Lý do**: CRUD là xương sống và Django cho sẵn — nhưng CRUD **không diễn đạt được** ba thứ: chuyển trạng thái ("nhập số kiểm kê nhưng chỉ Chủ duyệt"), phạm vi dòng ("chỉ đơn được gán cho mình"), phạm vi cột ("không thấy giá vốn"). Profile cần vì `User` **không có số điện thoại**, mà khách và Lộc phải gọi được người đang cầm hàng đi giao. Leader cần **không phải vì sơ đồ tổ chức mà vì Lộc đi cảng lúc rạng sáng** — bản v1 bắt "chỉ Chủ duyệt" cho kiểm kê/hàng hoàn/huỷ đơn, tức là hàng nằm chờ tới khi Lộc rảnh. Đó là nút cổ chai thật.
- **Hệ quả**: Đường ranh Chủ ↔ Quản lý: Quản lý được uỷ **mọi thứ làm khách phải chờ** (duyệt kiểm kê, duyệt hàng hoàn, huỷ đơn, tạo phiếu hoàn); Chủ giữ **mọi thứ làm tiền rời túi hoặc đổi con số lời lỗ** (`close_batch`, `add_purchasecost`, `confirm_refund`, `confirm_payment_manual`, `view_costprice`, `view_profitreport`, `manage_staff`). `confirm_payment_manual` không uỷ được vì phải đối chiếu sao kê — chỉ Lộc truy cập được. Cột `delete` gần như trống toàn bộ: chứng từ không xoá, chỉ huỷ bằng trạng thái. SalesOrder/SalesInvoice **không ai có quyền tạo tay** — chỉ Hệ thống tạo, chống ghi doanh thu khống. Mặc định Quản lý **không** xem giá vốn/lãi lỗ *(PA — rẻ để lật, chỉ là gán thêm permission vào Group)*.
- **Cái đắt nếu sửa sau**: Chỉ có **một** điểm thật sự đắt trong cả mục này — **chiều của FK**. Mọi FK nghiệp vụ (người giao, người nhập lô, người duyệt) phải trỏ `User`, `StaffProfile` chỉ là OneToOne mở rộng. Nếu trỏ FK vào `StaffProfile` thì ai chưa có hồ sơ là không làm được việc và migrate về sau rất phiền. Mọi thứ còn lại (thêm Group, đổi permission, thêm field profile) đều rẻ. Rủi ro triển khai lớn nhất không nằm ở thiết kế mà ở **field-level leak**: Django Admin ẩn cột thì dễ, nhưng DRF dùng chung serializer `fields='__all__'` sẽ trả đủ giá vốn cho bất kỳ ai gọi được endpoint — phải tách serializer theo Group và test bằng token nhân viên thật.

## 2026-09-10 — Các mặc định do PA chốt để không treo tiếp (Duy có quyền lật)

Những điểm dưới đây chưa từng được Lộc hoặc Duy phát biểu; PA chốt một mặc định để tài liệu đóng kín, chi tiết đầy đủ ở `business-process-spec.md`:

- **Danh tính khách**: guest checkout, `Customer` gộp theo số điện thoại (khoá tự nhiên). Khách **không phải `User`**, không nằm trong ma trận Group. Thêm đăng nhập OTP sau không đổi schema.
- **1 dòng đơn ăn nhiều lô**: BẮT BUỘC có bảng phân bổ lô con trên dòng hoá đơn (dòng ↔ lô ↔ số kg ↔ đơn giá vốn). Không có nó thì không tồn tại báo cáo giá vốn theo lô.
- **Tồn hiển thị trên Shop**: tồn khả dụng = tồn sổ − đang giữ chỗ. Không cho bán vượt.
- **Mua tại cảng**: trả tiền ngay, không gối đầu, không công nợ nhà cung cấp. *Câu hỏi mở #2 của `doctype-mapping.md` treo từ 09/09; nếu Lộc thực tế gối đầu thì phải mở lại.*
- **Ghi nhận doanh thu**: tại thời điểm xác nhận thanh toán, không phải lúc giao xong.
- **Hàng giao thất bại quay về**: nhập lại đúng lô gốc nhưng gắn cờ hàng hoàn, phải qua `approve_returntostock`; quá ngưỡng thời gian ngoài chuỗi lạnh thì mặc định huỷ bỏ và hạch toán lỗ vào lô.
- **Kiểm kê**: người nhập số và người duyệt phải là hai người khác nhau.

## Bối cảnh dự án (tham chiếu nhanh)

- Hệ thống mua hàng – bán hàng – quản lý kho cho vựa cảng cá của Lộc (bạn của Duy). **Đây là dự án tương lai — Lộc chưa vận hành thực tế**, nên mọi chi tiết hành vi vận hành cụ thể đều là giả định thiết kế, cần kiểm chứng khi vận hành thật. Timeline tự đặt 6 tháng, Duy làm gần một mình + AI hỗ trợ.
- Trọng tâm: mua hàng, bán hàng, chi phí hàng hoá (giá vốn/lãi lỗ). Bán theo kg, niêm yết giá, trả thẳng có combo.
- Hàng hoá: đông lạnh, nguồn theo mùa, hạn dùng nội bộ 3 tháng/lô, quản lý kho theo lô. *(đã thay: hạn mặc định 365 ngày, xuất FEFO — xem mục 2026-09-26 "Hạn dùng mặc định hàng đông lạnh 12 tháng" và "Xuất kho FEFO")*
- **Combo: 3 dạng (gói có công thức / đóng gói sẵn / ưu đãi 1 tầng), cấu hình trong Admin, không có rule engine tổng quát.**
- **Giá vốn lô = giá mua + chi phí phụ phân bổ (landed cost). Báo cáo lãi lỗ theo lô là nguồn sự thật.**
- **Phân quyền: 3 tầng (CRUD model / custom action perm / phạm vi dòng-cột), 4 Group cộng dồn (`owner`, `manager`, `warehouse_staff`, `delivery_staff`) *(đã thay: nay 5 nhóm, thêm `customer_service` = "Nhân viên gọi xác nhận" — xem mục 2026-10-08)*, `StaffProfile` OneToOne với `User`, `AuditLog` cho mọi hành động duyệt-chốt-huỷ-xác nhận.** (mã đổi sang tiếng Anh ngày 2026-10-01, P8b; nội dung quyết định giữ nguyên)
- Landing (SEO) và Shop (giỏ hàng + thanh toán) tách nhau. *(đã thay: `/` là trang chủ Shop, landing ở `/about/` — xem mục 2026-10-10 (tối) và 2026-10-11 "Đổi URL Shop sang tiếng Anh")* **Social chỉ đăng tay, không tích hợp API** — chỉ dẫn link vào Shop.
- **Khách hàng: chỉ cá nhân, B2C thuần** (đã chốt cuối). Guest checkout, gộp theo SĐT, không có tài khoản hệ thống.
- **100% đơn giao tận nhà, nhân viên nội bộ giao** (đã chốt cuối). *(đã thay một phần: khu vực Phan Thiết, hướng Ahamove hoặc GHN, chưa chốt hãng — xem mục 2026-10-11 S-08)* Không quản lý chi phí xe cộ/điều phối phức tạp.
- **Phí giao hàng: outscope hoàn toàn**, Lộc tự quản lý ngoài hệ thống. *(bổ sung: khách trả một lần qua QR, hiện chưa có phí ship — xem mục 2026-10-10 (tối) "Phí giao")*
- Thanh toán: VietQR qua SePay (chọn tạm) *(đã chốt: Cổng thanh toán SePay — xem mục 2026-09-26)*, webhook tự xác nhận qua FastAPI adapter, khớp TTL giữ chỗ 30 phút. **Hoàn tiền: SePay không có API hoàn tiền — hệ thống ghi sổ, Lộc chuyển khoản tay.**
- Luồng bán hàng: Customer (địa chỉ giao hàng) → Sales Order (booked, TTL 30') → xác nhận qua webhook (SePay → FastAPI → Django) → Sales Invoice (trừ kho thật + thu tiền) → Delivery Note (soạn hàng → chờ lấy → đang giao → hoàn tất). Nhánh ngoại lệ: huỷ / hoàn tiền / hàng hoàn về kho — xem `business-process-spec.md`.
- Luồng mua hàng: Supplier → Purchase Receipt (trực tiếp tại cảng, không qua PO, sinh Batch) → Purchase Invoice (tách riêng) → Purchase Cost (chi phí phụ, phân bổ vào giá vốn lô) → Chốt lô.
- **Hướng kiến trúc (đã chốt)**: học mô hình doctype ERPNext làm tài liệu tham chiếu, build mới hoàn toàn bằng Django. Quy mô 1 điểm bán duy nhất.
- **Backend stack (ĐÃ CHỐT)**: Django 100% lõi; FastAPI CHỈ adapter mỏng cho bên thứ 3. Frontend Next.js. DB PostgreSQL.
- Nguyên tắc thiết kế xuyên suốt: hạn chế tối đa nhập liệu thủ công; ưu tiên đơn giản/dễ 1 mình maintain; ưu tiên công cụ có sẵn (Django Admin/auth) hơn tự build; bên thứ 3 luôn qua adapter; **chưa có dữ liệu vận hành thật → ưu tiên giả định đơn giản nhất, dễ mở rộng sau**.
- **Level 2 (doctype)**: `doctype-mapping.md` — ⚠ ĐÃ LỖI THỜI, cần viết lại. *(đã lưu trữ: `doc/archive/doctype-mapping.md`)* **URD v4**: `URD.md`. **Level 3 (nghiệp vụ chi tiết) v2: `business-process-spec.md`.**
- **Câu hỏi mở còn lại**: (1) mục tiêu nghiệp vụ suy luận ở URD 2.2, (2) service token FastAPI ↔ Django, (3) điều kiện/phí SePay, (4) giả định "số kg đặt = số kg thực giao", (5) combo thực tế bán dạng nào, (6) mua tại cảng có gối đầu không, (7) ngưỡng thời gian ngoài chuỗi lạnh, (8) **vựa có bao nhiêu người và có ai để Lộc uỷ quyền duyệt khi vắng mặt không**.

## 2026-09-26 — Xuất kho FEFO (hết hạn trước xuất trước) thay FIFO — [DUY CHỐT]
Hàng đông lạnh phải xuất lô **hạn dùng sớm nhất** trước. Chọn lô như sau:
- Chỉ xét các lô còn bán được (BR-LO-02 lọc trước).
- Sắp theo `expiry_date` tăng dần. Cùng hạn thì lô nhập sớm hơn ra trước, còn trùng nữa thì lô tạo trước.
- Áp dụng cho **toàn bộ mặt hàng**, gồm cả từng thành phần của combo.
- Lô được chốt **một lần lúc tạo đơn**, khi thanh toán không chọn lại (BR-BH-11).
- Hàng hoàn và huỷ đơn trả về lô gốc.
- V1 không cho chọn tay lô.

Quyết định này **thay thế** hai ghi chú trước:
- "theo dõi theo ngày nhập lô là đủ" (2026-09-09);
- "FIFO từng thành phần" (combo, 2026-09-10).

Hồ sơ: `doc/features/2026-09-26-fefo/`.

## 2026-09-26 — Hạn dùng mặc định hàng đông lạnh 12 tháng; giữ FEFO — [DUY CHỐT]
Hàng đông lạnh có hạn theo niên hạn, nên hạn dùng mặc định là **365 ngày** kể từ ngày nhập (trước đây là 90 ngày). Mức này áp cho tham số `BATCH_DEFAULT_SHELF_LIFE_DAYS` và cho giá trị mặc định `Item.shelf_life_in_days` của mặt hàng **tạo mới**. Mặt hàng và lô đã có thì giữ nguyên hạn.

**Giữ FEFO.** Khi mọi lô tính hạn theo cùng một công thức thì FEFO chọn lô giống hệt FIFO. FEFO chỉ khác khi có lô bị sửa hạn cho ngắn hơn; lúc đó FEFO giúp tránh phải huỷ hàng.

## 2026-09-26 — Thanh toán qua Cổng thanh toán SePay, chỉ VietQR — [DUY CHỐT]
- Cổng thanh toán SePay thay mã VietQR giả. **V1 chỉ có VietQR**: không thẻ, không NAPAS khác, không cọc, thanh toán 100%.
- Chỉ IPN `ORDER_PAID` gửi về adapter `/ipn/sepay` mới xác nhận được thanh toán. Khách quay lại `success_url` không có nghĩa là đã trả tiền.
- **Webhook ngân hàng SePay (`/webhook/sepay`) tắt ở V1.** Code vẫn giữ. Nếu bật lại thì phải chống ghi trùng với IPN.
- Giai đoạn sandbox dùng luôn production, dữ liệu hiện có coi là dữ liệu thử. **Shop chưa mở công khai** cho tới khi có khoá production. Trước khi mở phải dọn DB.
- Tổng đơn làm tròn về nguyên đồng.

Hồ sơ: `doc/features/2026-09-26-sepay-cong-thanh-toan/`.

## 2026-10-06 — Chốt các điểm treo đợt ERP theo design — [DUY CHỐT]
- **Phạm vi dữ liệu (D-1):** NV kho giữ quyền xem tên, SĐT và địa chỉ khách (V2) theo mặc định. Chủ tự tắt ở màn Phân quyền khi muốn. V2 áp cho đơn, hoá đơn và phiếu hoàn tiền.
- **Superuser ngoài nhóm Chủ** được ghi phân quyền. BE giữ nguyên, FE mở cho superuser.
- **#14 Huỷ chi phí phụ:** để sau production.
- **CSKH lô 5** (CS-16 phiếu soạn, CS-17 quét tem, CS-18 kịch bản gọi): làm trong đợt này.

## 2026-10-06 (chiều) — Nhật ký thao tác và hàng hoàn — [DUY CHỐT]
- **Lý do bắt buộc** (bỏ qua gọi xác nhận, gia hạn, huỷ xác nhận, ghi chú huỷ đơn lý do "Khác") lưu **trên chứng từ** (ô ghi chú ngắn, chặn SĐT), không lưu chữ tự do trong AuditLog. AuditLog chỉ ghi "Có ghi chú".
- **AuditLog cũ** có chữ tự do: **ẩn lúc hiển thị** (Nhật ký chỉ trả ghi chú khớp mẫu cố định, còn lại "Có ghi chú"). Không sửa dữ liệu gốc.
- **Tắt AI thì Nhật ký ẩn các dòng do AI làm** (lọc ở BE theo cờ AI).
- **Huỷ phiếu hàng hoàn đã duyệt:** để sau production. Phiếu đã duyệt không xoá được; duyệt nhầm thì sửa bằng phiếu kiểm kê.

## 2026-10-06 (tối) — Dọn chữ AI, đơn hoàn tất, đặt tên chứng từ — [DUY CHỐT]
- **Dọn chữ AI + nhãn lệch khách thấy:** làm ngay một lô (luồng NHANH, có QA): gom về một cờ AI (BE báo FE), ẩn quyền/nhãn/cột AI theo cờ, sửa Shop hiện mã thô `PREPARING` và "Tự huỷ (quá TTL)", gom nhãn trạng thái về một nguồn. Nguồn: `doc/thuat-ngu-va-trang-thai.md` mục 2.10 và 3.
- **W37 (đơn giao xong vẫn "Đang xử lý"):** chạy luồng ĐẦY ĐỦ (BA → PO → Tech Lead) trước khi code.
- **Một tên cho mỗi chứng từ:** PO đề xuất bảng tên trong `doc/thuat-ngu-va-trang-thai.md`, Duy duyệt một lần rồi áp dụng.
- **Shop:** mặt hàng hết hàng hiện nút "Liên hệ" thay "Hết hàng" (luồng NHANH).

## 2026-10-07 — W37 đơn hoàn tất, tên chuẩn — [DUY CHỐT]
- **W37:** NV giao bấm giao xong phiếu cuối thì đơn tự "Hoàn tất" (không nút tay). Bỏ dùng `PAID`. Chuyển bù đơn cũ một lần (staging trước, production khi Duy duyệt). Dòng thời gian gộp "Đã giao" + "Đơn hoàn tất". Chi tiết đơn có "Đã hoàn x đ · Chờ hoàn y đ". BA được ghi BR-BH-18..21, BR-BC-06 và sơ đồ §7.2 mới vào spec. Story: `doc/features/2026-10-06-don-hoan-tat/02-stories.md`.
- **Tên chuẩn:** duyệt toàn bộ mục 4 `doc/thuat-ngu-va-trang-thai.md`: "Phiếu trừ doanh thu", chip riêng "Hết giờ giữ chỗ", menu "Hàng hoàn", phiếu giao xong "Đã giao", trang `terms` = "Điều kiện giao dịch chung".

## 2026-10-08 — Trả lời 13 câu chờ Duy (06-cho-duy-08-10.md) — [DUY CHỐT]
- **Superuser không thuộc nhóm** vào được ERP với quyền cao nhất như Chủ (lật S6-AC4, S47-AC5).
- **Tắt AI thì ẩn hết dòng AI** trong Nhật ký, gồm cả dòng Chủ đổi cài đặt/chính sách AI (`ai_config_*`, `ai_policy_*`).
- **Không** chặn SĐT trong lý do/ghi chú phiếu hoàn tiền (câu 3). **Không** che tên/SĐT nhân viên ở nhật ký `staff_create` (câu 4).
- **Chống race condition Huỷ ∥ Giao xong (W37 T1):** làm, chạy test đua trên PostgreSQL thật.
- **D-3: người không thuộc nhóm nào** (kể cả có quyền gán trực tiếp) **không được vào ERP**, báo lỗi không có quyền. Trừ superuser (ý trên). Phạm vi Lô 4–7 và F1 FE được làm tiếp.
- **Phiếu giao luôn có đủ tên, SĐT, địa chỉ người nhận** cho người xem được phiếu đó (NV giao cần để giao), bản in cũng đầy đủ. V2 "xem thông tin khách" **không** áp cho phiếu giao, chỉ áp cho đơn, hoá đơn, phiếu hoàn tiền.
- **Người kiêm NV kho + CSKH** ở Gọi xác nhận: theo đề xuất của điều phối viên (Duy giao đề xuất): áp phạm vi như nhóm, thấy việc đang chờ gọi và việc mình đã gọi trong N ngày; Chủ muốn họ thấy hết thì nới phạm vi Gọi xác nhận của nhóm ở màn Phân quyền.
- **BR-TT-18** (#15 ghi tiền về muộn) ghi vào spec gốc §P-05. **NEW-1** (tìm đơn bằng POST) giữ như đã làm.
- **Đợt 2 rà soát giao diện (17c):** chưa làm, ưu tiên staging chạy ổn trước.
- **Nhãn vai "CSKH"** đổi thành tên dễ hiểu ("Nhân viên gọi xác nhận"); mã nhóm `customer_service` giữ nguyên.

## 2026-10-10 — Nhắc lại câu chờ Duy, chốt chỗ chạy test PostgreSQL — [DUY CHỐT]
- Giữ quyết định 08/10: câu 3 không chặn, câu 4 không che, BR-TT-18 ghi vào spec gốc, đổi nhãn vai "CSKH".
- **Test PostgreSQL (câu 5):** không chạy trên PostgreSQL cài ở máy. Chạy trên cloud, với DB test riêng, không trỏ vào staging hay production.
- **Production chưa lên.** Còn nhiều việc. Xong đợt này thì tách nhánh để làm Shop.

## 2026-10-10 (chiều) — Tem in và việc còn lại — [DUY CHỐT]
- **Tem in phiếu giao** chỉ hiện **4 số cuối** SĐT người nhận (`xxxxxx4567`). Các chỗ che SĐT khác giữ nguyên. Trả lời Q1 trong `02c-quyet-dinh-08-10.md`.
- Duy đồng ý các việc còn lại: sửa nợ L2 (bảng Thành viên ở 360), dọn worktree đã gộp.

## 2026-10-10 (tối) — Shop làm lại từ đầu theo thiết kế 06/10 — [DUY CHỐT]
Nguồn: `doc/design/shop/README.md` (chốt 06–07/10) và trả lời của Duy ngày 10/10. Hồ sơ: `doc/features/2026-10-06-shop-giao-dien-moi/`.
- **Shop làm lại từ đầu** theo `doc/design/shop/` (86 màn, `COMPONENTS.md`, `UI-RULES.md`). Component viết mới, code Shop cũ bỏ dần theo lô, không vá. Production chưa chạy Shop nên API Shop được đổi contract, không giữ đường cũ.
- **Bố cục bán lẻ kiểu Long Châu**, token giữ `DESIGN.md` (một màu nhấn `#1F66D1`, thêm `brand-deep`). Reviewer UI không chấm lệch so với hướng Linear/Notion của `caveve-ui` ở Shop.
- **`/` là trang chủ Shop; landing thương hiệu chuyển sang `/gioi-thieu/`** (dựng mới theo thiết kế). Thay ý "Landing (SEO) và Shop tách nhau" ở mục Bối cảnh.
- **Giá theo kg, tối thiểu 1 kg.** Combo tính theo combo, số nguyên (sửa BR-DM-01).
- **Tồn kho trên Shop chỉ ba mức** Còn hàng / Sắp hết / Hết, không hiện số kg (sửa câu chữ BR-BH-01). Hết hàng thì nút "Liên hệ chúng tôi". Không hiện ngày nhập lô, mã lô.
- **Shop không có ô hoá đơn điện tử** trên giao diện. Nghĩa vụ lập hoá đơn ở hậu trường (NĐ 254/2026 thay NĐ 123 từ 01/7/2026) chốt cùng kế toán; không được ghi "Cá Về không xuất hoá đơn" (xem `05-phap-ly.md` mục 6).
- **Shop không hiện luồng hoàn tiền.** Đơn huỷ sau khi đã trả tiền ghi "Cá Về sẽ gọi cho bạn". ERP giữ nguyên Refund (quyết định 2026-09-10 không đổi). Chữ "hoàn tiền" chỉ xuất hiện trong tên trang "Chính sách đổi trả và hoàn tiền".
- **Địa chỉ giao là một ô**, có nút mở Google Maps để tìm/ghim rồi tự điền. Duy đồng ý gửi địa chỉ cho Google; chính sách quyền riêng tư phải nêu. Không lưu toạ độ. Script Maps chỉ nạp khi khách bấm.
- **Thanh toán xong vào thẳng trang đơn hàng (cũng là trang tra cứu)**, không có màn "thành công" riêng. Giao diện khách không ghi tên nhà cung cấp cổng thanh toán, chỉ ghi "Chuyển khoản ngân hàng (quét mã QR)".
- **Trang đơn hàng công khai không hiện người nhận** (tên, SĐT, địa chỉ), theo bất biến 9. Mã đơn giữ dạng `SO…`.
- **Phí giao:** khách trả **một lần qua QR**, không thu tiền khi nhận. **Hiện chưa có phí ship**; BR-BH-10 giữ nguyên. Shop bỏ dòng "Phí giao: Báo khi xác nhận đơn" và không hứa "miễn phí giao". Khi có phí ship thì phí cộng vào tổng tiền QR, ghi quyết định riêng.
- **Mã giảm giá: CÓ** (Duy chốt 07/10, xác nhận 10/10). **Lật** ý "không mã giảm giá" ở quyết định 2026-09-10 (combo/PricingRule) và BR-DM-08 phần liên quan. Ô nhập mã ở giỏ, mỗi đơn tối đa 1 mã. **ERP có màn quản lý mã giảm giá** (tạo, tắt, xem lượt dùng). Quy tắc cộng dồn và loại mã: xem hồ sơ, chờ Duy duyệt ở điểm dừng BA.
- **Không có dải chip "Tìm nhiều"**; Shop chỉ có một ô tìm kiếm.
- Đuôi lô dưới 1 kg (Q4): Shop không bán phần lẻ; tổng bán được dưới 1 kg thì Shop hiện "Hết hàng"; Lộc bán ngoài hoặc điều chỉnh tồn ở ERP.
- Trang Liên hệ và Cách mua là trang CMS (`/trang/?slug=…`), Lộc sửa ở màn Nội dung ERP.
- **Nội dung chữ trong thiết kế nạp vào CMS** (Duy chốt 10/10): trang chính sách, liên hệ, cách mua, bài Góc bếp, nội dung giới thiệu/landing và các khối nội dung khác Lộc cần sửa → lưu ở CMS (`apps.content`), FE đọc qua API công khai, không hard-code. Chữ giao diện (nhãn nút, câu lỗi, tiêu đề màn) vẫn nằm trong code. `mkt-brand` học CMS để soạn và nạp nội dung; chỗ CMS chưa chứa được thì techlead thiết kế ở 02b.
- **Đội dev giữ 1 `be-dev` + 1 `fe-dev`** (Duy chốt 10/10).
- **`mkt-brand` là full stack** (Duy chốt 10/10): ngoài soạn nội dung, tự code phần nội dung/CMS (app `content`, lệnh nạp nội dung, trang nội dung Shop, màn Nội dung ERP khi mở rộng). Không đụng tiền, giá vốn, kho, đơn, thanh toán; code vẫn qua techlead review + QA. Đội dev chính vẫn 1 `be-dev` + 1 `fe-dev`.
- **Nạp nội dung CMS:** trên **staging** lệnh nạp **đăng luôn toàn bộ** (kể cả trang chính sách đang chờ legal-vn, bài Góc bếp dùng ảnh bìa tạm có nhãn "Ảnh minh hoạ"). Production: nạp ở trạng thái Nháp, Duy/Lộc duyệt rồi bấm Đăng ở ERP (mặc định, chờ Duy xác nhận khi lên production). (Duy chốt 10/10)
- **Không cấu trúc lại thư mục code** đợt này (Duy 10/10: "thôi khỏi cấu trúc đi, cho làm shop"). Đề xuất `doc/kien-truc/de-xuat-cau-truc-lai.md` giữ làm tham khảo, chưa làm.
- **Duyệt điểm dừng 1 Shop theo khuyến nghị** (`01-analysis.md` §11.1 nhóm A: S-01…S-07, S-09…S-11, S-13, S-15, S-17, S-20…S-22; mặc định V-01…V-12 §11.2):
  mã giảm giá không cộng dồn, lấy lợi hơn; chỉ mã công khai, giới hạn tổng lượt, 1 mã/đơn; quyền `manage_voucher` chỉ Chủ (uỷ được); bước 0,5 kg;
  bỏ nút "Huỷ đơn"; tra đơn mã + SĐT đầy đủ (POST) hoặc mã tra đơn tạm, gỡ GET 4 số cuối; bỏ nút "Vị trí của tôi"; đổi lô theo PM (xoá code cũ theo lô,
  gỡ `sellable_qty` lô 2, `phone_last4` lô 3, merge lô 3+4 cùng lần, BE-2 + ERP mặt hàng lên lô 2b, xoá lô 6); lượt mã giữ khi tạo đơn, nhả khi tự huỷ hết giờ;
  trần giảm 50% (tham số), mã % có trần tiền, tổng sau giảm > 0; production không chờ mã giảm giá; ghi tên SePay chỉ ở chính sách quyền riêng tư;
  V1 không tạo nhóm MKT; D7–D13; tên trang `terms` là "Điều kiện giao dịch chung".
  **Còn chờ** (nhóm B): S-08 khu vực giao, S-12 thời hạn gọi lại/trả tiền, S-14 chủ thể pháp lý + tên miền, S-16 thời hạn khiếu nại, S-18 sơ chế/đóng gói, S-19 giờ rã đông, S-23 cá nục.

## 2026-10-11 — Trả lời nhóm B điểm dừng 1 Shop — [DUY CHỐT]
- **S-08 Khu vực giao: Phan Thiết.** Đơn vị giao trước mắt là **Ahamove hoặc GHN, chưa chốt**. Lưu ý: khác quyết định cũ "100% đơn giao tận nhà, nhân viên nội bộ giao" — khi chốt hãng ngoài phải ghi quyết định riêng và cập nhật chính sách quyền riêng tư (gửi tên/SĐT/địa chỉ khách cho hãng, bất biến 9). Shop vẫn chưa có phí ship, câu "Đã gồm giao hàng…".
- **S-14 Chủ thể pháp lý: doanh nghiệp**, thông tin để sau. Làm **UAT trên staging** trước; khối pháp lý/logo thông báo ẩn tới khi có thông tin.
- **S-16 Thời hạn phản hồi khiếu nại: dưới 2 giờ.**
- **S-12, S-18, S-19, S-23:** Claude dùng câu tạm để làm UAT; danh sách câu hỏi để Duy hỏi Lộc ở `doc/ops/hoi-loc.md`.
- **Duyệt `02-stories.md` (41 story, điểm dừng 2)** theo khuyến nghị PO — Duy giao tự duyệt và chạy hết các lô đêm 10→11/10, không deploy: lệnh nạp nội dung CMS và `/gioi-thieu/` kéo lên lô 1; trang `/ui-preview/` chỉ bật bằng cờ build (production 404); giỏ có món vừa hết thì chặn "Đặt hàng" tới khi khách bỏ món (techlead được đổi ở 02b).
- **Deploy staging** các lô Shop đã QA APPROVED và merge `main` (Duy 11/10: "xong thì deploy staging các phần đã xong"). Production chưa.
- **Mọi tài liệu quy trình có sơ đồ Mermaid ngay dưới tiêu đề**, nhãn tiếng Việt dễ hiểu, để Duy đọc luồng (Duy 11/10). Luật ghi ở `CLAUDE.md`.
- **Đổi URL Shop sang tiếng Anh** (Duy chốt 11/10, chọn khuyến nghị): thư mục và URL `/gioi-thieu/` → `/about/`, `/trang/?slug=` → `/pages/?slug=`, `/bai-viet/` → `/blog/`. Production chưa chạy nên không giữ đường cũ. Slug nội dung CMS (vd `cach-mua-hang`) là dữ liệu, giữ tiếng Việt. Nhắc lại luật: tên file, thư mục, hàm, biến, route trong source là tiếng Anh; chỉ comment, chữ hiển thị và tài liệu là tiếng Việt.

## 2026-10-11 (chiều) — Test Postgres và lãi lỗ theo lô khi có mã giảm giá — [DUY CHỐT]
- **Test PostgreSQL chạy trên GitHub Actions** (thực hiện chốt 10/10 "chạy trên cloud, DB test riêng"): mỗi lần push, GitHub dựng Postgres tạm, chạy toàn bộ test backend, không cần bí mật, không đụng staging/production, không deploy.
- **Lãi lỗ theo lô trừ phần giảm giá mã đã phân bổ vào từng dòng đơn**, áp cho đơn từ nay; kỳ/lô đã chốt không đổi số (giữ luật "không sửa số kỳ cũ"). Làm thành lô nhỏ riêng sau lô 3b, có test.
- **Chọn phương thức thanh toán ngay ở form đặt hàng** (Duy 11/10): khối "Phương thức thanh toán" dưới ô địa chỉ; bấm "Đặt hàng" là vào thẳng cổng quét mã, bỏ bước bấm "Thanh toán" ở trang đơn (trang đơn giữ nút dự phòng khi mở cổng lỗi hoặc khách quay lại). Thay luồng C1 → D1 trong thiết kế 06/10.

## 2026-11-14 — Feedback Lộc trên sheet FIX WEB — [DUY CHỐT]
- **Mua tối thiểu 0,5 kg** cho món bán theo kg, bước vẫn 0,5 kg (Duy 14/11). Thay ý "tối thiểu 1 kg" ở mục 10/10 (dòng "Giá theo kg, tối thiểu 1 kg") và ngưỡng Q4 "đuôi lô dưới 1 kg" (nay là dưới 0,5 kg). Combo giữ nguyên tối thiểu 1, bước 1. Đơn cũ không đổi. Hồ sơ `doc/features/2026-11-14-hang-ban-excel-dong-lanh/`.
- **"Thêm đồ đông lạnh" là hiểu lầm**: hàng trên web đã là hải sản cấp đông, gốc vấn đề là Shop thiếu nhóm hàng (danh mục) nên khó phân biệt. Không thêm loại hàng hay đơn vị bán mới.
- **File Excel "hàng bán" là danh sách mặt hàng** (mã, tên, nhóm, giá bán, trạng thái, chữ mô tả), không bao giờ có giá vốn. Nhập file: mã có thì sửa, mã mới thì tạo, món không có trong file giữ nguyên; file có dòng lỗi thì không ghi dòng nào và báo lỗi theo số dòng.
- **Ảnh minh hoạ món lấy từ mạng** (Duy 14/11): chỉ ảnh có giấy phép dùng thương mại miễn phí, ghi nguồn và tác giả, đúng loài; Gemini tìm, đội Claude tải lên ERP sau khi Duy xem.
- **Mức 0,5 kg áp mọi nơi** (Duy 14/11, trả lời Q-TL-1 FISH-66): đổi mặc định trong code, không khoá 1 kg trên production.
- **Tên món phải theo luật chữ công khai BR-DM-25** (không giá, SĐT, nhà cung cấp…), kiểm ở form ERP và file nhập khi tạo mới hoặc đổi tên (Duy 14/11, Q-TL-2).

## 2026-11-14 — Nhãn thời gian giao ở giỏ hàng (Duy chốt)
- Giỏ hàng Shop hiện một nhãn cố định: "Giao trong 2 giờ kể từ lúc đặt hàng nếu cách vựa dưới 15 km · Từ 15 km trở lên: trong 4 giờ".
- Mốc tính là **lúc đặt hàng** (Duy chọn). Chưa đo khoảng cách theo địa chỉ khách: giỏ chưa có địa chỉ, Google Maps chưa bật. Khi bật Maps sẽ cân nhắc hiện đúng một mức ở trang đặt hàng.
- Câu chữ và các con số để ở một hằng số trong code Shop để đổi một chỗ. Đây là lời hứa với khách: giờ làm việc, đơn đặt ban đêm và việc giao trễ là vận hành của Lộc. Làm ở phiếu Gemini GUI-13.

## 2026-11-16 — Địa chỉ giao có cấu trúc và hãng giao (sheet FIX WEB dòng 9, 10) — [DUY CHỐT]
- **Địa chỉ giao không còn là một ô** (Duy 16/11, thay vế "Địa chỉ giao là một ô" ở mục 10/10 tối). Khách chọn **kiểu địa chỉ**: *Địa chỉ mới (sau sắp xếp 01/07/2025)* gồm tỉnh/thành → phường/xã, hoặc *Địa chỉ cũ (trước sắp xếp)* gồm tỉnh/thành → quận/huyện → phường/xã; rồi gõ số nhà, tên đường. Danh mục **đủ cả nước** cho cả hai kiểu, lưu tĩnh trong hệ thống. Các vế khác giữ: không lưu toạ độ, Maps chỉ nạp khi bấm. Đơn cũ giữ nguyên chuỗi.
- Làm **dropdown trước**; vùng giao (phường nào giao được) và chặn khách ngoài vùng chưa chốt, làm sau. Hồ sơ `doc/features/2026-11-16-structured-address/`.
- **Hãng giao (Ahamove/GHTK) và phí ship tạm dừng** (Duy 16/11): chưa có đối tác. Hồ sơ phân tích ở `doc/features/2026-11-16-shipping-partner/`, làm tiếp khi Lộc có tài khoản doanh nghiệp và khoá thử.

## 2026-11-24 — Bản đồ ở bước đặt hàng đổi từ Google Maps sang VietMap — [DUY CHỐT]
- **Nhà cung cấp bản đồ là VietMap** (Duy 24/11: "đăng ký vietmap rồi tiếp tục task"). Thay vế "nút mở Google Maps" ở mục 2026-10-10 (tối)
  và chữ "Maps" ở mục 2026-11-16. Lý do: Google Maps Platform không nhận tài khoản thanh toán ở Việt Nam (thử ngày 24/11, lỗi
  "Maps Platform unavailable in this region").
- Các vế khác giữ nguyên: script bản đồ chỉ nạp khi khách bấm "Bản đồ"; không lưu toạ độ, không gửi `lat`/`lng` lên máy chủ;
  không có nút "Vị trí của tôi"; nút "Bản đồ" ẩn tới khi có key (Q-5 của hồ sơ địa chỉ có cấu trúc); dòng thông báo bên thứ ba
  hiện trước khi tải script; chính sách quyền riêng tư nêu VietMap thay Google.
- Key VietMap do Duy đăng ký (tài khoản của Cá Về), lưu ở Secret Manager, không commit. Thiết kế chi tiết: phụ lục VietMap trong
  `doc/features/2026-10-06-shop-giao-dien-moi/02b-tech-design.md` §1.9.

## 2026-12-20 — Thanh cài app trên cùng và nhớ người nhận trên máy khách — [DUY CHỐT]
- **Gợi ý cài app Shop chuyển lên thanh trên cùng** (Duy 20/12, thay luật thời điểm của shop-install-app S4, S5, S6): hiện từ
  lần mở đầu tiên trên mọi trình duyệt điện thoại, có nút X, bấm X ẩn **7 ngày** (thay 30 ngày). Không hiện ở giỏ, thanh
  toán, trang đơn chờ trả tiền, trong app đã cài và trên máy tính. Bỏ dải ở đáy. Trình duyệt không tự cài được thì nút mở
  màn hướng dẫn riêng `/install-app/`, gửi link cho khách được. Hồ sơ `doc/features/2026-12-20-shop-install-topbar/`.
- **Điền sẵn người nhận lần đặt sau bằng cách nhớ trên máy khách** (Duy 20/12): không tra tên, địa chỉ theo SĐT trên máy chủ
  (lộ dữ liệu người khác, bất biến 9). Chỉ lưu khi khách tick đồng ý, một khoá trên trình duyệt, tối đa 3 người nhận, có nút
  xoá; không gửi server. Ngoại lệ có chủ đích cho luật "không lưu tên, SĐT, địa chỉ trên máy" của form đặt hàng. Câu đồng ý và
  mặc định ô tick theo memo `legal-vn`. Hồ sơ `doc/features/2026-12-20-checkout-remember-customer/`.
  Câu chữ mục 5 trang Quyền riêng tư theo memo `05-phap-ly.md` §4: **Duy duyệt 20/12** (RC-1-AC11).

## 2026-12-20 — Danh mục Shop: Tươi sống, Cấp đông, Hot deal giảm giá thật, Ngâm tương "Sắp có" — [DUY CHỐT]

- **Hàng trên web không còn mặc định là cấp đông** (cập nhật mục 2026-11-14): Lộc xác nhận cá thu, tôm sú, mực ống, bạch tuộc, ghẹ xanh là
  hàng tươi đánh bắt trong ngày bảo quản mát → mục "Tươi sống"; cá hồi Na Uy (hàng nhập) → mục cấp 1 mới "Cấp đông". Chữ công khai đang nói
  "cấp đông" sửa thành câu đúng sự thật, `mkt-brand` soạn, Lộc xác nhận.
- **Hot deal là giảm giá thật** (Lộc 20/12): giá khuyến mãi có hạn trên món, áp ở mọi chỗ trong thời hạn, Shop hiện giá gạch (giá đã bán ít nhất
  7 ngày ngay trước, hệ thống tự lấy) và % giảm; mục Hot deal tự gom món đang khuyến mãi. Dùng thêm mã giảm giá được, tổng giảm đơn ≤ 50% giá
  niêm yết (giữ quyết định 2026-10-10). Memo `doc/features/2026-12-12-shop-category-rename/05-phap-ly.md`.
- **Ngâm tương** tự sản xuất, bán theo hũ qua combo một thành phần. Chưa có giấy an toàn thực phẩm thì chỉ hiện "Sắp có" (không giá, không đặt).
  Hồ sơ `doc/features/2026-12-12-shop-category-rename/`.

## 2026-12-27 — Tạm ngưng nhận đơn trước mở bán, giữ đơn chuyển thiếu chờ Lộc — [DUY CHỐT]

Duy 27/12 duyệt đề xuất của đội trực (nhà máy osin), câu "làm theo đề xuất". Hồ sơ `doc/features/2026-12-27-shop-pause-underpaid-hold/`.
- **Có nút tạm ngưng nhận đơn trước khi mở bán.** Thay vế "để sau" của quyết định 10/10. Chủ và Quản lý được bấm; chỉ chặn đơn mới, đơn cũ chạy như thường; ghi nhật ký kèm lý do.
- **Đơn đã có tiền về nhưng thiếu thì không tự huỷ khi hết 30 phút giữ hàng**, giữ hàng chờ Lộc (khách bù, hoặc huỷ và hoàn). Đơn chưa trả đồng nào vẫn tự huỷ như cũ. Đổi BR-BH-03; câu chữ mới trong `doc/business-process-spec.md` do Tech Lead đề xuất ở 02b.
