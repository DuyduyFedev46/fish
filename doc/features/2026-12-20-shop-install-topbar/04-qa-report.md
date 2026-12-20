# QA — Thanh cài app trên cùng và màn `/install-app/` (IT-1, IT-2)

```mermaid
flowchart TD
  A["Gộp nhánh giao diện vào nhánh QA"] --> B["Kiểm thật trên trình duyệt giả lập, cổng riêng"]
  B --> C["Ca ngoài đường thuận: đồng hồ, dữ liệu cũ, huỷ cài, nơi cấm"]
  C --> D["Hồi quy cài app cũ và toàn luồng Shop"]
  D --> E{"Đạt hết tiêu chí?"}
  E -- "đạt" --> F["APPROVED, ghi 3 lỗi nhỏ cho dev"]
```

> Vai `qa-tester` (`claude-sonnet-5-5`) · 2026-12-20 · Code: `262af8c` (gộp ở `dc5efff`) · Dữ liệu 100% giả.

## Kết luận: **APPROVED**

Không có lỗi chặn. 19/19 tiêu chí đạt trên trình duyệt giả lập (Chromium). Có 3 lỗi mức nhỏ, không chặn.

## 1. Kết quả từng tiêu chí

Môi trường: build `USE_MOCK=0`, `NEXT_PUBLIC_PWA_MODE=staging` (và một bản `off`), backend SQLite tạm trên cổng ngẫu nhiên.
UA giả lập: Safari/Chrome/Cốc Cốc iPhone, iPad, Zalo (iPhone, Android), Facebook (iPhone, Android), Messenger, Instagram,
Chrome Android có và không có sự kiện cài, Firefox Android, Samsung Internet, Edge Android, máy tính 1280, chế độ standalone.

| AC | Kết quả | Bằng chứng, ca ngoài đường thuận |
|---|---|---|
| IT-1-AC1 | PASS | 13 UA hiện thanh ngay lần mở đầu. 320 và 360 px ở `/`, `/shop/`, trang món, `/blog/`, `/about/`, `/pages/`: không cuộn ngang, không che logo/giỏ/tìm kiếm, không hộp bật, X và "Cài" ≥ 44×44 |
| IT-1-AC2 | PASS | Ẩn ngay; ngày 6 và "7 ngày trừ 1 phút" ẩn; đúng 7 ngày và ngày 8 hiện; chuyển trang trong phiên vẫn ẩn |
| IT-1-AC3 | PASS | Chrome, Samsung, Edge: đồng ý thì gọi hộp cài 1 lần, ghi `installed`, 90 ngày sau vẫn ẩn; sự kiện `appinstalled` cũng ẩn |
| IT-1-AC4 | PASS | Huỷ: thanh còn, không ghi `dismissed_at`; có sự kiện mới thì mở lại hộp; hết sự kiện thì sang `/install-app/` |
| IT-1-AC5 | PASS | Mọi UA không có sự kiện cài: "Cài" mở `/install-app/` đúng nhánh |
| IT-1-AC6 | PASS | Giỏ, checkout, tra cứu, mã đơn không tồn tại, đơn chờ trả tiền, `/install-app/`: không thanh. Đơn đã trả tiền và đã giao (`order_paid`): **có** thanh, bấm X thì ẩn sau tải lại |
| IT-1-AC7 | PASS | Standalone (iOS, Android), máy tính (kể cả có sự kiện cài), build tắt cờ (4 UA): không thanh |
| IT-1-AC8 | PASS | `dismissed_at` cũ 3 ngày ẩn; 10 và 29 ngày hiện; `installed=true` ẩn; dữ liệu hỏng thì hiện, không lỗi. Không còn `data-install-prompt`; phần tử nổi ở đáy cùng vị trí khi có hoặc không có thanh |
| IT-1-AC9 | PASS | Chỉ `visits`, `dismissed_at`, `installed`; 0 request sau khi bấm X; không PII |
| IT-1-AC10 | PASS | `role="region"` nhãn "Gợi ý cài app", không cướp tiêu điểm; bấm X đưa tiêu điểm về `#main-content` |
| IT-2-AC1 | PASS | Safari, iPad: 3 bước có SVG, vừa 360 px, "Về trang chủ" về `/` |
| IT-2-AC2 | PASS | Chrome, Cốc Cốc iPhone: câu "Mở bằng Safari…", "Chép link" chép đúng địa chỉ Shop, có 3 bước |
| IT-2-AC3 | PASS | Zalo, Facebook, Messenger, Instagram: hướng dẫn mở trình duyệt, đủ 2 hệ máy, hệ của khách đứng trước; chặn clipboard thì hiện địa chỉ chép tay |
| IT-2-AC4 | PASS | Firefox, Chrome và Samsung không sự kiện: menu ⋮ → "Cài đặt ứng dụng"/"Thêm vào màn hình chính" → "Thêm" |
| IT-2-AC5 | PASS | Nút lớn gọi hộp cài, vẫn có hướng dẫn ⋮; huỷ thì còn hướng dẫn; đồng ý thì báo "Đã cài app Cá Về" |
| IT-2-AC6 | PASS | Máy tính: câu "Mở trang này trên điện thoại…", 0 lỗi console |
| IT-2-AC7 | PASS | Ngữ cảnh mới tinh mở thẳng link: đúng nhánh |
| IT-2-AC8 | PASS (cục bộ) | 200, `<title>Cài app Cá Về</title>`. `noindex` đến từ header trong `firebase.staging.json` (nguồn `**`); **chưa curl staging thật** vì chưa deploy |
| IT-2-AC9 | PASS | Build tắt cờ: "Sắp có app Cá Về", "Về trang chủ", không nút cài |

