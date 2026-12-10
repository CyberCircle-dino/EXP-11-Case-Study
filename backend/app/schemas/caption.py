from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Caption(BaseModel):
    id: str
    text: str


class CaptionBatch(BaseModel):
    captions: list[str] = Field(min_length=3, max_length=3)

    @model_validator(mode="after")
    def nonempty_unique(self):
        self.captions = [text.strip() for text in self.captions]
        if any(not text for text in self.captions) or len(set(self.captions)) != 3:
            raise ValueError("Exactly three nonempty, distinct captions are required")
        return self


class ReviewIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal[
        "fact_conflict",
        "unsupported_lore",
        "voice_mismatch",
        "boundary_violation",
        "format_violation",
    ]
    excerpt: str = Field(min_length=1)
    rule_id: str = Field(min_length=1)
    reason: str = Field(min_length=1)
    suggestion: str = Field(min_length=1)


class CaptionReview(BaseModel):
    caption_id: str
    status: Literal["pass", "off_character", "unknown"]
    review_complete: bool
    issues: list[ReviewIssue]
    error_code: str | None = None


class CaptionReviewBatch(BaseModel):
    reviews: list[CaptionReview] = Field(min_length=3, max_length=3)
