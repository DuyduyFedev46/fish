# QA — cài trang quản lý (ERP) thành app (EI-1, lô E1) · lần 1 · 24/12/2026

```mermaid
flowchart TD
  A["Dựng bản build ERP cờ thử và backend thật"] --> B["Kiểm từng tiêu chí trên trình duyệt thật, ảnh 360 và 1280"]
  B --> C["Kiểm bảo mật bộ nhớ đệm với Chủ và nhân viên kho"]
  C --> D["Chạy hồi quy: kiểu, test đơn vị, e2e Shop và ERP"]
  D --> E{"Có lỗi chặn?"}
  E -- "không" --> F["APPROVED"]
  E -- "có" --> G["REJECTED, giao lại dev"]
```

## Kết luận: APPROVED — 8/8 tiêu chí đạt, không có lỗi chặn; bộ nhớ đệm chỉ có trang "Mất kết nối" và icon ở mọi nhánh kiểm.

Vai: `qa-tester` (`claude-sonnet-5-5`). Nền: nhánh `claude/ei1-qa`, main `a0cf179` (đã gộp EI-1).
Môi trường: backend thật (SQLite tạm, `seed_demo` + `seed_qa`, dữ liệu giả), ERP build `NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_PWA_MODE=staging` phục vụ tĩnh ở cổng 3100, Chromium Playwright. Ảnh ở thư mục tạm `/tmp/qa-ei1/shots/` (không commit).

## Tổng: 107 ca trình duyệt · ✅ 107 · ❌ 0 · ⏸ 2

Gồm 17 ca `erp_install_app.py` + 26 ca bảo mật AC6 + 29 ca bố cục/nhánh (bản thử) + 29 (bản thật) + 6 (cờ tắt). Ngoài ra: 1490 test đơn vị, `check-pwa-build` xanh cả 4 chế độ (`staging`, `production`, `off`, `off --kill-switch`), và hồi quy `general_rules` 224 ca, `full_flow` 192 ca (không cộng vào 107).
⏸ (chưa kiểm được trên máy này): (1) Safari iPhone thật và Chrome Android thật (chỉ giả lập bằng user-agent + sự kiện cài giả); (2) Lighthouse (thay bằng CDP `Page.getInstallabilityErrors`, rỗng).

## Theo AC

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| AC1 tên app, icon, bản thử khác bản thật | ✅ | Manifest thử: "Cá Về Quản lý (thử)" / "CV QL thử", màu `#B45309`; bản thật: "Cá Về Quản lý" / "CV Quản lý", màu `#FBFBFC`; cả hai `display: standalone`, 3 icon (script `layout.py`, `check-pwa-build` xanh cả 2 bản) |
| AC2 mở app vào thẳng ERP | ✅ | Chế độ standalone giả: sau đăng nhập vào `/overview/`; chưa đăng nhập mở `/` ra `/login/` (`layout.py`) |
| AC3 thanh "Cài đặt", nút X, hộp cài / trang hướng dẫn | ✅ | Chữ nút đúng "Cài đặt", có nút X. Chrome Android và Chrome máy tính có sự kiện: bấm gọi `prompt()` đúng 1 lần. Safari iPhone và Android không sự kiện: bấm mở `/install-app/`. Firefox máy tính: không có nút, có liên kết "Xem cách cài" (ảnh `layout-staging-*`, e2e ca 1–4) |
| AC4 trang `/install-app/` 2 thẻ, mở được khi chưa đăng nhập | ✅ | Chưa đăng nhập vẫn mở được, không bị đẩy sang `/login/`; thẻ chọn sẵn đúng theo máy (iPhone → "iPhone (Safari)", Android → "Android (Chrome)"); bàn phím: ArrowRight/ArrowLeft/End/Home đổi thẻ, Tab tới được nút "Về trang quản lý" |
| AC5 không hiện trong app, sau X, trang in | ✅ | Standalone: không có thanh, `/install-app/` báo "Bạn đang mở trong app". Bấm X ẩn ngay, tải lại và đăng nhập lại vẫn ẩn. `/print/label/` và `/print/pick-sheet/` không có thanh; `emulate_media(print)` ẩn thanh |
| AC6 bảo mật, bộ nhớ đệm | ✅ | Xem mục "Rò dữ liệu" bên dưới (26 ca, 2 vai, 2 lần chạy trên 2 phiên bản Django) |
| AC7 không đổi đăng nhập/phân quyền/menu, CSP | ✅ | Đăng nhập, đăng xuất, đổi vai chạy bình thường ở mọi ca; `check-pwa-build` so CSP nguyên văn hai tệp firebase (chỉ thêm `manifest-src 'self'`), `worker-src 'self' blob:` giữ nguyên; `full_flow` 192/192 (đã gồm luồng ERP) |
| AC8 ảnh 360 + 1280, installable | ✅ | Ảnh `layout-staging-{orders,purchasing_new}-360.png`, `layout-staging-overview-1280.png`, `layout-staging-install-{360,1280}.png`, `layout-staging-install-android-keyboard-360.png`; CDP `Page.getInstallabilityErrors` = `[]` ở `/login/` (e2e ca 10) |
| Ngoài đường thuận: không hỗ trợ cài; mất mạng | ✅ | Firefox máy tính không có nút Cài đặt; mất mạng hiện "Mất kết nối" ở `/login/` và khi tải lại `/orders/` đang đăng nhập, không trắng trang |

