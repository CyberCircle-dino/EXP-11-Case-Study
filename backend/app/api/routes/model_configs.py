import uuid

from fastapi import APIRouter

from app.schemas.model_config import ConfigCreate, ConfigPublic, ConfigUpdate, RevisionRequest
from app.services import model_config_service

router = APIRouter(prefix="/model-configs", tags=["Model API configurations"])


@router.get("", response_model=list[ConfigPublic])
async def configs():
    return await model_config_service.list_configs()


@router.post("", response_model=ConfigPublic, status_code=201)
async def create_config(data: ConfigCreate):
    return await model_config_service.save_config(data)


@router.patch("/{config_id}", response_model=ConfigPublic)
async def update_config(config_id: uuid.UUID, data: ConfigUpdate):
    return await model_config_service.save_config(data, config_id)


@router.post("/{config_id}/test")
async def test_config(config_id: uuid.UUID, data: RevisionRequest):
    return await model_config_service.test_config(config_id, data.revision)


@router.post("/{config_id}/activate", response_model=ConfigPublic)
async def activate_config(config_id: uuid.UUID, data: RevisionRequest):
    return await model_config_service.activate_config(config_id, data.revision)
