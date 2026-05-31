import re

# Selamlama
_GREETINGS = {
    "selam", "merhaba", "hello", "hi", "hey", "sa", "slm",
    "günaydın", "gunaydin", "iyi günler", "iyi gunler", "tünaydın",
}

# Hal hatır
_HOW_ARE_YOU = {
    "nasılsın", "nasilsin", "naber", "nbr", "ne haber", "ne haberin var",
    "nasıl gidiyor", "nasil gidiyor", "keyfin nasıl", "keyfin nasil",
    "n'aber", "napiyon", "napıyorsun", "ne yapıyorsun",
}

_THANKS = {
    "teşekkürler", "tesekkurler", "teşekkür", "sağol", "sag ol", "saol",
    "eyvallah", "thanks", "thx", "tşk", "tsk",
}

_GOODBYE = {
    "görüşürüz", "gorusuruz", "bay bay", "bye", "hoşça kal", "hosca kal",
    "güle güle", "gule gule", "çıkıyorum", "cikiyorum",
}

_WHO = {
    "kimsin", "sen kimsin", "ne işe yarıyorsun", "ne ise yariyorsun",
    "ne yapıyorsun burada", "sen nesin",
}


def normalize(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\sçğıöşü]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _matches(q: str, phrases: set[str]) -> bool:
    if q in phrases:
        return True
    return any(q.startswith(p + " ") or q == p for p in phrases if len(p) > 3)


def _contains_any(q: str, parts: tuple[str, ...]) -> bool:
    return any(p in q for p in parts)


def try_smalltalk(question: str) -> str | None:
    q = normalize(question)
    if not q:
        return None

    if _matches(q, _GREETINGS) or q in _GREETINGS:
        return (
            "Merhaba! Nasıl yardımcı olabilirim?\n"
            "Belgelerimdeki konularda soru sorabilirsin; "
            "başka merak ettiklerini de yazabilirsin, elimden geldiğince cevaplarım."
        )

    life_chat = (
        "Gayet iyi gidiyor, teşekkürler! Senin nasıl?\n"
        "Merak ettiğin bir şey varsa sorabilirsin."
    )
    if (
        _matches(q, _HOW_ARE_YOU)
        or q in _HOW_ARE_YOU
        or _contains_any(q, ("nasıl gidiyor", "nasil gidiyor", "naber", "ne haber"))
        or (q.startswith("hayat") and "nasıl" in q)
    ):
        return life_chat

    if _matches(q, _THANKS) or q in _THANKS:
        return "Rica ederim! Başka sorun olursa yazman yeterli."

    if _matches(q, _GOODBYE) or q in _GOODBYE:
        return "Görüşmek üzere! İhtiyacın olursa yine beklerim."

    if _matches(q, _WHO) or q in _WHO:
        return (
            "Ben bir belge asistanıyım.\n"
            "Yüklenmiş txt dosyalarına bakarak sorularını cevaplıyorum; "
            "olmayan konularda da sohbet edebilirim ama oyun bilgisi uydurmam."
        )

    # Kısa sohbet — belge araması yapma
    if len(q.split()) <= 3 and not any(c.isdigit() for c in q):
        casual_hints = ("iyi", "güzel", "harika", "tamam", "ok", "peki", "hmm", "hmmm")
        if q in casual_hints or q.startswith("iyi "):
            return "Anladım! Ne sormak istersen yazabilirsin."

    return None


def is_relevant(top_score: float, min_score: float = 0.28) -> bool:
    return top_score >= min_score


def soft_no_match() -> str:
    return (
        "Bu konu belgelerimde yok gibi görünüyor.\n"
        "Elimdeki dosyalarda aradım ama net bir bilgi bulamadım.\n"
        "Başka bir soru sorabilirsin — belgelerimde olan konularda yardımcı olurum."
    )
