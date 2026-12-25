# QA — Mục "Hướng dẫn sử dụng" trong ERP (HD-2) · lần 1 · 2026-12-25

```mermaid
flowchart TD
  A["Gộp code dev edf0e24"] --> B["Build bản mock, chạy trình duyệt thật"]
  B --> C["Kiểm AC1 đến AC4 theo vai, 1280 và 360"]
  C --> D["Ca ngoài đường thuận: thu gọn, màn thấp, 640 đến 767, mật khẩu tạm"]
  D --> E["Mở trang thật trên staging, chỉ đọc"]
  E --> F["Chạy lại cổng kiểm chứng"]
  F --> G{"Đạt hết?"}
  G -- "đạt" --> H["APPROVED"]
```

## Kết luận: APPROVED — AC1–AC5 đều có bằng chứng chạy thật, không có lỗi chặn

## Tổng: 93 ca · ✅ 93 · ❌ 0 · ⏸ 0
(88 ca Playwright trên bản mock + 1 ca đích staging (3 kiểm) + 4 lệnh cổng kiểm chứng.)

Ghi chú: không có ghi chú rủi ro mức Low trở lên về code sản phẩm. Hai điểm phụ ở mục "Lưu ý" bên dưới không chặn.

## Cách kiểm
- Code: nhánh `DuyduyFedev46/claude-guide-menu-fe` commit `edf0e24` gộp cục bộ vào worktree QA.
- Bản build tĩnh `NEXT_PUBLIC_USE_MOCK=1`, phục vụ bằng máy chủ tĩnh tạm ở cổng **3317** (không đụng 8000/3000/3100), đã tắt sau khi xong.
- Playwright Python (Chromium headless), script tạm `/tmp/qa-hd2/qa.py` (ngoài repo). Tài khoản mock dữ liệu giả: `loc` (owner), `ql1` (manager), `kho1` (warehouse_staff + delivery_staff), `giao1` (delivery_staff, trang chủ my-deliveries), `cs1` (customer_service), `admin` (superuser không nhóm), `kho5` (mật khẩu tạm).
- Chờ theo điều kiện (font tải xong, ngăn kéo trượt xong), không chấm đạt bằng ngủ cố định.

## Theo AC
| Mã AC | Kết quả | Bằng chứng |
|---|---|---|
| AC1 mục ở chân menu, mọi vai | ✅ | 6 vai (`loc`, `ql1`, `kho1`, `giao1`, `cs1`, `admin`) đều thấy đúng 1 mục "Hướng dẫn sử dụng" trong `#rail-left .rail-foot`, nằm dưới `<nav>` (dưới nhóm Quản trị), không nằm trong danh sách mục nghiệp vụ. Ảnh `qa-1280-expanded-owner.png` |
| AC1 thu gọn 60 px | ✅ | Bấm "Thu gọn menu": rail rộng ≤ 64 px, chữ ẩn, icon `help` hiện, ô nằm gọn trong rail, `title` và `aria-label` = "Hướng dẫn sử dụng". Ảnh `qa-1280-collapsed-owner.png` |
| AC2 thẻ `<a>`, mở thẻ mới | ✅ | Cả 6 vai: `href="/guide/"`, `target="_blank"`, `rel="noopener"`. Bấm thật bằng Playwright bắt popup: thẻ mới có URL `/guide/`, thẻ ERP giữ nguyên URL và còn menu, tổng 2 thẻ |
| AC3 menu avatar | ✅ | Dòng mới nằm giữa "Tài khoản của tôi" và "Đăng xuất" (`a[href="/guide/"]`, `_blank`, `noopener`). Bàn phím: Enter mở menu, ArrowDown tới dòng, Enter mở thẻ mới và menu đóng, thẻ ERP giữ URL; Esc đóng menu và trả focus về nút avatar. Ảnh `qa-1280-avatar-menu.png` |
| AC3 360 px | ✅ | `loc` và `giao1`: mở ngăn kéo thấy mục ở chân ngăn kéo (cao ≥ 44 px, nằm trong viewport), bấm mở thẻ mới và ngăn kéo tự đóng; menu avatar 360 px có dòng, không tràn viewport; thanh menu đáy (`.bottom-nav`) không có ô "Hướng dẫn". Ảnh `qa-360-drawer-loc.png`, `qa-360-drawer-giao1.png`, `qa-360-avatar-menu.png` |
| AC4 không "đang chọn", không ở ô tìm | ✅ | Không có `aria-current`, không class `active` ở cả 6 vai. Ô tìm màn (Ctrl+K): gõ "hướng dẫn" ra "Không có màn nào khớp." (ảnh `qa-1280-cmdk-huongdan.png`). Danh sách mục menu nghiệp vụ không chứa "Hướng dẫn"; `git diff` của `nav.ts` chỉ thêm 3 hằng, không đụng bảng `NAV` nên thứ tự/quyền mục cũ không đổi. Thứ tự menu `loc` quan sát: Tổng quan, Đơn & tiền, Khách hàng, Gọi xác nhận, Giao hàng, Mua hàng, Kho & lô, Danh mục & giá, Mã giảm giá, Nhân sự, Phân quyền (đúng thu gọn EM-1) |
| AC5 test + ảnh | ✅ | `npm test`: 130 file, 1502 test xanh; `tsc` exit 0; build exit 0. Ảnh 1280 (mở rộng, thu gọn) và 360 (ngăn kéo, avatar) lưu ở `anh/qa-*.png` |

