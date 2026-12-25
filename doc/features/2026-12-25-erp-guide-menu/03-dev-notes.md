# Ghi chú triển khai FE — Mục "Hướng dẫn sử dụng" trong ERP (HD-2)

```mermaid
flowchart TD
  A["Nhân viên đăng nhập vào màn vận hành"] --> B{"Bấm từ đâu?"}
  B -- "Chân menu trái hoặc ngăn kéo điện thoại" --> C["Mở tài liệu hướng dẫn ở thẻ mới"]
  B -- "Dòng trong menu tài khoản góc phải" --> C
  C --> D["Đóng ngăn kéo hoặc menu tài khoản nếu đang mở"]
  D --> E["Giữ nguyên màn đang làm trên thẻ vận hành"]
```

## FE (`HD-2` — Mở tài liệu hướng dẫn từ ERP)

**Lệch thiết kế:** không có (điều phối viên đã chốt qua Orca dùng icon `help` có sẵn trong tập con font tự host thay cho `menu_book` để không đụng `public/fonts/` và `scripts/subset-material-symbols.py`, đồng thời đã cập nhật `02-stories.md` trên `main`).

### Đã thực hiện
1. **Khai báo hằng số một nguồn duy nhất (`erp-console/shared/lib/nav.ts`)**:
   - Thêm `GUIDE_URL = "/guide/"`, `GUIDE_LABEL = "Hướng dẫn sử dụng"`, `GUIDE_ICON = "help"`.
   - Không thêm vào `ViewKey`, `NAV` hay `ACTIVE_NAV_KEYS` vì `/guide/` là tài liệu tĩnh cùng site ERP (không đi qua Next router, không bọc `ViewGuard`, không xuất hiện trong `CommandSearch` hay thanh menu đáy điện thoại, không đổi thứ tự hoặc quyền của 30 mục cũ — `AC2`, `AC3`, `AC4`).
2. **Khu chân menu trái & ngăn kéo điện thoại (`erp-console/shared/ui/shell/Sidebar.tsx`, `erp-console/shared/ui/globals.css`)**:
   - Thêm khối `<div className="rail-foot">` ngay sau `</nav>` bên trong `<aside id="rail-left">`, tách khỏi các nhóm nghiệp vụ bằng đường kẻ mảnh `1px solid var(--border)` và luôn hiện cho mọi vai đăng nhập vào được ERP (kể cả `superuser` không nhóm — `AC1`).
   - Dùng thẻ `<a>` thường với `href={GUIDE_URL}`, `target="_blank"`, `rel="noopener"`, không bao giờ gắn `aria-current` hay class `active` (`AC2`, `AC4`).
   - Ở trạng thái thu gọn 60 px: ẩn `.nav-label` theo luật `.rail-left.collapsed .nav-label`, căn giữa ô bấm 36×34 px và gắn `title={GUIDE_LABEL}` + `aria-label={GUIDE_LABEL}` giống các mục menu hiện có (`AC1`).
   - Dưới 768 px (ngăn kéo điện thoại `open = true`): vùng bấm cao tối thiểu `var(--tap)` (44 px), chừa `env(safe-area-inset-bottom)`, và khi bấm tự gọi `onCloseDrawer` để lúc nhân viên quay lại thẻ ERP không còn lớp phủ ngăn kéo che màn đang làm (`AC3`).
   - CSS `.rail-foot` trong `globals.css` chỉ dùng token sẵn có trong `tokens.css`, không có mã màu hex rời.
3. **Menu tài khoản góc phải trên (`erp-console/shared/ui/shell/AvatarMenu.tsx`)**:
   - Thêm dòng `<a href={GUIDE_URL} target="_blank" rel="noopener" role="menuitem" className="am-item" tabIndex={-1} onClick={() => setOpen(false)}>` ngay trước nút `Đăng xuất`, dùng chung hằng `GUIDE_URL`, `GUIDE_LABEL`, `GUIDE_ICON` (`AC2`, `AC3`, `AC4`).
   - Nhờ `role="menuitem"` và `tabIndex={-1}`, bộ điều hướng bàn phím sẵn có (`ArrowDown`, `ArrowUp`, `Home`, `End`, `Escape`, `Tab`) tự động bao gồm dòng mới và đóng menu khi bấm (`AC3`).
   - Bổ sung prop tuỳ chọn `defaultOpen?: boolean` (mặc định `false`) phục vụ dựng kiểm thử đơn vị SSR/static markup.
