from fastapi import APIRouter

from app.schemas.character import CharacterProfile
from app.services import character_service

router = APIRouter(prefix="/characters", tags=["Characters"])


@router.get("/demo", response_model=CharacterProfile)
async def demo():
    return character_service.get_demo_profile()
