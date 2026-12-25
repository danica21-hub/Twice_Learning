import json

from fastapi import FastAPI, HTTPException
from openai import APIConnectionError, APIError, APITimeoutError
from pydantic import ValidationError

from chat import ask_llm
from prompts import EXPLAIN_PROMPT
from schemas import ExplainRequest, ExplainResponse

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
