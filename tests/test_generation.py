from app.retrieval.embedder import Embedder
from app.retrieval.vector_store import VectorStore
from app.retrieval.retriever import Retriever
from app.generation.generator import Generator


def main():

    store = VectorStore.load("data/index")
    embedder = Embedder()

    retriever = Retriever(
        embedder=embedder,
        vector_store=store,
    )

    generator = Generator()

    query = "who invented the keyboard?"

    print("QUESTION:", query)

    results = retriever.retrieve(
        query=query,
        top_k=5,
    )

    response = generator.generate(
        query=query,
        retrieved_chunks=results,
    )

    print("\nANSWER:")
    print(response["answer"])

    print("\nANSWERED:", response["answered"])

    print("\nCITED SOURCES:")

    for source in response["sources"]:
        print(
            f"[{source['id']}] "
            f"{source['source']} - "
            f"Page {source['page_number']}"
        )


if __name__ == "__main__":
    main()
