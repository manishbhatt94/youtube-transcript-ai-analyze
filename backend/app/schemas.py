from pydantic import BaseModel, ConfigDict, Field


class QuizItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1)
    answer: str = Field(min_length=1)


class AnalysisResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=1)
    action_items: list[str] = Field(default_factory=list)
    quiz: list[QuizItem] = Field(min_length=5, max_length=5)
