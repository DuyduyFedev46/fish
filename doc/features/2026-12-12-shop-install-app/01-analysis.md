# Cài Shop Cá Về lên màn hình điện thoại (app từ link) — Phân tích nghiệp vụ

```mermaid
flowchart TD
  A["Khách mở link Shop trên điện thoại"] --> B{"Đang mở bằng gì?"}
  B -- "Chrome Android" --> C["Hiện gợi ý: Cài app Cá Về"]
  B -- "Safari iPhone" --> D["Hiện hướng dẫn 3 bước: Chia sẻ, Thêm vào MH chính"]
  B -- "Trong Zalo hoặc Facebook" --> E["Nhắc mở bằng trình duyệt để cài"]
  B -- "Máy tính" --> X["Không gợi ý, mua như cũ"]
  C --> F{"Khách bấm cài?"}
  D --> F
  F -- "để sau" --> G["Ẩn gợi ý một thời gian, vẫn mua bình thường"]
  F -- "cài" --> H["Biểu tượng Cá Về nằm trên màn hình chính"]
  H --> I["Lần sau bấm biểu tượng, mở thẳng Shop toàn màn hình"]
  I --> J{"Có mạng?"}
  J -- "có" --> K["Xem hàng, giá, đặt và thanh toán như web"]
  J -- "không" --> L["Báo đang mất mạng, không hiện giá cũ"]
  K --> M["Thanh toán qua cổng, quay về trang đơn"]
  M --> N{"Duy duyệt lên thật?"}
```

> BA · 2026-12-12 · Trạng thái: **ĐÃ DUYỆT** (Duy 12/12: chấp nhận phương án khuyên cho Q1–Q4; thử thật thanh toán trên máy thật trước khi chốt S7)

## 1. Yêu cầu gốc

> "Tạo app từ link để khách tải xuống sử dụng điện thoại, không cần treo app trên Android vs App Store (để sau này
> khách muốn đặt thì cứ vào app thay vì tìm link)."

Nguồn: Lộc, sheet FIX WEB dòng 12, nhóm "web bán hàng" — **(L)**.

## 2. Tóm tắt

**Khách mua lẻ** cần **đặt một biểu tượng "Cá Về" lên màn hình chính điện thoại ngay từ link Shop, không qua CH Play
hay App Store**, để **lần sau muốn đặt chỉ cần bấm biểu tượng, không phải tìm lại link** (giữ khách quay lại).

Cách làm khả dĩ (BA chỉ nêu hướng, Tech Lead chốt): biến Shop hiện có thành **ứng dụng web cài được** (PWA): có tệp mô
tả app (tên, biểu tượng, màu), một lớp chạy nền tối thiểu để trình duyệt cho phép cài, nút gợi ý cài trên Android và
hướng dẫn thủ công trên iPhone (Safari không có nút cài tự động). **Không phải app gốc**, không lên kho ứng dụng,
không có tài khoản nhà phát triển, không phí năm.

## 3. Bối cảnh trong hệ thống

### 3.1 Quy trình, rule, quyết định liên quan

