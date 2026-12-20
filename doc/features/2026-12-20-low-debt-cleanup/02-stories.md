# Trả nợ Low đợt 20/12 (luồng NHANH)

```mermaid
flowchart TD
  A["Nợ Low sau QA đợt 20/12"] --> B["Ba dev Gemini sửa song song"]
  B --> C["Điều phối chạy lại kiểm chứng"]
  C --> D{"QA kiểm đạt?"}
  D -- "chưa" --> B
  D -- "đạt" --> E["Gộp main, lên staging"]
  E --> F{"QA tổng đạt?"}
  F -- "đạt" --> G["Lên production (Duy 20/12: nợ gì làm hết)"]
```

Trạng thái: **ĐÃ DUYỆT** (Duy 20/12: "nợ gì làm hết đi e"). Nguồn nợ: `doc/features/2026-12-20-shop-install-topbar/04-qa-report.md`
(L1, L3), `doc/features/2026-12-20-erp-simple-menu/04-qa-report.md` (B1), `doc/features/2026-12-20-checkout-remember-customer/04-qa-report.md`
(quan sát 1 vòng 2, Low 2 và 4 mục kiểm giao diện). Không đổi quy tắc nghiệp vụ, không đổi backend.

| Mã | Nợ | Tiêu chí |
|---|---|---|
| LD-1-AC1 | IT L1 | Trên điện thoại, ở trang sẽ hiện thanh cài app (`/`, `/shop/`, `/about/`…), giữ JS chậm 1,5 giây: vị trí đầu header từ lúc vẽ đầu tiên tới sau khi JS chạy lệch không quá 1 px (chỗ của thanh được chừa sẵn trước khi JS chạy). |
| LD-1-AC2 | IT L1 | Khi thanh không hiện (máy tính, đã bấm X trong 7 ngày, `/shop/cart/`, `/shop/checkout/`, mở trong app đã cài): không có khoảng trống phía trên header ở bất kỳ thời điểm nào. |
| LD-1-AC3 | IT L1 | Bấm X: thanh biến mất cùng chỗ chừa, các luật IT-1 giữ nguyên (e2e `install_app` xanh). |
| LD-2-AC1 | IT L3 | Từ `/shop/` bấm "Cài" sang `/install-app/`, bấm nút quay lại → về `/shop/`. Áp cho mọi header phụ: đã đi trong Shop thì quay lại trang trước. |
| LD-2-AC2 | IT L3 | Mở thẳng `/install-app/` (link chia sẻ, tab mới) rồi bấm quay lại → về trang dự phòng như cũ (`/`), không rời Shop. |
| LD-3-AC1 | EM B1 | Bật giao diện AI (`NEXT_PUBLIC_AI_FEATURES=1`), mục `ai-settings` không nằm trong `ACTIVE_NAV_KEYS` → menu avatar và trang Tài khoản không có "AI của tôi". Gõ thẳng URL vẫn mở được như trước (`canView` không đổi). |
| LD-3-AC2 | EM B1 | Có test `npm test` cho cả hai chỗ (bật/tắt AI). |
| LD-4-AC1 | RC quan sát 1 | Form đang điền sẵn người A và khách **chưa sửa** ô nào sau khi điền; gõ đủ một SĐT không có trong bản lưu → xoá tên, địa chỉ, số nhà đã điền từ A, ẩn banner "Đã điền thông tin lần trước", ô nhớ về chưa tick (trừ khi khách tự tick sau đó). |
| LD-4-AC2 | RC quan sát 1 | Khách đã sửa bất kỳ ô nào sau khi điền sẵn → gõ SĐT lạ vẫn giữ nội dung đang gõ (hành vi bản sửa B1 giữ nguyên). Gõ SĐT của người đã lưu khác (B) → điền B như cũ. |
| LD-4-AC3 | RC quan sát 1 | Có test thuần trong `test-saved-recipients.mjs` và ca e2e trong `shop_saved_recipients.py`; chỉ dữ liệu giả. |
| LD-5-AC1 | RC Low 2 | Ô nhớ có `aria-describedby` trỏ tới câu gợi ý (kể cả khi không có lỗi), các ô tick khác không đổi hành vi. |
| LD-5-AC2 | RC Low 4 | Ở 360 px: dòng banner không để dấu `·` treo cuối dòng; toast xoá không che nút "Đặt hàng" (ảnh 360 + 1280). |
| LD-6-AC1 | Duy 20/12 "ko phải cài đặt à" | Nút trên thanh cài app ghi **"Cài đặt"** thay cho "Cài" (mọi biến thể: có sự kiện cài và mở `/install-app/`). Ở 320, 360 và 1280 px chữ không xuống dòng, thanh vẫn một hàng, không cuộn ngang, chiều cao thanh không đổi (chỗ chừa LD-1 vẫn khớp). |
| LD-6-AC2 | như trên | Câu hướng dẫn ở `/install-app/` nhắc đúng tên nút "Cài đặt"; e2e và test cập nhật theo nhãn mới. |
| LD-7-AC1 | Duy 20/12 "2 bản hướng dẫn cho iphone và android, chủ yếu safari và chrome" | Màn `/install-app/` có **2 thẻ chọn: "iPhone (Safari)" và "Android (Chrome)"**, đều luôn xem được. Mở sẵn thẻ đúng máy: iPhone/iPad → iPhone, Android → Android, máy tính hoặc máy lạ → iPhone. Bấm thẻ đổi nội dung tại chỗ, không tải lại trang; bàn phím và trình đọc màn hình dùng được (vai trò tab, `aria-selected`). |
| LD-7-AC2 | như trên | Thẻ iPhone: các bước Safari (nút Chia sẻ → "Thêm vào MH chính" → "Thêm") có hình minh hoạ như hiện nay, kèm một dòng cho Chrome trên iPhone (cũng qua nút Chia sẻ). Thẻ Android: các bước Chrome (menu ⋮ → "Cài đặt ứng dụng" hoặc "Thêm vào màn hình chính" → "Cài đặt"), có hình minh hoạ cùng kiểu; Android có sự kiện cài thì giữ nút "Cài đặt" một chạm ở đầu thẻ. |
| LD-7-AC3 | như trên | Mở trong Zalo/Facebook/Messenger: vẫn hiện trước tiên lời nhắc mở bằng Safari/Chrome (như hiện nay), 2 thẻ nằm bên dưới. Đã ở trong app đã cài và cờ PWA tắt: giữ như cũ. 320/360/1280 px không cuộn ngang, 0 lỗi console; e2e `install_app` cập nhật. |

Ngoài phạm vi (ghi lại): quan sát RC 2 (quay về SĐT A không điền lại, là chủ đích của bản sửa B1), RC 3 (hai tab), RC 4 (mã địa giới đi lên
máy chủ khi mở form, không chứa dữ liệu cá nhân); G1 cờ `privacy_consent_required` (production và staging đang `false`, là cấu hình, hỏi Duy);
G2 thông tin người bán staging (dữ liệu của Lộc).
