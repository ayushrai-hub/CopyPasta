import pytest
from app.pipeline import _chunks, transform


def test_mock_echo_preserves_everything(mock_provider, sample_text):
    out = transform(sample_text, mode="professional", provider=mock_provider)
    assert out["quality"]["numbers_preserved"]
    assert out["quality"]["citations_preserved"]
    assert "complete" in out["stages"]
    assert "{{" not in out["transformed"]


def test_repair_pass_runs_on_bad_output(mock_provider, sample_text):
    # first response drops a number, second (repair) returns the doc intact
    calls = {"n": 0}
    real_generate = mock_provider.generate

    def flaky(system, prompt, *, temperature=0.7):
        calls["n"] += 1
        if calls["n"] == 1:
            body = prompt.split("<DOCUMENT_CONTENT>")[1].rsplit("</DOCUMENT_CONTENT>", 1)[0]
            return body.replace("{{NUMBER_1}}", "seventeen percent", 1).strip()
        return real_generate(system, prompt, temperature=temperature)

    mock_provider.generate = flaky  # type: ignore[method-assign]
    out = transform(sample_text, mode="natural", provider=mock_provider)
    assert calls["n"] >= 2
    assert "repairing" in out["stages"] or out["quality"]["passed"]


def test_my_style_requires_profile(mock_provider):

    with pytest.raises(ValueError):
        transform("Some text here.", mode="my_style", provider=mock_provider,
                  style_profile_id=99999)


def test_chunking():
    paras = [f"P{i} " + "word " * 50 for i in range(20)]
    text = "\n\n".join(paras)
    chunks = _chunks(text, 600)
    assert all(len(c) <= 700 for c in chunks)
    assert "\n\n".join(chunks) == text


def test_history_persisted_and_deletable(mock_provider, sample_text, tmp_path, monkeypatch):
    from app import db

    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "t.db"))
    db.init_db()
    tid = db.save_transformation(sample_text, sample_text, "natural", "mock",
                                 {"warnings": []}, "1", "1")
    assert db.get_transformation(tid)["mode"] == "natural"
    assert db.list_history()[0]["id"] == tid
    assert db.delete_transformation(tid)
    assert db.get_transformation(tid) is None
