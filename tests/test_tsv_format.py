"""
Tests for TSV file formatting, encoding, delimitation, and row integrity.
Covers Tier 1 (Feature Coverage) and Tier 2 (Boundary & Corner Cases).
"""

from pathlib import Path
import pytest
import re


# ==============================================================================
# Feature 1: TSV File Existence & Encoding
# ==============================================================================

def test_tsv_file_exists(active_tsv_path: Path):
    """Tier 1: TSV deliverable file must exist on disk."""
    assert active_tsv_path.exists(), f"Target TSV file does not exist: {active_tsv_path}"


def test_tsv_file_non_zero_size(active_tsv_path: Path):
    """Tier 1: TSV deliverable file must not be empty (size > 0 bytes)."""
    assert active_tsv_path.exists(), f"Target TSV file does not exist: {active_tsv_path}"
    assert active_tsv_path.stat().st_size > 0, f"TSV file is 0 bytes: {active_tsv_path}"


def test_tsv_utf8_decodable(raw_tsv_bytes: bytes):
    """Tier 1: TSV deliverable must be cleanly decodable as UTF-8."""
    try:
        decoded = raw_tsv_bytes.decode("utf-8")
        assert len(decoded) > 0
    except UnicodeDecodeError as e:
        pytest.fail(f"TSV is not valid UTF-8: {e}")


def test_tsv_no_utf8_bom(raw_tsv_bytes: bytes):
    """Tier 1: TSV deliverable must not start with a UTF-8 Byte Order Mark (BOM: EF BB BF)."""
    assert not raw_tsv_bytes.startswith(b"\xef\xbb\xbf"), (
        "TSV file contains UTF-8 BOM (0xEF, 0xBB, 0xBF). Spec requires UTF-8 without BOM."
    )


def test_tsv_no_null_bytes(raw_tsv_bytes: bytes):
    """Tier 1: TSV file must not contain null bytes (0x00)."""
    assert b"\x00" not in raw_tsv_bytes, "TSV file contains illegal null byte (0x00)."


def test_tsv_unix_lf_line_endings(raw_tsv_bytes: bytes, is_example_mode: bool):
    """Tier 2: TSV file must use Unix LF (\\n) line endings, not Windows CRLF (\\r\\n)."""
    if is_example_mode:
        pytest.skip("example.tsv contains CRLF line endings; target deliverable strictly enforces Unix LF.")
    crlf_count = raw_tsv_bytes.count(b"\r\n")
    assert crlf_count == 0, f"TSV file contains {crlf_count} Windows CRLF (\\r\\n) line endings."


def test_tsv_no_surrounding_quotes(tsv_lines: list[str]):
    """Tier 2: TSV fields must not be enclosed in quotes (QUOTE_NONE spec)."""
    for idx, line in enumerate(tsv_lines):
        # Check if entire line or individual fields start and end with quotes
        parts = line.split("\t")
        for part in parts:
            trimmed = part.strip()
            if len(trimmed) > 1:
                assert not (trimmed.startswith('"') and trimmed.endswith('"')), (
                    f"Line {idx + 1} field is enclosed in quotes: {trimmed[:30]}"
                )


def test_tsv_no_trailing_spaces_on_lines(tsv_lines: list[str], is_example_mode: bool):
    """Tier 2: Lines should not end in trailing whitespace."""
    if is_example_mode:
        pytest.skip("example.tsv has minor trailing spaces on select lines; enforced strictly on target corpus.")
    trailing_space_lines = [idx + 1 for idx, line in enumerate(tsv_lines) if line.endswith(" ")]
    assert not trailing_space_lines, f"Found trailing spaces on lines: {trailing_space_lines[:10]}"


def test_tsv_line_1_tab_delimiter(tsv_lines: list[str], is_example_mode: bool):
    """Tier 2: Line 1 must strictly contain a tab delimiter (preventing example.tsv line 1 defect)."""
    if is_example_mode:
        pytest.skip("example.tsv has known line 1 space defect (Survey 1); strict tab enforced on target.")
    assert len(tsv_lines) > 0, "TSV file has no lines."
    assert "\t" in tsv_lines[0], f"Line 1 does not contain tab delimiter: {repr(tsv_lines[0][:60])}"


def test_tsv_no_empty_lines(raw_tsv_bytes: bytes):
    """Tier 2: TSV file must not contain blank or empty lines in the middle of data."""
    text = raw_tsv_bytes.decode("utf-8")
    lines = text.split("\n")
    # Allow at most one trailing newline at EOF
    if lines and lines[-1] == "":
        lines.pop()
    empty_line_indices = [idx + 1 for idx, line in enumerate(lines) if not line.strip()]
    assert not empty_line_indices, f"Found blank lines at indices: {empty_line_indices}"


