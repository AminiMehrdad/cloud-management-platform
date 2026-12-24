from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("services", "0003_service_event_version"),
    ]

    operations = [
        migrations.DeleteModel(
            name="OutboxEvent",
        ),
    ]
