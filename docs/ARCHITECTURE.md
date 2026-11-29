# Architecture

```mermaid
flowchart LR
  U[Streamlit UI] -->|"upload"| API[FastAPI]
  U -->|"ask"| API
  API --> L[Loader: PDF/TXT]
  L --> C[Chunker 500w / 100 overlap]
  C --> E[Voyage embeddings]
  E --> F[(FAISS index + chunk metadata)]
  API -->|"question + session"| R[Query rewriter - Gemini]
  R --> Q[Embed query]
  Q --> F
  F -->|"top-k chunks"| G[Gemini generator, grounded prompt]
  G -->|"answer + S# citations"| API
  API --> M[(Session memory)]
```

Flow: upload -> load pages -> chunk -> embed -> store. Ask -> rewrite follow-ups using
recent turns -> embed -> FAISS top-k -> grounded prompt -> answer with citations, or
an abstention when the chunks do not contain the answer.
Failure handling: Gemini 429/5xx retried twice with backoff then HTTP 503; query rewrite
failure falls back to the original question; Voyage rate limit gives HTTP 503.
