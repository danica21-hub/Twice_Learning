from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ExplainRequest(BaseModel):
    subject: str = Field(min_length=1, max_length=50)
    question: str = Field(min_length=1, max_length=10000)
    grade: str = Field(min_length=1, max_length=50)
    weak_points: list[str] = Field(default_factory=list)

    @field_validator("subject", "question", "grade")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("不能为空或仅包含空格")
        return value


class ExplainResponse(BaseModel):
    solution_steps: list[str]
    knowledge_points: list[str]
    common_mistakes: list[str]
    similar_question_tip: str


class GenerateQuestionsRequest(BaseModel):
    subject: str = Field(min_length=1, max_length=50)
    topic: str = Field(min_length=1, max_length=200)
    difficulty: Literal["简单", "中等", "困难"] = "中等"
    count: int = Field(default=3, ge=1, le=5)

    @field_validator("subject", "topic")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("不能为空或仅包含空格")
        return value


class GeneratedQuestion(BaseModel):
    question: str = Field(min_length=1)
    answer: str = Field(min_length=1)
    analysis: str = Field(min_length=1)
    knowledge_points: list[str] = Field(min_length=1)


class GenerateQuestionsResponse(BaseModel):
    questions: list[GeneratedQuestion] = Field(min_length=1, max_length=5)


class KnowledgeRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)

    @field_validator("question")
    @classmethod
    def strip_question(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("问题不能为空")
        return value.strip()


class KnowledgeSource(BaseModel):
    file: str
    chunk: str
    page: int | None = None


class KnowledgeResponse(BaseModel):
    answer: str
    sources: list[KnowledgeSource]


class KnowledgeAnswer(BaseModel):
    answer: str
    source_ids: list[int]
