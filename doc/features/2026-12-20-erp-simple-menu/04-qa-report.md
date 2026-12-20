# QA — Menu ERP gọn (EM-1) · lần 1 · 2026-12-20

```mermaid
flowchart TD
  A["Đăng nhập từng vai trên trình duyệt"] --> B["So menu cũ với menu mới"]
  B --> C["Thử ô tìm nhanh và trang Tài khoản"]
  C --> D["Gõ thẳng địa chỉ trang đã ẩn"]
  D --> E{"Đạt tiêu chí?"}
  E -- "đạt" --> F["Chuyển điều phối gộp"]
  E -- "chưa đạt" --> G["Giao lại dev"]
```

## Kết luận: APPROVED

Đạt ở cấu hình đang dùng (giao diện AI tắt). Có 1 lỗi mức Low, chỉ xuất hiện khi bật giao diện AI (B1), không chặn.

Code kiểm: `7a81b3c` (gộp vào nhánh QA bằng `c593610`). Bản "cũ" để đối chiếu: `f8078ea`.

## Cách kiểm

- Backend Django local (SQLite, `bootstrap_masterdata` + `seed_qa`, chỉ dữ liệu giả).
- `erp-console` build tĩnh thật (`NEXT_PUBLIC_USE_MOCK=0`), Playwright Chromium, 1280 px và 360 px.
- Chạy **hai bản song song** (trước và sau thay đổi) cùng backend để so menu và quyền bằng chạy thật.
- Ảnh ở `/tmp/em1-qa/shots/` (không commit).

## Theo AC

| Mã AC | owner | manager | warehouse_staff | delivery_staff | customer_service | Kết quả | Bằng chứng |
|---|---|---|---|---|---|---|---|
| AC1 menu chủ, khu rỗng ẩn tiêu đề | ✅ | | | | | ✅ | `qa_owner-1280.png`, `qa_owner-360-drawer.png`, ảnh ghép `sheet-1280.png`, `sheet-360.png` |
| AC2 giao của "Giữ" và quyền | | ✅ | ✅ | ✅ | ✅ | ✅ | `<tài khoản>-1280.png`, `<tài khoản>-360-drawer.png` |
| AC3 ô tìm nhanh, trang Tài khoản (AI tắt) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `<tài khoản>-search.png`, `<tài khoản>-account.png` |
| AC3 khi bật giao diện AI | ❌ | ❌ | ❌ | ⏸ | ⏸ | ❌ Low (B1) | `ai-on-qa_owner-account.png`, `ai-on-qa_owner-avatar.png` |
| AC4 gõ thẳng địa chỉ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `qa_owner-direct-*.png`, `qa_warehouse-direct-*.png`; so chặn/mở với bản cũ |
| AC5 một danh sách hằng số | | | | | | ✅ | `ACTIVE_NAV_KEYS` ở `erp-console/shared/lib/nav.ts`, có ngày và lý do (tiêu chí về mã nguồn, kiểm bằng đọc file) |
| AC6 trang đầu, không vòng lặp | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | đăng nhập lại: `/login/` → trang đầu, không chuyển thêm |

### Menu thực tế sau thay đổi (máy tính = ngăn kéo 360 px)

| Vai | Menu mới | Mục bị bỏ so với bản cũ |
|---|---|---|
| owner | Tổng quan · Đơn & tiền, Khách hàng, Gọi xác nhận, Giao hàng · Mua hàng, Kho & lô, Danh mục & giá, Mã giảm giá · Nhân sự, Phân quyền | Nhà cung cấp, Hàng hoàn, Kiểm kê, Sổ nhập xuất, Báo cáo lãi lỗ, Hoá đơn bán, Hoá đơn mua, Nội dung, Nhật ký |
| manager | Tổng quan · Đơn & tiền, Khách hàng, Gọi xác nhận, Giao hàng · Mua hàng, Kho & lô, Danh mục & giá | Nhà cung cấp, Hàng hoàn, Kiểm kê, Sổ, Hoá đơn bán, Hoá đơn mua, Nội dung, Nhật ký |
| warehouse_staff | Tổng quan · Đơn & tiền, Giao hàng · Mua hàng, Kho & lô, Danh mục & giá | Nhà cung cấp, Hàng hoàn, Kiểm kê, Sổ, Hoá đơn bán |
| delivery_staff | Việc giao của tôi | Hàng hoàn |
| customer_service | Đơn & tiền, Gọi xác nhận | không |

