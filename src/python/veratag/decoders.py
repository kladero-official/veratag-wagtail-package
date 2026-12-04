import json
import math
import re
from collections.abc import Callable, Mapping
from datetime import datetime
from types import MappingProxyType
from urllib.parse import urlsplit

from .dto import (
    ChannelDetails,
    Configuration,
    ContentItem,
    CustomText,
    InstructionKind,
    Issue,
    JsonObject,
    JsonValue,
    Language,
    LanguageMode,
    Placement,
    PushInstruction,
    RenderScriptRequirement,
    SlotValue,
    Snapshot,
    SnapshotPage,
    TextTemplate,
)
from .errors import DecodeError

CHANNEL_PATHS = (
    "channelDashboardPath",
    "channelDisclosureConfigurationsPath",
    "channelDisclosureTextTemplatesPath",
    "channelDisclosurePlacementsPath",
    "channelContentManagementPath",
    "channelSettingsPath",
)


def freeze(value: object, path: str = "$") -> JsonValue:
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float) and math.isfinite(value):
        return value
    if isinstance(value, (list, tuple)):
        return tuple(freeze(item, f"{path}[{i}]") for i, item in enumerate(value))
    if isinstance(value, Mapping):
        result: dict[str, JsonValue] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise DecodeError(path, "object key must be a string")
            result[key] = freeze(item, f"{path}.{key}")
        return MappingProxyType(result)
    raise DecodeError(path, "expected a finite JSON value")


def _pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise DecodeError("$", f"duplicate object key {key}")
        result[key] = value
    return result


def decode_json(raw: bytes) -> JsonValue:
    try:
        value: object = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs)
    except (UnicodeError, json.JSONDecodeError) as error:
        raise DecodeError("$", "invalid UTF-8 JSON") from error
    return freeze(value)


