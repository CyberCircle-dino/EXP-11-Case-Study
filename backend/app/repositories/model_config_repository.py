import uuid
from typing import Any

from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ModelConfig


class ModelConfigRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def lock(self) -> None:
        await self.session.execute(text("SELECT pg_advisory_xact_lock(81101)"))

    async def check_readiness(self) -> None:
        await self.session.execute(select(ModelConfig.id).limit(1))

    async def list_all(self) -> list[ModelConfig]:
        return list(
            (await self.session.scalars(select(ModelConfig).order_by(ModelConfig.created_at))).all()
        )

    async def get(self, config_id: uuid.UUID) -> ModelConfig | None:
        return await self.session.get(ModelConfig, config_id)

    async def get_active(self) -> ModelConfig | None:
        return await self.session.scalar(select(ModelConfig).where(ModelConfig.is_active))

    async def create(self, **values: Any) -> ModelConfig:
        config = ModelConfig(**values)
        self.session.add(config)
        await self.session.flush()
        return config

    async def update(self, config: ModelConfig, **values: Any) -> ModelConfig:
        for name, value in values.items():
            setattr(config, name, value)
        await self.session.flush()
        return config

    async def deactivate_all(self) -> None:
        await self.session.execute(update(ModelConfig).values(is_active=False))
