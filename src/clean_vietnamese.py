"""
src/clean_vietnamese.py
=======================
Text Extraction, Cleansing, Footnote Stripping, and Sentence Segmentation
for the Vietnamese translation from pages 19 to 110 of `viet-dien-u-linh-tap-ly-te-xuyen.pdf`.

Features:
- Extracts text via `/usr/bin/pdftotext` specifically for pages 19 to 110
  (discarding Front Matter and Dẫn Nhập pp. 1-18).
- Strips running headers (`Việt Điện U Linh Tập – Lý Tế Xuyên`) and footers
  (`http://www.lichsuvietnam.info`, `Page \\d+`).
- Detects and strips bottom footnote blocks (pp. 19-83, footnotes 36 to 145).
- Cleans in-text superscript footnote calls (e.g. `hoạn.142` -> `hoạn.`, `sai.135` -> `sai.`)
  while strictly preserving genuine historical numbers (e.g. `ở châu 48 năm`, dates, era numbers).
- Sentence segmentation per Requirement R2: strictly segments on `[.!?:]`,
  retaining trailing quotation marks and closing brackets attached.
- Exposes importable functions, classes, and a standalone CLI interface.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple


RUNNING_HEADER = "Việt Điện U Linh Tập – Lý Tế Xuyên"
FOOTER_URL = "http://www.lichsuvietnam.info"
FOOTER_PAGE_PATTERN = re.compile(r"^\s*Page \d+\s*$", re.MULTILINE)
STANDALONE_NUMBER_LINE = re.compile(r"^\s*(\d{2,3})\s*$")
SENTENCE_SEGMENT_PATTERN = re.compile(r"([^.!?:]*?[.!?:][\"”’\'\)\]]*)")


def extract_raw_pages_from_pdf(
    pdf_path: str,
    start_page: int = 19,
    end_page: int = 110,
    pdftotext_bin: str = "/usr/bin/pdftotext",
) -> Dict[int, str]:
    """
    Extract text from PDF for pages start_page to end_page using pdftotext.
    Returns a dictionary of {page_number: raw_page_text}.
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")
    if not os.path.exists(pdftotext_bin):
        raise FileNotFoundError(f"pdftotext binary not found at: {pdftotext_bin}")

    cmd = [pdftotext_bin, "-f", str(start_page), "-l", str(end_page), pdf_path, "-"]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)

    raw_output = result.stdout
    # pdftotext delimits pages with form feed '\x0c'
    page_chunks = raw_output.split("\x0c")
    if page_chunks and not page_chunks[-1].strip():
        page_chunks.pop()

    pages: Dict[int, str] = {}
    for idx, chunk in enumerate(page_chunks):
        p_num = start_page + idx
        pages[p_num] = chunk

    return pages


def strip_headers_and_footers(page_text: str) -> str:
    """
    Strip running header and footer lines from a single page's text.
    """
    lines = page_text.split("\n")
    cleaned_lines = []
    for line in lines:
        stripped = line.strip()
        if RUNNING_HEADER in stripped:
            continue
        if FOOTER_URL in stripped:
            continue
        if FOOTER_PAGE_PATTERN.match(line):
            continue
        cleaned_lines.append(line)
    return "\n".join(cleaned_lines)


def separate_bottom_footnotes(page_text: str) -> Tuple[str, List[int], List[str]]:
    """
    Detect and extract bottom footnote blocks.
    In the PDF, footnote blocks start with a standalone number line (e.g. '36').
    Returns (body_text, footnote_numbers, footnote_lines).
    """
    lines = page_text.split("\n")
    fn_indices = [i for i, l in enumerate(lines) if STANDALONE_NUMBER_LINE.match(l)]

    if not fn_indices:
        return page_text, [], []

    first_fn_idx = fn_indices[0]
    body_lines = lines[:first_fn_idx]
    fn_lines = lines[first_fn_idx:]

    fn_numbers: List[int] = []
    for idx in fn_indices:
        match = STANDALONE_NUMBER_LINE.match(lines[idx])
        if match:
            fn_numbers.append(int(match.group(1)))

    return "\n".join(body_lines), fn_numbers, fn_lines


