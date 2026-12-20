# QA — RC-1 nhớ người nhận trên máy khách · 2026-12-20

## Vòng 2 (kết luận hiện hành)

```mermaid
flowchart TD
  A["Gộp bản sửa, chạy lại kiểm chứng"] --> B["Tái hiện lỗi sửa số điện thoại"]
  B --> C["Kiểm lại toàn bộ tiêu chí trên trình duyệt, máy chủ local"]
  C --> D{"Đạt hết?"}
  D -- "đạt" --> E["Được gộp main, lên staging"]
  E --> F{"Duy duyệt câu chữ trang Quyền riêng tư?"}
  F -- "chưa" --> G["Chưa được lên thật"]
  F -- "duyệt, đã nạp trang" --> H["QA tổng rồi xin lên thật"]
```

## Kết luận: APPROVED — B1 đã hết, AC1…AC10 đạt, không còn lỗi chặn (AC11 vẫn chặn production)

Code kiểm: `ae42382` (gộp vào worktree QA ở `6bc035f`). Người kiểm: `qa-tester` (Claude Sonnet 5.5). Chỉ dùng dữ liệu giả.

### Tổng
- Tiêu chí: 10 ✅ · 0 ❌ · 1 ⏸ (AC11).
- Kịch bản QA riêng (Django thật + SQLite tạm, Shop build thật), lượt cuối 0 lỗi: luồng chính + B1 53/0 ở mỗi nhóm bề rộng (360 và 1280);
  ngoại lệ + toast 25/0 (nhóm 360, gồm 390, 600, 767) và 19/0 (nhóm 1280, gồm 768). Log máy chủ không chứa tên, SĐT, địa chỉ.
- Ba lượt đỏ trước đó là lỗi kịch bản QA, đã sửa rồi chạy lại: chọn món combo nên không đặt được hết hàng; hai tiến trình ghi SQLite
  cùng lúc gây `database is locked` (500); ca bấm đúp chạy trên form đã bị xoá bản lưu.

### Theo AC
| Mã AC | Kết quả | Bằng chứng vòng 2 (kịch bản riêng + `shop_saved_recipients.py`) |
|---|---|---|
| RC-1-AC1 | ✅ | Chưa tick lần đầu; nhãn, giải thích đúng nguyên văn memo mục 2; ô riêng dưới địa chỉ; không vào khối lỗi; không tick vẫn đặt được. Ảnh `01`, `02` |
| RC-1-AC2 | ✅ | Đúng 9 trường, một khoá; hết hàng, mất mạng, máy chủ 500 đều không lưu; địa chỉ cũ lưu đủ quận. Ảnh `04` |
| RC-1-AC3 | ✅ | Điền người gần nhất, tỉnh, phường, tick, banner. Ảnh `05` |
| RC-1-AC4 | ✅ | 9 số chưa đổi; đủ 10 số đổi sang người kia; `+84` khớp. Ảnh `07` |
| RC-1-AC5 | ✅ | Cập nhật đúng bản theo SĐT; tối đa 3, bỏ người lâu nhất |
| RC-1-AC6 | ✅ | Xoá khoá, form trống, bỏ tick, toast; gõ lại SĐT cũ không điền lại |
| RC-1-AC7 | ✅ | Bỏ tick, gõ lại số, đặt đơn: chỉ bản của SĐT đó bị xoá |
| RC-1-AC8 | ✅ | JSON hỏng, sai `version`, trường lạ, SĐT sai, chuỗi rỗng, `consentVersion` khác, mã tỉnh/quận/phường không còn, hết quota, `localStorage` bị chặn (chặn bằng cách cho ném lỗi); 0 lỗi console. Ảnh `09` |
| RC-1-AC9 | ✅ | Mở form đã điền: không yêu cầu nào chở tên, SĐT, số nhà; khi đặt chỉ `POST /api/shop/orders/`; sạch URL, console, `sessionStorage`, cookie, Cache Storage (`shop-offline-v1`) |
| RC-1-AC10 | ✅ | Trang chủ, `/shop/`, giỏ, tra đơn, `/about/` không hiện dữ liệu đã lưu |
| RC-1-AC11 | ⏸ | Ngoài phạm vi lô này, **chặn production** |

