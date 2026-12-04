from enum import StrEnum

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured, PermissionDenied
from django.http import Http404, HttpRequest, HttpResponse, JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import render
from django.urls import reverse
from django.utils.translation import get_language
from django.views.csrf import csrf_failure as default_csrf_failure
from django.views.decorators.csrf import csrf_exempt

from .admin_api import authorized, dashboard_url, error_response, response
from .errors import VeraTagError
from .host_setup import database_ready
from .push import PushService
from .renderers import RendererService
from .repositories import ConnectionRepository


class AdminPage(StrEnum):
    GENERAL = "general"
    CONTENT = "disclosures"
    SYNCHRONIZATION = "synchronization"
    SETTINGS = "settings"


def admin_page(request: HttpRequest, page: AdminPage) -> HttpResponse:
    user = request.user
    if user.is_anonymous or not authorized(request):
        raise PermissionDenied
    if settings.STATIC_URL is None:
        raise ImproperlyConfigured("STATIC_URL is required by vera[tag].")
    base = settings.STATIC_URL.rstrip("/") + "/veratag/"
    config = {
        "channelDashboardUrl": dashboard_url(ConnectionRepository().row())
        if database_ready()
        else "",
        "currentUserDisplayName": user.get_full_name() or user.get_username(),
        "currentPage": page.value,
        "formIcons": {
            "selectChevron": base + "icons/l/chevron-down.svg",
            "server": base + "icons/l/server.svg",
            "userRound": base + "icons/l/user-round.svg",
        },
        "iconsBaseUrl": base + "icons/",
        "restApiBaseUrl": reverse("veratag_api:settings").removesuffix("settings"),
        "authHeaders": {"X-CSRFToken": get_token(request)},
        "settingsPageUrl": reverse("veratag:settings"),
        "statusIcons": {
            "failure": base + "icons/l/circle-x.svg",
            "success": base + "icons/l/circle-check-big.svg",
        },
        "wordmarkUrl": base + "logos/veratag/vera-tag-wordmark.svg",
        "cmsDisplayName": "Wagtail",
        "cmsKind": "app",
        "assetsBaseUrl": base,
        "userLanguage": get_language() or settings.LANGUAGE_CODE,
    }
    result = render(
        request, "veratag/admin.html", {"veratag_config": config, "page_title": page.value}
    )
    result["Cache-Control"] = "no-store, private"
    return result


@csrf_exempt
def receive_push(request: HttpRequest) -> JsonResponse:
    if request.method != "POST":
        return error_response(VeraTagError("method_not_allowed", "Method not allowed.", 405))
    try:
        result = PushService().receive(request.headers.get("Authorization", ""), request.body)
        return response(result.body, result.status)
    except VeraTagError as error:
        return error_response(error)


def verification_file(request: HttpRequest, token: str) -> HttpResponse:
    if (
        request.method not in ("GET", "HEAD")
        or token != ConnectionRepository().read().verification_token
    ):
        raise Http404
    result = HttpResponse(token, content_type="text/plain; charset=utf-8")
    result["Cache-Control"] = "no-store"
    return result


def renderer_asset(request: HttpRequest, filename: str) -> HttpResponse:
    if request.method not in ("GET", "HEAD"):
        raise Http404
    asset = RendererService().public_asset(
        filename, request.GET.get("v", ""), request.GET.get("sha256", "")
    )
    if asset is None:
        raise Http404
    result = HttpResponse(asset.body, content_type="application/javascript")
    result["X-Content-Type-Options"] = "nosniff"
    result["Cache-Control"] = "no-cache"
    result["ETag"] = '"' + asset.digest + '"'
    return result


def csrf_failure(request: HttpRequest, reason: str = "") -> HttpResponse:
    match = request.resolver_match
    if match is not None and match.namespace == "veratag_api":
        return error_response(VeraTagError("csrf_failure", "CSRF verification failed.", 403))
    return default_csrf_failure(request, reason=reason)
