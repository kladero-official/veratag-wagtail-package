from urllib.parse import urlsplit

from django.conf import settings
from django.http.request import split_domain_port, validate_host

from .errors import ConfigurationError


def public_origin() -> str:
    value: object = getattr(settings, "VERATAG_PUBLIC_ORIGIN", None)
    if not isinstance(value, str):
        raise ConfigurationError(
            "Set VERATAG_PUBLIC_ORIGIN to the HTTPS origin of this Wagtail site."
        )
    message = "The public origin must be an HTTPS origin without a path, query or fragment."
    if (
        any(character.isspace() or ord(character) < 32 for character in value)
        or "\\" in value
        or "?" in value
        or "#" in value
    ):
        raise ConfigurationError(message)
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError as error:
        raise ConfigurationError(message) from error
    secure = parsed.scheme == "https"
    if (
        not secure
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path
        or parsed.query
        or parsed.fragment
        or (port is not None and port < 1)
    ):
        raise ConfigurationError(message)
    domain, _ = split_domain_port(parsed.netloc.lower())
    if (
        not domain
        or parsed.netloc.endswith(":")
        or not validate_host(domain, settings.ALLOWED_HOSTS)
    ):
        raise ConfigurationError("The public origin host must be included in ALLOWED_HOSTS.")
    return f"{parsed.scheme}://{parsed.netloc.lower()}"
