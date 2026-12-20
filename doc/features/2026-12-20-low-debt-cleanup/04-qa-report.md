# QA — Trả nợ Low đợt 20/12 (LD-1…LD-5) · lần 1 · 20/12/2026

```mermaid
flowchart TD
  A["Kiểm từng tiêu chí trên trình duyệt thật"] --> B["Chạy lại bộ kiểm cũ"]
  B --> C{"Mọi tiêu chí đều đạt?"}
  C -- "không: một ca kiểm tự động còn đỏ" --> D["Trả lại dev sửa một chỗ"]
  D --> E["QA chạy lại bộ cài app"]
  E --> F{"Xanh?"}
  F -- "đạt" --> G["Gộp main, lên staging"]
  C -- "đạt" --> G
```

## Kết luận: REJECTED. LD-1-AC3 đòi bộ `install_app` xanh, hiện còn 1 ca đỏ (B1, Medium, sửa nhỏ)

## Tổng: 12 AC · ✅ 11 · ❌ 1 · ⏸ 0

## Theo AC

| Mã AC | Kết quả | Bằng chứng (trình duyệt thật trừ khi ghi khác) |
|---|---|---|
| LD-1-AC1 | ✅ | iPhone 13 và Pixel 7 (`p.devices`), giữ chunk JS 1,5 giây ở `/`, `/shop/`, `/about/`, `/blog/`: đầu header 53 px ở mọi khung hình trước và sau khi JS chạy (lệch 0 px). Ảnh `ld1-iphone-shop.png`, `ld1-pixel-shop.png` |
| LD-1-AC2 | ✅ | Máy tính (`/`, `/shop/`), đã bấm X 2 ngày trước, `/shop/cart/`, `/shop/checkout/`, `/shop/orders/`, `/install-app/`, standalone (giả lập `matchMedia`): đầu header 0 px ở mọi khung hình, không có thanh |
| LD-1-AC3 | ❌ | Hành vi đúng: bấm X thì thanh và chỗ chừa biến mất, sang giỏ phía client header ở 0 px. Nhưng `install_app` **84 đạt, 1 lỗi, 1 bỏ qua** (B1) |
| LD-2-AC1 | ✅ | `/shop/` và `/about/` bấm "Cài" rồi quay lại về đúng trang; `/blog/` sang giỏ rồi quay lại về `/blog/`; ngoài đường thuận: back rồi forward rồi quay lại về `/shop/` |
| LD-2-AC2 | ✅ | Mở thẳng `/install-app/`, tab có lịch sử `about:blank`, link từ origin ngoài: đều về `/`. Mở thẳng giỏ về `/shop/`. Ngoài đường thuận: tải lại `/install-app/` rồi quay lại về `/` (trang dự phòng, không rời Shop) |
| LD-3-AC1 | ✅ | Build ERP bật AI + BE `AI_ENABLED=1`, `qa_owner` và `qa_manager`, 360 + 1280: menu avatar và `/account/` không có "AI của tôi"; gõ `/ai/settings/` vẫn mở. Build tắt AI: không có mục, URL báo "Không tìm thấy trang này". Ảnh `ld3-*` |
| LD-3-AC2 | ✅ | `cd erp-console && npm test`: 123 file, 1412 ca đạt (gồm `Shell.test.ts`, `AccountScreen.test.ts`) |
| LD-4-AC1 | ✅ | 360 + 1280, BE thật: 9 số chưa xoá; 10 số lạ xoá tên, địa chỉ, số nhà, ẩn banner, bỏ tick; tick lại thì giữ; dạng `+84` lạ cũng xoá; địa giới trả về chậm không điền lại |
| LD-4-AC2 | ✅ | Đã sửa tên / số nhà / phường rồi gõ SĐT lạ: giữ nguyên; gõ SĐT người đã lưu khác: điền người đó; đặt đơn thật người mới sau khi xoá, lưu đúng |
| LD-4-AC3 | ✅ | `test-saved-recipients.mjs` 92/92; `shop_saved_recipients.py` 55 đạt, 0 lỗi (API giả lập, gồm mọi ca RC-1) |
| LD-5-AC1 | ✅ | `aria-describedby` ô nhớ = `f-remember-recipient-hint` cả khi chưa lỗi và có lỗi; ô đồng ý: không có khi chưa lỗi, `f-consent-error` khi lỗi |
| LD-5-AC2 | ✅ | 320, 360, 390, 412, 560, 767, 768, 900, 960, 1280: dấu `·` không treo cuối dòng, không cuộn ngang; toast không chồng nút "Đặt hàng" ở 360 và 1280. Ảnh `ld5-*` |

## Ngoại lệ, phân quyền, giá vốn, dữ liệu cá nhân

