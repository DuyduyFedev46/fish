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

---

# QA lần 2 — Logo thật (LOGO-AC1..AC6) + đổi màu web Shop (COLOR-AC1..AC6) · 2026-12-13

```mermaid
flowchart TD
  A["Build lại từ c60c96a, npm ci sạch"] --> B["Kiểm lại B1 và B2 bằng trình duyệt thật"]
  B --> C["Đo tương phản từ giá trị thật của trình duyệt, quét mã xanh cũ"]
  C --> D["Hồi quy logo Shop và ERP"]
  D --> E{"Còn lỗi chặn?"}
  E -- "không" --> F["Đạt, lên staging"]
  E -- "có" --> G["Giao lại dev"]
```

## Kết luận: APPROVED — B1 và B2 đã sửa thật, màu đạt AA ở mọi cặp đo, không còn mã xanh cũ trong code; chỉ còn 3 ghi nhận Low (không chặn)

## Tổng: 33 ca · ✅ 33 · ❌ 0 · ⏸ 0
(Ca ⏸-giống-nhau: không kiểm được trên iPhone thật, Zalo/Facebook thật, ghi ở "Nhận xét Low".)

## Kiểm lại lỗi lần 1

| Lỗi | Kết quả | Bằng chứng |
|---|---|---|
| B1 ảnh logo vỡ ngẫu nhiên khi `/brand/*` lỗi | ✅ ĐÃ SỬA | Script mới `frontend/e2e/logo_qa2.py` (bản build mock, Chromium, mỗi lượt một context mới = cache lạnh). 5 kiểu lỗi cho `/brand/**`: `abort`, HTTP 404, HTTP 500 body rỗng, HTTP 200 nhưng nội dung không phải ảnh, `late_abort` (trễ 0,8 s rồi mới hỏng, tức lỗi đến sau hydrate) × 7 trang (`/`, `/shop/`, `/about/`, `/blog/`, `/shop/cart/`, `/shop/checkout/`, `/shop/orders/`) × 2 cỡ (1280, 360) × 6 lượt = **420 lượt**: **0 lượt còn thẻ `<img>` logo, 0 mất chữ "Cá Về", 0 lỗi JS** (`logo.json`, 70/70 hàng đạt). Tải lại cùng phiên 15 lần × 2 cỡ khi bị chặn: 0 ảnh còn; bỏ chặn rồi tải lại → ảnh về đủ (4 thẻ, `broken=0`); điều hướng client `/shop/` → `/about/` lúc chặn: 0 ảnh. Lần 1 cùng ca này còn 4/25 lượt vỡ. Thêm: script dev `python3 frontend/e2e/shop_logo_fallback.py` chạy lại, 8 hàng × 25 lượt = 200/200 PASS |
| B2 logo-mark 423 KB | ✅ ĐÃ SỬA | Đầu trang Shop gọi **một** ảnh `/brand/logo-mark-160.png` = **14 331 byte** (đo bằng `response.body()` ở `/`, `/shop/`, `/about/` × 360/1280; `total_brand_bytes=14331` cả 6 hàng), `naturalWidth=160`, thẻ `<img>` có `width`/`height` (28/30/36/40) và ERP 38 px hiển thị. `logo-mark.png` 423 KB vẫn nằm trong `public/brand/` nhưng **không trang nào gọi** (grep `logo-mark` chỉ còn `-160`; không có request tới nó) |

## Theo AC

| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| LOGO-AC1 Shop đầu trang | ✅ | Ảnh `frontend/e2e/shots/logo-qa2/{360,1280}-{home,shop,about,blog,shop-cart,shop-checkout,shop-orders,shop-item-…}-{top,sticky,full}.png` (48 ảnh, không commit). Hình rõ, không méo; nền xanh nằm trong ô trắng, thanh dính/nền trắng hiện hình trực tiếp (`1280-home-full.png`, `360-home-full.png`, `1280-shop-checkout-top.png`). 0 cuộn ngang, 0 lỗi console/pageerror ở 16 tổ hợp. Bấm logo/`aria-label` đã đạt lần 1, không đổi |
| LOGO-AC2 chân trang | ✅ | Ô trắng trên nền xanh đậm đúng: `1280-home-full.png`, `360-home-full.png` |
| LOGO-AC3 biểu tượng/chia sẻ | ✅ | Build mock với `NEXT_PUBLIC_SITE_URL=https://cangca-loc-staging.web.app`: `/` và `/about/` có `og:image` = `https://cangca-loc-staging.web.app/brand/og-image.png`; `<link rel=icon>` ico + 64 png, `apple-touch-icon` 180. Build `USE_MOCK=0` không đặt biến: `grep -c og:image` = 0 ở cả hai trang (đúng thiết kế). Ảnh trả 200 và là PNG |
| LOGO-AC4 ERP | ✅ | ERP mock cổng 3320: đăng nhập 360/1280 hiện logo 160 px ở ô 38 px, favicon + apple-touch trong `<head>`, 0 lỗi, 0 cuộn ngang; vào `/overview/` bằng `loc`/`demo1234`: thanh bên mở "Cá Về / Vận hành" (`erp-1280-app.png`), thu gọn chỉ còn hình (`erp-1280-collapsed.png`), ngăn kéo 360 (`erp-360-drawer.png`) |
| LOGO-AC5 ngoài đường thuận | ✅ | Xem "Kiểm lại B1". ERP chặn `/brand/**`: đăng nhập 10 lượt × 2 cỡ: 0 ảnh còn; sau đăng nhập chặn ảnh 1280/360: 0 ảnh |
| LOGO-AC6 hồi quy | ✅ | Bảng "Lệnh đã chạy": cổng kiểm chứng xanh; không thêm package (`git status` chỉ có file QA); request ra tên miền ngoài = `[]` (6 hàng `external`); ảnh đầu trang 14 KB |
| COLOR-AC1 màu gốc | ✅ | Token `--accent` đọc bằng `getComputedStyle(:root)` = `#00709e` (đúng màu mực logo ghi trong dev notes từ `logo-source.jpg`) |
| COLOR-AC2 bảng token | ✅ | Đọc thật từ trình duyệt: `--accent #00709e`, `--accent-hover #005e86`, `--accent-text #00628b`, `--accent-soft #e7f4fa`, `--focus #00709e`, `--brand-deep #063b54`, `--brand-deep-hover #042c3e`, `--brand-mid #0a5070`, `--on-brand-muted #d0eaf6`, `--surface-tint #f1f8fb`, `--accent-border #b5dcf0` — cùng góc màu ≈198°. Màu ngữ nghĩa giữ nguyên: `--good #157f3d`, `--warn #a85a07`, `--crit #c0312b` |
| COLOR-AC3 tương phản | ✅ | Em **không chép bảng dev**: script quét mọi nút văn bản của 8 trang × 2 cỡ, lấy `color` + nền thực (gộp lớp nền tổ tiên bằng computed style), tính WCAG. **108 cặp (chữ, nền, cỡ) khác nhau, 0 cặp rớt** (chữ thường ≥ 4,5; chữ lớn ≥ 3). Cặp thấp nhất 4,60 (chữ `--good` trên nền xanh lá nhạt, màu giữ nguyên). 17 cặp có token xanh, đo thật: trắng/`#00709e` 5,51 (nút "Chọn mua"); `#00628b`/`#e7f4fa` 6,00 (chip "Tất cả hải sản"); `#00628b`/`#f1f8fb` 6,27; `#00628b`/`#ffffff` 6,73; trắng/`#005e86` 7,13 ("Xem giỏ"); trắng/`#0a5070` 8,77 (nút Giỏ hàng); `#d0eaf6`/`#042c3e` 11,69; trắng/`#063b54` 11,92 ("Tìm"); trắng/`#042c3e` 14,63. Vòng focus thật (outline `rgb(0,112,158) 2px` khi bấm Tab) so với trắng 5,51 / canvas 5,33 (≥ 3). Chữ trên nền chuyển sắc (11 cặp không đo được bằng computed style): em tính ba mốc của `--brand-gradient`: trắng 13,88 / 11,92 / 8,77; chữ phụ `#d0eaf6` 11,09 / 9,53 / 7,01 — đều ≥ 4,5. Khớp bảng của dev |
| COLOR-AC4 không sót | ✅ | `grep -rniE "1f66d1|0e3a73|154d96|0b2f5e|1a57b5|1a5bc0|0a2c59|ebf2fe|bfd6fa|d6e4fa|f3f7fd|e6ecf5|f8fafd|fafcff"` trên `frontend/{app,components,features,lib,public}`: 0 kết quả; dạng `rgb(…)` cũ: 0; `out/` build mock: 0. Xem Low L1 về tài liệu thiết kế |
| COLOR-AC5 nhìn thật | ✅ | 8 trang × 360/1280 (kèm trang chi tiết món), ảnh `logo-qa2/…`: logo và đầu trang, banner, nút, chip, thanh tiến trình, thẻ tổng tiền, chân trang đồng một họ xanh biển; không chỗ chìm chữ; 0 cuộn ngang, 0 lỗi console. Màu xanh lá/cam/xanh dương của ô danh mục mock là ảnh minh hoạ giả của dữ liệu mock |
| COLOR-AC6 hồi quy | ✅ | Bảng "Lệnh đã chạy" |
| Chế độ tối | ✅ (không có) | `app/globals.css:7` `color-scheme: light`; không có `prefers-color-scheme` nào trong `app/components/features` → Shop không có chế độ tối, không có gì để kiểm. Token tối chỉ ở `DESIGN.md` (đã đổi cùng họ) |

