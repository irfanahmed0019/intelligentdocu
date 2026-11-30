# AI tool disclosure

## In the application

- **Voyage AI** (`voyage-4-lite`): document and query embeddings.
- **Google Gemini** (`gemini-3.5-flash-lite`): answer generation and follow-up query rewriting.

## In building the project

- GitHub Copilot autocomplete produced some commit messages in the repository history (for example "Refactor load_txt function for better readability").
- An AI assistant (Instinct) helped with the repository's documentation, the CI workflow, deployment setup, and the offline test suite in `tests/`, working from the project's own code and result files. It restored the original application code and evaluation files from the project ZIP after an earlier rewrite and did not change the application logic afterwards.

The author's own account of the other AI tools used while writing the original application code belongs here and is not recorded in the repository.
