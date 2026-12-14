# Engineering Document Intelligence Pipeline

This project demonstrates a local Python pipeline that turns public construction PDFs into searchable, traceable CSV and JSON records. It helps a reviewer find submittal requirements, equipment-tag-like text, and key specification evidence, while keeping each result tied to its source PDF and page.

This helps project teams find equipment and submittal requirements without reading every page.

## Why it matters

- Careful by design: each PDF is processed on its own, and equipment is not linked across documents.

The pipeline does not infer engineering correctness or match equipment across documents. It reports text evidence only.

## Project scope

The repository contains 17 public sample PDFs:

- 11 UFGS specifications: 5 HVAC, 4 electrical, and 2 concrete
- 3 public construction drawings: M201 Mechanical Floor Plan, M600 HVAC Schedules, and E221 Electrical Power Plan
- 3 manufacturer datasheets: Trane CenTraVac water-cooled chillers, Grundfos CR/CRI/CRN pumps, and Eaton three-phase pad-mounted transformers

The UFGS PDFs are public documents collected from the WBDG UFGS library. The existing README and repository records identify the three public drawing sheets as a Maplewood Public Library bid drawing set. The repository metadata identifies the manufacturer PDFs as public Trane, Grundfos, and Eaton datasheets/catalogs.

The exact public URLs for the Maplewood drawings and manufacturer datasheets are not recorded. The inventory records that the source URL needs to be added. It does not invent an URL. These PDFs are demonstration samples: they are not assumed to belong to one real construction project, and no cross-document equipment match is claimed.

The inventory mismatch was corrected in `data/reference/document_inventory.csv`. It now has one row for each of the 17 raw PDFs, with the document ID matching the stable path-based Bronze ID.

## Python libraries

- **PyMuPDF (`pymupdf`)** opens PDFs, reads PDF metadata, and extracts selectable text and page-level information.
- **pdfplumber** extracts layout-based table candidates page by page.
- **pandas** builds tabular discovery, metadata, table-cell, submittal, and findings datasets.
- **Pydantic** validates page, table, metadata, cleaning, UFGS Part, submittal, and equipment-finding records before they are written.
- **Matplotlib** creates the four PNG charts in `docs/images/`.
- **pytest** runs the focused repository tests.

The implementation does not use an LLM, generative AI, OCR library, database, or cloud service.

## Extraction workflow

Raw PDFs -> Bronze -> Silver -> Gold

Built in Python with PyMuPDF, pdfplumber, pandas and Pydantic. Microsoft Fabric is a planned next step and is not implemented yet.

1. The first notebook discovers every PDF under `data/raw/` and assigns a stable document ID.
2. PyMuPDF inspects the PDF and extracts one text record per page.
3. pdfplumber extracts table candidates for each page.
4. The results are validated and written to Bronze.
5. The Silver notebook removes likely repeated edge/header lines, separates pages that need OCR, parses UFGS Part 1/2/3 body sections, and flattens non-empty table cells.
6. The Gold notebook extracts UFGS submittal item lines, equipment-tag-like candidates, and key-specification evidence lines using regular expressions.
7. The chart module recalculates summary counts and checks them against the saved Bronze, Silver, and Gold outputs.

## Data layers

### Bronze

Bronze is source-preserving extraction:

- PDF metadata and file information
- One selectable-text record for every page
- Page-level selectable-text availability and OCR flags
- pdfplumber table candidates
- Processing failures and source lineage

### Silver

Silver cleans and organizes the extracted Bronze records:

- Whitespace-normalized page text
- Repeated page-edge/header/footer lines removed where possible
- OCR candidates separated from cleaned pages
- UFGS specification text segmented into detected body Parts
- Every non-empty table cell flattened into a row with page, table, row, and column lineage

Table extraction is layout-based and table candidates can include false positives. Non-empty table cells are flattened data, not independently verified engineering tables.

### Gold

Gold contains narrowly targeted regex findings:

- Submittal item lines copied from UFGS Part 1 SD sections
- Coverage status for all 11 UFGS Part 1 submittal sections
- Equipment-tag candidates in drawings and datasheets
- Lines containing selected keywords such as capacity, voltage, flow, pressure, power, refrigerant, model, efficiency, or series

These are source-local text findings. They are not verified engineering conclusions, and an identical code or value in separate PDFs is not treated as a cross-document match.

## Verified current outputs

