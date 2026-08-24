"""Document analyzer: cheap, deterministic pre-transform inspection."""

from __future__ import annotations

import re
from typing import Any

SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'\u201c(\d])")
CONTRACTION = re.compile(r"\b\w+n't\b|\b'i|'re|'ve|'ll|'d\b", re.IGNORECASE)
PASSIVE = re.compile(r"\b(?:was|were|been|being|is|are)\s+\w+(?:ed|wn|ne)\b", re.IGNORECASE)
HEADINGS = re.compile(r"^#{1,6}\s", re.MULTILINE)
FENCES = re.compile(r"```")
LISTS = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s", re.MULTILINE)
COMMON_WORDS = {
    "the", "and", "of", "to", "in", "is", "that", "it", "for", "with",
    "was", "on", "are", "as", "be", "this", "have", "from", "or", "an",
}
MONTHS = (
    "january|february|march|april|may|june|july|august|september|october|november|december"
)
CITE_DENSITY = re.compile(
    rf"\[\d+\]|\([^()]*\b\d{{4}}[a-z]?\)|doi\.org|{0}", re.IGNORECASE
)


def split_sentences(text: str) -> list[str]:
    parts = SENT_SPLIT.split(text.replace("\n", " "))
    return [p.strip() for p in parts if p.strip()]


def _flesch(text: str) -> float | None:
    sentences = split_sentences(text)
    words = re.findall(r"[A-Za-z']+", text)
    if not sentences or not words:
        return None
    syllables = 0
    for w in words:
        groups = re.findall(r"[aeiouy]+", w.lower())
        syllables += max(1, len(groups))
    score = (
        206.835
        - 1.015 * (len(words) / len(sentences))
        - 84.6 * (syllables / len(words))
    )
    return round(max(0.0, min(100.0, score)), 1)


def analyze(text: str) -> dict[str, Any]:
    paragraphs = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
    sentences = split_sentences(text)
    words = re.findall(r"\b[\w'-]+\b", text)
    lower_words = [w.lower() for w in words]
    english_hits = sum(1 for w in lower_words if w in COMMON_WORDS)
    language = "en" if (english_hits / max(1, len(lower_words))) > 0.12 else "unknown"

    sent_lens = [len(re.findall(r"\b\w+\b", s)) for s in sentences]
    avg_sent = round(sum(sent_lens) / len(sent_lens), 1) if sent_lens else 0.0
    variance = (
        round(sum((n - avg_sent) ** 2 for n in sent_lens) / len(sent_lens), 1)
        if sent_lens
        else 0.0
    )

    has_code = bool(FENCES.search(text)) or "`" in text
    cite_count = len(re.findall(r"\[\d+\]|\(\w[^()]*\b\d{4}\)|doi\.org", text))
    if has_code:
        doc_type = "technical"
    elif cite_count >= 2:
        doc_type = "academic"
    elif HEADINGS.search(text):
        doc_type = "markdown-article"
    elif LISTS.search(text):
        doc_type = "structured-notes"
    else:
        doc_type = "prose"

    tone = {
        "avg_sentence_length": avg_sent,
        "sentence_length_variance": variance,
        "contraction_rate": round(len(CONTRACTION.findall(text)) / max(1, len(words)), 4),
        "passive_rate": round(len(PASSIVE.findall(text)) / max(1, len(sentences)), 3),
        "exclamation_rate": round(text.count("!") / max(1, len(sentences)), 3),
        "question_rate": round(text.count("?") / max(1, len(sentences)), 3),
    }

    return {
        "language": language,
        "document_type": doc_type,
        "word_count": len(words),
        "paragraph_count": len(paragraphs),
        "sentence_count": len(sentences),
        "citation_count": cite_count,
        "has_markdown": bool(HEADINGS.search(text) or LISTS.search(text)),
        "has_code": has_code,
        "tone_profile": tone,
        "readability_flesch": _flesch(text),
    }