4. **Kiểm thử đơn vị (`AC5`)**:
   - `erp-console/shared/lib/nav.test.ts`: kiểm tra bộ hằng `GUIDE_URL`, `GUIDE_LABEL`, `GUIDE_ICON`; xác nhận `NAV` giữ nguyên 30 mục, `ACTIVE_NAV_KEYS` giữ nguyên 16 mục, `menuItems`/`visibleNav` không chứa `/guide/` và `navMatch("/guide/")` trả `undefined`.
   - `erp-console/shared/ui/shell/Sidebar.test.ts`: kiểm tra vị trí `.rail-foot` sau `</nav>` (dưới nhóm Quản trị), thẻ `<a>` thường (không qua `next/link`), `target="_blank"`, `rel="noopener"`, hiển thị cho đủ các vai (`owner`, `manager`, `warehouse_staff`, `delivery_staff`, `customer_service`, `superuser` không nhóm và danh sách mục rỗng), `title`/`aria-label` khi thu gọn 60 px, đóng ngăn kéo khi `open = true`, không có `aria-current`/`active`, không xuất hiện trong `CommandSearch`, và quét nguồn `Sidebar.tsx` + `AvatarMenu.tsx` không viết cứng `"/guide/"`.
   - `erp-console/shared/ui/shell/AvatarMenu.test.ts`: kiểm tra trạng thái đóng mặc định, thứ tự các dòng `role="menuitem"` khi có/không có `AI của tôi` và `Tài khoản của tôi`, thuộc tính thẻ `<a>` thường mở thẻ mới, thanh `.bottom-nav` trên `Shell` không thêm ô hướng dẫn ở cả trường hợp tràn (>5 mục) lẫn không tràn, và `Shell` không bao giờ đánh dấu `aria-current`/`active` cho `/guide/`.
5. **Ảnh chụp giao diện bằng Playwright (`AC5`, bản build mock dữ liệu giả)**:
   - `doc/features/2026-12-25-erp-guide-menu/anh/erp-1280-sidebar-expanded.png` — màn 1280×800, menu trái mở rộng 240 px, khu chân menu tách dưới nhóm Quản trị.
   - `doc/features/2026-12-25-erp-guide-menu/anh/erp-1280-sidebar-collapsed.png` — màn 1280×800, menu trái thu gọn 60 px chỉ hiện icon `help` kèm tooltip/`aria-label`.
   - `doc/features/2026-12-25-erp-guide-menu/anh/erp-360-drawer-open.png` — màn 360×740, ngăn kéo điện thoại đang mở có mục "Hướng dẫn sử dụng" ở chân ngăn kéo.
   - `doc/features/2026-12-25-erp-guide-menu/anh/erp-360-avatar-menu.png` — màn 360×740, menu avatar đang mở có dòng "Hướng dẫn sử dụng" (đồng thời thanh menu đáy giữ nguyên 4 mục + "Thêm").

### File đã sửa & tạo mới
- Sửa:
  - `erp-console/shared/lib/nav.ts`
  - `erp-console/shared/lib/nav.test.ts`
  - `erp-console/shared/ui/shell/Sidebar.tsx`
  - `erp-console/shared/ui/shell/Sidebar.test.ts`
  - `erp-console/shared/ui/shell/AvatarMenu.tsx`
  - `erp-console/shared/ui/globals.css`
- Mới:
  - `erp-console/shared/ui/shell/AvatarMenu.test.ts`
  - `doc/features/2026-12-25-erp-guide-menu/03-dev-notes.md`
  - `doc/features/2026-12-25-erp-guide-menu/anh/erp-1280-sidebar-expanded.png`
  - `doc/features/2026-12-25-erp-guide-menu/anh/erp-1280-sidebar-collapsed.png`
  - `doc/features/2026-12-25-erp-guide-menu/anh/erp-360-drawer-open.png`
  - `doc/features/2026-12-25-erp-guide-menu/anh/erp-360-avatar-menu.png`

### API ngoài đã dùng (đối chiếu file nguồn)
- `createElement`, `createRef`, `isValidElement`, `useState`, `HTMLAttributes.rel`, `AnchorHTMLAttributes` (`href`, `target`) (`react`): `erp-console/node_modules/@types/react/index.d.ts:529,572,1569,1883,2945,3126`
- `renderToStaticMarkup` (`react-dom/server`): `erp-console/node_modules/@types/react-dom/server.d.ts:92`
- `describe`, `expect`, `it`, `vi` (`vi.fn`, `vi.mock`) (`vitest`): `erp-console/node_modules/vitest/dist/index.d.ts:538,645,841,978,1001,1074`
- `readFileSync` (`node:fs`), `resolve` (`node:path`): `erp-console/node_modules/@types/node/fs.d.ts:2914`, `erp-console/node_modules/@types/node/path.d.ts:96`
- `sync_playwright`, `expect` (`playwright.sync_api` — chỉ chạy script chụp ảnh tạm ngoài repo): `/Library/Frameworks/Python.framework/Versions/3.11/lib/python3.11/site-packages/playwright/sync_api/__init__.py:88,99`

