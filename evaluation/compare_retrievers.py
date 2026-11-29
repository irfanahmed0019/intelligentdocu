"""Evaluate BM25 retrieval. Needs no API key: it chunks the documents directly.

Usage (from the project root):
    python -m evaluation.compare_retrievers [document_folder]

The default folder is sample_docs. Results go to evaluation/bm25_results.json.
"""

import json
import sys
from pathlib import Path

from app.ingestion.build_chunks import build_chunks
from app.retrieval.bm25_retriever import BM25Retriever

BASE_DIR = Path(__file__).resolve().parent.parent
QUERY_FILE = BASE_DIR / "evaluation" / "queries.json"
OUTPUT_FILE = BASE_DIR / "evaluation" / "bm25_results.json"
TOP_K = 5


def evaluate(document_dir: Path):
    queries = json.loads(QUERY_FILE.read_text(encoding="utf-8"))
    chunks = build_chunks(document_dir)
    bm25 = BM25Retriever(chunks)

    answerable = [q for q in queries if q["answerable"]]
    hits = 0
    reciprocal_ranks = []
    results = []

    for item in queries:
        retrieved = bm25.retrieve(item["question"], top_k=TOP_K)
        accepted = {(item["expected_source"], item["expected_page"])} | {
            (a["source"], a["page"]) for a in item.get("also_accept", [])
        }

        rank = None
        if item["answerable"]:
            for position, chunk in enumerate(retrieved, start=1):
                if (chunk["source"], chunk["page_number"]) in accepted:
                    rank = position
                    break
            reciprocal_ranks.append(1 / rank if rank else 0.0)
            hits += rank is not None

        results.append({
            "id": item["id"],
            "question": item["question"],
            "answerable": item["answerable"],
            "relevant_rank": rank,
            "hit_at_5": (rank is not None) if item["answerable"] else None,
            "reciprocal_rank": (1 / rank if rank else 0.0) if item["answerable"] else None,
            "top_score": retrieved[0]["score"] if retrieved else None,
            "retrieved": [
                {"source": c["source"], "page_number": c["page_number"], "score": c["score"]}
                for c in retrieved
            ],
        })

    count = len(answerable)
    report = {
        "retriever": "BM25",
        "document_folder": str(document_dir.name),
        "total_chunks": len(chunks),
        "total_queries": len(queries),
        "answerable_queries": count,
        "unanswerable_queries": len(queries) - count,
        "top_k": TOP_K,
        "hit_at_5": round(hits / count, 4),
        "mrr_at_5": round(sum(reciprocal_ranks) / count, 4),
        "results": results,
    }
    OUTPUT_FILE.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"BM25 | chunks {len(chunks)} | Hit@5 {report['hit_at_5']} | MRR@5 {report['mrr_at_5']}")
    for r in results:
        if r["answerable"] and r["relevant_rank"] != 1:
            print("  not rank 1:", r["id"], r["question"], "rank", r["relevant_rank"])
    return report


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else BASE_DIR / "sample_docs"
    evaluate(folder)
