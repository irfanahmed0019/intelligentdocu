import json
import logging
import random
import time
from pathlib import Path

import voyageai

from app.retrieval.embedder import Embedder
from app.retrieval.vector_store import VectorStore
from app.retrieval.retriever import Retriever


# ==================================================
# CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent

QUERY_FILE = BASE_DIR / "evaluation" / "queries.json"
INDEX_PATH = BASE_DIR / "data" / "index"
OUTPUT_FILE = BASE_DIR / "evaluation" / "retrieval_results.json"

TOP_K = 5

# Free-tier request pacing
REQUEST_INTERVAL = 22

# Retry configuration
MAX_RETRIES = 5
INITIAL_BACKOFF = 10
MAX_BACKOFF = 90

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


# ==================================================
# RETRIEVAL WITH RATE-LIMIT HANDLING
# ==================================================

def retrieve_with_retry(retriever, question):

    for attempt in range(MAX_RETRIES + 1):

        try:
            return retriever.retrieve(
                query=question,
                top_k=TOP_K,
            )

        except voyageai.error.RateLimitError:

            if attempt >= MAX_RETRIES:
                logger.exception(
                    "Rate limit retries exhausted for: %s",
                    question,
                )
                raise

            delay = min(
                INITIAL_BACKOFF * (2 ** attempt),
                MAX_BACKOFF,
            )

            delay += random.uniform(0, 3)

            logger.warning(
                "Voyage rate limit reached. "
                "Retry %d/%d in %.1f seconds.",
                attempt + 1,
                MAX_RETRIES,
                delay,
            )

            time.sleep(delay)

    raise RuntimeError(
        f"Retrieval failed after {MAX_RETRIES + 1} attempts"
    )


# ==================================================
# SAVE EVALUATION REPORT
# ==================================================

def save_report(
    queries,
    results,
    hits,
    reciprocal_ranks,
    answerable_count,
    unanswerable_count,
    failed_query=None,
):

    evaluated_answerable = len(reciprocal_ranks)

    # Metrics are calculated only from completed answerable queries.
    hit_at_5 = (
        hits / evaluated_answerable
        if evaluated_answerable else 0.0
    )

    mrr_at_5 = (
        sum(reciprocal_ranks) / evaluated_answerable
        if evaluated_answerable else 0.0
    )

    report = {
        "total_queries": len(queries),
        "completed_queries": len(results),
        "answerable_queries": answerable_count,
        "unanswerable_queries": unanswerable_count,
        "evaluated_answerable_queries": evaluated_answerable,
        "top_k": TOP_K,
        "hit_at_5": round(hit_at_5, 4),
        "mrr_at_5": round(mrr_at_5, 4),
        "evaluation_complete": len(results) == len(queries),
        "failed_query_id": failed_query,
        "results": results,
    }

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_FILE.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8",
    )

    print("\n" + "=" * 70)
    print("CURRENT EVALUATION SUMMARY")
    print("=" * 70)

    print(f"Completed queries: {len(results)}/{len(queries)}")
    print(f"Answerable queries: {answerable_count}")
    print(f"Unanswerable queries: {unanswerable_count}")
    print(f"Evaluated answerable queries: {evaluated_answerable}")
    print(f"Hit@5: {hit_at_5:.4f}")
    print(f"MRR@5: {mrr_at_5:.4f}")

    if failed_query is not None:
        print(f"Failed query ID: {failed_query}")

    print(f"\nReport saved: {OUTPUT_FILE}")


# ==================================================
# MAIN EVALUATION
# ==================================================

