"""Extract readable text from PDF and DOCX resumes."""

from __future__ import annotations

import io
from pathlib import Path

import pymupdf
from docx import Document

from resume_optimizer.config import (
    ALLOWED_EXTENSIONS,
    MAX_FILE_SIZE_BYTES,
    MIN_RESUME_CHARS,
)
from resume_optimizer.exceptions import ExtractionError, FileValidationError

PDF_MAGIC = b"%PDF"
DOCX_MAGIC = b"PK"


def validate_upload(filename: str, data: bytes) -> str:
    if not filename or not filename.strip():
        raise FileValidationError("Please upload a resume file.")
    if not data:
        raise FileValidationError("The uploaded file is empty.")
    if len(data) > MAX_FILE_SIZE_BYTES:
        raise FileValidationError("Resume file is too large. Maximum size is 8 MB.")

    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise FileValidationError("Only PDF and DOCX resume files are supported.")

    if suffix == ".pdf" and not data.startswith(PDF_MAGIC):
        raise FileValidationError("The uploaded file is not a valid PDF.")
    if suffix == ".docx" and not data.startswith(DOCX_MAGIC):
        raise FileValidationError("The uploaded file is not a valid DOCX.")
    return suffix


def extract_resume_text(filename: str, data: bytes) -> str:
    suffix = validate_upload(filename, data)
    try:
        text = _extract_pdf(data) if suffix == ".pdf" else _extract_docx(data)
    except FileValidationError:
        raise
    except Exception as exc:
        raise ExtractionError(f"Could not read the resume file: {exc}") from exc

    cleaned = _normalize_text(text)
    if len(cleaned) < MIN_RESUME_CHARS:
        raise ExtractionError(
            "Could not extract enough readable text from the resume. "
            "If this is a scanned PDF, export a text-based PDF or DOCX and try again."
        )
    return cleaned


def _extract_pdf(data: bytes) -> str:
    document = pymupdf.open(stream=data, filetype="pdf")
    try:
        if document.page_count == 0:
            raise ExtractionError("The PDF has no pages.")
        pages: list[str] = []
        for page in document:
            page_text = page.get_text("text") or ""
            if not page_text.strip():
                page_text = _extract_pdf_blocks(page)
            pages.append(page_text)
        return "\n".join(pages)
    finally:
        document.close()


def _extract_pdf_blocks(page: pymupdf.Page) -> str:
    blocks = page.get_text("blocks") or []
    ordered = sorted(blocks, key=lambda block: (round(block[1], 1), round(block[0], 1)))
    parts = [str(block[4]).strip() for block in ordered if len(block) > 4 and str(block[4]).strip()]
    return "\n".join(parts)


def _extract_docx(data: bytes) -> str:
    document = Document(io.BytesIO(data))
    parts: list[str] = []

    for section in document.sections:
        header_text = _paragraphs_text(section.header.paragraphs)
        if header_text:
            parts.append(header_text)

    parts.extend(_body_text(document))

    for section in document.sections:
        footer_text = _paragraphs_text(section.footer.paragraphs)
        if footer_text:
            parts.append(footer_text)

    return "\n".join(part for part in parts if part.strip())


def _body_text(document: Document) -> list[str]:
    parts: list[str] = []
    body = document.element.body
    for child in body.iterchildren():
        tag = child.tag.split("}")[-1]
        if tag == "p":
            text = "".join(node.text or "" for node in child.iter() if node.tag.endswith("}t"))
            if text.strip():
                parts.append(text.strip())
        elif tag == "tbl":
            table_lines = _table_text(child)
            parts.extend(table_lines)
    if not parts:
        parts.extend(paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip())
        for table in document.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))
    return parts


def _table_text(table_element) -> list[str]:
    lines: list[str] = []
    for row in table_element.iterchildren():
        if not row.tag.endswith("}tr"):
            continue
        cells: list[str] = []
        for cell in row.iterchildren():
            if not cell.tag.endswith("}tc"):
                continue
            texts = [
                "".join(node.text or "" for node in paragraph.iter() if node.tag.endswith("}t")).strip()
                for paragraph in cell.iterchildren()
                if paragraph.tag.endswith("}p")
            ]
            cell_text = " ".join(text for text in texts if text)
            if cell_text:
                cells.append(cell_text)
        if cells:
            lines.append(" | ".join(cells))
    return lines


def _paragraphs_text(paragraphs) -> str:
    return "\n".join(paragraph.text.strip() for paragraph in paragraphs if paragraph.text.strip())


def _normalize_text(text: str) -> str:
    lines = [line.strip() for line in text.replace("\x00", " ").splitlines()]
    collapsed: list[str] = []
    blank = False
    for line in lines:
        if not line:
            if not blank and collapsed:
                collapsed.append("")
            blank = True
            continue
        collapsed.append(" ".join(line.split()))
        blank = False
    return "\n".join(collapsed).strip()
