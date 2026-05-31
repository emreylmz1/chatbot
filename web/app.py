from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

from config import WEB_HOST, WEB_PORT
from src.chat_service import answer_question
from src.request_log import log_question
from src.store import document_count
STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="Belge Asistanı", docs_url=None, redoc_url=None)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


@app.get("/", response_class=HTMLResponse)
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/status")
def status():
    count = document_count()
    return {
        "ready": count > 0,
        "documents": count,
        "message": "Hazır" if count > 0 else "Belgeler henüz öğrenilmedi",
    }


@app.post("/api/ask")
def ask(req: AskRequest, request: Request):
    question = req.question.strip()
    client_ip = request.client.host if request.client else "unknown"

    result = answer_question(question)

    log_question(
        question,
        client_ip=client_ip,
        ok=result.get("ok", False),
        error=result.get("error", ""),
        answer=result.get("answer", ""),
        sources=result.get("sources"),
    )

    return result

def run():
    import uvicorn

    uvicorn.run(
        "web.app:app",
        host=WEB_HOST,
        port=WEB_PORT,
        reload=False,
    )
