# Dev notes BE — Sửa lỗi 500 toàn hệ thống khi khoá trang quản trị (ADMIN-OFF)

```mermaid
flowchart TD
  A["Khách hoặc nhân viên gửi yêu cầu lên máy chủ"] --> B{"Đã dò đường dẫn trang quản trị lần đầu?"}
  B -- "chưa" --> C{"Trang quản trị đang mở?"}
  C -- "đang khoá" --> D["Ghi nhớ trạng thái đã khoá"]
  C -- "đang mở" --> E["Ghi nhớ đường dẫn trang quản trị"]
  B -- "đã ghi nhớ" --> F{"Trang quản trị có mở không?"}
  D --> F
  E --> F
  F -- "đã khoá" --> G["Cho yêu cầu đi tiếp bình thường"]
  F -- "đang mở" --> H{"Nhân viên vào trang quản trị khi chưa đổi mật khẩu tạm?"}
  H -- "có" --> I["Chặn lại và nhắc đổi mật khẩu trên màn hình vận hành"]
  H -- "không" --> G
```

## BE (ADMIN-OFF — Khắc phục `NoReverseMatch` khi `DJANGO_ADMIN_ENABLED=0`)

**Lệch thiết kế:** không có.

### Nguyên nhân gốc
- Khi đặt `DJANGO_ADMIN_ENABLED=0`, `backend/config/urls.py:16-17` không gắn `path("admin/", admin.site.urls)` vào `urlpatterns`, nên namespace `admin` không tồn tại trong bộ định tuyến.
- `AdminMustChangePasswordMiddleware` (`backend/apps/accounts/auth/middleware.py`) nằm trong `MIDDLEWARE` chung cho mọi request; hàm `_admin_urls()` gọi `reverse("admin:logout")` không bọc `NoReverseMatch`, khiến mọi request (kể cả API công khai của Shop) đều văng ngoại lệ 500.

### File đã sửa & tạo mới
- Sửa:
  - `backend/apps/accounts/auth/middleware.py`: bắt `NoReverseMatch` trong `_admin_urls()`, lưu `None` vào `_admin_urls_cache["value"]` để không gọi lại `reverse()` ở các request sau (giữ cache R7); khi `_admin_urls()` trả `None`, `AdminMustChangePasswordMiddleware.__call__` cho request đi tiếp thẳng xuống `self.get_response(request)`. Khi `ROOT_URLCONF` đổi trong test (`setting_changed`), `_reset_admin_urls` vẫn xoá cache để tính lại.
  - `backend/apps/accounts/auth/tests/test_qa2_fixes.py`: gắn `@skipUnless(settings.ADMIN_ENABLED, "Django Admin đang tắt")` cho 2 class `B3AdminTests` và `R7AdminMiddlewarePrefixTests` (không sửa nội dung test).
  - `backend/apps/accounts/auth/tests/test_security_hardening.py`: gắn `@skipUnless(settings.ADMIN_ENABLED, "Django Admin đang tắt")` cho class `AdminLoginThrottleTests` (không sửa nội dung test).
  - `backend/apps/accounts/staff/tests/test_s41_admin.py`: gắn `@skipUnless(settings.ADMIN_ENABLED, "Django Admin đang tắt")` cho class `S41AdminTests` (không sửa nội dung test).
  - *Lý do gắn `@skipUnless` ở 3 file test cũ (điều phối viên đã duyệt qua Orca):* 12 ca kiểm thử trong 4 class này chuyên kiểm giao diện Django Admin khi Admin đang mở (gọi `/admin/`, `/admin/login/`, `/admin/logout/` và `reverse("admin:...")`). Khi chạy bộ test với `DJANGO_ADMIN_ENABLED=0`, `config/urls.py` không gắn `admin/` nên 12 ca này phải được bỏ qua (`skipped`); ở chế độ mặc định (`DJANGO_ADMIN_ENABLED=1`), cả 12 ca vẫn chạy đầy đủ và không bị bỏ qua.
- Mới:
  - `backend/apps/accounts/tests/__init__.py`
  - `backend/apps/accounts/tests/urls_without_admin.py` (URLconf không gắn `admin/`, mô phỏng `DJANGO_ADMIN_ENABLED=0`).
  - `backend/apps/accounts/tests/test_admin_disabled.py` (3 ca kiểm thử TDD cho AC1, AC2, AC3, AC4).
  - `doc/features/2026-12-13-admin-off-500/03-dev-notes.md` (tài liệu này).

### Rà soát toàn bộ `backend/` (AC5)
- Đã rà toàn bộ `backend/apps/` và `backend/config/` (middleware, context processor, signal, view, discovery lệnh AI, cấu hình URL) tìm `reverse("admin:...")`, `reverse_lazy`, `admin_urlname`, `admin:`: **đã rà, không có** chỗ nào khác ở đường request chung gọi `reverse("admin:...")` hay `admin_urlname`.
- Ghi chú thêm: `apps/ai/registry/discovery.py:119-128` duyệt `resolver.url_patterns` và chỉ lấy các đường dẫn bắt đầu bằng `/api/`, nên hoạt động bình thường khi không có `admin/`.

