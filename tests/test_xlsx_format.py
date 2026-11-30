"""
Tests for XLSX file formatting, OOXML openability, sheet structure, styling, column widths, and AutoFilter.
Covers Tier 1 (Feature Coverage) and Tier 2 (Boundary & Corner Cases).
"""

from pathlib import Path
import zipfile
import pytest
import openpyxl


# ==============================================================================
# Feature 4: XLSX File Existence & OOXML Openability
# ==============================================================================

def test_xlsx_file_exists(active_xlsx_path: Path):
    """Tier 1: XLSX deliverable file must exist on disk."""
    assert active_xlsx_path.exists(), f"Target XLSX file does not exist: {active_xlsx_path}"


def test_xlsx_file_non_zero_size(active_xlsx_path: Path):
    """Tier 1: XLSX deliverable file must not be empty (size > 0 bytes)."""
    assert active_xlsx_path.exists(), f"Target XLSX file does not exist: {active_xlsx_path}"
    assert active_xlsx_path.stat().st_size > 0, f"XLSX file is 0 bytes: {active_xlsx_path}"


def test_xlsx_is_valid_zipfile(active_xlsx_path: Path):
    """Tier 1: XLSX must be a valid ZIP archive (OOXML specification)."""
    assert active_xlsx_path.exists(), f"File does not exist: {active_xlsx_path}"
    assert zipfile.is_zipfile(str(active_xlsx_path)), f"XLSX file is not a valid zip archive: {active_xlsx_path}"


def test_xlsx_contains_workbook_xml(active_xlsx_path: Path):
    """Tier 1: XLSX archive must contain xl/workbook.xml."""
    assert active_xlsx_path.exists(), f"File does not exist: {active_xlsx_path}"
    with zipfile.ZipFile(str(active_xlsx_path), "r") as z:
        assert "xl/workbook.xml" in z.namelist(), "Missing xl/workbook.xml in XLSX archive."


def test_xlsx_opens_with_openpyxl(xlsx_workbook: openpyxl.Workbook):
    """Tier 1: XLSX must load cleanly using openpyxl without corruption or errors."""
    assert xlsx_workbook is not None, "Failed to load workbook with openpyxl."


def test_xlsx_contains_content_types_xml(active_xlsx_path: Path):
    """Tier 2: XLSX archive must contain [Content_Types].xml (root OOXML catalog)."""
    assert active_xlsx_path.exists(), f"File does not exist: {active_xlsx_path}"
    with zipfile.ZipFile(str(active_xlsx_path), "r") as z:
        assert "[Content_Types].xml" in z.namelist(), "Missing [Content_Types].xml in XLSX."


def test_xlsx_contains_styles_xml(active_xlsx_path: Path):
    """Tier 2: XLSX archive must contain xl/styles.xml."""
    assert active_xlsx_path.exists(), f"File does not exist: {active_xlsx_path}"
    with zipfile.ZipFile(str(active_xlsx_path), "r") as z:
        assert "xl/styles.xml" in z.namelist(), "Missing xl/styles.xml in XLSX."


def test_xlsx_contains_sheet1_xml(active_xlsx_path: Path):
    """Tier 2: XLSX archive must contain xl/worksheets/sheet1.xml."""
    assert active_xlsx_path.exists(), f"File does not exist: {active_xlsx_path}"
    with zipfile.ZipFile(str(active_xlsx_path), "r") as z:
        sheet_entries = [name for name in z.namelist() if "worksheets/sheet" in name]
        assert any("sheet1.xml" in name for name in sheet_entries), "Missing sheet1.xml in XLSX."


def test_xlsx_no_crc_errors_in_zip(active_xlsx_path: Path):
    """Tier 2: XLSX archive must pass zipfile CRC integrity verification."""
    assert active_xlsx_path.exists(), f"File does not exist: {active_xlsx_path}"
    with zipfile.ZipFile(str(active_xlsx_path), "r") as z:
        bad_file = z.testzip()
        assert bad_file is None, f"Corrupted file in XLSX zip archive: {bad_file}"


def test_xlsx_file_size_reasonable(active_xlsx_path: Path):
    """Tier 2: XLSX file size must be within a realistic range (> 10 KB and < 50 MB)."""
    assert active_xlsx_path.exists(), f"File does not exist: {active_xlsx_path}"
    size_bytes = active_xlsx_path.stat().st_size
    assert size_bytes > 10 * 1024, f"XLSX file is suspiciously small ({size_bytes} bytes)."
    assert size_bytes < 50 * 1024 * 1024, f"XLSX file is suspiciously large ({size_bytes} bytes)."


# ==============================================================================
# Feature 5: XLSX Sheet & Header Structure (`han`/`vi`)
# ==============================================================================

