import ipaddress
import re
import socket
import ssl
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from html import unescape
from http.client import HTTPException, HTTPSConnection
from urllib.parse import urlencode, urlsplit

from ._build_config import BACKEND_BASE_URL
from ._version import __version__
from .decoders import decode_json, decode_snapshot, encode_json, obj
from .dto import JsonValue, Snapshot
from .errors import BackendError, DecodeError


class HttpMethod(StrEnum):
    GET = "GET"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"


class BackendEndpoint(StrEnum):
    PULL = "/cms-integrations/pull-synchronization"
    PUSH = "/cms-integrations/push-api"
    PUSH_ENABLED = "/cms-integrations/push-api/enabled"
    LANGUAGE = "/cms-integrations/visitor-disclosure-language-settings"
    RENDER = "/cms-integrations/render-script"


@dataclass(frozen=True, slots=True)
class HttpResult:
    status: int
    reason: str
    body: bytes

    def json(self) -> JsonValue:
        return decode_json(self.body)


def describe_backend_error(
    result: HttpResult, credential: str, extra_secret: str | None = None
) -> BackendError:
    detail = ""
    try:
        parsed = obj(result.json(), "$")
        message = parsed.get("message")
        if isinstance(message, str):
            detail = message.strip()
    except DecodeError:
        detail = ""
    if not detail:
        detail = unescape(
            re.sub(r"<[^>]*>", "", result.body.decode("utf-8", errors="replace"))
        ).strip()
    for secret in (credential, extra_secret):
        if secret:
            detail = detail.replace(secret, "[redacted]")
    detail = detail[:200] or "Request failed with no further details."
    status = f"{result.status} {result.reason}" if result.status else "Unknown status"
    return BackendError(
        f"({status}) - {detail}", result.status, result.reason, "remote-http-protocol"
    )


class BackendClient:
    def request(
        self,
        method: HttpMethod,
        endpoint: BackendEndpoint,
        api_key: str,
        body: JsonValue | None = None,
        version: str | None = None,
    ) -> HttpResult:
        if not api_key:
            raise BackendError("Missing Pull Synchronization API Key.")
        parsed = urlsplit(BACKEND_BASE_URL)
        if (
            parsed.scheme != "https"
            or parsed.username
            or parsed.password
            or parsed.port not in (None, 443)
            or not parsed.hostname
            or parsed.query
            or parsed.fragment
        ):
            raise BackendError("Invalid backend configuration.")
        url = BACKEND_BASE_URL.rstrip("/") + endpoint.value
        if endpoint == BackendEndpoint.RENDER:
            if not version:
                raise BackendError("Missing renderer version.")
            url += "?" + urlencode({"version": version})
        headers = {
            "Authorization": f"Bearer {api_key}",
            "X-Cms-Plugin-Channel-Type": "channel:type:cms:wagtail",
            "X-Cms-Plugin-Version": __version__,
            "Accept": "application/javascript"
            if endpoint == BackendEndpoint.RENDER
            else "application/json",
        }
        payload = None
        if body is not None:
            payload = encode_json(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        limit = 1048576 if endpoint == BackendEndpoint.RENDER else 16777216
        target = urlsplit(url)
        # HTTPSConnection speaks only HTTPS and neither follows redirects nor uses proxies.
        connection = HTTPSConnection(
            parsed.hostname, 443, timeout=20, context=ssl.create_default_context()
        )
        try:
            addresses = socket.getaddrinfo(parsed.hostname, 443, type=socket.SOCK_STREAM)
            public_only = True
            if not addresses or (
                public_only
                and any(not ipaddress.ip_address(entry[4][0]).is_global for entry in addresses)
            ):
                raise BackendError("Backend resolved to a non-public address.")
            connection.request(
                method.value,
                target.path + ("?" + target.query if target.query else ""),
                body=payload,
                headers=headers,
            )
            response = connection.getresponse()
            result = HttpResult(response.status, response.reason, response.read(limit + 1))
        except (HTTPException, OSError) as error:
            raise BackendError(
                "Backend connection failed.", source="remote-http-protocol"
            ) from error
        finally:
            connection.close()
        if len(result.body) > limit:
            raise BackendError(
                "Backend response exceeds size limit.",
                result.status,
                result.reason,
                "remote-http-protocol",
            )
        return result

    def checked(
        self,
        method: HttpMethod,
        endpoint: BackendEndpoint,
        key: str,
        body: JsonValue | None = None,
        version: str | None = None,
    ) -> HttpResult:
        result = self.request(method, endpoint, key, body, version)
        if not 200 <= result.status < 300:
            secret = body.get("secret") if isinstance(body, Mapping) else None
            raise describe_backend_error(result, key, secret if isinstance(secret, str) else None)
        return result

    def fetch_snapshot(self, key: str) -> Snapshot:
        return decode_snapshot(self.checked(HttpMethod.GET, BackendEndpoint.PULL, key).json())

    def check_compatibility(self, key: str) -> dict[str, str | None]:
        if not key:
            return {"status": "ok", "message": None}
        try:
            response = self.request(HttpMethod.GET, BackendEndpoint.PUSH, key)
            data = obj(response.json(), "$")
        except (BackendError, DecodeError):
            return {"status": "ok", "message": None}
        status = data.get("status")
        if status == "CMS_PLUGIN_UPDATE_REQUIRED":
            message = data.get("message")
            return {
                "status": "update_required",
                "message": message.strip().replace(key, "[redacted]")
                if isinstance(message, str) and message.strip()
                else "This app version is no longer supported. Please update.",
            }
        if status == "CMS_PLUGIN_DISABLED":
            message = data.get("message")
            return {
                "status": "disabled",
                "message": message.strip().replace(key, "[redacted]")
                if isinstance(message, str) and message.strip()
                else "This integration is currently disabled on the vera[tag] platform.",
            }
        return {"status": "ok", "message": None}