Kịch bản QA tạm: 149/149 đạt (bar 57, luật 38, màn hướng dẫn 54). Ảnh 360 và 1280 px của thanh và từng nhánh nằm ở thư
mục tạm, không commit.

## 2. Hồi quy cài app cũ (12/12)

| Story | Kết quả | Bằng chứng |
|---|---|---|
| S1 cài được | PASS | `install_app` 74/74; `check-pwa-build --mode staging` và `--mode off` xanh |
| S2 mất mạng không lộ dữ liệu | PASS | Bộ tự động bỏ qua ca cắt mạng; QA kiểm bù bằng cách **tắt server tĩnh**: `/shop/`, `/shop/orders/?code=…`, `/shop/checkout/`, `/install-app/` đều ra màn "Bạn đang không có mạng"; Cache Storage chỉ có `/offline/` và biểu tượng; bật lại thì vào được |
| S3 bản mới, gỡ khẩn | Không đổi (soát diff) | Nhánh này không sửa `public/`, `firebase*.json`, `features/pwa`, `app/layout.tsx`, `sw-kill.js`. **Không chạy lại** ca hai lần deploy (S3-AC2, AC4) |
| S7 chống trả hai lần | PASS | `install_app` và `install_app_qa` 65/65 |

## 3. Lỗi và ghi nhận (không chặn)

| # | Mức | Mô tả | Cách tái hiện / gợi ý |
|---|---|---|---|
| L1 | Low | Thanh hiện sau khi JS chạy, đẩy đầu trang xuống **53 px**. Mạng nhanh đo CLS = 0; giữ JS 1,5 giây thì header nhảy từ 0 xuống 53 px | Đo CLS (có thanh / tắt thanh): `/` 0,21/0,40; `/shop/` 0,12/0,06; `/about/` 0,68/0,66. Trang tự nó đã xê dịch nhiều nên điểm CLS không tách sạch được phần của thanh. Gợi ý: chừa chỗ trước bằng CSS hoặc script sớm |
| L2 | Low | Màn `/install-app/` trong Zalo/Facebook, mục Android bước 2 viết "Bấm “Cài” trên đầu trang". Nếu khách mở đúng trang này sang Chrome thì ở đây không có thanh, chỉ có nút "Cài app Cá Về" hoặc menu ⋮ | Đổi chữ thành "Bấm “Cài app Cá Về”…" |
| L3 | Low | Từ `/shop/` bấm "Cài" sang `/install-app/`, nút quay lại về `/` chứ không về `/shop/` | `useGoBack` (`frontend/components/ShopHeader.tsx:62`) dựa vào `document.referrer`, chuyển trang phía client không có. Hành vi sẵn có của header, không do lô này; không AC nào đòi |

Đã kiểm mối lo "thanh đứng trước liên kết Bỏ qua": **không xảy ra**. Thứ tự Tab: "Bỏ qua tới nội dung chính" → "Cài" → X.

## 4. Chưa kiểm

- Máy thật (iPhone Safari, Zalo, Facebook, Android), hộp cài thật của hệ điều hành, biểu tượng thật trên màn hình chính.
  Chữ trên menu ⋮ / ••• của từng app chỉ đối chiếu được với tiêu chí, chưa đối chiếu với máy thật.
- Header HTTP trên staging (chưa deploy).
- axe-core (máy không có sẵn, không cài thêm).

## 5. Cổng kiểm chứng

```text
$ cd frontend && npm ci && node scripts/test-install-prompt.mjs
added 92 packages, and audited 93 packages in 3s
found 0 vulnerabilities
test-install-prompt: 96/96 đạt            (exit 0)

$ python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow      (exit 0)
== full_flow: 137 PASS, 0 FAIL, 0 SKIP
======== TỔNG KẾT
PASS  general_rules: 205 đạt, 0 lỗi, 1 bỏ qua
PASS  full_flow: 137 đạt, 0 lỗi, 0 bỏ qua

$ python3 frontend/e2e/run_shop_e2e.py --skip-build --suite full_flow --suite install_app   (exit 0)
PASS  install_app: 74 đạt, 0 lỗi, 1 bỏ qua
$ python3 frontend/e2e/run_install_app_qa.py --skip-build                            (exit 0)
== install_app_qa: 65 PASS, 0 FAIL, 0 SKIP

$ python3 scripts/check_naming.py                                                    (exit 0)
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
```

Ghi chú vận hành: lượt chạy gộp đầu tiên bị dừng và `full_flow` lỗi `Page.goto` quá 30 giây vì máy chạy pin ngủ nhiều
lần (17:03–18:19, xác nhận bằng `pmset -g log`). Chạy lại khi máy thức thì xanh.
