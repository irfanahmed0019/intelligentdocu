# IntelligentDocu

![CI](https://github.com/irfanahmed0019/intelligentdocu/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)

Ask questions about your PDF and TXT files and get answers that cite the file and page they came from. Built with FastAPI, FAISS, Voyage embeddings and Gemini.

**Live app:** https://intelligentdocu.onrender.com (Streamlit interface)

| | |
|---|---|
| **Retrieval check** | 10 test questions over the sample documents: Hit@5 1.00, MRR@5 1.00 (BM25 baseline: 0.75 and 0.69). The set is small, so read it as a sanity check, not a benchmark. |
| **Tests** | 58 offline tests pass, 1 skipped (needs keys). No API key is needed to run them. CI runs them on every push. |
| **Not done yet** | No automated answer-faithfulness score. Scanned-PDF OCR is not validated. No relevance cutoff: answerable and unanswerable questions scored too close to separate them. |

## Screenshots

These were taken from the running Streamlit app in offline demo mode (`python demo/offline_demo_server.py`), which replaces Voyage and Gemini with simple mocks so it runs without keys. The answer text is therefore a mock extract, labelled as such on screen. Real Gemini answers are not shown here.

| Answer with a source | Question the documents cannot answer |
|---|---|
| ![Answer with file and page citation](docs/assets/screenshots/ask-answer.png) | ![The app says it could not confirm an answer](docs/assets/screenshots/ask-unanswerable.png) |

![Saved retrieval evaluation in the app](docs/assets/screenshots/evaluation.png)

## Architecture

![System architecture](docs/assets/intelligentdocu-architecture.png)

[Open the diagram full size](docs/assets/intelligentdocu-architecture.png), or read [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Try it without API keys

```bash
pip install -r requirements.txt -r frontend/requirements.txt
python demo/offline_demo_server.py        # API on port 8000, mock answers
streamlit run frontend/app.py             # in a second terminal
```

Then upload the files in `sample_docs/` and ask a question. For real answers, follow [Setup](#setup).

## What it does

- Accepts multiple PDF and TXT files.
- Extracts text and keeps page information for citations.
- Splits text into overlapping chunks.
- Creates embeddings with Voyage AI (`voyage-4-lite`).
- Stores vectors in FAISS and retrieves the closest chunks.
- Uses Google Gemini to write an answer from the retrieved text.
- Rewrites follow-up questions using recent conversation history.
- Returns source references and can abstain when the supplied context does not support an answer.
- Includes BM25 as a separate keyword-retrieval baseline for evaluation.

## Stack

| Part | Technology |
|---|---|
| Backend API | FastAPI |
| User interface | Streamlit |
| Embeddings | Voyage AI |
| Vector search | FAISS |
| Keyword baseline | BM25 |
| Answer generation and query rewriting | Google Gemini |
| PDF text extraction | PyMuPDF |
| Tests | pytest |

## How a question is answered

1. The question is received by FastAPI.
2. Recent conversation turns are used to rewrite follow-up questions when needed.
3. Voyage AI embeds the resulting search query.
4. FAISS returns up to five similar chunks.
5. The retrieved text is sent to Gemini with instructions to answer only from that context.
6. The response is checked for valid source IDs and returned with file and page references.

The document ingestion path is described in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Requirements

- Python 3.10 or newer
- A Voyage AI API key
- A Google Gemini API key

The live providers have free-tier limits. In particular, the tested Voyage free tier was limited to three requests per minute, so indexing and asking questions may need pauses.

## Setup

Clone the repository:

```bash
git clone https://github.com/irfanahmed0019/intelligentdocu.git
cd intelligentdocu
```

Create and activate a virtual environment:

```bash
python -m venv venv
source venv/bin/activate
```

On Windows PowerShell:

```powershell
venv\Scripts\Activate.ps1
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

Create `.env` from the example file and add your own keys:

```bash
cp .env.example .env
```

```env
VOYAGE_API_KEY=your_voyage_api_key
GEMINI_API_KEY=your_gemini_api_key
```

Do not commit `.env` or share your API keys.

## Run the app

Start the API from the project root:

```bash
uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, activate the same virtual environment and start Streamlit:

```bash
streamlit run frontend/app.py
```

Open the local address printed by Streamlit. FastAPI's interactive API page is available at:

`http://127.0.0.1:8000/docs`

## API routes

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/health` | API status and indexed vector count |
| `GET` | `/documents` | List indexed documents |
| `POST` | `/upload` | Upload and index PDF/TXT files |
| `POST` | `/ask` | Ask a question |
| `DELETE` | `/session/{session_id}` | Clear a conversation session |

Uploads are limited to 10 files per request and 20 MB per file. Only PDF and TXT files are accepted. A filename that is already indexed is rejected with HTTP 409 (content is not compared).

## Tests and evaluation

Run the offline tests:

```bash
pytest
```

Run the BM25 comparison:

```bash
python -m evaluation.compare_retrievers
```

Run the dense-retrieval evaluation with a Voyage key:

```bash
python -m evaluation.run_evaluation
```

The offline suite has **58 passing tests** and **1 skipped** (it needs a Voyage API key and a built index). It runs without any keys and covers the chunker, loaders, FAISS store, BM25, generator validation and all API routes, including failure cases. Three more scripts under `tests/` are manual end-to-end checks that need real keys. The retrieval evaluation and its limits are in [`docs/EVALUATION_REPORT.md`](docs/EVALUATION_REPORT.md).

## Documentation

Each document is linked below, with the short version of what it says.

- **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): the full pipeline.** Ingestion: PDF/TXT upload, text extraction with page numbers kept, 500-word chunks with a 100-word overlap, Voyage embeddings, FAISS index. Question path: follow-up rewriting, retrieval, Gemini answer restricted to the retrieved text, source-ID validation.
- **[docs/TECHNICAL_DECISIONS.md](docs/TECHNICAL_DECISIONS.md): why it is built this way.** Fixed-size chunks for predictable retrieval, `voyage-4-lite` and a flat FAISS index sized for a free-tier corpus, BM25 kept as an evaluation-only baseline, prompt rules that answer only from retrieved context and allow abstention.
- **[docs/EVALUATION_REPORT.md](docs/EVALUATION_REPORT.md): the measured results.** 10 queries (8 answerable, 2 unanswerable) over the sample documents. Dense retrieval Hit@5 1.00 and MRR@5 1.00; BM25 baseline Hit@5 0.75 and MRR@5 0.69. Answer checks were manual, with no automated faithfulness score.
- **[docs/REQUIREMENTS_MAPPING.md](docs/REQUIREMENTS_MAPPING.md): requirement by requirement.** Every functional, technical and deliverable requirement with its evidence. The main items pass; unsupported-answer prevention is the one partial area, and the file says why.
- **[docs/RELIABILITY_ANALYSIS.md](docs/RELIABILITY_ANALYSIS.md): the reliability challenge.** Root causes of wrong answers, bad retrieval, bad output formats, API failures and inconsistent results; how to debug them; a proposed pipeline; what the code already does and does not do.
- **[docs/AI_DISCLOSURE.md](docs/AI_DISCLOSURE.md): AI tools used.**
- **[docs/FRONTEND.md](docs/FRONTEND.md): the Streamlit interface.** What each page does and how it talks to the API.
- **[docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md): when something breaks.** Missing keys, provider rate limits, slow uploads, empty answers, port conflicts: symptom, cause, fix.
- **[docs/DEMO.md](docs/DEMO.md): see it run.** The demo scenarios (direct question, follow-up question, unanswerable question, conflicting documents, prompt-injection test) and the steps to repeat them.

## Known limits

The evaluation set is small: 10 questions (8 answerable) over one document collection. Dense retrieval scored Hit@5 1.00 and MRR@5 1.00, and the BM25 baseline scored Hit@5 0.75 and MRR@5 0.69, but a set this small cannot rank the two methods in general. The answer checks were done manually. There is no automated faithfulness score.

Scanned-PDF OCR has not been validated on real scanned documents. Large-corpus performance, concurrency, and latency percentiles have not been measured. See the evaluation report for the full list.

## Development Approach and AI Tool Disclosure

I used ChatGPT step by step, in chat. I gave it the context and it suggested code one part at a time. I reviewed each part, questioned it, suggested better methods and decided what to keep. I chose this over a tool that builds everything at once because I wanted to understand what I am building. The engineering decisions were mine. I tested the main paths and wrote down what is still open in [docs/AI_DISCLOSURE.md](docs/AI_DISCLOSURE.md) and the limits above.

My main decisions here: 500-word chunks with 100 words of overlap so every chunk keeps its page for citations, Voyage embeddings in a flat FAISS index with BM25 kept as a separate baseline, and answers that must cite a source ID the code actually supplied, or the app says it cannot answer.
