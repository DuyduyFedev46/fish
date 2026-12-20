# Thanh "Cài app Cá Về" trên cùng và màn hướng dẫn cài — tiêu chí (luồng NHANH)

```mermaid
flowchart TD
  A["Khách mở Shop trên điện thoại"] --> B{"Đang trong app đã cài, ở giỏ hoặc thanh toán, hoặc vừa bấm X chưa quá 7 ngày?"}
  B -- "có" --> Z["Không hiện thanh"]
  B -- "không" --> T["Thanh mỏng trên cùng: Cài app Cá Về, nút Cài và X"]
  T --> C{"Trình duyệt tự cài được?"}
  C -- "được (Chrome, Edge, Samsung Android)" --> H["Bấm Cài: hiện hộp cài của máy"]
  C -- "không (Safari iPhone, Zalo, Facebook, Firefox...)" --> G["Bấm Cài: mở màn hướng dẫn cài"]
  H -- "khách huỷ" --> G2["Thanh vẫn còn, bấm lại được"]
  G --> K["Hướng dẫn đúng trình duyệt đang dùng"]
```

> Claude Opus (điều phối) · 2026-12-20 · Luồng **NHANH** (chỉ FE Shop) · Trạng thái: **ĐÃ DUYỆT** (Duy chọn phương án 20/12 trong chat)
> Nối tiếp `doc/features/2026-12-12-shop-install-app/` (S1–S8 đã lên production 13/12). Quyết định: `doc/decisions.md` mục 2026-12-20.

## Duy chốt 20/12 (thay một phần S4, S5, S6 của hồ sơ 12/12)

- Thanh gợi ý chuyển lên **trên cùng**, hiện **từ lần mở đầu tiên** trên **mọi trình duyệt điện thoại**. Bỏ dải ở đáy.
- Có nút X. Bấm X thì **ẩn 7 ngày** (thay 30 ngày). Không hiện ở giỏ, thanh toán, trang đơn chờ trả tiền, và trong app đã cài.
- Máy tính: **không hiện** (giữ như cũ).
- Trình duyệt không tự cài được: nút mở **một màn hướng dẫn riêng**, có địa chỉ gửi link được cho khách. Địa chỉ là
  `/install-app/` (định danh tiếng Anh theo luật đặt tên; Duy ví dụ `/cai-app/`).
- Giữ nguyên: cờ `PWA_ENABLED` tắt thì không hiện gì (S1-AC6); không gửi yêu cầu mạng nào từ thanh; chỉ lưu cờ kỹ thuật.

## IT-1 — Thanh cài app trên cùng · Must · FE

| Mã | Given | When | Then |
|---|---|---|---|
| IT-1-AC1 | Điện thoại 360 px, trình duyệt bất kỳ, **lần mở đầu tiên**, chưa cài, cờ cài bật | vào `/`, `/shop/`, trang món, `/blog/`, `/about/` | Thanh mỏng nằm **trên cùng, trên đầu trang Shop**: biểu tượng Cá Về, chữ "Cài app Cá Về để lần sau đặt nhanh", nút "Cài" và nút X (vùng bấm ≥ 44×44, nhãn "Đóng gợi ý cài app"). Không cuộn ngang, không che logo/giỏ/ô tìm kiếm, không hộp bật giữa màn |
| IT-1-AC2 | Thanh đang hiện | bấm X | Thanh ẩn ngay; **7 ngày** không hiện lại (giả lập đồng hồ: ngày 6 không hiện, ngày 8 hiện lại). Chỉ lưu cờ + ngày, không gửi server |
| IT-1-AC3 | Chrome/Edge/Samsung Internet Android **có sự kiện cài** | bấm "Cài", đồng ý ở hộp của máy | Biểu tượng lên màn hình chính; thanh biến mất và không hiện lại trên trình duyệt đó |
| IT-1-AC4 (thay thế) | Như AC3 | bấm "Cài" rồi **huỷ** ở hộp của máy | Thanh **vẫn còn**, không tính là bấm X. Nếu trình duyệt không cho gọi hộp cài lần nữa thì lần bấm sau mở màn `/install-app/` |
| IT-1-AC5 | Trình duyệt **không có sự kiện cài** (Safari iPhone, Chrome iPhone, Zalo, Facebook, Messenger, Firefox Android, trình duyệt Android chưa kịp bắn sự kiện) | bấm "Cài" | Mở màn `/install-app/` (IT-2) |
| IT-1-AC6 (nơi cấm) | Đủ điều kiện hiện | vào `/shop/cart/`, `/shop/checkout/`, `/shop/orders/` khi đơn đang chờ trả tiền, `/shop/orders/` tra cứu | Không hiện thanh |
| IT-1-AC7 (ngoại lệ) | Mở từ biểu tượng app đã cài (toàn màn hình), **hoặc** máy tính, **hoặc** build chưa bật cờ cài | mở mọi trang | Không bao giờ hiện thanh; trang `/install-app/` vẫn mở được nhưng báo "Bạn đang dùng app Cá Về rồi" nếu đang trong app |
| IT-1-AC8 (dọn cũ) | Sau khi có thanh trên cùng | mở mọi trang điện thoại | **Không còn** dải gợi ý ở đáy (S4/S5/S6 cũ); `ZaloFloatingButton`, `Toast`, `BottomNav`, `CartBar` về vị trí như khi không có dải. Khách đã bấm "Để sau" bản cũ trong 30 ngày: tính theo luật mới 7 ngày từ ngày đã lưu |
| IT-1-AC9 (dữ liệu) | Sau khi bấm X | xem `localStorage`/`sessionStorage`, tab Network | Chỉ có cờ kỹ thuật (đã tắt, ngày, đã cài); không yêu cầu mạng nào phát sinh từ thanh |
| IT-1-AC10 (truy cập) | Dùng trình đọc màn hình | đi tới thanh | Thanh là vùng có nhãn "Gợi ý cài app"; không cướp tiêu điểm khi hiện; bấm X đưa tiêu điểm về nội dung chính |

