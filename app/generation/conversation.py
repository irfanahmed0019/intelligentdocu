import logging
from collections import deque

logger = logging.getLogger(__name__)


class ConversationMemory:
    """
    Maintain bounded conversation history.

    Stores previous user questions and assistant answers
    to support follow-up questions.
    """

    def __init__(self, max_turns: int = 5):

        if max_turns <= 0:
            raise ValueError("max_turns must be positive")

        self.max_turns = max_turns
        self.history = deque(maxlen=max_turns)

    def add_turn(
        self,
        question: str,
        answer: str,
    ) -> None:

        if not question or not question.strip():
            raise ValueError("Question cannot be empty")

        if not answer or not answer.strip():
            raise ValueError("Answer cannot be empty")

        self.history.append({
            "question": question.strip(),
            "answer": answer.strip(),
        })

        logger.info("Conversation turn added")

    def get_history(self) -> list[dict]:

        return list(self.history)

    def clear(self) -> None:

        self.history.clear()

        logger.info("Conversation history cleared")

    def format_history(self) -> str:

        if not self.history:
            return "No previous conversation."

        formatted = []

        for turn in self.history:

            formatted.append(
                f"User: {turn['question']}\n"
                f"Assistant: {turn['answer']}"
            )

        return "\n\n".join(formatted)