| Loại | Mục | Liên quan thế nào |
|---|---|---|
| Quy trình | P-05 Bán hàng Shop, thanh toán | Chỉ đổi **cách khách vào Shop**; giỏ, đặt, giữ chỗ, thanh toán, tra đơn **giữ nguyên** |
| URD | §5 Khách: không tài khoản, nhận diện bằng SĐT; §6 tra đơn bằng mã đơn + SĐT | App cài từ link **không thêm đăng nhập** |
| URD | §8 ngoài phạm vi: tài khoản khách | Giữ; app không mở đường cho tài khoản |
| BR | BR-BH-23, BR-BH-24 (không lộ số tồn) | Không lưu tồn/giá cũ để hiện khi mất mạng |
| BR | BR-BH-30 (công bố giá cuối) | Giá hiển thị luôn là giá đang bán, không phải giá lưu trong máy |
| BR | BR-TT-13, BR-TT-19 (chuyển sang cổng, tự kiểm lại sau khi quay về) | Luồng rời Shop sang cổng thanh toán rồi quay về là điểm rủi ro lớn nhất khi chạy trong app đã cài (§8) |
| BR | BR-ND-21 (chữ nội dung ở CMS, chữ giao diện ở code) | Câu gợi ý cài, hướng dẫn iPhone là chữ giao diện → ở code |
| Bất biến 9 | Không lưu dữ liệu cá nhân trên FE ngoài chỗ đã duyệt; không gửi bên thứ ba | Bộ nhớ đệm của app **không được giữ** phản hồi đặt đơn, tra đơn, thanh toán |
| decisions 2026-10-10/11 | URL Shop tiếng Anh: `/`, `/shop/…`, `/blog/`, `/about/`, `/pages/` | Trang mở đầu của app là `/` |
| decisions (S-14) | Chủ thể pháp lý + **tên miền còn chờ** | App cài gắn chặt vào địa chỉ web → câu hỏi 🔴 Q1 |
| `doc/design/shop/COMPONENTS.md` §37 LogoSlot | Logo "chờ Duy upload file", cấm để ô "LOGO" trên production, cấm chữ `cangca`/"Lộc" | Biểu tượng app dùng cùng logo → câu hỏi 🔴 Q2 |
| `DESIGN.md` | Màu `brand-deep #0E3A73`, `accent #1F66D1`, nền `surface #FFFFFF` | Màu thanh trạng thái và màn mở app |

### 3.2 Hiện trạng code (đã đọc, không suy từ tài liệu)

| Điểm | Hiện trạng | Ý nghĩa cho tính năng |
|---|---|---|
| Kiểu build | `frontend/next.config.mjs`: Next 15.5 (`package.json` ghi `next 15.5.29`, skill ghi 14 là cũ), `output: "export"`, `trailingSlash: true` | Shop là web tĩnh; mọi tệp app (mô tả, biểu tượng, lớp chạy nền) phải là tệp tĩnh trong bản build |
| Nơi host | `frontend/firebase.json` site `cangca-loc`, `firebase.staging.json` site `cangca-loc-staging` (staging có `X-Robots-Tag: noindex`) | Địa chỉ hiện tại `cangca-loc.web.app` chứa chữ `cangca` (không phải thương hiệu) |
| Cache header | Chỉ `/_next/static/**` được giữ 1 năm (`immutable`); HTML và tệp khác theo mặc định Firebase | Tệp lớp chạy nền và tệp mô tả app **không được** giữ lâu ở trình duyệt, nếu không khách kẹt bản cũ (§8.3) |
| CSP | `default-src 'self'`, `worker-src 'self' blob:`, `connect-src` chỉ `self` + API | Đã cho phép lớp chạy nền cùng nguồn; Tech Lead xác nhận không cần nới thêm |
| Thư mục tĩnh | **Không có `frontend/public/`**, không favicon, không biểu tượng nào | Phải thêm toàn bộ bộ biểu tượng; hiện tab trình duyệt cũng chưa có favicon |
| `app/layout.tsx` | Chỉ có `title`, `description`; không có màu chủ đề, không khai biểu tượng | Cần bổ sung thông tin app (Tech Lead chọn cách) |
| Lưu trên máy | `localStorage`: giỏ (mã hàng + số lượng), mã giảm giá đang nhập, từ khoá tìm gần đây. `sessionStorage`: mã tra đơn (tối đa 5), mã chống đặt trùng, cờ banner | Không có dữ liệu cá nhân trên máy — phải giữ đúng như vậy khi thêm bộ nhớ đệm |
| Thanh toán | `features/checkout/gateway.ts`: tạo form và **gửi sang `checkout_url` của cổng** (khác địa chỉ Shop), cổng đưa khách quay về trang đơn | Trong app đã cài, trang khác địa chỉ có thể mở ở khung trình duyệt riêng; đường quay về có thể không vào lại app (§8.1) |
| Link ra ngoài | Nút Zalo, logo Bộ Công Thương, link chính sách ở checkout mở tab mới | Trong app đã cài, các link này bật ra trình duyệt hoặc Zalo — chấp nhận được |
| Thiết kế mất mạng | Thiết kế có màn `A6-Offline` (ErrorState + Skeleton tĩnh) cho `/shop/` | Tái dùng làm màn "đang mất mạng" của app |
| ERP | `erp-console` không có tệp mô tả app, không lớp chạy nền | Nếu làm cả ERP là đợt riêng (Q3) |

