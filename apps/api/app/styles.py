"""Style profiles: numeric features + interpretable summary. Stdlib only."""

from __future__ import annotations

import statistics

from .analyzer import (
    CONTRACTION,
    FIRST_PERSON,
    PASSIVE,
    flesch_reading_ease,
    split_sentences,
    words,
)

ASPECTS = ("sentence_rhythm", "formality", "vocabulary_complexity", "paragraph_density")


def extract_features(samples: list[str]) -> dict:
    text = "\n\n".join(samples)
    sents = split_sentences(text)
    ws = words(text)
    sent_lens = [len(words(s)) for s in sents] or [0]
    paras = [p for p in text.split("\n\n") if p.strip()]
    para_lens = [len(words(p)) for p in paras] or [0]
    lower = [w.lower() for w in ws]
    content = [w for w in lower if len(w) > 2]
    return {
        "mean_sentence_length": round(statistics.mean(sent_lens), 1),
        "stdev_sentence_length": round(statistics.stdev(sent_lens), 1) if len(sent_lens) > 1 else 0.0,
        "mean_paragraph_length": round(statistics.mean(para_lens), 1),
        "type_token_ratio": round(len(set(content)) / len(content), 3) if content else None,
        "contraction_rate": round(len(CONTRACTION.findall(text)) / len(ws), 3) if ws else 0.0,
        "first_person_rate": round(len(FIRST_PERSON.findall(text)) / len(ws), 3) if ws else 0.0,
        "passive_rate": round(len(PASSIVE.findall(text)) / len(ws), 4) if ws else 0.0,
        "question_rate": text.count("?") / max(1, len(sents)),
        "exclamation_rate": text.count("!") / max(1, len(sents)),
        "readability": flesch_reading_ease(text),
    }


def summarize(f: dict) -> str:
    lines = []
    sd = f["stdev_sentence_length"]
    if sd > 6:
        lines.append("Mixes short punchy sentences with long explanatory ones.")
    elif sd > 3:
        lines.append("Moderately varied sentence lengths.")
    else:
        lines.append("Uniform, even sentence rhythm.")
    if f["contraction_rate"] > 0.02:
        lines.append("Uses contractions freely.")
    elif f["contraction_rate"] > 0:
        lines.append("Occasional contractions.")
    else:
        lines.append("No contractions; formal register.")
    if f["first_person_rate"] > 0.015:
        lines.append("Writes in first person.")
    if f["passive_rate"] > 0.01:
        lines.append("Some passive voice.")
    else:
        lines.append("Prefers active voice.")
    if f["readability"] and f["readability"] > 60:
        lines.append("Plain, easy-to-read vocabulary.")
    elif f["readability"]:
        lines.append("Dense, complex vocabulary.")
    return " ".join(lines)


def _bucket(v: float | None, lo: float, hi: float) -> str:
    if v is None:
        return "n/a"
    if v < lo:
        return "lower"
    if v > hi:
        return "higher"
    return "similar"


def match_report(before: dict, after: dict) -> list[dict]:
    """Honest directional feedback, no invented percentage."""
    out = []
    pairs = [
        ("Sentence rhythm", "stdev_sentence_length", 3.0, 8.0),
        ("Formality (contractions)", "contraction_rate", 0.005, 0.03),
        ("Vocabulary complexity", "type_token_ratio", 0.25, 0.55),
        ("Paragraph density", "mean_paragraph_length", 40, 120),
    ]
    for label, key, lo, hi in pairs:
        b, a = before.get(key), after.get(key)
        ba = _bucket(b, lo, hi)
        aa = _bucket(a, lo, hi)
        verdict = (
            "matched" if aa == "similar" or aa == ba
            else f"drifted {aa} than your style"
        )
        out.append({"aspect": label, "verdict": verdict})
    out.append({"aspect": "Meaning preservation", "verdict": "see quality report"})
    return out


def profile_prompt_block(features: dict, summary: str) -> str:
    return (
        "<STYLE_PROFILE>\n"
        + summary
        + "\nNumeric targets:\n"
        + ", ".join(f"{k}={v}" for k, v in features.items())
        + "\n</STYLE_PROFILE>"
    )
