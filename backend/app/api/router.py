from fastapi import APIRouter

from app.api.routes import caption_runs, characters, health, model_configs

router = APIRouter(prefix="/api/v1")
router.include_router(health.router)
router.include_router(characters.router)
router.include_router(model_configs.router)
router.include_router(caption_runs.router)
