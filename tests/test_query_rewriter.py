
from app.generation.conversation import ConversationMemory
from app.generation.query_rewriter import QueryRewriter


def main():

    memory = ConversationMemory(max_turns=5)

    memory.add_turn(
        "What are the types of keyboard connectors?",
        "The two types are AT and PS/2."
    )

    memory.add_turn(
        "Which one is smaller?",
        "The PS/2 connector is smaller."
    )

    rewriter = QueryRewriter()

    query = "What about its connector size?"

    rewritten = rewriter.rewrite(
        query=query,
        conversation_history=memory.format_history(),
    )

    print("Original question:")
    print(query)

    print("\nRewritten retrieval query:")
    print(rewritten)


if __name__ == "__main__":
    main()