Memo pháp lý mục 2: đạt (ô tách riêng, không tick sẵn lần đầu, không bắt buộc, không báo lỗi, câu chữ nguyên văn; không tự tick lại sau khi khách bỏ tick).

### Các mục vòng 1
| Mục | Kết quả | Bằng chứng |
|---|---|---|
| B1 gõ lại SĐT làm mất phần vừa sửa | ✅ hết | Xoá 1 số cuối, xoá hết, `+84`, có khoảng trắng, đi qua số lạ; mỗi cách cả khi tick và bỏ tick: giữ tên, số nhà, tỉnh, phường, ô nhớ. Đơn gửi mang tên, địa chỉ mới. Ảnh `10` |
| Quan sát 2 `aria-describedby` | ✅ | Trỏ `f-remember-recipient-hint`; mô tả truy cập đúng nguyên văn; Tab và Space dùng được |
| Quan sát 4 banner 360 px, toast | ✅ | 360, 390: hai dòng, ẩn `·`, nút xoá cao 44 px. Toast không che nút Đặt hàng ở 360x780, 360x640, 390, 600, 767, 768, 1280, cả khi đang có khối lỗi. Ảnh `11`, `12` |
| Ca ngoài đường thuận thêm | ✅ | A → B → A sau khi bỏ tick: ô vẫn bỏ tick; tick lại rồi đổi người: giữ tick; bấm đúp Đặt hàng chỉ một yêu cầu tạo đơn |

### Quan sát còn lại (Low, không chặn, PO/Duy quyết)
1. **Điền sẵn A rồi gõ SĐT mới chưa lưu:** form giữ tên `Trần Thử Alpha`, số nhà, phường của A, ô tick bật, banner còn. Khách nhìn thấy trên form; nếu đặt luôn thì đơn mang SĐT mới với tên, địa chỉ A.
2. **Hệ quả của bản sửa B1:** đang điền A, gõ số lạ, sửa tên/địa chỉ cho người khác rồi quay về SĐT A thì form **không** điền lại A, giữ nội dung vừa gõ. Đặt đơn có tick sẽ cập nhật bản lưu của A theo nội dung đó.
3. **Hai tab:** xoá ở tab mới thì tab cũ vẫn còn nội dung, ô tick bật. Theo code, đặt đơn từ tab cũ sẽ lưu lại (chưa đặt thử).
4. Mã địa giới đã lưu vẫn đi lên máy chủ khi mở form (`administrative-units/?…&parent=68`), như vòng 1; không chở tên, SĐT, số nhà.

### Chưa kiểm
Safari/iOS thật và chế độ ẩn danh thật (chỉ chạy Chromium, mô phỏng bằng `localStorage` ném lỗi).

### Lệnh đã chạy
| Lệnh | Kết quả |
|---|---|
| `cd frontend && npm ci` | sạch, `found 0 vulnerabilities` |
| `node scripts/test-saved-recipients.mjs` | `72/72 đạt` |
| `npx tsc --noEmit` | exit 0 |
| `run_shop_e2e.py --suite general_rules --suite full_flow` | Lần đầu exit 1: `erp-console` chưa cài gói (`next: command not found`). Sau `npm ci` + build ERP, chạy `--skip-build`: exit 0, `general_rules` 205/0 (1 bỏ qua), `full_flow` 137/0 |
| `shop_saved_recipients.py` | exit 0, `49 PASS, 0 FAIL` |
| `scripts/check_naming.py` | exit 0, `OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới` |

Môi trường: dùng venv tạm `/tmp/rc1qa/venv` (Django 5.2.18, đúng `requirements.txt`) qua liên kết `backend/.venv`, đã gỡ liên kết sau khi chạy. Ảnh và kịch bản ở `/tmp/rc1qa2/` (`shots/`, `qa.py`), không commit; ảnh `fail-*` là của các lượt đỏ do kịch bản.

---

## Vòng 1 (giữ nguyên, đã được vòng 2 thay kết luận)


