"""Run with the project environment: python -m scripts.verify_pipeline."""

import csv
import hashlib
import io
import json
import re
import subprocess
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from IPython.display import display


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
NOTEBOOKS = (
    ROOT / "01_pdf_ingestion_extraction.ipynb",
    ROOT / "notebooks/02_silver_cleaning.ipynb",
    ROOT / "notebooks/03_gold_extraction.ipynb",
)
RESULTS = []


def report(name, passed, detail):
    RESULTS.append(passed)
    print(f"[{'PASS' if passed else 'FAIL'}] {name}: {detail}")


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def source_hashes():
    files = sorted(
        path
        for path in (ROOT / "data/raw").rglob("*")
        if path.is_file() and path.suffix.lower() == ".pdf"
    )
    files.append(ROOT / "data/reference/document_inventory.csv")
    return {path: sha256(path) for path in files if path.is_file()}


def add_json_list_counts(value, prefix, counts):
    if isinstance(value, dict):
        for key, child in value.items():
            name = f"{prefix}.{key}"
            if isinstance(child, list):
                counts[name] = counts.get(name, 0) + len(child)
            add_json_list_counts(child, name, counts)


def output_row_counts():
    counts = {}
    for folder in ("bronze", "silver", "gold"):
        for path in sorted((ROOT / "data" / folder).rglob("*")):
            if not path.is_file():
                continue
            name = path.relative_to(ROOT).as_posix()
            if path.suffix == ".csv":
                with path.open(encoding="utf-8", newline="") as file:
                    counts[name] = sum(1 for _ in csv.DictReader(file))
            elif path.suffix == ".jsonl":
                with path.open(encoding="utf-8") as file:
                    counts[name] = sum(1 for line in file if line.strip())
            elif path.suffix == ".json":
                nested_counts = {}
                add_json_list_counts(
                    json.loads(path.read_text(encoding="utf-8")), name, nested_counts
                )
                counts.update(nested_counts)
    return counts


def output_hashes():
    files = []
    for folder in ("bronze", "silver", "gold"):
        files.extend(
            path
            for path in (ROOT / "data" / folder).rglob("*")
            if path.is_file() and path.suffix in {".csv", ".json", ".jsonl"}
        )
    return {
        path.relative_to(ROOT).as_posix(): sha256(path)
        for path in sorted(files)
    }


def execute_notebook(path):
    notebook = json.loads(path.read_text(encoding="utf-8"))
    namespace = {"__name__": "__main__", "display": display}
    captured_out, captured_err = io.StringIO(), io.StringIO()
    try:
        with redirect_stdout(captured_out), redirect_stderr(captured_err):
            for number, cell in enumerate(notebook["cells"], start=1):
                if cell.get("cell_type") != "code":
                    continue
                source = "".join(cell.get("source", []))
                if any(line.lstrip().startswith(("%", "!")) for line in source.splitlines()):
                    raise ValueError(f"unsupported notebook magic in cell {number}")
                exec(compile(source, f"{path.name}:cell-{number}", "exec"), namespace)
        return True, ""
    except Exception as error:
        return False, f"{type(error).__name__}: {error}"


