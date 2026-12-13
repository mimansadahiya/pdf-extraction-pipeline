import csv
from pathlib import Path

import pytest

from src.extraction import PageRecord, extract_pdf_pages, make_document_id


ROOT = Path(__file__).resolve().parents[1]


def test_bronze_page_records_validate():
    pages_path = ROOT / "data/bronze/extracted_pages.jsonl"
    assert pages_path.is_file()
    with pages_path.open(encoding="utf-8") as pages_file:
        pages = [PageRecord.model_validate_json(line) for line in pages_file]
    with (ROOT / "data/bronze/document_metadata.csv").open(
        encoding="utf-8", newline=""
    ) as metadata_file:
        expected_pages = sum(
            int(row["page_count"])
            for row in csv.DictReader(metadata_file)
            if row["page_count"]
        )
    assert len(pages) == expected_pages
    assert all(page.page_number >= 1 and page.source_file for page in pages)


def test_missing_pdf_is_logged_and_returns_no_pages(tmp_path):
    failures = []
    records = extract_pdf_pages(
        tmp_path / "missing.pdf",
        tmp_path,
        "DOC-TEST",
        "Unclassified",
        failures,
    )
    assert records == []
    assert len(failures) == 1
    assert failures[0]["stage"] == "text_extraction"
    assert failures[0]["source_file"] == "missing.pdf"


def test_document_id_is_stable():
    assert make_document_id("data/raw/drawings/M600_HVAC_Schedules.pdf") == make_document_id(
        "data/raw/drawings/M600_HVAC_Schedules.pdf"
    )


def test_page_schema_rejects_zero_page_number():
    record = {
        "document_id": "DOC-TEST",
        "source_file": "sample.pdf",
        "source_path": "data/raw/sample.pdf",
        "document_type": "Drawing",
        "page_number": 0,
        "extracted_text": "",
        "needs_ocr": True,
    }
    with pytest.raises(ValueError):
        PageRecord.model_validate(record)
