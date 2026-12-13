# Engineering Document Intelligence

Turns long construction PDFs into searchable, traceable data.

## What it does

The pipeline reads UFGS specifications, the Maplewood Public Library bid drawings, and equipment datasheets. It extracts document text, tables, submittal requirements (what must be sent in for approval), and equipment tags into CSV and JSON files. Each result stays connected to its source PDF so a project team can check it.

## Results at a glance

![Six project counts: PDFs processed, pages processed, OCR flags, submittal item lines, equipment tag candidates, and key-spec evidence lines](docs/images/big_numbers.png)

It read 17 PDFs and kept all 746 pages. No pages were flagged for OCR.

## What we found

The longest bar shows which submittal category has the most extracted item lines.

![Submittal item lines by SD category, sorted from most to fewest](docs/images/submittals_by_category.png)

Closeout submittals account for 318 of 572 lines (56%), the largest category. This gives the project team a clear starting point for reviewing submission requirements.

## Why it matters

- **Traceable:** every row keeps its PDF name and page number.
- **Careful by design:** each PDF is processed on its own, and equipment is never guessed or linked across documents.
- **Ready to use:** outputs are CSV and JSON that open in Excel or feed dashboards.

## How it works

Raw PDFs -> Bronze (everything extracted) -> Silver (cleaned up) -> Gold (findings ready to use)

Behind the scenes, the pipeline found 29 UFGS body Parts and 5,579 table candidates. It wrote 39,034 non-empty table cells and omitted 27,745 blank cells.

## What to know before relying on it

### Part coverage

The bars compare how often each UFGS Part body heading was found across the specifications.

![Part 1 and Part 2 headings were found in every specification; Part 3 was found in 7 of 11](docs/images/spec_parts_found.png)

Four specifications have no Part 3 body heading: `UFGS_26_23_00_Low_Voltage_Switchgear.pdf`, `UFGS_26_24_13_Switchboards.pdf`, `UFGS_23_09_13_Instrumentation_and_Control_Devices_for_HVAC.pdf`, and `UFGS_23_21_23_Hydronic_Pumps.pdf`. `UFGS_23_09_13_Instrumentation_and_Control_Devices_for_HVAC.pdf` refers submittals to Section 23 09 00 instead of listing local items.

### Evidence coverage

The chart includes every PDF; the full filename and its line count are shown, including zeros.

![Key-spec evidence lines by full PDF filename, sorted from most to fewest](docs/images/key_spec_evidence_by_pdf.png)

`CTV-PRC021H-EN_CenTraVac_Water_Cooled_Chillers_Symbio_Controls.pdf` contains 595 of 903 key-spec evidence lines (65.9%). The 21 equipment tag candidates were found in `M201_Floor_Plans_Mechanical.pdf` and `M600_HVAC_Schedules.pdf`.

No tag candidates were found in `E221_Floor_Plans_Power.pdf`, `98446676_CR_CRI_CRN_1-64_Vertical_Multistage_Centrifugal_Pumps.pdf`, `CTV-PRC021H-EN_CenTraVac_Water_Cooled_Chillers_Symbio_Controls.pdf`, or `CA202003EN_Three_Phase_Pad_Mounted_Compartmental_Type_Transformer.pdf`. No key-spec lines were found in `E221_Floor_Plans_Power.pdf` or `M201_Floor_Plans_Mechanical.pdf`.

### Tables

Table extraction is based on page layout. Review the flattened cells before treating them as verified tables.

### Matches

Tag and key-spec matches are text evidence with source lineage, not verified engineering conclusions or cross-document equipment matches.

### Inventory and coverage

`document_inventory.csv` now points to the renamed M600 drawing and still lists 1 of the 17 PDFs. The other 16 are reported as unregistered. `submittal_register_status.csv` records coverage for all 11 specifications. There were 0 OCR flags, 0 PDFs with no extracted tables, and 0 extraction failures.

## How to run it

For the technical team:

1. Install dependencies with `pip install -r requirements.txt`.
2. From the project root, run `01_pdf_ingestion_extraction.ipynb`, then `notebooks/02_silver_cleaning.ipynb`, then `notebooks/03_gold_extraction.ipynb`.
3. Each notebook ends with `assert` checks and a skipped-data summary. Run the tests with `pytest -q`.