## 4. Tác nhân và quyền

| Tác nhân | Group | Làm được gì | Quyền Tầng 2 cần |
|---|---|---|---|
| Khách | (không đăng nhập, `AllowAny`) | Xem gợi ý cài, cài, tắt gợi ý, mở app, mua như web | Không |
| Lộc | owner | Cung cấp logo, duyệt tên/biểu tượng; in mã QR link Shop tại vựa (ngoài hệ thống) | Không — không có màn quản trị mới |
| Hệ thống | — | Phát hành bản Shop mới; app đã cài tự nhận bản mới | — |

Không thêm quyền, không thêm Group, không thêm màn ERP. Không đụng giá vốn.

## 5. Use case

### UC-1 Khách Android cài app từ gợi ý

- **Tiền điều kiện:** Khách mở Shop trên Chrome (hoặc trình duyệt Android hỗ trợ cài) bằng HTTPS; chưa cài; chưa tắt
  gợi ý trong khoảng thời gian chờ (BR-BH-34).
- **Luồng chính:**
  1. Khách vào Shop, xem hàng như thường.
  2. Đến thời điểm gợi ý (mặc định 🟡 Q6), Shop hiện một dải nhỏ "Thêm Cá Về vào màn hình chính để lần sau đặt nhanh"
     với nút "Cài" và nút "Để sau".
  3. Khách bấm "Cài" → hộp xác nhận của hệ điều hành hiện tên "Cá Về" và biểu tượng.
  4. Khách đồng ý → biểu tượng xuất hiện trên màn hình chính; dải gợi ý biến mất và không hiện lại.
- **Luồng thay thế:**
  - 2a. Khách bấm "Để sau" → ẩn gợi ý trong N ngày (🟡 Q6), không hỏi lại trong lần mở đó.
  - 2b. Khách tự cài từ menu trình duyệt ("Thêm vào màn hình chính") → kết quả như bước 4.
  - 3a. Khách huỷ ở hộp của hệ điều hành → coi như "Để sau".
- **Ngoại lệ:**
  - E1. Trình duyệt không hỗ trợ cài (trình duyệt cũ, chế độ ẩn danh) → không hiện nút "Cài"; Shop vẫn mua bình thường.
  - E2. Đã cài rồi, đang mở trong app → không bao giờ hiện gợi ý.
- **Hậu điều kiện:** Có biểu tượng "Cá Về"; không đơn, không tồn, không dữ liệu nào trên server thay đổi.

### UC-2 Khách iPhone thêm vào màn hình chính bằng Safari

- **Tiền điều kiện:** Khách mở Shop bằng Safari trên iPhone/iPad (iOS không có hộp cài tự động).
- **Luồng chính:**
  1. Đến thời điểm gợi ý, Shop hiện dải "Thêm Cá Về vào màn hình chính" với nút "Xem cách".
  2. Khách bấm → hiện hướng dẫn 3 bước có hình minh hoạ: bấm nút Chia sẻ → chọn "Thêm vào MH chính" → bấm "Thêm".
  3. Khách làm theo → biểu tượng "Cá Về" xuất hiện; mở từ biểu tượng là chế độ toàn màn hình, không thanh địa chỉ.
