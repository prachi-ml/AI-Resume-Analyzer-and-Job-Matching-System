"""Application services and external-service adapters."""

from resume_analyzer.services.parsing import (
    CorruptDocumentError,
    DocumentTooLargeError,
    EmptyDocumentError,
    EncryptedDocumentError,
    ParsedDocument,
    ParseDocumentError,
    ScannedPdfError,
    UnsupportedDocumentError,
    parse_resume_document,
)
from resume_analyzer.services.extraction import (
    compare_resume_to_job,
    extract_job_requirements,
    extract_resume,
)
from resume_analyzer.services.matching import calculate_baseline_match
from resume_analyzer.services.skills import DEFAULT_SKILL_CATALOG, SkillCatalog

__all__ = [
    "CorruptDocumentError",
    "DocumentTooLargeError",
    "EmptyDocumentError",
    "EncryptedDocumentError",
    "ParsedDocument",
    "ParseDocumentError",
    "ScannedPdfError",
    "UnsupportedDocumentError",
    "parse_resume_document",
    "SkillCatalog",
    "DEFAULT_SKILL_CATALOG",
    "extract_resume",
    "extract_job_requirements",
    "compare_resume_to_job",
    "calculate_baseline_match",
]
