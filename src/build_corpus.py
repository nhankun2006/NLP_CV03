"""
Master Build Pipeline for Viet Dien U Linh Tap Parallel Corpus.
Coordinates:
1. Extraction & Cleaning (Chinese OCR & Vietnamese Translation)
2. Hierarchical 38-Story Partitioning
3. Sentence-level Dynamic Programming Alignment
4. Production Export to TSV & XLSX
5. Parity & Format Validation
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import openpyxl

# Add project root and src to path if needed
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.align_corpus import CorpusAligner
from src.export_corpus import export_corpus, export_tsv, export_xlsx

DEFAULT_CHINESE_PATH = PROJECT_ROOT / "VN_VietNam_HanVan_TieuThuyet_TapThanh_ChiVer_02_OCR_pages_54_to_145.txt"
DEFAULT_VIETNAMESE_PATH = PROJECT_ROOT / "viet-dien-u-linh-tap-ly-te-xuyen.pdf"
DEFAULT_TSV_PATH = PROJECT_ROOT / "viet_dien_u_linh_parallel_corpus.tsv"
DEFAULT_XLSX_PATH = PROJECT_ROOT / "viet_dien_u_linh_parallel_corpus.xlsx"


def verify_deliverables(tsv_path: Path, xlsx_path: Path) -> Dict[str, Any]:
    """
    Perform fast sanity and parity verification on generated TSV and XLSX deliverables.
    """
    assert tsv_path.exists(), f"TSV deliverable missing: {tsv_path}"
    assert xlsx_path.exists(), f"XLSX deliverable missing: {xlsx_path}"

    # Verify TSV
    tsv_content = tsv_path.read_text(encoding="utf-8")
    tsv_raw_lines = [l for l in tsv_content.split("\n") if l]
    tsv_pairs = [tuple(line.split("\t")) for line in tsv_raw_lines]

    for idx, line in enumerate(tsv_raw_lines):
        assert "\t" in line, f"TSV line {idx + 1} lacks tab separator"
        cols = line.split("\t")
        assert len(cols) == 2, f"TSV line {idx + 1} has {len(cols)} columns, expected 2"
        assert cols[0].strip(), f"TSV line {idx + 1} Chinese column is empty"
        assert cols[1].strip(), f"TSV line {idx + 1} Vietnamese column is empty"

    # Verify XLSX
    wb = openpyxl.load_workbook(str(xlsx_path), data_only=True)
    assert "Sheet1" in wb.sheetnames, "XLSX missing Sheet1"
    ws = wb["Sheet1"]

    assert ws["A1"].value == "han", f"A1 header is {ws['A1'].value}, expected 'han'"
    assert ws["B1"].value == "vi", f"B1 header is {ws['B1'].value}, expected 'vi'"

    xlsx_pairs = []
    for r in range(2, ws.max_row + 1):
        v_a = ws.cell(r, 1).value
        v_b = ws.cell(r, 2).value
        if v_a is not None or v_b is not None:
            xlsx_pairs.append((str(v_a or ""), str(v_b or "")))

    assert len(tsv_pairs) == len(xlsx_pairs), (
        f"Row count mismatch: TSV={len(tsv_pairs)}, XLSX={len(xlsx_pairs)}"
    )

    for idx, (t, x) in enumerate(zip(tsv_pairs, xlsx_pairs)):
        assert t[0] == x[0], f"Chinese mismatch at row {idx + 1}: {t[0][:30]} vs {x[0][:30]}"
        assert t[1] == x[1], f"Vietnamese mismatch at row {idx + 1}: {t[1][:30]} vs {x[1][:30]}"

    stats = {
        "tsv_path": str(tsv_path),
        "xlsx_path": str(xlsx_path),
        "tsv_size_bytes": tsv_path.stat().st_size,
        "xlsx_size_bytes": xlsx_path.stat().st_size,
        "total_aligned_pairs": len(tsv_pairs),
        "chinese_char_count": sum(len(zh) for zh, _ in tsv_pairs),
        "vietnamese_char_count": sum(len(vi) for _, vi in tsv_pairs),
        "mask_token_count": sum(zh.count("[MASK]") for zh, _ in tsv_pairs),
        "parity_verified": True,
    }
    return stats


def build_corpus(
    chinese_text_path: Optional[Path] = None,
    vietnamese_pdf_path: Optional[Path] = None,
    output_tsv: Optional[Path] = None,
    output_xlsx: Optional[Path] = None,
    verbose: bool = True,
) -> Tuple[Path, Path, Dict[str, Any]]:
    """
    Execute full pipeline:
    1. Initialize CorpusAligner
    2. Partition into 38 thematic units
    3. Perform sentence alignment
    4. Export TSV and XLSX
    5. Run parity check
    """
    c_path = Path(chinese_text_path or DEFAULT_CHINESE_PATH).resolve()
    v_path = Path(vietnamese_pdf_path or DEFAULT_VIETNAMESE_PATH).resolve()
    tsv_out = Path(output_tsv or DEFAULT_TSV_PATH).resolve()
    xlsx_out = Path(output_xlsx or DEFAULT_XLSX_PATH).resolve()

    start_time = time.time()
    if verbose:
        print("=" * 70)
        print("VIỆT ĐIỆN U LINH TẬP — PARALLEL CORPUS BUILD PIPELINE")
        print("=" * 70)
        print(f"Chinese Source:    {c_path}")
        print(f"Vietnamese Source: {v_path}")
        print(f"Output TSV:        {tsv_out}")
        print(f"Output XLSX:       {xlsx_out}")
        print("-" * 70)

    # Step 1: Align Corpus
    if verbose:
        print("[1/4] Loading and partitioning 38 thematic units...")
    aligner = CorpusAligner(str(c_path), str(v_path))
    thematic_units = aligner.load_and_partition()
    if verbose:
        print(f"      Successfully partitioned {len(thematic_units)} thematic units.")

    if verbose:
        print("[2/4] Executing dynamic programming sentence alignment...")
    pairs = aligner.align_corpus()
    if verbose:
        print(f"      Aligned {len(pairs)} parallel sentence pairs.")

    # Step 2: Export
    if verbose:
        print("[3/4] Exporting TSV and XLSX deliverables...")
    export_corpus(pairs, tsv_out, xlsx_out)
    if verbose:
        print(f"      TSV written to:  {tsv_out} ({tsv_out.stat().st_size:,} bytes)")
        print(f"      XLSX written to: {xlsx_out} ({xlsx_out.stat().st_size:,} bytes)")

    # Step 3: Verify
    if verbose:
        print("[4/4] Verifying 100% row-for-row and cell-for-cell parity...")
    stats = verify_deliverables(tsv_out, xlsx_out)
    elapsed = time.time() - start_time
    stats["elapsed_seconds"] = round(elapsed, 2)

    if verbose:
        print("-" * 70)
        print("BUILD SUCCESSFUL!")
        print(f"Total Aligned Pairs:     {stats['total_aligned_pairs']:,}")
        print(f"Chinese Character Count: {stats['chinese_char_count']:,}")
        print(f"Vietnamese Char Count:   {stats['vietnamese_char_count']:,}")
        print(f"[MASK] Tokens Preserved: {stats['mask_token_count']:,}")
        print(f"Parity Match:            100% (TSV == XLSX)")
        print(f"Total Execution Time:    {stats['elapsed_seconds']}s")
        print("=" * 70)

    return tsv_out, xlsx_out, stats


def main():
    parser = argparse.ArgumentParser(
        description="Master build pipeline for Viet Dien U Linh Tap parallel corpus."
    )
    parser.add_argument(
        "--chinese",
        "-c",
        type=Path,
        default=DEFAULT_CHINESE_PATH,
        help="Path to Chinese OCR text file.",
    )
    parser.add_argument(
        "--vietnamese",
        "-v",
        type=Path,
        default=DEFAULT_VIETNAMESE_PATH,
        help="Path to Vietnamese translation PDF file.",
    )
    parser.add_argument(
        "--tsv",
        "-t",
        type=Path,
        default=DEFAULT_TSV_PATH,
        help="Path to output TSV file.",
    )
    parser.add_argument(
        "--xlsx",
        "-x",
        type=Path,
        default=DEFAULT_XLSX_PATH,
        help="Path to output XLSX file.",
    )
    parser.add_argument(
        "--quiet",
        "-q",
        action="store_true",
        help="Suppress verbose build logs.",
    )

    args = parser.parse_args()
    build_corpus(
        chinese_text_path=args.chinese,
        vietnamese_pdf_path=args.vietnamese,
        output_tsv=args.tsv,
        output_xlsx=args.xlsx,
        verbose=not args.quiet,
    )


if __name__ == "__main__":
    main()
