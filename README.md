# Engineering Document Intelligence

This project turns UFGS specifications, Maplewood Public Library drawings, and manufacturer equipment datasheets into traceable data layers. Each record stays linked to its own PDF and page; equipment references are not matched across separate documents.

```text
Raw PDFs -> Bronze -> Silver -> Gold
```

## Pipeline results

![Bronze summary](assets/bronze_summary.png)

![Silver summary](assets/silver_summary.png)

![Gold summary](assets/gold_summary.png)

- **Bronze:** 17 PDFs, 746 pages, and 5,579 extracted table candidates.
- **Silver:** 746 pages kept; 0 OCR flags; 29 UFGS body Parts found; 39,034 non-empty table cells saved; 27,745 blank cells omitted.
- **Gold:** 572 UFGS submittal item lines, 21 tag candidates in `M201.pdf` and `M600.pdf`, and 903 key-spec evidence lines. `submittal_register_status.csv` records coverage for all 11 specifications.
- **Not accounted for:** no Part 3 body heading in `UFGS 26 23 00.pdf`, `UFGS 26 24 13.pdf`, `UFGS 23 09 13.pdf`, or `UFGS 23 21 23.pdf`. `UFGS 23 09 13.pdf` refers submittals to Section 23 09 00 instead of listing local items. No tag candidates in `E221.pdf`, `98446676_07_2026_CR_1-64_DB_NEMA_English_online.pdf`, `CTV-PRC021H-EN_11232026.pdf`, or `three-phase-pad-mounted-compartmental-type-transformer-ca202003en.pdf`; no key-spec lines in `E221.pdf` or `M201.pdf`. No OCR flags, zero-table PDFs, or extraction failures.
- The inventory lists 1 of 17 PDFs. The other 16 are reported as unregistered; the inventory is not changed.

Table extraction is layout-based, so review the flattened cells before treating them as verified tables. Gold tag and spec matches are text evidence with source lineage, not cross-document equipment matches.

## Run

Install dependencies with `pip install -r requirements.txt`. Run `01_pdf_ingestion_extraction.ipynb`, then `notebooks/02_silver_cleaning.ipynb` and `notebooks/03_gold_extraction.ipynb` from the project root. Each notebook ends with `assert` checks and a skipped-data summary. Run the module tests with `pytest -q`.
