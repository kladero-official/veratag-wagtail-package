from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from hashlib import sha256
from urllib.parse import urlsplit
from uuid import UUID, uuid4

from django.db import DatabaseError, transaction
from django.db.models import Prefetch
from django.utils import timezone

from . import models
from .crypto import decrypt_secret, encrypt_secret
from .decoders import configuration, decode_snapshot, freeze, issues, obj, placement, template, thaw
from .dto import ContentItem, JsonObject, JsonValue, Snapshot, TemplateRef
from .errors import IntegrityError, PersistenceError


def digest(value: str) -> str:
    return sha256(value.encode("utf-8")).hexdigest()


def normalized_path(value: str) -> str:
    return urlsplit(value.strip()).path.rstrip("/") or "/"


@contextmanager
def locked_connection() -> Iterator[models.Connection]:
    try:
        with transaction.atomic():
            models.Connection.objects.get_or_create(pk=1)
            yield models.Connection.objects.select_for_update().get(pk=1)
    except DatabaseError as error:
        raise PersistenceError() from error


@dataclass(frozen=True, slots=True)
class ConnectionState:
    has_connected: bool
    revision: int
    push_enabled: bool
    visitor_mode: str
    fallback: str
    verification_token: str | None
    due_at: datetime | None
    heartbeat: datetime | None


@dataclass(frozen=True, slots=True)
class JobLease:
    token: UUID
    revision: int
    expires: datetime


class ConnectionRepository:
    def row(self) -> models.Connection:
        return models.Connection.objects.get_or_create(pk=1)[0]

    def read(self) -> ConnectionState:
        row = self.row()
        return ConnectionState(
            row.has_connected,
            row.revision,
            row.push_enabled,
            row.visitor_mode,
            row.fallback,
            row.verification_token,
            row.pull_due_at,
            row.heartbeat_at,
        )

    def read_api_key(self) -> str:
        value = self.row().api_key
        return "" if value is None else decrypt_secret(bytes(value))

    def read_push_secret(self) -> str:
        value = self.row().push_secret
        return "" if value is None else decrypt_secret(bytes(value))

    def update_key(self, key: str) -> bool:
        key = key.strip()
        with locked_connection() as row:
            old = "" if row.api_key is None else decrypt_secret(bytes(row.api_key))
            if key == old:
                return False
            row.api_key = encrypt_secret(key) if key else None
            row.pull_attempt = models.initial_attempt()
            row.pull_due_at = timezone.now()
            row.revision += 1
            row.save(update_fields=["api_key", "pull_attempt", "pull_due_at", "revision"])
        return True

    def claim_job(self, now: datetime, force: bool) -> JobLease | None:
        with locked_connection() as row:
            if row.lease_expires_at is not None and row.lease_expires_at > now:
                return None
            if not force and row.pull_due_at is not None and row.pull_due_at > now:
                return None
            token = uuid4()
            expiry = now + timedelta(minutes=5)
            row.lease_token = token
            row.lease_expires_at = expiry
            row.save(update_fields=["lease_token", "lease_expires_at"])
            return JobLease(token, row.revision, expiry)

    def claim_renderer_job(self, now: datetime, force: bool) -> JobLease | None:
        with locked_connection() as row:
            if row.renderer_lease_expires_at is not None and row.renderer_lease_expires_at > now:
                return None
            if not force and row.renderer_due_at is not None and row.renderer_due_at > now:
                return None
            token = uuid4()
            expiry = now + timedelta(minutes=5)
            row.renderer_lease_token = token
            row.renderer_lease_expires_at = expiry
            row.save(update_fields=["renderer_lease_token", "renderer_lease_expires_at"])
            return JobLease(token, row.revision, expiry)


def renderer_lease_valid(row: models.Connection, lease: JobLease) -> bool:
    return (
        row.renderer_lease_token == lease.token
        and row.revision == lease.revision
        and lease.expires > timezone.now()
    )


def require_lease(row: models.Connection, lease: JobLease) -> None:
    if (
        row.lease_token != lease.token
        or row.revision != lease.revision
        or lease.expires <= timezone.now()
    ):
        raise IntegrityError("Synchronization result is stale.")


def save_dictionary(kind: str, ref: str, data: JsonValue) -> None:
    if kind == "configurations":
        parsed = configuration(data, ref)
        raw = obj(data, ref)
        models.Configuration.objects.update_or_create(
            ref=ref,
            defaults={
                "name": parsed.name,
                "placement_refs": list(parsed.placement_refs),
                "slots": thaw(raw.get("slots", {})),
                "issues": [thaw(x.wire()) for x in parsed.issues],
            },
        )
    elif kind == "placements":
        parsed_placement = placement(data, ref)
        models.Placement.objects.update_or_create(
            ref=ref,
            defaults={
                "name": parsed_placement.name,
                "schema_name": parsed_placement.schema_name,
                "schema_version": parsed_placement.schema_version,
                "script_file_name": parsed_placement.renderer.filename,
                "script_version": parsed_placement.renderer.version,
                "raw_params": thaw(parsed_placement.raw_params),
                "slot_bindings": dict(parsed_placement.slot_bindings),
                "issues": [thaw(x.wire()) for x in parsed_placement.issues],
            },
        )
    elif kind == "textTemplates":
        parsed_template = template(data, ref)
        models.TextTemplate.objects.update_or_create(
            ref=ref,
            defaults={
                "name": parsed_template.name,
                "texts": dict(parsed_template.texts),
                "issues": [thaw(x.wire()) for x in parsed_template.issues],
            },
        )
    else:
        raise IntegrityError("Unknown dictionary kind.")