def clean_intext_footnote_calls(text: str, fn_numbers: Optional[List[int]] = None) -> str:
    """
    Clean in-text superscript footnote calls from body text.
    e.g. 'hoạn.142' -> 'hoạn.', 'sai.135' -> 'sai.', 'Quảng Tín 36,' -> 'Quảng Tín,'
    Crucially protects genuine historical quantities like 'ở châu 48 năm', '5 năm', '1706'.
    """
    # Negative lookahead: do not match if immediately followed by 'năm' as a duration (e.g. '48 năm.')
    # (Footnote calls preceding era years are followed by 'năm đầu', whereas durations are followed by punctuation)
    duration_lookahead = r"(?!\s*năm(?:\s*[,.;:!?]|\s*$))"

    if fn_numbers:
        # Sort descending so 3-digit numbers are matched before 2-digit prefixes if any
        for fn in sorted(fn_numbers, reverse=True):
            # Pattern 1: Attached directly to punctuation, e.g. hoạn.142, sai.135, Thành)51, tiên. 52
            text = re.sub(rf"(?<=[.,;:!?\)])\s*{fn}\b", "", text)
            # Pattern 2: Attached directly to word, e.g. mất116, Thắng109, Đằng Châu143, anh145
            text = re.sub(rf"(?<=[a-zA-Zà-ỹÀ-Ỹ]){fn}\b{duration_lookahead}", "", text)
            # Pattern 3: Preceded by space, followed by punctuation, letter, or end of line
            text = re.sub(rf"\s+{fn}\b{duration_lookahead}(?=[,.;:!?]|\s+[a-zà-ỹA-ZÀ-Ỹ]|\s*$)", "", text)
    else:
        # Fallback when fn_numbers is not passed: clean footnote numbers in range 36..145
        text = re.sub(r"(?<=[.,;:!?\)])\s*(?:[3-9]\d|1[0-4]\d)\b", "", text)
        text = re.sub(rf"(?<=[a-zA-Zà-ỹÀ-Ỹ])(?:[3-9]\d|1[0-4]\d)\b{duration_lookahead}", "", text)
        text = re.sub(rf"\s+(?:[3-9]\d|1[0-4]\d)\b{duration_lookahead}(?=[,.;:!?]|\s+[a-zà-ỹA-ZÀ-Ỹ]|\s*$)", "", text)

    return text


def clean_single_page(
    page_text: str,
    strip_header_footer: bool = True,
    strip_footnotes: bool = True,
) -> Tuple[str, List[int]]:
    """
    Run full cleaning pipeline on a single page of Vietnamese text.
    Returns (cleaned_body_text, footnote_numbers_removed).
    """
    if strip_header_footer:
        page_text = strip_headers_and_footers(page_text)

    fn_numbers: List[int] = []
    if strip_footnotes:
        page_text, fn_numbers, _ = separate_bottom_footnotes(page_text)
        page_text = clean_intext_footnote_calls(page_text, fn_numbers)

    return page_text, fn_numbers


def segment_vietnamese_sentences(text: str) -> List[str]:
    """
    Strictly segment Vietnamese sentences on [.!?:] per Requirement R2,
    keeping trailing quotation marks (", ”, ’, ') and closing brackets (), ]) attached.
    Normalizes internal linebreaks and whitespace to single spaces.
    Ensures zero newlines and zero tabs inside each sentence.
    """
    raw_segments = SENTENCE_SEGMENT_PATTERN.findall(text)
    sentences: List[str] = []
    for seg in raw_segments:
        # Normalize whitespace
        s = " ".join(seg.split()).strip()
        if s:
            sentences.append(s)
    return sentences


