import voyageai.error

from app.generation.generator import GeminiServiceUnavailable
import logging
import os
import shutil
import time
import uuid

from collections import defaultdict
from contextlib import asynccontextmanager
import hashlib
from pathlib import Path
from threading import RLock

from fastapi import (
    FastAPI,
    File,
    HTTPException,
    Request,
    UploadFile,
)

from app.rag_pipeline import RAGPipeline
from app.generation.conversation import ConversationMemory
from app.ingestion.loader import load_document
from app.ingestion.chunker import chunk_document

from app.api.schemas import (
    AskRequest,
    AskResponse,
    UploadResponse,
)


logger = logging.getLogger(__name__)

DOCUMENT_DIR = Path("data/documents")
INDEX_DIR = Path("data/index")

ALLOWED_EXTENSIONS = {".pdf", ".txt"}

MAX_FILE_SIZE = 20 * 1024 * 1024
MAX_FILES = 10

# Voyage API rate-limit configuration
# Defaults suit the Voyage free tier; raise the batch size and set the
# delay to 0 when the account has higher limits.
EMBEDDING_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "5"))
EMBEDDING_DELAY = float(os.getenv("EMBEDDING_DELAY", "21"))


# --------------------------------------------------
# APPLICATION LIFECYCLE
# --------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize shared application resources."""

    logger.info("Starting IntelligentDocu API")

    DOCUMENT_DIR.mkdir(parents=True, exist_ok=True)
    INDEX_DIR.mkdir(parents=True, exist_ok=True)

    app.state.pipeline = RAGPipeline(
        index_path=str(INDEX_DIR),
        top_k=5,
        max_turns=5,
    )

    app.state.sessions = {}
    app.state.state_lock = RLock()
    app.state.upload_lock = RLock()

    logger.info(
        "API ready. Indexed vectors: %d",
        app.state.pipeline.vector_store.size,
    )

    yield

    logger.info("Shutting down IntelligentDocu API")


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="IntelligentDocu",
    description=(
        "Conversational document retrieval "
        "and question answering API."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def get_pipeline(request: Request):
    return request.app.state.pipeline


def cleanup_uploads(paths: list[Path]):
    """Remove uploaded files and extracted images after failure."""

    for path in paths:
        if path.exists():
            path.unlink()

        image_dir = (
            DOCUMENT_DIR
            / "extracted_images"
            / path.stem
        )

        if image_dir.exists():
            shutil.rmtree(image_dir)


def get_or_create_session(request: Request, session_id: str):
    """Return an existing conversation or create a new one."""

    sessions = request.app.state.sessions

    if session_id not in sessions:
        sessions[session_id] = ConversationMemory(
            max_turns=5
        )

    return sessions[session_id]


# --------------------------------------------------
# HEALTH ENDPOINT
# --------------------------------------------------

@app.get("/health")
def health(request: Request):

    pipeline = get_pipeline(request)

    return {
        "status": "healthy",
        "application": "IntelligentDocu",
        "vectors": pipeline.vector_store.size,
    }


# --------------------------------------------------
# LIST DOCUMENTS
# --------------------------------------------------

@app.get("/documents")
def list_documents(request: Request):

    pipeline = get_pipeline(request)

    grouped = defaultdict(
        lambda: {
            "chunks": 0,
            "pages": set(),
        }
    )

    for chunk in pipeline.vector_store.chunks:

        grouped[chunk.source]["chunks"] += 1

        grouped[chunk.source]["pages"].add(
            chunk.page_number
        )

    documents = []

    for filename, details in grouped.items():

        documents.append({
            "filename": filename,
            "chunks": details["chunks"],
            "pages": sorted(details["pages"]),
        })

    return {
        "total_documents": len(documents),
        "documents": documents,
    }


# --------------------------------------------------
# ASK QUESTION
# --------------------------------------------------

@app.post(
    "/ask",
    response_model=AskResponse,
)
def ask_question(
    payload: AskRequest,
    request: Request,
):

    pipeline = get_pipeline(request)

    session_id = payload.session_id or str(uuid.uuid4())

    try:

        with request.app.state.state_lock:

            memory = get_or_create_session(
                request,
                session_id,
            )

            result = pipeline.ask(
                question=payload.question,
                memory=memory,
            )

        return {
            "session_id": session_id,
            **result,
        }

    except GeminiServiceUnavailable as exc:

        raise HTTPException(
            status_code=503,
            detail=str(exc),
            headers={"Retry-After": "30"},
        ) from exc

    except voyageai.error.RateLimitError as exc:

        # Free Voyage accounts allow only 3 requests per minute.
        raise HTTPException(
            status_code=503,
            detail=(
                "The embedding service rate limit was reached. "
                "Please wait a minute and try again."
            ),
            headers={"Retry-After": "60"},
        ) from exc

    except ValueError as exc:

        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except Exception as exc:

        logger.exception("Question answering failed")

        raise HTTPException(
            status_code=502,
            detail="Question answering service failed",
        ) from exc


# --------------------------------------------------
# CLEAR CONVERSATION SESSION
# --------------------------------------------------

@app.delete("/session/{session_id}")
def clear_session(
    session_id: str,
    request: Request,
):

    with request.app.state.state_lock:

        sessions = request.app.state.sessions

        if session_id not in sessions:
            raise HTTPException(
                status_code=404,
                detail="Session not found",
            )

        del sessions[session_id]

    return {
        "message": "Conversation session cleared",
        "session_id": session_id,
    }


# --------------------------------------------------
# UPLOAD AND INDEX DOCUMENTS
# --------------------------------------------------

@app.post(
    "/upload",
    response_model=UploadResponse,
)
def upload_documents(
    request: Request,
    files: list[UploadFile] = File(...),
):

    pipeline = get_pipeline(request)

    if not files:
        raise HTTPException(
            status_code=400,
            detail="No files provided",
        )

    if len(files) > MAX_FILES:
        raise HTTPException(
            status_code=400,
            detail=f"Maximum {MAX_FILES} files allowed",
        )

    saved_paths = []
    all_chunks = []
    index_updated = False

    try:

        # Prevent simultaneous indexing operations.
        with request.app.state.upload_lock:

            existing_sources = {
                chunk.source
                for chunk in pipeline.vector_store.chunks
            }

            request_names = set()

            # Content fingerprints of files already on disk, so the same
            # document uploaded under a different name is caught.
            content_hashes = {}
            for existing in DOCUMENT_DIR.iterdir():
                if existing.is_file() and existing.name != ".gitkeep":
                    content_hashes[
                        hashlib.sha256(existing.read_bytes()).hexdigest()
                    ] = existing.name

            # --------------------------------------
            # 1. VALIDATE AND SAVE FILES
            # --------------------------------------

            for upload in files:

                filename = upload.filename

                if not filename:
                    raise HTTPException(
                        status_code=400,
                        detail="Filename is missing",
                    )

                if (
                    Path(filename).name != filename
                    or "/" in filename
                    or "\\" in filename
                    or "\x00" in filename
                ):
                    raise HTTPException(
                        status_code=400,
                        detail="Invalid filename",
                    )

                extension = Path(filename).suffix.lower()

                if extension not in ALLOWED_EXTENSIONS:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Unsupported file: {filename}",
                    )

                if filename in request_names:
                    raise HTTPException(
                        status_code=409,
                        detail=f"Duplicate upload: {filename}",
                    )

                if filename in existing_sources:
                    raise HTTPException(
                        status_code=409,
                        detail=f"Already indexed: {filename}",
                    )

                destination = DOCUMENT_DIR / filename

                if destination.exists():
                    raise HTTPException(
                        status_code=409,
                        detail=f"File already exists: {filename}",
                    )

                request_names.add(filename)

                total_size = 0
                first_bytes = b""
                digest = hashlib.sha256()

                # Register before writing so partial files
                # can be removed if processing fails.
                saved_paths.append(destination)

                with destination.open("xb") as output:

                    while True:

                        data = upload.file.read(1024 * 1024)

                        if not data:
                            break

                        total_size += len(data)

                        if total_size > MAX_FILE_SIZE:
                            raise HTTPException(
                                status_code=413,
                                detail=f"{filename} exceeds 20 MB",
                            )

                        if len(first_bytes) < 5:
                            first_bytes += data[
                                :5 - len(first_bytes)
                            ]

                        digest.update(data)
                        output.write(data)

                if total_size == 0:
                    raise HTTPException(
                        status_code=400,
                        detail=f"{filename} is empty",
                    )

                # Validate PDF signature.
                if (
                    extension == ".pdf"
                    and not first_bytes.startswith(b"%PDF-")
                ):
                    raise HTTPException(
                        status_code=400,
                        detail=f"{filename} is not a valid PDF",
                    )

                # Validate TXT encoding.
                if extension == ".txt":

                    try:
                        destination.read_text(
                            encoding="utf-8-sig"
                        )

                    except UnicodeDecodeError as exc:
                        raise HTTPException(
                            status_code=400,
                            detail=f"{filename} is not valid UTF-8",
                        ) from exc

                fingerprint = digest.hexdigest()

                if fingerprint in content_hashes:
                    raise HTTPException(
                        status_code=409,
                        detail=(
                            f"{filename} has the same content as "
                            f"{content_hashes[fingerprint]}"
                        ),
                    )

                content_hashes[fingerprint] = filename

                logger.info(
                    "Processing document: %s",
                    filename,
                )

                # --------------------------------------
                # 2. EXTRACT DOCUMENT CONTENT
                # --------------------------------------

                pages = load_document(destination)

                if not pages:
                    raise HTTPException(
                        status_code=422,
                        detail=f"No readable pages in {filename}",
                    )

                # --------------------------------------
                # 3. CHUNK DOCUMENT CONTENT
                # --------------------------------------

                for page in pages:

                    chunks = chunk_document(
                        page,
                        chunk_size=500,
                        overlap=100,
                    )

                    all_chunks.extend(chunks)

            if not all_chunks:
                raise HTTPException(
                    status_code=422,
                    detail="No searchable text found",
                )

            # --------------------------------------
            # 4. GENERATE EMBEDDINGS
            # --------------------------------------

            all_embeddings = []

            for start in range(
                0,
                len(all_chunks),
                EMBEDDING_BATCH_SIZE,
            ):

                batch = all_chunks[
                    start:start + EMBEDDING_BATCH_SIZE
                ]

                if start > 0:
                    time.sleep(EMBEDDING_DELAY)

                texts = [
                    chunk.text
                    for chunk in batch
                ]

                embeddings = pipeline.embedder.embed_documents(
                    texts
                )

                if len(embeddings) != len(batch):
                    raise RuntimeError(
                        "Embedding count mismatch"
                    )

                all_embeddings.extend(embeddings)

                logger.info(
                    "Embedding progress: %d/%d",
                    len(all_embeddings),
                    len(all_chunks),
                )

            # --------------------------------------
            # 5. ADD EMBEDDINGS TO FAISS
            # --------------------------------------

            with request.app.state.state_lock:

                pipeline.vector_store.add(
                    embeddings=all_embeddings,
                    chunks=all_chunks,
                )

                index_updated = True

                pipeline.vector_store.save(INDEX_DIR)

            logger.info(
                "Upload completed. Added %d chunks",
                len(all_chunks),
            )

            return {
                "message": "Documents indexed successfully",
                "uploaded_files": [
                    path.name for path in saved_paths
                ],
                "chunks_added": len(all_chunks),
                "total_vectors": pipeline.vector_store.size,
            }

    except HTTPException:

        if not index_updated:
            cleanup_uploads(saved_paths)

        raise

    except Exception as exc:

        logger.exception("Document upload failed")

        if not index_updated:
            cleanup_uploads(saved_paths)

        raise HTTPException(
            status_code=502,
            detail="Document processing or indexing failed",
        ) from exc

    finally:

        for upload in files:
            upload.file.close()
