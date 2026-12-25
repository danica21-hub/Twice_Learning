import json

from fastapi import FastAPI, File, HTTPException, UploadFile
from pathlib import Path
from openai import APIConnectionError, APIError, APITimeoutError
from pydantic import ValidationError

from chat import ask_llm
from document_loader import load_document
from prompts import EXPLAIN_PROMPT, GENERATE_QUESTIONS_PROMPT, KNOWLEDGE_PROMPT
from question_storage import save_generated_questions
from rag_service import index_document, retrieve
from schemas import (
    ExplainRequest,
    ExplainResponse,
    GenerateQuestionsRequest,
    GenerateQuestionsResponse,
    KnowledgeRequest,
    KnowledgeResponse,
    KnowledgeAnswer,
    KnowledgeSource,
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


@app.post("/api/documents/upload")
def upload_document(file: UploadFile = File(...)) -> dict:
    limit = 20_000_000 if Path(file.filename or "").suffix.lower() == ".pdf" else 2_000_000
    raw = file.file.read(limit + 1)
    if len(raw) > limit:
        raise HTTPException(status_code=413, detail=f"文件不能超过 {limit // 1_000_000} MB")
    try:
        filename = file.filename or ""
        pages = load_document(filename, raw)
        count = index_document(filename, pages=pages, original=raw)
        return {"file": file.filename, "chunks": count}
    except APITimeoutError as exc:
        raise HTTPException(status_code=504, detail="Embedding 调用超时") from exc
    except APIError as exc:
        raise HTTPException(status_code=502, detail="Embedding 服务调用失败") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except OSError as exc:
        raise HTTPException(status_code=500, detail="保存资料或索引失败") from exc


@app.post("/api/ask-knowledge", response_model=KnowledgeResponse)
def ask_knowledge(request: KnowledgeRequest) -> KnowledgeResponse:
    try:
        hits = retrieve(request.question)
        if not hits:
            return KnowledgeResponse(answer="根据现有资料无法确定", sources=[])
        context = [
            {"id": i, "file": hit["file"], "page": hit["page"], "chunk": hit["chunk"]}
            for i, hit in enumerate(hits, start=1)
        ]
        content = ask_llm(
            json.dumps({"question": request.question, "资料": context}, ensure_ascii=False),
            system_prompt=KNOWLEDGE_PROMPT,
        )
        answer = KnowledgeAnswer.model_validate_json(content)
        if any(i < 1 or i > len(hits) for i in answer.source_ids):
            raise ValueError("模型引用编号无效")
        if not answer.source_ids:
            return KnowledgeResponse(answer="根据现有资料无法确定", sources=[])
        sources = [
            KnowledgeSource(file=hits[i - 1]["file"], chunk=hits[i - 1]["chunk"], page=hits[i - 1]["page"])
            for i in dict.fromkeys(answer.source_ids)
        ]
        return KnowledgeResponse(answer=answer.answer, sources=sources)
    except APITimeoutError as exc:
        raise HTTPException(status_code=504, detail="模型调用超时") from exc
    except APIError as exc:
        raise HTTPException(status_code=502, detail="模型或 Embedding 服务调用失败") from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="知识库为空，请先上传资料") from exc
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
