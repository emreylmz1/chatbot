import json
from datetime import datetime, timezone

from config import LOG_DIR

LOG_FILE = LOG_DIR / "questions.jsonl"


def log_question(
    question: str,
    *,
    client_ip: str = "unknown",
    ok: bool = True,
    error: str = "",
    answer: str = "",
    sources: list | None = None,
) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    entry = {
        "time": datetime.now(timezone.utc).isoformat(),
        "ip": client_ip,
        "question": question,
        "answer": answer[:500] if answer else "",
        "ok": ok,
        "error": error,
        "sources": [s.get("file") if isinstance(s, dict) else s for s in (sources or [])],
    }
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