def test_xlsx_sheet1_exists(xlsx_workbook: openpyxl.Workbook):
    """Tier 1: Workbook must contain a worksheet named 'Sheet1'."""
    assert "Sheet1" in xlsx_workbook.sheetnames, (
        f"Worksheet 'Sheet1' not found. Available sheets: {xlsx_workbook.sheetnames}"
    )


def test_xlsx_cell_a1_header_value(xlsx_workbook: openpyxl.Workbook):
    """Tier 1: Cell A1 must have the exact header string 'han' (lowercase, no spaces)."""
    ws = xlsx_workbook["Sheet1"]
    val_a1 = str(ws["A1"].value).strip() if ws["A1"].value is not None else ""
    assert val_a1 == "han", f"Cell A1 header is {repr(ws['A1'].value)}, expected 'han'."


def test_xlsx_cell_b1_header_value(xlsx_workbook: openpyxl.Workbook):
    """Tier 1: Cell B1 must have the exact header string 'vi' (lowercase, no spaces)."""
    ws = xlsx_workbook["Sheet1"]
    val_b1 = str(ws["B1"].value).strip() if ws["B1"].value is not None else ""
    assert val_b1 == "vi", f"Cell B1 header is {repr(ws['B1'].value)}, expected 'vi'."


def test_xlsx_header_row_is_row_1(xlsx_workbook: openpyxl.Workbook):
    """Tier 1: Header names must reside on Row 1, and data must start on Row 2."""
    ws = xlsx_workbook["Sheet1"]
    assert str(ws.cell(1, 1).value).strip() == "han"
    assert str(ws.cell(1, 2).value).strip() == "vi"
    # Row 2 must not be the header string
    val_a2 = str(ws.cell(2, 1).value).strip() if ws.cell(2, 1).value is not None else ""
    assert val_a2 != "han", "Row 2 contains header 'han' instead of data."


def test_xlsx_no_extra_named_headers(xlsx_workbook: openpyxl.Workbook):
    """Tier 1: Columns C1, D1 etc. must not contain extra named headers."""
    ws = xlsx_workbook["Sheet1"]
    for col_idx in range(3, min(ws.max_column + 1, 10)):
        val = ws.cell(row=1, column=col_idx).value
        assert val is None or str(val).strip() == "", (
            f"Unexpected extra header found in column {col_idx} row 1: {repr(val)}"
        )


def test_xlsx_header_values_trimmed(xlsx_workbook: openpyxl.Workbook):
    """Tier 2: Header cell values must not contain leading or trailing spaces."""
    ws = xlsx_workbook["Sheet1"]
    assert ws["A1"].value == "han", f"Cell A1 value has untrimmed whitespace: {repr(ws['A1'].value)}"
    assert ws["B1"].value == "vi", f"Cell B1 value has untrimmed whitespace: {repr(ws['B1'].value)}"


def test_xlsx_sheet_has_data_rows(xlsx_pairs: list[tuple[str, str]]):
    """Tier 2: Sheet1 must contain aligned data rows below the header."""
    assert len(xlsx_pairs) > 0, "Sheet1 contains zero non-empty data rows."


def test_xlsx_active_sheet_is_sheet1(xlsx_workbook: openpyxl.Workbook):
    """Tier 2: The active sheet of the workbook must be 'Sheet1'."""
    assert xlsx_workbook.active.title == "Sheet1", (
        f"Active sheet is '{xlsx_workbook.active.title}', expected 'Sheet1'."
    )


def test_xlsx_no_hidden_sheets(xlsx_workbook: openpyxl.Workbook):
    """Tier 2: Workbook must not contain hidden worksheets."""
    for sheet in xlsx_workbook.worksheets:
        assert sheet.sheet_state == "visible", f"Worksheet '{sheet.title}' is hidden."


def test_xlsx_header_row_height_25_5(xlsx_workbook: openpyxl.Workbook):
    """Tier 2: Header row height should be approximately 25.5 pt matching example.xlsx."""
    ws = xlsx_workbook["Sheet1"]
    ht = ws.row_dimensions[1].height
    assert ht is not None, "Row 1 height is not explicitly set."
    assert 24.0 <= ht <= 27.0, f"Row 1 height is {ht}, expected approx 25.5 pt."


# ==============================================================================
# Feature 6: XLSX Styling, Widths & AutoFilter
# ==============================================================================

def test_xlsx_header_fill_green(xlsx_workbook: openpyxl.Workbook):
    """Tier 1: Header cells A1 and B1 must have soft green solid fill (#FF93C47D)."""
    ws = xlsx_workbook["Sheet1"]
    for cell_ref in ("A1", "B1"):
        cell = ws[cell_ref]
        assert cell.fill is not None, f"Cell {cell_ref} has no fill."
        fill_color = ""
        if hasattr(cell.fill, "fgColor") and cell.fill.fgColor is not None:
            fill_color = str(cell.fill.fgColor.rgb or cell.fill.fgColor.value or "").upper()
        assert "93C47D" in fill_color, (
            f"Cell {cell_ref} fill color '{fill_color}' does not match green #FF93C47D."
        )


