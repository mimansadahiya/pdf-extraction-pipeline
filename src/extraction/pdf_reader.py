"""PDF inventory, metadata inspection, page text, and table extraction."""

import hashlib
from pathlib import Path
from typing import Any

import pdfplumber
import pymupdf

from .models import (
    ExtractionFailure,
    ExtractedTableRecord,
    PageInspectionRecord,
    PageRecord,
)


def infer_document_type(category: str) -> str:
    """Map a raw folder category to a broad document type."""
    return {
        "specifications": "Specification",
        "drawings": "Drawing",
        "equipment_datasheets": "Equipment datasheet",
    }.get(category, "Unclassified")


def infer_category(pdf_path: Path, raw_dir: Path) -> str:
    """Return the first source folder under data/raw."""
    relative = Path(pdf_path).relative_to(raw_dir)
    return relative.parts[0] if len(relative.parts) > 1 else "Unclassified"


def make_document_id(relative_path: str) -> str:
    """Create the same stable path-based ID used in the existing Bronze files."""
    digest = hashlib.sha256(relative_path.casefold().encode("utf-8")).hexdigest()[:12].upper()
    return f"DOC-{digest}"


def _relative_path(path: Path, project_root: Path) -> str:
    try:
        return path.resolve().relative_to(project_root.resolve()).as_posix()
    except ValueError:
        return str(path)


def log_failure(
    failures: list[dict[str, Any]],
    stage: str,
    path: Path,
    project_root: Path,
    error: Exception,
    page_number: int | None = None,
) -> None:
    failures.append(
        ExtractionFailure(
            stage=stage,
            source_file=path.name,
            source_path=_relative_path(path, project_root),
            page_number=page_number,
            error_type=type(error).__name__,
            error_message=str(error),
        ).model_dump()
    )


def inspect_pdf(
    pdf_path: Path,
    project_root: Path,
    document_id: str,
    document_type: str,
    failure_log: list[dict[str, Any]],
    ocr_text_threshold: int = 20,
) -> dict[str, Any]:
    """Return PDF metadata and one validated text-availability record per page."""
    pdf_path = Path(pdf_path)
    relative = _relative_path(pdf_path, project_root)
    result: dict[str, Any] = {
        "document_id": document_id,
        "source_file": pdf_path.name,
        "source_path": relative,
        "document_type": document_type,
        "page_count": None,
        "pdf_metadata": {},
        "inspection_status": "failed",
        "inspection_error": None,
        "page_rows": [],
    }
    try:
        with pymupdf.open(pdf_path) as document:
            result["page_count"] = len(document)
            result["pdf_metadata"] = document.metadata or {}
            for page_number, page in enumerate(document, start=1):
                try:
                    text = page.get_text("text") or ""
                except Exception as error:
                    log_failure(failure_log, "metadata_inspection", pdf_path, project_root, error, page_number)
                    continue
                character_count = len(text.strip())
                page_row = PageInspectionRecord(
                    document_id=document_id,
                    source_file=pdf_path.name,
                    source_path=relative,
                    document_type=document_type,
                    page_number=page_number,
                    has_selectable_text=character_count > 0,
                    text_character_count=character_count,
                    needs_ocr=character_count < ocr_text_threshold,
                )
                result["page_rows"].append(page_row.model_dump())
        result["inspection_status"] = "success"
    except Exception as error:
        result["inspection_error"] = f"{type(error).__name__}: {error}"
        log_failure(failure_log, "metadata_inspection", pdf_path, project_root, error)
    return result


def extract_pdf_pages(
    pdf_path: Path,
    project_root: Path,
    document_id: str,
    document_type: str,
    failure_log: list[dict[str, Any]],
    ocr_text_threshold: int = 20,
) -> list[dict[str, Any]]:
    """Extract selectable text and validate one Bronze record per PDF page."""
    pdf_path = Path(pdf_path)
    relative = _relative_path(pdf_path, project_root)
    records = []
    current_page = None
    try:
        with pymupdf.open(pdf_path) as document:
            for current_page, page in enumerate(document, start=1):
                try:
                    text = page.get_text("text") or ""
                    record = PageRecord(
                        document_id=document_id,
                        source_file=pdf_path.name,
                        source_path=relative,
                        document_type=document_type,
                        page_number=current_page,
                        extracted_text=text,
                        needs_ocr=len(text.strip()) < ocr_text_threshold,
                    )
                    records.append(record.model_dump())
                except Exception as error:
                    log_failure(failure_log, "text_extraction", pdf_path, project_root, error, current_page)
    except Exception as error:
        log_failure(failure_log, "text_extraction", pdf_path, project_root, error, current_page)
    return records


def extract_pdf_tables(
    pdf_path: Path,
    project_root: Path,
    document_id: str,
    document_type: str,
    failure_log: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Extract each table separately and log page/document failures."""
    pdf_path = Path(pdf_path)
    relative = _relative_path(pdf_path, project_root)
    records = []
    try:
        with pdfplumber.open(pdf_path) as document:
            for page_number, page in enumerate(document.pages, start=1):
                try:
                    tables = page.extract_tables() or []
                except Exception as error:
                    log_failure(failure_log, "table_extraction", pdf_path, project_root, error, page_number)
                    continue
                for table_index, rows in enumerate(tables, start=1):
                    if rows is None:
                        continue
                    record = ExtractedTableRecord(
                        document_id=document_id,
                        source_file=pdf_path.name,
                        source_path=relative,
                        document_type=document_type,
                        page_number=page_number,
                        table_index=table_index,
                        rows=rows,
                    )
                    records.append(record.model_dump())
    except Exception as error:
        log_failure(failure_log, "table_extraction", pdf_path, project_root, error)
    return records
