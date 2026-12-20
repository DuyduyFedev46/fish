# Pháp lý: nhớ người nhận trên máy khách (RC-1) và cờ cài app (IT-1, IT-2)

```mermaid
flowchart TD
  A["Khách tự tick ô Nhớ cho lần sau"] --> B["Tên, SĐT, địa chỉ lưu trên điện thoại khách"]
  B --> C["Cá Về không nhận về máy chủ"]
  C --> D["Vẫn coi là xử lý dữ liệu, cần đồng ý riêng"]
  D --> E["Ô tick riêng, không tick sẵn, không bắt buộc để đặt hàng"]
  D --> F["Sửa mục 5 trang Quyền riêng tư"]
  F --> G{"Duy duyệt câu chữ?"}
  G -- "duyệt" --> H["Nạp trang chính sách cùng đợt lên thật"]
  B --> I["Cờ cài app chỉ là ngày và trạng thái"]
  I --> J["Không phải dữ liệu cá nhân, chỉ ghi trong chính sách"]
```

> `legal-vn` (Claude Opus 5.5) · kiểm chứng ngày **2026-12-20** · căn cứ `02-stories.md` (RC-1, IT-1, IT-2), `doc/decisions.md` mục 2026-12-20,
> trang Quyền riêng tư trong `backend/apps/content/management/shop_content/pages.json` (`page_role: privacy`). Tài liệu nội bộ, không phải tư vấn
> pháp lý của luật sư. Nguồn luật là bản đăng lại trên trang bên thứ ba, **chưa đối chiếu Công báo** (xem mục Nguồn).

## Kết luận

**ĐẠT, làm được như `02-stories.md`**, kèm 3 điều kiện:

1. **RC-1-AC1**: dùng câu chữ ở mục 2, thêm ý "không tick vẫn đặt hàng được" và "ô này riêng với ô đồng ý chính sách" (chỉnh câu, không đổi hướng).
2. **RC-1-AC11 chuyển thành điều kiện chặn lên thật**: mục 5 trang Quyền riêng tư hiện ghi "Các thông tin này không chứa họ tên, số điện thoại hay
   địa chỉ". Khi RC-1 lên thật câu đó **sai**. Đoạn thay thế ở mục 4 phải được nạp CMS **cùng đợt hoặc trước** khi RC-1 lên production (staging thì
   không chặn).
3. **Người nhận đặt hộ**: thêm một câu vào trang chính sách (mục 4), không thêm ô tick thứ hai (mục 3).

Cờ cài app `shop_install_prompt_v1` (IT-1, IT-2): **không cần** thông báo hay xin đồng ý kiểu cookie; chỉ cần nêu trong mục 5 trang chính sách
(đã có trong đoạn soạn sẵn).

Không có AC nào phải bỏ. Đề xuất "Nên" (không chặn): mục 1.4.

## 1. Lưu chỉ trên trình duyệt khách có phải Cá Về "xử lý dữ liệu cá nhân" không?

**Có, theo cách hiểu thận trọng.** Cần sự đồng ý riêng, và ô tick của RC-1 chính là sự đồng ý đó.

### 1.1 Căn cứ

- **Dữ liệu cá nhân** (Luật BVDLCN 91/2025, Đ.2 k1): thông tin giúp xác định một con người cụ thể. Tên, SĐT, địa chỉ người nhận thuộc loại này.
  Đây là dữ liệu cơ bản, **không** phải nhạy cảm (không lưu toạ độ, đúng RC-1-AC2).
- **Xử lý dữ liệu cá nhân** (Đ.2 k6): "hoạt động tác động đến dữ liệu cá nhân", liệt kê có **thu thập, lưu trữ**… và "hoạt động khác tác động đến
  dữ liệu cá nhân". Luật **không** giới hạn theo nơi lưu (máy chủ hay máy khách).
