# IntelligentDocu

IntelligentDocu is a document question-answering app built with Retrieval-Augmented Generation (RAG). Upload PDF or TXT files, ask questions about them, and get answers with references to the source file and page.

![System architecture](docs/assets/intelligentdocu-architecture.png)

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

Uploads are limited to 10 files per request and 20 MB per file. Only PDF and TXT files are accepted. Duplicate filenames and duplicate file content are rejected.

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

The recorded offline run had **2 passing tests** and **1 test skipped**, because it needs a Voyage API key and a locally built index. Three more scripts under `tests/` run manual end-to-end checks with real keys. The retrieval evaluation and its limits are in [`docs/EVALUATION_REPORT.md`](docs/EVALUATION_REPORT.md).

## Documentation

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md): system diagram and request flows
- [`docs/TECHNICAL_DECISIONS.md`](docs/TECHNICAL_DECISIONS.md): implementation choices and trade-offs
- [`docs/EVALUATION_REPORT.md`](docs/EVALUATION_REPORT.md): retrieval and answer checks
- [`docs/REQUIREMENTS_MAPPING.md`](docs/REQUIREMENTS_MAPPING.md): assessment requirements and evidence
- [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md): common errors
- [`docs/DEMO.md`](docs/DEMO.md): demo scenarios and run instructions

## Known limits

The evaluation set is small: 10 questions (8 answerable) over one document collection. Dense retrieval scored Hit@5 1.00 and MRR@5 1.00, and the BM25 baseline scored Hit@5 0.75 and MRR@5 0.69, but a set this small cannot rank the two methods in general. The answer checks were done manually. There is no automated faithfulness score.

Scanned-PDF OCR has not been validated on real scanned documents. Large-corpus performance, concurrency, and latency percentiles have not been measured. See the evaluation report for the full list.

## Project note

This was built for a short technical-assessment timeline. I focused on getting the upload-to-answer path working, testing the main failure cases, and recording what still needs work. It should be treated as an assessment project, not a production deployment.
