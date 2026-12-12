# Thay logo thật trên Shop — Ghi chú dev (LOGO-AC1, AC2, AC3, AC5, AC6)

```mermaid
flowchart LR
  A["Bộ ảnh logo đã tách sẵn"] --> B["Đầu trang và chân trang Shop"]
  A --> C["Biểu tượng tab và màn hình chính"]
  A --> D{"Có cấu hình tên miền Shop?"}
  D -- "có" --> E["Xuất ảnh chia sẻ với đường dẫn đầy đủ"]
  D -- "chưa có" --> F["Không xuất ảnh chia sẻ để tránh sai tên miền"]
```

## Đã làm gì

- **`frontend/components/LogoSlot.tsx` + `LogoSlot.module.css` (LOGO-AC1, AC2, AC5, AC6):**
  - Đặt `src` mặc định là `/brand/logo-mark.png` (hình cô bán cá, nền trong suốt), giữ nguyên chữ "Cá Về" và câu phụ "Từ cảng về bếp nhà bạn" (khi bật `showTagline`), giữ `aria-label="Cá Về — trang chủ"`, ảnh có `width`/`height` cố định theo `size` (28, 30, 36, 40), `alt=""`, `decoding="async"`.
  - Ở `tone="brand"` (nền xanh đậm đầu trang H1 điện thoại, đầu trang máy tính đầy đủ và chân trang F1): đặt ảnh logo trong ô nền trắng `var(--surface)`, đệm 2 px, bo góc theo token (`--radius-md` ở 28/30 px, `--radius-lg` ở 36/40 px) và bóng nhẹ `var(--shadow-xs)` để hình xanh nổi rõ, không chìm vào nền xanh.
  - Ở `tone="light"` (thanh dính nền trắng H2 điện thoại và đầu trang rút gọn máy tính): hiển thị trực tiếp hình nền trong suốt trên nền trắng.
  - Giữ cơ chế `onError` lùi về chỉ còn chữ "Cá Về" (ẩn hoàn toàn thẻ `<img>`, không để lại ô trắng trống) và bổ sung kiểm `imgRef.current.complete && naturalWidth === 0` sau khi hydrate để bắt cả trường hợp ảnh tĩnh báo lỗi mạng trước khi React gắn sự kiện.
- **`frontend/components/ShopHeader.tsx` và `frontend/components/ShopFooter.tsx`:**
  - Gỡ prop tạm `logoSrc` không còn nơi nào truyền để mọi biến thể đầu trang (`MobileHome` H1 + thanh dính H2, `MobileSticky` H2, `DesktopFull`, `DesktopCompact`) và chân trang (`ShopFooter` F1) dùng thống nhất mặc định của `LogoSlot`.
- **`frontend/lib/siteUrl.ts` (mới, điều phối duyệt) + `frontend/.env.example` + `frontend/app/layout.tsx`, `page.tsx`, `about/page.tsx` (LOGO-AC3):**
  - Khai `metadata.icons` ở `layout.tsx` với `/brand/favicon.ico`, `/brand/favicon-64.png` (64×64) và `apple` `/brand/apple-touch-icon.png` (180×180).
  - Đọc `NEXT_PUBLIC_SITE_URL` tập trung ở `frontend/lib/siteUrl.ts` (bỏ dấu `/` cuối, chỉ nhận `http:`/`https:`). Khi biến có giá trị: đặt `metadataBase` và xuất `openGraph.images` (`/brand/og-image.png`, 1200×630) ở `layout.tsx`, `page.tsx` và `about/page.tsx` thành URL tuyệt đối đúng môi trường. Khi biến để trống (máy dev / kiểm thử cục bộ): không đặt `metadataBase` và không xuất `og:image` để tránh lọt `http://localhost:3000` hay nhầm tên miền giữa staging và production.
  - Bổ sung chú thích tiếng Việt cho `NEXT_PUBLIC_SITE_URL=` trong `frontend/.env.example`.

## Ảnh nào dùng ở đâu trên Shop

| Tệp trong `frontend/public/brand/` | Vị trí sử dụng | Cỡ hiển thị / khai báo |
|---|---|---|
| `logo-mark.png` | Đầu trang điện thoại H1 (`MobileHome`, nền xanh, ô trắng) | 30×30 px |
| `logo-mark.png` | Thanh dính đầu trang điện thoại H2 (`MobileHome` khi cuộn, `MobileSticky`, nền trắng) | 28×28 px |
| `logo-mark.png` | Đầu trang máy tính đầy đủ (`DesktopFull`, nền xanh, ô trắng) | 40×40 px |
| `logo-mark.png` | Đầu trang máy tính rút gọn (`DesktopCompact` ở giỏ/đặt hàng/thanh toán, nền trắng) | 36×36 px |
| `logo-mark.png` | Chân trang đầy đủ (`ShopFooter` F1, nền xanh, ô trắng) | 36×36 px |
| `favicon.ico`, `favicon-64.png` | `metadata.icons.icon` trong `app/layout.tsx` (tab trình duyệt) | 16/32/48 ICO, 64×64 PNG |
| `apple-touch-icon.png` | `metadata.icons.apple` trong `app/layout.tsx` (thêm vào màn hình chính iPhone) | 180×180 PNG |
| `og-image.png` | `openGraph.images` trong `app/layout.tsx`, `app/page.tsx`, `app/about/page.tsx` (khi có `NEXT_PUBLIC_SITE_URL`) | 1200×630 PNG |

## Ảnh chụp kiểm tra (`frontend/e2e/shots/logo-that/`, không commit)

- **Trước khi thay (`before-*`):** `before-{360,1280}-{home,shop,about}-{top,sticky,footer}.png`, `before-1280-cart-top.png`.
- **Sau khi thay (`after-*`):** `after-{360,1280}-{home,shop,about}-{top,sticky,footer}.png`, `after-1280-cart-top.png`.
- **Ca ngoài đường thuận — chặn `/brand/*` (`LOGO-AC5`):** `after-{360,1280}-home-blocked-brand.png`, `after-{360,1280}-home-blocked-brand-footer.png` — thẻ `<img>` tự gỡ (0 ảnh vỡ, 0 ô trắng trống), chữ "Cá Về" hiển thị bình thường, 0 lỗi JS console.

## Còn lại cho bước deploy

- Khi build staging/production, truyền thêm `NEXT_PUBLIC_SITE_URL=https://cangca-loc-staging.web.app` (staging) hoặc `NEXT_PUBLIC_SITE_URL=https://cangca-loc.web.app` (production) để sinh thẻ `og:image` tuyệt đối (điều phối cập nhật `doc/ops/moi-truong.md` và lệnh deploy).
