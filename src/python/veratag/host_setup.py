from datetime import timedelta

from django.apps import apps
from django.conf import settings
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.http import HttpRequest
from django.urls import NoReverseMatch, Resolver404, resolve, reverse
from django.utils import timezone

from .crypto import decrypt_secret, encrypt_secret
from .dto import JsonObject, JsonValue
from .errors import VeraTagError
from .models import Connection
from .origin import public_origin


def database_ready() -> bool:
    executor = MigrationExecutor(connection)
    targets = executor.loader.graph.leaf_nodes("veratag")
    return not executor.migration_plan(targets)


def inspect_host(request: HttpRequest) -> JsonObject:
    result: list[JsonValue] = []

    def add(
        identifier: str, label: str, good: bool, success: str, failure: str, warning: bool = False
    ) -> None:
        result.append(
            {
                "id": identifier,
                "label": label,
                "state": "ok" if good else "warning" if warning else "action_required",
                "detail": success if good else failure,
            }
        )

    middleware = settings.MIDDLEWARE
    configured = (
        apps.is_installed("veratag") and "veratag.middleware.DisclosureMiddleware" in middleware
    )
    if configured:
        order = middleware.index("veratag.middleware.DisclosureMiddleware")
        configured = all(
            name not in middleware or middleware.index(name) < order
            for name in (
                "django.middleware.gzip.GZipMiddleware",
                "django.middleware.locale.LocaleMiddleware",
            )
        )
    try:
        # Any well-formed value: only the route pattern is being resolved.
        probe = "setup-probe"
        routes: tuple[tuple[str, dict[str, str]], ...] = (
            ("veratag_public:push", {}),
            ("veratag_public:verification", {"token": probe}),
            ("veratag_public:renderer", {"filename": "renderer.js"}),
            ("veratag_api:settings", {}),
            ("veratag:settings", {}),
        )
        routes_ready = all(
            resolve(reverse(name, kwargs=kwargs)).view_name == name for name, kwargs in routes
        )
    except (NoReverseMatch, Resolver404):
        routes_ready = False
    add(
        "app-config",
        "Django application and routes",
        configured and routes_ready,
        "The vera[tag] app, middleware and public routes are configured.",
        "Add veratag to INSTALLED_APPS, install the middleware and include the public "
        "routes before the Wagtail catch-all.",
    )
    ready = database_ready()
    add(
        "database",
        "Database setup",
        ready,
        "Database migrations are applied.",
        "Run python manage.py migrate as the deployment user.",
    )
    origin_ok = False
    try:
        public_origin()
        origin_ok = True
    except VeraTagError:
        origin_ok = False
    add(
        "origin",
        "Public site URL",
        origin_ok,
        "The configured public origin is valid.",
        "Set VERATAG_PUBLIC_ORIGIN to the HTTPS origin of this Wagtail site.",
    )
    state = Connection.objects.filter(pk=1).first() if ready else None
    key_ok = False
    try:
        sentinel = "credential-key-validation"
        key_ok = decrypt_secret(encrypt_secret(sentinel)) == sentinel
        if state is not None:
            for encrypted in (state.api_key, state.push_secret):
                if encrypted is not None:
                    decrypt_secret(bytes(encrypted))
    except VeraTagError:
        key_ok = False
    add(
        "secret",
        "Credential encryption key",
        key_ok,
        "The credential encryption key is available.",
        "Supply VERATAG_CREDENTIAL_KEY to the web and scheduled job processes; keep it private.",
    )
    recent = (
        state is not None
        and state.heartbeat_at is not None
        and state.heartbeat_at >= timezone.now() - timedelta(minutes=3)
    )
    add(
        "recurring-job",
        "Recurring synchronization",
        recent,
        "The scheduled command has checked in within the last three minutes.",
        "Register python manage.py veratag_sync every minute under the application account.",
        state is not None and state.heartbeat_at is not None,
    )
    # The receiver rejects every request while push is disabled, so the row could never change then.
    if state is not None and state.push_enabled:
        add(
            "push-header",
            "Push endpoint authorization",
            state.last_received_at is not None,
            "The push endpoint has received an authenticated request.",
            "Confirm that your proxy forwards the Authorization header to the push endpoint.",
            True,
        )
    return {
        "title": "Extension setup",
        "checks": tuple(result),
        "actionLabel": "Recheck server setup",
        "actionRequired": any(
            isinstance(item, dict) and item["state"] == "action_required" for item in result
        ),
    }
