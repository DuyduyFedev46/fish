"""URLconf mô phỏng cấu hình production khi tắt Django Admin (DJANGO_ADMIN_ENABLED=0)."""
from django.urls import include, path

urlpatterns = [
    path("api/", include("config.api_urls")),
]
