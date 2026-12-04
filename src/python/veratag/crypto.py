import os
import secrets

from cryptography.fernet import Fernet, InvalidToken

from .errors import CredentialError


def _cipher() -> Fernet:
    value = os.environ.get("VERATAG_CREDENTIAL_KEY")
    if not value:
        raise CredentialError(
            "Supply VERATAG_CREDENTIAL_KEY to the web and scheduled job processes."
        )
    try:
        return Fernet(value.encode("ascii"))
    except (ValueError, UnicodeError) as error:
        raise CredentialError("The credential encryption key is invalid.") from error


def encrypt_secret(value: str) -> bytes:
    return _cipher().encrypt(value.encode("utf-8"))


def decrypt_secret(value: bytes) -> str:
    try:
        return _cipher().decrypt(value).decode("utf-8")
    except (InvalidToken, UnicodeError) as error:
        raise CredentialError("Stored credential cannot be decrypted.") from error


def generate_push_secret() -> str:
    return secrets.token_urlsafe(32)
