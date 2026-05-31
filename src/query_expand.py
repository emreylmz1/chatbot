import re

# KO sınıf takma adları
CLASS_ALIASES: dict[str, str] = {
    "asas": "rogue",
    "assassin": "rogue",
    "okçu": "archer",
    "okcu": "archer",
    "archer": "archer",
    "rogue": "rogue",
    "warrior": "warrior",
    "mage": "mage",
    "priest": "priest",
    "kalkan": "kalkan",
    "shield": "kalkan",
}


def normalize(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\sçğıöşü]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def expand_for_search(question: str) -> str:
    """Embedding araması için soruyu zenginleştir."""
    q = normalize(question)
    extras: list[str] = []

    if re.search(r"trina|trinal[ıi]", q):
        if "premium" in q:
            extras.append("premium trina upgrade oranları")
        else:
            extras.append("trina ile upgrade oranları high class")

    if re.search(r"\bbus\b|blessed upgrade", q):
        extras.append("blessed upgrade scroll BUS high class")
    elif re.search(r"upgrade|oran|masraf|\+[0-9]", q):
        extras.append("high class upgrade oranları masrafları")

    if re.search(r"drop|dropları|dusen", q):
        extras.append("drop listesi fishing golden")

    for alias, cls in CLASS_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", q):
            extras.append(f"{cls} silahları")

    if re.search(r"silah|item|kalkan", q) and not extras:
        extras.append("high class silah listesi")

    if not extras:
        return question
    return f"{question} {' '.join(extras)}"


def enrich_tokens(question: str) -> set[str]:
    """Bölüm skorlaması için genişletilmiş kelimeler."""
    q = normalize(question)
    tokens = {w for w in q.split() if len(w) > 2}

    for alias, cls in CLASS_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", q):
            tokens.add(cls)
            tokens.add(alias)

    if re.search(r"trina|trinal[ıi]", q):
        tokens.update({"trina", "trinalı", "upgrade", "oranları", "oranlari"})
    if "premium" in q:
        tokens.add("premium")
    if re.search(r"\bbus\b", q):
        tokens.update({"bus", "blessed", "scroll"})
    if re.search(r"upgrade|oran", q):
        tokens.update({"upgrade", "oran", "oranları", "masraf"})

    return tokens