- **Luồng thay thế:** 1a. "Để sau" → như UC-1 2a.
- **Ngoại lệ:**
  - E1. Khách dùng Chrome hoặc trình duyệt khác trên iPhone → hướng dẫn tương ứng nếu trình duyệt đó hỗ trợ, nếu không
    thì nhắc "Mở bằng Safari để thêm vào màn hình chính" (🟡 Q7).
  - E2. Shop không thể biết chắc khách đã thêm xong (iOS không báo lại) → chỉ ẩn gợi ý khi khách đã mở bằng biểu
    tượng hoặc bấm "Đã thêm"/"Để sau".
- **Hậu điều kiện:** như UC-1. Lưu ý: trên iPhone, app đã cài **có bộ nhớ riêng, tách khỏi Safari** → giỏ đang có trong
  Safari không tự sang app (BR-BH-32, ghi rõ để QA không báo lỗi nhầm).

### UC-3 Khách mở link từ Zalo / Facebook (trình duyệt trong app chat)

- **Tiền điều kiện:** Khách bấm link Shop trong Zalo, Messenger, Facebook — kênh phổ biến nhất của vựa (PA).
- **Luồng chính:**
  1. Shop nhận ra đang chạy trong trình duyệt nhúng (không cài được).
  2. Không hiện nút "Cài"; nếu đến thời điểm gợi ý thì hiện dòng "Mở bằng trình duyệt để thêm Cá Về vào màn hình
     chính" kèm hướng dẫn ngắn (bấm ••• → Mở bằng trình duyệt).
- **Ngoại lệ:** E1. Không nhận ra được loại trình duyệt → không hiện gì, mua bình thường (thà thiếu gợi ý còn hơn gợi ý
  sai).
- **Hậu điều kiện:** Không đổi gì; khách vẫn đặt được ngay trong Zalo như hiện nay.

### UC-4 Khách mở app đã cài để đặt hàng

- **Tiền điều kiện:** Đã cài (UC-1/2).
- **Luồng chính:**
  1. Khách bấm biểu tượng → màn mở app (nền + logo) → trang chủ Shop `/`.
  2. Danh mục, giá, mức tồn (3 mức) **luôn lấy mới từ server**.
  3. Khách thêm giỏ, đặt, giữ chỗ đúng P-05 hiện hành.
  4. Khách bấm thanh toán → chuyển sang cổng thanh toán.
  5. Thanh toán xong → cổng đưa khách về trang đơn `/shop/orders/…`; Shop tự kiểm lại trạng thái (BR-TT-19).
- **Luồng thay thế:**
  - 5a. Khách được đưa về trang đơn trong trình duyệt thay vì trong app (hành vi của hệ điều hành) → trang đơn vẫn
    hoạt động; nếu mất mã tra đơn (bộ nhớ khác) thì khách nhập mã đơn + SĐT như tra đơn thường (URD §6). Duy quyết
    mức chấp nhận ở Q4.
  - 5b. Khách chuyển sang app ngân hàng để chuyển khoản rồi quay lại → app có thể bị hệ điều hành tải lại; trang đơn
    phải dựng lại được trạng thái mà không cần thao tác lại đơn.
- **Ngoại lệ:**
  - E1. Mất mạng khi mở app → màn "Bạn đang không có mạng" (theo thiết kế A6-Offline) với nút "Thử lại"; **không hiện
    danh mục, giá, tồn cũ** (BR-BH-33).
  - E2. Mất mạng giữa lúc đặt/thanh toán → giữ cách xử lý lỗi mạng hiện có (Dialog C4-NetworkError); không xếp hàng gửi
    lại đơn khi có mạng (tránh đặt trùng, giữ chỗ ngoài ý khách).
  - E3. Giữ chỗ hết hạn trong lúc khách rời app → như web (đơn tự huỷ, BR-BH hiện hành).
- **Hậu điều kiện:** Giống hệt đặt trên web; không có trạng thái đơn mới.

### UC-5 Phát hành bản Shop mới khi khách đã cài

- **Tiền điều kiện:** Có bản Shop mới deploy lên Firebase.
- **Luồng chính:**
  1. Khách mở app đã cài.
  2. App nhận ra có bản mới; **muộn nhất lần mở kế tiếp** khách thấy bản mới, không phải gỡ cài lại (BR-BH-35).
