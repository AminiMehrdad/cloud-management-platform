from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("services", "0002_seed_service_types"),
    ]

    operations = [
        migrations.AddField(
            model_name="service",
            name="event_version",
            field=models.PositiveIntegerField(default=0),
        ),
    ]