![Six project counts: PDFs processed, pages processed, OCR flags, submittal item lines, equipment tag candidates, and key-spec evidence lines](docs/images/big_numbers.png)

- 17 PDFs and 746 pages were discovered and processed.
- 0 pages were set aside for OCR.
- 29 UFGS body Part records were found.
- 4 specifications have no detected Part 3 body heading:
  - `UFGS_26_23_00_Low_Voltage_Switchgear.pdf`
  - `UFGS_26_24_13_Switchboards.pdf`
  - `UFGS_23_09_13_Instrumentation_and_Control_Devices_for_HVAC.pdf`
  - `UFGS_23_21_23_Hydronic_Pumps.pdf`
- 5,579 table candidates were extracted.
- 39,034 non-empty table cells were written to `data/silver/tables_flat.csv`; 27,745 blank cells were omitted.
- 572 submittal item rows were written to `data/gold/submittal_register.csv`.
- 21 equipment-tag candidates were written. The regex candidates occur in M201 and M600; no candidates were found in E221 or the three datasheets.
- 903 key-specification evidence lines were written.
- 595 of the 903 evidence lines come from the Trane datasheet.
- No key-specification evidence was found in E221 or M201.
- 0 PDF extraction failures and 0 PDFs with zero extracted tables were recorded.

Submittal coverage is retained in `data/gold/submittal_register_status.csv`. Ten specifications have local extracted item rows. `UFGS_23_09_13_Instrumentation_and_Control_Devices_for_HVAC.pdf` instead explicitly refers submittal requirements to Section 23 09 00.

## Reporting charts

![Submittal counts by SD category](docs/images/submittals_by_category.png)

![UFGS Part coverage](docs/images/spec_parts_found.png)

![Key-specification evidence by PDF](docs/images/key_spec_evidence_by_pdf.png)

## Testing and validation

Executed:

- `python -m scripts.verify_pipeline` passed all 9 verification groups.
- `pytest -q` passed 4 tests.
- All 3 notebooks executed successfully in intended order through the verification script's code-cell runner.
- Re-running the notebooks produced unchanged Bronze, Silver, and Gold row/list counts and unchanged output file hashes.
- Pydantic model validation passed for 746 Bronze pages, 746 cleaned pages, 29 UFGS Part records, 39,034 flattened table cells, 572 submittal records, 11 submittal-status records, and 924 equipment findings.
- The verification script confirmed the 17 raw PDFs, source lineage, 746-page consistency, Gold document isolation, readable outputs, chart files, and summary/count consistency.
- Existing extracted records were manually visually reviewed against the PDFs for a qualitative spot check.

Not run:

- OCR performance testing, because no pages were flagged at the current 20-character threshold.
- Independent engineering correctness or a measured extraction accuracy score.
- Cross-document engineering reconciliation.
- Notebook execution in a live Jupyter kernel or a cloud deployment test.

The manual visual review is qualitative. No accuracy percentage is asserted.

## Current limitations

- Table candidates are layout detections and may contain false positives.
- Part detection depends on repeated readable `PART 1/2/3` headings and may miss visual or lightly extracted headings.
- Submittal extraction uses section and SD-line patterns; it can miss formatting variants.
- Equipment tags and key-spec lines are regex evidence, not normalized equipment records.
- OCR is not implemented. The project currently relies on selectable text.
- The exact source URLs for drawings and manufacturer datasheets need to be added.
- Microsoft Fabric has not been implemented.

The Bronze/Silver/Gold folder organization is designed to support a possible future Lakehouse workflow, but this repository is local-only and has not been deployed to Fabric.

## Future work

Priority improvements:

1. Add exact source URLs and collection dates to `document_inventory.csv`.
2. Improve submittal and UFGS Part parsing for heading and formatting variants.
3. Add precision review for table candidates and equipment/key-spec regex findings.
4. Add OCR only if newly collected PDFs have low-text or image-only pages.
5. Add stronger automated tests for Silver section boundaries and Gold model counts.
6. Consider a later Fabric Lakehouse deployment only if the project owner wants cloud hosting.

## How to run

1. Create or activate the project environment and install `requirements.txt`.
2. From the project root, run `01_pdf_ingestion_extraction.ipynb`.
3. Run `notebooks/02_silver_cleaning.ipynb`.
4. Run `notebooks/03_gold_extraction.ipynb`.
5. Run `python -m scripts.verify_pipeline`.

Tests pass.
