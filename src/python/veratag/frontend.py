import re
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from urllib.parse import urlsplit

from .decoders import encode_json
from .dto import (
    Configuration,
    CustomText,
    FrontendResult,
    JsonObject,
    JsonValue,
    PageContext,
    RenderScriptRequirement,
    Snapshot,
    TextTemplate,
)
from .errors import NotRenderable

MANDATORY = ("disclosure_acronym", "disclosure_label", "disclosure_message")


def accept_languages(header: str) -> tuple[str, ...]:
    ranked: list[tuple[float, int, str]] = []
    for index, raw in enumerate(header.split(",")):
        match = re.fullmatch(
            r"\s*([A-Za-z]{1,8}(?:[-_][A-Za-z0-9]{1,8})*)(?:\s*;\s*q=(0(?:\.\d{0,3})?|1(?:\.0{0,3})?))?\s*",
            raw,
            re.IGNORECASE,
        )
        if match:
            quality = float(match.group(2)) if match.group(2) is not None else 1.0
            if quality > 0:
                ranked.append((-quality, index, match.group(1).replace("-", "_")))
    return tuple(dict.fromkeys(item[2] for item in sorted(ranked)))


def normalize_language(value: str) -> str:
    return value.strip().replace("_", "-").lower()


def matches_page(url: str, context: PageContext) -> bool:
    url = url.strip()
    parsed = urlsplit(url)
    if parsed.scheme or parsed.netloc:
        if f"{parsed.scheme.lower()}://{parsed.netloc.lower()}" != context.origin:
            return False
    elif not url.startswith("/") or url.startswith("//"):
        return False
    return (parsed.path.rstrip("/") or "/") == (context.path.rstrip("/") or "/")


def resolve_slots(
    config: Configuration, templates: Mapping[str, TextTemplate]
) -> Mapping[str, Mapping[str, str]]:
    result: dict[str, dict[str, str]] = {}
    for slot, languages in config.slots.items():
        for language, value in languages.items():
            if isinstance(value, CustomText):
                text = value.text
            else:
                template = templates.get(value.ref)
                if template is None or language not in template.texts:
                    continue
                text = template.texts[language]
            result.setdefault(language, {})[slot] = text
    return MappingProxyType(
        {language: MappingProxyType(result[language]) for language in sorted(result)}
    )


@dataclass(frozen=True, slots=True)
class SelectedLanguage:
    language: str
    slots: Mapping[str, str]


def select_language(
    slots: Mapping[str, Mapping[str, str]], candidates: tuple[str, ...], fallback: str
) -> SelectedLanguage | NotRenderable:
    usable = {
        lang: values
        for lang, values in slots.items()
        if all(values.get(key, "").strip() for key in MANDATORY)
    }

    def find(candidate: str) -> str | None:
        candidate = candidate.strip()
        normalized = normalize_language(candidate)
        if candidate in usable:
            return candidate
        for lang in usable:
            if normalize_language(lang) == normalized:
                return lang
        base = candidate.replace("_", "-").split("-")[0]
        if base != candidate:
            if base in usable:
                return base
            for lang in usable:
                if normalize_language(lang) == normalize_language(base):
                    return lang
        return None

    fallback_key = find(fallback)
    if fallback_key is None:
        return NotRenderable("Fallback language lacks mandatory disclosure information.")
    for candidate in candidates:
        chosen = find(candidate)
        if chosen is not None:
            return SelectedLanguage(chosen, MappingProxyType(dict(usable[chosen])))
    return SelectedLanguage(fallback_key, MappingProxyType(dict(usable[fallback_key])))


