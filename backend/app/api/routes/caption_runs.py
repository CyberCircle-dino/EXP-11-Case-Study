import uuid

from fastapi import APIRouter

from app.schemas.run import GenerateRequest, RunResponse
from app.services import run_service

router = APIRouter(prefix="/caption-runs", tags=["Caption runs"])


@router.post("", response_model=RunResponse)
async def create_run(data: GenerateRequest):
    return await run_service.create_run(data)


@router.get("/{run_id}", response_model=RunResponse)
async def get_run(run_id: uuid.UUID):
    return await run_service.get_run(run_id)
