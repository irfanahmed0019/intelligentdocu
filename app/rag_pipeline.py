   
import logging

from app.retrieval.embedder import Embedder
from app.retrieval.vector_store import VectorStore
from app.retrieval.retriever import Retriever

from app.generation.generator import Generator
from app.generation.conversation import ConversationMemory
from app.generation.query_rewriter import QueryRewriter


logger = logging.getLogger(__name__)


class RAGPipeline:
    """
    Orchestrate conversational retrieval-augmented generation.

    Components:
        - Voyage AI embeddings
        - FAISS vector retrieval
        - Gemini answer generation
        - Conversation memory
        - Follow-up query rewriting
    """

    def __init__(
        self,
        index_path: str = "data/index",
        top_k: int = 5,
        max_turns: int = 5,
    ):
        if top_k <= 0:
            raise ValueError("top_k must be positive")

        if max_turns <= 0:
            raise ValueError("max_turns must be positive")

        self.embedder = Embedder()

        # A fresh checkout has no index yet: start empty and let
        # uploads build it.
        try:
            self.vector_store = VectorStore.load(index_path)
        except FileNotFoundError:
            logger.warning(
                "No index found at %s. Starting with an empty index.",
                index_path,
            )
            self.vector_store = VectorStore()

        self.retriever = Retriever(
            embedder=self.embedder,
            vector_store=self.vector_store,
        )

        self.generator = Generator()

        self.query_rewriter = QueryRewriter()

        # Default memory for standalone usage and tests.
        self.memory = ConversationMemory(
            max_turns=max_turns
        )

        self.max_turns = max_turns
        self.top_k = top_k

        logger.info(
            "RAG pipeline initialized | Vectors: %d | Top K: %d",
            self.vector_store.size,
            self.top_k,
        )

    def ask(
        self,
        question: str,
        memory: ConversationMemory | None = None,
    ) -> dict:
        """
        Answer a question using retrieved document context.

        An optional memory object allows the API to maintain
        independent conversation histories for each session.
        """

        if not isinstance(question, str) or not question.strip():
            raise ValueError("Question cannot be empty")

        # Use session memory or the default pipeline memory.
        active_memory = (
            memory if memory is not None else self.memory
        )

        # 1. Read conversation history.
        history = active_memory.format_history()

        # 2. Rewrite follow-up questions.
        try:
            search_query = self.query_rewriter.rewrite(
                query=question,
                conversation_history=history,
            )

        except Exception:
            # A failed rewrite should not stop the answer: search with
            # the user's own words instead.
            logger.warning(
                "Query rewriting failed. Using the original question.",
                exc_info=True,
            )
            search_query = question.strip()

        if not search_query or not search_query.strip():
            search_query = question.strip()

        logger.info(
            "Original question: %s | Retrieval query: %s",
            question,
            search_query,
        )

        # 3. Retrieve relevant document chunks.
        retrieved_chunks = self.retriever.retrieve(
            query=search_query,
            top_k=self.top_k,
        )

        # 4. Generate an evidence-grounded answer.
        response = self.generator.generate(
            query=search_query,
            retrieved_chunks=retrieved_chunks,
        )

        if not isinstance(response, dict):
            raise RuntimeError(
                "Generator returned an invalid response"
            )

        if "answer" not in response:
            raise RuntimeError(
                "Generator response is missing the answer field"
            )

        # 5. Save this interaction in the correct conversation.
        active_memory.add_turn(
            question=question,
            answer=response["answer"],
        )

        # 6. Return the complete response.
        return {
            **response,
            "original_question": question,
            "retrieval_query": search_query,
        }
