from datetime import timedelta

from django.utils import timezone

from . import models
from .dto import JsonObject
from .errors import BackendError
from .repositories import ConnectionRepository, locked_connection


def reset_connection() -> None:
    with locked_connection() as row:
        for model in (
            models.Page,
            models.Batch,
            models.Configuration,
            models.Placement,
            models.TextTemplate,
            models.Renderer,
            models.RendererFetchStatus,
            models.PushLog,
        ):
            model.objects.all().delete()
        row.api_key = None
        row.push_secret = None
        row.push_enabled = False
        row.last_received_at = None
        row.channel_display_name = ""
        row.channel_paths = models.initial_paths()
        row.visitor_mode = ""
        row.fallback = ""
        row.has_connected = False
        row.pull_attempt = models.initial_attempt()
        now = timezone.now()
        row.pull_due_at = now
        row.renderer_due_at = now + timedelta(seconds=2700)
        row.heartbeat_at = None
        row.renderer_lease_token = None
        row.renderer_lease_expires_at = None
        row.lease_token = None
        row.lease_expires_at = None
        row.verification_token = None
        row.embedded_push_status = None
        row.revision += 1
        row.save()


def unregister_from_channel() -> JsonObject:
    warning = None
    with locked_connection():
        key = ConnectionRepository().read_api_key()
        if key:
            try:
                from .push import remove_remote_push

                remove_remote_push(key)
            except BackendError as error:
                warning = error.message
        reset_connection()
    return {"ok": True, "backendRemovalWarning": warning}
