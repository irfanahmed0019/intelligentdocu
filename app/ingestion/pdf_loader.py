
import logging
from pathlib import Path

import pymupdf

from app.ingestion.schemas import DocumentPage


logger = logging.getLogger(__name__)


def load_pdf(
    file_path: str | Path,
    enable_ocr: bool = True,
    ocr_language: str = "eng",
    ocr_dpi: int = 200,
    min_text_chars: int = 30,
) -> list[DocumentPage]:

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {path}")

    if not path.is_file():
        raise ValueError(f"Path is not a file: {path}")

    if path.suffix.lower() != ".pdf":
        raise ValueError("Expected a PDF file")

    if ocr_dpi <= 0:
        raise ValueError("OCR DPI must be positive")

    if min_text_chars < 0:
        raise ValueError("Minimum text characters cannot be negative")

    documents = []
    skipped_pages = []
    ocr_pages = []

    image_dir = path.parent / "extracted_images" / path.stem

    try:
        with pymupdf.open(path) as pdf:

            if pdf.is_encrypted:
                raise ValueError(
                    f"Encrypted PDF is not supported: {path.name}"
                )

            for page_number, page in enumerate(pdf, start=1):

                text = page.get_text(
                    "text",
                    sort=True
                ).strip()

                image_count = len(page.get_image_info())
                drawings = page.get_drawings()

                has_visual_content = bool(
                    image_count or drawings
                )

                # OCR pages with insufficient native text.
                if enable_ocr and len(text) < min_text_chars:

                    try:
                        text_page = page.get_textpage_ocr(
                            language=ocr_language,
                            dpi=ocr_dpi,
                            full=True,
                        )

                        ocr_text = page.get_text(
                            "text",
                            textpage=text_page,
                            sort=True,
                        ).strip()

                        if ocr_text:
                            text = ocr_text
                            ocr_pages.append(page_number)

                    except RuntimeError as exc:
                        logger.warning(
                            "OCR failed on page %d of %s: %s",
                            page_number,
                            path.name,
                            exc,
                        )

                image_path = None

                if has_visual_content:
                    image_dir.mkdir(
                        parents=True,
                        exist_ok=True
                    )

                    output_path = (
                        image_dir / f"page_{page_number:04d}.png"
                    )

                    pixmap = page.get_pixmap(
                        matrix=pymupdf.Matrix(1.5, 1.5),
                        alpha=False,
                    )

                    pixmap.save(output_path)
                    image_path = str(output_path)

                if not text and not has_visual_content:
                    skipped_pages.append(page_number)
                    continue

                documents.append(
                    DocumentPage(
                        text=text,
                        source=path.name,
                        page_number=page_number,
                        file_type="pdf",
                        image_count=image_count,
                        image_path=image_path,
                    )
                )

    except (pymupdf.FileDataError, RuntimeError) as exc:
        raise ValueError(
            f"Failed to read PDF '{path.name}': {exc}"
        ) from exc

    logger.info(
        "PDF ingestion completed: %s | Retained: %d | "
        "OCR pages: %s | Skipped: %s",
        path.name,
        len(documents),
        ocr_pages,
        skipped_pages,
    )

    return documents
