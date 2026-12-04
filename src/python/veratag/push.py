import re
import secrets
from collections.abc import Mapping
from dataclasses import dataclass

from django.utils import timezone

from . import models
from .backend import BackendClient, BackendEndpoint, HttpMethod
from .crypto import decrypt_secret, encrypt_secret, generate_push_secret
from .decoders import boolean, decode_json, decode_push, language, mode, obj, page, required, text
from .dto import InstructionKind, JsonObject, JsonValue, PushInstruction
from .errors import BackendError, DecodeError, VeraTagError
from .origin import public_origin
from .renderers import RendererService
from .repositories import (
    ConnectionRepository,
    DictionaryRepository,
    IssueRepository,
    digest,
    locked_connection,
    save_content,
    save_dictionary,
    save_page,
)
from .reset import reset_connection

RECEIVE_PATH = "/veratag/v1/push-api/receive"


def empty_status() -> dict[str, JsonValue]:
    return {
        "configured": False,
        "enabled": False,
        "endpointUrl": None,
        "hasCredential": False,
        "secretStub": None,
        "lastPushAttemptAt": None,
        "lastPushAttemptStatus": None,
        "lastPushAttemptStatusMessage": None,
        "lastSuccessfulPushAt": None,
        "lastSuccessfulPushMessage": None,
        "receivingUrl": public_origin() + RECEIVE_PATH,
    }


def decode_status_response(value: JsonValue) -> JsonObject:
    data = obj(value, "$")
    result = empty_status()
    for key in result:
        if key == "receivingUrl":
            continue
        item = required(data, key, "$")
        if key in ("configured", "enabled", "hasCredential"):
            boolean(item, "$." + key)
        elif item is not None and not isinstance(item, str):
            raise DecodeError("$." + key, "expected string or null")
        if key == "lastPushAttemptStatus" and item not in (None, "SUCCESS", "FAILURE"):
            raise DecodeError("$." + key, "invalid push attempt status")
        result[key] = item.strip() or None if isinstance(item, str) else item
    return result


def remote_status(
    method: HttpMethod, endpoint: BackendEndpoint, key: str, body: JsonValue | None = None
) -> JsonObject:
    result = BackendClient().checked(method, endpoint, key, body)
    try:
        return decode_status_response(result.json())
    except DecodeError as error:
        raise BackendError(
            "Push API backend response is invalid.", source="remote-backend-response"
        ) from error


def remove_remote_push(key: str) -> JsonObject:
    data = remote_status(HttpMethod.DELETE, BackendEndpoint.PUSH, key)
    if (
        data["configured"] is not False
        or data["enabled"] is not False
        or data["hasCredential"] is not False
    ):
        raise BackendError(
            "Backend did not confirm push removal.", source="remote-backend-response"
        )
    return data


@dataclass(frozen=True, slots=True)
class PushResult:
    body: JsonObject
    status: int


def failure(code: str, message: str, status: int) -> PushResult:
    return PushResult({"code": code, "message": message, "data": {"status": status}}, status)


def reference(instruction: str, data: JsonObject) -> str | None:
    for key in (
        "configurationRef",
        "placementRef",
        "textTemplateRef",
        "contentId",
        "channelPublicId",
    ):
        value = data.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    item = data.get("content")
    if instruction == InstructionKind.WEB_CONTENT_UPSERT and isinstance(item, Mapping):
        value = item.get("contentId")
        if isinstance(value, str):
            return value.strip()
    return None


def bundle(data: JsonObject) -> None:
    for kind in ("textTemplates", "placements", "configurations"):
        if kind in data:
            for ref, value in obj(data[kind], kind).items():
                save_dictionary(kind, ref, value)


