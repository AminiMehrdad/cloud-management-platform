from django.db import migrations


def seed_service_types(apps, schema_editor):
    ServiceType = apps.get_model("services", "ServiceType")
    ServiceType.objects.get_or_create(
        code="vps",
        defaults={"name": "VPS", "is_active": True},
    )
    ServiceType.objects.get_or_create(
        code="cloud_server",
        defaults={"name": "Cloud Server", "is_active": True},
    )


def unseed_service_types(apps, schema_editor):
    ServiceType = apps.get_model("services", "ServiceType")
    ServiceType.objects.filter(code__in=["vps", "cloud_server"]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("services", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_service_types, unseed_service_types),
    ]
