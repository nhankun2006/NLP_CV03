"""
Unit and integration tests for src/export_corpus.py.
Covers:
- export_tsv: formatting, tab delimiter, UTF-8, no BOM, Unix newlines, headerless.
- export_xlsx: OOXML valid archive, Sheet1, green header #FF93C47D, 11pt Calibri, row height, column widths, AutoFilter.
- export_corpus: joint export with strict 100% cell-for-cell parity.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

import openpyxl
import pytest

from src.export_corpus import export_corpus, export_tsv, export_xlsx


@pytest.fixture
def sample_pairs() -> list[tuple[str, str]]:
    return [
        ("李濟川等[MASK]撰。", "Lý Tế Xuyên và các tác giả soạn."),
        ("嘉應善感靈武大王（士名燮）。", "Gia Ứng Thiện Cảm Linh Vũ Đại Vương (Sĩ Nhiếp)."),
        ("王姓士名燮，蒼梧廣信人。", "Vương họ Sĩ tên Nhiếp, người Quảng Tín."),
    ]


def test_export_tsv_format(tmp_path: Path, sample_pairs: list[tuple[str, str]]):
    tsv_path = tmp_path / "test.tsv"
    export_tsv(sample_pairs, tsv_path)

    assert tsv_path.exists()
    raw = tsv_path.read_bytes()

    # No UTF-8 BOM
    assert not raw.startswith(b"\xef\xbb\xbf")

    # Unix LF line endings
    assert b"\r\n" not in raw
    assert b"\r" not in raw
    assert raw.endswith(b"\n")

    lines = raw.decode("utf-8").splitlines()
    assert len(lines) == 3

    # Headerless: row 1 is actual data
    cols0 = lines[0].split("\t")
    assert len(cols0) == 2
    assert cols0[0] == "李濟川等[MASK]撰。"
    assert cols0[1] == "Lý Tế Xuyên và các tác giả soạn."


def test_export_xlsx_styling_and_structure(tmp_path: Path, sample_pairs: list[tuple[str, str]]):
    xlsx_path = tmp_path / "test.xlsx"
    export_xlsx(sample_pairs, xlsx_path)

    assert xlsx_path.exists()
    assert zipfile.is_zipfile(str(xlsx_path))

    wb = openpyxl.load_workbook(str(xlsx_path))
    assert "Sheet1" in wb.sheetnames
    ws = wb["Sheet1"]

    # Header Row
    assert ws["A1"].value == "han"
    assert ws["B1"].value == "vi"
    assert ws.row_dimensions[1].height == 25.5

    # Header fill: green #FF93C47D
    for ref in ("A1", "B1"):
        cell = ws[ref]
        fill_color = str(cell.fill.fgColor.rgb or cell.fill.fgColor.value or "").upper()
        assert "93C47D" in fill_color
        assert cell.font.bold is True
        assert "calibri" in (cell.font.name or "").lower()
        assert cell.alignment.horizontal == "center"
        assert cell.alignment.vertical == "center"
        assert cell.alignment.wrapText is True

    # Column widths
    assert 70.0 <= ws.column_dimensions["A"].width <= 90.0
    assert 80.0 <= ws.column_dimensions["B"].width <= 100.0

    # AutoFilter
    assert ws.auto_filter is not None
    assert ws.auto_filter.ref.replace("$", "").upper() == f"A1:B{len(sample_pairs) + 1}"

    # Data rows
    assert ws["A2"].value == "李濟川等[MASK]撰。"
    assert ws["B2"].value == "Lý Tế Xuyên và các tác giả soạn."
    assert ws["A2"].alignment.wrapText is True
    assert ws["A2"].alignment.vertical == "center"


def test_export_corpus_joint_parity(tmp_path: Path, sample_pairs: list[tuple[str, str]]):
    tsv_out = tmp_path / "corpus.tsv"
    xlsx_out = tmp_path / "corpus.xlsx"

    out_t, out_x = export_corpus(sample_pairs, tsv_out, xlsx_out)
    assert out_t.exists() and out_x.exists()

    # Read TSV
    tsv_lines = [l for l in tsv_out.read_text(encoding="utf-8").split("\n") if l]
    tsv_pairs = [tuple(line.split("\t")) for line in tsv_lines]

    # Read XLSX
    wb = openpyxl.load_workbook(str(xlsx_out), data_only=True)
    ws = wb["Sheet1"]
    xlsx_pairs = []
    for r in range(2, ws.max_row + 1):
        xlsx_pairs.append((str(ws.cell(r, 1).value or ""), str(ws.cell(r, 2).value or "")))

    assert len(tsv_pairs) == len(xlsx_pairs) == len(sample_pairs)
    for (t_zh, t_vi), (x_zh, x_vi) in zip(tsv_pairs, xlsx_pairs):
        assert t_zh == x_zh
        assert t_vi == x_vi
