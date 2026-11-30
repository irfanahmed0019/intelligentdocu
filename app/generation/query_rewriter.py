import logging
import os

from dotenv import load_dotenv
from google import genai

logger = logging.getLogger(__name__)

load_dotenv()


class QueryRewriter:
    """Turn a follow-up question into a standalone search query.

    Follow-ups like "and the warranty?" mean nothing to a vector search
    on their own, so the LLM first rewrites them using the conversation
    history ("How long is the solar panel warranty?"). If rewriting
    fails for any reason we fall back to the original question, so a
    rewriter problem can never break asking.
    """

    def __init__(self, model="gemini-3.5-flash-lite", client=None):
        if client is None:
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key:
                raise ValueError("GEMINI_API_KEY not found")
            client = genai.Client(api_key=api_key)
        self.client = client
        self.model = model

    def rewrite(self, query: str, conversation_history: str) -> str:
        if not query or not query.strip():
            raise ValueError("Query cannot be empty")
        if not conversation_history.strip() or conversation_history == "No previous conversation.":
            return query.strip()

        prompt = f"""
You rewrite conversational questions into standalone
search queries for a document retrieval system.

Rules:
1. Preserve the user's original intent.
2. Resolve references using conversation history.
3. Do not answer the question.
4. Do not introduce unsupported information.
5. Return only the rewritten question.

CONVERSATION HISTORY:
{conversation_history}

CURRENT QUESTION:
{query}

STANDALONE SEARCH QUERY:
"""
        try:
            response = self.client.models.generate_content(model=self.model, contents=prompt)
        except Exception:
            logger.warning("Query rewriting failed; using the original question", exc_info=True)
            return query.strip()

        if not response.text:
            logger.warning("Query rewriting returned empty text")
            return query.strip()

        logger.info("Follow-up query rewritten")
        return response.text.strip()