## Ngoại lệ & biên
| Ca | Kết quả | Bằng chứng |
|---|---|---|
| Thu gọn + màn thấp 1280×600 | ✅ | Chân menu trong viewport. Ảnh `qa-1280x600-low-expanded.png` |
| Mở rộng + màn thấp 1280×600 | ✅ | `#rail-left-nav` cuộn được (`overflow-y` auto), cuộn hết thì mục cuối không bị chân đè, chân trong viewport |
| Điện thoại ngang 640×360 | ✅ | Ngăn kéo: chân thấy được, trong viewport, mục cuối không bị đè. Ảnh `qa-640x360-menu.png` |
| 767×400 (sát ngưỡng 768) | ✅ | Như trên. Ảnh `qa-767x400-menu.png` |
| 768×500 (ngay trên ngưỡng, rail cố định) | ✅ | Chân thấy được, không đè mục cuối. Ảnh `qa-768x500-menu.png` |
| Vai không có mục nào ngoài trang chủ (`giao1`) | ✅ | Vẫn thấy mục ở cả 1280 và 360 |
| `admin` (superuser không nhóm) | ✅ | Thấy mục, `href/target/rel` đúng |
| Người phải đổi mật khẩu tạm (`kho5`) | ✅ | Đăng nhập chuyển sang `/set-password/`, màn này không có khung menu (không có `#rail-left`) nên không có mục HDSD; vào thẳng `/overview/` bị đẩy lại `/set-password/`. Hành vi cũ không đổi. Ảnh `qa-1280-kho5-set-password.png` |
| Console trình duyệt | ✅ | Không lỗi console ở 6 vai (1280). Lần đầu có `ERR_CONNECTION_RESET` do máy chủ tĩnh Python mặc định rớt kết nối, đổi sang máy chủ tĩnh đa luồng thì hết; lỗi của công cụ chạy thử, không phải của sản phẩm |

## Đích thật (chỉ đọc)
| Ca | Kết quả | Bằng chứng |
|---|---|---|
| `https://cangca-erp-staging.web.app/guide/` | ✅ | HTTP 200, `text/html`, tiêu đề "Hướng dẫn sử dụng Cá Về — Nội bộ", **381/381 ảnh** có `naturalWidth > 0` (không ảnh vỡ). Ảnh `qa-staging-guide-1280.png`, `qa-staging-guide-360.png` |

## Phân quyền (Group × thấy mục)
| Vai | Thấy ở chân menu | Thấy ở menu avatar |
|---|---|---|
| owner (`loc`) | ✅ | ✅ |
| manager (`ql1`) | ✅ | — chưa chụp riêng (cùng component) |
| warehouse_staff + delivery_staff (`kho1`) | ✅ | — |
| delivery_staff (`giao1`) | ✅ (1280 và 360) | — |
| customer_service (`cs1`) | ✅ | — |
| superuser không nhóm (`admin`) | ✅ | — |
| Chưa đăng nhập | không có khung menu | — |
Dòng menu avatar là cùng một component `AvatarMenu` cho mọi vai; đã kiểm bằng `loc` ở 1280 và 360.

## Rò giá vốn · Rò dữ liệu cá nhân
- Tính năng chỉ thêm liên kết tĩnh tới `/guide/`: không gọi API, không đọc/ghi `localStorage`, không đưa dữ liệu vào URL. ✅ (đọc diff: `GUIDE_URL` là hằng chuỗi, `<a>` thường.)
- Ảnh QA chỉ dùng tài khoản và dữ liệu giả của mock. Tài liệu `/guide/` trên staging nằm ngoài phạm vi HD-2 (HD-1), chỉ xác nhận tải được.

## Hồi quy
- 1502 test của erp-console xanh (gồm Sidebar, AvatarMenu, nav).
- Các mục menu cũ vẫn hiển thị đủ theo vai và đúng thứ tự, thu gọn/mở rộng, ngăn kéo, ô tìm màn, trang đặt mật khẩu tạm vẫn chạy như trước.

## Lỗi
Không có lỗi chặn.

### Lưu ý (không chặn, ghi nhận)
1. **N1 · Low:** lần chạy đầu tiên của lệnh `npm run build` (cổng kiểm chứng) báo "Build failed because of webpack errors" ở bước `next/font/google` tải font `JetBrains_Mono`; chạy lại ngay cùng lệnh thì exit 0. Nguyên nhân là mạng khi tải Google Fonts lúc build (không liên quan thay đổi HD-2). Cần mạng ổn định khi build CI/deploy.
2. **N2 · Low:** menu avatar chỉ kiểm sâu bằng vai `loc`; 5 vai còn lại dùng cùng component nên coi như tương đương, chưa chụp riêng.

## Lệnh đã chạy (kèm output tóm tắt)
```
git merge --no-edit DuyduyFedev46/claude-guide-menu-fe        → merge cục bộ, không push
cd erp-console && npm ci                                      → added 204 packages … found 0 vulnerabilities (exit 0)
npx tsc --noEmit                                              → exit 0, không lỗi
npm test                                                      → Test Files 130 passed (130) · Tests 1502 passed (1502) · exit 0
NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build
                                                              → lần 1: lỗi tải Google Font (xem N1); lần 2: exit 0,
                                                                "○ (Static) prerendered as static content", /vouchers/new 208 B
NEXT_PUBLIC_USE_MOCK=1 npm run build → máy chủ tĩnh cổng 3317 → python3 -I /tmp/qa-hd2/qa.py  → 88/88 PASS
python3 -I /tmp/qa-hd2/staging.py                             → 200, 381/381 ảnh hiển thị
```
Cổng kiểm chứng cuối: `npm ci` (exit 0) · `tsc` (exit 0) · `npm test` (1502 xanh) · build (exit 0, lần chạy lại).
`Ran N tests … OK` chỉ áp dụng cho test Django; HD-2 chỉ có FE nên không chạy backend.