def save_page(url: str, batch: models.Batch | None = None) -> models.Page:
    row, created = models.Page.objects.get_or_create(
        url_digest=digest(url),
        defaults={
            "page_url": url,
            "normalized_digest": digest(normalized_path(url)),
            "batch": batch,
        },
    )
    if not created and row.page_url != url:
        raise IntegrityError("Page digest collision.")
    return row


def save_content(page: models.Page, item: ContentItem) -> models.Content:
    row, created = models.Content.objects.get_or_create(
        page=page,
        id_digest=digest(item.content_id),
        defaults={
            "content_id": item.content_id,
            "content_type": item.content_type,
            "html_tag": item.html_tag,
            "display": thaw(item.display),
            "is_disclosed": item.should_be_disclosed is True,
            "disclosure_type": item.disclosure_type,
            "config_ref": item.configuration_ref,
            "own_issues": [thaw(x.wire()) for x in item.issues],
        },
    )
    if not created:
        if row.content_id != item.content_id:
            raise IntegrityError("Content identifier digest collision.")
        row.content_type = item.content_type
        row.html_tag = item.html_tag
        row.display = thaw(item.display)
        row.is_disclosed = item.should_be_disclosed is True
        row.disclosure_type = item.disclosure_type
        row.config_ref = item.configuration_ref
        row.own_issues = [thaw(x.wire()) for x in item.issues]
        row.save()
    return row


def configuration_wire(row: models.Configuration) -> JsonObject:
    return {
        "name": row.name,
        "placementRefs": freeze(row.placement_refs),
        "slots": freeze(row.slots),
        "issues": freeze(row.issues),
    }


def placement_wire(row: models.Placement) -> JsonObject:
    return {
        "name": row.name,
        "schema": {"schemaName": row.schema_name, "schemaVersion": row.schema_version},
        "renderScript": {
            "fileName": row.script_file_name,
            "scriptReleaseVersion": row.script_version,
        },
        "rawParams": freeze(row.raw_params),
        "slotBindings": freeze(row.slot_bindings),
        "issues": freeze(row.issues),
    }


def template_wire(row: models.TextTemplate) -> JsonObject:
    return {"name": row.name, "texts": freeze(row.texts), "issues": freeze(row.issues)}


def issue_wire(issue: models.ContentIssue) -> JsonObject:
    return {
        "id": issue.pk,
        "reason": issue.reason,
        "impact": issue.impact,
        "message": issue.message,
        "detectedAt": issue.detected_at.isoformat() if issue.detected_at is not None else None,
    }


class IssueRepository:
    def reconcile_all(self) -> None:
        configs = {
            row.ref: configuration(configuration_wire(row), row.ref)
            for row in models.Configuration.objects.all()
        }
        placements = {
            row.ref: placement(placement_wire(row), row.ref)
            for row in models.Placement.objects.all()
        }
        templates = {
            row.ref: template(template_wire(row), row.ref)
            for row in models.TextTemplate.objects.all()
        }
        for row in models.Content.objects.all().iterator():
            aggregate = list(issues({"issues": freeze(row.own_issues)}, "content"))
            conf = configs.get(row.config_ref) if row.config_ref is not None else None
            if conf is not None:
                aggregate.extend(conf.issues)
                for ref in conf.placement_refs:
                    if ref in placements:
                        aggregate.extend(placements[ref].issues)
                refs = dict.fromkeys(
                    slot.ref
                    for languages in conf.slots.values()
                    for slot in languages.values()
                    if isinstance(slot, TemplateRef)
                )
                for ref in refs:
                    if ref in templates:
                        aggregate.extend(templates[ref].issues)
            row.issues.all().delete()
            models.ContentIssue.objects.bulk_create(
                [
                    models.ContentIssue(
                        content=row,
                        reason=item.reason,
                        impact=item.impact,
                        message=item.message,
                        detected_at=datetime.fromisoformat(item.detected_at)
                        if item.detected_at
                        else None,
                    )
                    for item in aggregate
                ]
            )


@dataclass(frozen=True, slots=True)
class DictionaryReferences:
    configurations: frozenset[str]
    placements: frozenset[str]
    templates: frozenset[str]
    renderers: frozenset[str]


