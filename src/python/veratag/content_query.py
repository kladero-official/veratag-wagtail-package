import re
from dataclasses import dataclass

from django.db.models import Count, Exists, F, OuterRef, Prefetch, Q
from django.db.models.fields.json import KeyTextTransform
from django.http import QueryDict

from . import models
from .decoders import freeze
from .dto import JsonObject, JsonValue
from .errors import DecodeError
from .repositories import issue_wire, locked_connection


@dataclass(frozen=True, slots=True)
class ContentQuery:
    search: str
    types: tuple[str, ...]
    disclosure_types: tuple[str, ...]
    urls: tuple[str, ...]
    disclosed: bool | None
    impacts: tuple[str, ...]
    sort: str
    descending: bool
    page: int
    size: int


def paging(query: QueryDict, default: int, maximum: int = 100) -> tuple[int, int]:
    values = []
    for key, fallback in [("pageNumber", 1), ("pageSize", default)]:
        raw = query.get(key, str(fallback))
        if not re.fullmatch(r"-?[0-9]+", raw) or len(raw) > 9:
            raise DecodeError(key, "expected integer")
        values.append(int(raw))
    return max(1, values[0]), min(maximum, values[1] if values[1] > 0 else default)


def decode_content_query(query: QueryDict) -> ContentQuery:
    number, size = paging(query, 15)

    def values(key: str) -> tuple[str, ...]:
        return tuple(
            value for value in query.getlist(key + "[]") + query.getlist(key) if value.strip()
        )

    sort = {
        "ADDED_ORDER": "pk",
        "CONTENT_TYPE": "content_type",
        "DISCLOSURE_TYPE": "disclosure_type",
        "PAGE_URL": "page__page_url",
    }.get(query.get("sortBy", ""), "pk")
    disclosed = {"true": True, "1": True, "false": False, "0": False}.get(
        query.get("isDisclosed", "").lower()
    )
    return ContentQuery(
        query.get("searchText", "").strip(),
        values("contentType"),
        values("disclosureType"),
        values("pageUrl"),
        disclosed,
        values("issueImpact"),
        sort,
        query.get("sortDir", "desc").lower() != "asc",
        number,
        size,
    )


def page_result(rows: tuple[JsonValue, ...], number: int, size: int, total: int) -> JsonObject:
    total_pages = (total + size - 1) // size
    return {
        "content": rows,
        "totalPages": total_pages,
        "totalElements": total,
        "pageNumber": number - 1,
        "pageSize": size,
        "first": number == 1,
        "last": number >= total_pages,
        "numberOfElements": len(rows),
        "empty": not rows,
    }


class ContentRepository:
    def query(self, query: ContentQuery) -> JsonObject:
        with locked_connection():
            return self._query(query)

    def _query(self, query: ContentQuery) -> JsonObject:
        rows = models.Content.objects.select_related("page").prefetch_related(
            Prefetch("issues", queryset=models.ContentIssue.objects.order_by("pk"))
        )
        if query.search:
            rows = rows.alias(
                display_text=KeyTextTransform("text", "display"),
                display_caption=KeyTextTransform("caption", "display"),
            ).filter(
                Q(content_id__icontains=query.search)
                | Q(display_text__icontains=query.search)
                | Q(display_caption__icontains=query.search)
            )
        for key, values in [
            ("content_type__in", query.types),
            ("disclosure_type__in", query.disclosure_types),
            ("page__page_url__in", query.urls),
        ]:
            if values:
                rows = rows.filter(**{key: values})
        if query.disclosed is not None:
            rows = rows.filter(is_disclosed=query.disclosed)
        if query.impacts:
            matching = models.ContentIssue.objects.filter(
                content_id=OuterRef("pk"), impact__in=query.impacts
            )
            predicate = Q(Exists(matching))
            if "none" in query.impacts:
                predicate |= Q(
                    ~Exists(models.ContentIssue.objects.filter(content_id=OuterRef("pk")))
                )
            rows = rows.filter(predicate)
        order = (
            F(query.sort).desc(nulls_last=True)
            if query.descending
            else F(query.sort).asc(nulls_first=True)
        )
        rows = rows.order_by(order, "pk")
        total = rows.count()
        window = list(rows[(query.page - 1) * query.size : query.page * query.size])
        names = dict(
            models.Configuration.objects.filter(
                ref__in=[row.config_ref for row in window if row.config_ref is not None]
            ).values_list("ref", "name")
        )
        items: list[JsonValue] = []
        for row in window:
            name = names.get(row.config_ref) if row.config_ref is not None else None
            items.append(
                {
                    "id": row.content_id,
                    "pageUrl": row.page.page_url,
                    "contentType": row.content_type,
                    "contentHtmlTag": row.html_tag,
                    "contentDisplay": freeze(row.display),
                    "disclosureType": row.disclosure_type,
                    "configurationRef": row.config_ref,
                    "configurationName": name,
                    "isDisclosed": row.is_disclosed if row.config_ref is not None else None,
                    "issues": tuple(issue_wire(issue) for issue in row.issues.all()),
                }
            )
        return page_result(tuple(items), query.page, query.size, total)

    def page_urls(self) -> JsonObject:
        return {
            "pageUrls": tuple(
                {"pageUrl": row["page__page_url"], "contentCount": row["content_count"]}
                for row in models.Content.objects.values("page__page_url")
                .annotate(content_count=Count("pk"))
                .order_by("page__page_url")
            )
        }


class PushLogRepository:
    def page(self, number: int, size: int) -> JsonObject:
        with locked_connection():
            return self._page(number, size)

    def _page(self, number: int, size: int) -> JsonObject:
        rows = models.PushLog.objects.order_by("-received_at", "-pk")
        items = tuple(
            {
                "id": row.pk,
                "receivedAt": row.received_at.isoformat(),
                "instruction": row.instruction,
                "ref": row.ref,
                "appliedSuccessfully": row.applied_successfully,
                "errorMessage": row.error_message,
            }
            for row in rows[(number - 1) * size : number * size]
        )
        return page_result(items, number, size, rows.count())