- **Bên kiểm soát** (Đ.2 k7): bên "quyết định mục đích và phương tiện xử lý". Mã Shop của Cá Về quyết định lưu gì, lưu ở khoá nào, tối đa 3 người,
  điền lại lúc nào. Vì vậy Cá Về là bên kiểm soát của việc lưu này, dù dữ liệu không về máy chủ.
- **Phạm vi** (Đ.1): không thấy khoản loại trừ "xử lý cho mục đích cá nhân, gia đình". Không dựa vào lập luận "khách tự lưu cho mình".
- **Căn cứ không cần đồng ý** (Đ.19 k1 d: "thực hiện thoả thuận của chủ thể dữ liệu"): đủ cho việc **giao đơn đang đặt**, nhưng **không** đủ cho việc
  nhớ lại cho lần sau, vì giao đơn không cần nhớ. Nên phải xin đồng ý.

### 1.2 Điều kiện của sự đồng ý (Đ.9)

| Yêu cầu | Điều | RC-1 đáp ứng ở |
|---|---|---|
| Tự nguyện, biết rõ loại dữ liệu, mục đích, ai xử lý, quyền của mình | Đ.9 k2 a–c | Câu ô tick + dòng giải thích (mục 2) + trang chính sách (mục 4) |
| Hình thức rõ ràng, kiểm chứng được; trên trang điện tử thì có thiết lập kỹ thuật xin đồng ý | Đ.9 k3; NĐ 356/2025 Đ.6 (⚠ số điều theo bài phân tích, chưa đối chiếu bản gốc) | Ô tick riêng |
| Đồng ý **từng mục đích** | Đ.9 k4 a | Ô riêng, **không gộp** vào ô đồng ý chính sách đặt hàng |
| Không buộc đồng ý mục đích khác để được dịch vụ | Đ.9 k4 b | **Không tick vẫn đặt được** (bổ sung vào AC1) |
| Có hiệu lực tới khi chủ thể đổi ý | Đ.9 k4 c | Bỏ tick (AC7), nút xoá (AC6) |
| Im lặng, không phản hồi không phải đồng ý | Đ.9 k4 d | Mặc định chưa tick (AC1) |
| Không thiết lập mặc định đồng ý, không chỉ dẫn gây hiểu lầm | NĐ 356/2025 (Đ.5 hoặc Đ.6, ⚠ hai bài phân tích lệch nhau) | Mặc định chưa tick (AC1) |

### 1.3 Ngoại lệ có chủ đích với luật "không lưu tên, SĐT, địa chỉ trên máy"

Đúng như `decisions.md` 2026-12-20. Về pháp lý ổn vì có đồng ý riêng, tối thiểu dữ liệu (AC2 không lưu mã đơn, giỏ, toạ độ, ghi chú), giới hạn 3 người
(AC5), xoá được ngay (AC6), không gửi đi (AC9), không hiện ở chỗ khác (AC10). Rủi ro còn lại là **máy dùng chung**: người khác cầm máy thấy được
thông tin. Rủi ro này do khách tự chọn trên máy của mình, đã được báo ở dòng giải thích ("trên máy này") và có nút xoá. Không cần thêm.

### 1.4 Lưu bằng chứng đồng ý (Nên, không chặn)

NĐ 356/2025 yêu cầu bên kiểm soát lưu sự đồng ý, kiểm chứng được thời điểm và nội dung. Ở đây Cá Về **không giữ** dữ liệu nên không có gì để tranh
chấp phía máy chủ; bằng chứng hợp lý là chính bản lưu trên máy có ngày lưu (AC2 đã có). **Nên** (không bắt buộc) thêm một trường phiên bản câu đồng ý
(vd `consent_text_version: 1`) vào khoá lưu để khi đổi câu chữ thì biết bản lưu cũ đồng ý theo câu nào. Không thêm thì vẫn ĐẠT. Việc này nếu làm thì là
đổi nhỏ AC2, Duy quyết.

