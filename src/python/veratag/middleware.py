from collections.abc import Callable
from html import escape
from html.parser import HTMLParser
from urllib.parse import urlencode, urlsplit

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.urls import reverse
from django.utils.cache import patch_cache_control, patch_vary_headers

from .dto import PageContext
from .frontend import accept_languages, resolve_page, safe_script_json
from .origin import public_origin
from .renderers import cached, required_versions
from .repositories import ConnectionRepository, locked_connection


class ClosingTags(HTMLParser):
    def __init__(self, source: str) -> None:
        super().__init__(convert_charrefs=False)
        self.lines = [0]
        self.lines.extend(index + 1 for index, char in enumerate(source) if char == "\n")
        self.head: int | None = None
        self.body: int | None = None
        self.existing = False
        self.feed(source)
        self.close()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if ("id", "disclosure-data") in attrs:
            self.existing = True

    def handle_endtag(self, tag: str) -> None:
        row, column = self.getpos()
        position = self.lines[row - 1] + column
        if tag == "head" and self.head is None:
            self.head = position
        if tag == "body" and self.body is None:
            self.body = position


class DisclosureMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)
        if (
            request.method != "GET"
            or response.status_code != 200
            or response.streaming
            or response.has_header("Content-Encoding")
            or response.get("Content-Type", "").split(";")[0].strip().lower() != "text/html"
        ):
            return response
        match = request.resolver_match
        if match is None or "wagtail_serve" not in (match.url_name, match.view_name):
            return response
        origin = public_origin()
        if f"{request.scheme}://{request.get_host().lower()}" != origin:
            return response
        with locked_connection():
            state = ConnectionRepository().read()
            if not state.has_connected:
                return response
            candidates = (
                accept_languages(request.headers.get("Accept-Language", ""))
                if state.visitor_mode == "visitor_preferred"
                else (settings.LANGUAGE_CODE,)
            )
            full_path = request.get_full_path()
            result = resolve_page(
                PageContext(origin, origin + full_path, urlsplit(full_path).path, candidates)
            )
            if not result.payload["contentRecords"]:
                return response
            source = response.content.decode(response.charset)
            tags = ClosingTags(source)
            if tags.existing or tags.head is None or tags.body is None or tags.head >= tags.body:
                return response
            script = (
                '<script type="application/json" id="disclosure-data">'
                + safe_script_json(result.payload)
                + "</script>"
            )
            assets: list[str] = []
            versions = required_versions()
            for requirement in result.renderers:
                if versions.get(requirement.filename) != {requirement.version}:
                    continue
                asset = cached(requirement.filename, requirement.version)
                if asset is not None:
                    url = (
                        reverse("veratag_public:renderer", kwargs={"filename": asset.filename})
                        + "?"
                        + urlencode({"v": asset.version, "sha256": asset.digest})
                    )
                    assets.append(f'<script src="{escape(url, quote=True)}"></script>')
        response.content = (
            source[: tags.head]
            + script
            + source[tags.head : tags.body]
            + "".join(assets)
            + source[tags.body :]
        ).encode(response.charset)
        response["Content-Length"] = str(len(response.content))
        for header in ("ETag", "Last-Modified"):
            if response.has_header(header):
                del response[header]
        patch_cache_control(response, no_store=True, private=True)
        patch_vary_headers(response, ("Accept-Language", "Cookie"))
        return response
