import unittest
from pathlib import Path

import pymupdf as fitz
from docx import Document

from resume_analyzer.services.parsing import (
    CorruptDocumentError,
    DocumentTooLargeError,
    EmptyDocumentError,
    EncryptedDocumentError,
    ScannedPdfError,
    UnsupportedDocumentError,
    parse_resume_document,
)


FIXTURE_DIR = Path(__file__).resolve().parents[1] / "fixtures"


class ResumeParsingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.valid_pdf = (FIXTURE_DIR / "synthetic_resume.pdf").read_bytes()
        cls.valid_docx = (FIXTURE_DIR / "synthetic_resume.docx").read_bytes()

    def test_extracts_text_from_pdf(self) -> None:
        parsed = parse_resume_document(
            "resume.pdf",
            self.valid_pdf,
            "application/pdf",
        )

        self.assertEqual(parsed.document_type, "pdf")
        self.assertIn("Synthetic Candidate", parsed.text)
        self.assertIn("Python", parsed.text)
        self.assertEqual(parsed.page_count, 1)

    def test_extracts_text_and_table_from_docx(self) -> None:
        parsed = parse_resume_document(
            "resume.docx",
            self.valid_docx,
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )

        self.assertEqual(parsed.document_type, "docx")
        self.assertIn("Synthetic Candidate", parsed.text)
        self.assertIn("Python", parsed.text)

    def test_rejects_unsupported_extension(self) -> None:
        with self.assertRaises(UnsupportedDocumentError):
            parse_resume_document("resume.txt", b"plain text", "text/plain")

    def test_rejects_mismatched_media_type(self) -> None:
        with self.assertRaises(UnsupportedDocumentError):
            parse_resume_document("resume.pdf", self.valid_pdf, "text/plain")

    def test_rejects_mismatched_extension_and_content(self) -> None:
        with self.assertRaises(UnsupportedDocumentError):
            parse_resume_document("resume.docx", self.valid_pdf)

    def test_rejects_file_over_size_limit(self) -> None:
        with self.assertRaises(DocumentTooLargeError):
            parse_resume_document("resume.pdf", self.valid_pdf, max_size_bytes=100)

    def test_rejects_empty_bytes(self) -> None:
        with self.assertRaises(EmptyDocumentError):
            parse_resume_document("resume.pdf", b"", "application/pdf")

    def test_rejects_corrupt_pdf(self) -> None:
        with self.assertRaises(CorruptDocumentError):
            parse_resume_document("resume.pdf", b"%PDF-corrupt", "application/pdf")

    def test_rejects_corrupt_docx(self) -> None:
        with self.assertRaises(CorruptDocumentError):
            parse_resume_document(
                "resume.docx",
                b"PK\x03\x04corrupt",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )

    def test_rejects_encrypted_ole_document(self) -> None:
        encrypted_ole_prefix = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 100
        with self.assertRaises(EncryptedDocumentError):
            parse_resume_document("resume.docx", encrypted_ole_prefix)

    def test_rejects_encrypted_pdf(self) -> None:
        document = fitz.open()
        page = document.new_page()
        page.insert_text((72, 72), "Encrypted synthetic resume")
        try:
            pdf_bytes = document.tobytes(
                encryption=fitz.PDF_ENCRYPT_AES_256,
                owner_pw="owner-secret",
                user_pw="user-secret",
            )
        finally:
            document.close()

        with self.assertRaises(EncryptedDocumentError):
            parse_resume_document("resume.pdf", pdf_bytes)

    def test_rejects_empty_pdf(self) -> None:
        document = fitz.open()
        document.new_page()
        try:
            pdf_bytes = document.tobytes()
        finally:
            document.close()

        with self.assertRaises(EmptyDocumentError):
            parse_resume_document("resume.pdf", pdf_bytes)

    def test_rejects_scanned_pdf_as_ocr_required(self) -> None:
        document = fitz.open()
        page = document.new_page(width=120, height=120)
        pixmap = fitz.Pixmap(fitz.csRGB, 12, 12, b"\xff" * 432, 0)
        page.insert_image(page.rect, pixmap=pixmap)
        try:
            pdf_bytes = document.tobytes()
        finally:
            document.close()

        with self.assertRaisesRegex(ScannedPdfError, "scanned|OCR"):
            parse_resume_document("resume.pdf", pdf_bytes)

    def test_rejects_empty_docx(self) -> None:
        document = Document()
        output = __import__("io").BytesIO()
        document.save(output)

        with self.assertRaises(EmptyDocumentError):
            parse_resume_document("resume.docx", output.getvalue())

    def test_rejects_zero_max_size_configuration(self) -> None:
        with self.assertRaises(ValueError):
            parse_resume_document("resume.pdf", self.valid_pdf, max_size_bytes=0)


if __name__ == "__main__":
    unittest.main()
