from app.db.session import Session
from app.repositories.model_config_repository import ModelConfigRepository


async def check_readiness() -> None:
    async with Session() as session:
        # Query a business table so an unmigrated database is not reported ready.
        await ModelConfigRepository(session).check_readiness()