## IT-2 — Màn hướng dẫn cài `/install-app/` · Must · FE

| Mã | Given | When | Then |
|---|---|---|---|
| IT-2-AC1 | Safari iPhone/iPad | mở `/install-app/` | Hướng dẫn 3 bước có hình (tái dùng minh hoạ SVG của `IosInstallGuide`): bấm nút Chia sẻ → "Thêm vào MH chính" → "Thêm". Vừa 360 px, có nút "Về trang chủ" |
| IT-2-AC2 | Trình duyệt khác Safari trên iPhone (Chrome, Cốc Cốc…) | mở `/install-app/` | Dòng "Mở bằng Safari để thêm Cá Về vào màn hình chính" + nút "Chép link" (chép địa chỉ Shop), kèm hướng dẫn 3 bước Safari bên dưới |
| IT-2-AC3 | Mở trong Zalo, Facebook, Messenger, Instagram | mở `/install-app/` | Hướng dẫn mở bằng trình duyệt: bấm ••• (hoặc ⋮) → "Mở bằng trình duyệt" + nút "Chép link"; ghi riêng cho iPhone và Android |
| IT-2-AC4 | Android không có sự kiện cài (Firefox, trình duyệt lạ) | mở `/install-app/` | Hướng dẫn: bấm menu ⋮ → "Cài đặt ứng dụng" hoặc "Thêm vào màn hình chính" → "Thêm" |
| IT-2-AC5 | Chrome/Edge/Samsung Android **có** sự kiện cài | mở `/install-app/` | Nút lớn "Cài app Cá Về" gọi hộp cài của máy; bên dưới vẫn có hướng dẫn menu ⋮ phòng khi hộp không hiện |
| IT-2-AC6 | Máy tính | mở `/install-app/` | Một đoạn ngắn "Mở trang này trên điện thoại để cài app Cá Về", không lỗi |
| IT-2-AC7 (link gửi khách) | Lộc gửi link `<shop>/install-app/` qua Zalo | khách bấm link | Mở đúng màn, đúng nhánh trình duyệt (AC3); không cần đã từng vào Shop |
| IT-2-AC8 (SEO) | Staging | curl `/install-app/` | Trả HTML 200; có tiêu đề trang "Cài app Cá Về"; staging vẫn `noindex` |
| IT-2-AC9 (cờ tắt) | Build chưa bật cờ cài | mở `/install-app/` | Không lỗi; hiện "Sắp có app Cá Về" và nút về trang chủ (không có nút cài) |

## Definition of Done

- Ảnh 360 px và 1280 px cho thanh và từng nhánh của `/install-app/` (giả lập UA Safari iPhone, Zalo, Chrome Android có/không sự kiện cài, Firefox Android).
- Test luật hiển thị (hàm thuần) cho 7 ngày, lần mở đầu, nơi cấm, máy tính, app đã cài; test cũ của S4/S5/S6 sửa theo luật mới.
- `npm ci && npx tsc --noEmit && npm run build` sạch; e2e cài app (`frontend/e2e/shop_install_app*.py`) sửa theo luật mới và xanh.
- Câu chữ giao diện ở code (BR-ND-21). Không thêm thư viện.
