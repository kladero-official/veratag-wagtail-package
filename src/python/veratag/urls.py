from django.urls import path, re_path

from . import views

app_name = "veratag_public"
urlpatterns = [
    path("veratag/v1/push-api/receive", views.receive_push, name="push"),
    re_path(
        r"^\.well-known/veratag-verify-(?P<token>[A-Za-z0-9_-]+)\.txt$",
        views.verification_file,
        name="verification",
    ),
    path("veratag/v1/render-scripts/<str:filename>", views.renderer_asset, name="renderer"),
]
