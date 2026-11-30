
from app.rag_pipeline import RAGPipeline


def main():

    pipeline = RAGPipeline()

    questions = [
        "What are the different types of keyboard connectors?",
        "Which one is smaller?",
    ]

    for question in questions:

        print("\n" + "=" * 55)
        print("QUESTION:", question)

        response = pipeline.ask(question)

        print("\nRETRIEVAL QUERY:")
        print(response["retrieval_query"])

        print("\nANSWER:")
        print(response["answer"])

        print("\nANSWERED:")
        print(response["answered"])

        print("\nSOURCES:")

        for source in response["sources"]:
            print(
                f"[{source['id']}] "
                f"{source['source']} - "
                f"Page {source['page_number']}"
            )


if __name__ == "__main__":
    main()
