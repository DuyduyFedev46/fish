# Mục "Hướng dẫn sử dụng" trong ERP (HD-2) — luồng NHANH

```mermaid
flowchart TD
  A["Nhân viên đăng nhập ERP"] --> B["Thấy mục Hướng dẫn sử dụng ở menu"]
  B --> C["Bấm vào"]
  C --> D["Tài liệu mở ở thẻ mới"]
  D --> E["Đọc xong quay lại thẻ ERP, không mất màn đang làm"]
```

Duy 25/12: "làm 1 menu HDSD ngay trong erp". Tài liệu HDSD (HD-1, `doc/features/2026-12-24-hdsd-full/`) được đăng tĩnh
cùng site ERP tại `/guide/` (production `cangca-erp.web.app/guide/`, staging `cangca-erp-staging.web.app/guide/`),
đăng bằng `scripts/guide_doc/publish_guide.py`. Trạng thái: ĐÃ DUYỆT (Duy nhờ trực tiếp, luồng nhanh).

## HD-2 · Mở tài liệu hướng dẫn từ ERP · Must · FE

- **AC1** Menu trái có mục **"Hướng dẫn sử dụng"** (icon `help`, có sẵn trong tập con font tự host) nằm **cuối menu, tách khỏi các nhóm nghiệp vụ**
  (khu chân menu, dưới nhóm Quản trị). Hiện cho **mọi người đã đăng nhập vào được ERP** (mọi vai, kể cả superuser không
  nhóm). Menu thu gọn 60 px: chỉ icon, có tooltip/aria-label "Hướng dẫn sử dụng".
- **AC2** Bấm mục này mở `/guide/` ở **thẻ mới** (`target="_blank"`, `rel="noopener"`), là thẻ `<a>` thường (không đi
  qua router Next, không tạo route trong `app/`, không bọc ViewGuard). Thẻ ERP giữ nguyên màn đang mở.
- **AC3** Menu avatar (góc phải trên) có thêm dòng "Hướng dẫn sử dụng" mở cùng đích, cùng cách. Dưới 768 px: mục ở chân
  ngăn kéo menu dùng được; **không** thêm ô vào thanh menu đáy điện thoại.
- **AC4** Mục này không bao giờ ở trạng thái "đang chọn" (không `aria-current`), không xuất hiện trong ô tìm màn
  (CommandSearch) như một màn ERP, không đổi thứ tự hay quyền của các mục cũ. Đích `/guide/` khai ở **một chỗ**
  (hằng số), không viết rải rác.
- **AC5** Test: có test cho AC1–AC4 (vd Sidebar.test.ts, nav/AvatarMenu); `npx tsc --noEmit`, `npm test`, build xanh.
  Ảnh 1280 (menu mở rộng + thu gọn) và 360 (ngăn kéo mở, menu avatar) bằng Playwright.

Ngoài phạm vi: nội dung tài liệu (HD-1), `public/sw.js`, `firebase*.json`, backend.
