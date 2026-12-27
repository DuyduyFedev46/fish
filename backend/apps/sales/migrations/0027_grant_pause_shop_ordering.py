"""
OS-1 / BR-BH-37 (02b §1.2): cấp quyền Tầng 2 `sales.pause_shop_ordering`
("Tạm ngưng và mở lại nhận đơn Shop") cho hai nhóm `owner` và `manager`.
Mẫu: `sales/0016_grant_view_order_customer_info`. Lùi: gỡ quyền khỏi hai nhóm.
"""
from django.db import migrations

GROUPS = ["owner", "manager"]
CODENAME = "pause_shop_ordering"


def _perm(apps):
    from django.apps import apps as global_apps
    from django.contrib.auth.management import create_permissions

    create_permissions(global_apps.get_app_config("sales"), apps=global_apps, verbosity=0)
    Permission = apps.get_model("auth", "Permission")
    return Permission.objects.get(content_type__app_label="sales", codename=CODENAME)


def grant(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    perm = _perm(apps)
    for group in Group.objects.filter(name__in=GROUPS):
        group.permissions.add(perm)


def revoke(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    perm = Permission.objects.filter(content_type__app_label="sales", codename=CODENAME).first()
    if perm:
        for group in Group.objects.filter(name__in=GROUPS):
            group.permissions.remove(perm)


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0013_rename_groups_to_english"),
        ("sales", "0026_shoporderingstatus"),
    ]

    operations = [migrations.RunPython(grant, revoke)]
