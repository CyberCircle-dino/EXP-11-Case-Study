import uuid
from datetime import datetime, timezone

from sqlalchemy.exc import SQLAlchemyError

from app.core.errors import AppError, model_error
from app.core.secrets import decrypt
from app.db.session import Session
from app.llm.model import open_gateway
from app.repositories.character_repository import CharacterRepository
from app.repositories.model_config_repository import ModelConfigRepository
from app.repositories.run_repository import CaptionRecord, RunRepository
from app.schemas.caption import Caption as CaptionSchema
from app.schemas.caption import CaptionReview as ReviewSchema
from app.schemas.run import CaptionResult, GenerateRequest, RunResponse
from app.services.model_config_service import snapshot
from app.workflows.character_graph import execute, safe_error


async def create_run(request: GenerateRequest) -> RunResponse:
    async with Session.begin() as session:
        configs = ModelConfigRepository(session)
        characters = CharacterRepository(session)
        runs = RunRepository(session)
        await configs.lock()
        config = await configs.get_active()
        if (
            not config
            or config.test_status != "passed"
            or config.tested_revision != config.revision
        ):
            raise AppError(
                "MODEL_CONFIG_REQUIRED", "Configure, test, and activate a model API first.", 409
            )
        model_settings, api_key = snapshot(config), decrypt(config.key_ciphertext)
        # Serialize role version allocation. This transaction ends before network I/O.
        await characters.lock_versions()
        character = await characters.get_by_slug(request.character.id)
        if not character:
            character = await characters.create(request.character.id, request.character.name)
        latest = await characters.latest_version(character.id)
        profile = request.character.model_dump(exclude={"version"})
        if not latest or {k: v for k, v in latest.profile.items() if k != "version"} != profile:
            version = (latest.version + 1) if latest else 1
            latest = await characters.add_version(
                character, version, {**profile, "version": version}
            )
        request = request.model_copy(deep=True)
        request.character.version = latest.version
        run = await runs.create(
            character_version_id=latest.id,
            model_config_id=config.id,
            model_config_snapshot=model_settings,
            request_snapshot=request.model_dump(),
            status="running",
            errors=[],
            usage={},
        )
        run_id = run.id
    gateway = None
    try:
        async with open_gateway(model_settings, api_key) as gateway:
            state = await execute(request, gateway)
    except Exception as exc:
        state = {"status": "failed", "errors": [safe_error(model_error(exc))]}
    try:
        await persist_results(run_id, state, gateway.usage if gateway else {})
        response = await get_run(run_id)
    except SQLAlchemyError:
        error = AppError(
            "STORAGE_UNAVAILABLE",
            "Results were not confirmed saved. Check the database and look up this run ID.",
            503,
            True,
        )
        error.run_id = str(run_id)
        raise error from None
    if state["status"] == "failed":
        last = state.get("errors", [{}])[-1]
        error = AppError(
            last.get("code", "GENERATION_FAILED"),
            last.get("message", "Generation failed."),
            504 if last.get("code") == "MODEL_TIMEOUT" else 502,
            last.get("retryable", False),
        )
        error.run_id = str(run_id)
        raise error
    return response


async def persist_results(run_id: uuid.UUID, state: dict, usage: dict):
    # Write every result plus terminal status atomically, never one caption at a time.
    async with Session.begin() as session:
        repository = RunRepository(session)
        run = await repository.get(run_id)
        if not run:
            raise AppError("RUN_NOT_FOUND", "Run not found.", 404)
        captions, reviews = state.get("captions", []), state.get("reviews", [])
        records = []
        if captions:
            by_id = {review.caption_id: review for review in reviews}
            if len(captions) != 3 or len(reviews) != 3 or set(by_id) != {c.id for c in captions}:
                raise AppError(
                    "RESULT_INVALID", "Results are incomplete. Saving was cancelled.", 500
                )
            for caption in captions:
                review = by_id[caption.id]
                records.append(
                    CaptionRecord(
                        text=caption.text,
                        status=review.status,
                        review_complete=review.review_complete,
                        issues=[issue.model_dump() for issue in review.issues],
                        error_code=review.error_code,
                    )
                )
        await repository.save_results(
            run,
            status=state["status"],
            errors=state.get("errors", []),
            usage=usage,
            finished_at=datetime.now(timezone.utc),
            results=records,
        )


async def get_run(run_id: uuid.UUID) -> RunResponse:
    async with Session() as session:
        repository = RunRepository(session)
        run = await repository.get(run_id)
        if not run:
            raise AppError("RUN_NOT_FOUND", "Run not found.", 404)
        rows = await repository.list_results(run_id)
        return RunResponse(
            run_id=str(run.id),
            status=run.status,
            request_snapshot=run.request_snapshot,
            model_config_snapshot=run.model_config_snapshot,
            results=[
                CaptionResult(
                    caption=CaptionSchema(id=f"c{caption.position}", text=caption.text),
                    review=ReviewSchema(
                        caption_id=f"c{caption.position}",
                        status=review.status,
                        review_complete=review.review_complete,
                        issues=review.issues,
                        error_code=review.error_code,
                    ),
                )
                for caption, review in rows
            ],
            errors=run.errors,
            usage=run.usage,
            created_at=run.created_at.isoformat(),
            finished_at=run.finished_at.isoformat() if run.finished_at else None,
        )