### Cổng kiểm chứng (20 dòng cuối mỗi lệnh)

#### 1. `cd erp-console && npm ci`
```text
added 204 packages, and audited 205 packages in 4s

81 packages are looking for funding
  run `npm fund` for details

found 0 vulnerabilities
```

#### 2. `cd erp-console && npx tsc --noEmit`
```text
(exit 0, không có lỗi kiểu)
```

#### 3. `cd erp-console && npm test`
```text
     ✓ BE từ chối chuỗi rỗng ở ngưỡng (mock giống BE: số không hợp lệ -> 400) 506ms
   ✓ SR-AIS-03: lưu không làm mất cấu hình nhóm (6)
     ✓ nền: nhóm Thu mua OFF làm mọi lệnh của nhóm OFF 757ms
     ✓ đổi 1 lệnh rồi lưu bằng buildMyConfigPayload: mọi lệnh khác giữ nguyên mức, nhóm vẫn OFF 1257ms
     ✓ không đổi gì rồi lưu: không lệnh nào đổi mức (đặc biệt không OFF -> C/A) 1262ms
     ✓ ghi lại đủ cả nhóm chưa cấu hình: giá trị gửi bằng đúng giá trị mặc định nên mức không đổi 762ms
     ✓ tái hiện lỗi cũ: lưu KHÔNG kèm groups thì BE đặt lại group_levels = {} và lệnh OFF thành C 1263ms
   ✓ B1: ô ngưỡng theo cờ supports_limits, không theo việc limits đang có khoá (5)
     ✓ xoá cả hai ô rồi lưu qua mock: BE trả limits null nhưng supports_limits vẫn true nên ô còn để nhập lại 507ms
   ✓ B2: thông báo lỗi lưu nêu rõ lệnh nào (5)
     ✓ qua mock thật: lệnh ngoài quyền gửi lên -> 400 BR-AI-19, thông báo nêu id lệnh sai (mock trải errors như BE) 508ms

 Test Files  130 passed (130)
      Tests  1502 passed (1502)
   Start at  22:08:11
   Duration  8.33s (tests 57%, transform 25%, import 15%, worker 2%)

    Isolate  130 workers spawned · ~84ms startup each (spawn + environment, per file)
             at least ~1.48s faster with isolate: false — reuses workers across files instead of one per file
```

#### 4. `cd erp-console && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build`
```text
├ ○ /set-password                        2.84 kB         117 kB
├ ○ /staff                               8.96 kB         144 kB
├ ○ /staff/detail                        7.09 kB         148 kB
├ ○ /stocktake                           9.62 kB         130 kB
├ ○ /stocktake/detail                    9.81 kB         147 kB
├ ○ /stocktake/edit                        141 B         132 kB
├ ○ /stocktake/new                         143 B         132 kB
├ ○ /suppliers                           9.67 kB         135 kB
├ ○ /suppliers/detail                    5.29 kB         151 kB
├ ○ /vouchers                            7.63 kB         152 kB
├ ○ /vouchers/edit                         208 B         152 kB
└ ○ /vouchers/new                          207 B         152 kB
+ First Load JS shared by all             103 kB
  ├ chunks/1255-1886d13c927fe969.js      46.4 kB
  ├ chunks/4bd1b696-100b9d70ed4e49c1.js  54.2 kB
  └ other shared chunks (total)          2.81 kB

○  (Static)  prerendered as static content
```

#### 5. `python3 scripts/check_naming.py`
```text
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/ItemGroupModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/PricingRuleForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/SetPriceModal.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: cảnh báo: không phân tích trọn vẹn erp-console/features/catalog/components/VoucherForm.tsx (JSX/ngoặc lạ), có thể sót tên.
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
```

### Giả định & việc còn lại
- Giả định: không có.
- Việc còn lại: QA nghiệm thu độc lập và khi deploy staging/production đảm bảo tài liệu tĩnh `/guide/` (HD-1, `scripts/guide_doc/publish_guide.py`) được xuất kèm lên site ERP.
