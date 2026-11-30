# IntelligentDocu

A document-based question-answering system built with **Retrieval-Augmented Generation (RAG)**.

Upload PDF or TXT documents, ask questions about their content, and get answers with source references.

## Features

- Upload multiple PDF and TXT files.
- Extract text and split it into searchable chunks.
- Generate embeddings using Voyage AI.
- Store document vectors using FAISS.
- Retrieve information using dense search or BM25.
- Generate context-based answers using Google Gemini.
- Display source filenames and page references.
- Support follow-up questions through conversation sessions.
- Handle unanswered questions and conflicting information.
- Provide a Streamlit interface and FastAPI backend.

## Tech Stack

| Component | Technology |
|---|---|
| Language | Python |
| Backend | FastAPI |
| Frontend | Streamlit |
| Embeddings | Voyage AI (`voyage-4-lite`) |
| Vector Search | FAISS |
| Keyword Search | BM25 |
| LLM | Google Gemini |
| PDF Processing | PyMuPDF |

## How It Works

1. Upload PDF or TXT documents.
2. Extract their text.
3. Split text into 500-word chunks with 100-word overlap.
4. Generate embeddings for each chunk.
5. Store embeddings in FAISS.
6. Retrieve relevant chunks when a question is asked.
7. Send the retrieved context to Gemini.
8. Return an answer with source references.

## Project Structure

```text
IntelligentDocu/
├── app/
│   ├── api/
│   ├── generation/
│   ├── ingestion/
│   ├── retrieval/
│   └── rag_pipeline.py
├── frontend/
├── evaluation/
├── tests/
├── sample_docs/
├── docs/
├── demo/
├── requirements.txt
└── README.md
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/irfanahmed0019/intelligentdocu.git
cd intelligentdocu
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv
source venv/bin/activate
```

For Windows:

```powershell
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt -r frontend/requirements.txt
```

### 4. Configure API keys

Create a `.env` file using `.env.example`.

```env
VOYAGE_API_KEY=your_voyage_api_key
GEMINI_API_KEY=your_gemini_api_key
```

Keep your actual `.env` file private. Never commit API keys to GitHub.

## Running the Application

Start the FastAPI backend:

```bash
uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

Open another terminal and start the Streamlit frontend:

```bash
streamlit run frontend/app.py
```

Open the local URL displayed by Streamlit.

API documentation:

`http://127.0.0.1:8000/docs`

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Check backend status |
| GET | `/documents` | List uploaded documents |
| POST | `/upload` | Upload documents |
| POST | `/ask` | Ask a question |
| DELETE | `/session/{session_id}` | Clear a conversation session |

## Testing

Run the test suite:

```bash
pip install -r requirements-dev.txt
pytest
```

Compare dense retrieval and BM25:

```bash
python -m evaluation.compare_retrievers
```

Current offline test results:

- **50 tests passed**
- **2 live provider tests skipped** (require API keys)

## Evaluation Results

The retrieval evaluation used 17 queries across a small sample corpus containing 12 chunks.

| Metric | Dense Retrieval | BM25 |
|---|---:|---:|
| Hit@5 | 1.00 | 1.00 |
| MRR@5 | 1.00 | 1.00 |

These results show that both retrieval methods worked on the test set. The corpus is too small to conclude that one method performs better.

Generated answers were also manually checked against their source passages.

See [`docs/EVALUATION_REPORT.md`](docs/EVALUATION_REPORT.md) for the full results and limitations.

## Limitations

- Uses fixed-size chunking rather than semantic chunking.
- Scanned PDFs requiring OCR are not supported.
- Retrieval evaluation uses a small document collection.
- Similarity scores alone cannot reliably identify unanswerable questions.
- Answer quality and source support have been manually evaluated on a limited sample.
- External API availability and rate limits can affect the application.
- Large-scale performance and concurrent usage have not been evaluated.

## Future Improvements

- Implement semantic chunking.
- Combine dense retrieval and BM25 using hybrid search.
- Add a reranking model.
- Improve unanswerable-question detection.
- Add OCR support for scanned documents.
- Expand evaluation using larger datasets.
- Add persistent conversation storage.
- Improve performance and deployment support.

## Documentation

More technical details are available in the `docs/` directory:

- `ARCHITECTURE.md` - System architecture and workflow.
- `TECHNICAL_DECISIONS.md` - Engineering decisions and reasoning.
- `EVALUATION_REPORT.md` - Evaluation results and limitations.
- `REQUIREMENTS_MAPPING.md` - Assessment requirement mapping.
- `DEMO.md` - Demonstration instructions.
- `TROUBLESHOOTING.md` - Common issues and solutions.

## Project Note

This project was developed within a short **2–3 day assessment timeline**. I focused on building a functional end-to-end application, testing its main workflows, and documenting the important technical decisions.

There are areas that can be improved, but I did my best to deliver a working implementation within the available time.

**IntelligentDocu is an assessment project and is not intended to be a production-ready platform yet.**

## CI

GitHub Actions (`.github/workflows/ci.yml`) installs the dependencies and runs the
offline tests on every push and pull request. No API keys are needed for it.

## Deployment

The `Dockerfile` runs the API and the Streamlit UI in one container
(`deploy/start.sh`). Set `VOYAGE_API_KEY` and `GEMINI_API_KEY` as secrets on the host,
never in the repository. Uploaded files and the index are stored on the container's
disk, so a free host that restarts will start with an empty library.