class DictionaryRepository:
    def references(self) -> DictionaryReferences:
        configs = frozenset(
            ref for ref in models.Content.objects.values_list("config_ref", flat=True) if ref
        )
        placements: set[str] = set()
        templates: set[str] = set()
        for row in models.Configuration.objects.all():
            conf = configuration(configuration_wire(row), row.ref)
            placements.update(conf.placement_refs)
            templates.update(
                slot.ref
                for languages in conf.slots.values()
                for slot in languages.values()
                if isinstance(slot, TemplateRef)
            )
        renderers = frozenset(models.Placement.objects.values_list("script_file_name", flat=True))
        return DictionaryReferences(configs, frozenset(placements), frozenset(templates), renderers)

    def collect_detached(self, previous: DictionaryReferences) -> None:
        current = self.references()
        before_removal = current
        # Only configurations that lost a content reference are candidates.
        models.Configuration.objects.filter(
            ref__in=previous.configurations - current.configurations
        ).delete()
        current = self.references()
        models.Placement.objects.filter(
            ref__in=(previous.placements | before_removal.placements) - current.placements
        ).delete()
        models.TextTemplate.objects.filter(
            ref__in=(previous.templates | before_removal.templates) - current.templates
        ).delete()
        current = self.references()
        dropped = (previous.renderers | before_removal.renderers) - current.renderers
        models.Renderer.objects.filter(filename__in=dropped).delete()
        models.RendererFetchStatus.objects.filter(filename__in=dropped).delete()


class SnapshotRepository:
    def replace(self, snapshot: Snapshot, lease: JobLease) -> int:
        with locked_connection() as row:
            require_lease(row, lease)
            dictionaries = DictionaryRepository()
            previous = dictionaries.references()
            models.Page.objects.all().delete()
            models.Batch.objects.all().delete()
            batch = models.Batch.objects.create(
                fetched_at=timezone.now(), registered_count=snapshot.registered_count
            )
            for kind in ("textTemplates", "placements", "configurations"):
                for ref, data in obj(snapshot.raw[kind], kind).items():
                    save_dictionary(kind, ref, data)
            for page in snapshot.pages:
                stored = save_page(page.url, batch)
                for item in page.content:
                    save_content(stored, item)
            dictionaries.collect_detached(previous)
            IssueRepository().reconcile_all()
            row.channel_display_name = snapshot.channel.name or ""
            row.channel_paths = dict(snapshot.channel.paths)
            row.visitor_mode = (
                snapshot.channel.mode.value if snapshot.channel.mode is not None else ""
            )
            row.fallback = (
                snapshot.channel.fallback.value if snapshot.channel.fallback is not None else ""
            )
            row.embedded_push_status = thaw(snapshot.channel.push_status)
            row.has_connected = True
            row.renderer_due_at = timezone.now()
            row.save()
            return batch.pk

    def raw_snapshot(self, path: str | None = None, *, admin: bool = False) -> Snapshot:
        with locked_connection() as row:
            pages: list[JsonValue] = []
            page_rows = models.Page.objects.order_by("pk")
            if path is not None:
                page_rows = page_rows.filter(normalized_digest=digest(normalized_path(path)))
            item_rows = models.Content.objects.order_by("pk")
            if admin:
                item_rows = item_rows.prefetch_related(
                    Prefetch("issues", queryset=models.ContentIssue.objects.order_by("pk"))
                )
            for page in page_rows.prefetch_related(Prefetch("items", queryset=item_rows)):
                items: list[JsonValue] = []
                for item in page.items.all():
                    item_issues = (
                        tuple(issue_wire(issue) for issue in item.issues.all())
                        if admin
                        else freeze(item.own_issues)
                    )
                    items.append(
                        {
                            "contentId": item.content_id,
                            "contentType": item.content_type,
                            "contentHtmlTag": item.html_tag,
                            "contentDisplay": freeze(item.display),
                            "disclosureType": item.disclosure_type,
                            "configurationRef": item.config_ref,
                            "shouldBeDisclosed": item.is_disclosed
                            if item.config_ref is not None
                            else None,
                            "issues": item_issues,
                        }
                    )
                pages.append({"pageUrl": page.page_url, "content": tuple(items)})
            return decode_snapshot(
                {
                    "channelDetails": {
                        "displayName": row.channel_display_name,
                        "paths": freeze(row.channel_paths),
                        "visitorPreferredDisclosureLanguageMode": row.visitor_mode,
                        "visitorFallbackDisclosureLanguageBcp47": row.fallback,
                        "pushApiStatus": None if admin else freeze(row.embedded_push_status),
                    },
                    "configurations": {
                        item.ref: configuration_wire(item)
                        for item in models.Configuration.objects.order_by("ref")
                    },
                    "placements": {
                        item.ref: placement_wire(item)
                        for item in models.Placement.objects.order_by("ref")
                    },
                    "textTemplates": {
                        item.ref: template_wire(item)
                        for item in models.TextTemplate.objects.order_by("ref")
                    },
                    "pages": tuple(pages),
                }
            )