```mermaid
flowchart TD
  A["Kiểm thật trên trình duyệt, máy chủ local, dữ liệu giả"] --> B{"Đạt hết?"}
  B -- "còn 1 lỗi" --> C["Sửa lại số điện thoại làm mất tên, địa chỉ vừa sửa"]
  C --> D["Trả dev sửa"]
  D --> E["QA kiểm lại"]
  B -- "đạt" --> F["Gộp main, lên staging"]
```

### Kết luận: REJECTED — B1: tên và địa chỉ khách vừa sửa bị ghi đè bằng bản cũ, đơn giao theo địa chỉ cũ

Code kiểm: `2a9ea78` (gộp vào worktree QA ở `ad3d307`). Người kiểm: `qa-tester` (Claude Sonnet 5.5).

### Tổng
- Kịch bản QA riêng (BE Django thật + SQLite tạm, Shop build thật, 360 và 1280): **93 đạt, 0 lỗi** theo AC; thêm 1 kịch bản tái hiện **ra lỗi B1**.
- `shop_saved_recipients.py`: 41/0. `general_rules`: 205/0 (1 bỏ qua). `full_flow`: 137/0.
- ⏸ Chưa kiểm: AC11 (ngoài phạm vi lô này, vẫn chặn production); Safari/iOS thật (chỉ chạy Chromium).

### Theo AC
| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| RC-1-AC1 | ✅ | Chưa tick lần đầu; nhãn và giải thích đúng nguyên văn memo mục 2; ô riêng, dưới địa chỉ, cách ô đồng ý chính sách bởi khối thanh toán; không vào khối "Còn N chỗ"; không tick vẫn đặt được |
| RC-1-AC2 | ✅ | Đúng 9 trường, chỉ thêm một khoá `shop_saved_recipients_v1`; hết hàng, mất mạng, máy chủ 500 đều không lưu |
| RC-1-AC3 | ✅ | Mở lại: điền người dùng gần nhất, tỉnh/phường (cả kiểu cũ có quận), ô tick, banner |
| RC-1-AC4 | ✅ (xem B1) | 9 số không đổi; đủ 10 số đổi sang người kia; `+84 900 000 011` cũng khớp |
| RC-1-AC5 | ✅ (xem B1) | Cập nhật đúng bản theo SĐT; tối đa 3, bỏ người lâu nhất |
| RC-1-AC6 | ✅ | Xoá khoá, form trống, bỏ tick, có toast; mở lại vẫn trống |
| RC-1-AC7 | ✅ (xem B1) | Bỏ tick rồi đặt: chỉ xoá bản của SĐT đó |
| RC-1-AC8 | ✅ | JSON hỏng, không phải object, sai `version`, trường lạ, SĐT bị sửa sai, chuỗi rỗng, `consentVersion` khác: bỏ và xoá; mã tỉnh/quận/phường không còn: chỉ điền tên, SĐT, số nhà; hết quota và `localStorage` bị chặn hẳn: vẫn đặt được; 0 lỗi console |
| RC-1-AC9 | ✅ | Mở form đã điền (72–82 yêu cầu): không yêu cầu nào chở tên, SĐT, số nhà. Khi đặt: chỉ `POST /api/shop/orders/`. Sạch ở URL, console, `sessionStorage`, cookie, Cache Storage (`shop-offline-v1`, lớp chạy nền đang hoạt động), log máy chủ |
| RC-1-AC10 | ✅ | Trang chủ, `/shop/`, giỏ, tra đơn, `/about/` không hiện dữ liệu đã lưu |
| RC-1-AC11 | ⏸ | Chưa làm ở lô này |

Đối chiếu memo pháp lý mục 2: đạt ở lần mở đầu. Riêng việc ô **tự tick lại** sau khi khách vừa bỏ tick (B1) đi ngược ý khách.

### Lỗi

### B1 — Gõ lại đúng SĐT đang điền làm mất phần vừa sửa và tự tick lại ô nhớ · Medium (chặn) · AC4, AC5, AC7
**Bước tái hiện**
1. Đặt một đơn có tick nhớ (người A). Mở lại `/shop/checkout/`.
2. Sửa "Họ và tên" thành `Người Nhận Mới`, số nhà thành `99 Ngõ Địa Chỉ Mới`.
3. Vào ô SĐT, xoá chữ số cuối rồi gõ lại đúng chữ số đó.
4. Bấm "Đặt hàng".