## 2. Ô tick: được tick sẵn không, câu chữ

**Không được tick sẵn.** Đ.9 k4 d (im lặng không phải đồng ý) và NĐ 356/2025 (cấm thiết lập mặc định đồng ý), cùng hướng với BR-BH-17 và
`doc/design/shop/HUONG-DAN-CODE.md` dòng 114. RC-1-AC1 đã đúng.

**Lần sau ô hiện đang tick (RC-1-AC3) thì được**: đó là trạng thái đồng ý khách đã cho lần trước (Đ.9 k4 c), không phải mặc định. Điều kiện: chỉ hiện
tick khi **thật sự có bản lưu**; bản lưu hỏng bị xoá (AC8) thì ô về chưa tick.

**Câu ô tick** (giữ như AC1):

> Nhớ thông tin người nhận trên máy này cho lần đặt sau

**Dòng giải thích** (2 câu, chữ nhỏ dưới ô):

> Họ tên, số điện thoại, địa chỉ chỉ lưu trên trình duyệt này, Cá Về không nhận về. Bạn bỏ tick hoặc bấm "Xoá thông tin đã lưu" bất cứ lúc nào; không tick vẫn đặt hàng bình thường.

Lưu ý cho FE và UX:
- Ô này **tách riêng**, đặt dưới khối người nhận, **không** đặt sát hay gộp chữ với ô đồng ý chính sách đặt hàng (Đ.9 k4 a).
- Không tick ô này thì **không** hiện lỗi, không chặn nút Đặt hàng, không đưa vào khối "Còn N chỗ cần sửa".
- Câu "Cá Về không nhận về" chỉ đúng khi AC9 đạt. QA kiểm AC9 là kiểm luôn tính đúng của câu này.

## 3. Người nhận là người khác (đặt hộ)

- Khi đặt hộ, **chủ thể dữ liệu là người nhận**, không phải người đặt. Người nhận không có mặt để tick. Vấn đề này **đã có** từ trước ở luồng đặt đơn
  thường (máy chủ đã lưu tên, SĐT, địa chỉ người nhận để giao); RC-1 chỉ thêm việc lưu lại trên máy người đặt.
- Cách làm hợp lý và cân xứng: **người đặt cam kết** đã được người nhận đồng ý cho dùng thông tin để giao hàng và nhớ lại. Ghi cam kết này ở trang chính
  sách (mục 4, câu đặt hộ). **Không** thêm ô tick thứ hai, không hỏi "đây có phải bạn không" (thêm bước, ít giá trị thực).
- Giới hạn 3 người (AC5) và nút xoá (AC6) giúp giảm việc giữ dữ liệu người khác lâu.
- Người nhận muốn bỏ thông tin của mình khỏi máy người đặt thì Cá Về **không làm được** (không có quyền vào máy khách). Trang chính sách nói rõ điều này
  để không hứa quá.
- ⚠ Vùng xám: luật không có điều riêng về dữ liệu bên thứ ba do khách cung cấp cho mục đích giao hàng. Cách trên là thực hành phổ biến, nếu Lộc cần
  chắc chắn thì hỏi luật sư (không chặn lô).

## 4. Đoạn thêm vào trang Quyền riêng tư

Không sửa `pages.json` ở lô này. Đoạn dưới đây để `mkt-brand` hoặc dev nạp CMS ở lô sau (RC-1-AC11), Duy duyệt câu chữ trước.

**Vị trí:** **thay toàn bộ** mục `## 5. Lưu trên trình duyệt của bạn` (đoạn đang bắt đầu bằng "Shop lưu giỏ hàng (mã hàng và số lượng)…"). Lý do thay
chứ không chèn: câu cũ "Các thông tin này không chứa họ tên, số điện thoại hay địa chỉ" sẽ sai khi RC-1 lên thật. Giữ nguyên số mục 5, không đổi số các
mục khác.

