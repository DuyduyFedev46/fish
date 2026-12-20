# Nhớ thông tin người nhận trên máy khách, lần sau điền sẵn — tiêu chí (luồng NHANH, có soát pháp lý)

```mermaid
flowchart TD
  A["Khách đặt đơn, tick Nhớ cho lần sau"] --> B["Tên, SĐT, địa chỉ lưu ngay trên điện thoại khách"]
  B --> C["Lần sau mở trang đặt hàng"]
  C --> D["Tự điền người nhận gần nhất"]
  C --> E{"Khách gõ SĐT khác?"}
  E -- "SĐT đã lưu trên máy" --> F["Điền tên và địa chỉ của SĐT đó"]
  E -- "SĐT mới" --> G["Khách tự gõ như thường"]
  D --> X["Nút Xoá thông tin đã lưu"]
  F --> X
```

> Claude Opus (điều phối) · 2026-12-20 · Luồng **NHANH** (chỉ FE Shop) + `legal-vn` soát · Trạng thái: **ĐÃ DUYỆT hướng** (Duy chọn
> "Nhớ trên máy khách" 20/12), memo pháp lý `05-phap-ly.md` ĐẠT kèm điều kiện (đã đưa vào AC1, AC2, AC11). Quyết định: `doc/decisions.md` mục 2026-12-20.

## Duy chốt 20/12

- Duy muốn: khách đã đặt trước đó, gõ SĐT là tên và địa chỉ tự điền.
- **Không** tra theo SĐT trên máy chủ: ai biết SĐT người khác sẽ xem được tên, địa chỉ nhà họ (bất biến 9, lỗi Critical).
- Làm bằng cách **nhớ trên chính điện thoại/trình duyệt của khách**: không API mới, không gửi server, đổi máy thì gõ lại.
- Đây là ngoại lệ có chủ đích cho luật "không lưu tên, SĐT, địa chỉ trên máy" ở `CheckoutScreen.tsx` dòng 3–5 và
  shop-install-app S2-AC6: chỉ đúng một khoá, chỉ khi khách đồng ý, xoá được.

## RC-1 — Nhớ và điền sẵn người nhận · Must · FE

| Mã | Given | When | Then |
|---|---|---|---|
| RC-1-AC1 | Form đặt hàng | xem dưới khối người nhận | Có ô tick "Nhớ thông tin người nhận trên máy này cho lần đặt sau" kèm một dòng giải thích ngắn (chỉ lưu trên máy này, không gửi đi, xoá được). Mặc định **chưa tick**. Ô **tách riêng** với ô đồng ý chính sách đặt hàng; không tick vẫn đặt được, không báo lỗi (memo `05-phap-ly.md` §2) |
| RC-1-AC2 | Đã tick, điền tên, SĐT, địa chỉ (dữ liệu giả) | tạo đơn **thành công** (máy chủ trả mã đơn) | Lưu người nhận vào **một khoá** `localStorage` tên tiếng Anh (vd `shop_saved_recipients_v1`): tên, SĐT chuẩn hoá, kiểu địa chỉ, mã tỉnh/quận/phường, số nhà-tên đường, ngày lưu, phiên bản câu đồng ý (`consentVersion`; khác phiên bản hiện tại thì bỏ bản lưu). **Không** lưu mã đơn, giỏ, mã giảm giá, toạ độ, ghi chú. Đơn lỗi hoặc hết hàng: không lưu |
| RC-1-AC3 | Đã lưu ít nhất một người nhận | mở lại `/shop/checkout/` | Tự điền người nhận **dùng gần nhất** vào tên, SĐT, địa chỉ (gồm cả ô chọn tỉnh/phường); ô tick đang tick; có banner nhỏ "Đã điền thông tin lần trước · Xoá thông tin đã lưu" |
| RC-1-AC4 | Đã lưu 2 người nhận khác SĐT (vd nhà và chỗ làm) | xoá ô SĐT rồi gõ đủ SĐT của người thứ hai | Tên và địa chỉ đổi sang của người thứ hai. Chỉ khớp khi gõ **đủ** số (sau chuẩn hoá), không gợi ý theo vài số đầu |
| RC-1-AC5 | Đã tự điền | khách sửa tên/địa chỉ rồi đặt thành công | Bản lưu của SĐT đó được cập nhật theo bản mới; lưu tối đa **3** người nhận, quá thì bỏ người dùng lâu nhất |
| RC-1-AC6 | Có dữ liệu đã lưu | bấm "Xoá thông tin đã lưu" | Khoá bị xoá ngay, form trở về trống, ô tick bỏ tick; Toast "Đã xoá thông tin đã lưu trên máy này" |
| RC-1-AC7 (bỏ tick) | Đang có dữ liệu đã lưu | bỏ tick rồi đặt thành công | Xoá bản lưu của SĐT đó (khách không muốn nhớ nữa) |
| RC-1-AC8 (ngoại lệ) | Trình duyệt ẩn danh, `localStorage` bị chặn, hoặc dữ liệu lưu hỏng/sai định dạng | mở form, đặt đơn | Không lỗi console, không vỡ form; dữ liệu hỏng bị bỏ qua và xoá; mã phường không còn trong danh mục thì chỉ điền tên, SĐT, số nhà |
| RC-1-AC9 (không rò) | Sau AC2 | xem tab Network, URL, console, `sessionStorage`, Cache Storage | Không yêu cầu mạng mới nào chở dữ liệu đã lưu; không có trên URL, console; không vào Cache Storage của lớp chạy nền (S2) |
| RC-1-AC10 (máy dùng chung) | Đã lưu | mở trang chủ, giỏ, tra đơn | Thông tin đã lưu **chỉ** hiện ở form đặt hàng, không hiện ở chỗ khác (header, giỏ, trang đơn) |
| RC-1-AC11 (chính sách, **chặn production**) | — | đọc trang Quyền riêng tư | Mục 5 không còn câu "không chứa họ tên, SĐT, địa chỉ"; có đoạn nhớ thông tin trên máy khách và câu cam kết khi đặt hộ, theo `05-phap-ly.md` §4. Duy duyệt câu chữ (**đã duyệt 20/12**); nạp CMS trước khi RC-1 lên production |

## Definition of Done

- Test hàm thuần cho đọc/ghi/khớp SĐT/giới hạn 3/dữ liệu hỏng; test e2e luồng đặt 2 lần (dữ liệu giả).
- Ảnh 360 px + 1280 px: form có banner điền sẵn, sau khi xoá.
- `npm ci && npx tsc --noEmit && npm run build` sạch; e2e `full_flow` xanh.
- Opus tự soát diff (dữ liệu cá nhân) trước QA.
