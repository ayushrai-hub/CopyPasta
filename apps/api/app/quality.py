"""Deterministic quality checks. LLM never overrides these."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .analyzer import flesch_reading_ease, words
from .provider import OllamaProvider, semantic_similarity
from .spans import PLACEHOLDER_RE

NUMBER_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")
CITATION_RE = re.compile(
    r"\[\^\d+\]|\[\d+(?:\s*[,;–-]\s*\d+)*\]"
    r"|\((?=[^()]*\b\d{4}[a-z]?\))[^()]{2,120}?\b\d{4}[a-z]?\)"
    r"|\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+"
)
URL_RE = re.compile(r"https?://[^\s<>()\[\]]+|www\.[^\s<>()\[\]]+")


@dataclass
class Report:
    protected_span_integrity: bool = True
    numbers_preserved: bool = True
    citations_preserved: bool = True
    urls_preserved: bool = True
    structure_preserved: bool = True
    semantic_similarity: float | None = None
    readability_before: float | None = None
    readability_after: float | None = None
    warnings: list[dict] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "protected_span_integrity": self.protected_span_integrity,
            "numbers_preserved": self.numbers_preserved,
            "citations_preserved": self.citations_preserved,
            "urls_preserved": self.urls_preserved,
            "structure_preserved": self.structure_preserved,
            "semantic_similarity": self.semantic_similarity,
            "readability_before": self.readability_before,
            "readability_after": self.readability_after,
            "warnings": self.warnings,
        }

    @property
    def passed(self) -> bool:
        return all(
            [
                self.protected_span_integrity,
                self.numbers_preserved,
                self.citations_preserved,
                self.urls_preserved,
                self.structure_preserved,
            ]
        )


def check(original: str, transformed: str, provider=None) -> Report:
    rep = Report()
    warn = rep.warnings.append

    if PLACEHOLDER_RE.search(transformed):
        rep.protected_span_integrity = False
        warn({"check": "placeholders", "detail": "unrestored placeholders remain"})

    orig_nums = sorted(n.strip(",") for n in NUMBER_RE.findall(original))
    out_nums = sorted(n.strip(",") for n in NUMBER_RE.findall(transformed))
    if orig_nums != out_nums:
        rep.numbers_preserved = False
        warn({"check": "numbers", "detail": f"{orig_nums} != {out_nums}"})

    orig_cites = sorted(CITATION_RE.findall(original))
    out_cites = sorted(CITATION_RE.findall(transformed))
    if orig_cites != out_cites:
        rep.citations_preserved = False
        warn({"check": "citations", "detail": "citation set changed"})

    if sorted(URL_RE.findall(original)) != sorted(URL_RE.findall(transformed)):
        rep.urls_preserved = False
        warn({"check": "urls", "detail": "URL set changed"})

    o_paras = len([p for p in original.split("\n\n") if p.strip()])
    t_paras = len([p for p in transformed.split("\n\n") if p.strip()])
    headings_ok = re.findall(r"^#{1,6}\s.*$", original, re.MULTILINE) == re.findall(
        r"^#{1,6}\s.*$", transformed, re.MULTILINE
    )
    if abs(o_paras - t_paras) > 1 or not headings_ok:
        rep.structure_preserved = False
        warn({"check": "structure", "detail": "paragraph or heading structure drifted"})
    # ponytail: code-block immutability enforced by span masking, not re-checked here

    rep.readability_before = flesch_reading_ease(original)
    rep.readability_after = flesch_reading_ease(transformed)

    if provider is not None and isinstance(provider, OllamaProvider):
        rep.semantic_similarity = semantic_similarity(provider, original, transformed)
        if rep.semantic_similarity is not None and rep.semantic_similarity < 0.75:
            warn({"check": "semantic_drift", "detail": f"similarity {rep.semantic_similarity}"})

    if len(words(transformed)) < len(words(original)) // 2:
        warn({"check": "length", "detail": "output under half the input length"})
    return rep
