import pytest

from app.core.config import get_settings
from app.core.endpoint_policy import GuardedBackend, validate_endpoint
from app.core.errors import AppError
from app.core.secrets import decrypt, encrypt
from app.llm.model import open_gateway
from app.services.model_config_service import ProbeResult


def test_key_encrypted_and_missing_master_fails(monkeypatch):
    secret = "test-secret-never-return"
    encoded = encrypt(secret)
    assert secret not in encoded
    assert decrypt(encoded) == secret
    from pydantic import SecretStr

    monkeypatch.setattr(get_settings(), "api_config_encryption_key", SecretStr(""))
    with pytest.raises(AppError, match="ENCRYPTION_NOT_CONFIGURED"):
        encrypt(secret)


@pytest.mark.parametrize(
    "url",
    [
        "http://example.com/v1",
        "https://127.0.0.1/v1",
        "https://169.254.169.254/v1",
        "https://localhost/v1",
        "https://user:secret@example.com/v1",
        "https://example.com/v1?key=secret",
        "https://example.com/v1/chat/completions",
    ],
)
def test_endpoint_restrictions(url):
    with pytest.raises(AppError):
        validate_endpoint(url)


async def test_dns_rebinding_private_address_rejected(monkeypatch):
    import socket

    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443))],
    )
    with pytest.raises(AppError, match="ENDPOINT_NOT_ALLOWED"):
        await GuardedBackend("public.example", 443, False).connect_tcp("public.example", 443)


@pytest.mark.parametrize("method", ["json_schema", "function_calling"])
async def test_real_http_structured_gateway(provider, method):
    config, state = provider
    config["output_method"] = method
    async with open_gateway(config, "test-secret") as gateway:
        result = await gateway.structured(ProbeResult, "Return ok=true", "Test")
        assert result.ok
        assert gateway.usage == {"calls": 1, "input_tokens": 10, "output_tokens": 20}
    assert state["calls"] == 1
