"""
Unit and integration tests for src/build_corpus.py.
Covers:
- verify_deliverables validation logic on both valid and corrupted files.
- build_corpus pipeline execution and returned stats dictionary.
- CLI argument handling and execution.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from src.build_corpus import (
    DEFAULT_CHINESE_PATH,
    DEFAULT_VIETNAMESE_PATH,
    build_corpus,
    verify_deliverables,
)
from src.export_corpus import export_corpus


def test_verify_deliverables_valid(tmp_path: Path):
    tsv_path = tmp_path / "valid.tsv"
    xlsx_path = tmp_path / "valid.xlsx"
    pairs = [
        ("李濟川等[MASK]撰。", "Lý Tế Xuyên và các tác giả soạn."),
        ("嘉應善感靈武大王。", "Gia Ứng Thiện Cảm Linh Vũ Đại Vương."),
    ]
    export_corpus(pairs, tsv_path, xlsx_path)

    stats = verify_deliverables(tsv_path, xlsx_path)
    assert stats["total_aligned_pairs"] == 2
    assert stats["mask_token_count"] == 1
    assert stats["parity_verified"] is True


def test_verify_deliverables_corrupted_tsv_raises(tmp_path: Path):
    tsv_path = tmp_path / "corrupt.tsv"
    xlsx_path = tmp_path / "valid.xlsx"
    pairs = [("句一。", "Câu 1.")]
    export_corpus(pairs, tsv_path, xlsx_path)

    # Corrupt TSV by removing tab
    tsv_path.write_text("NoTabHere\n", encoding="utf-8")
    with pytest.raises(AssertionError):
        verify_deliverables(tsv_path, xlsx_path)


def test_build_corpus_custom_output(tmp_path: Path):
    custom_tsv = tmp_path / "custom.tsv"
    custom_xlsx = tmp_path / "custom.xlsx"

    t_out, x_out, stats = build_corpus(
        chinese_text_path=DEFAULT_CHINESE_PATH,
        vietnamese_pdf_path=DEFAULT_VIETNAMESE_PATH,
        output_tsv=custom_tsv,
        output_xlsx=custom_xlsx,
        verbose=False,
    )

    assert t_out.exists() and x_out.exists()
    assert stats["total_aligned_pairs"] >= 1000
    assert stats["parity_verified"] is True
    assert stats["mask_token_count"] >= 1


def test_build_corpus_cli(tmp_path: Path):
    tsv_p = tmp_path / "cli.tsv"
    xlsx_p = tmp_path / "cli.xlsx"
    cmd = [
        sys.executable,
        "-m",
        "src.build_corpus",
        "--tsv",
        str(tsv_p),
        "--xlsx",
        str(xlsx_p),
        "--quiet",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    assert tsv_p.exists()
    assert xlsx_p.exists()
    assert tsv_p.stat().st_size > 0
    assert xlsx_p.stat().st_size > 0