# ==============================================================================
# Feature 2: TSV Tab Delimitation & Column Structure
# ==============================================================================

def test_tsv_contains_tab_characters(raw_tsv_bytes: bytes):
    """Tier 1: TSV file must contain tab characters (0x09)."""
    assert b"\t" in raw_tsv_bytes, "TSV file contains zero tab characters."


def test_tsv_exactly_two_columns_per_row(tsv_lines: list[str], is_example_mode: bool):
    """Tier 1: Every row must contain exactly two columns separated by a tab."""
    for idx, line in enumerate(tsv_lines):
        if is_example_mode and idx == 0 and "\t" not in line:
            parts = line.split("   ")
        else:
            parts = line.split("\t")
        assert len(parts) == 2, (
            f"Line {idx + 1} has {len(parts)} columns instead of 2: {repr(line[:60])}"
        )


def test_tsv_headerless_structure(tsv_pairs: list[tuple[str, str]]):
    """Tier 1: Line 1 must be data, not column header names 'han\\tvi'."""
    assert len(tsv_pairs) > 0, "No data rows in TSV."
    col1, col2 = tsv_pairs[0]
    assert col1.strip().lower() != "han", "Line 1 appears to be a header row ('han'), but TSV must be headerless."
    assert col2.strip().lower() != "vi", "Line 1 appears to be a header row ('vi'), but TSV must be headerless."


def test_tsv_consistent_column_count_all_lines(tsv_lines: list[str], is_example_mode: bool):
    """Tier 1: All lines must have a consistent column count (exactly 2)."""
    counts = set()
    for idx, line in enumerate(tsv_lines):
        if is_example_mode and idx == 0 and "\t" not in line:
            counts.add(2)
        else:
            counts.add(len(line.split("\t")))
    assert counts == {2}, f"Inconsistent column counts across lines: {counts}"


def test_tsv_no_consecutive_tabs(raw_tsv_bytes: bytes):
    """Tier 1: TSV file must not contain consecutive tabs (\\t\\t), which indicates empty columns."""
    assert b"\t\t" not in raw_tsv_bytes, "TSV file contains consecutive tabs (\\t\\t)."


def test_tsv_no_internal_tabs_in_cells(tsv_pairs: list[tuple[str, str]]):
    """Tier 2: Sentence cells must not contain unescaped internal tabs."""
    for idx, (col1, col2) in enumerate(tsv_pairs):
        assert "\t" not in col1, f"Row {idx + 1} Col 1 contains tab character."
        assert "\t" not in col2, f"Row {idx + 1} Col 2 contains tab character."


def test_tsv_no_newlines_in_cells(tsv_pairs: list[tuple[str, str]]):
    """Tier 2: Sentence cells must not contain embedded newlines."""
    for idx, (col1, col2) in enumerate(tsv_pairs):
        assert "\n" not in col1 and "\r" not in col1, f"Row {idx + 1} Col 1 contains newline."
        assert "\n" not in col2 and "\r" not in col2, f"Row {idx + 1} Col 2 contains newline."


def test_tsv_extreme_line_lengths(tsv_lines: list[str]):
    """Tier 2: Line lengths should fall within reasonable bounds (min >= 5, max <= 3000 chars)."""
    for idx, line in enumerate(tsv_lines):
        assert len(line) >= 5, f"Line {idx + 1} suspiciously short ({len(line)} chars): {repr(line)}"
        assert len(line) <= 3000, f"Line {idx + 1} suspiciously long ({len(line)} chars): {repr(line[:60])}"


def test_tsv_first_and_last_line_integrity(tsv_pairs: list[tuple[str, str]]):
    """Tier 2: Both the first and last lines must be valid non-empty pairs."""
    assert len(tsv_pairs) >= 2, f"Too few pairs: {len(tsv_pairs)}"
    first_zh, first_vi = tsv_pairs[0]
    last_zh, last_vi = tsv_pairs[-1]
    assert len(first_zh.strip()) > 0 and len(first_vi.strip()) > 0, "First pair has empty cell."
    assert len(last_zh.strip()) > 0 and len(last_vi.strip()) > 0, "Last pair has empty cell."


def test_tsv_delimiter_byte_value(raw_tsv_bytes: bytes):
    """Tier 2: Tab delimiter byte value must be exactly 0x09."""
    assert 0x09 in raw_tsv_bytes, "ASCII 0x09 tab byte missing."


