import re

from src.query_expand import enrich_tokens

_HEADER = re.compile(r"^(#{1,6})\s+(.+)$")


def _split_sections(text: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    header = ""
    lines: list[str] = []

    for line in text.splitlines():
        m = _HEADER.match(line.strip())
        if m:
            if lines or header:
                sections.append((header, "\n".join(lines).strip()))
            header = m.group(2).strip()
            lines = []
        else:
            lines.append(line)

    if lines or header:
        sections.append((header, "\n".join(lines).strip()))

    if not sections:
        return [("", text.strip())]
    return [(h, b) for h, b in sections if h or b]


def _score_section(header: str, body: str, question_tokens: set[str]) -> float:
    if not question_tokens:
        return 0.0

    header_l = header.lower()
    body_l = body.lower()
    combined_tokens = {
        w for w in re.findall(r"[a-zA-Zçğıöşü0-9]+", f"{header} {body}".lower()) if len(w) > 2
    }

    overlap = len(question_tokens & combined_tokens)
    score = overlap / max(len(question_tokens), 1)

    # Başlık eşleşmesi çok önemli (Warrior Silahları, Trina İle Upgrade...)
    for tok in question_tokens:
        if tok in header_l:
            score += 0.35

    # Trina / Premium / Normal ayrımı
    if "trina" in question_tokens or "trinalı" in question_tokens:
        if "trina" in header_l:
            score += 0.5
        if "premium" in question_tokens and "premium" in header_l:
            score += 0.6
        if "normal" in header_l or "trinasız" in header_l:
            if "premium" not in question_tokens and "trina" in question_tokens:
                score -= 0.2

    if body.strip().startswith("-") or "\n-" in body:
        score += 0.05

    return score


def extract_relevant_content(text: str, question: str) -> str:
    question_tokens = enrich_tokens(question)
    sections = _split_sections(text)

    if len(sections) == 1:
        body = sections[0][1] or text.strip()
        if not question_tokens:
            return body
        score = _score_section(sections[0][0], body, question_tokens)
        if score <= 0 and len(body) > 400:
            return ""
        return body

    ranked = sorted(
        sections,
        key=lambda s: _score_section(s[0], s[1], question_tokens),
        reverse=True,
    )
    header, body = ranked[0]
    best_score = _score_section(header, body, question_tokens)

    if best_score <= 0:
        return ""

    if header:
        return f"{header}\n{body}".strip()
    return body.strip()
