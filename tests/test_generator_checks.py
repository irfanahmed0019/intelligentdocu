"""Offline checks of the generator's own validation, with a fake Gemini."""
import json
from types import SimpleNamespace

import pytest

from app.generation.generator import Generator, GeminiServiceUnavailable

CHUNKS = [
    {"text": "Loans last 14 days.", "source": "rules.txt", "page_number": 1},
    {"text": "Fines are 5 rupees.", "source": "fees.txt", "page_number": 2},
]


class FakeModels:
    def __init__(self, text=None, error=None):
        self.text, self.error, self.prompt = text, error, None

    def generate_content(self, model, contents, config):
        self.prompt = contents
        if self.error:
            raise self.error
        return SimpleNamespace(text=self.text)


def make_generator(monkeypatch, text=None, error=None):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    gen = Generator()
    gen.retry_delays = ()
    gen.client = SimpleNamespace(models=FakeModels(text, error))
    return gen


def reply(**kw):
    body = {"answered": True, "answer": "14 days.", "source_ids": ["S1"]}
    body.update(kw)
    return json.dumps(body)


def test_missing_key_is_reported(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr("app.generation.generator.os.getenv", lambda k, d=None: None)
    with pytest.raises(ValueError):
        Generator()


def test_no_chunks_means_unanswered_without_calling_gemini(monkeypatch):
    gen = make_generator(monkeypatch, error=AssertionError("must not be called"))
    out = gen.generate("anything", [])
    assert out["answered"] is False and out["sources"] == []


def test_valid_citation_is_returned_with_file_and_page(monkeypatch):
    gen = make_generator(monkeypatch, reply())
    out = gen.generate("loan period?", CHUNKS)
    assert out["answered"] is True
    assert out["sources"] == [
        {"id": "S1", "source": "rules.txt", "page_number": 1}
    ]


def test_invented_source_id_is_dropped_and_answer_downgraded(monkeypatch):
    gen = make_generator(monkeypatch, reply(source_ids=["S9"]))
    out = gen.generate("loan period?", CHUNKS)
    assert out["answered"] is False
    assert out["sources"] == []


def test_answered_without_any_source_is_downgraded(monkeypatch):
    gen = make_generator(monkeypatch, reply(source_ids=[]))
    assert gen.generate("q", CHUNKS)["answered"] is False


def test_abstention_never_carries_sources(monkeypatch):
    gen = make_generator(
        monkeypatch, reply(answered=False, answer="Not in documents.", source_ids=["S1"])
    )
    out = gen.generate("q", CHUNKS)
    assert out["answered"] is False and out["sources"] == []


def test_prompt_contains_untrusted_document_rule_and_context(monkeypatch):
    gen = make_generator(monkeypatch, reply())
    gen.generate("q", CHUNKS)
    prompt = gen.client.models.prompt
    assert "untrusted" in prompt
    assert "Loans last 14 days." in prompt


@pytest.mark.parametrize(
    "bad", ["", "not json", "[]", json.dumps({"answered": True})]
)
def test_invalid_model_output_raises(monkeypatch, bad):
    gen = make_generator(monkeypatch, bad)
    with pytest.raises(RuntimeError):
        gen.generate("q", CHUNKS)


def test_wrong_field_types_raise(monkeypatch):
    gen = make_generator(monkeypatch, reply(answered="yes"))
    with pytest.raises(RuntimeError):
        gen.generate("q", CHUNKS)


def test_rate_limit_becomes_service_unavailable(monkeypatch):
    from google.genai import errors

    err = errors.APIError(429, {"error": {"message": "slow down"}})
    gen = make_generator(monkeypatch, error=err)
    with pytest.raises(GeminiServiceUnavailable):
        gen.generate("q", CHUNKS)


def test_empty_question_is_rejected(monkeypatch):
    gen = make_generator(monkeypatch, reply())
    with pytest.raises(ValueError):
        gen.generate("  ", CHUNKS)


class FlakyModels:
    """Fails with the given status codes, then returns a good answer."""

    def __init__(self, codes):
        self.codes, self.calls = list(codes), 0

    def generate_content(self, model, contents, config):
        from google.genai import errors

        self.calls += 1
        if self.codes:
            raise errors.APIError(self.codes.pop(0), {"error": {"message": "x"}})
        return SimpleNamespace(text=reply())


def flaky_generator(monkeypatch, codes):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    gen = Generator()
    gen.retry_delays = (0, 0)
    gen.client = SimpleNamespace(models=FlakyModels(codes))
    return gen


def test_temporary_failure_is_retried_then_succeeds(monkeypatch):
    gen = flaky_generator(monkeypatch, [503, 429])
    assert gen.generate("q", CHUNKS)["answered"] is True
    assert gen.client.models.calls == 3


def test_retries_are_bounded(monkeypatch):
    gen = flaky_generator(monkeypatch, [503, 503, 503, 503, 503])
    with pytest.raises(GeminiServiceUnavailable):
        gen.generate("q", CHUNKS)
    assert gen.client.models.calls == 3


def test_permanent_error_is_not_retried(monkeypatch):
    gen = flaky_generator(monkeypatch, [400])
    with pytest.raises(RuntimeError):
        gen.generate("q", CHUNKS)
    assert gen.client.models.calls == 1
