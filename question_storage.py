import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from schemas import GenerateQuestionsRequest, GenerateQuestionsResponse

RESULTS_DIR = Path(__file__).resolve().parent / "data" / "generated_questions"


def save_generated_questions(
    request: GenerateQuestionsRequest, result: GenerateQuestionsResponse
) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    record = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "request": request.model_dump(),
        "result": result.model_dump(),
    }
    path = RESULTS_DIR / f"{uuid4().hex}.json"
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