Không vai nào có mục mới. Tiêu đề "Kế toán", "Website" không còn; "Quản trị" chỉ còn ở chủ.

### Tài khoản kiểm thêm

| Tài khoản | Kết quả |
|---|---|
| superuser không nhóm | ✅ menu giống chủ, trang đầu `/overview/` |
| kho + giao, kho + gọi xác nhận | ✅ đúng giao của hai quyền |
| không nhóm | ✅ vào `/no-role/`, mọi địa chỉ ẩn đều bị đưa về `/no-role/`, không lặp |

## Ngoài đường thuận

| Ca | Kết quả |
|---|---|
| Ô tìm nhanh gõ "lãi", "Nội dung", "Kiểm kê", "Nhà cung cấp", "Nhật ký", "Hoá đơn", "AI", "Sổ", "Hàng hoàn" | ✅ "Không có màn nào khớp" ở mọi vai |
| Gõ thẳng 14 địa chỉ ẩn, từng tài khoản | ✅ mở hay chặn **giống hệt bản cũ**; không có API trả lỗi, không lỗi console |
| `/reports/`, `/content/`, `/stocktake/`, `/suppliers/`, `/audit-logs/` bằng owner | ✅ mở và tải được dữ liệu |
| `/reports/` bằng kho | ✅ "Bạn không có quyền xem mục này" |
| Vai tạm chỉ có quyền Kiểm kê (trang đầu là mục ẩn) | ✅ đăng nhập vào `/stocktake/` như bản cũ, không lặp; menu rỗng |
| Vai tạm chỉ có quyền Báo cáo lãi lỗ | ✅ vào `/reports/` như bản cũ, không lặp; menu rỗng |
| Đăng nhập kèm `?next=` | ✅ trang đầu theo vai (phiên mới không theo `next`, hành vi cũ) |

**Phân quyền / rò giá vốn / dữ liệu cá nhân:** thay đổi chỉ lọc menu, `canView` không đổi; đối chiếu chạy thật với bản cũ
không thấy vai nào mở thêm được trang. Không có API mới. Dữ liệu trong ảnh đều là dữ liệu giả `QA-`.

## Lỗi

### B1 — Trang Tài khoản và menu avatar vẫn có "AI của tôi" khi bật giao diện AI · Low (có điều kiện) · AC3

- **Bước tái hiện:** build `erp-console` với `NEXT_PUBLIC_AI_FEATURES=1`, backend `AI_ENABLED=1`, đăng nhập owner (hoặc
  manager, kho) → mở menu avatar, mở `/account/`.
- **Mong đợi:** không liệt kê "AI của tôi" (nằm trong cột "Ẩn khỏi menu").
- **Thực tế:** menu avatar có "AI của tôi"; trang Tài khoản có dòng "AI của tôi · Mở cài đặt AI". Menu trái và ô tìm nhanh
  vẫn ẩn đúng.
- **Nguồn:** `shared/ui/shell/Shell.tsx` (`aiSettingsHref`) và `features/auth/components/AccountScreen.tsx` (`aiSettings`)
  dùng `canView`, không xét `ACTIVE_NAV_KEYS`.
- **Ảnh hưởng:** hiện không có, vì giao diện AI mặc định tắt (`doc/ops/moi-truong.md`, mục cờ giao diện AI). Cần xử lý hoặc
  chốt "giữ ở menu avatar" trước khi bật AI.

## Ghi nhận (đúng tiêu chí, không phải lỗi)

- NV giao không còn mục "Hàng hoàn" trên menu. Nút tạo phiếu hoàn ở "Việc giao của tôi" vẫn dùng màn riêng trong code
  (`MyDeliveriesScreen` gọi `CreateReturnModal`), nhưng muốn xem lại danh sách phiếu thì phải gõ `/returns/`.

## Lệnh đã chạy

```text
$ cd erp-console && npm ci
added 204 packages, and audited 205 packages in 7s
found 0 vulnerabilities

$ npm test
 Test Files  121 passed (121)
      Tests  1403 passed (1403)

$ npx tsc --noEmit        → exit 0
$ NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build
○  (Static)  prerendered as static content

$ python3 scripts/check_naming.py
check_naming: OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.
```

Ghi chú môi trường: khi chạy nhiều phiên đăng nhập cùng lúc, `/api/auth/token/` trả 500 hai lần do SQLite local
`database is locked`; chạy lại riêng thì đạt. Không liên quan thay đổi này. Không chạy test backend vì lô không đụng backend.
