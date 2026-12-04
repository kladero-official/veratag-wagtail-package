from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("veratag", "0001_initial")]
    operations = [
        migrations.AddField(
            model_name="connection", name="renderer_lease_token", field=models.UUIDField(null=True)
        ),
        migrations.AddField(
            model_name="connection",
            name="renderer_lease_expires_at",
            field=models.DateTimeField(null=True),
        ),
    ]
