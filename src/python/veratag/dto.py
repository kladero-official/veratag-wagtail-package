from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import final

type JsonScalar = None | bool | int | float | str
type JsonValue = JsonScalar | tuple[JsonValue, ...] | Mapping[str, JsonValue]
type JsonObject = Mapping[str, JsonValue]


class LanguageMode(StrEnum):
    VISITOR_PREFERRED = "visitor_preferred"
    SERVER_PREFERRED = "server_preferred"


class Language(StrEnum):
    BG = "bg"
    HR = "hr"
    CS = "cs"
    DA = "da"
    NL = "nl"
    EN = "en"
    ET = "et"
    FI = "fi"
    FR = "fr"
    DE = "de"
    EL = "el"
    HU = "hu"
    GA = "ga"
    IT = "it"
    LV = "lv"
    LT = "lt"
    MT = "mt"
    PL = "pl"
    PT = "pt"
    RO = "ro"
    SK = "sk"
    SL = "sl"
    ES = "es"
    SV = "sv"


class StatusSource(StrEnum):
    LOCAL = "local-plugin"
    BACKEND = "remote-backend-response"
    HTTP = "remote-http-protocol"


class InstructionKind(StrEnum):
    WEB_CONTENT_UPSERT = "WEB_CONTENT_UPSERT"
    WEB_CONTENT_DELETE = "WEB_CONTENT_DELETE"
    WEB_CONFIGURATION_UPSERT = "WEB_CONFIGURATION_UPSERT"
    WEB_CONFIGURATION_DELETE = "WEB_CONFIGURATION_DELETE"
    WEB_PLACEMENT_UPSERT = "WEB_PLACEMENT_UPSERT"
    WEB_PLACEMENT_DELETE = "WEB_PLACEMENT_DELETE"
    WEB_TEXT_TEMPLATE_UPSERT = "WEB_TEXT_TEMPLATE_UPSERT"
    WEB_TEXT_TEMPLATE_DELETE = "WEB_TEXT_TEMPLATE_DELETE"
    CHANNEL_UPSERT = "CHANNEL_UPSERT"
    CHANNEL_DELETE = "CHANNEL_DELETE"


@final
@dataclass(frozen=True, slots=True)
class Issue:
    id: int | None
    reason: str
    impact: str
    message: str
    detected_at: str | None

    def wire(self) -> JsonObject:
        return {
            "id": self.id,
            "reason": self.reason,
            "impact": self.impact,
            "message": self.message,
            "detectedAt": self.detected_at,
        }


@final
@dataclass(frozen=True, slots=True)
class RenderScriptRequirement:
    filename: str
    version: str


@final
@dataclass(frozen=True, slots=True)
class CustomText:
    text: str


@final
@dataclass(frozen=True, slots=True)
class TemplateRef:
    ref: str


type SlotValue = CustomText | TemplateRef
type Slots = Mapping[str, Mapping[str, SlotValue]]


@final
@dataclass(frozen=True, slots=True)
class Configuration:
    name: str
    issues: tuple[Issue, ...]
    placement_refs: tuple[str, ...]
    slots: Slots


@final
@dataclass(frozen=True, slots=True)
class Placement:
    name: str
    issues: tuple[Issue, ...]
    schema_name: str
    schema_version: str
    renderer: RenderScriptRequirement
    raw_params: JsonObject
    slot_bindings: Mapping[str, str]


@final
@dataclass(frozen=True, slots=True)
class TextTemplate:
    name: str
    issues: tuple[Issue, ...]
    texts: Mapping[str, str]


@final
@dataclass(frozen=True, slots=True)
class ContentItem:
    content_id: str
    content_type: str
    html_tag: str
    display: JsonValue
    disclosure_type: str | None
    configuration_ref: str | None
    should_be_disclosed: bool | None
    issues: tuple[Issue, ...]


@final
@dataclass(frozen=True, slots=True)
class SnapshotPage:
    url: str
    content: tuple[ContentItem, ...]


@final
@dataclass(frozen=True, slots=True)
class ChannelDetails:
    name: str | None
    paths: Mapping[str, str]
    mode: LanguageMode | None
    fallback: Language | None
    push_status: JsonObject | None


@final
@dataclass(frozen=True, slots=True)
class Snapshot:
    channel: ChannelDetails
    configurations: Mapping[str, Configuration]
    placements: Mapping[str, Placement]
    templates: Mapping[str, TextTemplate]
    pages: tuple[SnapshotPage, ...]
    raw: JsonObject

    @property
    def registered_count(self) -> int:
        return sum(len(page.content) for page in self.pages)


@final
@dataclass(frozen=True, slots=True)
class PushInstruction:
    kind: InstructionKind
    data: JsonObject


@final
@dataclass(frozen=True, slots=True)
class PageContext:
    origin: str
    full_url: str
    path: str
    language_candidates: tuple[str, ...]


@final
@dataclass(frozen=True, slots=True)
class FrontendResult:
    payload: JsonObject
    renderers: tuple[RenderScriptRequirement, ...]