def required_string(data: JsonObject, key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise VeraTagError("veratag_push_api_invalid_data", f"Missing required {key}.", 400)
    return value.strip()


def instruction_object(data: JsonObject, key: str, kind: InstructionKind) -> JsonObject:
    value = data.get(key)
    if not isinstance(value, Mapping):
        raise VeraTagError("veratag_push_api_invalid_data", f"{kind.value} requires {key}.", 400)
    return value


def require_key() -> str:
    key = ConnectionRepository().read_api_key()
    if not key:
        raise VeraTagError(
            "veratag_push_api_missing_api_key", "Missing Pull Synchronization API Key.", 400
        )
    return key


class PushService:
    def status(self) -> JsonObject:
        key = ConnectionRepository().read_api_key()
        if not key:
            return empty_status()
        return remote_status(HttpMethod.GET, BackendEndpoint.PUSH, key)

    def configure(self) -> JsonObject:
        secret = generate_push_secret()
        with locked_connection() as row:
            key = require_key()
            data = remote_status(
                HttpMethod.PUT,
                BackendEndpoint.PUSH,
                key,
                {"endpointUrl": public_origin() + RECEIVE_PATH, "secret": secret},
            )
            if data["configured"] is not True or data["hasCredential"] is not True:
                raise VeraTagError(
                    "push_configuration_error", "Backend did not confirm push configuration.", 502
                )
            row.push_secret = encrypt_secret(secret)
            row.push_enabled = data["enabled"] is True
            row.revision += 1
            row.save()
        return data

    def set_enabled(self, enabled: bool) -> JsonObject:
        with locked_connection() as row:
            data = remote_status(
                HttpMethod.PATCH, BackendEndpoint.PUSH_ENABLED, require_key(), {"enabled": enabled}
            )
            if data["enabled"] is not enabled:
                raise VeraTagError(
                    "push_configuration_error", "Backend did not confirm requested push state.", 502
                )
            row.push_enabled = enabled
            row.revision += 1
            row.save()
        return data

    def remove(self) -> JsonObject:
        with locked_connection() as row:
            data = remove_remote_push(require_key())
            row.push_enabled = False
            row.push_secret = None
            row.revision += 1
            row.save()
        return data

    def receive(self, authorization: str, raw: bytes) -> PushResult:
        with locked_connection() as row:
            if not row.push_enabled:
                return failure("veratag_push_api_disabled", "Push API receiving is disabled.", 403)
            expected = decrypt_secret(bytes(row.push_secret)) if row.push_secret is not None else ""
            match = re.fullmatch(r"Bearer\s+(.+)", authorization.strip(), re.IGNORECASE)
            if (
                not expected
                or match is None
                or not secrets.compare_digest(expected.encode(), match.group(1).strip().encode())
            ):
                return failure("veratag_push_api_unauthorized", "Invalid push API credential.", 401)
            try:
                envelope = obj(decode_json(raw), "$")
                instruction = text(envelope, "instruction", "$", True).strip()
                data = obj(required(envelope, "data", "$"), "$.data")
            except DecodeError:
                return failure(
                    "veratag_push_api_invalid_payload",
                    "Push payload must contain string instruction and object data.",
                    400,
                )
            if not instruction:
                return failure(
                    "veratag_push_api_invalid_instruction", "Push instruction is required.", 400
                )
            ref = reference(instruction, data)
            try:
                # A savepoint rolls back all mutations while the outer lock keeps
                # the receipt and the authenticated connection consistent.
                with locked_connection():
                    if instruction not in {item.value for item in InstructionKind}:
                        raise VeraTagError(
                            "veratag_push_api_unknown_instruction",
                            f"Unsupported push instruction: {instruction}.",
                            400,
                        )
                    parsed = decode_push(envelope)
                    self.apply(parsed)
            except VeraTagError as error:
                row.last_received_at = timezone.now()
                row.save(update_fields=["last_received_at"])
                models.PushLog.objects.create(
                    received_at=row.last_received_at,
                    instruction=instruction,
                    ref=ref,
                    applied_successfully=False,
                    error_message=error.message,
                )
                return PushResult(
                    {"ok": False, "instruction": instruction, "ref": ref, "message": error.message},
                    error.status,
                )
            fresh = ConnectionRepository().row()
            fresh.revision += 1
            fresh.last_received_at = timezone.now()
            if instruction.startswith("WEB_"):
                fresh.renderer_due_at = fresh.last_received_at
            fresh.save(update_fields=["revision", "last_received_at", "renderer_due_at"])
            models.PushLog.objects.create(
                received_at=fresh.last_received_at,
                instruction=instruction,
                ref=ref,
                applied_successfully=True,
            )
        if instruction.startswith("WEB_"):
            RendererService().reconcile_all()
        return PushResult({"ok": True, "instruction": instruction, "ref": ref}, 200)

    def apply(self, instruction: PushInstruction) -> None:
        kind, data = instruction.kind, instruction.data
        if kind == InstructionKind.CHANNEL_DELETE:
            reset_connection()
            return
        if kind == InstructionKind.CHANNEL_UPSERT:
            row = ConnectionRepository().row()
            value = data.get("displayName", "")
            if not isinstance(value, str):
                raise DecodeError("displayName", "expected string")
            row.channel_display_name = value.strip()
            mode_value = data.get("visitorPreferredDisclosureLanguageMode")
            fallback_value = data.get("visitorFallbackDisclosureLanguageBcp47")
            if (
                isinstance(mode_value, str)
                and mode_value.strip()
                and isinstance(fallback_value, str)
                and fallback_value.strip()
            ):
                selected = mode(mode_value.strip(), "mode")
                fallback = language(fallback_value.strip(), "fallback")
                if selected is not None and fallback is not None:
                    row.visitor_mode, row.fallback = selected.value, fallback.value
            row.save()
            return
        dictionaries = DictionaryRepository()
        previous = dictionaries.references()
        if kind == InstructionKind.WEB_CONTENT_UPSERT:
            url = required_string(data, "pageUrl")
            raw_content = instruction_object(data, "content", kind)
            required_string(raw_content, "contentId")
            parsed_page = page({"pageUrl": url, "content": (raw_content,)}, "$")
            bundle(data)
            save_content(
                save_page(url, models.Batch.objects.order_by("-pk").first()), parsed_page.content[0]
            )
        elif kind == InstructionKind.WEB_CONTENT_DELETE:
            url, ident = required_string(data, "pageUrl"), required_string(data, "contentId")
            models.Content.objects.filter(
                page__url_digest=digest(url),
                page__page_url=url,
                id_digest=digest(ident),
                content_id=ident,
            ).delete()
        else:
            operations = {
                InstructionKind.WEB_CONFIGURATION_UPSERT: (
                    "configurations",
                    "configurationRef",
                    "configuration",
                    models.Configuration,
                    True,
                ),
                InstructionKind.WEB_CONFIGURATION_DELETE: (
                    "configurations",
                    "configurationRef",
                    "configuration",
                    models.Configuration,
                    False,
                ),
                InstructionKind.WEB_PLACEMENT_UPSERT: (
                    "placements",
                    "placementRef",
                    "placement",
                    models.Placement,
                    True,
                ),
                InstructionKind.WEB_PLACEMENT_DELETE: (
                    "placements",
                    "placementRef",
                    "placement",
                    models.Placement,
                    False,
                ),
                InstructionKind.WEB_TEXT_TEMPLATE_UPSERT: (
                    "textTemplates",
                    "textTemplateRef",
                    "textTemplate",
                    models.TextTemplate,
                    True,
                ),
                InstructionKind.WEB_TEXT_TEMPLATE_DELETE: (
                    "textTemplates",
                    "textTemplateRef",
                    "textTemplate",
                    models.TextTemplate,
                    False,
                ),
            }
            collection, ref_key, field, model, upsert = operations[kind]
            ref = required_string(data, ref_key)
            if upsert:
                entry = instruction_object(data, field, kind)
                if kind == InstructionKind.WEB_CONFIGURATION_UPSERT:
                    bundle(data)
                save_dictionary(collection, ref, entry)
            else:
                model._default_manager.filter(ref=ref).delete()
        dictionaries.collect_detached(previous)
        IssueRepository().reconcile_all()
