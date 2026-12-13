# Cài Shop Cá Về lên màn hình điện thoại — User stories

```mermaid
flowchart TD
  P["Tech Lead thử thật thanh toán trong app trên iPhone và Android"] --> S1["S1: Shop cài được, có tên và biểu tượng Cá Về"]
  S1 --> S2["S2: Mất mạng thì báo rõ, máy không giữ gì của đơn"]
  S1 --> S3["S3: Khách luôn nhận bản Shop mới, có cách gỡ khẩn"]
  S2 --> S4["S4: Android hiện gợi ý Cài app"]
  S3 --> S4
  S4 --> S5["S5: iPhone có hướng dẫn 3 bước"]
  S4 --> S6["S6: Trong Zalo, Facebook thì nhắc mở trình duyệt"]
  P --> S7["S7: Trả tiền xong trong app vẫn xem được đơn"]
  S2 --> S7
  S5 --> S8["S8: Ảnh sản phẩm mở nhanh hơn (nếu kịp)"]
  S6 --> D{"Duy duyệt story?"}
  S7 --> D
  S8 --> D
  D -- "duyệt" --> UAT["Làm và cho Duy thử trên staging"]
  UAT --> G{"Có tên miền thật và logo Lộc duyệt?"}
  G -- "chưa" --> W["Production chưa bật cài"]
  G -- "có" --> PRD["Bật cài trên production"]
```

> PO · 2026-12-12 · Nguồn: `01-analysis.md` (BA 2026-12-12, **ĐÃ DUYỆT**) · Trạng thái: **ĐÃ DUYỆT** (Duy 12/12, duyệt cả phần; chưa có 02b, Duy làm tiếp ở local)
>
> **Lưu ý cho Duy:** `01-analysis.md` chưa được anh duyệt. Điều phối viên cho viết trước để tiết kiệm một vòng; các câu
> 🔴 Q1–Q4 và 🟡 Q5–Q10 em lấy **phương án BA khuyên** làm giả định, đánh dấu **[giả định chờ Duy]** ở đúng chỗ dùng.
> Anh duyệt 01 khác giả định nào thì em sửa story tương ứng. S7 còn phụ thuộc kết quả thử thật (spike) của Tech Lead
> (01 §8.1): AC của S7 là **bản tạm**, chốt lại sau spike.

## Giả định đang dùng (chờ Duy)

| Câu | Giả định | Ảnh hưởng story |
|---|---|---|
| Q1 tên miền | Làm và UAT trên staging ngay; **production chỉ bật khả năng cài khi có tên miền thật** (cờ theo môi trường, mặc định production tắt) | S1-AC6, S4-AC8 |
| Q2 logo | Staging dùng biểu tượng tạm chữ "Cá Về" trắng trên nền `#0E3A73`; **production chỉ bật khi có logo Lộc duyệt** | S1-AC2, S1-AC6 |
| Q3 phạm vi | Chỉ Shop (`frontend/`); ERP không đổi | S1-AC7 |
| Q4 thanh toán | Chấp nhận V1 nếu sau khi trả tiền khách bị đưa về trình duyệt: trang đơn vẫn hiện rõ trạng thái và có câu nhắc quay lại app. Spike thấy dễ trả hai lần → dừng, quay lại Duy | S7 |
| Q5 ảnh | Lưu ảnh sản phẩm công khai, có giới hạn; không lưu danh mục/giá/tồn | S8 (Could) |
| Q6 thời điểm gợi ý | Hiện từ **lần mở Shop thứ 2** hoặc trên **trang đơn đã thanh toán xong**; "Để sau" ẩn **30 ngày** (tham số) | S4, S5, S6 |
| Q7 nhắc đổi trình duyệt | Có, một dòng nhắc + hướng dẫn ngắn; nhận không ra thì im lặng | S5-AC4, S6 |
| Q8 bản mới | Tự áp dụng ở lần mở sau, không hỏi khách | S3 |
| Q9 màu | Thanh trạng thái `#1F66D1`, màn mở app nền trắng + logo (UX chốt) | S1-AC3 |
| Q10 tên | Tên đầy đủ "Cá Về — Hải sản cấp đông", tên dưới biểu tượng "Cá Về", staging "Cá Về (thử)" | S1-AC2, S1-AC5 |

