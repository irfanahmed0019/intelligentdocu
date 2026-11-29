# Troubleshooting
| Symptom | Cause | Fix |
|---|---|---|
| 503 "embedding service rate limit" | Voyage free tier 3 requests/min | wait 60 s; add a payment method to raise limits |
| 503 from /ask, Retry-After | Gemini overloaded (503/429) | retry after the header value |
| Upload slow (~45 s for 12 chunks) | deliberate pacing for free tier | lower EMBEDDING_DELAY only with a paid key |
| 409 on upload | file name already indexed, or identical content already uploaded under another name | rename or remove from data/documents |
| 400/422 on upload | file over 20 MB, empty, or wrong type | PDF/TXT only |
| Empty answers "not found" | index empty | upload documents first (/health shows chunk count) |
| UI cannot connect | API not running | start uvicorn; set INTELLIGENTDOCU_API if not 127.0.0.1:8000 |
