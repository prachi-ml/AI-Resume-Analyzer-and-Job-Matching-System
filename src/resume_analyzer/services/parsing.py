"""In-memory resume document parsing for PDF and DOCX uploads."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from pathlib import PurePath
from typing import Final
from zipfile import BadZipFile

import pymupdf as fitz
from docx import Document
from docx.opc.exceptions import PackageNotFoundError


DEFAULT_MAX_UPLOAD_SIZE_BYTES: Final = 10 * 1024 * 1024
SUPPORTED_EXTENSIONS: Final = frozenset({".pdf", ".docx"})

PDF_SIGNATURE: Final = b"%PDF-"
DOCX_SIGNATURE: Final = b"PK\x03\x04"
OLE_SIGNATURE: Final = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"

PDF_MEDIA_TYPES: Final = frozenset({"application/pdf"})
DOCX_MEDIA_TYPES: Final = frozenset(
    {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/zip",
    }
)
AMBIGUOUS_MEDIA_TYPES: Final = frozenset(
    {"application/octet-stream", "binary/octet-stream"}
)


class ParseDocumentError(Exception):
    """Base exception for resume document parsing failures."""


class UnsupportedDocumentError(ParseDocumentError):
    """The filename or content is not a supported resume document."""


class DocumentTooLargeError(ParseDocumentError):
    """The document exceeds the configured upload size."""


class CorruptDocumentError(ParseDocumentError):
    """The document content is damaged or cannot be opened."""


class EncryptedDocumentError(ParseDocumentError):
    """The document is encrypted and cannot be parsed without credentials."""


class EmptyDocumentError(ParseDocumentError):
    """The document contains no readable text or meaningful content."""


class ScannedPdfError(ParseDocumentError):
    """The PDF appears to contain scanned images but no OCR text."""


@dataclass(frozen=True, slots=True)
class ParsedDocument:
    """Text extracted without retaining the source document."""

    text: str
    document_type: str
    page_count: int | None = None


def _normalize_media_type(content_type: str | None) -> str | None:
    if content_type is None:
        return None
    normalized = content_type.split(";", 1)[0].strip().lower()
    return normalized or None


def _validate_filename(filename: str) -> str:
    extension = PurePath(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise UnsupportedDocumentError(
            "Unsupported document type. Upload a PDF or DOCX file."
        )
    return extension


def _validate_media_type(
    content_type: str | None,
    extension: str,
) -> None:
    media_type = _normalize_media_type(content_type)
    if media_type is None or media_type in AMBIGUOUS_MEDIA_TYPES:
        return

    allowed = PDF_MEDIA_TYPES if extension == ".pdf" else DOCX_MEDIA_TYPES
    if media_type not in allowed:
        raise UnsupportedDocumentError(
            "The document media type does not match the PDF or DOCX extension."
        )


def _detect_content_type(data: bytes, extension: str) -> str:
    if not data:
        raise EmptyDocumentError("The uploaded document is empty.")

    if data.startswith(PDF_SIGNATURE):
        if extension != ".pdf":
            raise UnsupportedDocumentError(
                "The file content is PDF, but the filename does not have a .pdf extension."
            )
        return "pdf"

    if data.startswith(DOCX_SIGNATURE):
        if extension != ".docx":
            raise UnsupportedDocumentError(
                "The file content is DOCX, but the filename does not have a .docx extension."
            )
        return "docx"

    if data.startswith(OLE_SIGNATURE):
        raise EncryptedDocumentError(
            "The document is encrypted or in a legacy binary format and cannot be parsed."
        )

    raise CorruptDocumentError(
        "The document content is corrupt or is not a valid PDF or DOCX file."
    )


def _parse_pdf(data: bytes) -> ParsedDocument:
    document = None
    try:
        document = fitz.open(stream=data, filetype="pdf")
        if document.is_encrypted:
            raise EncryptedDocumentError(
                "The PDF is encrypted and requires credentials to open."
            )

        text_parts: list[str] = []
        has_images = False
        for page in document:
            page_text = page.get_text("text")
            if page_text and page_text.strip():
                text_parts.append(page_text.strip())
            if page.get_images(full=True):
                has_images = True

        text = "\n\n".join(text_parts).strip()
        if not text:
            if has_images:
                raise ScannedPdfError(
                    "The PDF appears to be scanned and contains no OCR text."
                )
            raise EmptyDocumentError(
                "The PDF contains no readable text."
            )

        return ParsedDocument(
            text=text,
            document_type="pdf",
            page_count=document.page_count,
        )
    except EncryptedDocumentError:
        raise
    except ScannedPdfError:
        raise
    except EmptyDocumentError:
        raise
    except (fitz.FileDataError, fitz.EmptyFileError, RuntimeError, ValueError) as error:
        raise CorruptDocumentError("The PDF is corrupt or cannot be opened.") from error
    finally:
        if document is not None:
            document.close()


def _parse_docx(data: bytes) -> ParsedDocument:
    try:
        document = Document(BytesIO(data))
    except (BadZipFile, PackageNotFoundError, OSError, ValueError) as error:
        raise CorruptDocumentError("The DOCX is corrupt or cannot be opened.") from error

    try:
        parts: list[str] = []
        for paragraph in document.paragraphs:
            if paragraph.text.strip():
                parts.append(paragraph.text.strip())

        for table in document.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))

        text = "\n".join(parts).strip()
        if not text:
            raise EmptyDocumentError("The DOCX contains no readable text.")

        return ParsedDocument(text=text, document_type="docx")
    except EmptyDocumentError:
        raise
    except (AttributeError, TypeError, ValueError) as error:
        raise CorruptDocumentError("The DOCX is corrupt or cannot be opened.") from error


def parse_resume_document(
    filename: str,
    data: bytes,
    content_type: str | None = None,
    max_size_bytes: int = DEFAULT_MAX_UPLOAD_SIZE_BYTES,
) -> ParsedDocument:
    """Parse an uploaded PDF or DOCX from memory and return only extracted text."""

    if max_size_bytes <= 0:
        raise ValueError("max_size_bytes must be greater than zero")
    if len(data) > max_size_bytes:
        raise DocumentTooLargeError(
            f"The document exceeds the {max_size_bytes}-byte upload limit."
        )

    extension = _validate_filename(filename)
    _validate_media_type(content_type, extension)
    content_type_detected = _detect_content_type(data, extension)

    if content_type_detected == "pdf":
        return _parse_pdf(data)
    return _parse_docx(data)
