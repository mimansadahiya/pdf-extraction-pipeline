"""Create stakeholder charts from the saved pipeline outputs."""

import csv
import json
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt


GRAY = "#C9CED3"
BLUE = "#436A8A"
TEXT_GRAY = "#66717A"
SD_LABELS = {
    "SD-01": "SD-01 Preconstruction",
    "SD-02": "SD-02 Shop Drawings",
    "SD-03": "SD-03 Product Data",
    "SD-04": "SD-04 Samples",
    "SD-05": "SD-05 Design Data",
    "SD-06": "SD-06 Test Reports",
    "SD-07": "SD-07 Certificates",
    "SD-08": "SD-08 Manufacturer's Instructions",
    "SD-09": "SD-09 Manufacturer's Field Reports",
    "SD-10": "SD-10 O&M Data",
    "SD-11": "SD-11 Closeout Submittals",
}


def _read_csv(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def _read_jsonl(path):
    with path.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def _set_style():
    plt.rcParams.update({
        "font.size": 11,
        "axes.titlesize": 15,
        "axes.titleweight": "bold",
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "text.color": "#263746",
        "xtick.color": TEXT_GRAY,
        "ytick.color": "#263746",
    })


def _add_header(fig, title, source):
    fig.text(0.02, 0.97, title, ha="left", va="top", fontsize=15, fontweight="bold")
    fig.text(0.02, 0.91, source, ha="left", va="top", fontsize=11, color=TEXT_GRAY)


def _style_bar_axis(axis, values):
    axis.grid(False)
    axis.xaxis.set_visible(False)
    axis.tick_params(axis="y", length=0, labelsize=11, pad=8)
    for spine in axis.spines.values():
        spine.set_visible(False)
    maximum = max(values, default=0)
    axis.set_xlim(0, maximum * 1.14 if maximum else 1)
    return max(maximum * 0.015, 0.25)


def _label_bars(axis, values, labels, offset):
    for position, (value, label) in enumerate(zip(values, labels)):
        axis.text(value + offset, position, label, va="center", ha="left", fontsize=11)


def _save_submittals(metrics, output_dir):
    counts = metrics["submittal_counts"]
    codes = sorted(counts, key=lambda code: (-counts[code], code))
    values = [counts[code] for code in codes]
    labels = [SD_LABELS[code] for code in codes]
    highlighted = values.index(max(values))
    colors = [BLUE if i == highlighted else GRAY for i in range(len(values))]
    figure, axis = plt.subplots(figsize=(12, 7.2), facecolor="white")
    positions = list(range(len(values)))
    axis.barh(positions, values, color=colors, height=0.68)
    axis.set_yticks(positions, labels)
    axis.invert_yaxis()
    offset = _style_bar_axis(axis, values)
    _label_bars(axis, values, [f"{value:,}" for value in values], offset)
    _add_header(
        figure,
        f"Closeout submittals are {metrics['submittal_share_percent']:.0f}% of all "
        f"{metrics['submittal_total']:,} submittal lines",
        "Source: data/gold/submittal_register.csv",
    )
    figure.subplots_adjust(left=0.39, right=0.96, top=0.84, bottom=0.07)
    figure.savefig(output_dir / "submittals_by_category.png", dpi=200, bbox_inches="tight")
    plt.close(figure)


def _save_parts(metrics, output_dir):
    part_numbers = [1, 2, 3]
    values = [metrics["specs_by_part"][number] for number in part_numbers]
    labels = [f"Part {number}" for number in part_numbers]
    figure, axis = plt.subplots(figsize=(9, 3.6), facecolor="white")
    positions = list(range(len(values)))
    axis.barh(positions, values, color=[GRAY, GRAY, BLUE], height=0.55)
    axis.set_yticks(positions, labels)
    axis.invert_yaxis()
    offset = _style_bar_axis(axis, values)
    _label_bars(
        axis,
        values,
        [f"{value} of {metrics['specification_total']} specs" for value in values],
        offset,
    )
    _add_header(
        figure,
        f"{metrics['missing_part3_total']} of {metrics['specification_total']} "
        "specifications have no Part 3 body heading",
        "Source: data/silver/ufgs_parts.jsonl and data/bronze/document_metadata.csv",
    )
    figure.subplots_adjust(left=0.2, right=0.86, top=0.78, bottom=0.12)
    figure.savefig(output_dir / "spec_parts_found.png", dpi=200, bbox_inches="tight")
    plt.close(figure)


def _save_key_specs(metrics, output_dir):
    rows = metrics["key_spec_by_pdf"]
    labels = [row["source_file"] for row in rows]
    values = [row["count"] for row in rows]
    colors = [BLUE] + [GRAY] * (len(values) - 1)
    figure, axis = plt.subplots(
        figsize=(14, max(7.5, len(values) * 0.42)), facecolor="white"
    )
    positions = list(range(len(values)))
    axis.barh(positions, values, color=colors, height=0.66)
    axis.set_yticks(positions, labels)
    axis.invert_yaxis()
    offset = _style_bar_axis(axis, values)
    _label_bars(axis, values, [f"{value:,}" for value in values], offset)
    top = metrics["top_key_spec"]
    _add_header(
        figure,
        f"{top['source_file']} accounts for {top['share_percent']:.1f}% "
        "of key-spec evidence lines",
        f"Top source: {top['count']:,} of {metrics['key_spec_total']:,} lines. "
        "Source: data/gold/equipment_findings.csv",
    )
    figure.subplots_adjust(left=0.58, right=0.96, top=0.88, bottom=0.04)
    figure.savefig(output_dir / "key_spec_evidence_by_pdf.png", dpi=200, bbox_inches="tight")
    plt.close(figure)


def _save_big_numbers(metrics, output_dir):
    stats = [
        (metrics["pdf_total"], "PDFs\nprocessed"),
        (metrics["page_total"], "Pages\nprocessed"),
        (metrics["ocr_total"], "OCR\nflags"),
        (metrics["submittal_total"], "Submittal\nitem lines"),
        (metrics["tag_total"], "Equipment tag\ncandidates"),
        (metrics["key_spec_total"], "Key-spec evidence\nlines"),
    ]
    figure = plt.figure(figsize=(15, 2.6), facecolor="white")
    for index, (value, label) in enumerate(stats):
        x_position = (index + 0.5) / len(stats)
        figure.text(
            x_position, 0.62, f"{value:,}", ha="center", va="center",
            fontsize=36, fontweight="bold", color=BLUE,
        )
        figure.text(
            x_position, 0.18, label, ha="center", va="center",
            fontsize=11, color=TEXT_GRAY,
        )
    figure.savefig(output_dir / "big_numbers.png", dpi=200, bbox_inches="tight")
    plt.close(figure)


def create_report_charts(project_root):
    """Build four images and return the computed figures used in their titles."""
    project_root = Path(project_root)
    output_dir = project_root / "docs/images"
    output_dir.mkdir(parents=True, exist_ok=True)

    metadata = _read_csv(project_root / "data/bronze/document_metadata.csv")
    submittals = _read_csv(project_root / "data/gold/submittal_register.csv")
    findings = _read_csv(project_root / "data/gold/equipment_findings.csv")
    status = _read_csv(project_root / "data/gold/submittal_register_status.csv")
    inventory = _read_csv(project_root / "data/reference/document_inventory.csv")
    parts = _read_jsonl(project_root / "data/silver/ufgs_parts.jsonl")
    cleaned_pages = _read_jsonl(project_root / "data/silver/cleaned_pages.jsonl")
    ocr_pages = _read_jsonl(project_root / "data/silver/ocr_pages.jsonl")
    flat_cells = _read_csv(project_root / "data/silver/tables_flat.csv")
    silver_summary = json.loads(
        (project_root / "data/silver/silver_summary.json").read_text(encoding="utf-8")
    )
    gold_summary = json.loads(
        (project_root / "data/gold/gold_summary.json").read_text(encoding="utf-8")
    )
    table_data = json.loads(
        (project_root / "data/bronze/extracted_tables.json").read_text(encoding="utf-8")
    )

    specification_paths = {
        row["source_path"] for row in metadata if row["document_type"] == "Specification"
    }
    specs_by_part = {
        number: len({
            row["source_path"] for row in parts
            if int(row["part_number"]) == number and row["source_path"] in specification_paths
        })
        for number in (1, 2, 3)
    }
    missing_part3_paths = specification_paths - {
        row["source_path"] for row in parts if int(row["part_number"]) == 3
    }

    submittal_counts = Counter(row["submittal_code"] for row in submittals)
    unknown_codes = set(submittal_counts) - set(SD_LABELS)
    if unknown_codes:
        raise ValueError(f"Unknown submittal codes: {sorted(unknown_codes)}")
    for code in SD_LABELS:
        submittal_counts.setdefault(code, 0)
    top_submittal_code = max(SD_LABELS, key=lambda code: submittal_counts[code])
    submittal_total = len(submittals)
    top_submittal_count = submittal_counts[top_submittal_code]

    source_name_by_path = {row["source_path"]: row["source_file"] for row in metadata}
    key_counts = Counter(
        row["source_path"] for row in findings
        if row["finding_type"] == "key_spec_evidence"
    )
    key_spec_by_pdf = sorted(
        (
            {"source_file": row["source_file"], "count": key_counts[row["source_path"]]}
            for row in metadata
        ),
        key=lambda row: (-row["count"], row["source_file"].casefold()),
    )
    key_spec_total = sum(key_counts.values())
    top_key_spec = key_spec_by_pdf[0]
    tag_total = sum(row["finding_type"] == "equipment_tag_candidate" for row in findings)
    equipment_paths = {
        row["source_path"] for row in metadata
        if row["document_type"] in {"Drawing", "Equipment datasheet"}
    }
    tag_paths = {
        row["source_path"] for row in findings
        if row["finding_type"] == "equipment_tag_candidate"
    }
    key_paths = {
        row["source_path"] for row in findings
        if row["finding_type"] == "key_spec_evidence"
    }
    tag_sources = sorted(source_name_by_path[path] for path in tag_paths)
    no_tag_sources = sorted(source_name_by_path[path] for path in equipment_paths - tag_paths)
    no_key_spec_sources = sorted(source_name_by_path[path] for path in equipment_paths - key_paths)

    table_candidates = table_data["tables"]
    blank_cells = sum(
        not " ".join(str(value or "").split())
        for table in table_candidates
        for row in table["rows"]
        for value in row
    )
    table_cells = len(flat_cells)
    zero_table_paths = {
        row["source_path"] for row in metadata
    } - {table["source_path"] for table in table_candidates}
    inventory_names = {row["filename"] for row in inventory}
    unregistered_pdfs = sorted(
        row["source_file"] for row in metadata if row["source_file"] not in inventory_names
    )
    processing_failures = list(table_data.get("extraction_failures", []))
    for row in metadata:
        if row.get("processing_errors"):
            processing_failures.extend(json.loads(row["processing_errors"]))

    page_total = sum(int(row["page_count"]) for row in metadata if row["page_count"])
    pdf_total = len(metadata)
    metrics = {
        "pdf_total": pdf_total,
        "page_total": page_total,
        "pages_kept": len(cleaned_pages),
        "ocr_total": len(ocr_pages),
        "submittal_total": submittal_total,
        "submittal_counts": submittal_counts,
        "top_submittal_code": top_submittal_code,
        "top_submittal_count": top_submittal_count,
        "submittal_share_percent": 100 * top_submittal_count / submittal_total,
        "tag_total": tag_total,
        "tag_sources": tag_sources,
        "no_tag_sources": no_tag_sources,
        "key_spec_total": key_spec_total,
        "key_spec_by_pdf": key_spec_by_pdf,
        "top_key_spec": {
            **top_key_spec,
            "share_percent": 100 * top_key_spec["count"] / key_spec_total,
        },
        "specification_total": len(specification_paths),
        "specs_by_part": specs_by_part,
        "missing_part3_total": len(missing_part3_paths),
        "missing_part3_sources": sorted(
            source_name_by_path[path] for path in missing_part3_paths
        ),
        "parts_total": len(parts),
        "table_candidates": len(table_candidates),
        "table_cells": table_cells,
        "blank_cells": blank_cells,
        "zero_table_sources": sorted(
            source_name_by_path[path] for path in zero_table_paths
        ),
        "failure_total": len(processing_failures),
        "register_total": len(status),
        "unregistered_pdfs": unregistered_pdfs,
        "registered_pdf_total": len(inventory_names & set(source_name_by_path.values())),
        "no_key_spec_sources": no_key_spec_sources,
    }

    if len(cleaned_pages) + len(ocr_pages) != page_total:
        raise ValueError("Silver pages do not match the page total in document metadata.")
    if len(parts) != int(silver_summary["parts"]):
        raise ValueError("Silver Part records do not match silver_summary.json.")
    if len(flat_cells) != int(silver_summary["cells_written"]):
        raise ValueError("Flattened table rows do not match silver_summary.json.")
    if blank_cells != int(silver_summary["blank_cells"]):
        raise ValueError("Recomputed blank-cell count does not match silver_summary.json.")
    if len(table_candidates) != int(silver_summary["tables"]):
        raise ValueError("Bronze table records do not match silver_summary.json.")
    if len(submittals) != int(gold_summary["submittal_rows"]):
        raise ValueError("Gold submittal rows do not match gold_summary.json.")
    if tag_total != int(gold_summary["tag_candidates"]):
        raise ValueError("Gold tag rows do not match gold_summary.json.")
    if key_spec_total != int(gold_summary["key_spec_lines"]):
        raise ValueError("Gold key-spec rows do not match gold_summary.json.")
    if len(status) != len(specification_paths):
        raise ValueError("Submittal status rows do not cover every specification.")

    _set_style()
    _save_submittals(metrics, output_dir)
    _save_parts(metrics, output_dir)
    _save_key_specs(metrics, output_dir)
    _save_big_numbers(metrics, output_dir)
    metrics["chart_paths"] = [
        output_dir / name for name in (
            "submittals_by_category.png",
            "spec_parts_found.png",
            "key_spec_evidence_by_pdf.png",
            "big_numbers.png",
        )
    ]
    return metrics