## Mục tiêu và thước đo

Khách đặt lại mà **không phải tìm link**: bấm biểu tượng "Cá Về" trên màn hình chính là vào Shop, mua và trả tiền như web.

Thước đo nghiệm thu (đo được trong đợt này):
- Trên staging, Chrome Android báo Shop **cài được** (Lighthouse/DevTools mục Installability không còn lỗi) và Safari
  iPhone thêm được vào màn hình chính, mở ra toàn màn hình.
- Đặt và trả một đơn SePay sandbox **từ app đã cài** trên 1 iPhone thật + 1 Android thật, thấy đúng trang đơn.
- 0 phản hồi API đơn/tra đơn/thanh toán nằm trong bộ nhớ đệm của app (kiểm bằng DevTools Cache Storage).

Đo số khách đã cài: **để sau** (Q13), không dùng dịch vụ ngoài.

## Phạm vi

**Trong:** Shop `frontend/` cài được từ link (tệp mô tả app, bộ biểu tượng, favicon, màu chủ đề, lớp chạy nền tối thiểu),
màn mất mạng, cập nhật bản mới + bản gỡ khẩn, gợi ý cài Android, hướng dẫn iPhone, nhắc mở trình duyệt khi ở Zalo/Facebook,
thanh toán trong app đã cài, cấu hình cache trên Firebase (`frontend/firebase.json`, `firebase.staging.json`).

**Ngoài:** app gốc, CH Play/App Store, TWA · thông báo đẩy · đặt hàng khi mất mạng · tài khoản khách · ERP cài được ·
đếm lượt cài bằng dịch vụ ngoài · in QR tại vựa (việc của Lộc) · **mọi thay đổi backend, DB, API** (đợt này không có
việc BE, không có contract API mới; FE gọi đúng API hiện hành).

## Definition of Done (chung, không lặp trong từng story)

- Lệnh kiểm chứng FE xanh: `cd frontend && npm ci && npx tsc --noEmit && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build`;
  e2e `general_rules` + `full_flow` vẫn xanh (không hồi quy luồng mua).
- QA report APPROVED; AC giao diện có Playwright hoặc ảnh 360 + 1280; AC chỉ kiểm được trên máy thật (iPhone, chế độ
  app đã cài, chuyển app ngân hàng) ghi rõ máy, phiên bản hệ điều hành, trình duyệt và có ảnh/quay màn hình.
- Không rò dữ liệu cá nhân (bất biến 9): bộ nhớ đệm, `localStorage`/`sessionStorage`, URL, log console không có tên, SĐT,
  địa chỉ; ảnh QA dùng dữ liệu giả.
- Không thêm bên thứ ba (không analytics, không dịch vụ đẩy, không CDN phông/biểu tượng ngoài).
- `python3 scripts/check_naming.py` sạch; tên tệp/khoá lưu máy tiếng Anh.
- Khi Duy duyệt: đề xuất ghi BR-BH-32…36 vào `doc/business-process-spec.md` §7.3 (không tự sửa).

---

## S1 — Shop cài được lên màn hình chính, mang tên và biểu tượng Cá Về · Must · FE

**Là** Khách, **tôi muốn** đặt Shop Cá Về thành một biểu tượng trên màn hình chính điện thoại ngay từ link, **để** lần sau
bấm là vào đặt hàng, không phải tìm link.

