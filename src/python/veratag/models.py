from django.db import models

from .decoders import CHANNEL_PATHS


def initial_paths() -> dict[str, str]:
    return dict.fromkeys(CHANNEL_PATHS, "")


def initial_attempt() -> dict[str, str | int | bool | None]:
    return {
        "httpResponseCode": 0,
        "httpStatusText": "",
        "message": "",
        "ok": False,
        "receivedDisclosureEntryCount": None,
        "statusSource": "local-plugin",
        "updated_at": "",
    }


class Connection(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    api_key = models.BinaryField(null=True, editable=False)
    push_secret = models.BinaryField(null=True, editable=False)
    push_enabled = models.BooleanField(default=False)
    last_received_at = models.DateTimeField(null=True)
    channel_display_name = models.TextField(default="")
    channel_paths = models.JSONField(default=initial_paths)
    visitor_mode = models.CharField(max_length=32, default="")
    fallback = models.CharField(max_length=16, default="")
    has_connected = models.BooleanField(default=False)
    pull_attempt = models.JSONField(default=initial_attempt)
    pull_due_at = models.DateTimeField(null=True)
    renderer_due_at = models.DateTimeField(null=True)
    renderer_lease_token = models.UUIDField(null=True)
    renderer_lease_expires_at = models.DateTimeField(null=True)
    heartbeat_at = models.DateTimeField(null=True)
    lease_token = models.UUIDField(null=True)
    lease_expires_at = models.DateTimeField(null=True)
    revision = models.PositiveBigIntegerField(default=0)
    verification_token = models.TextField(null=True)
    embedded_push_status = models.JSONField(null=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(id=1), name="veratag_single_connection")
        ]
        permissions = [("manage_connection", "Can manage vera[tag] connection")]


class Batch(models.Model):
    fetched_at = models.DateTimeField()
    registered_count = models.PositiveIntegerField()


class Page(models.Model):
    batch = models.ForeignKey(Batch, null=True, on_delete=models.CASCADE)
    page_url = models.TextField()
    url_digest = models.CharField(max_length=64, unique=True)
    normalized_digest = models.CharField(max_length=64, db_index=True)


class Content(models.Model):
    page = models.ForeignKey(Page, on_delete=models.CASCADE, related_name="items")
    content_id = models.TextField()
    id_digest = models.CharField(max_length=64)
    content_type = models.TextField(db_index=True)
    html_tag = models.TextField()
    display = models.JSONField(null=True)
    is_disclosed = models.BooleanField(default=False, db_index=True)
    disclosure_type = models.TextField(null=True, db_index=True)
    config_ref = models.TextField(null=True, db_index=True)
    own_issues = models.JSONField(default=list)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["page", "id_digest"], name="veratag_unique_page_content"
            )
        ]


class Configuration(models.Model):
    ref = models.TextField(unique=True)
    name = models.TextField()
    placement_refs = models.JSONField()
    slots = models.JSONField()
    issues = models.JSONField()


class Placement(models.Model):
    ref = models.TextField(unique=True)
    name = models.TextField()
    schema_name = models.TextField()
    schema_version = models.TextField()
    script_file_name = models.TextField()
    script_version = models.TextField()
    raw_params = models.JSONField()
    slot_bindings = models.JSONField()
    issues = models.JSONField()


class TextTemplate(models.Model):
    ref = models.TextField(unique=True)
    name = models.TextField()
    texts = models.JSONField()
    issues = models.JSONField()


class ContentIssue(models.Model):
    content = models.ForeignKey(Content, on_delete=models.CASCADE, related_name="issues")
    reason = models.TextField()
    impact = models.TextField(db_index=True)
    message = models.TextField()
    detected_at = models.DateTimeField(null=True)

    class Meta:
        indexes = [models.Index(fields=["content", "impact"], name="veratag_issue_impact")]


class Renderer(models.Model):
    filename = models.TextField(unique=True)
    version = models.TextField()
    script_bytes = models.BinaryField()
    sha256 = models.CharField(max_length=64)
    updated_at = models.DateTimeField()
    length = models.PositiveIntegerField()


class RendererFetchStatus(models.Model):
    filename = models.TextField(unique=True)
    required_version = models.TextField()
    ok = models.BooleanField()
    http_code = models.PositiveSmallIntegerField()
    http_text = models.TextField()
    source = models.TextField()
    message = models.TextField()
    last_fetch_at = models.DateTimeField(null=True)
    last_attempt_at = models.DateTimeField()
    http_call_made = models.BooleanField()


class PushLog(models.Model):
    received_at = models.DateTimeField(db_index=True)
    instruction = models.TextField()
    ref = models.TextField(null=True)
    applied_successfully = models.BooleanField()
    error_message = models.TextField(null=True)

    class Meta:
        indexes = [models.Index(fields=["-received_at", "-id"], name="veratag_push_newest")]
