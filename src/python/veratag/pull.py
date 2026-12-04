from datetime import timedelta

from django.utils import timezone

from . import models
from .backend import BackendClient, BackendEndpoint, HttpMethod
from .decoders import decode_snapshot, freeze, obj
from .dto import JsonObject
from .errors import BackendError, VeraTagError
from .repositories import ConnectionRepository, SnapshotRepository, locked_connection, require_lease


def status() -> JsonObject:
    with locked_connection() as row:
        batch = models.Batch.objects.order_by("-pk").first()
        attempt = obj(freeze(row.pull_attempt), "attempt")
        return {
            "entryCount": attempt["receivedDisclosureEntryCount"],
            "lastPullSynchronizationStatus": attempt,
            "nextPullSynchronizationAt": row.pull_due_at.isoformat() if row.pull_due_at else None,
            "storedContentCount": models.Content.objects.count(),
            "storedContentSynchronizedAt": batch.fetched_at.isoformat() if batch else None,
            "batchId": None,
            "ok": True,
            "message": "Pull synchronization status loaded successfully.",
        }


class PullService:
    def status(self) -> JsonObject:
        return status()

    def run(self, force: bool = True) -> JsonObject:
        repo = ConnectionRepository()
        lease = repo.claim_job(timezone.now(), force)
        if lease is None:
            return dict(status(), ok=False, message="Synchronization is busy or not due.")
        batch_id = None
        code = 0
        reason = ""
        source = "local-plugin"
        storing = False
        try:
            key = repo.read_api_key()
            result = BackendClient().checked(HttpMethod.GET, BackendEndpoint.PULL, key)
            code, reason, source = result.status, result.reason, "remote-backend-response"
            snapshot = decode_snapshot(result.json())
            storing = True
            with locked_connection() as row:
                require_lease(row, lease)
                batch_id = SnapshotRepository().replace(snapshot, lease)
                now = timezone.now()
                message = "Pull synchronization completed successfully."
                row.pull_attempt = {
                    "httpResponseCode": code,
                    "httpStatusText": reason,
                    "message": message,
                    "ok": True,
                    "receivedDisclosureEntryCount": snapshot.registered_count,
                    "statusSource": source,
                    "updated_at": now.isoformat(),
                }
                row.pull_due_at = now + timedelta(seconds=2700)
                row.lease_token = None
                row.lease_expires_at = None
                row.revision += 1
                row.save(
                    update_fields=[
                        "pull_attempt",
                        "pull_due_at",
                        "lease_token",
                        "lease_expires_at",
                        "revision",
                    ]
                )
            ok = True
        except VeraTagError as error:
            message = error.message
            ok = False
            batch_id = None
            if storing:
                source = "local-plugin"
            if isinstance(error, BackendError):
                code, reason, source = error.http_code, error.http_text, error.source
            now = timezone.now()
            with locked_connection() as row:
                if row.lease_token == lease.token:
                    row.lease_token = None
                    row.lease_expires_at = None
                    if row.revision == lease.revision:
                        row.pull_attempt = {
                            "httpResponseCode": code,
                            "httpStatusText": reason,
                            "message": message,
                            "ok": False,
                            "receivedDisclosureEntryCount": None,
                            "statusSource": source,
                            "updated_at": now.isoformat(),
                        }
                        row.pull_due_at = now + timedelta(seconds=2700)
                    else:
                        row.pull_due_at = now
                        message = "Synchronization result is stale."
                    row.save(
                        update_fields=[
                            "pull_attempt",
                            "pull_due_at",
                            "lease_token",
                            "lease_expires_at",
                        ]
                    )
                else:
                    message = "Synchronization lease expired."
        if ok:
            from .renderers import RendererService

            RendererService().reconcile_all()
        return dict(status(), ok=ok, message=message, batchId=batch_id)
