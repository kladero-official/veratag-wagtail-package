from collections import defaultdict
from dataclasses import dataclass
from datetime import timedelta
from hashlib import sha256

from django.utils import timezone

from . import models
from .backend import BackendClient, BackendEndpoint, HttpMethod
from .decoders import renderer_filename
from .dto import JsonObject, JsonValue
from .errors import BackendError, DecodeError, VeraTagError
from .repositories import ConnectionRepository, locked_connection, renderer_lease_valid


@dataclass(frozen=True, slots=True)
class CachedRenderer:
    filename: str
    version: str
    body: bytes
    digest: str


def required_versions() -> dict[str, set[str]]:
    pairs: dict[str, set[str]] = defaultdict(set)
    for name, version in models.Placement.objects.values_list(
        "script_file_name", "script_version"
    ).distinct():
        pairs[name].add(version)
    return dict(sorted(pairs.items()))


def cached(filename: str, version: str) -> CachedRenderer | None:
    row = models.Renderer.objects.filter(filename=filename, version=version).first()
    if row is None:
        return None
    body = bytes(row.script_bytes)
    if sha256(body).hexdigest() != row.sha256 or len(body) != row.length:
        return None
    return CachedRenderer(filename, version, body, row.sha256)


class RendererService:
    def status(self) -> JsonObject:
        with locked_connection():
            return self._status()

    def _status(self) -> JsonObject:
        entries: list[JsonValue] = []
        all_ok = True
        for filename, versions in required_versions().items():
            version = ", ".join(sorted(versions))
            stored = models.Renderer.objects.filter(filename=filename).first()
            fetch = models.RendererFetchStatus.objects.filter(filename=filename).first()
            valid = len(versions) == 1 and cached(filename, version) is not None
            ok = valid and (fetch is None or fetch.ok)
            all_ok = all_ok and ok
            error_message = None
            if len(versions) != 1:
                error_message = "Conflicting required renderer versions."
            elif fetch is not None and not fetch.ok:
                error_message = fetch.message
            elif stored is not None and stored.version == version and not valid:
                error_message = "Cached renderer integrity check failed."
            entries.append(
                {
                    "fileName": filename,
                    "requiredVersion": version,
                    "cachedVersion": stored.version if stored else None,
                    "lastFetchOk": ok,
                    "lastFetchErrorMessage": error_message,
                    "lastFetchAt": fetch.last_fetch_at.isoformat()
                    if fetch and fetch.last_fetch_at
                    else None,
                }
            )
        message = (
            "No render scripts are currently required."
            if not entries
            else "All required render scripts are cached."
            if all_ok
            else "One or more required render scripts are missing or stale."
        )
        return {"ok": all_ok, "message": message, "statuses": tuple(entries)}

    def reconcile_all(self, force: bool = True) -> JsonObject:
        repo = ConnectionRepository()
        lease = repo.claim_renderer_job(timezone.now(), force)
        if lease is None:
            return self.status()
        with locked_connection() as row:
            if renderer_lease_valid(row, lease):
                requirements = required_versions()
            else:
                requirements = {}
        for filename, versions in requirements.items():
            with locked_connection() as row:
                if not renderer_lease_valid(row, lease):
                    break
            version = ", ".join(sorted(versions))
            prior = models.RendererFetchStatus.objects.filter(filename=filename).first()
            last_fetch = prior.last_fetch_at if prior else None
            body: bytes | None = None
            http_code = 0
            http_text = ""
            source = "local-plugin"
            called = False
            try:
                renderer_filename(filename, "renderer")
                if len(versions) != 1:
                    raise BackendError("Conflicting required renderer versions.")
                if cached(filename, version) is not None:
                    message = "Render script is already up to date."
                else:
                    key = repo.read_api_key()
                    called = True
                    last_fetch = timezone.now()
                    response = BackendClient().checked(
                        HttpMethod.GET, BackendEndpoint.RENDER, key, version=version
                    )
                    http_code, http_text = response.status, response.reason
                    source = "remote-backend-response"
                    if not response.body.strip():
                        raise BackendError(
                            "Renderer response is empty.",
                            response.status,
                            response.reason,
                            "remote-backend-response",
                        )
                    try:
                        response.body.decode("utf-8")
                    except UnicodeError as error:
                        raise BackendError(
                            "Renderer response is not valid UTF-8.",
                            response.status,
                            response.reason,
                            "remote-backend-response",
                        ) from error
                    body = response.body
                    last_fetch = timezone.now()
                    message = "Render script downloaded successfully."
                ok = True
            except VeraTagError as error:
                ok = False
                message = error.message
                if isinstance(error, BackendError):
                    http_code, http_text, source = error.http_code, error.http_text, error.source
            with locked_connection() as row:
                if (
                    not renderer_lease_valid(row, lease)
                    or required_versions().get(filename) != versions
                ):
                    break
                if body is not None:
                    models.Renderer.objects.update_or_create(
                        filename=filename,
                        defaults={
                            "version": version,
                            "script_bytes": body,
                            "sha256": sha256(body).hexdigest(),
                            "length": len(body),
                            "updated_at": timezone.now(),
                        },
                    )
                models.RendererFetchStatus.objects.update_or_create(
                    filename=filename,
                    defaults={
                        "required_version": version,
                        "ok": ok,
                        "http_code": http_code,
                        "http_text": http_text,
                        "source": source,
                        "message": message,
                        "last_fetch_at": last_fetch,
                        "last_attempt_at": timezone.now(),
                        "http_call_made": called,
                    },
                )
        with locked_connection() as row:
            if row.renderer_lease_token == lease.token:
                if renderer_lease_valid(row, lease):
                    required = tuple(required_versions())
                    models.Renderer.objects.exclude(filename__in=required).delete()
                    models.RendererFetchStatus.objects.exclude(filename__in=required).delete()
                    row.renderer_due_at = timezone.now() + timedelta(seconds=2700)
                row.renderer_lease_token = None
                row.renderer_lease_expires_at = None
                row.save(
                    update_fields=[
                        "renderer_due_at",
                        "renderer_lease_token",
                        "renderer_lease_expires_at",
                    ]
                )
        return self.status()

    def public_asset(self, filename: str, version: str, digest: str) -> CachedRenderer | None:
        try:
            renderer_filename(filename, "filename")
        except DecodeError:
            return None
        with locked_connection():
            if required_versions().get(filename) != {version}:
                return None
            entry = cached(filename, version)
            if entry is None or entry.digest != digest:
                return None
            return entry