## Ngoại lệ & biên (≥ 3 ca ngoài đường thuận)

| Ca | Kết quả | Bằng chứng |
|---|---|---|
| E1 ảnh logo trả HTTP 200 nhưng nội dung hỏng (không phải PNG) | ✅ | 84 lượt (7 trang × 2 cỡ × 6), 0 ảnh còn, chữ còn (`garbage200` trong `logo.json`) |
| E2 lỗi đến muộn sau hydrate (`late_abort`) | ✅ | 84 lượt, 0 ảnh vỡ — đây là đúng khe hở của B1 cũ |
| E3 tải chậm: `/brand/*` mất 1,5 s | ✅ | Giữa chừng và sau khi tải xong, `broken=0`, chữ luôn hiện. Dịch bố cục do logo ≈ 0 (`CLS` của riêng nguồn `LogoSlot` chỉ 0,001 khi ảnh hỏng; chế độ thường/chậm không có nguồn nào thuộc `LogoSlot`). Xem Low L3 về CLS tổng của trang chủ |
| E4 bỏ chặn rồi tải lại | ✅ | Logo quay lại đủ 4 thẻ, `broken=0` (không kẹt ở chế độ "hỏng" từ phiên cũ) |
| E5 điều hướng client lúc đang chặn | ✅ | `/shop/` → bấm `/about/`: 0 ảnh, chữ còn |
| E6 giỏ có hàng + trang đặt hàng/tra đơn | ✅ | Giỏ 1 dòng giả (localStorage) ở `/shop/cart/`, `/shop/checkout/`; trang `/shop/orders/` có logo và chữ |
| E7 chặn ảnh ERP sau đăng nhập, 360 và 1280 | ✅ | `erp-{1280,360}-blocked-*`: `imgs=0`, chữ "Cá Về" còn ở 1280 |

## Phân quyền · Rò giá vốn · Rò dữ liệu cá nhân
Lô chỉ đổi biểu tượng và màu, không đụng API. e2e `general_rules` và `full_flow` có quét rò dữ liệu cá nhân và giá vốn: PASS. Ảnh chụp chỉ dùng dữ liệu mock giả (tên `Nguyễn Văn A`, SĐT `0900000000`).

