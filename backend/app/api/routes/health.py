from fastapi import APIRouter

from app.services import health_service

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.get("/ready")
async def ready():
    await health_service.check_readiness()
    return {"status": "ready"}
