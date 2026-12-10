from app.core.errors import AppError
from app.schemas.caption import CaptionBatch, CaptionReview, CaptionReviewBatch
from app.schemas.run import GenerateRequest
from app.workflows.character_graph import execute


class FakeGateway:
    def __init__(self, *, invalid_generation=False, invalid_review=False, auth=False):
        self.calls = 0
        self.invalid_generation, self.invalid_review, self.auth = (
            invalid_generation,
            invalid_review,
            auth,
        )

    async def structured(self, schema, prompt, payload):
        self.calls += 1
        if self.auth:
            raise AppError("MODEL_AUTH_FAILED", "Authentication failed", 502)
        if schema is CaptionBatch:
            if self.invalid_generation:
                return CaptionBatch(captions=["only one"])
            return CaptionBatch(
                captions=[
                    "I brought a letter.",
                    "I would like to keep this leaf.",
                    "I brought you some tea.",
                ]
            )
        if self.invalid_review:
            return CaptionReviewBatch(
                reviews=[
                    CaptionReview(caption_id="c1", status="pass", review_complete=True, issues=[])
                ]
                * 3
            )
        return CaptionReviewBatch(
            reviews=[
                CaptionReview(caption_id=f"c{i}", status="pass", review_complete=True, issues=[])
                for i in range(1, 4)
            ]
        )


async def test_success(profile):
    gateway = FakeGateway()
    result = await execute(GenerateRequest(character=profile, topic="Christmas greetings"), gateway)
    assert result["status"] == "completed"
    assert len(result["captions"]) == len(result["reviews"]) == 3
    assert gateway.calls == 2


async def test_review_failure_never_passes(profile):
    gateway = FakeGateway(invalid_review=True)
    result = await execute(GenerateRequest(character=profile, topic="Greetings"), gateway)
    assert result["status"] == "partial_failed"
    assert {review.status for review in result["reviews"]} == {"unknown"}
    assert gateway.calls == 3


async def test_generation_retries_are_bounded(profile):
    gateway = FakeGateway(invalid_generation=True)
    result = await execute(GenerateRequest(character=profile, topic="Greetings"), gateway)
    assert result["status"] == "failed"
    assert gateway.calls == 2


async def test_auth_does_not_retry(profile):
    gateway = FakeGateway(auth=True)
    result = await execute(GenerateRequest(character=profile, topic="Greetings"), gateway)
    assert result["status"] == "failed"
    assert gateway.calls == 1
