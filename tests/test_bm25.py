
from app.ingestion.chunker import DocumentChunk
from app.retrieval.bm25_retriever import BM25Retriever


def test_bm25_retrieval():

    chunks = [
        DocumentChunk(
            text="The AT keyboard connector has five sockets.",
            source="keyboard.pdf",
            page_number=5,
            chunk_id=0,
            file_type="pdf",
        ),
        DocumentChunk(
            text="The PS/2 connector is smaller than the AT connector.",
            source="keyboard.pdf",
            page_number=5,
            chunk_id=1,
            file_type="pdf",
        ),
        DocumentChunk(
            text="A computer monitor displays visual output.",
            source="computer.pdf",
            page_number=2,
            chunk_id=2,
            file_type="pdf",
        ),
    ]

    retriever = BM25Retriever(chunks)

    results = retriever.retrieve(
        query="How many sockets does the AT connector have?",
        top_k=2,
    )

    assert results
    assert results[0]["chunk_id"] == 0

    print("BM25 retrieval test passed!")
    print(results[0])


if __name__ == "__main__":
    test_bm25_retrieval()
