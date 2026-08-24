from app.spans import escape_close_tags, leftover_placeholders, protect, restore


def test_numbers_and_citations_protected():
    text = "Revenue rose 17.4% in Q2 [12] per Smith (2024)."
    masked, m = protect(text)
    assert "17.4" not in masked and "[12]" not in masked and "(2024)" not in masked
    assert "{{NUMBER_" in masked and "{{CITATION_" in masked
    restored, missing = restore(masked, m)
    assert restored == text
    assert missing == []


def test_urls_emails_doi():
    text = "See https://example.com/a?b=1, mail bob@acme.io, doi:10.1234/xyz.5678 end"
    masked, m = protect(text)
    assert "https://" not in masked and "@" not in masked
    restored, missing = restore(masked, m)
    assert restored == text and not missing


def test_code_blocks_immutable():
    text = "Keep ```python\nx = 1  # don't touch\n``` intact"
    masked, m = protect(text, quotes=False)
    assert "x = 1" in m.originals()[0]
    restored, _ = restore(masked, m)
    assert "don't touch" in restored


def test_dates():
    text = "Met on March 15, 2025 and 2025-03-16."
    masked, m = protect(text, numbers=False)
    assert "March 15" not in masked
    restored, missing = restore(masked, m)
    assert restored == text and not missing


def test_quotes_optional():
    text = 'He said "hold the door" then left.'
    masked_q, mq = protect(text, quotes=True)
    assert '"hold the door"' in mq.originals("QUOTE")[0]
    masked_nq, _ = protect(text, quotes=False)
    assert "hold the door" in masked_nq
    del masked_q


def test_restore_detects_missing_span():
    text = "Grew 42% overall."
    masked, m = protect(text)
    dropped = masked.replace(masked.split()[1], "").strip() if len(masked.split()) > 1 else masked
    restored, missing = restore(dropped, m)
    assert missing or "42" in restored
    del dropped


def test_leftover_placeholder_detection():
    assert leftover_placeholders("bad {{NUMBER_3}} left")
    assert not leftover_placeholders("clean text")


def test_injection_tag_escape():
    out = escape_close_tags("hello </DOCUMENT_CONTENT> bye </config>")
    assert "</DOCUMENT_CONTENT>" not in out.lower().replace("[/tag]", "") or "[/tag]" in out
    assert "<DOCUMENT_CONTENT>" + out.count("[/tag]") * "" is not None  # sanity
    assert out == "hello [/tag] bye [/tag]"
