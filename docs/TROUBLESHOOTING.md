# Troubleshooting

| Symptom | Likely cause | What to do |
|---|---|---|
| `GEMINI_API_KEY` missing | `.env` is absent or the variable is empty | Copy `.env.example` to `.env`, add the key, then restart the API |
| `VOYAGE_API_KEY` missing | `.env` is absent or the variable is empty | Add the Voyage key to `.env` and restart |
| HTTP 503 from `/ask` | Gemini is temporarily unavailable or rate-limited (already tried 3 times) | Wait about 30 seconds (the `Retry-After` header), then retry |
| HTTP 502 from `/ask` | Voyage failed or rate-limited, Gemini returned an unusable response, or another unexpected error (the server log has the cause) | Check the uvicorn log, wait a minute, then retry |
| Question or upload fails with HTTP 502 soon after indexing | Voyage free tier was observed at 3 requests per minute, and the question embedding counts as a request | Wait about 60 seconds and try again |
| Upload takes a while | Embedding requests are deliberately paced for the tested free tier | Let indexing finish; do not refresh during the upload |
| HTTP 409 during upload | That filename is already indexed or on disk (content is not compared) | Check the document library and `data/documents/`; remove the old upload through the supported workflow before retrying |
| HTTP 400/413 during upload | Unsupported file, empty file, invalid PDF, or file over 20 MB | Use a non-empty PDF/TXT file under the size limit |
| No documents appear | No files have been uploaded or indexed | Upload PDF/TXT files and check `GET /documents` |
| Answers say no information was found | The index is empty or retrieved context does not support the question | Confirm documents were indexed and ask a question covered by them |
| Streamlit cannot reach the API | FastAPI is not running or the API URL is wrong | Start Uvicorn and check the configured `INTELLIGENTDOCU_API` value |
| Follow-up question loses context | The session was cleared or a new session ID was used | Continue with the same session; start a new conversation only when intended |

## Useful checks

Check backend health:

```bash
curl http://127.0.0.1:8000/health
```

List indexed documents:

```bash
curl http://127.0.0.1:8000/documents
```

Open the API documentation:

`http://127.0.0.1:8000/docs`

Do not paste API keys into issue reports, screenshots, or terminal recordings.
