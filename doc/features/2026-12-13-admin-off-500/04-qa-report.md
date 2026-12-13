# QA — Sửa lỗi 500 khi khoá trang quản trị (ADMIN-OFF) · lần 1 · 2026-12-13

```mermaid
flowchart TD
  A["Dựng máy chủ thật, dữ liệu giả"] --> B["Chạy 2 lần: khoá và mở trang quản trị"]
  B --> C["Gọi thử 18 đường, ghi mã trả về"]
  C --> D["Thử ngược: dùng lại code cũ"]
  D --> E{"Test mới có đỏ không?"}
  E -- "đỏ cả 3 ca" --> F["Trả code mới, test xanh"]
  F --> G["Rà toàn bộ backend tìm chỗ còn gọi tên trang quản trị"]
  G --> H["Chạy cổng kiểm chứng đầy đủ"]
  H --> I["Kết luận: APPROVED"]
```

## Kết luận: APPROVED — cả 5 AC đạt bằng chứng chạy thật, không có lỗi nào chặn

Phạm vi: nhánh `DuyduyFedev46/claude-admin-off` (d332b1b), chỉ sửa `backend/apps/accounts/auth/middleware.py` + test.
QA không sửa code sản phẩm hay test; chỉ tạm thay middleware để thử ngược AC4 rồi trả lại nguyên trạng (`git status` sạch).

## Bảng AC

| AC | Kết quả | Bằng chứng |
|---|---|---|
| AC1 admin tắt: public/catalog 200, `/admin/` + `/admin/login/` 404 | ✅ | Server thật (mục 1), `DJANGO_ADMIN_ENABLED=0`: 200 / 200 / 404 / 404; log server 0 lần 500/Traceback |
| AC2 admin bật: BR-PQ-19 giữ nguyên | ✅ | Server thật, đăng nhập session: user còn cờ đổi mật khẩu `GET /admin/` = **403** (thân trang có chữ "Cần đặt mật khẩu mới"), `/admin/login/` không bị 403, `POST /admin/logout/` = 200; superuser `GET /admin/` = 200 |
| AC3 không `reverse()` mỗi request, đổi `ROOT_URLCONF` thì tính lại | ✅ | Test `test_ac2_and_ac3_…` dùng `mock.patch` đếm `reverse` = 0 ở cả hai chế độ, và đổi từ không-admin sang có-admin thì tính lại đúng (403); mã nguồn `middleware.py:27-38,41-44` |
| AC4 test đỏ trên code cũ, xanh sau sửa | ✅ | Mục 2: code `origin/main` → 3/3 ca ERROR `NoReverseMatch`; code mới → 3/3 OK |
| AC5 không còn `reverse("admin:…")` ở đường request chung | ✅ | Mục 3: chỉ còn 3 dòng trong `try/except NoReverseMatch` có cache, ở `middleware.py:32-34` |

## 1. Máy chủ thật (runserver, SQLite cục bộ, dữ liệu giả, cổng 8010)

Điều kiện: `DJANGO_DEBUG=1`, user giả `qa_kho` (nhóm `warehouse_staff`, `is_staff`, `must_change_password=True`) và `qa_root` (superuser). Xoá bảng `django_cache` trước mỗi lượt để bộ giới hạn đăng nhập không làm lệch kết quả (lần chạy đầu gặp 429 do tự đếm quá nhiều lần đăng nhập, đã bỏ ca sai mật khẩu).

| Phương thức + đường | Admin TẮT (`=0`) | Admin MỞ (mặc định) |
|---|---|---|
| GET `/api/public/site-info/` | 200 | 200 |
| GET `/api/shop/catalog/` | 200 | 200 |
| GET `/api/public/content/footer-links/` | 200 | 200 |
| POST `/api/auth/token/` (đúng mật khẩu) | 200 | 200 |
| POST `/api/shop/orders/lookup/` (body rỗng) | 400 | 400 |
| POST `/api/shop/vouchers/check/` (body rỗng) | 400 | 400 |
| GET `/api/auth/me/` không token | 401 | 401 |
| GET `/api/auth/me/` token superuser | 200 | 200 |
| GET `/api/auth/me/` token user còn cờ đổi mật khẩu | 200 | 200 |
| GET `/api/staff/` token superuser | 200 | 200 |
| GET `/api/staff/` token user còn cờ đổi mật khẩu | 403 (BR-PQ-19 ở lớp API) | 403 |
| GET `/api/staff/` token sai | 401 | 401 |
| GET `/api/khong-ton-tai/`, GET `/khong-ton-tai` | 404 / 404 | 404 / 404 |
| GET `/admin/` | **404** | 302 (về trang đăng nhập) |
| GET `/admin/login/` | **404** | 200 |
| POST `/admin/logout/` (không CSRF) | **404** | 403 (CSRF) |
| Session `qa_kho`: POST đăng nhập / GET `/admin/` / GET `/admin/login/` / POST logout | 404 / 404 / 404 / 404 | 302 / **403** / 302 / 200 |
| Session `qa_root`: POST đăng nhập / GET `/admin/` / POST logout | 404 / 404 / 404 | 302 / **200** / 200 |