def thaw(value: JsonValue) -> object:
    if isinstance(value, Mapping):
        return {key: thaw(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [thaw(item) for item in value]
    return value


def encode_json(value: JsonValue) -> str:
    return json.dumps(thaw(value), ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def obj(value: JsonValue, path: str) -> JsonObject:
    if not isinstance(value, Mapping):
        raise DecodeError(path, "expected object")
    return value


def array(value: JsonValue, path: str) -> tuple[JsonValue, ...]:
    if not isinstance(value, tuple):
        raise DecodeError(path, "expected array")
    return value


def required(data: JsonObject, key: str, path: str) -> JsonValue:
    if key not in data:
        raise DecodeError(f"{path}.{key}", "missing required field")
    return data[key]


def string(value: JsonValue, path: str, blank: bool = False) -> str:
    if not isinstance(value, str) or (not blank and not value.strip()):
        raise DecodeError(path, "expected string" if blank else "expected nonblank string")
    return value


def text(data: JsonObject, key: str, path: str, blank: bool = False) -> str:
    return string(required(data, key, path), f"{path}.{key}", blank)


def nullable_string(value: JsonValue, path: str) -> str | None:
    if value is None:
        return None
    normalized = string(value, path, True).strip()
    return normalized if normalized else None


def boolean(value: JsonValue, path: str) -> bool:
    if not isinstance(value, bool):
        raise DecodeError(path, "expected boolean")
    return value


def mode(value: JsonValue, path: str) -> LanguageMode | None:
    if value is None or value == "":
        return None
    for item in LanguageMode:
        if value == item.value:
            return item
    raise DecodeError(path, "invalid language mode")


def language(value: JsonValue, path: str) -> Language | None:
    if value is None or value == "":
        return None
    for item in Language:
        if value == item.value:
            return item
    raise DecodeError(path, "unsupported language")


def issue(value: JsonValue, path: str) -> Issue:
    data = obj(value, path)
    ident = data.get("id")
    if ident is not None and (not isinstance(ident, int) or isinstance(ident, bool)):
        raise DecodeError(path + ".id", "expected integer or null")
    detected = nullable_string(data.get("detectedAt"), path + ".detectedAt")
    if detected is not None:
        try:
            stamp = datetime.fromisoformat(detected)
        except ValueError as error:
            raise DecodeError(path + ".detectedAt", "invalid ISO timestamp") from error
        if stamp.tzinfo is None:
            raise DecodeError(path + ".detectedAt", "timestamp must include offset")
    impact = text(data, "impact", path).strip()
    if impact not in ("action_required", "action_recommended"):
        raise DecodeError(path + ".impact", "invalid issue impact")
    return Issue(
        ident,
        text(data, "reason", path).strip(),
        impact,
        text(data, "message", path).strip(),
        detected,
    )


def issues(data: JsonObject, path: str) -> tuple[Issue, ...]:
    return tuple(
        issue(item, f"{path}.issues[{i}]")
        for i, item in enumerate(array(data.get("issues", ()), path + ".issues"))
    )


def mapping[T](
    value: JsonValue, path: str, decode: Callable[[JsonValue, str], T]
) -> Mapping[str, T]:
    return MappingProxyType(
        {
            string(key, path + ".key"): decode(item, f"{path}.{key}")
            for key, item in obj(value, path).items()
        }
    )


def string_map(value: JsonValue, path: str) -> Mapping[str, str]:
    return mapping(value, path, lambda item, key: string(item, key, True))


def slot(value: JsonValue, path: str) -> SlotValue:
    data = obj(value, path)
    if set(data) == {"custom"}:
        return CustomText(text(data, "custom", path, True))
    if set(data) == {"templateRef"}:
        from .dto import TemplateRef

        return TemplateRef(text(data, "templateRef", path).strip())
    raise DecodeError(path, "expected exactly custom or templateRef")


def configuration(value: JsonValue, path: str) -> Configuration:
    data = obj(value, path)
    refs = tuple(
        string(item, path + ".placementRefs")
        for item in array(data.get("placementRefs", ()), path + ".placementRefs")
    )
    slots = mapping(
        data.get("slots", MappingProxyType({})),
        path + ".slots",
        lambda item, key: mapping(item, key, slot),
    )
    return Configuration(text(data, "name", path).strip(), issues(data, path), refs, slots)


def renderer_filename(value: JsonValue, path: str) -> str:
    filename = string(value, path)
    forbidden = {
        "asp",
        "aspx",
        "cgi",
        "phtml",
        "phar",
        "php",
        "php3",
        "php4",
        "php5",
        "php7",
        "php8",
        "pl",
        "py",
        "shtml",
    }
    reserved = {
        "con",
        "prn",
        "aux",
        "nul",
        *(f"com{i}" for i in range(1, 10)),
        *(f"lpt{i}" for i in range(1, 10)),
    }
    if (
        not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*\.js", filename, re.IGNORECASE)
        or ".." in filename
        or filename.lower().split(".")[0] in reserved
        or forbidden.intersection(filename.lower().split(".")[1:-1])
    ):
        raise DecodeError(path, "unsafe renderer filename")
    return filename


def placement(value: JsonValue, path: str) -> Placement:
    data = obj(value, path)
    schema = obj(required(data, "schema", path), path + ".schema")
    script = obj(required(data, "renderScript", path), path + ".renderScript")
    return Placement(
        text(data, "name", path).strip(),
        issues(data, path),
        text(schema, "schemaName", path).strip(),
        text(schema, "schemaVersion", path).strip(),
        RenderScriptRequirement(
            renderer_filename(required(script, "fileName", path), path + ".fileName"),
            text(script, "scriptReleaseVersion", path).strip(),
        ),
        obj(required(data, "rawParams", path), path + ".rawParams"),
        string_map(data.get("slotBindings", MappingProxyType({})), path + ".slotBindings"),
    )


def template(value: JsonValue, path: str) -> TextTemplate:
    data = obj(value, path)
    return TextTemplate(
        text(data, "name", path).strip(),
        issues(data, path),
        string_map(required(data, "texts", path), path + ".texts"),
    )


def content(value: JsonValue, path: str) -> ContentItem:
    data = obj(value, path)
    disclose = data.get("shouldBeDisclosed")
    return ContentItem(
        text(data, "contentId", path).strip(),
        text(data, "contentType", path).strip(),
        text(data, "contentHtmlTag", path).strip(),
        required(data, "contentDisplay", path),
        nullable_string(data.get("disclosureType"), path + ".disclosureType"),
        nullable_string(data.get("configurationRef"), path + ".configurationRef"),
        None if disclose is None else boolean(disclose, path + ".shouldBeDisclosed"),
        issues(data, path),
    )


def page(value: JsonValue, path: str) -> SnapshotPage:
    data = obj(value, path)
    url = text(data, "pageUrl", path).strip()
    if any(ord(character) < 32 or ord(character) == 127 for character in url) or "\\" in url:
        raise DecodeError(path + ".pageUrl", "invalid URL characters")
    try:
        parsed = urlsplit(url)
        port = parsed.port
    except ValueError as error:
        raise DecodeError(path + ".pageUrl", "invalid URL") from error
    if port is not None and not 1 <= port <= 65535:
        raise DecodeError(path + ".pageUrl", "invalid port")
    if not (url.startswith("/") and not url.startswith("//")) and not (
        parsed.scheme in ("https", "http")
        and parsed.hostname
        and not parsed.username
        and not parsed.password
    ):
        raise DecodeError(path + ".pageUrl", "expected absolute HTTP URL or site path")
    items = tuple(
        content(item, f"{path}.content[{i}]")
        for i, item in enumerate(array(required(data, "content", path), path + ".content"))
    )
    if len({item.content_id for item in items}) != len(items):
        raise DecodeError(path + ".content", "duplicate content identifier on page")
    return SnapshotPage(url, items)


def embedded_push_status(value: JsonValue, path: str) -> JsonObject | None:
    if value is None:
        return None
    data = obj(value, path)
    result: dict[str, JsonValue] = {}
    for key in ("configured", "enabled", "hasSecret"):
        result[key] = boolean(required(data, key, path), f"{path}.{key}")
    for key in (
        "secretStub",
        "lastPushAttemptAt",
        "lastPushAttemptStatus",
        "lastPushAttemptStatusMessage",
        "lastSuccessfulPushAt",
        "lastSuccessfulPushMessage",
    ):
        result[key] = nullable_string(required(data, key, path), f"{path}.{key}")
    if result["lastPushAttemptStatus"] not in (None, "SUCCESS", "FAILURE"):
        raise DecodeError(path + ".lastPushAttemptStatus", "invalid push attempt status")
    return MappingProxyType(result)


def channel(value: JsonValue, path: str) -> ChannelDetails:
    data = obj(value, path)
    paths = obj(required(data, "paths", path), path + ".paths")
    result: dict[str, str] = {}
    for key in CHANNEL_PATHS:
        item = text(paths, key, path + ".paths", True)
        if (
            item.startswith("//")
            or ":" in item
            or "\\" in item
            or ".." in item.split("/")
            or any(ord(c) < 32 for c in item)
        ):
            raise DecodeError(path + ".paths." + key, "unsafe dashboard path")
        result[key] = item
    push = data.get("pushApiStatus")
    return ChannelDetails(
        nullable_string(data.get("displayName"), path + ".displayName"),
        MappingProxyType(result),
        mode(
            data.get("visitorPreferredDisclosureLanguageMode"),
            path + ".visitorPreferredDisclosureLanguageMode",
        ),
        language(
            data.get("visitorFallbackDisclosureLanguageBcp47"),
            path + ".visitorFallbackDisclosureLanguageBcp47",
        ),
        embedded_push_status(push, path + ".pushApiStatus"),
    )


def decode_snapshot(value: JsonValue) -> Snapshot:
    data = obj(value, "$")
    pages = tuple(
        page(item, f"$.pages[{i}]")
        for i, item in enumerate(array(required(data, "pages", "$"), "$.pages"))
    )
    if len({item.url for item in pages}) != len(pages):
        raise DecodeError("$.pages", "duplicate page URL")
    return Snapshot(
        channel(required(data, "channelDetails", "$"), "$.channelDetails"),
        mapping(required(data, "configurations", "$"), "$.configurations", configuration),
        mapping(required(data, "placements", "$"), "$.placements", placement),
        mapping(required(data, "textTemplates", "$"), "$.textTemplates", template),
        pages,
        data,
    )


def decode_push(value: JsonValue) -> PushInstruction:
    data = obj(value, "$")
    name = text(data, "instruction", "$").strip()
    for kind in InstructionKind:
        if name == kind.value:
            return PushInstruction(kind, obj(required(data, "data", "$"), "$.data"))
    raise DecodeError("$.instruction", "unsupported instruction")
