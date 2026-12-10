import asyncio
import time
import uuid
from datetime import datetime, timezone

from pydantic import BaseModel, Field

from app.core.errors import AppError, model_error
from app.core.secrets import cipher, decrypt, encrypt
from app.db.models import ModelConfig
from app.db.session import Session
from app.llm.model import open_gateway
from app.repositories.model_config_repository import ModelConfigRepository
from app.schemas.model_config import ConfigCreate, ConfigPublic, ConfigUpdate


def public(config: ModelConfig) -> ConfigPublic:
    return ConfigPublic(
        **{
            field: getattr(config, field)
            for field in (
                "name",
                "protocol",
                "base_url",
                "model_name",
                "output_method",
                "timeout_seconds",
                "revision",
                "tested_revision",
                "test_status",
                "is_active",
            )
        },
        id=str(config.id),
        has_api_key=bool(config.key_ciphertext),
        tested_at=config.tested_at.isoformat() if config.tested_at else None,
    )


def snapshot(config: ModelConfig) -> dict:
    return {
        "id": str(config.id),
        "revision": config.revision,
        "name": config.name,
        "base_url": config.base_url,
        "model_name": config.model_name,
        "output_method": config.output_method,
        "timeout_seconds": config.timeout_seconds,
    }


async def get_config(repository: ModelConfigRepository, config_id: uuid.UUID) -> ModelConfig:
    config = await repository.get(config_id)
    if not config:
        raise AppError("CONFIG_NOT_FOUND", "Connection not found.", 404)
    return config


def check_revision(config: ModelConfig, revision: int):
    if config.revision != revision:
        raise AppError(
            "CONFIG_CONFLICT", "The connection has changed. Refresh before trying again.", 409
        )


async def list_configs():
    async with Session() as session:
        rows = await ModelConfigRepository(session).list_all()
        return [public(config) for config in rows]


async def save_config(data: ConfigCreate | ConfigUpdate, config_id: uuid.UUID | None = None):
    cipher()  # Reject updates too when encryption isn't configured.
    async with Session.begin() as session:
        repository = ModelConfigRepository(session)
        await repository.lock()
        values = data.model_dump(exclude={"api_key", "revision"})
        key = data.api_key.get_secret_value().strip() if data.api_key else ""
        if len(key) > 4096:
            raise AppError("KEY_INVALID", "The API key must not exceed 4096 characters.", 422)
        if config_id:
            config = await get_config(repository, config_id)
            check_revision(config, data.revision)
            if key:
                values["key_ciphertext"] = encrypt(key)
            values.update(
                revision=config.revision + 1,
                test_status="untested",
                tested_revision=None,
                tested_at=None,
                is_active=False,
            )
            config = await repository.update(config, **values)
        else:
            config = await repository.create(**values, key_ciphertext=encrypt(key))
        return public(config)


class ProbeResult(BaseModel):
    ok: bool = Field(description="Must be true")


async def test_config(config_id: uuid.UUID, revision: int):
    async with Session() as session:
        repository = ModelConfigRepository(session)
        config = await get_config(repository, config_id)
        check_revision(config, revision)
        settings, key = snapshot(config), decrypt(config.key_ciphertext)
    started = time.monotonic()
    error = None
    try:
        async with asyncio.timeout(settings["timeout_seconds"] + 2):
            async with open_gateway(settings, key) as gateway:
                result = await gateway.structured(
                    ProbeResult, "Return the requested schema with ok=true.", "Test connection."
                )
                if not result.ok:
                    raise ValueError("Invalid probe response")
    except Exception as exc:
        error = model_error(exc)
    async with Session.begin() as session:
        repository = ModelConfigRepository(session)
        await repository.lock()
        config = await get_config(repository, config_id)
        check_revision(config, revision)
        values = {
            "test_status": "failed" if error else "passed",
            "tested_revision": revision,
            "tested_at": datetime.now(timezone.utc),
        }
        if error:
            values["is_active"] = False
        await repository.update(config, **values)
    return {
        "config_id": str(config_id),
        "revision": revision,
        "status": "failed" if error else "passed",
        "latency_ms": round((time.monotonic() - started) * 1000),
        "error_code": error.code if error else None,
        "message": error.message if error else "Connection and structured output tests passed.",
    }


async def activate_config(config_id: uuid.UUID, revision: int):
    async with Session.begin() as session:
        repository = ModelConfigRepository(session)
        await repository.lock()
        config = await get_config(repository, config_id)
        check_revision(config, revision)
        if config.test_status != "passed" or config.tested_revision != revision:
            raise AppError(
                "CONFIG_NOT_TESTED",
                "Test the current connection successfully before activating it.",
                409,
            )
        await repository.deactivate_all()
        await repository.update(config, is_active=True)
        return public(config)
