from dataclasses import dataclass


class VeraTagError(Exception):
    def __init__(self, code: str, message: str, status: int) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


class DecodeError(VeraTagError):
    def __init__(self, path: str, detail: str) -> None:
        super().__init__("invalid_data", f"{path}: {detail}", 400)


class CredentialError(VeraTagError):
    def __init__(self, message: str) -> None:
        super().__init__("credential_error", message, 503)


class ConfigurationError(VeraTagError):
    def __init__(self, message: str) -> None:
        super().__init__("configuration_error", message, 503)


class BackendError(VeraTagError):
    def __init__(
        self, message: str, http_code: int = 0, http_text: str = "", source: str = "local-plugin"
    ) -> None:
        super().__init__("backend_error", message, http_code if 400 <= http_code < 600 else 502)
        self.http_code = http_code
        self.http_text = http_text
        self.source = source


class PersistenceError(VeraTagError):
    def __init__(self) -> None:
        super().__init__("persistence_error", "The local database operation failed.", 500)


class IntegrityError(VeraTagError):
    def __init__(self, message: str) -> None:
        super().__init__("integrity_error", message, 409)


@dataclass(frozen=True, slots=True)
class NotRenderable:
    reason: str