- **Luồng thay thế:** 2a. Bản mới đổi luồng đặt hàng quan trọng → được phép buộc tải lại ngay khi khách chưa ở giữa
  checkout/thanh toán (🟡 Q8).
- **Ngoại lệ:**
  - E1. Lớp chạy nền bị lỗi làm Shop trắng trang → phải có **cách gỡ từ phía Cá Về** (phát hành bản gỡ) để mọi máy trở
    về web thường mà khách không phải làm gì (BR-BH-35).
  - E2. Đổi tên miền → app đã cài vẫn trỏ địa chỉ cũ (xem Q1).
- **Hậu điều kiện:** Không còn khách kẹt bản cũ quá một lần mở.

## 6. Business rule

| Mã | Nội dung | Nhãn | Mới / Sửa / Giữ |
|---|---|---|---|
| BR-BH-32 | Shop cài được lên màn hình chính điện thoại **từ link**, không qua kho ứng dụng. App cài là **chính Shop web**: cùng địa chỉ, cùng giỏ/đặt/thanh toán/tra đơn, không đăng nhập, không chức năng riêng. Trên iPhone, app cài có bộ nhớ tách khỏi Safari (giỏ không tự chuyển) — chấp nhận. | (L) yêu cầu; (PA) chi tiết | Mới |
| BR-BH-33 | **Bộ nhớ đệm của app chỉ giữ phần công khai, không đổi theo khách**: vỏ trang, chữ giao diện, phông, biểu tượng, màn mất mạng (và có thể ảnh sản phẩm — Q5). **Không lưu** phản hồi của: tạo đơn, tra đơn, trang đơn, thanh toán, mã giảm giá, gợi ý địa chỉ, và **không lưu danh mục/giá/mức tồn** để hiện khi mất mạng. Khi mất mạng không cho đặt, không xếp hàng gửi đơn sau. | (PA), ràng buộc bất biến 9 + BR-BH-23/30 | Mới |
| BR-BH-34 | **Gợi ý cài**: chỉ hiện trên điện thoại, chỉ khi chưa cài; **không** hiện ở giỏ, đặt hàng, thanh toán, trang đơn đang chờ tiền; không che nút mua, không bật lên giữa màn; có "Để sau" và nhớ lựa chọn N ngày (tham số). Nhớ lựa chọn chỉ lưu cờ + ngày trên máy, không gửi server. | (PA) | Mới |
| BR-BH-35 | **Cập nhật**: khách đã cài thấy bản Shop mới muộn nhất ở lần mở kế tiếp; tệp điều khiển việc cập nhật không được trình duyệt giữ lâu; Cá Về luôn có cách phát hành bản gỡ lớp chạy nền mà khách không phải thao tác. | (PA) | Mới |
| BR-BH-36 | **Nhận diện app**: tên hiển thị dưới biểu tượng "Cá Về"; biểu tượng là logo Cá Về (không chữ `cangca`, không "Lộc", không ô "LOGO" — theo LogoSlot §37); bản staging có tên phân biệt để Duy/QA không nhầm khi cài cả hai. | (PA), ràng buộc COMPONENTS §37 | Mới |
| BR-BH-05/11, 23, 24, 30, 31 | Giữ chỗ, FEFO, không lộ tồn, giá cuối, trần đặt hàng | — | Giữ, không đổi |
| BR-TT-13, 19 | Chuyển sang cổng, tự kiểm lại sau khi quay về | — | Giữ; phải kiểm lại trong chế độ app đã cài |
| BR-ND-21 | Chữ giao diện ở code | — | Giữ (câu gợi ý cài thuộc chữ giao diện) |

Khi Duy duyệt, đề xuất ghi BR-BH-32…36 vào `doc/business-process-spec.md` §7.3 (BA không tự sửa spec).

## 7. Tác động dữ liệu và tích hợp

