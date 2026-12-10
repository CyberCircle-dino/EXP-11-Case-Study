import uuid

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Character, CharacterVersion


class CharacterRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def lock_versions(self) -> None:
        await self.session.execute(text("SELECT pg_advisory_xact_lock(81102)"))

    async def get_by_slug(self, slug: str) -> Character | None:
        return await self.session.scalar(select(Character).where(Character.slug == slug))

    async def create(self, slug: str, name: str) -> Character:
        character = Character(slug=slug, name=name)
        self.session.add(character)
        await self.session.flush()
        return character

    async def latest_version(self, character_id: uuid.UUID) -> CharacterVersion | None:
        return await self.session.scalar(
            select(CharacterVersion)
            .where(CharacterVersion.character_id == character_id)
            .order_by(CharacterVersion.version.desc())
            .limit(1)
        )

    async def add_version(
        self, character: Character, version: int, profile: dict
    ) -> CharacterVersion:
        row = CharacterVersion(character_id=character.id, version=version, profile=profile)
        character.name = profile["name"]
        self.session.add(row)
        await self.session.flush()
        return row
