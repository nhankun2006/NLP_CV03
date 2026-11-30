"""
src/clean_chinese.py
====================
Text Extraction, Cleaning, Lacuna Masking, Collation Filtering,
and Sentence Segmentation for Classical Chinese (Hán văn) text
from pages 54 to 145 of 《越甸幽靈集全編》.

Features:
- Handles all 92 pages (pp. 54 to 145) from OCR text.
- Strips page boundary markers (========== PAGE N ==========).
- Unwraps 31 cross-page sentences across page boundaries.
- Replaces unreadable glyph '◇' (p. 135) and epigraphic lacuna '缺' on p. 54 with '[MASK]'
  while strictly preserving the 5 regular lexical occurrences of '缺'. Zero fabricated characters.
- Separates 21 modern collation apparatus notes (【校勘記】) from narrative text.
- Strips bracketed collation anchors (〔一〕 to 〔二六〕).
- Strictly segments Chinese sentences on terminators [。！？：.!?:], keeping trailing
  closing quotes (」, ”) and closing brackets attached.
- Exposes importable API functions, classes, and standalone CLI interface.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional, Tuple


PAGE_MARKER_PATTERN = re.compile(r"^========== PAGE (\d+) ==========\s*$", re.MULTILINE)
COLLATION_ANCHOR_PATTERN = re.compile(r"〔[一二三四五六七八九〇]+〕")
SENTENCE_SEGMENT_PATTERN = re.compile(r"([^。！？：.!?:]*?[。！？：.!?:][」”\"\'』〕）)]*)")

CHINESE_TERMINATORS = "。！？：.!?:」”』〕"

# Prefixes indicating narrative stories or section headers that end collation blocks
STORY_HEADING_PREFIXES = (
    "布蓋", "二徵", "協正", "校尉", "保國", "洪聖", "都統", "卻敵",
    "回天", "傘圓", "忠翊", "青山", "清錦", "徐道", "重補", "李濟",
    "粵甸", "歷代", "附錄", "卷二", "卷三", "趙越王", "太尉", "證安",
    "果毅", "應天", "盟主", "廣利", "開元", "衝天", "開天", "善護",
    "利濟", "國子", "乾海", "英烈", "陳朝", "靈彰"
)


def load_raw_chinese_text(filepath: str) -> str:
    """Load raw Chinese OCR text from file."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Source file not found: {filepath}")
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()


def parse_chinese_pages(raw_text: str) -> Dict[int, str]:
    """
    Parse OCR text into a dictionary of {page_number: page_text}.
    Expected pages are 54 through 145 (92 pages total).
    """
    chunks = re.split(r"========== PAGE (\d+) ==========\n?", raw_text)
    pages: Dict[int, str] = {}
    for i in range(1, len(chunks), 2):
        page_num = int(chunks[i])
        page_content = chunks[i + 1]
        pages[page_num] = page_content
    return pages


def find_cross_page_transitions(pages_dict: Dict[int, str]) -> List[Tuple[int, int, str, str]]:
    """
    Identify cross-page sentence transitions where a page ends mid-sentence
    (i.e. does not end in a terminator or closing quote/bracket).
    Returns list of (curr_page, next_page, curr_tail, next_head).
    """
    transitions: List[Tuple[int, int, str, str]] = []
    page_numbers = sorted(pages_dict.keys())
    for idx in range(len(page_numbers) - 1):
        p1 = page_numbers[idx]
        p2 = page_numbers[idx + 1]
        t1 = pages_dict[p1].strip()
        t2 = pages_dict[p2].strip()
        if not t1 or not t2:
            continue
        last_char = t1[-1]
        if last_char not in CHINESE_TERMINATORS:
            transitions.append((p1, p2, t1[-15:], t2[:15]))
    return transitions


def unwrap_cross_page_text(pages_dict: Dict[int, str]) -> str:
    """
    Join text across all pages, unwrapping the cross-page sentence breaks so that
    mid-sentence page boundaries are continuous without artificial line breaks.
    """
    page_numbers = sorted(pages_dict.keys())
    unwrapped = ""
    for p in page_numbers:
        pt = pages_dict[p].strip()
        if not pt:
            continue
        if unwrapped:
            if unwrapped[-1] not in CHINESE_TERMINATORS:
                # Page p-1 ended mid-sentence: join directly to page p without newline
                unwrapped += pt
            else:
                unwrapped += "\n" + pt
        else:
            unwrapped = pt
    return unwrapped


