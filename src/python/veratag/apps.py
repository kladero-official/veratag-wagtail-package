from django.apps import AppConfig


class VeraTagConfig(AppConfig):
    name = "veratag"
    verbose_name = "vera[tag]"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self) -> None:
        from . import checks

        # Import registers the read-only deployment checks.
        if not callable(checks.configuration_check):
            raise RuntimeError("Unable to register vera[tag] configuration checks.")