Bối cảnh: UC-1 bước 3–4, UC-1 2b, UC-2 bước 3, UC-4 bước 1. Shop là web tĩnh (Next `output: "export"`), hiện **không có
`frontend/public/`, không favicon**. App cài là **chính Shop web** (BR-BH-32), không chức năng riêng. Story này chỉ làm cho
"cài được qua menu trình duyệt"; nút gợi ý ở S4–S6. Lớp chạy nền ở story này **không lưu gì** (chuyển thẳng mạng); quy tắc
lưu ở S2.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| S1-AC1 | Staging, Chrome Android (hoặc Chrome máy tính giả lập điện thoại) | mở `/` qua HTTPS | Mục Installability của DevTools/Lighthouse **không còn lỗi**; tệp mô tả app có `start_url` là `/`, `scope` là `/`, `display` là `standalone`; lớp chạy nền đăng ký ở phạm vi `/` | BR-BH-32 |
| S1-AC2 | Staging | đọc tệp mô tả app và `<head>` trang `/` | Có biểu tượng 192×192, 512×512, bản 512×512 an toàn cắt viền (maskable), `apple-touch-icon` 180×180, favicon; trên staging là biểu tượng tạm chữ "Cá Về" trắng nền `#0E3A73` **[giả định chờ Duy Q2]**; không ảnh nào chứa chữ `cangca`, "Lộc" hay ô "LOGO" | BR-BH-36 |
| S1-AC3 | Trang `/` | đọc `<head>` | Có màu chủ đề `#1F66D1` **[giả định chờ Duy Q9]** và thẻ cho iPhone chạy toàn màn hình với tên "Cá Về"; tab trình duyệt máy tính hiện favicon | BR-BH-36 |
| S1-AC4 | Khách đã cài (Android thật và iPhone thật, staging) | bấm biểu tượng trên màn hình chính | Mở trang chủ Shop `/` **toàn màn hình, không thanh địa chỉ**; danh mục, giá, mức tồn giống hệt mở bằng trình duyệt cùng lúc | BR-BH-32, BR-BH-30 |
| S1-AC5 | Staging và production build | đọc tên app | Staging: tên dưới biểu tượng **"Cá Về (thử)"**; production: **"Cá Về"**, tên đầy đủ "Cá Về — Hải sản cấp đông" **[giả định chờ Duy Q10]**; tên dưới biểu tượng ≤ 12 ký tự | BR-BH-36 |
| S1-AC6 (môi trường) | Build production khi **chưa** bật cờ cho phép cài (mặc định) | mở `/` trên Chrome Android | Không có liên kết tệp mô tả app trong `<head>`, không đăng ký lớp chạy nền, Installability báo không cài được; Shop mua bình thường. Bật cờ rồi build lại thì AC1 đạt. Cờ đọc từ biến môi trường lúc build, không hard-code **[giả định chờ Duy Q1, Q2]** | BR-BH-36 |
| S1-AC7 (không mở rộng) | App đã cài | kiểm toàn bộ trang | Không có màn đăng nhập, không chức năng nào khác web; `erp-console` build không có tệp mô tả app hay lớp chạy nền | BR-BH-32 |
| S1-AC8 (lỗi) | Trình duyệt không hỗ trợ lớp chạy nền hoặc chế độ ẩn danh | mở Shop | Không lỗi console do đăng ký thất bại (bắt lỗi im lặng), xem hàng, đặt, trả tiền như cũ | BR-BH-32 |
| S1-AC9 (SEO) | Staging | mở `/`, `/blog/`, `/shop/item/?…` bằng yêu cầu không có lớp chạy nền (curl) | HTML trả về như trước khi có tính năng; staging vẫn có `X-Robots-Tag: noindex` | |

Ghi chú cho dev: cờ môi trường và tên tệp do Tech Lead chốt trong 02b. Biểu tượng tạm do UX/FE dựng từ màu `DESIGN.md`,
thay bằng logo Lộc chỉ là thay tệp ảnh.

---

## S2 — Mất mạng thì báo rõ, và máy không giữ gì của đơn · Must · FE

**Là** Khách, **tôi muốn** khi mất mạng app báo rõ và cho thử lại, không hiện giá cũ, **để** không đặt nhầm theo giá/tồn
đã cũ; và điện thoại dùng chung trong nhà không lộ đơn của tôi.