def assign_value(value: JsonValue, parts: tuple[str, ...], text: str) -> JsonValue | NotRenderable:
    if not parts:
        return text
    first, *remaining = parts
    if not first:
        return NotRenderable("Invalid slot binding path.")
    if isinstance(value, Mapping):
        result = dict(value)
        child = result.get(first, MappingProxyType({}))
        updated = assign_value(child, tuple(remaining), text)
        if isinstance(updated, NotRenderable):
            return updated
        result[first] = updated
        return MappingProxyType(result)
    if isinstance(value, tuple):
        if not re.fullmatch(r"0|[1-9][0-9]*", first) or len(first) > 9 or int(first) >= len(value):
            return NotRenderable("Slot binding list index is invalid.")
        index = int(first)
        updated = assign_value(value[index], tuple(remaining), text)
        if isinstance(updated, NotRenderable):
            return updated
        return value[:index] + (updated,) + value[index + 1 :]
    return NotRenderable("Slot binding traverses a non-container.")


def assign_path(value: JsonObject, parts: tuple[str, ...], text: str) -> JsonObject | NotRenderable:
    if not parts or not all(parts):
        return NotRenderable("Invalid slot binding path.")
    updated = assign_value(value, parts, text)
    if isinstance(updated, Mapping):
        return updated
    if isinstance(updated, NotRenderable):
        return updated
    return NotRenderable("Slot binding must preserve the parameter object.")


def resolve_placements(
    config: Configuration, selected: SelectedLanguage, snapshot: Snapshot
) -> tuple[tuple[JsonObject, RenderScriptRequirement], ...]:
    result: list[tuple[JsonObject, RenderScriptRequirement]] = []
    for ref in config.placement_refs:
        placement = snapshot.placements.get(ref)
        if placement is None:
            continue
        params: JsonObject | NotRenderable = placement.raw_params
        for path, slot in placement.slot_bindings.items():
            value = selected.slots.get(slot)
            if value is None or not value.strip():
                params = NotRenderable("Missing placement slot.")
                break
            if isinstance(params, NotRenderable):
                break
            params = assign_path(params, tuple(path.split(".")), value)
        if isinstance(params, NotRenderable):
            continue
        result.append(
            (
                {
                    "placementName": placement.name,
                    "placementConfigSchema": {
                        "schemaName": placement.schema_name,
                        "schemaVersion": placement.schema_version,
                    },
                    "params": params,
                },
                placement.renderer,
            )
        )
    return tuple(result)


def resolve_snapshot(snapshot: Snapshot, context: PageContext) -> FrontendResult:
    records: list[JsonValue] = []
    required: dict[RenderScriptRequirement, None] = {}
    if snapshot.channel.fallback is not None:
        for page in snapshot.pages:
            if not matches_page(page.url, context):
                continue
            for item in page.content:
                if (
                    item.should_be_disclosed is not True
                    or item.configuration_ref is None
                    or not item.disclosure_type
                ):
                    continue
                config = snapshot.configurations.get(item.configuration_ref)
                if config is None:
                    continue
                selected = select_language(
                    resolve_slots(config, snapshot.templates),
                    context.language_candidates,
                    snapshot.channel.fallback.value,
                )
                if isinstance(selected, NotRenderable):
                    continue
                placements = resolve_placements(config, selected, snapshot)
                if not placements:
                    continue
                records.append(
                    {
                        "contentIdentification": {
                            "contentId": item.content_id,
                            "contentType": item.content_type,
                            "contentHtmlTag": item.html_tag,
                        },
                        "disclosure": {
                            "type": item.disclosure_type,
                            "disclosureInformation": {
                                "disclosureAcronym": selected.slots[MANDATORY[0]].strip(),
                                "disclosureLabel": selected.slots[MANDATORY[1]].strip(),
                                "disclosureGeneralMessage": selected.slots[MANDATORY[2]].strip(),
                                "disclosureLanguage": selected.language,
                            },
                            "disclosurePlacements": tuple(item[0] for item in placements),
                        },
                    }
                )
                required.update(dict.fromkeys(item[1] for item in placements))
    return FrontendResult(
        {"site": context.origin, "page": context.full_url, "contentRecords": tuple(records)},
        tuple(required),
    )


def safe_script_json(value: JsonObject) -> str:
    return (
        encode_json(value)
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("'", "\\u0027")
    )


def resolve_page(context: PageContext) -> FrontendResult:
    from .repositories import SnapshotRepository

    return resolve_snapshot(SnapshotRepository().raw_snapshot(context.path), context)
