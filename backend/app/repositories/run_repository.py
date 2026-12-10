import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Caption, CaptionReview, CaptionRun


@dataclass(frozen=True)
class CaptionRecord:
    text: str
    status: str
    review_complete: bool
    issues: list[dict]
    error_code: str | None


class RunRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, **values: Any) -> CaptionRun:
        run = CaptionRun(**values)
        self.session.add(run)
        await self.session.flush()
        return run

    async def get(self, run_id: uuid.UUID) -> CaptionRun | None:
        return await self.session.get(CaptionRun, run_id)

    async def list_results(self, run_id: uuid.UUID) -> list[tuple[Caption, CaptionReview]]:
        rows = await self.session.execute(
            select(Caption, CaptionReview)
            .join(CaptionReview, CaptionReview.caption_id == Caption.id)
            .where(Caption.run_id == run_id)
            .order_by(Caption.position)
        )
        return [(caption, review) for caption, review in rows.all()]

    async def save_results(
        self,
        run: CaptionRun,
        *,
        status: str,
        errors: list[dict],
        usage: dict,
        finished_at: datetime,
        results: list[CaptionRecord],
    ) -> None:
        run.status, run.errors, run.usage, run.finished_at = status, errors, usage, finished_at
        for position, result in enumerate(results, 1):
            caption = Caption(run_id=run.id, position=position, text=result.text)
            self.session.add(caption)
            await self.session.flush()
            self.session.add(
                CaptionReview(
                    caption_id=caption.id,
                    status=result.status,
                    review_complete=result.review_complete,
                    issues=result.issues,
                    error_code=result.error_code,
                )
            )
        await self.session.flush()
