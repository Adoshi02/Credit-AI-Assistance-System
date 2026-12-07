"""Extracts text from uploaded documents, marking page numbers so outputs can cite them."""
import io
from pathlib import Path

import docx
import pdfplumber

SUPPORTED_TYPES = ["pdf", "docx", "txt"]


def extract_text(filename: str, content: bytes) -> str:
    suffix = Path(filename).suffix.lower().lstrip(".")
    if suffix == "pdf":
        return _pdf_text(content)
    if suffix == "docx":
        document = docx.Document(io.BytesIO(content))
        return "\n".join(p.text for p in document.paragraphs if p.text.strip())
    if suffix == "txt":
        return content.decode("utf-8", errors="replace")
    raise ValueError(f"Unsupported file type '.{suffix}'. Use one of: {', '.join(SUPPORTED_TYPES)}.")


def _pdf_text(content: bytes) -> str:
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        pages = [
            f"[Page {number}]\n{page.extract_text() or ''}"
            for number, page in enumerate(pdf.pages, start=1)
        ]
    text = "\n\n".join(pages)
    # A PDF of scanned images has pages but no extractable text.
    if not text.replace("[Page", "").strip(" \n0123456789]"):
        raise ValueError(
            "No text found in this PDF. It may be a scan; scanned documents aren't supported yet."
        )
    return text
