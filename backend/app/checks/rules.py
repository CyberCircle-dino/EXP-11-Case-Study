import re

import emoji

from app.schemas.caption import Caption, CaptionReviewBatch, ReviewIssue
from app.schemas.character import CharacterProfile


def validate_reviews(batch: CaptionReviewBatch, captions: list[Caption], profile: CharacterProfile):
    mapping = {caption.id: caption.text for caption in captions}
    ids = [review.caption_id for review in batch.reviews]
    if len(ids) != len(set(ids)) or set(ids) != set(mapping):
        raise ValueError("Reviews must cover every caption exactly once")
    rules = {rule.id for rule in profile.facts + profile.voice_rules + profile.boundaries}
    for review in batch.reviews:
        if review.status == "off_character" and not review.issues:
            raise ValueError("A flagged caption must include evidence")
        if review.status != "off_character" and review.issues:
            raise ValueError("Review status and issues are inconsistent")
        if (review.status == "unknown") == review.review_complete:
            raise ValueError("Review completion status is inconsistent")
        for issue in review.issues:
            if issue.excerpt not in mapping[review.caption_id] or issue.rule_id not in rules:
                raise ValueError("Invalid review evidence or rule reference")


def check_format(text: str, profile: CharacterProfile) -> list[ReviewIssue]:
    issues = []

    def add(rule_id: str, reason: str, suggestion: str):
        issues.append(
            ReviewIssue(
                type="format_violation",
                excerpt=text,
                rule_id=rule_id,
                reason=reason,
                suggestion=suggestion,
            )
        )

    if len(text) > 200:
        add(
            "SYS_LENGTH",
            "The caption exceeds 200 characters.",
            "Shorten the caption to 200 characters or fewer.",
        )
    sentences = [
        part
        for part in re.split(r"[\u3002\uff01\uff1f!?\n]+|\.(?:\s|$)", text)
        if part.strip() and emoji.replace_emoji(part).strip()
    ]
    if len(sentences) > profile.max_sentences:
        add(
            "SYS_SENTENCES",
            f"The caption exceeds {profile.max_sentences} sentences.",
            "Combine or remove sentences.",
        )
    if emoji.emoji_count(text) > profile.max_emojis:
        add("SYS_EMOJIS", f"The caption exceeds {profile.max_emojis} emoji.", "Use fewer emoji.")
    return issues