Bối cảnh: UC-4 E1, E2; 01 §8.2, §8.4. Màn mất mạng tái dùng thiết kế `A6-Offline` (ErrorState). BR-BH-33 là danh sách
"chỉ được giữ": vỏ trang, chữ giao diện, phông, biểu tượng, màn mất mạng. Mọi thứ khác đi thẳng mạng.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| S2-AC1 | App đã mở ít nhất một lần có mạng | tắt mạng, mở lại app (hoặc mở trang bất kỳ) | Hiện màn "Bạn đang không có mạng" theo A6-Offline có nút "Thử lại"; **không hiện** tên hàng, giá, mức tồn, ảnh danh mục từ lần trước | BR-BH-33, BR-BH-23, BR-BH-30 |
| S2-AC2 | Đang ở màn mất mạng | bật mạng lại, bấm "Thử lại" | Tải lại đúng trang đang mở với dữ liệu mới từ server | BR-BH-33 |
| S2-AC3 (dữ liệu cá nhân) | Khách đặt một đơn (dữ liệu giả), mở trang đơn, tra đơn bằng mã + SĐT, nhập mã giảm giá, gõ gợi ý địa chỉ | mở DevTools > Cache Storage | Không có mục nào là phản hồi API (`/api/…`) hay trang đơn kèm mã đơn; chỉ có tệp nằm trong danh sách được giữ của BR-BH-33 | BR-BH-33, bất biến 9 |
| S2-AC4 (dữ liệu cá nhân) | Sau AC3, tắt mạng | mở lại app, vào `/shop/orders/` và `/shop/checkout/` | Chỉ thấy màn mất mạng; **không thấy** mã đơn, trạng thái đơn, tên, SĐT, địa chỉ nào | BR-BH-33, bất biến 9 |
| S2-AC5 (lỗi) | Đang ở checkout, đã điền form | mất mạng rồi bấm đặt hàng | Hiện Dialog lỗi mạng hiện có (C4-NetworkError); đơn **không** được xếp hàng tự gửi khi có mạng lại; có mạng lại khách bấm lại mới tạo đơn, mã chống đặt trùng hiện có vẫn chặn tạo đơn đôi | BR-BH-33 |
| S2-AC6 | `localStorage`, `sessionStorage` sau khi có tính năng | so với trước tính năng | Không thêm khoá nào chứa tên, SĐT, địa chỉ; khoá mới (nếu có) chỉ là cờ kỹ thuật tên tiếng Anh | BR-BH-34, bất biến 9 |
| S2-AC7 (không ngoài) | Mọi trang | xem tab Network khi tải app lần đầu và lần sau | Không có yêu cầu nào tới tên miền ngoài Shop và API (không analytics, không CDN mới) | bất biến 9 |

Ghi chú cho dev: lệnh API đơn, tra đơn, thanh toán, mã giảm giá, gợi ý địa chỉ phải đi thẳng mạng kể cả khi lỗi
(không trả bản lưu). Tech Lead chốt chiến lược lưu (chỉ danh sách cho phép, không "lưu tất rồi loại trừ").

---

## S3 — Khách đã cài luôn nhận bản Shop mới, và Cá Về có cách gỡ khẩn · Must · FE

**Là** Khách đã cài, **tôi muốn** luôn dùng bản Shop mới nhất mà không phải gỡ cài lại, **để** không đặt hàng trên giao diện
cũ bị lỗi hay giá/khuyến mãi cũ. **Là** Chủ (qua đội IT), **tôi muốn** có cách tắt lớp chạy nền trên mọi máy khi nó hỏng,
**để** khách không kẹt trang trắng.

