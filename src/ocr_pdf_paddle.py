"""OCR a scanned PDF using PaddleOCR with vertical/horizontal reading-order sorting and resume support."""

from __future__ import annotations

import argparse
import gc
import json
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path

os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")

import numpy as np
import pymupdf
from paddleocr import PaddleOCR


@dataclass(frozen=True)
class OCRLine:
    """Single recognized text box on a page."""

    x1: int
    y1: int
    x2: int
    y2: int
    text: str
    score: float

    @property
    def width(self) -> int:
        return max(1, self.x2 - self.x1)

    @property
    def height(self) -> int:
        return max(1, self.y2 - self.y1)

    @property
    def x_center(self) -> float:
        return 0.5 * (self.x1 + self.x2)

    @property
    def y_center(self) -> float:
        return 0.5 * (self.y1 + self.y2)

    @property
    def is_vertical(self) -> bool:
        return self.height > 1.2 * self.width


def _group_and_sort_vertical_columns(lines: list[OCRLine], img_w: int) -> list[OCRLine]:
    """Group vertical body lines into columns (right-to-left) and sort top-to-bottom within each."""
    if not lines:
        return []
    col_tol = max(18.0, 0.022 * img_w)
    sorted_by_x = sorted(lines, key=lambda item: -item.x_center)
    columns: list[list[OCRLine]] = []
    col_centers: list[float] = []

    for item in sorted_by_x:
        if not columns:
            columns.append([item])
            col_centers.append(item.x_center)
            continue

        last_col = columns[-1]
        last_center = col_centers[-1]
        # Check center proximity or strong horizontal overlap with the current column.
        overlap_x = min(item.x2, max(x.x2 for x in last_col)) - max(item.x1, min(x.x1 for x in last_col))
        min_w = min(item.width, min(x.width for x in last_col))
        if abs(item.x_center - last_center) <= col_tol or (overlap_x > 0.5 * min_w and abs(item.x_center - last_center) <= 1.6 * col_tol):
            last_col.append(item)
            col_centers[-1] = sum(x.x_center for x in last_col) / len(last_col)
        else:
            columns.append([item])
            col_centers.append(item.x_center)

    ordered: list[OCRLine] = []
    for col in columns:
        col.sort(key=lambda item: (item.y1, item.x1))
        ordered.extend(col)
    return ordered


def _group_and_sort_horizontal_rows(lines: list[OCRLine], img_h: int) -> list[OCRLine]:
    """Group horizontal lines into rows (top-to-bottom) and sort left-to-right within each."""
    if not lines:
        return []
    row_tol = max(14.0, 0.015 * img_h)
    sorted_by_y = sorted(lines, key=lambda item: item.y_center)
    rows: list[list[OCRLine]] = []
    row_centers: list[float] = []

    for item in sorted_by_y:
        if not rows:
            rows.append([item])
            row_centers.append(item.y_center)
            continue
        if abs(item.y_center - row_centers[-1]) <= row_tol:
            rows[-1].append(item)
            row_centers[-1] = sum(x.y_center for x in rows[-1]) / len(rows[-1])
        else:
            rows.append([item])
            row_centers.append(item.y_center)

    ordered: list[OCRLine] = []
    for row in rows:
        row.sort(key=lambda item: (item.x1, item.y1))
        ordered.extend(row)
    return ordered


def sort_ocr_lines(
    boxes: list[list[int]] | np.ndarray,
    texts: list[str],
    scores: list[float],
    img_w: int,
    img_h: int,
    min_score: float = 0.45,
) -> list[OCRLine]:
    """Filter noise/watermarks and sort OCR lines in natural reading order."""
    items: list[OCRLine] = []
    for box, raw_text, score in zip(boxes, texts, scores):
        text = str(raw_text).strip()
        if not text or float(score) < min_score:
            continue
        x1, y1, x2, y2 = (int(box[0]), int(box[1]), int(box[2]), int(box[3]))
        # Drop Chaoxing PDG corner watermark.
        if text.upper() in {"PDG", "PD"} and y1 > 0.70 * img_h:
            continue
        items.append(OCRLine(x1=x1, y1=y1, x2=x2, y2=y2, text=text, score=float(score)))

    if not items:
        return []

    vert_chars = sum(len(item.text) for item in items if item.is_vertical)
    horiz_chars = sum(len(item.text) for item in items if not item.is_vertical)

    if vert_chars > horiz_chars:
        headers = [item for item in items if not item.is_vertical and item.y_center < 0.10 * img_h]
        footers = [item for item in items if not item.is_vertical and item.y_center > 0.85 * img_h]
        header_set = set(range(len(items)))
        body = [
            item
            for item in items
            if item not in headers and item not in footers
        ]
        del header_set
        return (
            _group_and_sort_horizontal_rows(headers, img_h)
            + _group_and_sort_vertical_columns(body, img_w)
            + _group_and_sort_horizontal_rows(footers, img_h)
        )

    return _group_and_sort_horizontal_rows(items, img_h)


