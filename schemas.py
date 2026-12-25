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
