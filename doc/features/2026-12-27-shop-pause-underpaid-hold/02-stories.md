# Tạm ngưng nhận đơn và giữ đơn chuyển thiếu — User stories

```mermaid
flowchart TD
  A["Có chuyện: thanh toán hỏng, hệ thống lỗi"] --> B{"Chủ hoặc Quản lý bấm tạm ngưng?"}
  B -- "bấm" --> C["Khách vẫn xem hàng, chưa đặt đơn mới được"]
  C --> D["Sửa xong, bấm mở lại"]
  B -- "chưa" --> E["Bán bình thường"]
  F["Khách chuyển thiếu tiền"] --> G["Hết 30 phút giữ hàng"]
  G --> H["Đơn KHÔNG tự huỷ, nằm chờ Lộc"]
  H --> I{"Lộc xử lý"}
  I -- "khách bù đủ" --> J["Xác nhận đủ tiền, đơn đi tiếp"]
  I -- "khách không bù" --> K["Huỷ đơn, lập phiếu hoàn tiền"]
```

> Điều phối · 2026-12-27 · Trạng thái: **ĐÃ DUYỆT** 27/12/2026 · Luồng: ĐẦY ĐỦ (bỏ BA vì đã phân tích ở kho nhà máy osin)

Nguồn: bản phân tích và story "Đội trực cho Cá Về" của nhà máy osin, Duy duyệt 27/12 ("làm theo đề xuất"):
- **Q1:** làm nút tạm ngưng nhận đơn trước khi mở bán. Đây là đổi quyết định 10/10, khi việc này còn được để lại làm sau.
- **Q2:** đơn đã có tiền về nhưng thiếu thì giữ lại chờ Lộc, không tự huỷ khi hết 30 phút. Đây là đổi luật giữ hàng BR-BH-03.

Mã story bên này: **OS-1** (S9 bên nhà máy) và **OS-2** (S5-AC5, Q2).

## OS-1 · Tạm ngưng nhận đơn · Must

**Là** Lộc, **tôi muốn** một nút để Shop ngừng nhận đơn mới, **để** khách không đặt hụt khi đang có chuyện.

| Mã | Khi đang | Và xảy ra | Thì |
|---|---|---|---|
| OS-1-AC1 | Shop đang nhận đơn | Chủ bấm tạm ngưng, chọn lý do | Khách không đặt được đơn mới. Khách thấy câu tạm ngưng kèm số gọi của cửa hàng (lấy từ cấu hình cửa hàng, không viết cứng). Khách vẫn xem được hàng, giỏ còn nguyên |
| OS-1-AC2 (đơn cũ) | Đang tạm ngưng | Khách có đơn từ trước | Vẫn trả tiền, được gọi xác nhận, được giao như thường |
| OS-1-AC3 (đúng lúc bấm) | Khách bấm đặt đúng lúc Chủ bấm tạm ngưng | | Hoặc ra đơn trọn vẹn, hoặc báo tạm ngưng. Không có đơn nửa chừng, không giữ hàng mồ côi |
| OS-1-AC4 (mở lại) | Đang tạm ngưng | Bấm mở lại | Khách đặt được ngay, không phải chờ bộ nhớ đệm |
| OS-1-AC5 (quyền) | Nhân viên kho, giao hàng, gọi xác nhận | Muốn tạm ngưng | Không thấy nút, gọi API trực tiếp cũng bị từ chối. Chủ và Quản lý được làm |
| OS-1-AC6 (nhật ký) | Bấm tạm ngưng hoặc mở lại | | AuditLog ghi ai, lúc nào, lý do (lý do chọn từ danh sách, không chép chữ tự do có dữ liệu khách) |
| OS-1-AC7 (đang tạm ngưng thì thấy rõ) | Đang tạm ngưng | Bất kỳ ai vào ERP | Có dải báo "Shop đang tạm ngưng nhận đơn từ …, lý do …" ở Tổng quan |
| OS-1-AC8 (phân biệt lỗi) | Hệ thống lỗi (503 khác), không ai bấm tạm ngưng | Khách bấm đặt | Shop **không** hiện câu "tạm ngưng nhận đơn"; hiện câu lỗi hệ thống, mời thử lại hoặc gọi cửa hàng. Câu tạm ngưng chỉ hiện khi đúng là đang tạm ngưng (hoặc thiếu chính sách như luật cũ) |
| OS-1-AC9 (cho đội trực xem) | Bất kỳ lúc nào | Gọi API công khai thông tin cửa hàng | Trả được cờ đang tạm ngưng hay không, từ lúc nào. Không trả tên người bấm |

Nhắc khi quên mở lại (M9 = 60 phút) là việc của đội trực bên nhà máy, không làm ở Cá Về.

## OS-2 · Đơn chuyển thiếu không tự huỷ, chờ Lộc · Must

**Là** Lộc, **tôi muốn** đơn khách đã chuyển tiền nhưng thiếu không bị tự huỷ khi hết giờ giữ hàng, **để** khách đã trả tiền thật không mất hàng chỉ vì tôi bận.

| Mã | Khi đang | Và xảy ra | Thì |
|---|---|---|---|
| OS-2-AC1 | Đơn có ít nhất một khoản tiền về đã khớp đơn nhưng tổng còn thiếu | Hết 30 phút giữ hàng | Đơn không bị tự huỷ, hàng vẫn giữ cho đơn |
| OS-2-AC2 (chưa trả đồng nào) | Đơn chưa có khoản tiền nào | Hết 30 phút | Tự huỷ, nhả hàng như cũ |
| OS-2-AC3 (thấy được) | Đơn thiếu tiền đã quá giờ giữ | Chủ mở ERP | Đơn hiện ở khối Cần chú ý ở Tổng quan và ở Hàng chờ thanh toán, ghi rõ thiếu bao nhiêu, quá giờ bao lâu |
| OS-2-AC4 (khách bù) | Đơn đang chờ | Khoản bù về, đủ tiền | Đơn đi tiếp như đơn đủ tiền bình thường |
| OS-2-AC5 (khách không bù) | Đơn đang chờ | Chủ huỷ đơn | Nhả hàng, sinh phiếu hoàn tiền phần khách đã trả, theo luồng hoàn tiền đang có |
| OS-2-AC6 (giá vốn, dữ liệu) | Bất kỳ | | Không lộ giá vốn ra vai không có quyền; không thêm tên, số điện thoại, địa chỉ khách vào chỗ mới |
| OS-2-AC7 (đơn cũ) | Đơn đã tự huỷ trước khi lên bản này | | Không khôi phục, không đổi |

Tech Lead đề xuất thêm có cần mốc tối đa không (ví dụ chờ quá 24 giờ thì nhắc lại). Phải đưa ra cho Duy, không tự chốt.

## Ngoài phạm vi
Cổng cho đội trực xem số liệu (S4), báo tin, sổ sự cố. Những việc này nằm ở kho nhà máy osin, hoặc ở một lô sau khi nhà máy chốt hợp đồng dữ liệu.