**Mong đợi:** giữ tên, địa chỉ vừa sửa; ô nhớ giữ trạng thái khách chọn.
**Thực tế (360 và 1280):** tên, số nhà (và tỉnh/phường) quay về bản đã lưu; yêu cầu tạo đơn gửi `Trần Thử Alpha`, `11 Ngõ Kiểm Alpha`. Nếu trước bước 3 khách đã bỏ tick thì ô tự tick lại, nên bản lưu không bị xoá như AC7.
**Ảnh hưởng:** đơn có thể giao sai người, sai địa chỉ. Ô tên nằm trên ô SĐT nên khách có thể không để ý.
**Vị trí:** `frontend/features/checkout/components/CheckoutScreen.tsx` `handlePhoneChange` (dòng 308–322): điền lại mỗi khi số chuẩn hoá đổi và khớp bản lưu, kể cả khi đó chính là người đang điền.
**Gợi ý:** chỉ điền khi người khớp khác người vừa điền gần nhất; không tự bật lại ô khách đã tự bỏ tick. Thêm ca này vào e2e.

### Quan sát (không chặn, PO/Duy quyết)
1. **Điền sẵn A rồi gõ SĐT mới chưa lưu:** form giữ tên, địa chỉ A, ô tick bật, banner còn. Khách nhìn thấy được; nếu đặt luôn thì đơn mang SĐT mới với tên, địa chỉ A và lưu thêm một bản. Đúng AC hiện tại.
2. **Low:** ô nhớ không có `aria-describedby` trỏ tới `#f-remember-recipient-hint` (`Checkbox` chỉ gắn khi có lỗi). Tab và Space dùng được, có nhãn.
3. **Low:** mở form đã điền có gọi `administrative-units/?scheme=current&level=ward&parent=68`, tức mã tỉnh (kiểu cũ: mã tỉnh, quận) đã lưu đi lên máy chủ, giống lúc khách tự chọn tỉnh. Không chở tên, SĐT, số nhà. Câu "địa chỉ chỉ lưu trên trình duyệt này" vẫn hiểu đúng ở mức địa chỉ cụ thể.
4. **Low:** ở 360 px nút "Xoá thông tin đã lưu" xuống dòng, dấu `·` treo cuối dòng đầu; toast xoá tạm che nút "Đặt hàng".

### Phân quyền, giá vốn, hồi quy
Lô chỉ sửa FE Shop, không thêm API, nên không có ca phân quyền riêng; `general_rules` quét giá vốn và dữ liệu cá nhân đạt. Dữ liệu cá nhân: xem AC9, AC10. Hồi quy: hai suite e2e xanh.

### Ảnh (thư mục tạm `/tmp/rc1qa/shots`, không commit)
`01-first-open`, `02-errors`, `03-focus`, `04-out-of-stock`, `05-prefilled`, `06-new-phone`, `07-switch-b`, `08-after-clear`, `09-ward-gone`, `10-overwritten`, mỗi tên có `-360.png` và `-1280.png`. Kịch bản: `/tmp/rc1qa/qa.py`, `/tmp/rc1qa/repro.py`.

### Lệnh đã chạy
| Lệnh | Kết quả |
|---|---|
| `cd frontend && npm ci` | sạch, `found 0 vulnerabilities` |
| `node scripts/test-saved-recipients.mjs` | `67/67 đạt` |
| `npx tsc --noEmit` | exit 0 |
| `run_shop_e2e.py --suite general_rules --suite full_flow` | exit 0, 205/0 (1 bỏ qua) và 137/0 |
| `shop_saved_recipients.py` | exit 0, `41 PASS, 0 FAIL` |
| `scripts/check_naming.py` | `OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới` |

**Lưu ý môi trường:** `backend/.venv` ở checkout chính đang là Django 5.1.15 trong khi `requirements.txt` ghi 5.2.18; lần chạy e2e đầu lỗi `shell --no-imports` vì vậy. QA dựng venv tạm `/tmp/rc1qa/venv` (5.2.18) rồi chạy lại.
