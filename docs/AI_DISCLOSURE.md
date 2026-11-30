# AI tool disclosure

## In the application

- **Voyage AI** (`voyage-4-lite`): document and query embeddings.
- **Google Gemini** (`gemini-3.5-flash-lite`): answer generation and follow-up query rewriting.

## In building the project

- **ChatGPT**, used in chat by the author. The author gave it the context, it wrote the code, and the author inspected it, suggested better methods and applied them. The author chose chat over an agent tool that builds everything at once to keep control and understand the system, and made the engineering decisions.
- GitHub Copilot autocomplete produced some commit messages in the repository history (for example "Refactor load_txt function for better readability").
- An AI assistant (Instinct) helped with the repository's documentation, the CI workflow, deployment setup, and the offline test suite in `tests/`, working from the project's own code and result files. It restored the original application code and evaluation files from the project ZIP after an earlier rewrite and did not change the application logic afterwards.
