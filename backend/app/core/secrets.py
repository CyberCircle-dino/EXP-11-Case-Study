from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings
from app.core.errors import AppError


def cipher() -> Fernet:
    try:
        return Fernet(get_settings().api_config_encryption_key.get_secret_value().encode())
    except (ValueError, TypeError):
        raise AppError(
            "ENCRYPTION_NOT_CONFIGURED",
            "A valid encryption master key is not configured on the server.",
            503,
        ) from None


def encrypt(value: str) -> str:
    return cipher().encrypt(value.encode()).decode()


def decrypt(value: str) -> str:
    try:
        return cipher().decrypt(value.encode()).decode()
    except InvalidToken:
        raise AppError(
            "KEY_DECRYPTION_FAILED",
            "Unable to decrypt the saved key. Check the encryption master key.",
            503,
        ) from None
