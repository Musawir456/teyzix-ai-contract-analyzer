"""
Document Parser Service
------------------------
Extracts raw text from PDF, DOCX, and TXT files so it can be fed into the
LLM pipeline. Keeping this isolated makes it easy to add OCR later (bonus
feature) without touching the rest of the app.
"""
from pathlib import Path
import pdfplumber
import docx


def extract_text(file_path: str, file_type: str) -> str:
    file_type = file_type.lower()
    if file_type == ".pdf":
        return _extract_pdf(file_path)
    elif file_type == ".docx":
        return _extract_docx(file_path)
    elif file_type == ".txt":
        return _extract_txt(file_path)
    else:
        raise ValueError(f"Unsupported file type: {file_type}")


def _extract_pdf(file_path: str) -> str:
    text_parts = []
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    text = "\n".join(text_parts)

    if not text.strip():
        # Likely a scanned/image-only PDF - flag for OCR (bonus feature slot)
        raise ValueError(
            "No extractable text found in PDF. This may be a scanned document "
            "requiring OCR (see OCR bonus feature in services/ocr_service.py)."
        )
    return text


def _extract_docx(file_path: str) -> str:
    document = docx.Document(file_path)
    paragraphs = [p.text for p in document.paragraphs if p.text.strip()]

    # Also pull text out of tables (payment schedules etc. are often tabular)
    for table in document.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells)
            if row_text.strip():
                paragraphs.append(row_text)

    return "\n".join(paragraphs)


def _extract_txt(file_path: str) -> str:
    return Path(file_path).read_text(encoding="utf-8", errors="ignore")
