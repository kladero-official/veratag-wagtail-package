from django.db import migrations, models

import veratag.models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="Connection",
            fields=[
                (
                    "id",
                    models.PositiveSmallIntegerField(
                        primary_key=True, default=1, editable=False, serialize=False
                    ),
                ),
                ("api_key", models.BinaryField(null=True, editable=False)),
                ("push_secret", models.BinaryField(null=True, editable=False)),
                ("push_enabled", models.BooleanField(default=False)),
                ("last_received_at", models.DateTimeField(null=True)),
                ("channel_display_name", models.TextField(default="")),
                ("channel_paths", models.JSONField(default=veratag.models.initial_paths)),
                ("visitor_mode", models.CharField(max_length=32, default="")),
                ("fallback", models.CharField(max_length=16, default="")),
                ("has_connected", models.BooleanField(default=False)),
                ("pull_attempt", models.JSONField(default=veratag.models.initial_attempt)),
                ("pull_due_at", models.DateTimeField(null=True)),
                ("renderer_due_at", models.DateTimeField(null=True)),
                ("heartbeat_at", models.DateTimeField(null=True)),
                ("lease_token", models.UUIDField(null=True)),
                ("lease_expires_at", models.DateTimeField(null=True)),
                ("revision", models.PositiveBigIntegerField(default=0)),
                ("verification_token", models.TextField(null=True)),
                ("embedded_push_status", models.JSONField(null=True)),
            ],
            options={
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(id=1), name="veratag_single_connection"
                    )
                ],
                "permissions": [("manage_connection", "Can manage vera[tag] connection")],
            },
        ),
        migrations.CreateModel(
            name="Batch",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("fetched_at", models.DateTimeField()),
                ("registered_count", models.PositiveIntegerField()),
            ],
        ),
        migrations.CreateModel(
            name="Page",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("batch", models.ForeignKey("veratag.batch", null=True, on_delete=models.CASCADE)),
                ("page_url", models.TextField()),
                ("url_digest", models.CharField(max_length=64, unique=True)),
                ("normalized_digest", models.CharField(max_length=64, db_index=True)),
            ],
        ),
        migrations.CreateModel(
            name="Content",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                (
                    "page",
                    models.ForeignKey(
                        "veratag.page", on_delete=models.CASCADE, related_name="items"
                    ),
                ),
                ("content_id", models.TextField()),
                ("id_digest", models.CharField(max_length=64)),
                ("content_type", models.TextField(db_index=True)),
                ("html_tag", models.TextField()),
                ("display", models.JSONField(null=True)),
                ("is_disclosed", models.BooleanField(default=False, db_index=True)),
                ("disclosure_type", models.TextField(null=True, db_index=True)),
                ("config_ref", models.TextField(null=True, db_index=True)),
                ("own_issues", models.JSONField(default=list)),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=["page", "id_digest"], name="veratag_unique_page_content"
                    )
                ],
            },
        ),
        migrations.CreateModel(
            name="Configuration",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("ref", models.TextField(unique=True)),
                ("name", models.TextField()),
                ("placement_refs", models.JSONField()),
                ("slots", models.JSONField()),
                ("issues", models.JSONField()),
            ],
        ),
        migrations.CreateModel(
            name="Placement",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("ref", models.TextField(unique=True)),
                ("name", models.TextField()),
                ("schema_name", models.TextField()),
                ("schema_version", models.TextField()),
                ("script_file_name", models.TextField()),
                ("script_version", models.TextField()),
                ("raw_params", models.JSONField()),
                ("slot_bindings", models.JSONField()),
                ("issues", models.JSONField()),
            ],
        ),
        migrations.CreateModel(
            name="TextTemplate",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("ref", models.TextField(unique=True)),
                ("name", models.TextField()),
                ("texts", models.JSONField()),
                ("issues", models.JSONField()),
            ],
        ),
        migrations.CreateModel(
            name="ContentIssue",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                (
                    "content",
                    models.ForeignKey(
                        "veratag.content", on_delete=models.CASCADE, related_name="issues"
                    ),
                ),
                ("reason", models.TextField()),
                ("impact", models.TextField(db_index=True)),
                ("message", models.TextField()),
                ("detected_at", models.DateTimeField(null=True)),
            ],
            options={
                "indexes": [
                    models.Index(fields=["content", "impact"], name="veratag_issue_impact")
                ],
            },
        ),
        migrations.CreateModel(
            name="Renderer",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("filename", models.TextField(unique=True)),
                ("version", models.TextField()),
                ("script_bytes", models.BinaryField()),
                ("sha256", models.CharField(max_length=64)),
                ("updated_at", models.DateTimeField()),
                ("length", models.PositiveIntegerField()),
            ],
        ),
        migrations.CreateModel(
            name="RendererFetchStatus",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("filename", models.TextField(unique=True)),
                ("required_version", models.TextField()),
                ("ok", models.BooleanField()),
                ("http_code", models.PositiveSmallIntegerField()),
                ("http_text", models.TextField()),
                ("source", models.TextField()),
                ("message", models.TextField()),
                ("last_fetch_at", models.DateTimeField(null=True)),
                ("last_attempt_at", models.DateTimeField()),
                ("http_call_made", models.BooleanField()),
            ],
        ),
        migrations.CreateModel(
            name="PushLog",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("received_at", models.DateTimeField(db_index=True)),
                ("instruction", models.TextField()),
                ("ref", models.TextField(null=True)),
                ("applied_successfully", models.BooleanField()),
                ("error_message", models.TextField(null=True)),
            ],
            options={
                "indexes": [
                    models.Index(fields=["-received_at", "-id"], name="veratag_push_newest")
                ],
            },
        ),
    ]