Bối cảnh: UC-5; 01 §8.3. Firebase hiện chỉ đặt cache cho `/_next/static/**`. Tự áp dụng bản mới ở lần mở sau, không hỏi
**[giả định chờ Duy Q8]**.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| S3-AC1 | Staging đã deploy | gọi HEAD tệp lớp chạy nền và tệp mô tả app | Header cache **không cho trình duyệt giữ lâu** (`Cache-Control: no-cache` hoặc `max-age=0`); cấu hình có trong cả `firebase.json` và `firebase.staging.json` | BR-BH-35 |
| S3-AC2 | Khách đã cài bản A, đang đóng app | deploy bản B (khác chữ nhìn thấy được), khách mở app **2 lần** | Muộn nhất **lần mở thứ 2** sau deploy thấy bản B, không gỡ cài, không xoá dữ liệu trình duyệt | BR-BH-35 |
| S3-AC3 | Bản B ra đời khi khách đang ở checkout hoặc trang đơn chờ thanh toán | — | App **không tự tải lại** giữa lúc đó; form và trang đơn giữ nguyên | BR-BH-35 |
| S3-AC4 (gỡ khẩn) | Khách đã cài, có lớp chạy nền bản A | Cá Về phát hành **bản gỡ** (quy trình ghi trong runbook) | Muộn nhất lần mở thứ 2: lớp chạy nền bị huỷ đăng ký, bộ nhớ đệm của app bị xoá, Shop chạy như web thường, khách không thao tác gì | BR-BH-35 |
| S3-AC5 (lỗi) | Khách đang dùng bản A, bản B gọi API khác | khách mở app lần đầu sau deploy, chưa sang bản B | Mọi lệnh API vẫn đi mạng (S2), không có lỗi do tệp JS cũ không còn trên server (trang vẫn tải, hoặc tải lại sang bản B) | BR-BH-35 |
| S3-AC6 (tài liệu) | — | đọc runbook | Có mục "gỡ khẩn lớp chạy nền Shop" (ở `doc/ops/` hoặc `03-dev-notes.md`) với lệnh deploy cụ thể và cách kiểm đã gỡ | BR-BH-35 |

---

## S4 — Khách Android thấy gợi ý "Cài app Cá Về" đúng lúc, không bị làm phiền · Must · FE

**Là** Khách dùng Chrome Android, **tôi muốn** thấy một dải nhỏ mời cài app Cá Về kèm nút "Cài" và "Để sau", **để** biết là
cài được mà không bị chắn khi đang mua.

Bối cảnh: UC-1 bước 2–4, 2a, 3a, E1, E2; BR-BH-34. Thời điểm: từ **lần mở Shop thứ 2**, hoặc trên **trang đơn đã thanh
toán xong**; "Để sau" ẩn **30 ngày**, tham số cấu hình được **[giả định chờ Duy Q6]**. Thiết kế dải gợi ý: `ux-designer` (02a).

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| S4-AC1 | Chrome Android, chưa cài, chưa tắt gợi ý, đây là lần mở thứ 2 | vào `/` | Hiện dải "Thêm Cá Về vào màn hình chính để lần sau đặt nhanh" có nút "Cài" và "Để sau"; dải **không che** nút thêm giỏ/mua, không là hộp bật giữa màn; 360 px không cuộn ngang | BR-BH-34 |
| S4-AC2 | Lần mở **đầu tiên** | vào `/` | Không hiện dải gợi ý | BR-BH-34 |
| S4-AC3 | Đơn đã thanh toán xong | khách ở trang đơn `/shop/orders/` | Hiện dải gợi ý (kể cả lần mở đầu tiên) | BR-BH-34 |
| S4-AC4 | Dải đang hiện | bấm "Cài" rồi đồng ý ở hộp hệ điều hành | Biểu tượng "Cá Về" lên màn hình chính; dải biến mất và **không hiện lại** trên trình duyệt đó | BR-BH-32, BR-BH-34 |
| S4-AC5 (thay thế) | Dải đang hiện | bấm "Để sau", **hoặc** bấm "Cài" rồi huỷ ở hộp hệ điều hành | Dải ẩn; không hiện lại trong **30 ngày** (giả lập đồng hồ: ngày 29 không hiện, ngày 31 hiện lại); máy chỉ lưu cờ + ngày, không gửi server | BR-BH-34 |
| S4-AC6 (nơi cấm) | Đủ điều kiện hiện gợi ý | vào `/shop/cart/`, `/shop/checkout/`, trang đơn **đang chờ thanh toán** | Không hiện dải gợi ý | BR-BH-34 |
| S4-AC7 (ngoại lệ) | Đang mở trong app đã cài (toàn màn hình), **hoặc** trình duyệt không hỗ trợ cài (không có sự kiện cài), **hoặc** máy tính | mở mọi trang | Không bao giờ hiện dải "Cài"; mua bình thường | BR-BH-34 |
| S4-AC8 (môi trường) | Build production chưa bật cờ cài (S1-AC6) | mở Shop trên Chrome Android lần thứ 2 | Không hiện dải gợi ý | BR-BH-34, BR-BH-36 |
| S4-AC9 (dữ liệu cá nhân) | Sau khi bấm "Để sau" | xem `localStorage`/`sessionStorage`, tab Network | Chỉ có cờ kỹ thuật (đã tắt, ngày, số lần mở); không yêu cầu mạng nào phát sinh từ dải gợi ý | BR-BH-34, bất biến 9 |

