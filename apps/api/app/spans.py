"""Protected-span engine.

Deterministically masks content that must survive rewriting (citations,
URLs, numbers, dates, code, quotes...) behind stable {{KIND_N}}
placeholders, then restores and verifies them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

PLACEHOLDER_RE = re.compile(r"\{\{([A-Z]+)_(\d+)\}\}")

_MONTH = (
    r"January|February|March|April|May|June|July|August|September|October|November|December"
)

# Ordered: earlier patterns win; later patterns cannot match inside placeholders.
_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("CODE", re.compile(r"```[\s\S]*?```|~~~[\s\S]*?~~~")),
    ("INLINE_CODE", re.compile(r"`[^`\n]+`")),
    ("MD_LINK", re.compile(r"\[[^\]\n]+\]\([^)\s]+\)(?:\[[^\]]*\])?")),
    ("WIKI_LINK", re.compile(r"\[\[[^\]\n]+\]\]")),
    ("URL", re.compile(r"https?://[^\s<>()\[\]]+|www\.[^\s<>()\[\]]+")),
    ("EMAIL", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("DOI", re.compile(r"(?:doi:|https?://doi\.org/)\S+|\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+", re.IGNORECASE)),
    ("CITATION_BRACKET", re.compile(r"\[\^\d+\]|\[\d+(?:\s*[,;–-]\s*\d+)*\]")),
    (
        "CITATION_PAREN",
        re.compile(
            r"\((?=[^()]*\b\d{4}[a-z]?\s*\)?\))[^()]{2,120}?\\?\b\d{4}[a-z]?(?:,\s*(?:p{1,2}\.|pp\.)\s*[\d\u2013-\s]+)?\)"
        ),
    ),
    (
        "CITATION_NARRATIVE",
        re.compile(
            r"\b[A-Z][A-Za-z.'-]+(?:\s+(?:et al\.|and\s+[A-Z][A-Za-z.'-]+|[A-Z][A-Za-z.'-]+))?"
            r"(?:\s+et al\.)?,?\s+\(\d{4}[a-z]?\)"
        ),
    ),
    ("DATE_ISO", re.compile(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}/\d{1,2}/\d{2,4}\b")),
    ("DATE_TEXT", re.compile(rf"\b(?:{_MONTH})\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+\d{{4}})?\b|\b\d{{1,2}}\s+(?:{_MONTH})(?:,?\s+\d{{4}})?\b|\b(?:{_MONTH})\s+\d{{4}}\b", re.IGNORECASE)),
    ("NUMBER", re.compile(
        r"[$€£¥]\s?\d[\d,]*(?:\.\d+)?(?:\s?(?:million|billion|trillion|bn|m|k))?"
        r"|\b\d[\d,]*(?:\.\d+)?\s?(?:%|percent)\b"
        r"|\b\d[\d,]*(?:\.\d+)?(?:\s?(?:million|billion|trillion|bn|km|kg|mb|gb|hz|ms|seconds?|minutes?|hours?|days?|weeks?|months?|years?))?"
        r"|\b\d[\d,]*(?:\.\d+)?"
    )),
]


@dataclass
class SpanMap:
    """Ordered mapping of placeholder -> original text."""

    pairs: list[tuple[str, str]]

    def originals(self, kind: str | None = None) -> list[str]:
        return [o for p, o in self.pairs if kind is None or p.startswith("{{" + kind)]


def _mask(text: str, kinds: set[str], quotes: bool) -> tuple[str, SpanMap]:
    pairs: list[tuple[str, str]] = []
    counters: dict[str, int] = {}

    def repl(m: re.Match[str]) -> str:
        kind = m.lastgroup or "SPAN"
        counters[kind] = counters.get(kind, 0) + 1
        ph = "{{" + f"{kind}_{counters[kind]}" + "}}"
        pairs.append((ph, m.group(0)))
        return ph

    active = [(k, p) for k, p in _PATTERNS if k in kinds]
    if quotes:
        active.append(("QUOTE", re.compile(r'"[^"\n]{3,}"|\u201c[^\u201d\n]{3,}\u201d')))

    masked = text
    for kind, pattern in active:
        # give each compiled pattern its canonical group name via wrapper
        named = re.compile(f"(?P<{kind}>{pattern.pattern})", pattern.flags)
        masked = named.sub(repl, masked)
    return masked, SpanMap(pairs=pairs)


def protect(
    text: str,
    *,
    numbers: bool = True,
    citations: bool = True,
    urls: bool = True,
    code: bool = True,
    dates: bool = True,
    entities: bool = False,
    quotes: bool = True,
) -> tuple[str, SpanMap]:
    """Mask protected spans. Returns (masked_text, mapping)."""
    kinds: set[str] = set()
    if code:
        kinds |= {"CODE", "INLINE_CODE"}
    if urls:
        kinds |= {"MD_LINK", "WIKI_LINK", "URL", "EMAIL", "DOI"}
    if citations:
        kinds |= {"CITATION_BRACKET", "CITATION_PAREN", "CITATION_NARRATIVE", "DOI"}
    if dates:
        kinds |= {"DATE_ISO", "DATE_TEXT"}
    if numbers:
        kinds.add("NUMBER")

    return _mask(text, kinds, quotes)


def restore(text: str, mapping: SpanMap) -> tuple[str, list[str]]:
    """Put originals back. Returns (restored_text, missing_originals)."""
    out = text
    for ph, original in mapping.pairs:
        if ph in out:
            out = out.replace(ph, original)
    missing = []
    for ph, original in mapping.pairs:
        if original not in out:
            missing.append(original)
    return out, missing


def leftover_placeholders(text: str) -> list[str]:
    return PLACEHOLDER_RE.findall(text)


def escape_close_tags(text: str) -> str:
    """Neutralize attempts to break out of <DOCUMENT_CONTENT> delimiters."""
    return re.sub(r"(?i)</\s*(document_content|config)\s*>", "[/tag]", text)
