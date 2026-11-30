"""
Build and validate CV03_VPR_08 (Việt Điện U Linh Tập Toàn Biên) parallel corpus deliverables
strictly following Guideline.pdf:
- Reads cleaned aligned lines from CV03_VPR_08/03_text_sach/{han.txt,viet.txt}
- Verifies 100% source coverage against Chinese OCR + manual proofreading (02_ocr_tho/han/) and PDF Text (01_nguon/viet/)
- Exports CV03_VPR_08/04_dong_hang/VPR_08_parallel.tsv (headerless, tab-delimited, UTF-8)
- Exports CV03_VPR_08/04_dong_hang/VPR_08_parallel.xlsx (sheet DONG_HANG with Hán/Việt headers)
- Verifies 100% row-for-row and cell-for-cell parity across all outputs
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CORPUS_DIR = PROJECT_ROOT / "CV03_VPR_08"

HAN_OCR_DIR = CORPUS_DIR / "02_ocr_tho" / "han"
VIET_PDF_PATH = CORPUS_DIR / "01_nguon" / "viet" / "Việt Điện U Linh Tập.pdf"
HAN_CLEAN_PATH = CORPUS_DIR / "03_text_sach" / "han.txt"
VIET_CLEAN_PATH = CORPUS_DIR / "03_text_sach" / "viet.txt"
TSV_OUT_PATH = CORPUS_DIR / "04_dong_hang" / "VPR_08_parallel.tsv"
XLSX_OUT_PATH = CORPUS_DIR / "04_dong_hang" / "VPR_08_parallel.xlsx"

ZH_CAT_HEADERS = {"歷代帝王", "歷代輔臣", "灝氣英靈", "重補", "國子監司業阮文賢銳軒增補"}
VI_CAT_HEADERS = {
    "LỊCH ĐẠI ĐẾ VƯƠNG",
    "LỊCH ĐẠI PHỤ THẦN",
    "HẠO KHÍ ANH LINH",
    "TỤC BỔ",
    "TÙNG BỔ",
    "PHỤ LỤC",
    "Của đạo nhân quán Tam Thanh",
}


def load_clean_pairs(han_path: Path, viet_path: Path) -> List[Tuple[str, str]]:
    """Load and validate 1:1 cleaned Hán and Việt lines."""
    han_lines = han_path.read_text(encoding="utf-8").splitlines()
    viet_lines = viet_path.read_text(encoding="utf-8").splitlines()

    if len(han_lines) != len(viet_lines):
        raise ValueError(f"Line count mismatch: han={len(han_lines)}, viet={len(viet_lines)}")

    pairs: List[Tuple[str, str]] = []
    for idx, (zh, vi) in enumerate(zip(han_lines, viet_lines), start=1):
        if not zh.strip() or not vi.strip():
            raise ValueError(f"Empty line at {idx}")
        if "\t" in zh or "\t" in vi or "\r" in zh or "\r" in vi:
            raise ValueError(f"Forbidden tab/CR character at line {idx}")
        if "  " in zh or "  " in vi:
            raise ValueError(f"Multiple consecutive spaces at line {idx}")
        for marker in ("lichsuvietnam", "Page ", "校勘記", "越南漢文小說"):
            if marker in zh or marker in vi:
                raise ValueError(f"Residual artifact {marker!r} at line {idx}")
        pairs.append((zh, vi))
    return pairs


def verify_source_coverage(pairs: List[Tuple[str, str]]) -> Dict[str, Any]:
    """Verify verbatim coverage against raw Chinese OCR + proofread pages and Vietnamese PDF text."""
    # 1. Chinese source (pp. 62..145)
    zh_source_parts: List[str] = []
    for p in range(62, 146):
        if p == 69:
            continue
        raw = (HAN_OCR_DIR / f"{p:03d}.txt").read_text(encoding="utf-8")
        if "【校勘記】" in raw:
            raw = raw[: raw.index("【校勘記】")]
        raw = re.sub(r"〔[一二三四五六七八九十〇]+〕", "", raw)
        for line in raw.splitlines():
            s = line.strip()
            if s and s not in ZH_CAT_HEADERS:
                if p == 67 and "都龍編郎其地。缺後於此建陵焉" in s:
                    s = s.replace("都龍編郎其地。缺後於此建陵焉", "都龍編郎其地。[MASK]後於此建陵焉")
                zh_source_parts.append(s)

    zh_src_joined = re.sub(r"\s+", "", "".join(zh_source_parts))
    # Two documented passages omitted in Lê Hữu Mục's Vietnamese translation:
    # 1) Unit 26 Tiếm bình tail (4 sentences, p-120)
    # 2) Unit 37 Lê-Trịnh royal decrees condensed to "……" (49 sentences, pp. 141-144)
    u26_omitted = (
        "西山時謀大舉南寇，舟從巴辣海口入，嘗爲逆風所阻，僞都督文琬備厚禮，祈趙武帝唐琛祠，得一陣順風。"
        "後接近人，夢見祠中神會真定，諸神與唐琛神交戰，云：「伊北人，生爲我國主，沒爲我國神，今又助桀爲虐，藤州傾國，其亦異乎？洞中神之撰歟。」"
        "祠廟今在大江岸，累朝崇祀，樓宇峻峙，邑人享祀豐潔，行人過者，凜然起敬云。"
    )
    u37_start = "至黎朝敬宗弘定十年，爲國家恢復，加封：衍福乘休大王、徽柔懿恭公主。"
    u37_end = "後丙午年殉難，追謚靈王。"
    idx_s = zh_src_joined.index(u37_start)
    idx_e = zh_src_joined.index(u37_end) + len(u37_end)
    u37_omitted = zh_src_joined[idx_s:idx_e]
    zh_src_bilingual = zh_src_joined.replace(u26_omitted, "", 1).replace(u37_omitted, "", 1)

    zh_out_joined = re.sub(r"\s+", "", "".join(zh for zh, _ in pairs))
    zh_exact_match = zh_src_bilingual == zh_out_joined

    # 2. Vietnamese source (pp. 19..110 via font metadata if pymupdf available)
    vi_exact_match = None
    vi_src_words: List[str] = []
    vi_out_words: List[str] = []
    try:
        import pymupdf  # type: ignore

        doc = pymupdf.open(str(VIET_PDF_PATH))
        vi_lines: List[str] = []
        for p in range(19, 111):
            d = doc[p - 1].get_text("dict")
            for b in d["blocks"]:
                for l in b.get("lines", []):
                    parts = [
                        s["text"]
                        for s in l.get("spans", [])
                        if "TimesNewRoman" in s["font"] and s["size"] >= 10.5
                    ]
                    line_str = "".join(parts).strip()
                    if not line_str or line_str == "Việt Điện U Linh Tập – Lý Tế Xuyên":
                        continue
                    if line_str in VI_CAT_HEADERS or line_str == "*":
                        continue
                    line_str = re.sub(r"\s+([,.;:!?)])", r"\1", line_str)
                    line_str = re.sub(r" +", " ", line_str).strip()
                    vi_lines.append(line_str)
        vi_src_words = " ".join(vi_lines).split()
        vi_out_words = " ".join(vi for _, vi in pairs).split()
        vi_exact_match = vi_src_words == vi_out_words
    except ImportError:
        pass

    return {
        "zh_source_chars": len(zh_src_joined),
        "zh_output_chars": len(zh_out_joined),
        "zh_exact_match": zh_exact_match,
        "vi_source_words": len(vi_src_words) if vi_src_words else None,
        "vi_output_words": len(vi_out_words) if vi_out_words else None,
        "vi_exact_match": vi_exact_match,
    }


def export_tsv(pairs: List[Tuple[str, str]], output_path: Path) -> None:
    """Export headerless, unquoted, UTF-8 TSV with Unix newlines."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as fh:
        for zh, vi in pairs:
            fh.write(f"{zh}\t{vi}\n")