## Ngoại lệ & biên (nhánh trình duyệt và bản build)

| Ca | Kết quả |
|---|---|
| Safari iPhone 360 px (`/login/`) | ✅ thanh hiện, nút → `/install-app/` |
| Chrome Android 360 px có sự kiện cài | ✅ `prompt()` được gọi |
| Chrome Android 360 px không sự kiện | ✅ nút "Cài đặt" → `/install-app/` |
| Chrome máy tính 1280 px có sự kiện | ✅ thanh nằm bên phải menu trái, trên topbar; `prompt()` được gọi |
| Firefox máy tính 1280 px | ✅ chỉ có liên kết "Xem cách cài" |
| Chế độ standalone (giả `display-mode`) | ✅ không có thanh |
| Chế độ tối 360 px | ✅ (e2e ca 6b) |
| Build `production` | ✅ 29/29 ca như bản thử, manifest tên bản thật, `check-pwa-build --mode production` xanh |
| Build cờ tắt `off` (mặc định) | ✅ 0 thanh, 0 `<link rel=manifest>` ở cả 5 nhánh trình duyệt; `/install-app/` báo "Chưa bật cài app ở bản này"; `check-pwa-build --mode off` xanh |
| Gỡ khẩn (`sw-kill.js` chép vào `out/sw.js`) | ✅ `check-pwa-build --mode off --kill-switch` xanh |
| Bố cục 360 px trên `/overview/ /orders/ /purchasing/new/ /inventory/ /customers/ /staff/` | ✅ `scrollWidth = 360` (không cuộn ngang); không nút nào ở khung chính, topbar, thanh dưới bị thanh Cài đặt che (kiểm `elementFromPoint` cho mọi nút trong màn hình nhìn thấy); thanh nằm trên topbar, không đè nút "Ghi nhận phiếu nhập" |
| Nút X nhớ sau tải lại; khoá lưu trên máy chỉ có `dismissed_at` và `installed` | ✅ |

## Phân quyền (bảng Group × hành động)

| Group | Đăng nhập | Xem đơn / lô | Thấy giá vốn trên màn | Cache Storage sau khi xem |
|---|---|---|---|---|
| `owner` (`qa_owner`) | ✅ | ✅ (có tên/SĐT khách giả) | có (xác nhận giá trị giá vốn hiện trên màn lô) | chỉ `/offline/` + icon |
| `warehouse_staff` (`qa_warehouse`) | ✅ | ✅ | **không** (đối chiếu bất biến 1) | chỉ `/offline/` + icon |
| Chưa đăng nhập | — | `/install-app/` mở được; trang khác ra `/login/` | — | — |

## Rò giá vốn / rò dữ liệu cá nhân (AC6, ca bắt buộc)

Cách làm: lấy giá trị giá vốn thật và tên/SĐT khách giả từ API (qua token của `qa_owner`), mở đơn, chi tiết đơn, kho/lô, chi tiết lô, mua hàng, tổng quan bằng từng vai, rồi đọc **toàn bộ** Cache Storage (URL, kiểu nội dung, nội dung văn bản) và quét các chuỗi trên (cả dạng `150000` lẫn `150.000`). Để chứng minh "đăng xuất xoá thật", gài sẵn một mục mồi `canary-orders` / `canary-401` (chứa chữ "GIA VON") vào Cache Storage trước khi đăng xuất / hết hạn.

| Ca (chạy cho cả Chủ và nhân viên kho) | Kết quả |
|---|---|
| Sau khi xem đơn, chi tiết đơn, lô, mua hàng: `caches.keys()` = `["erp-offline-v1"]`, kho đó = `/offline/` + `/brand/icon-192.png` | ✅ ✅ |
| `/offline/` là `text/html` tĩnh, icon là `image/png`; không HTML ứng dụng, JS, JSON `/api/` | ✅ ✅ |
| Nội dung toàn bộ Cache Storage không chứa giá vốn | ✅ ✅ |
| Nội dung toàn bộ Cache Storage không chứa tên / SĐT / địa chỉ khách | ✅ ✅ |
| `localStorage`/`sessionStorage` và URL không chứa PII hay giá vốn | ✅ ✅ |
| Bấm Đăng xuất: mục mồi và mọi kho cũ bị xoá, nạp lại đúng 2 mục | ✅ ✅ |
| Giả lập 401 hết hạn (chặn mọi `/api/**` trả 401): về `/login/`, mục mồi bị xoá, nạp lại đúng 2 mục | ✅ ✅ |
| Mất mạng sau đăng xuất, mở `/login/`: "Mất kết nối" | ✅ ✅ |
| Mất mạng khi đang đăng nhập, tải lại `/orders/`: "Mất kết nối", không hiện mã đơn `QA-SO-*` hay khách cũ | ✅ ✅ |
| Console trình duyệt không có lỗi lạ (ngoài các lỗi 401/offline cố ý) | ✅ ✅ |

