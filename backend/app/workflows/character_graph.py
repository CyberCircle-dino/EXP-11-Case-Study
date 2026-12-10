import asyncio
import json
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.checks.rules import check_format, validate_reviews
from app.core.errors import AppError, model_error
from app.llm.prompts import GENERATOR, REVIEWER
from app.schemas.caption import Caption, CaptionBatch, CaptionReview, CaptionReviewBatch
from app.schemas.run import GenerateRequest


class State(TypedDict, total=False):
    request: GenerateRequest
    captions: list[Caption]
    reviews: list[CaptionReview]
    generation_attempts: int
    review_attempts: int
    errors: list[dict]
    status: str
    retryable: bool


def safe_error(error: AppError) -> dict:
    return {"code": error.code, "message": error.message, "retryable": error.retryable}


def build_graph(gateway):
    # Gateway is request-scoped and kept out of graph state/serialization.
    async def generate(state: State):
        attempt = state.get("generation_attempts", 0) + 1
        try:
            payload = state["request"].model_dump()
            if attempt > 1:
                payload["retry_hint"] = (
                    "The previous attempt failed or returned invalid output. Return exactly three nonempty, distinct captions and follow the schema."
                )
            batch = await gateway.structured(
                CaptionBatch, GENERATOR, json.dumps(payload, ensure_ascii=False)
            )
            return {
                "captions": [Caption(id=f"c{i}", text=t) for i, t in enumerate(batch.captions, 1)],
                "generation_attempts": attempt,
                "status": "reviewing",
                "retryable": False,
            }
        except Exception as exc:
            error = model_error(exc)
            return {
                "generation_attempts": attempt,
                "status": "failed",
                "retryable": error.retryable,
                "errors": state.get("errors", []) + [safe_error(error)],
            }

    async def review(state: State):
        attempt = state.get("review_attempts", 0) + 1
        try:
            payload = state["request"].model_dump()
            payload["captions"] = [caption.model_dump() for caption in state["captions"]]
            if attempt > 1:
                payload["retry_hint"] = (
                    "The previous review failed or was invalid. Cover c1, c2, and c3 exactly once, cite actual excerpts and existing rule IDs, and keep status consistent with issues."
                )

            batch = await gateway.structured(
                CaptionReviewBatch, REVIEWER, json.dumps(payload, ensure_ascii=False)
            )
            validate_reviews(batch, state["captions"], state["request"].character)
            return {
                "reviews": batch.reviews,
                "review_attempts": attempt,
                "status": "completed",
                "retryable": False,
            }
        except Exception as exc:
            error = model_error(exc)
            return {
                "review_attempts": attempt,
                "status": "partial_failed",
                "retryable": error.retryable,
                "errors": state.get("errors", []) + [safe_error(error)],
            }

    def merge(state: State):
        reviews = {
            review.caption_id: review.model_copy(deep=True) for review in state.get("reviews", [])
        }
        results = []
        for caption in state["captions"]:
            review = reviews.get(caption.id) or CaptionReview(
                caption_id=caption.id,
                status="unknown",
                review_complete=False,
                issues=[],
                error_code="REVIEW_UNAVAILABLE",
            )
            review.issues.extend(check_format(caption.text, state["request"].character))
            if review.issues:
                review.status = "off_character"
            results.append(review)
        return {
            "reviews": results,
            "status": "completed" if all(r.review_complete for r in results) else "partial_failed",
        }

    graph = StateGraph(State)
    graph.add_node("generate", generate)
    graph.add_node("review", review)
    graph.add_node("merge", merge)
    graph.add_edge(START, "generate")
    graph.add_conditional_edges(
        "generate",
        lambda s: (
            "review"
            if s.get("captions")
            else "generate"
            if s["retryable"] and s["generation_attempts"] < 2
            else END
        ),
    )
    graph.add_conditional_edges(
        "review",
        lambda s: (
            "review"
            if s["status"] == "partial_failed" and s["retryable"] and s["review_attempts"] < 2
            else "merge"
        ),
    )
    graph.add_edge("merge", END)
    return graph.compile()


async def execute(request: GenerateRequest, gateway) -> State:
    graph = build_graph(gateway)
    # Capture partial state so a global timeout never turns unchecked text into pass.
    state: State = {"request": request, "errors": [], "status": "failed"}
    try:
        async with asyncio.timeout(60):
            async for event in graph.astream(state, stream_mode="updates"):
                for update in event.values():
                    state.update(update)
    except TimeoutError:
        state["errors"] = state.get("errors", []) + [safe_error(model_error(TimeoutError()))]
        state["status"] = "partial_failed" if state.get("captions") else "failed"
    if state.get("captions") and not state.get("reviews"):
        state["reviews"] = [
            CaptionReview(
                caption_id=c.id,
                status="unknown",
                review_complete=False,
                issues=check_format(c.text, request.character),
                error_code="REVIEW_UNAVAILABLE",
            )
            for c in state["captions"]
        ]
        for review in state["reviews"]:
            if review.issues:
                review.status = "off_character"
    return state
