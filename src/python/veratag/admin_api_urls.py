from django.http import HttpRequest, JsonResponse
from django.urls import path

from . import admin_api as api

app_name = "veratag_api"


def settings_view(request: HttpRequest) -> JsonResponse:
    return api.update_settings(request) if request.method == "POST" else api.get_settings(request)


urlpatterns = [
    path("settings", api.dispatch(("GET", "POST"), settings_view), name="settings"),
    path("visitor-disclosure-language-settings", api.dispatch(("GET", "PUT"), api.update_language)),
    path("host-setup", api.dispatch(("POST",), api.host_setup)),
    path("verification-file", api.dispatch(("GET", "POST", "DELETE"), api.verification_file)),
    path("pull-synchronization/run", api.dispatch(("POST",), api.pull_run)),
    path("pull-synchronization/status", api.dispatch(("GET",), api.pull_status)),
    path("raw-disclosures", api.dispatch(("GET",), api.raw_disclosures)),
    path("content-overview", api.dispatch(("GET",), api.content_overview)),
    path("content-overview/page-urls", api.dispatch(("GET",), api.content_page_urls)),
    path("render-script-sync/status", api.dispatch(("GET",), api.renderer_status)),
    path("render-script-sync/pull", api.dispatch(("POST",), api.renderer_pull)),
    path("push-api", api.dispatch(("GET", "PUT", "DELETE"), api.push_status)),
    path("push-api/enabled", api.dispatch(("PATCH",), api.push_enabled)),
    path("push-api/recent", api.dispatch(("GET",), api.push_recent)),
    path("unregister-from-channel", api.dispatch(("POST",), api.unregister)),
]
