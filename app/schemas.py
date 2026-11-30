from typing import Literal
from pydantic import BaseModel, Field, field_validator


ErrorType = Literal["missing", "invented", "incorrect_order", "duplicate"]


class ReviewRequest(BaseModel):
    source_outline: list[str] = Field(min_length=1)
    extracted_outline: list[str]

    @field_validator("source_outline", "extracted_outline")
    @classmethod
    def validate_topics(cls, topics):
        cleaned_topics = []

        for topic in topics:
            topic = topic.strip()

            if not topic:
                raise ValueError("Topics cannot be empty")

            cleaned_topics.append(topic)

        return cleaned_topics


class ReviewError(BaseModel):
    type: ErrorType
    topic: str
    explanation: str


class ReviewResponse(BaseModel):
    errors: list[ReviewError]
    corrected_outline: list[str]
    total_errors: int = Field(ge=0)

    # Review metadata. Defaults keep the rule-based reviewer simple.
    reviewer: str = "rule_based"
    attempts: int = Field(default=1, ge=1)
    needs_human_review: bool = False
    warnings: list[str] = Field(default_factory=list)
    token_usage: dict[str, int] | None = None
