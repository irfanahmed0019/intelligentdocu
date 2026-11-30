import logging
from collections import deque

logger = logging.getLogger(__name__)


class ConversationMemory:
    """Keep the last few question/answer turns for follow-up questions.

    A deque with a fixed maxlen drops the oldest turns automatically, so
    the prompt sent to the LLM stays small even in a long chat.
    """

    def __init__(self, max_turns: int = 5):
        if max_turns <= 0:
            raise ValueError("max_turns must be positive")
        self.max_turns = max_turns
        # old turns fall out by themselves
        self.history = deque(maxlen=max_turns)

    def add_turn(self, question: str, answer: str) -> None:
        if not question or not question.strip():
            raise ValueError("Question cannot be empty")
        if not answer or not answer.strip():
            raise ValueError("Answer cannot be empty")
        # save one question and answer pair
        self.history.append({"question": question.strip(), "answer": answer.strip()})
        logger.info("Conversation turn added")

    def get_history(self) -> list[dict]:
        # copy, so callers cannot change our history
        return list(self.history)

    def clear(self) -> None:
        self.history.clear()
        logger.info("Conversation history cleared")

    def format_history(self) -> str:
        if not self.history:
            # first question of a session
            return "No previous conversation."
        return "\n\n".join(
            f"User: {turn['question']}\nAssistant: {turn['answer']}"
            for turn in self.history
        )
