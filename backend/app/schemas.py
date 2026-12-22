from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EvidencePoint(StrictModel):
    text: str = Field(min_length=1)
    passage_ids: list[str] = Field(min_length=1)


class QuizItem(StrictModel):
    question: str = Field(min_length=1)
    answer: str = Field(min_length=1)
    passage_ids: list[str] = Field(min_length=1)


class AnalysisResult(StrictModel):
    summary_points: list[EvidencePoint] = Field(min_length=1, max_length=8)
    action_items: list[EvidencePoint] = Field(max_length=5)
    quiz: list[QuizItem] = Field(max_length=5)
    quiz_insufficient_reason: str | None = None
    focus_status: Literal["not_requested", "applied", "partially_applied", "ignored"]
    focus_sentence: str | None = Field(max_length=200)


class Topic(StrictModel):
    name: str = Field(min_length=1, max_length=100)


class TopicsResult(StrictModel):
    topics: list[Topic] = Field(min_length=1, max_length=8)