- Phân quyền: đợt này không đổi backend hay quyền. Kiểm LD-3 bằng Chủ và Quản lý; các vai khác chỉ có test `npm test`.
- Giá vốn: `general_rules` (quét API và HTML Shop) 205 đạt.
- Dữ liệu cá nhân: ở luồng LD-4, console và URL không chứa SĐT hay địa chỉ thử; `full_flow` (có quét dữ liệu cá nhân) đạt. Mọi dữ liệu đều giả.

## Hồi quy

| Bộ | Kết quả |
|---|---|
| `general_rules` | 205 đạt, 0 lỗi, 1 bỏ qua |
| `full_flow` | 137 đạt, 0 lỗi |
| `install_app` (cũng là `shop_install_app.py`) | **84 đạt, 1 lỗi**, 1 bỏ qua |
| `shop_saved_recipients.py` | 55 đạt, 0 lỗi |
| `test-install-prompt.mjs` / `test-saved-recipients.mjs` | 212/212 · 92/92 |
| `erp-console npm test` | 1412 đạt |
| `check_naming` / `sync_ai_workspace --check` / `test_ai_guard` | OK · OK · 48/48 |

Không chạy test Django và adapter (đợt này không đổi backend).

## Lỗi

### B1 — Ca e2e "bấm X thì đầu header = 0" đỏ · Medium · LD-1-AC3

- **Bước tái hiện:** `python3 frontend/e2e/run_shop_e2e.py --suite install_app`. Bằng tay: điện thoại mở `/`, bấm X trên thanh cài app.
- **Mong đợi (theo ca kiểm):** đầu header ở 0 px.
- **Thực tế:** trang tự cuộn xuống 125 px (`scrollY=125`, tiêu điểm ở `main-content`), phần tử header mà ca kiểm đo ở -125 px. Dòng lỗi: `(53, None, 0, None, 0, -125)`. Tái hiện 3/3 lần, iPhone và Pixel, có hay không đổi trang trước đó.
- **Nguồn gốc:** không phải lỗi mới của LD. Bản trước đợt (`150fc69`) cũng cuộn đúng 125 px. `handleDismiss` gọi `focusMainContent()` (`frontend/features/install-prompt/InstallPrompt.tsx:36-41`) từ IT-1; ca kiểm mới của LD-1 mới đo tới nên lộ ra.
- **Ảnh hưởng:** khách bấm X thì phần đầu trang chủ bị đẩy khuất 125 px (ảnh `ld1-after-back-then-close.png`, thanh tiêu đề dính trên cùng vẫn thấy). Cổng "e2e `install_app` xanh" chưa đạt.
- **Gợi ý sửa (chưa thử):** `focus({ preventScroll: true })` trong `focusMainContent`; vẫn giữ chuyển tiêu điểm cho trình đọc màn hình. Sửa xong chạy lại `install_app`.

## Ghi nhận (không chặn)

- Không có WebKit trên máy: "iPhone 13" chạy bằng Chromium với thông số iPhone, chưa kiểm trên Safari thật.
- `backend/.venv` ở checkout chính đang là Django 5.1.15, `requirements.txt` ghi 5.2.18; `run_shop_e2e.py` dừng ở `shell --no-imports`. QA dùng venv tạm riêng đúng `requirements.txt`.
- Hai lần build Shop đầu bên trong `run_shop_e2e.py` lỗi ở bước `next/font`; build trực tiếp cùng biến môi trường thì xanh. Chưa rõ nguyên nhân; các lần chạy sau dùng `--skip-build` với bản build đó.
- Ảnh trong `qa-anh/` bị `.gitignore` (`*.png`) nên không vào commit, chỉ nằm ở worktree QA.

## Lệnh đã chạy

`npm ci` (frontend, erp-console: sạch, 0 lỗ hổng) · build Shop (`NEXT_PUBLIC_PWA_MODE=staging`) và ERP (tắt/bật `NEXT_PUBLIC_AI_FEATURES`) · các bộ trong bảng Hồi quy · script Playwright tạm cho LD-1…LD-5 (nằm ở thư mục nháp, ngoài repo).

## Vòng 2 (điều phối viên chạy lại ca chặn, 20/12)

- B1 sửa ở `77cb478` (`focus({ preventScroll: true })`, tách `focusMain.ts`), gộp nhánh `claude/ld-integrate` `dc57551`.
- `python3 frontend/e2e/run_shop_e2e.py --suite install_app`: **85 đạt, 0 lỗi, 1 bỏ qua** (venv Django 5.2.18 dựng lại theo `requirements.txt`).
- `node frontend/scripts/test-install-prompt.mjs`: 217/217.
- LD-1-AC3 ✅ → **12/12 AC đạt, APPROVED**. Hồi quy toàn bộ trên staging do QA tổng (Opus) chạy trước khi lên production.