- Admin tắt: **16 đường khác nhau (GET/POST, có/không token, có/không session), 0 lần 500**; log server 0 `Traceback`, 0 `500`.
- Admin bật: cũng 0 lần 500.
- Ngoài đường thuận: user còn cờ đổi mật khẩu đi cả hai nhánh (API 403 ở cả hai chế độ; `/admin/` 403 chỉ khi bật, 404 khi tắt, đúng thiết kế).
- Ghi chú: `GET /admin/login/` = 302 khi đã đăng nhập là hành vi chuẩn của Django, không phải 403 của middleware.

## 2. Thử ngược AC4

```
cp origin/main:backend/apps/accounts/auth/middleware.py  (tạm, không commit)
manage.py test apps.accounts.tests.test_admin_disabled --parallel 1
  ERROR ... test_ac1_flagged_staff_still_gets_404_on_admin_and_200_on_me_when_admin_disabled  NoReverseMatch: 'admin' is not a registered namespace
  ERROR ... test_ac1_public_endpoints_200_and_admin_404_when_admin_disabled                     NoReverseMatch: 'admin' is not a registered namespace
  ERROR ... test_ac2_and_ac3_cache_kept_and_recomputed_on_root_urlconf_change                    NoReverseMatch: 'admin' is not a registered namespace
  Ran 3 tests in 0.094s — FAILED (errors=3)
git checkout -- middleware.py  →  cmp với bản sửa: giống hệt; git status sạch
manage.py test apps.accounts.tests.test_admin_disabled --parallel 1
  Ran 3 tests in 0.186s — OK
```

## 3. Rà AC5 (grep toàn `backend/apps` + `backend/config`, bỏ test)

- `grep -rnE "admin:|admin_urlname|reverse_lazy\(.admin|\{% *url"` (py + html): chỉ `middleware.py:32` và `:34`.
- `grep -rn "reverse("` ngoài test: chỉ `middleware.py:24` (comment), `:32`, `:34`; cả ba nằm trong `try/except NoReverseMatch`, kết quả cache một lần.
- Không có context processor, signal, view hay lệnh AI nào khác gọi tên admin.

## 4. Cổng kiểm chứng

```
collectstatic --noinput        → 154 static files copied, 444 post-processed.
test --parallel 1              → Ran 4195 tests in 260.374s … OK (skipped=19)
makemigrations --check --dry-run → No changes detected
DJANGO_ADMIN_ENABLED=0 test apps.accounts --parallel 1 → Ran 706 tests in 59.333s … OK (skipped=13)
```
(Số skipped khớp 03-dev-notes: 12 ca giao diện Admin bỏ qua khi tắt Admin + 1 ca đua PostgreSQL.)

## Ca ngoài đường thuận đã phủ
Cờ bật/tắt hai chiều trong một tiến trình (test đổi `ROOT_URLCONF`) · user còn cờ đổi mật khẩu ở cả hai chế độ · đường không tồn tại · token sai · POST không CSRF · không dữ liệu khách thật, chỉ dữ liệu giả.

## Lỗi
Không có (Critical/High/Medium/Low đều 0). Không rò giá vốn hay dữ liệu cá nhân (không đụng serializer; phản hồi kiểm chỉ là mã trạng thái).

## Giới hạn và đề xuất
- Chạy `DJANGO_DEBUG=1` cho tiện; ở production cờ này không đổi hành vi của middleware.
- Test Postgres chạy trên GitHub Actions khi đẩy nhánh, QA chưa chạy ở đây.
- Cache `_admin_urls_cache` theo tiến trình: đổi `DJANGO_ADMIN_ENABLED` cần khởi động lại dịch vụ (vốn đã như vậy vì URLconf nạp lúc khởi động).