def csv_records(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def check_gold_lineage():
    id_to_path, path_to_id = {}, {}
    gold_checked = 0
    errors = []

    def check_record(record, source):
        nonlocal gold_checked
        if "document_id" not in record and "source_path" not in record:
            return
        document_id, source_path = record.get("document_id"), record.get("source_path")
        gold_checked += 1
        if not document_id or not source_path:
            errors.append(f"{source}: missing document_id or source_path")
            return
        if document_id in id_to_path and id_to_path[document_id] != source_path:
            errors.append(f"{source}: {document_id} maps to multiple source paths")
        if source_path in path_to_id and path_to_id[source_path] != document_id:
            errors.append(f"{source}: {source_path} maps to multiple document IDs")
        id_to_path[document_id] = source_path
        path_to_id[source_path] = document_id

    for path in (ROOT / "data/gold").glob("*.csv"):
        for record in csv_records(path):
            check_record(record, path.name)

    summary = json.loads((ROOT / "data/gold/gold_summary.json").read_text(encoding="utf-8"))

    def visit(value):
        if isinstance(value, dict):
            check_record(value, "gold_summary.json")
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    visit(summary)
    gold_record_count = gold_checked

    table_path = ROOT / "data/silver/tables_flat.csv"
    table_rows = csv_records(table_path)
    for row in table_rows:
        if not row.get("document_id") or not row.get("source_path") or not row.get("table_index"):
            errors.append("tables_flat.csv: one or more table cells lack source lineage")
            continue
        check_record(row, "tables_flat.csv")
    report(
        "Gold document isolation",
        not errors and gold_record_count > 0,
        f"{gold_record_count} Gold records and {len(table_rows)} table cells checked"
        + (f"; {errors[0]}" if errors else "; no cross-document mappings"),
    )
    return not errors and gold_record_count > 0


def check_charts():
    required = {
        "docs/images/submittals_by_category.png",
        "docs/images/spec_parts_found.png",
        "docs/images/key_spec_evidence_by_pdf.png",
        "docs/images/big_numbers.png",
    }
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    links = set(re.findall(r"!\[[^\]]*\]\(([^)]+)\)", readme))
    missing_files = sorted(link for link in required if not (ROOT / link).is_file())
    missing_links = sorted(required - links)
    passed = not missing_files and not missing_links
    details = "all four PNGs exist and are linked in README.md"
    if not passed:
        details = f"missing files={missing_files}; missing README links={missing_links}"
    report("Charts and README links", passed, details)
    return passed


def print_final_counts():
    raw_pdfs = sorted((ROOT / "data/raw").rglob("*.pdf"))
    pages = sum(1 for line in (ROOT / "data/bronze/extracted_pages.jsonl").open(encoding="utf-8") if line.strip())
    parts = sum(1 for line in (ROOT / "data/silver/ufgs_parts.jsonl").open(encoding="utf-8") if line.strip())
    cells = len(csv_records(ROOT / "data/silver/tables_flat.csv"))
    submittals = csv_records(ROOT / "data/gold/submittal_register.csv")
    findings = csv_records(ROOT / "data/gold/equipment_findings.csv")
    equipment_tags = sum(row.get("finding_type") == "equipment_tag_candidate" for row in findings)
    silver = json.loads((ROOT / "data/silver/silver_summary.json").read_text(encoding="utf-8"))
    gold = json.loads((ROOT / "data/gold/gold_summary.json").read_text(encoding="utf-8"))
    table_data = json.loads((ROOT / "data/bronze/extracted_tables.json").read_text(encoding="utf-8"))
    inventory = csv_records(ROOT / "data/reference/document_inventory.csv")
    registered = {row.get("filename") for row in inventory}
    unregistered = sorted(path.name for path in raw_pdfs if path.name not in registered)
    missing_parts = sorted(
        item["source_file"] for item in silver.get("missing_parts", [])
        if item.get("part_number") == 3
    )
    delegated = sum(
        item.get("status") == "requirements_referenced_elsewhere"
        for item in gold.get("register_status", [])
    )
    unaccounted = (
        f"OCR={silver.get('ocr_pages', 0)}; missing Part 3={len(missing_parts)}"
        f"; delegated registers={delegated}; unregistered PDFs={len(unregistered)}"
        f"; zero-table PDFs={len(silver.get('zero_table_sources', []))}"
        f"; extraction failures={len(table_data.get('extraction_failures', []))}"
        f"; no equipment tags={len(gold.get('documents_without_tags', []))}"
        f"; no key specs={len(gold.get('documents_without_key_specs', []))}"
    )
    print("\nFINAL COUNTS")
    rows = [
        ("PDFs", len(raw_pdfs)),
        ("Pages", pages),
        ("Silver Parts", parts),
        ("Silver table cells", cells),
        ("Gold submittals", len(submittals)),
        ("Equipment tags", equipment_tags),
        ("Skipped / unaccounted", unaccounted),
    ]
    width = max(len(label) for label, _ in rows)
    for label, value in rows:
        print(f"  {label:<{width}} | {value}")
    if missing_parts:
        print("  Missing Part 3 files: " + ", ".join(missing_parts))
    if unregistered:
        print("  Unregistered PDFs: " + ", ".join(unregistered))


def main():
    print("Engineering Document Intelligence pipeline verification")
    print(f"Python: {sys.executable}")
    source_before = source_hashes()
    baseline_counts = output_row_counts()
    baseline_hashes = output_hashes()

    test = subprocess.run(
        [sys.executable, "-m", "pytest", "-q"],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    test_output = (test.stdout + test.stderr).strip().replace("\n", " | ")
    report("pytest -q", test.returncode == 0, test_output or "no test output")

    notebook_results = []
    for notebook in NOTEBOOKS:
        if not notebook.is_file():
            notebook_results.append(False)
            report(f"Notebook {notebook.name}", False, "file not found")
            continue
        passed, error = execute_notebook(notebook)
        notebook_results.append(passed)
        report(
            f"Notebook {notebook.name}",
            passed,
            "all code cells ran" if passed else error,
        )

    final_counts = output_row_counts()
    final_hashes = output_hashes()
    counts_match = baseline_counts == final_counts
    changed = [
        f"{name}: {baseline_counts.get(name)} -> {final_counts.get(name)}"
        for name in sorted(set(baseline_counts) | set(final_counts))
        if baseline_counts.get(name) != final_counts.get(name)
    ]
    report(
        "Output row counts unchanged",
        counts_match and all(notebook_results),
        "exact row/list counts match before and after rerun"
        if counts_match
        else "; ".join(changed),
    )
    print("\nOUTPUT ROW COUNTS (before -> after)")
    for name in sorted(set(baseline_counts) | set(final_counts)):
        print(f"  {name}: {baseline_counts.get(name, 0)} -> {final_counts.get(name, 0)}")
    hashes_match = baseline_hashes == final_hashes
    report(
        "Output data unchanged",
        hashes_match and all(notebook_results),
        "all Bronze, Silver, and Gold data files have identical content"
        if hashes_match
        else "one or more data files changed; row counts are reported above",
    )

    isolation_ok = check_gold_lineage()
    source_after = source_hashes()
    source_unchanged = source_before == source_after
    report(
        "Raw PDFs and inventory unchanged",
        source_unchanged,
        f"{len(source_before)} SHA-256 hashes match"
        if source_unchanged
        else "one or more source-file hashes changed",
    )
    charts_ok = check_charts()

    print_final_counts()
    print(f"\nRESULT: {'PASS' if all(RESULTS) else 'FAIL'} ({sum(RESULTS)}/{len(RESULTS)} checks passed)")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