def mask_unreadable_characters(text: str) -> str:
    """
    Replace unreadable or ambiguous characters with [MASK] per Requirement R1:
    1. Unreadable glyph '◇' (U+25C7) on p. 135 -> [MASK]
    2. Epigraphic stone lacuna '缺' on p. 54 -> [MASK]
    Strictly preserves the 5 regular lexical occurrences of '缺' in the narrative.
    Zero fabricated characters.
    """
    # Mask explicit placeholder glyph ◇
    text = text.replace("◇", "[MASK]")

    # Mask epigraphic lacuna 缺 on p. 54:
    # "都龍編卽其地。缺後於此建陵焉" -> "都龍編卽其地。[MASK]後於此建陵焉"
    lacuna_target = "都龍編卽其地。缺後於此建陵焉"
    lacuna_replacement = "都龍編卽其地。[MASK]後於此建陵焉"
    if lacuna_target in text:
        text = text.replace(lacuna_target, lacuna_replacement)
    elif "缺後於此建陵焉" in text:
        text = text.replace("缺後於此建陵焉", "[MASK]後於此建陵焉")

    return text


def strip_collation_anchors(text: str) -> str:
    """
    Remove bracketed collation apparatus anchors (e.g. 〔一〕 to 〔二六〕).
    """
    return COLLATION_ANCHOR_PATTERN.sub("", text)


def extract_collation_notes(text: str) -> Tuple[str, List[str]]:
    """
    Separate modern collation notes (【校勘記】) from narrative text.
    Returns (narrative_text, collation_blocks).
    """
    lines = text.split("\n")
    narrative_lines: List[str] = []
    collation_blocks: List[str] = []
    current_collation: List[str] = []
    in_collation = False

    for line in lines:
        if line.strip() == "【校勘記】":
            in_collation = True
            current_collation.append(line)
            continue

        if in_collation:
            if line.startswith("========== PAGE"):
                current_collation.append(line)
                continue

            l_s = line.strip()
            if not l_s:
                current_collation.append(line)
                continue

            is_new_story = any(l_s.startswith(pfx) for pfx in STORY_HEADING_PREFIXES)

            # Collation lines either start with anchor 〔, or are continuation lines
            if l_s.startswith("〔") or (current_collation and not current_collation[-1].startswith("========== PAGE") and not is_new_story):
                current_collation.append(line)
            else:
                # End of collation block: flush page markers that belong to next narrative section
                trailing_pages: List[str] = []
                while current_collation and current_collation[-1].startswith("========== PAGE"):
                    trailing_pages.insert(0, current_collation.pop())
                collation_blocks.append("\n".join(current_collation))
                current_collation = []
                in_collation = False
                narrative_lines.extend(trailing_pages)
                narrative_lines.append(line)
        else:
            narrative_lines.append(line)

    if current_collation:
        trailing_pages = []
        while current_collation and current_collation[-1].startswith("========== PAGE"):
            trailing_pages.insert(0, current_collation.pop())
        collation_blocks.append("\n".join(current_collation))
        narrative_lines.extend(trailing_pages)

    return "\n".join(narrative_lines), collation_blocks


def clean_chinese_text(
    text: str,
    strip_markers: bool = True,
    mask_lacunae: bool = True,
    strip_anchors: bool = True,
    remove_indentation: bool = True,
) -> str:
    """
    Apply preprocessing and cleaning steps to Chinese text.
    """
    if strip_markers:
        text = PAGE_MARKER_PATTERN.sub("", text)
    if remove_indentation:
        text = text.replace("\u3000", "")
    if mask_lacunae:
        text = mask_unreadable_characters(text)
    if strip_anchors:
        text = strip_collation_anchors(text)
    return text


def segment_chinese_sentences(text: str) -> List[str]:
    """
    Strictly segment Chinese sentences on [。！？：.!?: ] per Requirement R1,
    keeping trailing quotation marks (」, ”) and closing brackets attached.
    Removes internal newlines, tabs, and excess whitespace to ensure clean, single-line sentences.
    """
    raw_segments = SENTENCE_SEGMENT_PATTERN.findall(text)
    sentences: List[str] = []
    for seg in raw_segments:
        # Strip outer whitespace
        s = seg.strip()
        if not s:
            continue
        # Remove line breaks and tabs within Chinese sentences
        s = re.sub(r"[\r\n\t]+", "", s)
        # Normalize internal multiple spaces if any
        s = re.sub(r" +", " ", s).strip()
        if s:
            sentences.append(s)
    return sentences