Ảnh minh chứng: `ac6-qa_owner-*-1280.png`, `ac6-qa_warehouse-*-1280.png` (gồm `offline-loggedin`). Mọi dữ liệu khách trong ảnh và log là dữ liệu giả của `seed_qa` ("Khách QA Giả …", SĐT `09000000xx`).

## Hồi quy

| Lệnh | Kết quả |
|---|---|
| `cd erp-console && npm ci && npx tsc --noEmit && npm test` | ✅ `tsc` sạch; `Test Files 129 passed (129)`, `Tests 1490 passed (1490)` |
| `python3 erp-console/e2e/erp_install_app.py` (build mock cờ thử) | ✅ 17/17 PASS |
| `python3 frontend/e2e/run_shop_e2e.py --suite general_rules` | ✅ 224 PASS, 0 FAIL, 1 SKIP (axe-core không có sẵn trên máy, không cài thêm theo luật) |
| `python3 frontend/e2e/run_shop_e2e.py --suite full_flow` (riêng, đã gồm luồng ERP) | ✅ 192 PASS, 0 FAIL, 0 SKIP |
| `python3 scripts/check_naming.py` | ✅ "không phát sinh mới" (6437 vi phạm cũ, 173 file) |

## Lỗi

Không có lỗi chặn. Ghi nhận (không chặn, không phải lỗi của EI-1):
- **N1 — môi trường worktree** · Low: worktree không có `backend/.venv` và `frontend/node_modules`. Tôi tạm liên kết `backend/.venv` tới venv của worktree khác (Django 5.2.18, khớp `requirements.txt`; venv ở checkout chính là Django 5.1.15 nên `run_shop_e2e.py` sập ở `manage.py shell --no-imports`) và chạy `npm ci` ở `frontend/`. Liên kết đã gỡ sau khi chạy. Điều phối nên liên kết đúng venv trước khi giao QA.
- **N2 — hai lần chạy e2e dùng `--skip-build`** · Low: lần chạy đầu của `general_rules` dừng ở bước dựng backend vì lỗi N1 sau khi Shop và ERP đã build xong bằng đúng lệnh của runner (`USE_MOCK=0`, `PWA_MODE=staging`); tôi dùng lại hai bản build đó cho `general_rules` và `full_flow` (`--skip-build`). Hai bản build do chính runner tạo nên không khác lệnh gốc.
- **N3 — kiểm tay trước khi bật production** · Low: Safari iPhone thật, Chrome Android thật và Lighthouse chưa kiểm được (⏸). Nên để Duy hoặc Lộc thử một lần trên điện thoại ở staging trước khi bật `NEXT_PUBLIC_PWA_MODE=production`.

## Lệnh đã chạy (kèm output tóm tắt)

```text
cd erp-console && npm ci && npx tsc --noEmit && npm test          → Test Files 129 passed (129) · Tests 1490 passed (1490)
rm -rf out .next && USE_MOCK=1 PWA_MODE=staging npm run build
PORT=0 SHOTS=/tmp/qa-ei1/shots python3 e2e/erp_install_app.py      → 17/17 PASS
(script tạm) env_up.py ac6.py          [backend thật + ERP build USE_MOCK=0 PWA=staging]  → 26/26 PASS (chạy 2 lần: Django 5.1.15 và 5.2.18)
(script tạm) env_up.py layout.py       [staging]    → 29/29 PASS
MODE=production env_up.py layout.py + check-pwa-build --mode production → 29/29 PASS · XANH
MODE=off        env_up.py layout.py + check-pwa-build --mode off        → 6/6 PASS · XANH
cp scripts/sw-kill.js out/sw.js && check-pwa-build --mode off --kill-switch → XANH
python3 frontend/e2e/run_shop_e2e.py --suite general_rules --skip-build → 224 PASS, 0 FAIL, 1 SKIP
python3 frontend/e2e/run_shop_e2e.py --suite full_flow --skip-build     → 192 PASS, 0 FAIL, 0 SKIP
python3 scripts/check_naming.py                                    → OK, không phát sinh mới
```

Các script tạm (`env_up.py`, `ac6.py`, `layout.py`) để ở `/tmp/qa-ei1/`, không đưa vào repo (luật vai QA: script/ảnh tạm để ngoài repo).