---

## S5 — Khách iPhone có hướng dẫn 3 bước thêm vào màn hình chính · Must · FE

**Là** Khách dùng iPhone, **tôi muốn** được chỉ cách thêm Cá Về vào màn hình chính bằng Safari, **để** cài được dù iPhone
không có nút cài tự động.

Bối cảnh: UC-2; BR-BH-32, BR-BH-34. Cùng luật thời điểm, nơi cấm, 30 ngày như S4. Lý do Must: khách vựa dùng iPhone nhiều,
bỏ iPhone thì yêu cầu của Lộc chỉ đạt một nửa.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| S5-AC1 | Safari iPhone, chưa mở từ biểu tượng, đủ điều kiện gợi ý (luật S4-AC1…AC3) | vào `/` | Hiện dải "Thêm Cá Về vào màn hình chính" có nút "Xem cách" và "Để sau" | BR-BH-34 |
| S5-AC2 | Dải đang hiện | bấm "Xem cách" | Hiện hướng dẫn 3 bước có hình: bấm nút Chia sẻ → chọn "Thêm vào MH chính" → bấm "Thêm"; có nút "Đã thêm" và nút đóng; vừa màn 360 px, đóng được bằng phím/nút, có nhãn cho trình đọc màn hình | BR-BH-32 |
| S5-AC3 | Hướng dẫn đang mở | bấm "Đã thêm" hoặc "Để sau" | Ẩn gợi ý 30 ngày như S4-AC5 | BR-BH-34 |
| S5-AC4 (ngoại lệ) | iPhone mở bằng Chrome hoặc trình duyệt khác Safari | đủ điều kiện gợi ý | Hiện một dòng "Mở bằng Safari để thêm Cá Về vào màn hình chính" thay cho hướng dẫn 3 bước (trừ khi trình duyệt đó hỗ trợ thêm vào màn hình chính và có hướng dẫn riêng) **[giả định chờ Duy Q7]** | BR-BH-34 |
| S5-AC5 (ngoại lệ) | Đã mở Shop **từ biểu tượng** trên iPhone | mở mọi trang | Không bao giờ hiện gợi ý | BR-BH-34 |
| S5-AC6 (máy thật) | iPhone thật, staging | làm theo hướng dẫn | Biểu tượng "Cá Về (thử)" xuất hiện, mở toàn màn hình. Giỏ đang có trong Safari **không** tự sang app: đây là hành vi đúng, không phải lỗi (BR-BH-32) | BR-BH-32 |
| S5-AC7 (nơi cấm) | Đủ điều kiện gợi ý | ở giỏ, checkout, trang đơn chờ thanh toán | Không hiện dải hay hướng dẫn | BR-BH-34 |

---

## S6 — Khách mở link trong Zalo, Facebook được nhắc mở bằng trình duyệt để cài · Should · FE

**Là** Khách bấm link Shop trong Zalo/Messenger/Facebook, **tôi muốn** được nhắc mở bằng trình duyệt nếu muốn cài, **để**
biết vì sao không thấy nút cài, mà vẫn đặt được ngay trong Zalo.

Bối cảnh: UC-3; Q7. Should vì kênh Zalo là kênh chính của vựa (PA) nhưng thiếu nó khách vẫn mua được; nếu thiếu thời gian
thì lùi sau S1–S5, S7.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| S6-AC1 | Mở trong trình duyệt nhúng nhận ra được (Zalo, Facebook, Messenger; nhận theo chuỗi trình duyệt, danh sách trong 02b) và đủ điều kiện gợi ý | vào `/` | Hiện một dòng "Mở bằng trình duyệt để thêm Cá Về vào màn hình chính" kèm hướng dẫn ngắn (bấm ••• → Mở bằng trình duyệt); **không** hiện nút "Cài" | BR-BH-34 |
| S6-AC2 (ngoại lệ) | Chuỗi trình duyệt không nhận ra | vào `/` | Không hiện dòng nhắc nào (thà thiếu còn hơn sai), mua bình thường | BR-BH-34 |
| S6-AC3 | Dòng nhắc đang hiện | bấm "Để sau" | Ẩn 30 ngày như S4-AC5 | BR-BH-34 |
| S6-AC4 (không chặn mua) | Trong Zalo | thêm giỏ, đặt, thanh toán | Luồng mua như hiện nay; dòng nhắc không hiện ở giỏ/checkout/trang đơn chờ thanh toán | BR-BH-34 |

