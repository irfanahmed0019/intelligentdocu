
import json
from pathlib import Path

from app.retrieval.vector_store import VectorStore
from app.retrieval.bm25_retriever import BM25Retriever


BASE_DIR = Path(__file__).resolve().parent.parent

QUERY_FILE = BASE_DIR / "evaluation" / "queries.json"
INDEX_PATH = BASE_DIR / "data" / "index"
OUTPUT_FILE = BASE_DIR / "evaluation" / "bm25_results.json"

TOP_K = 5


def evaluate():

    queries = json.loads(
        QUERY_FILE.read_text(encoding="utf-8")
    )

    print("Loading document chunks...")

    vector_store = VectorStore.load(str(INDEX_PATH))

    bm25 = BM25Retriever(vector_store.chunks)

    hits = 0
    reciprocal_ranks = []
    results = []

    answerable_queries = [
        item for item in queries if item["answerable"]
    ]

    for item in queries:

        question = item["question"]

        retrieved = bm25.retrieve(
            query=question,
            top_k=TOP_K,
        )

        expected_source = item.get("expected_source")
        expected_page = item.get("expected_page")

        relevant_rank = None

        for rank, chunk in enumerate(retrieved, start=1):

            if (
                item["answerable"]
                and chunk["source"] == expected_source
                and chunk["page_number"] == expected_page
            ):
                relevant_rank = rank
                break

        if item["answerable"]:

            reciprocal_rank = (
                1 / relevant_rank
                if relevant_rank is not None
                else 0.0
            )

            if relevant_rank is not None:
                hits += 1

            reciprocal_ranks.append(reciprocal_rank)

        else:
            reciprocal_rank = None

        results.append({
            "id": item["id"],
            "question": question,
            "answerable": item["answerable"],
            "relevant_rank": relevant_rank,
            "hit_at_5": (
                relevant_rank is not None
                if item["answerable"]
                else None
            ),
            "reciprocal_rank": reciprocal_rank,
            "retrieved": [
                {
                    "source": chunk["source"],
                    "page_number": chunk["page_number"],
                    "score": chunk["score"],
                }
                for chunk in retrieved
            ],
        })

        print("\n" + "=" * 60)
        print("Question:", question)

        for rank, chunk in enumerate(retrieved, start=1):
            print(
                f"Rank {rank}: {chunk['source']} | "
                f"Page {chunk['page_number']} | "
                f"Score {chunk['score']:.4f}"
            )

        print("Relevant rank:", relevant_rank)

    count = len(answerable_queries)

    hit_at_5 = hits / count if count else 0.0
    mrr_at_5 = (
        sum(reciprocal_ranks) / count
        if count else 0.0
    )

    report = {
        "retriever": "BM25",
        "total_queries": len(queries),
        "answerable_queries": count,
        "unanswerable_queries": len(queries) - count,
        "top_k": TOP_K,
        "hit_at_5": round(hit_at_5, 4),
        "mrr_at_5": round(mrr_at_5, 4),
        "results": results,
    }

    OUTPUT_FILE.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8",
    )

    print("\n========== BM25 EVALUATION ==========")
    print(f"Hit@5: {hit_at_5:.4f}")
    print(f"MRR@5: {mrr_at_5:.4f}")
    print("Saved:", OUTPUT_FILE)


if __name__ == "__main__":
    evaluate()
