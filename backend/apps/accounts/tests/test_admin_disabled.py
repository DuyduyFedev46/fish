"""
Kiểm thử hành vi toàn hệ thống khi tắt trang quản trị (DJANGO_ADMIN_ENABLED=0, ADMIN-OFF-AC · BR-PQ-19).

Khi URLconf không đăng ký namespace `admin`, `AdminMustChangePasswordMiddleware` không được ném
`NoReverseMatch` làm mọi request trả 500: API công khai trả 200, `/admin/` và `/admin/login/` trả 404,
cache R7 vẫn không gọi `reverse()` mỗi request và tự tính lại khi đổi `ROOT_URLCONF`.
"""
from unittest import mock

from django.contrib import admin
from django.test import TestCase, override_settings
from django.urls import include, path

from apps.accounts import roles
from apps.accounts.auth import middleware
from apps.accounts.models import StaffProfile
from apps.accounts.staff.tests.helpers import staff_user


class _UrlsWithAdmin:
    urlpatterns = [
        path("admin/", admin.site.urls),
        path("api/", include("config.api_urls")),
    ]


class AdminDisabledMiddlewareTests(TestCase):
    def setUp(self):
        self.warehouse_user = staff_user("warehouse_admin_off", roles.WAREHOUSE_STAFF)
        self.warehouse_user.is_staff = True
        self.warehouse_user.save(update_fields=["is_staff"])
        StaffProfile.objects.filter(user=self.warehouse_user).update(must_change_password=True)

    @override_settings(ROOT_URLCONF="apps.accounts.tests.urls_without_admin")
    def test_ac1_public_endpoints_200_and_admin_404_when_admin_disabled(self):
        self.assertEqual(self.client.get("/api/public/site-info/").status_code, 200)
        self.assertEqual(self.client.get("/api/shop/catalog/").status_code, 200)
        self.assertEqual(self.client.get("/admin/").status_code, 404)
        self.assertEqual(self.client.get("/admin/login/").status_code, 404)

    @override_settings(ROOT_URLCONF="apps.accounts.tests.urls_without_admin")
    def test_ac1_flagged_staff_still_gets_404_on_admin_and_200_on_me_when_admin_disabled(self):
        self.client.force_login(self.warehouse_user)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 200)
        self.assertEqual(self.client.get("/admin/").status_code, 404)
        self.assertEqual(self.client.get("/admin/login/").status_code, 404)
        self.assertEqual(self.client.post("/admin/logout/").status_code, 404)

    def test_ac2_and_ac3_cache_kept_and_recomputed_on_root_urlconf_change(self):
        with override_settings(ROOT_URLCONF="apps.accounts.tests.urls_without_admin"):
            self.assertEqual(self.client.get("/api/public/site-info/").status_code, 200)
            with mock.patch.object(middleware, "reverse", wraps=middleware.reverse) as spy:
                self.assertEqual(self.client.get("/api/public/site-info/").status_code, 200)
                self.assertEqual(self.client.get("/api/shop/catalog/").status_code, 200)
                self.assertEqual(self.client.get("/admin/").status_code, 404)
            self.assertEqual(spy.call_count, 0)

        with override_settings(ROOT_URLCONF=_UrlsWithAdmin):
            self.assertEqual(self.client.get("/admin/login/").status_code, 200)
            self.client.force_login(self.warehouse_user)
            resp = self.client.get("/admin/")
            self.assertEqual(resp.status_code, 403)
            self.assertContains(resp, "BR-PQ-19", status_code=403)
            self.assertNotEqual(self.client.get("/admin/login/").status_code, 403)
            with mock.patch.object(middleware, "reverse", wraps=middleware.reverse) as spy:
                self.assertEqual(self.client.get("/admin/").status_code, 403)
                self.assertEqual(self.client.post("/admin/logout/").status_code, 200)
            self.assertEqual(spy.call_count, 0)
