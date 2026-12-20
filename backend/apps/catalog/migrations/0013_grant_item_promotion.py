"""
CR-5 / BR-DM-44 (02b §4, §5): cấp quyền model `ItemPromotion` cho các Group.

- `owner`: `add_itempromotion`, `change_itempromotion`, `view_itempromotion`.
- `manager`: `view_itempromotion` (tương tự `view_itemprice`).
- `warehouse_staff`, `delivery_staff`, `customer_service`: không có.
Mẫu: `catalog/0010_grant_manage_voucher`, `delivery/0009_grant_callscript`. Lùi: gỡ quyền khỏi nhóm.
"""
from django.db import migrations

GRANTS = {
    "owner": ("add_itempromotion", "change_itempromotion", "view_itempromotion"),
    "manager": ("view_itempromotion",),
}


def _ensure_permissions():
    from django.apps import apps as global_apps
    from django.contrib.auth.management import create_permissions

    create_permissions(global_apps.get_app_config("catalog"), apps=global_apps, verbosity=0)


def grant(apps, schema_editor):
    _ensure_permissions()
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    for group_name, codenames in GRANTS.items():
        perms = [
            Permission.objects.get(content_type__app_label="catalog", codename=codename)
            for codename in codenames
        ]
        for group in Group.objects.filter(name=group_name):
            group.permissions.add(*perms)


def revoke(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    for group_name, codenames in GRANTS.items():
        perms = list(Permission.objects.filter(content_type__app_label="catalog", codename__in=codenames))
        if perms:
            for group in Group.objects.filter(name=group_name):
                group.permissions.remove(*perms)


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0013_rename_groups_to_english"),
        ("catalog", "0012_itempromotion"),
    ]

    operations = [migrations.RunPython(grant, revoke)]
