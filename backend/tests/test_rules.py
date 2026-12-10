import pytest
from pydantic import ValidationError

from app.checks.rules import check_format, validate_reviews
from app.schemas.caption import Caption, CaptionReview, CaptionReviewBatch, ReviewIssue
from app.schemas.run import GenerateRequest


def test_emoji_sequences_and_sentence_limits(profile):
    assert not check_format("I mailed a letter.🎄", profile)
    assert not check_format("I would love to celebrate with you.👨‍👩‍👧", profile)
    assert {
        i.rule_id
        for i in check_format("First sentence. Second sentence! Third sentence?🎄✨", profile)
    } == {
        "SYS_SENTENCES",
        "SYS_EMOJIS",
    }


def test_input_validation(profile):
    with pytest.raises(ValidationError):
        GenerateRequest(character=profile, topic=" ")
    data = profile.model_dump()
    data["facts"][1]["id"] = "F1"
    with pytest.raises(ValidationError):
        type(profile).model_validate(data)


@pytest.mark.parametrize(
    "excerpt,rule_id", [("Text not in the caption", "B1"), ("Caption", "NONEXISTENT")]
)
def test_fabricated_review_evidence_rejected(profile, excerpt, rule_id):
    captions = [Caption(id=f"c{i}", text="Caption") for i in range(1, 4)]
    reviews = [
        CaptionReview(caption_id=f"c{i}", status="pass", review_complete=True, issues=[])
        for i in range(1, 4)
    ]
    reviews[0] = CaptionReview(
        caption_id="c1",
        status="off_character",
        review_complete=True,
        issues=[
            ReviewIssue(
                type="boundary_violation",
                excerpt=excerpt,
                rule_id=rule_id,
                reason="Reason",
                suggestion="Suggestion",
            )
        ],
    )
    with pytest.raises(ValueError):
        validate_reviews(CaptionReviewBatch(reviews=reviews), captions, profile)
