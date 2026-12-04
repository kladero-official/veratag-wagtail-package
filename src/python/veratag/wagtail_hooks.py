from django.http import HttpRequest
from django.urls import URLResolver, include, path, reverse
from wagtail import hooks
from wagtail.admin.menu import Menu, MenuItem, SubmenuMenuItem

from .admin_api import authorized
from .views import AdminPage, admin_page


class AuthorizedMenuItem(MenuItem):
    def is_shown(self, request: HttpRequest) -> bool:
        return authorized(request)


def register_admin_urls() -> list[URLResolver]:
    patterns = [
        path("", admin_page, {"page": AdminPage.GENERAL}, name="general"),
        path("content/", admin_page, {"page": AdminPage.CONTENT}, name="content"),
        path(
            "synchronization/",
            admin_page,
            {"page": AdminPage.SYNCHRONIZATION},
            name="synchronization",
        ),
        path("settings/", admin_page, {"page": AdminPage.SETTINGS}, name="settings"),
    ]
    return [path("veratag/", include((patterns, "veratag"), namespace="veratag"))]


def register_icons(icons: list[str]) -> list[str]:
    return icons + ["veratag/icons/mark.svg"]


def register_menu() -> SubmenuMenuItem:
    items = [
        AuthorizedMenuItem(
            label,
            reverse("veratag:" + name),
            name="veratag-" + name,
            icon_name="veratag",
            order=index * 100,
        )
        for index, (label, name) in enumerate(
            (
                ("General", "general"),
                ("Content", "content"),
                ("Synchronization", "synchronization"),
                ("Settings", "settings"),
            ),
            1,
        )
    ]
    return SubmenuMenuItem(
        "vera[tag]", Menu(items=items), name="veratag", icon_name="veratag", order=8999
    )


hooks.register("register_admin_urls", register_admin_urls)
hooks.register("register_icons", register_icons)
hooks.register("register_admin_menu_item", register_menu)