- **Backend, DB, migration:** không có. Không model, không field, không API mới.
- **Frontend Shop (`frontend/`):** thêm tệp mô tả app, bộ biểu tượng (nhiều kích cỡ + bản an toàn cắt viền cho
  Android + bản cho iPhone + favicon), lớp chạy nền tối thiểu, dải gợi ý cài + hướng dẫn iPhone/Zalo, màn mất mạng.
  Khai màu chủ đề và thông tin app trong layout. (Cách làm cụ thể: Tech Lead.)
- **Hosting (`frontend/firebase.json`, `firebase.staging.json`):** cần quy định cache riêng cho tệp lớp chạy nền và tệp
  mô tả app (không giữ lâu); kiểm CSP vẫn đủ.
- **ERP (`erp-console/`):** không đổi trong phạm vi khuyên (Q3).
- **Bên thứ ba:** không thêm. Không dùng dịch vụ đẩy thông báo, không analytics đếm lượt cài ra ngoài.
- **Thiết kế:** cần `ux-designer` vẽ dải gợi ý (điện thoại 360), hướng dẫn iPhone 3 bước, nhắc mở trình duyệt khi ở
  Zalo, màn mở app, màn mất mạng dùng lại A6-Offline.
- **Chính sách quyền riêng tư:** không thu thêm dữ liệu cá nhân; cờ "đã tắt gợi ý" là dữ liệu kỹ thuật. Đề xuất
  `legal-vn` xem nhanh có cần thêm một câu về lưu trữ trên thiết bị không (🟢 Q11).

## 8. Rủi ro Cá Về

### 8.1 Tiền — luồng thanh toán trong app đã cài (rủi ro lớn nhất)
Thanh toán hiện **gửi form sang trang cổng ở địa chỉ khác** rồi cổng đưa khách quay về trang đơn
(`features/checkout/gateway.ts`). Khi Shop chạy như app toàn màn hình, trang khác địa chỉ thường mở ở khung trình duyệt
riêng; khi cổng đưa về, khách có thể **ở lại trong khung trình duyệt hoặc Safari thay vì quay vào app**, và trên iPhone
bộ nhớ khác nhau → mất mã tra đơn trong `sessionStorage`, khách phải nhập lại SĐT; có khả năng tệ hơn là khách tưởng
"chưa trả được" và trả lần hai. Ngoài ra việc chuyển qua app ngân hàng để quét QR rồi quay lại có thể làm app bị tải
lại. **Bắt buộc**: Tech Lead làm thử nhanh (spike) trên iPhone thật + Android thật với SePay sandbox **trước khi PO
chốt tiêu chí nghiệm thu**; QA kiểm thật trên máy thật, không chỉ giả lập. Duy quyết mức chấp nhận ở Q4.

### 8.2 Dữ liệu cá nhân (bất biến 9)
Rủi ro: lớp chạy nền vô tình lưu phản hồi tra đơn / trang đơn (có trạng thái, mã đơn) hoặc form checkout vào bộ nhớ
đệm, rồi máy dùng chung (điện thoại gia đình) mở ra thấy. Chặn bằng BR-BH-33: chỉ giữ phần công khai; mọi gọi API đơn,
thanh toán, tra đơn, địa chỉ đi thẳng mạng. QA phải có ca: đặt đơn, tra đơn, tắt mạng, mở lại → không thấy gì của đơn.
Không thêm analytics/đẩy thông báo (bên thứ ba).

### 8.3 Kẹt bản cũ
Lớp chạy nền giữ bản cũ là lỗi kinh điển: khách kẹt giao diện cũ gọi API mới → lỗi đặt hàng, hoặc giá/khuyến mãi cũ.
Firebase hiện không đặt cache riêng cho tệp nào ngoài `/_next/static/**`. Chặn bằng BR-BH-35 (không giữ lâu tệp điều
khiển, bản mới muộn nhất lần mở sau, có bản gỡ khẩn).

### 8.4 Giá, tồn hiện sai khi mất mạng
Nếu lưu danh mục để xem khi mất mạng, khách thấy giá/tồn cũ → khiếu nại giá (BR-BH-30) hoặc dò tồn. BR-BH-33 không lưu.

