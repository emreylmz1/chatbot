import re

from gpt4all import GPT4All

from config import LLM_DEVICE, LLM_MODEL
from src.documents_info import topics_summary
from src.extract import extract_relevant_content

_model: GPT4All | None = None

DOC_SYSTEM = """Türkçe cevap ver. Sadece verilen kaynak metindeki bilgiyi kullan. Kısa ve net ol."""

GENERAL_SYSTEM = """Türkçe konuşan samimi bir asistansın.

Yüklenmiş belge konuları: {topics}

Kurallar:
- Oyun istatistiği, drop, fiyat, oran, hava durumu, adres gibi SOMUT bilgi UYDURMA.
- Belgelerde olmayan somut sorularda: dürüstçe "belgelerimde yok" de.
- Genel kültür sorularında (Python nedir gibi) kısa açıklayabilirsin ama belgelerle ilgili olmadığını belirt.
- Sohbet sorularına doğal, kısa, insan gibi cevap ver.
- İngilizce kullanma."""


LEAK_PATTERNS = [
    r"sadece verilen bilgi",
    r"uydurma",
    r"i?ngilizce kullanma",
    r"^soru:",
    r"^cevap:",
    r"^türkçe cevap",
    r"^bİlgİ:",
    r"^bilgi:",
    r"according to",
    r"only use the given",
    r"^\d+\.\s",
    r"^kurallar:",
    r"^cevap format",
    r"^yasaklar",
]


def get_llm() -> GPT4All:
    global _model
    if _model is None:
        _model = GPT4All(
            model_name=LLM_MODEL,
            allow_download=False,
            device=LLM_DEVICE,
        )
    return _model


def dynamic_intro(topic: str) -> str:
    topic = topic.strip().rstrip(":")
    if not topic or topic.startswith("+"):
        return "İlgili bilgiler aşağıdadır:"
    return f"{topic} hakkında bilgiler aşağıdadır:"


def clean_response(text: str) -> str:
    lines = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        if any(re.search(p, s, re.IGNORECASE) for p in LEAK_PATTERNS):
            continue
        lines.append(s)

    seen: set[str] = set()
    unique: list[str] = []
    for line in lines:
        key = line.lower()
        if key not in seen:
            seen.add(key)
            unique.append(line)

    return "\n".join(unique).strip()


def _generate_prose(question: str, context: str) -> str:
    llm = get_llm()
    user_msg = f"Kaynak metin:\n{context}\n\nKullanıcı sorusu: {question}"

    with llm.chat_session(system_prompt=DOC_SYSTEM):
        response = llm.generate(
            user_msg,
            max_tokens=200,
            temp=0.05,
            top_k=1,
            repeat_penalty=1.5,
        )
    return clean_response(response)


def ask_general(question: str) -> str:
    """Belgelerde net eşleşme yok — doğal sohbet, uydurma yok."""
    llm = get_llm()
    topics = topics_summary()
    system = GENERAL_SYSTEM.format(topics=topics)
    user_msg = f"Kullanıcı: {question}"

    with llm.chat_session(system_prompt=system):
        response = llm.generate(
            user_msg,
            max_tokens=180,
            temp=0.35,
            top_k=30,
            repeat_penalty=1.3,
        )
    cleaned = clean_response(response)
    if cleaned:
        return cleaned
    return (
        "Bu konu belgelerimde yok sanırım. "
        "Yine de başka bir soru sorabilirsin, sohbet de edebiliriz."
    )


def ask(question: str, search_results: list[dict]) -> str:
    if not search_results:
        return ""

    top_score = search_results[0].get("score", 0)

    best_focused = ""
    for item in search_results[:2]:
        text = item.get("text", "")
        focused = extract_relevant_content(text, question)
        if focused and len(focused) > len(best_focused):
            best_focused = focused

    if not best_focused.strip():
        if top_score < 0.30:
            return ""
        best_focused = search_results[0].get("text", "")

    q = question.strip()
    if len(q) <= 8:
        direct = [
            ln.strip()
            for ln in best_focused.splitlines()
            if ln.strip() and re.search(rf"\b{re.escape(q)}\b", ln, re.IGNORECASE)
        ]
        if direct:
            return "Belgelerime göre:\n\n" + "\n".join(direct[:6])

    lines = [ln.strip() for ln in best_focused.splitlines() if ln.strip()]
    topic = next(
        (ln for ln in lines if not ln.startswith("- ") and not ln.startswith("+")),
        "",
    )
    bullets = [ln for ln in lines if ln.startswith("- ") or ln.startswith("+ ")]

    if bullets and top_score >= 0.25:
        intro = dynamic_intro(topic)
        body = "\n".join(bullets)
        return f"{intro}\n\n{body}"

    prose = _generate_prose(question, best_focused)
    if prose:
        return prose

    return ""
