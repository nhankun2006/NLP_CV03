"""
Corpus Serialization and Export Module for Classical Chinese - Vietnamese Parallel Corpus.
Supports TSV (headerless, unquoted, tab-delimited, UTF-8, Unix newlines)
and XLSX (openpyxl formatted workbook with green header, Calibri 11pt, AutoFilter, column widths).
"""

from __future__ import annotations

import argparse
import csv
import os
from pathlib import Path
from typing import Sequence, Tuple, Union

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill


def export_tsv(pairs: Sequence[Tuple[str, str]], output_path: Union[str, Path]) -> None:
    """
    Export aligned sentence pairs to a headerless TSV file.

    Guarantees:
    - Exactly 2 tab-separated columns per row: Column 1 = Chinese, Column 2 = Vietnamese.
    - Zero quotes (unquoted, raw strings).
    - Zero BOM, encoded strictly as UTF-8.
    - Strict Unix newline ('\\n') line endings.
    - Zero empty rows and zero empty cells.
    - Zero internal tabs or newlines within any cell.
    """
    out_p = Path(output_path).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)

    with open(out_p, "w", encoding="utf-8", newline="\n") as f:
        for zh, vi in pairs:
            # Clean and ensure no forbidden delimiters/newlines
            clean_zh = str(zh).replace("\t", " ").replace("\r", "").replace("\n", " ").strip()
            clean_vi = str(vi).replace("\t", " ").replace("\r", "").replace("\n", " ").strip()
            if not clean_zh or not clean_vi:
                continue
            f.write(f"{clean_zh}\t{clean_vi}\n")


def export_xlsx(pairs: Sequence[Tuple[str, str]], output_path: Union[str, Path]) -> None:
    """
    Export aligned sentence pairs to an OOXML XLSX spreadsheet matching exact styling:
    - Worksheet named 'Sheet1' (only visible sheet).
    - Header Row 1: A1 = 'han', B1 = 'vi'.
      - Fill: Soft green solid fill (#FF93C47D).
      - Font: Calibri 11pt, bold.
      - Alignment: Centered horizontally and vertically, wrapText=True.
      - Row height: 25.5 pt.
    - Data Rows (2..N+1):
      - Col A = Chinese text, Col B = Vietnamese text.
      - Font: Calibri 11pt regular.
      - Alignment: Vertical center, wrapText=True.
    - Column widths: Col A = 79.43, Col B = 90.86.
    - AutoFilter: Enabled across range A1:B{N+1}.
    """
    out_p = Path(output_path).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)

    wb = openpyxl.Workbook()
    # Ensure default sheet is renamed to Sheet1
    ws = wb.active
    ws.title = "Sheet1"
    ws.sheet_state = "visible"

    # Define styles
    header_fill = PatternFill(
        start_color="FF93C47D",
        end_color="FF93C47D",
        fill_type="solid",
    )
    header_font = Font(name="Calibri", size=11, bold=True)
    header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    data_font = Font(name="Calibri", size=11, bold=False)
    data_alignment = Alignment(vertical="center", wrap_text=True)

    # 1. Write Header Row
    ws.cell(row=1, column=1, value="han")
    ws.cell(row=1, column=2, value="vi")
    ws.row_dimensions[1].height = 25.5

    for col_idx in (1, 2):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = header_alignment

    # 2. Set Column Widths
    ws.column_dimensions["A"].width = 79.43
    ws.column_dimensions["B"].width = 90.86

    # 3. Write Data Rows
    row_count = 1
    for zh, vi in pairs:
        clean_zh = str(zh).replace("\t", " ").replace("\r", "").replace("\n", " ").strip()
        clean_vi = str(vi).replace("\t", " ").replace("\r", "").replace("\n", " ").strip()
        if not clean_zh or not clean_vi:
            continue

        row_count += 1
        c_a = ws.cell(row=row_count, column=1, value=clean_zh)
        c_b = ws.cell(row=row_count, column=2, value=clean_vi)

        c_a.font = data_font
        c_a.alignment = data_alignment

        c_b.font = data_font
        c_b.alignment = data_alignment

    # 4. Set AutoFilter
    ws.auto_filter.ref = f"A1:B{row_count}"

    # Save to disk
    wb.save(str(out_p))


def export_corpus(
    pairs: Sequence[Tuple[str, str]],
    tsv_path: Union[str, Path],
    xlsx_path: Union[str, Path],
) -> Tuple[Path, Path]:
    """
    Export parallel sentence pairs to both TSV and XLSX formats.
    Guarantees 100% row-for-row and cell-for-cell parity between the two files.
    """
    # Filter valid pairs upfront to guarantee exact identical pair list
    valid_pairs = []
    for zh, vi in pairs:
        clean_zh = str(zh).replace("\t", " ").replace("\r", "").replace("\n", " ").strip()
        clean_vi = str(vi).replace("\t", " ").replace("\r", "").replace("\n", " ").strip()
        if clean_zh and clean_vi:
            valid_pairs.append((clean_zh, clean_vi))

    out_tsv = Path(tsv_path).resolve()
    out_xlsx = Path(xlsx_path).resolve()

    export_tsv(valid_pairs, out_tsv)
    export_xlsx(valid_pairs, out_xlsx)

    return out_tsv, out_xlsx


def main():
    parser = argparse.ArgumentParser(
        description="Export parallel sentence pairs to TSV and XLSX formats."
    )
    parser.add_argument("--tsv", "-t", default="viet_dien_u_linh_parallel_corpus.tsv")
    parser.add_argument("--xlsx", "-x", default="viet_dien_u_linh_parallel_corpus.xlsx")
    args = parser.parse_args()
    print(f"Export utility ready. Run build_corpus.py to generate full deliverable.")


if __name__ == "__main__":
    main()