### API ngoài đã dùng (đối chiếu file nguồn)
- `django.urls.NoReverseMatch`: `django/urls/__init__.py:16` (`django/urls/exceptions.py:8`)
- `django.urls.reverse`: `django/urls/__init__.py:8` (`django/urls/base.py:28`)
- `django.urls.include`, `django.urls.path`: `django/urls/__init__.py:14` (`django/urls/conf.py:17,75`)
- `django.core.signals.setting_changed`: `django/core/signals.py:6`
- `django.test.TestCase`, `django.test.override_settings`: `django/test/__init__.py:7,16` (`django/test/testcases.py:1366`, `django/test/utils.py:468`)
- `django.conf.settings`: `django/conf/__init__.py:272` (`LazySettings` ở `django/conf/__init__.py:45`)
- `django.contrib.admin.site`: `django/contrib/admin/__init__.py:22`
- `unittest.skipUnless`: `unittest/__init__.py:62` (`unittest/case.py:175`)
- `unittest.mock.patch.object`: `unittest/mock.py:1617`

### Migration & Endpoint mới
- Migration: không có.
- Endpoint mới: không có (giữ nguyên hợp đồng API hiện hành; `/api/public/site-info/` và `/api/shop/catalog/` trả `200`, `/admin/` và `/admin/login/` trả `404` khi khoá Admin).

### Rule & bất biến đã thực thi
- `BR-PQ-19`: Khi bật Admin, nhân viên còn cờ `must_change_password` vào `/admin/` vẫn bị chặn `403` kèm nút đăng xuất, trang `/admin/login/` và `/admin/logout/` vẫn mở; superuser không bị ép. Khi tắt Admin, middleware không chặn nhầm và không làm nổ `500`.
- Bất biến 1 & Bất biến 9: Không đụng serializer giá vốn hay dữ liệu cá nhân; dữ liệu test chỉ dùng tài khoản giả.

### Bằng chứng TDD (AC4)

#### 1. Output ĐỎ (trước khi sửa `middleware.py`)
Lệnh:
```bash
cd backend && DJANGO_SECRET_KEY=test .venv/bin/python manage.py test apps.accounts.tests.test_admin_disabled --parallel 1
```
Kết quả:
```text
Found 3 test(s).
Creating test database for alias 'default'...
  accounts: đã đổi tên 5 Group (giữ id)
System check identified no issues (0 silenced).
EEE
======================================================================
ERROR: test_ac1_public_endpoints_200_and_admin_404_when_admin_disabled (apps.accounts.tests.test_admin_disabled.AdminDisabledMiddlewareTests.test_ac1_public_endpoints_200_and_admin_404_when_admin_disabled)
----------------------------------------------------------------------
  File ".../backend/apps/accounts/auth/middleware.py", line 49, in __call__
    admin_root, exempt, logout_url = _admin_urls()
  File ".../backend/apps/accounts/auth/middleware.py", line 31, in _admin_urls
    logout = reverse("admin:logout")
  File ".../django/urls/base.py", line 92, in reverse
    raise NoReverseMatch("%s is not a registered namespace" % key)
django.urls.exceptions.NoReverseMatch: 'admin' is not a registered namespace
----------------------------------------------------------------------
Ran 3 tests in 0.097s

FAILED (errors=3)
```

#### 2. Output XANH (sau khi sửa `middleware.py`)
Lệnh:
```bash
cd backend && DJANGO_SECRET_KEY=test .venv/bin/python manage.py test apps.accounts.tests.test_admin_disabled apps.accounts.auth.tests.test_qa2_fixes --parallel 1
```
Kết quả:
```text
Found 9 test(s).
Creating test database for alias 'default'...
  accounts: đã đổi tên 5 Group (giữ id)
System check identified no issues (0 silenced).
.........
----------------------------------------------------------------------
Ran 9 tests in 0.361s

OK
Destroying test database for alias 'default'...
```

### Cổng kiểm chứng
- `DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py collectstatic --noinput`: `0 static files copied ... 154 unmodified, 403 post-processed.` (lần đầu: `154 static files copied ... 444 post-processed.`).
- `DJANGO_SECRET_KEY=test .venv/bin/python manage.py test --parallel 1`: `Ran 4195 tests in 267.220s — OK (skipped=19)` (cả 12 ca giao diện Admin đều chạy, không bị bỏ qua).
- `DJANGO_SECRET_KEY=test .venv/bin/python manage.py makemigrations --check --dry-run`: `No changes detected`.
- `DJANGO_SECRET_KEY=test DJANGO_ADMIN_ENABLED=0 .venv/bin/python manage.py test apps.accounts --parallel 1`: `Ran 706 tests in 62.824s — OK (skipped=13)` (12 ca giao diện Admin + 1 ca đua PostgreSQL có sẵn).
- `python3 scripts/check_naming.py`: `OK - 6437 vi phạm cũ trong 173 file, không phát sinh mới.`

### Giả định & điều còn nợ
- Giả định: không có.
- Điều còn nợ: không có (kiểm thử PostgreSQL sẽ chạy tự động trên GitHub Actions khi điều phối viên đẩy nhánh).
