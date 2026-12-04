from django.conf import settings
from django.core.checks import CheckMessage, Error, Tags, register
from django.urls import NoReverseMatch, Resolver404, resolve, reverse


@register(Tags.compatibility)
def configuration_check(app_configs: object, **kwargs: object) -> list[CheckMessage]:
    """Report integration configuration without accessing the database or network."""
    errors: list[CheckMessage] = []
    middleware = settings.MIDDLEWARE
    name = "veratag.middleware.DisclosureMiddleware"
    if name not in middleware:
        errors.append(Error("Install the vera[tag] disclosure middleware.", id="veratag.E001"))
    else:
        for predecessor in (
            "django.middleware.locale.LocaleMiddleware",
            "django.middleware.gzip.GZipMiddleware",
        ):
            if predecessor in middleware and middleware.index(predecessor) > middleware.index(name):
                errors.append(
                    Error(
                        "Place disclosure middleware after locale and compression middleware.",
                        id="veratag.E002",
                    )
                )
                break
    for route in ("veratag_public:push", "veratag_api:settings", "veratag:settings"):
        try:
            if resolve(reverse(route)).view_name != route:
                errors.append(Error(f"Shadowed vera[tag] URL route: {route}.", id="veratag.E003"))
        except (NoReverseMatch, Resolver404):
            errors.append(Error(f"Missing vera[tag] URL route: {route}.", id="veratag.E003"))
    return errors