### 8.5 Gắn với địa chỉ web
App cài gắn vào địa chỉ hiện tại (`cangca-loc.web.app`). Tên miền còn chờ (S-14). Nếu bật cài trên production rồi mới
đổi sang tên miền thật, mọi app đã cài trỏ địa chỉ cũ; khách phải cài lại (có thể chuyển hướng, nhưng biểu tượng cũ vẫn
mang địa chỉ cũ). Xem Q1.

### 8.6 SEO
Tệp mô tả app và lớp chạy nền **không** làm giảm thứ hạng; rủi ro chỉ là lớp chạy nền trả trang cũ cho máy tìm kiếm
hoặc chặn trang. Yêu cầu: máy tìm kiếm vẫn nhận HTML mới như hiện nay; staging giữ `noindex`. Thêm favicon và màu chủ
đề là lợi nhỏ cho hiển thị trên kết quả tìm kiếm.

### 8.7 Không ảnh hưởng
Giá vốn: không đụng. Phân quyền: không đổi. Chứng từ/AuditLog: không có thao tác mới. FEFO/tồn: không đổi.

## 9. Ngoài phạm vi

- App gốc, lên CH Play / App Store, gói TWA, tài khoản nhà phát triển.
- **Thông báo đẩy** (báo đơn đã xác nhận, đang giao…) — cần quyết định riêng về bên thứ ba và đồng ý của khách; để đợt sau.
- Đặt hàng khi mất mạng, đồng bộ sau.
- Tài khoản/đăng nhập khách (URD §8).
- ERP cài được (Q3 — khuyên tách đợt riêng).
- Đếm lượt cài bằng dịch vụ ngoài.
- In mã QR, poster tại vựa: việc của Lộc, ngoài hệ thống (gợi ý ở §11).

## 10. Câu hỏi mở

