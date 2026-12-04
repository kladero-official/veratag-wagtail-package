from collections.abc import Callable

from django.http import HttpRequest, JsonResponse
from django.utils import timezone

from . import models, verification
from ._build_config import BACKEND_BASE_URL, DASHBOARD_BASE_URL
from .backend import BackendClient, BackendEndpoint, HttpMethod
from .content_query import ContentRepository, PushLogRepository, decode_content_query, paging
from .decoders import boolean, decode_json, freeze, language, mode, obj, text, thaw
from .dto import JsonObject, JsonValue
from .errors import DecodeError, VeraTagError
from .host_setup import database_ready, inspect_host
from .pull import PullService
from .push import PushService
from .renderers import RendererService
from .repositories import ConnectionRepository, SnapshotRepository, locked_connection
from .reset import unregister_from_channel


def authorized(request: HttpRequest) -> bool:
    return (
        request.user.is_authenticated
        and request.user.has_perm("wagtailadmin.access_admin")
        and request.user.has_perm("veratag.manage_connection")
    )


def response(value: JsonObject, status: int = 200) -> JsonResponse:
    result = JsonResponse(thaw(value), status=status, safe=False)
    result["Cache-Control"] = "no-store, private"
    return result


def error_response(error: VeraTagError) -> JsonResponse:
    return response(
        {"code": error.code, "message": error.message, "data": {"status": error.status}},
        error.status,
    )


def body(request: HttpRequest) -> JsonObject:
    return obj(decode_json(request.body), "$")


def language_state(row: models.Connection) -> JsonObject:
    return {
        "preferredMode": row.visitor_mode,
        "fallbackLanguageBcp47": row.fallback,
        "hasBeenSynced": bool(row.visitor_mode and row.fallback),
    }


def dashboard_url(row: models.Connection) -> str:
    paths = obj(freeze(row.channel_paths), "paths")
    path = text(paths, "channelDashboardPath", "paths", True).strip("/")
    return DASHBOARD_BASE_URL.rstrip("/") + "/" + path if path else ""


def get_settings(request: HttpRequest) -> JsonResponse:
    ready = database_ready()
    row = ConnectionRepository().row() if ready else models.Connection()
    key = ConnectionRepository().read_api_key() if ready else ""
    result: dict[str, JsonValue] = {
        "apiKey": key,
        "channelDashboardUrl": dashboard_url(row),
        "channelDisplayName": row.channel_display_name,
        "channelVisitorDisclosureLanguageSettings": language_state(row),
        "compatibility": BackendClient().check_compatibility(key),
        "hasConnectedSuccessfullyAtLeastOnce": row.has_connected,
        "hostSetup": inspect_host(request),
        "lastPullSynchronizationStatus": freeze(row.pull_attempt),
        "veratagDashboardBaseUrl": DASHBOARD_BASE_URL,
    }
    return response(result)


def update_settings(request: HttpRequest) -> JsonResponse:
    data = body(request)
    if "apiKey" in data and ConnectionRepository().update_key(text(data, "apiKey", "$", True)):
        PullService().run()
    return get_settings(request)


def update_language(request: HttpRequest) -> JsonResponse:
    if request.method == "GET":
        return response(language_state(ConnectionRepository().row()))
    data = body(request)
    selected = mode(data.get("preferredMode"), "preferredMode")
    fallback = language(data.get("fallbackLanguageBcp47"), "fallbackLanguageBcp47")
    if selected is None or fallback is None:
        raise DecodeError("$", "both language settings are required")
    with locked_connection() as row:
        if not row.has_connected:
            raise VeraTagError(
                "not_connected", "Connect the app before updating language settings.", 409
            )
        key = ConnectionRepository().read_api_key()
        if not key:
            raise VeraTagError("missing_api_key", "An API key is required.", 400)
        confirmed = obj(
            BackendClient()
            .checked(
                HttpMethod.PUT,
                BackendEndpoint.LANGUAGE,
                key,
                {"preferredMode": selected.value, "fallbackLanguageBcp47": fallback.value},
            )
            .json(),
            "$",
        )
        actual_mode, actual_fallback = (
            mode(confirmed.get("preferredMode"), "preferredMode"),
            language(confirmed.get("fallbackLanguageBcp47"), "fallbackLanguageBcp47"),
        )
        if actual_mode is None or actual_fallback is None:
            raise DecodeError("$", "backend did not confirm language settings")
        row.visitor_mode, row.fallback = actual_mode.value, actual_fallback.value
        row.revision += 1
        row.save()
    return response(language_state(row))