class ChineseCleaner:
    """
    Orchestrates ingestion, page-level tracking, cross-page unwrapping,
    lacuna masking, collation separation, and sentence segmentation
    for Classical Chinese text.
    """

    def __init__(
        self,
        mask_lacunae: bool = True,
        strip_anchors: bool = True,
        separate_collation: bool = True,
    ):
        self.mask_lacunae = mask_lacunae
        self.strip_anchors = strip_anchors
        self.separate_collation = separate_collation

    def process_file(self, filepath: str) -> Dict[str, Any]:
        raw_text = load_raw_chinese_text(filepath)
        return self.process_text(raw_text)

    def process_text(self, raw_text: str) -> Dict[str, Any]:
        # 1. Parse pages
        pages = parse_chinese_pages(raw_text)

        # 2. Find cross-page transitions
        transitions = find_cross_page_transitions(pages)

        # 3. Separate collation apparatus if requested
        if self.separate_collation:
            narrative_raw, collation_blocks = extract_collation_notes(raw_text)
        else:
            narrative_raw = raw_text
            collation_blocks = []

        # 4. Clean narrative text
        cleaned_narrative = clean_chinese_text(
            narrative_raw,
            strip_markers=True,
            mask_lacunae=self.mask_lacunae,
            strip_anchors=self.strip_anchors,
        )

        # 5. Segment narrative sentences
        narrative_sentences = segment_chinese_sentences(cleaned_narrative)

        # 6. Collation sentences if present
        collation_sentences: List[str] = []
        if collation_blocks:
            collation_combined = "\n".join(collation_blocks)
            cleaned_collation = clean_chinese_text(
                collation_combined,
                strip_markers=True,
                mask_lacunae=self.mask_lacunae,
                strip_anchors=False,  # preserve collation numbering in apparatus
            )
            collation_sentences = segment_chinese_sentences(cleaned_collation)

        # 7. Unwrapped all text (both narrative and collation) for comprehensive verification
        unwrapped_all = unwrap_cross_page_text(pages)
        cleaned_all = clean_chinese_text(
            unwrapped_all,
            strip_markers=True,
            mask_lacunae=self.mask_lacunae,
            strip_anchors=self.strip_anchors,
        )
        all_sentences = segment_chinese_sentences(cleaned_all)

        return {
            "total_pages": len(pages),
            "pages": pages,
            "cross_page_transitions_count": len(transitions),
            "cross_page_transitions": transitions,
            "narrative_text": cleaned_narrative,
            "collation_blocks_count": len(collation_blocks),
            "collation_blocks": collation_blocks,
            "narrative_sentences_count": len(narrative_sentences),
            "narrative_sentences": narrative_sentences,
            "collation_sentences_count": len(collation_sentences),
            "collation_sentences": collation_sentences,
            "all_sentences_count": len(all_sentences),
            "all_sentences": all_sentences,
        }


def main():
    parser = argparse.ArgumentParser(
        description="Clean and segment Classical Chinese text from pages 54-145 of 《越甸幽靈集全編》."
    )
    parser.add_argument(
        "--input",
        "-i",
        default="/home/nhankuun2006/Documents/NLP/Project_CV03/VN_VietNam_HanVan_TieuThuyet_TapThanh_ChiVer_02_OCR_pages_54_to_145.txt",
        help="Path to input OCR text file.",
    )
    parser.add_argument(
        "--output",
        "-o",
        default=None,
        help="Path to output file for segmented sentences (one per line).",
    )
    parser.add_argument(
        "--include-collation",
        action="store_true",
        help="Include collation notes in output sentences.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON.",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Print processing statistics to stderr.",
    )

    args = parser.parse_args()

    cleaner = ChineseCleaner()
    results = cleaner.process_file(args.input)

    sentences = results["all_sentences"] if args.include_collation else results["narrative_sentences"]

    if args.stats or not args.output and not args.json:
        sys.stderr.write(f"Total Pages Parsed: {results['total_pages']} (pp. 54 to 145)\n")
        sys.stderr.write(f"Cross-Page Sentence Breaks Unwrapped: {results['cross_page_transitions_count']}\n")
        sys.stderr.write(f"Collation Blocks Separated: {results['collation_blocks_count']}\n")
        sys.stderr.write(f"Narrative Sentences: {results['narrative_sentences_count']}\n")
        sys.stderr.write(f"Collation Sentences: {results['collation_sentences_count']}\n")
        sys.stderr.write(f"Total Sentences (Narrative + Collation): {results['all_sentences_count']}\n")

    if args.json:
        output_data = {
            "total_pages": results["total_pages"],
            "cross_page_transitions_count": results["cross_page_transitions_count"],
            "collation_blocks_count": results["collation_blocks_count"],
            "narrative_sentences_count": results["narrative_sentences_count"],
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
