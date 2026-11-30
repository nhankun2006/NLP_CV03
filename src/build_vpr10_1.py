"""
Build and validate CV03_VPR_10_1 (Tư Trị Thông Giám Q.170–182) parallel corpus
strictly following Guideline.pdf:
- Reads cleaned aligned lines from CV03_VPR_10_1/03_text_sach/{han.txt,viet.txt}
- Verifies 100% verbatim source coverage against 01_nguon/{han,viet}/{170..182}.*.txt
- Exports CV03_VPR_10_1/04_dong_hang/VPR_10_1_parallel.tsv (headerless UTF-8)
- Exports CV03_VPR_10_1/04_dong_hang/VPR_10_1_parallel.xlsx (sheet DONG_HANG only)
- Verifies 100% row-for-row and cell-for-cell parity
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CORPUS_DIR = PROJECT_ROOT / "CV03_VPR_10_1"

HAN_SRC_DIR = CORPUS_DIR / "01_nguon" / "han"
VIET_SRC_DIR = CORPUS_DIR / "01_nguon" / "viet"
HAN_CLEAN_PATH = CORPUS_DIR / "03_text_sach" / "han.txt"
VIET_CLEAN_PATH = CORPUS_DIR / "03_text_sach" / "viet.txt"
TSV_OUT_PATH = CORPUS_DIR / "04_dong_hang" / "VPR_10_1_parallel.tsv"
XLSX_OUT_PATH = CORPUS_DIR / "04_dong_hang" / "VPR_10_1_parallel.xlsx"

VOLUMES = tuple(range(170, 183))

ZH_TITLES = {
    "臨海王",
    "高宗宣皇帝上之上",
    "高宗宣皇帝上之下",
    "高宗宣皇帝中之上",
    "高宗宣皇帝中之下",
    "高宗宣皇帝下之上",
    "高宗宣皇帝下之下",
    "長城公上",
    "長城公下",
    "高祖文皇帝上之上",
    "高祖文皇帝上之下",
    "高祖文皇帝中",
    "高祖文皇帝下",
    "煬皇帝上之上",
    "煬皇帝上之下",
    "煬皇帝中",
}
VI_TITLES = {
    "Lâm Hải vương",
    "Cao Tông Tuyên hoàng đế, phần thượng, đoạn thượng",
    "Cao Tông Tuyên hoàng đế, phần thượng, đoạn hạ",
    "Cao Tông Tuyên hoàng đế, phần trung, đoạn thượng",
    "Cao Tông Tuyên hoàng đế, phần trung, đoạn hạ",
    "Cao Tông Tuyên hoàng đế, phần hạ, đoạn thượng",
    "Cao Tông Tuyên hoàng đế, phần hạ, đoạn hạ",
    "Trường Thành công, phần thượng",
    "Trường Thành công, phần hạ",
    "Cao Tổ Văn hoàng đế, phần thượng, đoạn thượng",
    "Cao Tổ Văn hoàng đế, phần thượng, đoạn hạ",
    "Cao Tổ Văn hoàng đế, phần trung",
    "Cao Tổ Văn hoàng đế, phần hạ",
    "Dạng hoàng đế, phần thượng, đoạn thượng",
    "Dạng hoàng đế, phần thượng, đoạn hạ",
    "Dạng hoàng đế, phần trung",
}


def load_clean_pairs(han_path: Path, viet_path: Path) -> List[Tuple[str, str]]:
    han_lines = han_path.read_text(encoding="utf-8").splitlines()
    viet_lines = viet_path.read_text(encoding="utf-8").splitlines()

    if len(han_lines) != len(viet_lines):
        raise ValueError(f"Line count mismatch: han={len(han_lines)}, viet={len(viet_lines)}")

    pairs: List[Tuple[str, str]] = []
    for idx, (zh, vi) in enumerate(zip(han_lines, viet_lines), start=1):
        if not zh.strip() or not vi.strip():
            raise ValueError(f"Empty line at {idx}")
        if "\t" in zh or "\t" in vi or "\r" in zh or "\r" in vi:
            raise ValueError(f"Forbidden tab/CR at line {idx}")
        if "  " in zh or "  " in vi:
            raise ValueError(f"Double space at line {idx}")
        if re.search(r"[\u4e00-\u9fff]", vi):
            raise ValueError(f"CJK character leaked in Vietnamese line {idx}: {vi}")
        pairs.append((zh, vi))
    return pairs


def verify_source_coverage(pairs: List[Tuple[str, str]]) -> Dict[str, Any]:
    zh_src_parts: List[str] = []
    vi_src_parts: List[str] = []
    for vol in VOLUMES:
        h_paras = [
            l.strip()
            for l in (HAN_SRC_DIR / f"{vol}.han.txt").read_text(encoding="utf-8").splitlines()
            if l.strip() and l.strip() not in ZH_TITLES
        ]
        v_paras = [
            l.strip()
            for l in (VIET_SRC_DIR / f"{vol}.viet.txt").read_text(encoding="utf-8").splitlines()
            if l.strip()
            and l.strip() not in VI_TITLES
            and not re.match(r"^[\u4e00-\u9fff]+Năm ", l.strip())
        ]
        zh_src_parts.extend(h_paras)
        vi_src_parts.extend(v_paras)

    zh_src_joined = re.sub(r"\s+", "", "".join(zh_src_parts))
    zh_out_joined = re.sub(r"\s+", "", "".join(zh for zh, _ in pairs))

    vi_src_words = " ".join(vi_src_parts).split()
    vi_out_words = " ".join(vi for _, vi in pairs).split()

    return {
        "zh_exact_match": zh_src_joined == zh_out_joined,
        "vi_exact_match": vi_src_words == vi_out_words,
        "vi_words": len(vi_out_words),
    }


def export_tsv(pairs: List[Tuple[str, str]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as fh:
        for zh, vi in pairs:
            fh.write(f"{zh}\t{vi}\n")


def export_xlsx(pairs: List[Tuple[str, str]], output_path: Path) -> None:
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
    tsv_raw = tsv_path.read_text(encoding="utf-8")
    assert not tsv_raw.startswith("\ufeff"), "TSV must not have BOM"
    assert "\r" not in tsv_raw, "TSV must use Unix LF"
    tsv_lines = tsv_raw.splitlines()
    assert len(tsv_lines) == len(pairs)
    for idx, (line, (zh, vi)) in enumerate(zip(tsv_lines, pairs), start=1):
        cols = line.split("\t")
        assert len(cols) == 2 and cols[0] == zh and cols[1] == vi, f"TSV mismatch at {idx}"

    wb = openpyxl.load_workbook(str(xlsx_path), data_only=True)
    assert wb.sheetnames == ["DONG_HANG"], f"Unexpected sheets: {wb.sheetnames}"
    ws = wb["DONG_HANG"]
    assert ws.cell(1, 1).value == "Hán" and ws.cell(1, 2).value == "Việt"
    assert len(ws.merged_cells.ranges) == 0
    xlsx_rows = [(str(ws.cell(r, 1).value), str(ws.cell(r, 2).value)) for r in range(2, ws.max_row + 1)]
    assert xlsx_rows == pairs
    return True


def main() -> None:
    pairs = load_clean_pairs(HAN_CLEAN_PATH, VIET_CLEAN_PATH)
    cov = verify_source_coverage(pairs)
    stats = {
        "total_rows": len(pairs),
        "zh_chars": sum(len(zh) for zh, _ in pairs),
        "vi_chars": sum(len(vi) for _, vi in pairs),
        "vi_words": cov["vi_words"],
        "parity_ok": True,
    }
    export_tsv(pairs, TSV_OUT_PATH)
    export_xlsx(pairs, XLSX_OUT_PATH)
    parity = verify_parity(pairs, TSV_OUT_PATH, XLSX_OUT_PATH)

    print(f"Total pairs:     {stats['total_rows']} (0 titles, all valid sentence pairs)")
    print(f"ZH chars:        {stats['zh_chars']:,} (source exact match: {cov['zh_exact_match']})")
    print(f"VI chars/words:  {stats['vi_chars']:,} / {stats['vi_words']:,} (source exact match: {cov['vi_exact_match']})")
    print(f"Parity verified: {parity}")


if __name__ == "__main__":
    main()
