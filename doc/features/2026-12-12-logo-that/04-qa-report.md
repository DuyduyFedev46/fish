# QA — Logo thật Shop + ERP (LOGO-AC1..AC6) · lần 1 · 2026-12-12

```mermaid
flowchart TD
  A["Build Shop và ERP"] --> B["Chụp 360 và 1280 mọi trang"]
  B --> C["Ca ngoài đường thuận: chặn ảnh logo"]
  C --> D{"Còn ảnh vỡ hoặc ảnh quá nặng?"}
  D -- "có" --> E["CHƯA ĐẠT: giao lại dev Shop"]
  D -- "không" --> F["Đạt, lên staging"]
  E --> G["Chạy lại kiểm chứng và e2e"]
```

## Kết luận: REJECTED — 2 lỗi Medium (B1 ảnh logo vỡ ngẫu nhiên khi tải lỗi trên Shop, B2 logo 423 KB cho ô 28–40 px); phần còn lại đạt

## Tổng: 21 ca · ✅ 19 · ❌ 2 · ⏸ 0
(LOGO-2 đổi màu là lô sau, không kiểm. Tem in nhiệt giữ chữ "CÁ VỀ", không thuộc phạm vi.)

## Theo AC

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| LOGO-AC1 Shop đầu trang | ✅ | Build mock `NEXT_PUBLIC_SITE_URL=https://cangca-loc-staging.web.app`, chụp 8 trang × 360/1280: `frontend/e2e/shots/qa-logo/{360,1280}-{home,shop,item,cart,checkout,orders,about,blog}-{top,sticky,footer}.png`. Hình cô bán cá rõ, không méo/cắt; nền xanh nằm trong ô trắng (`360-home-top.png`, `1280-home-top.png`); thanh dính nền trắng (`360-home-sticky.png`, `1280-home-footer.png` header dính). Rút gọn giỏ/đặt hàng 1280: `1280-cart-top.png`. Bấm logo từ `/about/` ở 1280 và 360 → URL `/` (`result.json: click-logo-url*`). Mọi `a[aria-label]` logo đều là "Cá Về — trang chủ" (`result.json`). 0 lỗi console, 0 cuộn ngang |
| LOGO-AC2 chân trang | ✅ | Logo trong ô trắng trên nền xanh: `1280-home-footer.png`, `360-home-footer.png` |
| LOGO-AC3 biểu tượng, chia sẻ | ✅ | HTML build staging (`out/index.html`, `shop/index.html`, `about/index.html`): `<link rel="icon" href="/brand/favicon.ico">`, `favicon-64.png 64x64`, `apple-touch-icon 180x180`, `og:image` + `twitter:image` = `https://cangca-loc-staging.web.app/brand/og-image.png` (1200×630). Build production giả lập (`NEXT_PUBLIC_SITE_URL=https://cangca-loc.web.app`) cho `https://cangca-loc.web.app/brand/og-image.png`. Build không đặt biến: `grep -c og:image` = 0 ở `/` và `/about/` (đúng thiết kế). Không xem được tab thật; kiểm ở mức thẻ HTML |
| LOGO-AC4 ERP | ✅ | ERP mock cổng 3220: `erp-console/shots/qa-logo/{login-360,login-1280,login-1280-dark,set-password-360/1280,no-role-360/1280,sidebar-open-1280,sidebar-open-1280-dark,sidebar-collapsed-1280,sidebar-drawer-360}.png`. Chữ "Cá Về / Vận hành" đọc được; thu gọn chỉ còn hình; 0 lỗi console, 0 cuộn ngang; `<link rel=icon>` + apple-touch-icon có trong `<head>` ở mọi màn |
| LOGO-AC5 ngoài đường thuận | ❌ | Chặn `**/brand/**`: ERP đạt (`fallback-*.png`, ảnh bị gỡ, chữ còn). Shop đạt 15/16 tổ hợp trang × cỡ ở lượt chụp chính (`/blog/` 1280 còn ảnh vỡ) và **ngẫu nhiên còn ảnh vỡ** ở các lượt lặp — xem B1 |
| LOGO-AC6 hồi quy | ❌ | Lệnh kiểm chứng + e2e xanh, không thêm package, không tải tên miền ngoài, ảnh có `width`/`height`. Nhưng "cỡ tệp hợp lý" không đạt — xem B2 |

## Ngoại lệ & biên

