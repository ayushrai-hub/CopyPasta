from app.analyzer import analyze, flesch_reading_ease, split_sentences
from app.quality import check


def test_analyzer_counts(sample_text):
    a = analyze(sample_text)
    assert a["word_count"] > 30
    assert a["paragraph_count"] >= 3
    assert a["has_markdown_headings"]
    assert a["has_code_blocks"]
    assert 0 < a["readability"] < 120


def test_flesch_none_on_empty():
    assert flesch_reading_ease("") is None
    assert split_sentences("") == []


def test_quality_passes_identical_text(sample_text):
    rep = check(sample_text, sample_text)
    assert rep.passed
    assert rep.numbers_preserved and rep.citations_preserved and rep.urls_preserved


def test_number_swap_fails(sample_text):
    tampered = sample_text.replace("17.4", "71.4")
    rep = check(sample_text, tampered)
    assert not rep.numbers_preserved
    assert any(w["check"] == "numbers" for w in rep.warnings)


def test_dropped_citation_fails(sample_text):
    tampered = sample_text.replace("[12]", "")
    rep = check(sample_text, tampered)
    assert not rep.citations_preserved


def test_leftover_placeholder_flagged(sample_text):
    rep = check(sample_text, sample_text + " stray {{NUMBER_9}} token")
    assert not rep.protected_span_integrity


def test_heading_loss_flagged(sample_text):
    rep = check(sample_text, sample_text.replace("## Results", ""))
    assert not rep.structure_preserved


def test_semantic_similarity_null_without_ollama(sample_text):
    from app.provider import MockProvider

    rep = check(sample_text, sample_text, provider=MockProvider())
    assert rep.semantic_similarity is None
