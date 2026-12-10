from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.caption import Caption, CaptionReview
from app.schemas.character import CharacterProfile


class GenerateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    character: CharacterProfile
    topic: str = Field(min_length=1, max_length=500)
    platform: Literal["xiaohongshu", "instagram"] = "xiaohongshu"
    language: Literal["zh-CN", "en"] = "en"


class CaptionResult(BaseModel):
    caption: Caption
    review: CaptionReview


class RunResponse(BaseModel):
    run_id: str
    status: str
    request_snapshot: GenerateRequest
    model_config_snapshot: dict
    results: list[CaptionResult]
    errors: list[dict]
    usage: dict
    created_at: str
    finished_at: str | None