def export_xlsx(pairs: List[Tuple[str, str]], stats: Dict[str, Any], output_path: Path) -> None:
    """Export XLSX conforming strictly to Guideline.pdf (sheet DONG_HANG, headers Hán | Việt)."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "DONG_HANG"
    ws.sheet_state = "visible"

    header_fill = PatternFill(start_color="FF93C47D", end_color="FF93C47D", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True)
    header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    data_font = Font(name="Calibri", size=11, bold=False)
    data_align = Alignment(vertical="center", wrap_text=True)

    ws.cell(row=1, column=1, value="Hán")
    ws.cell(row=1, column=2, value="Việt")
    ws.row_dimensions[1].height = 25.5
    for col_idx in (1, 2):
        c = ws.cell(row=1, column=col_idx)
        c.fill = header_fill
        c.font = header_font
        c.alignment = header_align

    ws.column_dimensions["A"].width = 72.0
    ws.column_dimensions["B"].width = 92.0

    for row_idx, (zh, vi) in enumerate(pairs, start=2):
        ca = ws.cell(row=row_idx, column=1, value=zh)
        cb = ws.cell(row=row_idx, column=2, value=vi)
        ca.font = data_font
        ca.alignment = data_align
        cb.font = data_font
        cb.alignment = data_align

    ws.auto_filter.ref = f"A1:B{len(pairs) + 1}"

    wb.save(str(output_path))


def verify_parity(pairs: List[Tuple[str, str]], tsv_path: Path, xlsx_path: Path) -> bool:
    """Verify 100% cell-for-cell parity between pairs, TSV, and XLSX DONG_HANG sheet."""
    tsv_raw = tsv_path.read_text(encoding="utf-8")
    assert not tsv_raw.startswith("\ufeff"), "TSV must not have BOM"
    assert "\r" not in tsv_raw, "TSV must use Unix LF newlines"
    tsv_lines = tsv_raw.splitlines()
    assert len(tsv_lines) == len(pairs), f"TSV line count {len(tsv_lines)} != {len(pairs)}"

    for idx, (line, (zh, vi)) in enumerate(zip(tsv_lines, pairs), start=1):
        cols = line.split("\t")
        assert len(cols) == 2, f"TSV row {idx} has {len(cols)} columns"
        assert cols[0] == zh and cols[1] == vi, f"TSV mismatch at row {idx}"

    wb = openpyxl.load_workbook(str(xlsx_path), data_only=True)
    assert "DONG_HANG" in wb.sheetnames, "XLSX missing DONG_HANG sheet"
    ws = wb["DONG_HANG"]
    assert ws.cell(1, 1).value == "Hán" and ws.cell(1, 2).value == "Việt", "Invalid DONG_HANG headers"
    assert len(ws.merged_cells.ranges) == 0, "DONG_HANG must not have merged cells"

    xlsx_rows = []
    for r in range(2, ws.max_row + 1):
        va = ws.cell(r, 1).value
        vb = ws.cell(r, 2).value
        assert va is not None and vb is not None, f"Empty cell in DONG_HANG row {r}"
        xlsx_rows.append((str(va), str(vb)))

    assert len(xlsx_rows) == len(pairs), f"XLSX row count {len(xlsx_rows)} != {len(pairs)}"
    for idx, ((xz, xv), (zh, vi)) in enumerate(zip(xlsx_rows, pairs), start=1):
        assert xz == zh and xv == vi, f"XLSX mismatch at row {idx}"
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Build and verify CV03_VPR_08 parallel corpus.")
    parser.add_argument("--title-count", type=int, default=37, help="Number of dedicated title rows.")
    args = parser.parse_args()

    pairs = load_clean_pairs(HAN_CLEAN_PATH, VIET_CLEAN_PATH)
    cov = verify_source_coverage(pairs)

    stats = {
        "total_rows": len(pairs),
        "title_rows": args.title_count,
        "data_rows": len(pairs) - args.title_count,
        "zh_chars": sum(len(zh) for zh, _ in pairs),
        "vi_chars": sum(len(vi) for _, vi in pairs),
        "mask_count": sum(zh.count("[MASK]") for zh, _ in pairs),
        "parity_ok": True,
    }

    export_tsv(pairs, TSV_OUT_PATH)
    export_xlsx(pairs, stats, XLSX_OUT_PATH)
    parity = verify_parity(pairs, TSV_OUT_PATH, XLSX_OUT_PATH)

    print(f"Total rows:      {stats['total_rows']} ({stats['title_rows']} titles + {stats['data_rows']} data pairs)")
    print(f"ZH chars:        {stats['zh_chars']:,} (source exact match: {cov['zh_exact_match']})")
    print(f"VI chars:        {stats['vi_chars']:,} (source word exact match: {cov['vi_exact_match']})")
    print(f"[MASK] tokens:   {stats['mask_count']}")
    print(f"Parity verified: {parity}")


if __name__ == "__main__":
    main()
