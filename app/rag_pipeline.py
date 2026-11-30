import logging

from app.retrieval.embedder import Embedder
from app.retrieval.vector_store import VectorStore
from app.retrieval.retriever import Retriever
from app.generation.generator import Generator
from app.generation.conversation import ConversationMemory
from app.generation.query_rewriter import QueryRewriter

logger = logging.getLogger(__name__)


class RAGPipeline:
    """The full ask flow: rewrite follow-up, retrieve, then answer.

    Steps for one question:
    1. Rewrite the question against the conversation history, so
       follow-ups become standalone search queries.
    2. Embed the query (Voyage) and fetch the closest chunks (FAISS).
    3. Generate an answer (Gemini) restricted to those chunks.
    4. Store the turn in the session's conversation memory.
    """

    def __init__(self, index_path: str = "data/index", top_k: int = 5, max_turns: int = 5,
                 embedder=None, generator=None, query_rewriter=None):
        if top_k <= 0:
            raise ValueError("top_k must be positive")
        if max_turns <= 0:
            raise ValueError("max_turns must be positive")

        # Voyage embeddings (a fake can be passed in for tests)
        self.embedder = embedder or Embedder()

        # A fresh checkout has no index yet: start empty and let
        # uploads build it.
        try:
            self.vector_store = VectorStore.load(index_path)
        except FileNotFoundError:
            logger.warning("No index found at %s. Starting with an empty index.", index_path)
            self.vector_store = VectorStore()

        # retriever joins Voyage and FAISS
        self.retriever = Retriever(embedder=self.embedder, vector_store=self.vector_store)
        # Gemini writes the final answer
        self.generator = generator or Generator()
        # turns follow-ups into standalone questions
        self.query_rewriter = query_rewriter or QueryRewriter()

        # Default memory for standalone usage and tests; the API passes
        # one memory per session instead.
        self.memory = ConversationMemory(max_turns=max_turns)
        self.max_turns = max_turns
        self.top_k = top_k
        logger.info("RAG pipeline initialized | Vectors: %d | Top K: %d", self.vector_store.size, self.top_k)

    def ask(self, question: str, memory: ConversationMemory | None = None) -> dict:
        if not isinstance(question, str) or not question.strip():
            raise ValueError("Question cannot be empty")

        active_memory = memory if memory is not None else self.memory
        # recent turns as plain text
        history = active_memory.format_history()

        # step 1: rewrite the question
        search_query = self.query_rewriter.rewrite(query=question, conversation_history=history)
        if not search_query or not search_query.strip():
            search_query = question.strip()
        logger.info("Original question: %s | Retrieval query: %s", question, search_query)

        # step 2: fetch the closest chunks
        retrieved_chunks = self.retriever.retrieve(query=search_query, top_k=self.top_k)
        # step 3: answer only from those chunks
        response = self.generator.generate(query=search_query, retrieved_chunks=retrieved_chunks)

        if not isinstance(response, dict):
            raise RuntimeError("Generator returned an invalid response")
        if "answer" not in response:
            raise RuntimeError("Generator response is missing the answer field")

        # step 4: remember this turn for the next follow-up
        active_memory.add_turn(question=question, answer=response["answer"])
        return {**response, "original_question": question, "retrieval_query": search_query}
