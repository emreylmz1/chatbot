def dedupe_chunks(chunks: list[str]) -> list[str]:
    seen: set[str] = set()
    unique: list[str] = []
    for chunk in chunks:
        key = " ".join(chunk.split())
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(chunk.strip())
    return unique


def merge_by_source(results: list[dict], max_sources: int = 1) -> list[str]:
    if not results:
        return []

    by_source: dict[str, list[str]] = {}
    order: list[str] = []

    for item in results:
        source = item.get("metadata", {}).get("source", "unknown")
        text = item.get("text", "").strip()
        if not text:
            continue
        if source not in by_source:
            by_source[source] = []
            order.append(source)
        if text not in by_source[source]:
            by_source[source].append(text)

    merged: list[str] = []
    for source in order[:max_sources]:
        merged.append("\n".join(by_source[source]))

    return merged


def prepare_context(results: list[dict], min_score: float = 0.15) -> list[str]:
    if not results:
        return []

    filtered = [r for r in results if r.get("score", 0) >= min_score]
    if not filtered:
        filtered = results[:1]

    # En alakalı kaynak net öndeyse sadece onu kullan (gürültüyü azaltır)
    max_sources = 1
    if len(filtered) >= 2:
        gap = filtered[0].get("score", 0) - filtered[1].get("score", 0)
        if gap < 0.12:
            max_sources = 2

    return merge_by_source(filtered, max_sources=max_sources)