Test: Playwright giả chuỗi trình duyệt Zalo, Facebook, một chuỗi lạ; QA mở thật trong Zalo một lần.

---

## S7 — Trả tiền trong app đã cài xong vẫn xem được đơn, không trả hai lần · Must · FE

**Là** Khách đặt hàng từ app đã cài, **tôi muốn** sau khi trả tiền ở cổng thì thấy ngay đơn đã nhận hay đang kiểm tra, **để**
yên tâm và không trả lần hai.

Bối cảnh: UC-4 bước 4–5, 5a, 5b, E3; BR-TT-13, BR-TT-19; 01 §8.1 (rủi ro lớn nhất). Thanh toán hiện gửi form sang trang cổng
khác địa chỉ (`features/checkout/gateway.ts`). Khi cổng đưa về, khách có thể ở trình duyệt thay vì app, và trên iPhone mất mã
tra đơn trong `sessionStorage`. **[giả định chờ Duy Q4]**: chấp nhận V1 nếu trang đơn hiện rõ trạng thái và có câu nhắc quay
lại app. **AC dưới đây là bản tạm, chốt lại sau spike của Tech Lead**; spike thấy khách dễ trả hai lần thì dừng story, báo Duy.

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| S7-AC1 | App đã cài trên Android thật, staging, SePay sandbox | đặt đơn, bấm thanh toán, trả xong | Cổng mở được (trong app hoặc khung trình duyệt), sau khi trả khách tới trang đơn `/shop/orders/` có trạng thái "đã nhận tiền" hoặc "đang kiểm tra" do Shop tự kiểm lại, không cần bấm gì | BR-TT-13, BR-TT-19 |
| S7-AC2 | Như AC1 trên **iPhone thật** | như AC1 | Như AC1; nếu khách được đưa về Safari thay vì app thì trang đơn vẫn hiện đúng trạng thái khi còn mã tra đơn | BR-TT-19 |
| S7-AC3 (thay thế 5a) | Khách tới trang đơn ở **trình duyệt khác bộ nhớ app** (không có mã tra đơn) | trang đơn mở | Hiện ô tra đơn bằng **mã đơn + SĐT** như tra đơn thường (URD §6), có câu nhắc "Bạn có thể quay lại app Cá Về"; không lộ tên, SĐT, địa chỉ khi chưa tra đúng | BR-TT-19, bất biến 9 |
| S7-AC4 (thay thế 5b) | Khách đang ở trang đơn chờ tiền trong app, chuyển sang app ngân hàng quét QR rồi quay lại, app bị hệ điều hành tải lại | quay lại app | Trang đơn tự dựng lại trạng thái từ mã tra đơn còn trong phiên, không phải đặt lại, **không tạo đơn mới** | BR-TT-19 |
| S7-AC5 (lỗi, không trả đôi) | Cổng báo về chậm, trang đơn đang "đang kiểm tra" | khách mở lại app từ biểu tượng | Không có nút nào dẫn khách tạo đơn mới cho cùng giỏ khi đơn trước đang chờ kiểm tra mà không có cảnh báo; nút thanh toán lại (nếu luồng hiện hành có) chỉ mở lại đúng đơn cũ | BR-TT-13, BR-TT-19 |
| S7-AC6 (hết giờ) | Khách rời app quá thời gian giữ chỗ | quay lại trang đơn | Đơn hiện đã huỷ do hết giờ như trên web; không có hành vi mới | BR-BH-05 |
| S7-AC7 (dữ liệu cá nhân) | Sau AC1–AC4 | kiểm Cache Storage, URL, console | Không có phản hồi thanh toán/trang đơn trong bộ nhớ đệm; URL trả về từ cổng không chứa SĐT, tên, địa chỉ; console không in dữ liệu khách | BR-BH-33, bất biến 9 |