| Ca | Kết quả | Bằng chứng |
|---|---|---|
| Chặn `/brand/*` Shop, lượt chụp chính 8 trang × 360/1280 | ✅ (xem B1 về ngẫu nhiên) | `blocked-*.png`; `imgs=[]` ở 15/16 tổ hợp; chữ "Cá Về" còn |
| Chặn `/brand/*` Shop, lặp lại 25 lần `/` ở 1280 | ❌ | 4/25 lần còn 4 thẻ `<img>` vỡ (`document.querySelectorAll('img[src*="/brand/"]').length = 4`); ảnh minh hoạ `blocked-1280-blog-top.png` |
| Chặn `/brand/*` ERP login 1280, lặp 25 lần | ✅ | 25/25 `imgs=0`, không ảnh vỡ |
| Chặn `/brand/*` ERP: đăng nhập, đặt mật khẩu, chưa xếp nhóm, ngăn kéo 360, thanh bên mở/thu gọn | ✅ | `fallback-*.png`; không vỡ bố cục. Lưu ý Low: thanh bên thu gọn khi mất ảnh chỉ còn khoảng trống phía trên (không còn chữ, vì thu gọn vốn ẩn chữ) — `fallback-sidebar-collapsed-1280.png` |
| Lỗi console khi chặn | ✅ | Chỉ có `Failed to load resource: net::ERR_FAILED` do chính yêu cầu bị chặn; không có `PAGEERR`/lỗi JS. Lượt không chặn: 0 lỗi |
| `width`/`height` ảnh lớn | ✅ | Shop `30/28/40/36`, ERP `44/32` khai báo trên thẻ `<img>` (`result.json`); không đo thấy giật bố cục, 0 cuộn ngang |
| Tài khoản ERP đặc biệt | ✅ | `kho5` → `/set-password/`, `nogroup1` → `/no-role/`, `ql1` → `/overview/`; đều có logo |
| Chế độ tối ERP | ✅ | `login-1280-dark.png`, `sidebar-open-1280-dark.png` |

## Phân quyền · Rò giá vốn · Rò dữ liệu cá nhân
Lô chỉ đổi giao diện/biểu tượng, không đụng API. e2e `general_rules` và `full_flow` có quét rò dữ liệu cá nhân và giá vốn: PASS (xem Hồi quy). Ảnh chụp chỉ dùng dữ liệu mock giả.

## Không tải tài nguyên ngoài, không lộ môi trường

| Ca | Kết quả | Bằng chứng |
|---|---|---|
| Request ra tên miền ngoài (Playwright `request`), Shop 360/1280, ERP 360/1280 | ✅ | `result.json` các khoá `*-external` = `[]` |
| Chuỗi tên miền trong `out/` build production giả lập (Shop: `SITE_URL=https://cangca-loc.web.app`, API `https://api.cangca-loc.example`) | ✅ | `grep -rEl 'localhost|staging' out` chỉ trúng `polyfills-*.js` của Next (`"localhost"===s.host` trong thư viện, không phải URL cấu hình). Không có chữ `staging`. 62 chỗ `cangca-loc.web.app`, không có `cangca-loc-staging` |
| Chuỗi tên miền ERP (`USE_MOCK=0`) | ✅ | Chỉ `w3.org`, `nextjs.org`, `react.dev`, `github.com` là chuỗi hằng của thư viện |

## Hồi quy

| Lệnh | Kết quả |
|---|---|
| `cd frontend && npm ci && npx tsc --noEmit && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build` | ✅ `found 0 vulnerabilities`, `TSC_OK`, build thành công (10 route tĩnh) |
| `cd erp-console && npm ci && npx tsc --noEmit && npm test && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build` | ✅ `Test Files 121 passed (121)`, `Tests 1399 passed (1399)`, build thành công |
| `python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow` | ✅ `general_rules: 205 đạt, 0 lỗi, 1 bỏ qua` (bỏ qua axe-core vì máy không có sẵn); `full_flow: 135 đạt, 0 lỗi`; `EXIT=0` |
| `python3 scripts/check_naming.py` | ✅ `OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới`, exit 0 |

Ghi chú môi trường: lần chạy e2e đầu hỏng ở `shop_seed.py` (`manage.py shell: unrecognized arguments: --no-imports`) vì venv mượn là Django 5.1.15; đổi sang venv Django 5.2.18 (đúng `requirements`) thì chạy được. Worktree này không có `backend/.venv`; em tạo liên kết tạm và đã xoá sau khi chạy. Cổng 8000/3000/3100 trống trước và sau khi chạy.

## Lỗi

