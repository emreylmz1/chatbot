from config import DOCUMENTS_DIR


def list_document_topics() -> list[str]:
    return sorted(f.stem.replace("_", " ") for f in DOCUMENTS_DIR.glob("*.txt"))


def topics_summary() -> str:
    topics = list_document_topics()
    if not topics:
        return "henüz yüklenmiş belge yok"
    return ", ".join(topics)
