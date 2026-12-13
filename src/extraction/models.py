"""Pydantic schemas for Bronze PDF extraction records."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class PageRecord(BaseModel):
    """Selectable text and lineage for one source PDF page."""

    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(min_length=1)
    source_file: str = Field(min_length=1)
    source_path: str = Field(min_length=1)
    document_type: str = Field(min_length=1)
    page_number: int = Field(ge=1)
    extracted_text: str
    needs_ocr: bool


class PageInspectionRecord(BaseModel):
    """Selectable-text availability for one page."""

    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(min_length=1)
    source_file: str = Field(min_length=1)
    source_path: str = Field(min_length=1)
    document_type: str = Field(min_length=1)
    page_number: int = Field(ge=1)
    has_selectable_text: bool
    text_character_count: int = Field(ge=0)
    needs_ocr: bool


class ExtractedTableRecord(BaseModel):
    """One pdfplumber table with its source location."""

    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(min_length=1)
    source_file: str = Field(min_length=1)
    source_path: str = Field(min_length=1)
    document_type: str = Field(min_length=1)
    page_number: int = Field(ge=1)
    table_index: int = Field(ge=1)
    rows: list[list[str | None]]


class DocumentMetadataRecord(BaseModel):
    """Document-level source metadata written to the Bronze CSV."""

    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(min_length=1)
    source_file: str = Field(min_length=1)
    source_path: str = Field(min_length=1)
    document_type: str = Field(min_length=1)
    document_category: str = Field(min_length=1)
    file_size_bytes: int = Field(ge=0)
    page_count: int | None = Field(default=None, ge=0)
    inspection_status: str
    inspection_error: str | None = None
    pdf_metadata: dict[str, Any] = Field(default_factory=dict)
    processing_errors: list[dict[str, Any]] = Field(default_factory=list)


class ExtractionFailure(BaseModel):
    """A PDF operation error retained with source and stage information."""

    model_config = ConfigDict(extra="forbid")

    stage: str = Field(min_length=1)
    source_file: str = Field(min_length=1)
    source_path: str = Field(min_length=1)
    page_number: int | None = Field(default=None, ge=1)
    error_type: str = Field(min_length=1)
    error_message: str


class CleanPageRecord(BaseModel):
    """Cleaned text for one non-OCR source page."""

    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(min_length=1)
    source_file: str = Field(min_length=1)
    source_path: str = Field(min_length=1)
    document_type: str = Field(min_length=1)
    page_number: int = Field(ge=1)
    cleaned_text: str
    needs_ocr: bool = False


class UFGSPartRecord(BaseModel):
    """One parsed body section from a UFGS specification."""

    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(min_length=1)
    source_file: str = Field(min_length=1)
    source_path: str = Field(min_length=1)
    document_type: str = "Specification"
    part_number: int = Field(ge=1, le=3)
    part_title: str = Field(min_length=1)
    start_page: int = Field(ge=1)
    end_page: int = Field(ge=1)
    extracted_text: str
    page_segments: list[dict[str, Any]]


class TableCellRecord(BaseModel):
    """One non-empty cell flattened from a Bronze table."""

    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(min_length=1)
    source_file: str = Field(min_length=1)
    source_path: str = Field(min_length=1)
    document_type: str = Field(min_length=1)
    page_number: int = Field(ge=1)
    table_index: int = Field(ge=1)
    row_number: int = Field(ge=1)
    column_number: int = Field(ge=1)
    cell_value: str = Field(min_length=1)


class SubmittalRecord(BaseModel):
    """One submittal item copied from a UFGS Part 1 register."""

    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(min_length=1)
    source_file: str = Field(min_length=1)
    source_path: str = Field(min_length=1)
    document_type: str = "Specification"
    page_number: int = Field(ge=1)
    specification_section: str = Field(min_length=1)
    submittal_code: str = Field(min_length=1)
    submittal_category: str = Field(min_length=1)
    item_text: str = Field(min_length=1)


class SubmittalStatusRecord(BaseModel):
    """Coverage status for one UFGS Part 1 submittal section."""

    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(min_length=1)
    source_file: str = Field(min_length=1)
    source_path: str = Field(min_length=1)
    status: Literal[
        "items_extracted",
        "requirements_referenced_elsewhere",
        "register_heading_missing",
        "heading_found_no_items",
    ]
    page_number: int | None = Field(default=None, ge=1)
    evidence: str = ""
    submittal_item_count: int = Field(ge=0)


class EquipmentFindingRecord(BaseModel):
    """Source-local equipment tag or key-spec evidence."""

    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(min_length=1)
    source_file: str = Field(min_length=1)
    source_path: str = Field(min_length=1)
    document_type: str = Field(min_length=1)
    page_number: int = Field(ge=1)
    finding_type: str = Field(min_length=1)
    field: str = Field(min_length=1)
    value: str = Field(min_length=1)