**Đoạn thay thế** (Markdown, mỗi dòng là một phần tử của `body`):

```markdown
## 5. Lưu trên trình duyệt của bạn
Shop lưu giỏ hàng (mã hàng và số lượng), các từ bạn tìm gần đây và mã tra đơn tạm thời trên chính trình duyệt của bạn để trang chạy đúng. Shop cũng ghi nhớ bạn đã đóng gợi ý cài app và vào ngày nào, để không nhắc lại quá sớm. Các thông tin này không chứa họ tên, số điện thoại hay địa chỉ, và Cá Về không thu về.
**Nhớ thông tin người nhận (chỉ khi bạn chọn):** nếu bạn tick "Nhớ thông tin người nhận trên máy này cho lần đặt sau", Shop lưu họ tên, số điện thoại và địa chỉ người nhận (tối đa 3 người) trên chính trình duyệt này để lần sau điền sẵn. Thông tin này chỉ nằm trên máy của bạn, không gửi về Cá Về và không dùng vào việc nào khác. Bạn xoá bất cứ lúc nào bằng nút "Xoá thông tin đã lưu" ở trang đặt hàng, bằng cách bỏ tick khi đặt đơn, hoặc xoá dữ liệu trang web trong trình duyệt. Vì Cá Về không giữ bản lưu này, Cá Về không xem, sửa hay xoá giúp được; nếu máy dùng chung, bạn nên không tick hoặc xoá sau khi đặt.
**Đặt hộ người khác:** khi bạn nhập thông tin của người nhận khác, bạn xác nhận người đó đồng ý cho Cá Về dùng thông tin để giao hàng, và đồng ý cho bạn lưu lại trên máy của bạn nếu bạn tick ô nhớ.
Shop không dùng cookie quảng cáo hay công cụ theo dõi hành vi. Bạn có thể xoá mọi thông tin trên bằng cách xoá dữ liệu trang web trong trình duyệt.
```

Ghi chú: mục 7 "Quyền của bạn" không cần sửa; đã có câu "Cá Về không xem, sửa hay xoá giúp được" ở mục 5 để khách không gửi yêu cầu xoá bản lưu trên máy
cho Cá Về. Câu "Đặt hộ người khác" áp dụng cho cả dữ liệu đơn trên máy chủ, nên đặt ở mục 5 vẫn đọc được; nếu Duy muốn, có thể chuyển câu này lên mục 1.

## 5. Cờ cài app `shop_install_prompt_v1` (IT-1, IT-2)

- Nội dung khoá (02b shop-install-app §dòng 421, IT-1-AC9): số lần mở, ngày bấm X, đã cài hay chưa. Không có tên, SĐT, địa chỉ, mã đơn, mã định danh
  máy; không gửi server. Một mình nó **không giúp xác định** một con người cụ thể, nên **không phải dữ liệu cá nhân** theo Đ.2 k1. Vì vậy không thuộc
  Đ.9 (không cần đồng ý).
- **Không phải dữ liệu theo dõi hành vi trên không gian mạng** (nhóm nhạy cảm theo NĐ 356/2025): không ghi trang đã xem, không gửi đi, không gắn với người.
  Điều kiện giữ kết luận này: **không** thêm vào khoá lịch sử trang, mã máy, hay gửi về server/công cụ đo lường. Đổi thiết kế theo hướng đó thì hỏi lại
  `legal-vn`.
- Việt Nam **không có** quy định riêng bắt hiện banner đồng ý cookie (ba nguồn phân tích NĐ 356 đã đọc không nhắc cookie hay lưu trên thiết bị, kiểm
  20/12). Không cần banner. Chỉ cần **minh bạch** trong mục 5 trang chính sách (câu "ghi nhớ bạn đã đóng gợi ý cài app" ở đoạn mục 4).
- Áp dụng tương tự cho `shop_app_launched_v1` (localStorage) và `shop_install_visit_v1` (sessionStorage).