def host_setup(request: HttpRequest) -> JsonResponse:
    return response(inspect_host(request))


def verification_file(request: HttpRequest) -> JsonResponse:
    if request.method == "POST":
        state = verification.configure(text(body(request), "verificationFileToken", "$", True))
    elif request.method == "DELETE":
        state = verification.remove()
    else:
        state = verification.state()
    return response({"verificationFile": state})


def pull_run(request: HttpRequest) -> JsonResponse:
    result = PullService().run()
    return response(result, 200 if result["ok"] is True else 500)


def pull_status(request: HttpRequest) -> JsonResponse:
    PullService().run(force=False)
    return response(PullService().status())


def raw_disclosures(request: HttpRequest) -> JsonResponse:
    raw = SnapshotRepository().raw_snapshot(admin=True).raw
    channel = obj(raw["channelDetails"], "channelDetails")
    return response(
        dict(
            raw,
            channelDetails={key: channel[key] for key in ("displayName", "paths", "pushApiStatus")},
        )
    )


def content_overview(request: HttpRequest) -> JsonResponse:
    return response(ContentRepository().query(decode_content_query(request.GET)))


def content_page_urls(request: HttpRequest) -> JsonResponse:
    return response(ContentRepository().page_urls())


def renderer_status(request: HttpRequest) -> JsonResponse:
    return response(RendererService().status())


def renderer_pull(request: HttpRequest) -> JsonResponse:
    return response(RendererService().reconcile_all())


def push_status(request: HttpRequest) -> JsonResponse:
    if request.method == "PUT":
        return push_configure(request)
    if request.method == "DELETE":
        return push_remove(request)
    return response(PushService().status())


def push_configure(request: HttpRequest) -> JsonResponse:
    return response(PushService().configure())


def push_enabled(request: HttpRequest) -> JsonResponse:
    return response(PushService().set_enabled(boolean(body(request).get("enabled"), "enabled")))


def push_remove(request: HttpRequest) -> JsonResponse:
    return response(PushService().remove())


def push_recent(request: HttpRequest) -> JsonResponse:
    number, size = paging(request.GET, 5, 200)
    return response(PushLogRepository().page(number, size))


def unregister(request: HttpRequest) -> JsonResponse:
    return response(unregister_from_channel())


def dispatch(
    methods: tuple[str, ...], view: Callable[[HttpRequest], JsonResponse]
) -> Callable[[HttpRequest], JsonResponse]:
    def handle(request: HttpRequest) -> JsonResponse:
        if not request.user.is_authenticated:
            return error_response(VeraTagError("unauthenticated", "Authentication required.", 401))
        if not authorized(request):
            return error_response(VeraTagError("forbidden", "Permission denied.", 403))
        if request.method not in methods:
            result = error_response(VeraTagError("method_not_allowed", "Method not allowed.", 405))
            result["Allow"] = ", ".join(methods)
            return result
        try:
            if (
                view not in (get_settings, host_setup)
                and not (
                    request.method == "GET"
                    and request.resolver_match is not None
                    and request.resolver_match.url_name == "settings"
                )
                and not database_ready()
            ):
                raise VeraTagError(
                    "setup_required", "Apply database migrations before using this action.", 503
                )
            return view(request)
        except VeraTagError as error:
            return error_response(error)

    return handle