def evaluate():

    # Validate input files.
    if not QUERY_FILE.is_file():
        raise FileNotFoundError(
            f"Evaluation queries not found: {QUERY_FILE}"
        )

    if not INDEX_PATH.exists():
        raise FileNotFoundError(
            f"FAISS index not found: {INDEX_PATH}"
        )

    # Load evaluation queries.
    with open(QUERY_FILE, "r", encoding="utf-8") as file:
        queries = json.load(file)

    if not isinstance(queries, list) or not queries:
        raise ValueError("No valid evaluation queries found.")

    required_fields = {
        "id",
        "question",
        "expected_source",
        "expected_page",
        "answerable",
    }

    for item in queries:
        missing = required_fields - item.keys()

        if missing:
            raise ValueError(
                f"Query {item.get('id', 'unknown')} "
                f"is missing fields: {missing}"
            )

    logger.info("Loading FAISS index...")

    embedder = Embedder()

    vector_store = VectorStore.load(str(INDEX_PATH))

    retriever = Retriever(
        embedder=embedder,
        vector_store=vector_store,
    )

    # One batched request for all query embeddings (free-tier friendly).
    embedder.prefetch_queries([item["question"] for item in queries])

    results = []
    hits = 0
    reciprocal_ranks = []

    answerable_count = sum(
        1 for item in queries if item["answerable"]
    )

    unanswerable_count = len(queries) - answerable_count

    logger.info(
        "Starting evaluation: %d queries | Top K: %d",
        len(queries),
        TOP_K,
    )

    # --------------------------------------------------
    # PROCESS EACH QUERY
    # --------------------------------------------------

    for index, item in enumerate(queries):

        question = item["question"]
        expected_source = item["expected_source"]
        expected_page = item["expected_page"]
        answerable = item["answerable"]

        # Some questions are legitimately answered by more than one
        # page (for example two editions of the same policy).
        accepted = {(expected_source, expected_page)} | {
            (alt["source"], alt["page"])
            for alt in item.get("also_accept", [])
        }

        print("\n" + "=" * 70)
        print(
            f"QUERY {index + 1}/{len(queries)}: {question}"
        )
        print("=" * 70)

        # Respect free-tier request limits.
        if index > 0 and not embedder.has_cached_query(question):
            logger.info(
                "Waiting %d seconds before next query...",
                REQUEST_INTERVAL,
            )
            time.sleep(REQUEST_INTERVAL)

        try:
            retrieved = retrieve_with_retry(
                retriever,
                question,
            )

        except Exception as exc:

            logger.error(
                "Evaluation stopped at query %s: %s",
                item["id"],
                exc,
            )

            # Save partial results before stopping.
            save_report(
                queries,
                results,
                hits,
                reciprocal_ranks,
                answerable_count,
                unanswerable_count,
                failed_query=item["id"],
            )

            raise RuntimeError(
                f"Evaluation failed at query {item['id']}. "
                "Partial results have been saved."
            ) from exc

        first_relevant_rank = None

        # --------------------------------------------------
        # CHECK RETRIEVED RESULTS
        # --------------------------------------------------

        for rank, chunk in enumerate(retrieved, start=1):

            is_relevant = (
                answerable
                and (chunk["source"], chunk["page_number"])
                in accepted
            )

            if is_relevant and first_relevant_rank is None:
                first_relevant_rank = rank

            print(
                f"Rank {rank}: "
                f"{chunk['source']} | "
                f"Page {chunk['page_number']} | "
                f"Score {chunk['score']:.4f}"
            )

        # --------------------------------------------------
        # CALCULATE METRICS
        # --------------------------------------------------

        if answerable:

            hit = first_relevant_rank is not None

            if hit:
                hits += 1
                reciprocal_rank = 1 / first_relevant_rank
            else:
                reciprocal_rank = 0.0

            reciprocal_ranks.append(reciprocal_rank)

        else:
            hit = None
            reciprocal_rank = None

        # --------------------------------------------------
        # STORE QUERY RESULTS
        # --------------------------------------------------

        query_result = {
            "id": item["id"],
            "question": question,
            "answerable": answerable,
            "expected_source": expected_source,
            "expected_page": expected_page,
            "also_accept": item.get("also_accept", []),
            "first_relevant_rank": first_relevant_rank,
            "hit_at_5": hit,
            "reciprocal_rank": reciprocal_rank,
            "retrieved": [
                {
                    "source": chunk["source"],
                    "page_number": chunk["page_number"],
                    "score": chunk["score"],
                }
                for chunk in retrieved
            ],
        }

        results.append(query_result)

        print(f"\nAnswerable: {answerable}")
        print(f"Hit@5: {hit}")
        print(f"Reciprocal Rank: {reciprocal_rank}")

        # Save progress after every successful query.
        save_report(
            queries,
            results,
            hits,
            reciprocal_ranks,
            answerable_count,
            unanswerable_count,
        )


# ==================================================
# ENTRY POINT
# ==================================================

if __name__ == "__main__":

    try:
        evaluate()

    except KeyboardInterrupt:
        print("\nEvaluation interrupted by user.")

    except Exception:
        logger.exception("Evaluation failed.")
        raise