## 6. Checklist

| Việc | Ai | Chặn lên thật? |
|---|---|---|
| AC1: câu ô tick + dòng giải thích như mục 2; ô riêng, không tick sẵn, không tick vẫn đặt được | PO chỉnh AC, FE làm | Có |
| AC3: chỉ hiện ô đang tick khi thật có bản lưu hợp lệ | FE, QA | Có |
| AC9: QA kiểm không yêu cầu mạng nào chở dữ liệu đã lưu (câu "Cá Về không nhận về" phải đúng) | QA | Có |
| AC11: thay mục 5 trang Quyền riêng tư bằng đoạn mục 4, Duy duyệt câu chữ, nạp CMS **trước hoặc cùng** lúc RC-1 lên production | mkt-brand/dev, Duy | Có (production); staging không chặn |
| Trường phiên bản câu đồng ý trong khoá lưu (mục 1.4) | Duy quyết | Không |
| Cờ cài app: không thêm mã máy, lịch sử trang, không gửi đi | FE, Tech Lead soát | Không (giữ nguyên là đạt) |
| Đặt hộ: nếu Lộc muốn chắc chắn, hỏi luật sư | Lộc | Không |

## Nguồn (tra 2026-12-20)

- Luật BVDLCN 91/2025/QH15, bản đăng lại hethongphapluat.com (chưa đối chiếu Công báo):
  [Đ.1](https://hethongphapluat.com/luat-bao-ve-du-lieu-ca-nhan-2025/dieu-1) (phạm vi) ·
  [Đ.2](https://hethongphapluat.com/luat-bao-ve-du-lieu-ca-nhan-2025/dieu-2) (k1, k5, k6, k7) ·
  [Đ.9](https://hethongphapluat.com/luat-bao-ve-du-lieu-ca-nhan-2025/dieu-9) (k1–k4) ·
  [Đ.19](https://hethongphapluat.com/luat-bao-ve-du-lieu-ca-nhan-2025/dieu-19) (k1 d) ·
  [Đ.38](https://hethongphapluat.com/luat-bao-ve-du-lieu-ca-nhan-2025/dieu-38) (hiệu lực **01/01/2026**). Bản trên thư viện pháp luật:
  [thuvienphapluat.vn](https://thuvienphapluat.vn/van-ban/Bo-may-hanh-chinh/Luat-Bao-ve-du-lieu-ca-nhan-2025-so-91-2025-QH15-625628.aspx).
- NĐ 356/2025/NĐ-CP (ký 31/12/2025, hiệu lực **01/01/2026**, thay NĐ 13/2023), chỉ đọc qua bài phân tích, **chưa đọc bản gốc**:
  [LSVN: phương thức thể hiện sự đồng ý](https://lsvn.vn/phuong-thuc-the-hien-su-dong-y-cua-chu-the-du-lieu-ca-nhan-a167945.html) ·
  [LSVN: thay đổi từ 01/01/2026](https://lsvn.vn/mot-so-thay-doi-can-luu-y-trong-xu-ly-du-lieu-ca-nhan-tu-01-01-2026-a167892.html) ·
  [EY: NĐ 356/2025](https://www.ey.com/vi_vn/technical/tax/tax-and-law-updates/nghi-dinh-so-356-2025-nd-cp-quy-dinh-chi-tiet-mot-so-dieu-va-bien-phap-thi-hanh-luat-bao-ve-du-lieu-ca-nhan) ·
  bản gốc để đối chiếu: [vbpl.moj.gov.vn](https://vbpl.moj.gov.vn/TW/Lists/vbpq/Attachments/187276/ND.356.2025.doc).
- ⚠ Chưa xác minh: số điều chính xác của câu "không được thiết lập phương thức mặc định đồng ý" trong NĐ 356 (Đ.5 hay Đ.6). Nội dung thì hai nguồn
  thống nhất.