Kiểm: AC1–AC5 bắt buộc **máy thật** (1 iPhone + 1 Android, ghi phiên bản), quay màn hình; Playwright chỉ phủ phần giả lập
được (chế độ standalone, mất mã tra đơn).

---

## S8 — Ảnh sản phẩm mở nhanh hơn trong app · Could · FE

**Là** Khách hay quay lại, **tôi muốn** ảnh sản phẩm hiện nhanh, **để** lướt hàng đỡ chờ trên mạng yếu.

Bối cảnh: Q5 **[giả định chờ Duy Q5]**. Could vì không phải yêu cầu gốc của Lộc; bỏ được mà không mất giá trị chính.
Ngưỡng giả định: tối đa **100 ảnh**, xoá ảnh cũ hơn **7 ngày** (Tech Lead chỉnh trong 02b).

| Mã | Given | When | Then | BR |
|---|---|---|---|---|
| S8-AC1 | Đã xem trang có ảnh sản phẩm | mở lại có mạng | Ảnh đã xem lấy từ bộ nhớ đệm của app (DevTools báo từ lớp chạy nền) | BR-BH-33 |
| S8-AC2 (giới hạn) | Đã xem hơn 100 ảnh hoặc ảnh lưu quá 7 ngày | kiểm Cache Storage | Số ảnh ≤ 100, không ảnh nào quá 7 ngày | BR-BH-33 |
| S8-AC3 (không lộ giá/tồn) | Mất mạng | mở app | Vẫn chỉ màn mất mạng (S2-AC1); ảnh lưu không được dùng để dựng danh mục, giá hay tồn | BR-BH-33, BR-BH-23 |
| S8-AC4 (phạm vi) | — | kiểm Cache Storage | Chỉ ảnh từ đường ảnh công khai của Shop; không ảnh nào từ API đơn hay ERP | BR-BH-33 |

---

## Thứ tự làm đề xuất

1. **Spike thanh toán** (Tech Lead, trước khi Duy chốt S7; không phải story): thử SePay sandbox trên iPhone + Android
   thật ở chế độ app đã cài. Kết quả đưa vào 02b và em chốt lại AC S7.
2. **S1** (nền: cài được, biểu tượng, cờ môi trường).
3. **S2 ∥ S3** (cùng lớp chạy nền, nên một dev FE làm liền, S2 trước S3 nếu một người).
4. **S4** → **S5** (dùng chung bộ nhớ cờ + luật thời điểm) → **S6**.
5. **S7** sau spike và S2.
6. **S8** nếu còn thời gian.

Không có việc BE; không cần chạy song song BE ∥ FE. `ux-designer` vẽ dải gợi ý, hướng dẫn iPhone, dòng nhắc Zalo, màn mở
app, màn mất mạng song song với Tech Lead; FE làm S1–S3 trước trong lúc chờ thiết kế.

## Rủi ro và phụ thuộc

- `01-analysis.md` chưa duyệt; mọi chỗ **[giả định chờ Duy]** có thể đổi.
- S7 phụ thuộc spike; nếu khách dễ trả hai lần, dừng và quay lại Duy.
- Production phụ thuộc **tên miền thật** (Q1) và **logo Lộc** (Q2): đợt này có thể xong và UAT trên staging nhưng
  production để cờ tắt.
- Kiểm iPhone cần máy thật; QA phải có iPhone (Safari) và Android (Chrome) có thể cài app từ staging.
- Chính sách quyền riêng tư: nhờ `legal-vn` xem nhanh câu về lưu trữ trên thiết bị (Q11), không chặn.

## Để sau

- Thông báo đẩy trạng thái đơn (Q12).
- Đếm số khách đã cài trong hệ thống, không qua dịch vụ ngoài (Q13).
- ERP cài được cho nhân viên (Q3), đợt riêng.
- Hỏi khách "Có bản mới, tải lại" thay vì tự áp dụng (Q8 phương án khác).