class VietnameseCleaner:
    """
    Orchestrates PDF text extraction, running header/footer elimination,
    bottom footnote stripping, in-text footnote call removal,
    and sentence segmentation for Vietnamese translation text.
    """

    def __init__(
        self,
        start_page: int = 19,
        end_page: int = 110,
        pdftotext_bin: str = "/usr/bin/pdftotext",
    ):
        self.start_page = start_page
        self.end_page = end_page
        self.pdftotext_bin = pdftotext_bin

    def process_pdf(self, pdf_path: str) -> Dict[str, Any]:
        # 1. Extract raw pages from PDF
        raw_pages = extract_raw_pages_from_pdf(
            pdf_path,
            start_page=self.start_page,
            end_page=self.end_page,
            pdftotext_bin=self.pdftotext_bin,
        )

        # 2. Clean each page
        cleaned_pages: Dict[int, str] = {}
        all_fn_numbers: List[int] = []
        for p_num, content in sorted(raw_pages.items()):
            cleaned_body, fns = clean_single_page(content)
            cleaned_pages[p_num] = cleaned_body
            all_fn_numbers.extend(fns)

        # 3. Combine cleaned pages into unified body text
        combined_body = "\n".join(
            cleaned_pages[p_num].strip() for p_num in sorted(cleaned_pages.keys()) if cleaned_pages[p_num].strip()
        )

        # 4. Segment sentences strictly per R2
        sentences = segment_vietnamese_sentences(combined_body)

        return {
            "total_pages_extracted": len(raw_pages),
            "start_page": self.start_page,
            "end_page": self.end_page,
            "raw_pages": raw_pages,
            "cleaned_pages": cleaned_pages,
            "combined_body": combined_body,
            "footnotes_removed_count": len(all_fn_numbers),
            "footnote_numbers": all_fn_numbers,
            "sentences_count": len(sentences),
            "sentences": sentences,
        }


def main():
    parser = argparse.ArgumentParser(
        description="Extract, clean, and segment Vietnamese text from pages 19-110 of viet-dien-u-linh-tap-ly-te-xuyen.pdf."
    )
    parser.add_argument(
        "--pdf",
        "-p",
        default="/home/nhankuun2006/Documents/NLP/Project_CV03/viet-dien-u-linh-tap-ly-te-xuyen.pdf",
        help="Path to input Vietnamese PDF file.",
    )
    parser.add_argument(
        "--start-page",
        type=int,
        default=19,
        help="First page to extract (default: 19).",
    )
    parser.add_argument(
        "--end-page",
        type=int,
        default=110,
        help="Last page to extract (default: 110).",
    )
    parser.add_argument(
        "--output",
        "-o",
        default=None,
        help="Path to output file for segmented sentences (one per line).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON.",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Print extraction and cleaning statistics to stderr.",
    )

    args = parser.parse_args()

    cleaner = VietnameseCleaner(start_page=args.start_page, end_page=args.end_page)
    results = cleaner.process_pdf(args.pdf)

    sentences = results["sentences"]

    if args.stats or not args.output and not args.json:
        sys.stderr.write(f"Pages Extracted: {results['total_pages_extracted']} (pp. {args.start_page} to {args.end_page})\n")
        sys.stderr.write(f"Footnotes Removed: {results['footnotes_removed_count']} (Footnotes {min(results['footnote_numbers'])} to {max(results['footnote_numbers'])})\n")
        sys.stderr.write(f"Vietnamese Sentences Segmented: {results['sentences_count']}\n")

    if args.json:
        output_data = {
            "total_pages_extracted": results["total_pages_extracted"],
            "start_page": results["start_page"],
            "end_page": results["end_page"],
            "footnotes_removed_count": results["footnotes_removed_count"],
            "sentences_count": results["sentences_count"],
            "sentences": sentences,
        }
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                json.dump(output_data, f, ensure_ascii=False, indent=2)
        else:
            print(json.dumps(output_data, ensure_ascii=False, indent=2))
    elif args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            for s in sentences:
                f.write(s + "\n")
        sys.stderr.write(f"Wrote {len(sentences)} sentences to {args.output}\n")
    elif not args.stats:
        for s in sentences:
            print(s)


if __name__ == "__main__":
    main()