## Nhận xét Low (không chặn)
- **L1** Tài liệu thiết kế `doc/design/shop/{SO-CHUAN,COMPONENTS,UI-RULES,README,DOI-CHIEU-CODE}.md`, các màn `doc/design/shop/screens/*.dc.html`, `doc/decisions.md` và hướng dẫn AI `.claude/agents/{fe-dev,ux-designer,mkt-brand}.md`, `.claude/skills/caveve-ui/SKILL.md` vẫn ghi `#1F66D1`/`#0E3A73`… (`grep -rli`). `DESIGN.md` đã đổi. Không phải code nên COLOR-AC4 vẫn đạt, nhưng AI dev sau đọc các file này sẽ dựng lại xanh cũ → đề nghị điều phối cập nhật (việc tài liệu, ngoài phạm vi QA).
- **L2** ERP vẫn xanh dương cũ (`Xem tất cả`, chip trạng thái ở `erp-1280-app.png`): đúng quyết định "ERP không đổi trong lô này" của Duy. Ghi để biết Shop và ERP đang hai tông xanh khác nhau.
- **L3** Trang chủ mock: CLS 0,13 ở 1280 và 0,50 ở 360 do `HomeScreen`/`ShopHeader` (khung xương rồi nội dung), giống hệt khi chặn hay không chặn ảnh logo → không do logo, có từ trước.
- Giữ lại từ lần 1: chưa kiểm trên iPhone thật (thêm vào màn hình chính) và Zalo/Facebook thật, chỉ kiểm thẻ HTML; `logo-mark.png` 423 KB vẫn nằm trong `public/brand/` (không ai gọi, có thể xoá khi dọn).

## Lệnh đã chạy (kèm kết quả)
- Môi trường: `cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt` → Django **5.2.18**; cổng 8000/3000/3100 trống trước và sau.
- `cd frontend && npm ci` (`found 0 vulnerabilities`) `&& npx tsc --noEmit` (`TSC_OK`) `&& NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build` → thành công (10 route tĩnh, First Load JS chung 103 kB).
- `cd erp-console && npm ci` (0 vulnerabilities) `&& npx tsc --noEmit` (`TSC_OK`) `&& npm test` → `Test Files 121 passed (121)`, `Tests 1399 passed (1399)` `&& npm run build` → thành công.
- `python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow` → `general_rules: 205 đạt, 0 lỗi, 1 bỏ qua` (axe-core không có sẵn); `full_flow: 135 đạt, 0 lỗi, 0 bỏ qua`; `EXIT=0`.
- `python3 frontend/e2e/shop_logo_fallback.py` → 8 hàng × 25 lượt `25/25`, `KẾT LUẬN: PASS`.
- `python3 frontend/e2e/logo_qa2.py --out <build mock> --part logo|color|shots` (script mới, cổng 3310; ERP kiểm bằng script cùng thư viện ở cổng 3320). Bản build mock: `NEXT_PUBLIC_USE_MOCK=1 NEXT_PUBLIC_SITE_URL=https://cangca-loc-staging.web.app npm run build` ở `frontend/` và `NEXT_PUBLIC_USE_MOCK=1` ở `erp-console/`.
- `python3 scripts/check_naming.py` → `OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới`.
- Ảnh chụp ở `frontend/e2e/shots/logo-qa2/` (trong `.gitignore`, không commit).

## API ngoài đã dùng
- Playwright Python (`sync_playwright`, `new_context`, `page.route`/`route.abort`/`fulfill`/`continue_`, `page.evaluate`, `add_init_script`, `PerformanceObserver` `layout-shift`, `screenshot`) — thư viện cài sẵn `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/site-packages/playwright/`.
- Khoá giỏ `cangcaloc_cart_v1` và đăng nhập mock `loc`/`demo1234`: `frontend/e2e/shop_design_screens.py:106`, `erp-console/features/auth/components/LoginScreen.tsx:141`. Nhãn nút ERP `Thu gọn menu`/`Mở menu`: `erp-console/shared/ui/shell/Sidebar.tsx:30`.
