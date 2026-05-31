from pathlib import Path

from config import CHUNK_OVERLAP, CHUNK_SIZE, DOCUMENTS_DIR
from src.chunker import chunk_text
from src.store import add_documents, clear_store, document_count


def ingest_documents(clear: bool = False) -> dict:
    DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)

    txt_files = sorted(DOCUMENTS_DIR.glob("*.txt"))
    if not txt_files:
        return {
            "files": 0,
            "chunks": 0,
            "error": f"'{DOCUMENTS_DIR}' klasörüne .txt dosyası ekleyin.",
        }

    if clear:
        clear_store()

    all_chunks: list[str] = []
    all_metas: list[dict] = []
    all_ids: list[str] = []

    for file_path in txt_files:
        text = file_path.read_text(encoding="utf-8", errors="replace")
        chunks = chunk_text(text, CHUNK_SIZE, CHUNK_OVERLAP)
        for i, chunk in enumerate(chunks):
            all_chunks.append(chunk)
            all_metas.append({"source": file_path.name, "chunk": i})
            all_ids.append(f"{file_path.stem}_{i}")

    add_documents(all_chunks, all_metas, all_ids)

    return {
        "files": len(txt_files),
        "chunks": len(all_chunks),
        "total_in_db": document_count(),
        "error": None,
    }
