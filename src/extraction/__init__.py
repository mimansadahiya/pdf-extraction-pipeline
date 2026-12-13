"""Reusable PDF extraction functions and validated records."""

from .models import (
    CleanPageRecord,
    DocumentMetadataRecord,
    EquipmentFindingRecord,
    ExtractionFailure,
    ExtractedTableRecord,
    PageInspectionRecord,
    PageRecord,
    SubmittalRecord,
    SubmittalStatusRecord,
    TableCellRecord,
    UFGSPartRecord,
)
from .pdf_reader import (
    extract_pdf_pages,
    extract_pdf_tables,
    infer_category,
    infer_document_type,
    inspect_pdf,
    log_failure,
    make_document_id,
)

__all__ = [
    "CleanPageRecord",
    "DocumentMetadataRecord",
    "EquipmentFindingRecord",
    "ExtractionFailure",
    "ExtractedTableRecord",
    "PageInspectionRecord",
    "PageRecord",
    "SubmittalRecord",
    "SubmittalStatusRecord",
    "TableCellRecord",
    "UFGSPartRecord",
    "extract_pdf_pages",
    "extract_pdf_tables",
    "infer_category",
    "infer_document_type",
    "inspect_pdf",
    "log_failure",
    "make_document_id",
]