| # | Mức | Câu hỏi | Mặc định / phương án khuyên |
|---|---|---|---|
| Q1 | 🔴 | **Tên miền**: bật cài app trên production ngay với địa chỉ `cangca-loc.web.app`, hay chờ có tên miền thật (S-14)? Đổi địa chỉ sau khi khách đã cài thì app cũ trỏ địa chỉ cũ, khách phải cài lại. | **Khuyên:** làm và UAT trên staging ngay; production **chỉ bật gợi ý cài khi đã có tên miền thật**. Nếu cần sớm: bật trên `web.app`, chấp nhận khách cài lại khi đổi tên miền (giữ chuyển hướng từ địa chỉ cũ). |
| Q2 | 🔴 | **Logo/biểu tượng**: hiện chưa có file logo (LogoSlot đang "chờ upload", không có favicon). Lộc gửi logo khi nào? Lên production khi chưa có logo được không? | **Khuyên:** staging dùng biểu tượng tạm chữ "Cá Về" trắng trên nền `brand-deep #0E3A73`; **production chỉ lên khi có logo Lộc duyệt** (COMPONENTS §37 cấm để "LOGO" trên production). |
| Q3 | 🔴 | **Phạm vi**: chỉ Shop cho khách, hay cả ERP cho nhân viên (giao hàng, kho)? | **Khuyên:** chỉ Shop đợt này. ERP có dữ liệu giá vốn và dữ liệu khách nên luật bộ nhớ đệm khác hẳn, và nhân viên vẫn mở được bằng trình duyệt; nếu cần thì mở đợt riêng. |
| Q4 | 🔴 | **Thanh toán trong app đã cài**: nếu thử thật cho thấy sau khi trả tiền khách bị đưa về trình duyệt (không vào lại app) và trên iPhone phải nhập lại SĐT để xem đơn, Duy có chấp nhận cho V1 không? | **Khuyên:** chấp nhận cho V1 **với điều kiện** trang đơn trong trình duyệt hiện rõ "đã nhận/đang kiểm tra" (BR-TT-19) và có câu nhắc "Bạn có thể quay lại app Cá Về". Nếu spike cho thấy khách dễ trả hai lần → dừng, quay lại Duy trước khi PO chốt. |
| Q5 | 🟡 | Ảnh sản phẩm có lưu trong máy để app mở nhanh hơn không? | Có, chỉ ảnh công khai, giới hạn dung lượng, tự xoá cũ; **không** lưu danh mục/giá/tồn. |
| Q6 | 🟡 | Khi nào hiện gợi ý cài, tắt thì ẩn bao lâu? | Hiện từ **lần mở thứ 2** hoặc ngay trên **trang đơn sau khi đã thanh toán xong** (lúc khách hài lòng nhất); "Để sau" ẩn **30 ngày** (tham số). Không hiện ở giỏ/đặt/thanh toán. |
| Q7 | 🟡 | iPhone mở bằng Chrome, hoặc mở trong Zalo/Facebook: có nhắc chuyển trình duyệt không? | Có, một dòng nhắc + hướng dẫn ngắn; nhận không ra thì im lặng. |
| Q8 | 🟡 | Có bản mới: tự áp dụng ở lần mở sau, hay hỏi khách "Có bản mới, tải lại"? | Tự áp dụng lần mở sau, không hỏi; bản khẩn được buộc tải lại khi khách không ở giữa checkout/thanh toán. |
| Q9 | 🟡 | Màu thanh trạng thái và màn mở app? | Thanh trạng thái `accent #1F66D1` khớp header Shop điện thoại; màn mở app nền trắng + logo. UX chốt theo `DESIGN.md`. |
| Q10 | 🟡 | Tên app? | Tên đầy đủ "Cá Về — Hải sản cấp đông", tên dưới biểu tượng **"Cá Về"**; staging "Cá Về (thử)". |
| Q11 | 🟢 | Chính sách quyền riêng tư có cần câu về lưu trữ trên thiết bị? | Nhờ `legal-vn` xem nhanh khi viết story; không chặn. |
| Q12 | 🟢 | Thông báo đẩy về trạng thái đơn (iPhone chỉ có khi đã cài)? | Để đợt sau, cần quyết định riêng. |
| Q13 | 🟢 | Đo bao nhiêu khách đã cài? | Để sau; nếu làm thì đếm trong hệ thống, không gửi dịch vụ ngoài. |

## 11. Việc Lộc cần chuẩn bị (pháp lý/thương hiệu là việc của Lộc, IT soạn khung)

1. **Logo** dạng vuông, file gốc (SVG/AI/PDF) hoặc PNG **ít nhất 1024×1024** (tối thiểu 512×512), có bản nền trong
   suốt và bản trên nền màu. Phần hình chính nằm gọn trong **vòng tròn giữa ~80%** để Android cắt bo không mất chi tiết.
   Không chữ nhỏ (ở 48 px sẽ không đọc được).
2. **Duyệt tên** dưới biểu tượng (mặc định "Cá Về", tối đa ~12 ký tự để không bị cắt).
3. **Tên miền** (S-14) nếu muốn bật trên production đúng địa chỉ lâu dài (Q1).
4. (Tuỳ chọn) In **mã QR trỏ link Shop** dán tại vựa, túi hàng, tin Zalo, kèm câu "Quét để đặt — thêm Cá Về vào màn
   hình chính", để đúng mục tiêu "khách khỏi phải tìm link".
5. (Tuỳ chọn) 2–3 câu giới thiệu ngắn để hiện ở hộp cài trên Android.

## 12. Đề xuất bước tiếp

- Duy trả lời Q1–Q4 (🔴) và xác nhận mặc định 🟡.
- Tech Lead làm spike thanh toán trong app đã cài (§8.1) trên máy thật trước khi PO chốt tiêu chí nghiệm thu.
- Luồng ĐẦY ĐỦ: PO viết story → `ux-designer` (dải gợi ý, hướng dẫn iPhone, màn mất mạng) song song Tech Lead → FE.
  Không có việc BE.