# ==============================================================================
# Feature 3: TSV Non-Empty Cells & Row Integrity
# ==============================================================================

def test_tsv_chinese_column_non_empty(tsv_pairs: list[tuple[str, str]]):
    """Tier 1: Column 1 (Chinese) must be non-empty in every row."""
    for idx, (col1, _) in enumerate(tsv_pairs):
        assert len(col1.strip()) > 0, f"Row {idx + 1} Column 1 (Chinese) is empty."


def test_tsv_vietnamese_column_non_empty(tsv_pairs: list[tuple[str, str]]):
    """Tier 1: Column 2 (Vietnamese) must be non-empty in every row."""
    for idx, (_, col2) in enumerate(tsv_pairs):
        assert len(col2.strip()) > 0, f"Row {idx + 1} Column 2 (Vietnamese) is empty."


def test_tsv_chinese_has_cjk_characters(tsv_pairs: list[tuple[str, str]]):
    """Tier 1: Column 1 must contain CJK ideographs or [MASK]."""
    cjk_regex = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf\U00020000-\U0002ceaf]|\[MASK\]")
    for idx, (col1, _) in enumerate(tsv_pairs):
        assert cjk_regex.search(col1), f"Row {idx + 1} Col 1 lacks CJK characters: {repr(col1)}"


def test_tsv_vietnamese_has_latin_or_vietnamese_characters(tsv_pairs: list[tuple[str, str]]):
    """Tier 1: Column 2 must contain Latin / Vietnamese text."""
    lat_regex = re.compile(r"[a-zA-ZÀ-ỹ]")
    for idx, (_, col2) in enumerate(tsv_pairs):
        assert lat_regex.search(col2), f"Row {idx + 1} Col 2 lacks Latin/Vietnamese letters: {repr(col2)}"


def test_tsv_row_count_positive(tsv_pairs: list[tuple[str, str]]):
    """Tier 1: Row count must be strictly greater than 0."""
    assert len(tsv_pairs) > 0, "Corpus contains 0 rows."


def test_tsv_no_whitespace_only_cells(tsv_pairs: list[tuple[str, str]]):
    """Tier 2: Neither cell in any row may consist solely of whitespace."""
    for idx, (col1, col2) in enumerate(tsv_pairs):
        assert col1.strip() != "", f"Row {idx + 1} Col 1 is whitespace only."
        assert col2.strip() != "", f"Row {idx + 1} Col 2 is whitespace only."


def test_tsv_min_character_count_per_cell(tsv_pairs: list[tuple[str, str]]):
    """Tier 2: Every sentence cell must contain at least 2 characters."""
    for idx, (col1, col2) in enumerate(tsv_pairs):
        assert len(col1.strip()) >= 2, f"Row {idx + 1} Col 1 too short: {repr(col1)}"
        assert len(col2.strip()) >= 2, f"Row {idx + 1} Col 2 too short: {repr(col2)}"


def test_tsv_no_nan_or_null_strings(tsv_pairs: list[tuple[str, str]]):
    """Tier 2: Cells must not contain literal placeholder strings like NaN, null, or None."""
    forbidden = {"nan", "null", "none", "undefined", "n/a"}
    for idx, (col1, col2) in enumerate(tsv_pairs):
        assert col1.strip().lower() not in forbidden, f"Row {idx + 1} Col 1 has literal '{col1}'"
        assert col2.strip().lower() not in forbidden, f"Row {idx + 1} Col 2 has literal '{col2}'"


def test_tsv_no_html_entities_in_cells(tsv_pairs: list[tuple[str, str]]):
    """Tier 2: Cells must not contain raw HTML entities like &nbsp; or &amp;."""
    entity_regex = re.compile(r"&(?:nbsp|amp|lt|gt|quot|apos);", re.IGNORECASE)
    for idx, (col1, col2) in enumerate(tsv_pairs):
        assert not entity_regex.search(col1), f"Row {idx + 1} Col 1 contains HTML entity: {col1}"
        assert not entity_regex.search(col2), f"Row {idx + 1} Col 2 contains HTML entity: {col2}"


def test_tsv_no_replacement_characters(raw_tsv_bytes: bytes):
    """Tier 2: File must not contain Unicode replacement character U+FFFD (mojibake indicator)."""
    assert b"\xef\xbf\xbd" not in raw_tsv_bytes, "TSV contains U+FFFD replacement character (mojibake)."
