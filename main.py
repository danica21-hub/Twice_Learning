import json

from fastapi import FastAPI, HTTPException
from openai import APIConnectionError, APIError, APITimeoutError
from pydantic import ValidationError

from chat import ask_llm
from prompts import EXPLAIN_PROMPT, GENERATE_QUESTIONS_PROMPT
from question_storage import save_generated_questions
from schemas import (
    ExplainRequest,
    ExplainResponse,
    GenerateQuestionsRequest,
    GenerateQuestionsResponse,
)

app = FastAPI(title="高中家教 AI 辅助学习系统")


@app.post("/api/explain", response_model=ExplainResponse)
def explain(request: ExplainRequest) -> ExplainResponse:
    try:
        content = ask_llm(request.model_dump_json(), system_prompt=EXPLAIN_PROMPT)
        return ExplainResponse.model_validate_json(content)
    except APITimeoutError as exc:
        raise HTTPException(status_code=504, detail="模型调用超时，请稍后重试") from exc
    except APIConnectionError as exc:
        raise HTTPException(status_code=502, detail="无法连接模型服务") from exc
    except APIError as exc:
        raise HTTPException(status_code=502, detail="模型服务调用失败") from exc
    except (ValidationError, ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=502, detail="模型返回的讲解格式无效") from exc


@app.post("/api/generate-questions", response_model=GenerateQuestionsResponse)
def generate_questions(request: GenerateQuestionsRequest) -> GenerateQuestionsResponse:
    try:
        content = ask_llm(request.model_dump_json(), system_prompt=GENERATE_QUESTIONS_PROMPT)
        result = GenerateQuestionsResponse.model_validate_json(content)
        if len(result.questions) != request.count:
            raise ValueError("生成题目数量与请求不一致")
    except APITimeoutError as exc:
        raise HTTPException(status_code=504, detail="模型调用超时，请稍后重试") from exc
    except APIConnectionError as exc:
        raise HTTPException(status_code=502, detail="无法连接模型服务") from exc
    except APIError as exc:
        raise HTTPException(status_code=502, detail="模型服务调用失败") from exc
    except (ValidationError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="模型返回的题目格式或数量无效") from exc

    try:
        save_generated_questions(request, result)
    except OSError as exc:
        raise HTTPException(status_code=500, detail="无法保存出题结果") from exc
    return result