def test_xlsx_header_font_calibri_bold(xlsx_workbook: openpyxl.Workbook):
    """Tier 1: Header cells A1 and B1 must use Calibri font with bold weight."""
    ws = xlsx_workbook["Sheet1"]
    for cell_ref in ("A1", "B1"):
        cell = ws[cell_ref]
        assert cell.font is not None, f"Cell {cell_ref} has no font definition."
        font_name = (cell.font.name or "").lower()
        assert "calibri" in font_name, f"Cell {cell_ref} font is '{cell.font.name}', expected 'Calibri'."
        assert cell.font.bold is True, f"Cell {cell_ref} font is not bold."


def test_xlsx_header_wrap_text_enabled(xlsx_workbook: openpyxl.Workbook):
    """Tier 1: Header cells A1 and B1 must have wrapText=True enabled."""
    ws = xlsx_workbook["Sheet1"]
    for cell_ref in ("A1", "B1"):
        cell = ws[cell_ref]
        assert cell.alignment is not None, f"Cell {cell_ref} has no alignment."
        assert cell.alignment.wrapText is True, f"Cell {cell_ref} does not have wrapText=True."


def test_xlsx_data_cells_wrap_text_enabled(xlsx_workbook: openpyxl.Workbook):
    """Tier 1: Data cells must have wrapText=True enabled to prevent line overflow."""
    ws = xlsx_workbook["Sheet1"]
    # Spot-check first 10 data rows
    for r in range(2, min(ws.max_row + 1, 12)):
        cell_a = ws.cell(r, 1)
        cell_b = ws.cell(r, 2)
        if cell_a.value is not None:
            assert cell_a.alignment and cell_a.alignment.wrapText is True, (
                f"Data cell A{r} lacks wrapText=True."
            )
        if cell_b.value is not None:
            assert cell_b.alignment and cell_b.alignment.wrapText is True, (
                f"Data cell B{r} lacks wrapText=True."
            )


def test_xlsx_autofilter_configured(xlsx_workbook: openpyxl.Workbook):
    """Tier 1: AutoFilter must be configured on Sheet1."""
    ws = xlsx_workbook["Sheet1"]
    assert ws.auto_filter is not None, "AutoFilter is None on Sheet1."
    assert ws.auto_filter.ref, "AutoFilter ref is empty on Sheet1."


def test_xlsx_column_a_width_approx_79(xlsx_workbook: openpyxl.Workbook):
    """Tier 2: Column A width should be approximately 79.43 (+/- 10%)."""
    ws = xlsx_workbook["Sheet1"]
    width = ws.column_dimensions["A"].width
    assert width is not None, "Column A width is not explicitly set."
    assert 70.0 <= width <= 90.0, f"Column A width is {width}, expected approx 79.43."


def test_xlsx_column_b_width_approx_90(xlsx_workbook: openpyxl.Workbook):
    """Tier 2: Column B width should be approximately 90.86 (+/- 10%)."""
    ws = xlsx_workbook["Sheet1"]
    width = ws.column_dimensions["B"].width
    assert width is not None, "Column B width is not explicitly set."
    assert 80.0 <= width <= 100.0, f"Column B width is {width}, expected approx 90.86."


def test_xlsx_autofilter_ref_spans_columns_a_and_b(xlsx_workbook: openpyxl.Workbook):
    """Tier 2: AutoFilter reference must span columns A and B over data rows."""
    ws = xlsx_workbook["Sheet1"]
    ref = ws.auto_filter.ref.replace("$", "").upper()
    assert ref.startswith("A1:B"), f"AutoFilter range '{ref}' does not start at A1:B."


def test_xlsx_header_centered_alignment(xlsx_workbook: openpyxl.Workbook):
    """Tier 2: Header cells A1 and B1 must be centered horizontally and vertically."""
    ws = xlsx_workbook["Sheet1"]
    for cell_ref in ("A1", "B1"):
        cell = ws[cell_ref]
        assert cell.alignment.horizontal == "center", (
            f"Cell {cell_ref} horizontal alignment is '{cell.alignment.horizontal}', expected 'center'."
        )
        assert cell.alignment.vertical == "center", (
            f"Cell {cell_ref} vertical alignment is '{cell.alignment.vertical}', expected 'center'."
        )


def test_xlsx_data_cells_vertical_center_alignment(xlsx_workbook: openpyxl.Workbook):
    """Tier 2: Data cells must have vertical='center' alignment."""
    ws = xlsx_workbook["Sheet1"]
    for r in range(2, min(ws.max_row + 1, 10)):
        for c in (1, 2):
            cell = ws.cell(r, c)
            if cell.value is not None:
                assert cell.alignment is not None and cell.alignment.vertical == "center", (
                    f"Cell at ({r}, {c}) vertical alignment is '{cell.alignment.vertical if cell.alignment else None}', expected 'center'."
                )
