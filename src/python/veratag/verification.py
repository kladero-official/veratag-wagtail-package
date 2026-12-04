import re

from .dto import JsonObject
from .errors import VeraTagError
from .origin import public_origin
from .repositories import ConnectionRepository, locked_connection


def _wire(token: str | None) -> JsonObject:
    return {
        "exists": token is not None,
        "token": token or "",
        "url": public_origin() + "/.well-known/veratag-verify-" + token + ".txt"
        if token is not None
        else "",
    }


def state() -> JsonObject:
    return _wire(ConnectionRepository().read().verification_token)


def configure(token: str) -> JsonObject:
    token = token.strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", token):
        raise VeraTagError("invalid_verification_token", "Invalid verification file token.", 400)
    with locked_connection() as row:
        if row.verification_token is not None and row.verification_token != token:
            raise VeraTagError(
                "verification_token_conflict",
                "A different verification file is already configured.",
                409,
            )
        row.verification_token = token
        row.save(update_fields=["verification_token"])
    return _wire(token)


def remove() -> JsonObject:
    with locked_connection() as row:
        row.verification_token = None
        row.save(update_fields=["verification_token"])
    return _wire(None)