### B1 — Shop: ảnh logo vỡ ngẫu nhiên khi `/brand/*` tải lỗi · Medium · LOGO-AC5
- **Bước tái hiện:** bản build Shop (mock hoặc thật) → Playwright `page.route("**/brand/**", abort)` → mở `/` ở 1280 → đợi 2,5 giây → đếm `img[src*="/brand/"]`. Lặp 25 lần: 4 lần còn 4 thẻ `<img>`. Cũng gặp ở `/about/`, `/shop/cart/`, `/shop/checkout/` (xem lần lặp 4 lượt/trang). Script: scratchpad `repro.py`, `repro2.py`.
- **Mong đợi:** thẻ `<img>` luôn tự gỡ, chỉ còn chữ "Cá Về" (LOGO-AC5).
- **Thực tế:** ô trắng chứa biểu tượng ảnh vỡ ở đầu trang và chân trang (`blocked-1280-blog-top.png`). Ca này ERP không bị (25/25 đạt) vì ERP vẽ ở client, Shop có `<img>` trong HTML tĩnh.
- **Ghi chú nguyên nhân (đọc `frontend/components/LogoSlot.tsx:34-44`, chưa sửa):** hai cách phát hiện lỗi (kiểm `complete && naturalWidth === 0` trong `useEffect` và `onError`) vẫn có khe hở khi ảnh lỗi đúng lúc hydrate. Giao dev Shop quyết định cách sửa.
- **Ảnh hưởng:** chỉ khi ảnh logo thật sự không tải được (mạng chập chờn, CDN lỗi); chữ vẫn hiện, ô trắng vỡ nhìn xấu.

### B2 — Logo 423 KB hiển thị ở ô 28–40 px · Medium · LOGO-AC6
- **Bước tái hiện:** `ls -l frontend/public/brand/logo-mark.png erp-console/public/brand/logo-mark.png` → 423 049 byte, 1024×1024 RGBA; Shop dùng ở 28/30/36/40 px, ERP ở 32/44 px (`result.json`: `naturalWidth=1024`, `clientWidth` 26–40).
- **Mong đợi:** AC6 "ảnh không làm chậm trang đầu, cỡ tệp hợp lý".
- **Thực tế:** tải 423 KB cho một ô nhỏ ngay đầu trang; so với `favicon-64.png` chỉ 6,7 KB. `logo-full.png` (330 KB), `logo-wordmark*.png` (72 KB), `og-image.png` (144 KB) cùng thư mục; chỉ `logo-mark.png` bị gọi ở đầu trang. `logo-mark.png` do `scripts/build_logo_assets.py` sinh (điều phối), không phải dev.
- **Ảnh hưởng:** trên 4G yếu/điện thoại rẻ, ảnh này chặn nhìn thấy logo đầu trang; đúng nhóm khách của Shop. Gợi ý (cho điều phối quyết): xuất bản nhỏ (ví dụ 128 px hoặc 160 px, vài KB đến vài chục KB) cho ô nhỏ.

## Nhận xét Low (không chặn)
- Điện thoại 360: các trang con (`/shop/cart/`, `/shop/checkout/`, `/about/`…) dùng đầu trang kiểu "nút Quay lại + tiêu đề", không có logo; logo chỉ ở trang chủ/`/shop/` (và chân trang). Phù hợp bố cục đã duyệt, ghi để PO biết nếu AC1 "mọi trang" muốn logo cả ở đó.
- `/blog/` ở bản mock đứng ở khung xương (skeleton) lúc chụp vì không có dữ liệu bài mock; không liên quan logo.
- Chưa kiểm được trên máy iPhone thật (thêm vào màn hình chính) và Zalo/Facebook thật; chỉ kiểm thẻ HTML.

## Lệnh đã chạy (tóm tắt)
- Shop: `npm ci` (0 vulnerabilities); `tsc --noEmit` OK; `npm run build` ×3 (thật + staging SITE_URL; mock + staging; thật + production SITE_URL) đều thành công; bản `out/` copy sang scratchpad để chụp.
- Chụp Shop: scratchpad `shop_qa.py` (Playwright Chromium, máy chủ tĩnh cổng 3210) → 97 tệp trong `frontend/e2e/shots/qa-logo/` + `result.json`.
- Chụp ERP: scratchpad `erp_qa.py` (ERP mock, cổng 3220) → 21 tệp trong `erp-console/shots/qa-logo/` + `result.json`.
- Lặp ca chặn ảnh: `repro.py` (4 lượt × 8 trang × 2 cỡ), `repro2.py` (25 lượt `/`, `/about/`), `repro3.py` (ERP login 25 lượt).
- ERP: `npm ci`, `tsc`, `npm test` (121 tệp, 1399 ca xanh), `npm run build` (USE_MOCK=0 và USE_MOCK=1).
- e2e `general_rules` + `full_flow`, `check_naming.py`: xem bảng Hồi quy.
- Ảnh chụp không commit (nằm trong `.gitignore`); `git status` sạch trước khi commit báo cáo.

## API ngoài đã dùng
- Playwright Python `sync_playwright`, `page.route`, `locator`, `evaluate`, `screenshot`, `emulate_media`: thư viện cài sẵn (`/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/site-packages/playwright/`).
- Đọc mã LogoSlot: `frontend/components/LogoSlot.tsx:34-44` (hai chỗ phát hiện ảnh lỗi); `erp-console/shared/ui/BrandMark.tsx` (ERP).