def build_ocr_engine(cpu_threads: int, batch_size: int) -> PaddleOCR:
    """Initialize PaddleOCR with PP-OCRv5 mobile det + server rec for high Traditional Chinese accuracy."""
    return PaddleOCR(
        text_detection_model_name="PP-OCRv5_mobile_det",
        text_recognition_model_name="PP-OCRv5_server_rec",
        text_recognition_batch_size=batch_size,
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        enable_mkldnn=False,
        cpu_threads=cpu_threads,
    )


def load_checkpoint(checkpoint_path: Path) -> dict[int, dict]:
    """Load already-processed pages from a JSONL checkpoint file."""
    done: dict[int, dict] = {}
    if not checkpoint_path.exists():
        return done
    with checkpoint_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            done[int(record["page"])] = record
    return done


def write_full_text(output_path: Path, total_pages: int, records: dict[int, dict]) -> None:
    """Assemble the full OCR text output with project-standard page markers."""
    tmp_path = output_path.with_suffix(output_path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8") as fh:
        for page_num in range(1, total_pages + 1):
            rec = records.get(page_num)
            text = rec["text"] if rec else ""
            fh.write(f"========== PAGE {page_num} ==========\n")
            if text:
                fh.write(text)
                fh.write("\n")
            fh.write("\n")
    tmp_path.replace(output_path)


def parse_pages_arg(pages_arg: str | None, total_pages: int) -> list[int]:
    """Parse comma-separated 1-indexed page numbers or return all pages."""
    if not pages_arg:
        return list(range(1, total_pages + 1))
    pages = []
    for part in pages_arg.split(","):
        part = part.strip()
        if "-" in part:
            start_s, end_s = part.split("-", 1)
            pages.extend(range(int(start_s), int(end_s) + 1))
        else:
            pages.append(int(part))
    return [p for p in pages if 1 <= p <= total_pages]


def main() -> None:
    parser = argparse.ArgumentParser(description="Full PDF OCR using PaddleOCR.")
    parser.add_argument("--pdf", type=Path, required=True, help="Path to input PDF.")
    parser.add_argument("--output", type=Path, required=True, help="Path to final TXT output.")
    parser.add_argument("--checkpoint", type=Path, required=True, help="Path to JSONL checkpoint.")
    parser.add_argument("--dpi", type=int, default=120, help="Render DPI (default: 120).")
    parser.add_argument("--cpu-threads", type=int, default=4, help="Paddle CPU threads (default: 4).")
    parser.add_argument("--batch-size", type=int, default=16, help="Rec batch size (default: 16).")
    parser.add_argument("--min-score", type=float, default=0.45, help="Min confidence score (default: 0.45).")
    parser.add_argument("--pages", type=str, default=None, help="Optional 1-indexed pages (e.g. 1,54,110).")
    args = parser.parse_args()

    doc = pymupdf.open(str(args.pdf))
    total_pages = len(doc)
    target_pages = parse_pages_arg(args.pages, total_pages)

    done = load_checkpoint(args.checkpoint)
    remaining = [p for p in target_pages if p not in done]
    print(
        f"PDF: {args.pdf.name} | total_pages={total_pages} | target={len(target_pages)} "
        f"| cached={len(target_pages) - len(remaining)} | remaining={len(remaining)}",
        flush=True,
    )

    if remaining:
        ocr = build_ocr_engine(cpu_threads=args.cpu_threads, batch_size=args.batch_size)
        args.checkpoint.parent.mkdir(parents=True, exist_ok=True)
        t_start = time.time()

        with args.checkpoint.open("a", encoding="utf-8") as ckpt_fh:
            for idx, page_num in enumerate(remaining, start=1):
                t0 = time.time()
                page = doc[page_num - 1]
                pix = page.get_pixmap(dpi=args.dpi, colorspace=pymupdf.csRGB)
                img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3).copy()

                res = ocr.predict(img)[0]
                ordered = sort_ocr_lines(
                    boxes=res["rec_boxes"],
                    texts=res["rec_texts"],
                    scores=res["rec_scores"],
                    img_w=pix.width,
                    img_h=pix.height,
                    min_score=args.min_score,
                )
                page_text = "\n".join(line.text for line in ordered)
                avg_score = (
                    sum(line.score for line in ordered) / len(ordered) if ordered else 0.0
                )
                dt = time.time() - t0

                record = {
                    "page": page_num,
                    "lines": len(ordered),
                    "avg_score": round(avg_score, 4),
                    "seconds": round(dt, 2),
                    "text": page_text,
                }
                ckpt_fh.write(json.dumps(record, ensure_ascii=False) + "\n")
                ckpt_fh.flush()
                done[page_num] = record

                elapsed = time.time() - t_start
                eta_min = (elapsed / idx) * (len(remaining) - idx) / 60.0
                print(
                    f"[{idx}/{len(remaining)}] Page {page_num}/{total_pages}: "
                    f"lines={len(ordered)}, avg_score={avg_score:.3f}, {dt:.2f}s | ETA={eta_min:.1f}m",
                    flush=True,
                )

                del img, pix, res
                if idx % 20 == 0:
                    gc.collect()
                    write_full_text(args.output, total_pages, done)

    write_full_text(args.output, total_pages, done)
    print(f"Saved full OCR output to {args.output}", flush=True)


if __name__ == "__main__":
    main()
