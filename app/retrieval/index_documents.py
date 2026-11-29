from pathlib import Path
import sys
import time

from app.ingestion.loader import load_document
from app.ingestion.chunker import chunk_document
from app.retrieval.embedder import Embedder
from app.retrieval.vector_store import VectorStore


DOCUMENT_DIR = Path("data/documents")
INDEX_DIR = Path("data/index")

# Conservative settings for the free trial.
BATCH_SIZE = 5
REQUEST_DELAY = 21


def build_index(document_dir: Path = DOCUMENT_DIR):

    embedder = Embedder()
    vector_store = VectorStore(dimension=1024)

    all_chunks = []

    # Load and chunk supported documents.
    for file_path in sorted(document_dir.iterdir()):

        if file_path.suffix.lower() not in {".pdf", ".txt"}:
            continue

        print(f"Processing: {file_path.name}")

        documents = load_document(file_path)

        for document in documents:

            chunks = chunk_document(
                document,
                chunk_size=500,
                overlap=100,
            )

            all_chunks.extend(chunks)

    if not all_chunks:
        raise ValueError("No document chunks found")

    print(f"\nTotal chunks: {len(all_chunks)}")

    # Generate embeddings in small batches.
    for start in range(0, len(all_chunks), BATCH_SIZE):

        batch = all_chunks[start:start + BATCH_SIZE]

        if start > 0:
            print(f"Waiting {REQUEST_DELAY} seconds...")
            time.sleep(REQUEST_DELAY)

        texts = [chunk.text for chunk in batch]

        print(
            f"Embedding chunks "
            f"{start + 1}-{start + len(batch)}"
            f"/{len(all_chunks)}"
        )

        embeddings = embedder.embed_documents(texts)

        vector_store.add(
            embeddings=embeddings,
            chunks=batch,
        )

        print(f"Progress: {vector_store.size}/{len(all_chunks)}")

    # Save only after every batch succeeds.
    vector_store.save(INDEX_DIR)

    print("\nIndex successfully built!")
    print("Vectors stored:", vector_store.size)


if __name__ == "__main__":
    # Optional argument: folder to index, e.g. sample_docs
    build_index(Path(sys.argv[1]) if len(sys.argv) > 1 else DOCUMENT_DIR)
