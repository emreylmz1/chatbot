import re

from src.documents_info import topics_summary
from src.llm import ask as llm_ask_from_docs
from src.llm import ask_general
from src.query_expand import expand_for_search
from src.query_handler import is_relevant, normalize, try_smalltalk
from src.store import document_count, search

MIN_SOURCE_SCORE = 0.28


def _keyword_match(question: str, results: list[dict]) -> bool:
    q = question.strip().lower()
    if len(q) > 10:
        return False
    for r in results:
        if re.search(rf"\b{re.escape(q)}\b", r.get("text", ""), re.IGNORECASE):
            return True
    return False


def _source_matches_query(question: str, result: dict) -> bool:
    q = normalize(question)
    source = result.get("metadata", {}).get("source", "").lower()
    if any(t in q for t in ("silah", "item", "warrior", "rogue", "mage", "archer", "priest", "asas", "kalkan")):
        return "high_class_silahlar" in source or "highclass" in source
    if any(t in q for t in ("upgrade", "oran", "trina", "bus", "masraf", "premium")):
        return "highclass" in source
    if any(t in q for t in ("drop", "fishing", "balik", "balık", "golden")):
        return "fishing" in source
    return True


def _filter_sources(results: list[dict], question: str, min_score: float = MIN_SOURCE_SCORE) -> list[dict]:
    return [
        r for r in results
        if r.get("score", 0) >= min_score and _source_matches_query(question, r)
    ]


def _format_sources(results: list[dict]) -> list[dict]:
    sources = []
    for r in results[:3]:
        sources.append({
            "file": r.get("metadata", {}).get("source", "?"),
            "score": round(r.get("score", 0) * 100),
            "preview": r.get("text", "")[:120].replace("\n", " "),
        })
    return sources


def _needs_honest_no_doc(question: str) -> bool:
    q = normalize(question)
    if re.search(r"drop|dropları|droplari|nerede|nere", q):
        if any(t in q for t in ("fishing", "golden", "balik", "balık")):
            return False
        return True
    concrete = (
        "hava", "weather", "fiyat", "saat", "bugün", "bugun", "dolar", "euro", "ne kadar",
    )
    return any(t in q for t in concrete)


def _honest_not_in_docs() -> str:
    topics = topics_summary()
    return (
        f"Bu konuyu belgelerimde bulamadım.\n"
        f"Şu an dosyalarım daha çok şunları kapsıyor: {topics}.\n"
        f"Bunlardan sorabilirsin; sohbet için de buradayım."
    )


def rewrite_question(question: str) -> str:
    """'trinalı dedim' gibi takip cümlelerini anlamlı soruya çevir."""
    q = normalize(question)
    if re.search(r"dedim|sordum|demek istedim", q):
        if "premium" in q and "trina" in q:
            return "premium trina ile upgrade oranları"
        if "trina" in q or "trinal" in q:
            return "trina ile upgrade oranları"
        if "bus" in q:
            return "BUS blessed upgrade scroll nedir"
    if q == "bus":
        return "BUS blessed upgrade scroll high class nedir"
    if q in ("trina ile", "trinalı", "trinali", "premium trina"):
        return q + " upgrade oranları"
    return question


def _is_incomplete_followup(question: str) -> bool:
    q = normalize(question)
    words = q.split()
    if len(words) > 4:
        return False
    fragment_hints = ("dedim", "sordum", "demek istedim")
    if any(h in q for h in fragment_hints):
        return True
    if len(words) <= 2 and q.endswith(" ile"):
        return True
    return False


def _clarify_incomplete(question: str) -> str:
    q = normalize(question)
    if "trina" in q or "premium" in q:
        return (
            "Trina ile mi, Premium Trina ile mi, yoksa normal (trinasız) oranları mı "
            "istiyorsun? Örneğin: \"trina ile +6 upgrade oranı\""
        )
    if "bus" in q:
        return (
            "BUS (Blessed Upgrade Scroll) belgelerimde high class upgrade için geçiyor; "
            "drop yeri belgelerimde yok. Upgrade oranları için sorabilirsin."
        )
    return (
        "Tam anlayamadım — biraz daha açık yazar mısın?\n"
        "Örneğin: \"rogue silahları\", \"trina ile upgrade oranları\", \"fishing drop listesi\""
    )


def _answer_bus_question(results: list[dict]) -> str:
    for item in results:
        for line in item.get("text", "").splitlines():
            if "BUS" in line or "Blessed Upgrade Scroll" in line:
                return (
                    "Belgelerime göre:\n\n"
                    f"{line.strip()}\n\n"
                    "Detaylı oranlar için \"upgrade oranları\" veya "
                    "\"trina ile upgrade oranları\" diye sorabilirsin."
                )
    return ""


def answer_question(question: str) -> dict:
    question = question.strip()
    if not question:
        return {"ok": False, "error": "Lütfen bir soru yazın.", "answer": "", "sources": []}

    if document_count() == 0:
        return {
            "ok": False,
            "error": "Henüz belge yüklenmemiş. Yönetici 'python main.py ogren' çalıştırmalı.",
            "answer": "",
            "sources": [],
        }

    smalltalk = try_smalltalk(question)
    if smalltalk:
        return {"ok": True, "error": "", "answer": smalltalk, "sources": []}

    original = question
    question = rewrite_question(question)

    if _needs_honest_no_doc(question):
        return {"ok": True, "error": "", "answer": _honest_not_in_docs(), "sources": []}

    if _is_incomplete_followup(question) and len(normalize(question).split()) <= 3:
        return {"ok": True, "error": "", "answer": _clarify_incomplete(question), "sources": []}

    search_query = expand_for_search(question)
    results = search(search_query)
    top_score = results[0].get("score", 0) if results else 0
    in_documents = results and (is_relevant(top_score) or _keyword_match(question, results))

    if in_documents:
        used_results = _filter_sources(results, question) or results[:1]
        if normalize(original) == "bus" or re.fullmatch(r"bus\s+(nedir|ne)", normalize(original)):
            bus_answer = _answer_bus_question(used_results)
            if bus_answer:
                return {
                    "ok": True,
                    "error": "",
                    "answer": bus_answer,
                    "sources": _format_sources(used_results),
                }
        answer = llm_ask_from_docs(question, used_results)
        if answer.strip():
            return {
                "ok": True,
                "error": "",
                "answer": answer,
                "sources": _format_sources(used_results),
            }

    if _needs_honest_no_doc(question):
        return {"ok": True, "error": "", "answer": _honest_not_in_docs(), "sources": []}

    return {
        "ok": True,
        "error": "",
        "answer": ask_general(question),
        "sources": [],
    }
