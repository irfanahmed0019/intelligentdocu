import pytest

from app.generation.conversation import ConversationMemory
from app.generation.query_rewriter import QueryRewriter

from tests.conftest import FakeGeminiClient


def test_memory_keeps_only_recent_turns():
    memory = ConversationMemory(max_turns=2)
    for i in range(3):
        memory.add_turn(f"q{i}", f"a{i}")
    assert [t["question"] for t in memory.get_history()] == ["q1", "q2"]


def test_memory_clear_and_format():
    memory = ConversationMemory()
    assert memory.format_history() == "No previous conversation."
    memory.add_turn("Hi", "Hello")
    assert "User: Hi" in memory.format_history()
    memory.clear()
    assert memory.get_history() == []


def test_memory_rejects_empty_values():
    memory = ConversationMemory()
    with pytest.raises(ValueError):
        memory.add_turn("", "a")
    with pytest.raises(ValueError):
        memory.add_turn("q", " ")


def test_rewriter_skips_model_without_history():
    client = FakeGeminiClient([])
    rewriter = QueryRewriter(client=client)
    assert rewriter.rewrite("What is solar power?", "No previous conversation.") == "What is solar power?"
    assert client.calls == 0


def test_rewriter_uses_history_and_model_output():
    client = FakeGeminiClient(["solar panel warranty length"])
    rewriter = QueryRewriter(client=client)
    out = rewriter.rewrite("How long is it?", "User: solar panels?\n\nAssistant: ...")
    assert out == "solar panel warranty length"


def test_rewriter_falls_back_to_original_question_on_error():
    client = FakeGeminiClient([RuntimeError("boom")])
    rewriter = QueryRewriter(client=client)
    assert rewriter.rewrite("How long is it?", "User: x\n\nAssistant: y") == "How long is it?"
