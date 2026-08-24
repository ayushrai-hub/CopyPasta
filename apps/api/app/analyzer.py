"""Document analyzer: cheap, deterministic pre-transform inspection."""

from __future__ import annotations

import re

SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'\u201c(\d])")
CONTRACTION = re.compile(r"\b\w+n't\b|\w+'(?:re|ve|ll|d|m|s)\b", re.IGNORECASE)
PASSIVE = re.compile(r"\b(?:was|were|been|being)\s+\w+(?:ed|wn)\b", re.IGNORECASE)
HEADINGS = re.compile(r"^#{1,6}\s", re.MULTILINE)
FENCES = re.compile(r"```")
LISTS = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s", re.MULTILINE)
FIRST_PERSON = re.compile(r"\b(I|me|my|we|our|us)\b")
COMMON_WORDS = {
    "the", "and", "of", "to", "in", "is", "that", "it", "for", "with",
    "was", "on", "are", "as", "be", "this", "have", "from", "or", "an",
}


def split_sentences(text: str) -> list[str]:
    parts = SENT_SPLIT.split(text.replace("\n", " "))
    return [p.strip() for p in parts if p.strip()]


def words(text: str) -> list[str]:
    return re.findall(r"[A-Za-z']+", text)


def syllables(word: str) -> int:
    groups = re.findall(r"[aeiouy]+", word.lower())
    return max(1, len(groups))


def flesch_reading_ease(text: str) -> float | None:
    sentences = split_sentences(text)
    ws = words(text)
    if not sentences or not ws:
        return None
    syl = sum(syllables(w) for w in ws)
    return round(206.835 - 1.015 * (len(ws) / len(sentences)) - 84.6 * (syl / len(ws)), 1)


def analyze(text: str) -> dict:
    sentences = split_sentences(text)
    ws = words(text)
    lower_words = [w.lower().strip("'") for w in ws]
    content = [w for w in lower_words if w not in COMMON_WORDS and len(w) > 2]
    ttr = round(len(set(content)) / len(content), 3) if content else None
    return {
        "language": "en",
        "word_count": len(ws),
        "sentence_count": len(sentences),
        "paragraph_count": len([p for p in text.split("\n\n") if p.strip()]),
        "has_markdown_headings": bool(HEADINGS.search(text)),
        "has_code_blocks": text.count("```") >= 2,
        "has_lists": bool(LISTS.search(text)),
        "mean_sentence_length": round(len(ws) / len(sentences), 1) if sentences else None,
        "type_token_ratio": ttr,
        "contraction_rate": round(len(CONTRACTION.findall(text)) / len(ws), 3) if ws else 0.0,
        "passive_rate": round(len(PASSIVE.findall(text)) / len(ws), 4) if ws else 0.0,
        "first_person_rate": round(len(FIRST_PERSON.findall(text)) / len(ws), 3) if ws else 0.0,
        "readability": flesch_reading_ease(text),
    }
