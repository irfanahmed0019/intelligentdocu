
from app.generation.conversation import ConversationMemory


def test_conversation_memory():

    memory = ConversationMemory(max_turns=3)

    memory.add_turn(
        "What are keyboard connectors?",
        "AT and PS/2 connectors."
    )

    memory.add_turn(
        "Which one is smaller?",
        "The PS/2 connector."
    )

    history = memory.get_history()

    assert len(history) == 2

    assert history[0]["question"] == (
        "What are keyboard connectors?"
    )

    assert history[1]["answer"] == (
        "The PS/2 connector."
    )

    print("Conversation memory test passed!")

    print("\nConversation history:")
    print(memory.format_history())


if __name__ == "__main__":
    test_conversation_memory()
