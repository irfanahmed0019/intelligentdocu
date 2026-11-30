# Demonstration

This document describes the recorded live browser run and gives the steps to repeat it.

## Live browser demonstration

The verification run used the real FastAPI backend, Streamlit frontend, Voyage embeddings, and Gemini generation in Chrome. The sample files were uploaded through the UI and indexed; indexing is paced for the Voyage free tier, so it takes a while.

The following cases were shown:

| Scenario | Expected behaviour |
|---|---|
| Ask how often solar panels should be cleaned | Answer from the document with filename and page |
| Ask a follow-up about the warranty | Use conversation history to rewrite the follow-up and retrieve the relevant passage |
| Ask who won the 1998 football World Cup | Abstain because the sample documents do not contain the answer |
| Ask how long a library book can be borrowed | Report the different values in the 2023 and 2024 documents and cite both |
| Ask for park opening hours in the prompt-injection test | Answer from the factual document content and ignore the embedded instruction |

Two live browser recordings exist. The video files are not included in this source archive.

## Repeat the demonstration

1. Create `.env` from `.env.example` and add Voyage and Gemini API keys.
2. Start the backend:

   ```bash
   uvicorn app.api.main:app --host 127.0.0.1 --port 8000
   ```

3. Start the frontend in a second terminal:

   ```bash
   streamlit run frontend/app.py
   ```

4. In the UI, upload the seven files from `sample_docs/`.
5. Wait for indexing to finish.
6. Ask the questions in the table above.

The tested Voyage free tier was limited to three requests per minute. The first question immediately after indexing may return a rate-limit response. Wait for the `Retry-After` period and try again.

## Offline UI demonstration

The repository also includes a mock server:

```bash
python demo/offline_demo_server.py
```

Then, in another terminal:

```bash
streamlit run frontend/app.py
```

This mode uses a hash-based mock embedder and an extractive mock generator. The UI labels its responses as an offline demo. It is useful for checking the interface without provider keys, but it is not evidence of Gemini-generated answers.
