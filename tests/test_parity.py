"""
Tests for 100% cell-for-cell and row-for-row parity between TSV and XLSX parallel corpora.
Tier 3: Cross-Feature Parity & Serialization Consistency.
"""

import hashlib
import pytest


def test_parity_row_count_equality(tsv_pairs: list[tuple[str, str]], xlsx_pairs: list[tuple[str, str]]):
    """Tier 3: TSV pair count and XLSX data row count must be exactly identical (N)."""
    assert len(tsv_pairs) == len(xlsx_pairs), (
        f"Row count mismatch: TSV has {len(tsv_pairs)} rows, XLSX has {len(xlsx_pairs)} rows."
    )


def test_parity_first_row_exact_match(tsv_pairs: list[tuple[str, str]], xlsx_pairs: list[tuple[str, str]]):
    """Tier 3: The very first aligned pair must be character-for-character identical."""
    assert len(tsv_pairs) > 0 and len(xlsx_pairs) > 0, "No rows to compare."
    tsv_zh, tsv_vi = tsv_pairs[0]
    xlsx_zh, xlsx_vi = xlsx_pairs[0]
    assert tsv_zh == xlsx_zh, f"First row Chinese mismatch:\nTSV:  {repr(tsv_zh)}\nXLSX: {repr(xlsx_zh)}"
    assert tsv_vi == xlsx_vi, f"First row Vietnamese mismatch:\nTSV:  {repr(tsv_vi)}\nXLSX: {repr(xlsx_vi)}"


def test_parity_last_row_exact_match(tsv_pairs: list[tuple[str, str]], xlsx_pairs: list[tuple[str, str]]):
    """Tier 3: The final aligned pair must be character-for-character identical."""
    assert len(tsv_pairs) > 0 and len(xlsx_pairs) > 0, "No rows to compare."
    tsv_zh, tsv_vi = tsv_pairs[-1]
    xlsx_zh, xlsx_vi = xlsx_pairs[-1]
    assert tsv_zh == xlsx_zh, f"Last row Chinese mismatch:\nTSV:  {repr(tsv_zh)}\nXLSX: {repr(xlsx_zh)}"
    assert tsv_vi == xlsx_vi, f"Last row Vietnamese mismatch:\nTSV:  {repr(tsv_vi)}\nXLSX: {repr(xlsx_vi)}"


def test_parity_all_chinese_cells_identical(tsv_pairs: list[tuple[str, str]], xlsx_pairs: list[tuple[str, str]]):
    """Tier 3: All Chinese text cells must match exactly across all N rows."""
    assert len(tsv_pairs) == len(xlsx_pairs), (
        f"Row count mismatch: TSV has {len(tsv_pairs)} rows, XLSX has {len(xlsx_pairs)} rows."
    )
    mismatches = []
    for idx, ((t_zh, _), (x_zh, _)) in enumerate(zip(tsv_pairs, xlsx_pairs)):
        if t_zh != x_zh:
            mismatches.append((idx + 1, t_zh[:40], x_zh[:40]))
            if len(mismatches) >= 5:
                break
    assert not mismatches, f"Chinese cell parity failed at rows: {mismatches}"


def test_parity_all_vietnamese_cells_identical(tsv_pairs: list[tuple[str, str]], xlsx_pairs: list[tuple[str, str]]):
    """Tier 3: All Vietnamese text cells must match exactly across all N rows."""
    assert len(tsv_pairs) == len(xlsx_pairs), (
        f"Row count mismatch: TSV has {len(tsv_pairs)} rows, XLSX has {len(xlsx_pairs)} rows."
    )
    mismatches = []
    for idx, ((_, t_vi), (_, x_vi)) in enumerate(zip(tsv_pairs, xlsx_pairs)):
        if t_vi != x_vi:
            mismatches.append((idx + 1, t_vi[:40], x_vi[:40]))
            if len(mismatches) >= 5:
                break
    assert not mismatches, f"Vietnamese cell parity failed at rows: {mismatches}"


def test_parity_character_count_chinese(tsv_pairs: list[tuple[str, str]], xlsx_pairs: list[tuple[str, str]]):
    """Tier 3: Total character count of Chinese text must match exactly."""
    tsv_chars = sum(len(zh) for zh, _ in tsv_pairs)
    xlsx_chars = sum(len(zh) for zh, _ in xlsx_pairs)
    assert tsv_chars == xlsx_chars, f"Total Chinese chars mismatch: TSV={tsv_chars}, XLSX={xlsx_chars}"


def test_parity_character_count_vietnamese(tsv_pairs: list[tuple[str, str]], xlsx_pairs: list[tuple[str, str]]):
    """Tier 3: Total character count of Vietnamese text must match exactly."""
    tsv_chars = sum(len(vi) for _, vi in tsv_pairs)
    xlsx_chars = sum(len(vi) for _, vi in xlsx_pairs)
    assert tsv_chars == xlsx_chars, f"Total Vietnamese chars mismatch: TSV={tsv_chars}, XLSX={xlsx_chars}"


def test_parity_mask_token_count_parity(tsv_pairs: list[tuple[str, str]], xlsx_pairs: list[tuple[str, str]]):
    """Tier 3: Occurrence count of [MASK] tokens must be identical between TSV and XLSX."""
    tsv_masks = sum(zh.count("[MASK]") for zh, _ in tsv_pairs)
    xlsx_masks = sum(zh.count("[MASK]") for zh, _ in xlsx_pairs)
    assert tsv_masks == xlsx_masks, f"[MASK] token count mismatch: TSV={tsv_masks}, XLSX={xlsx_masks}"


def test_parity_punctuation_counts_match(tsv_pairs: list[tuple[str, str]], xlsx_pairs: list[tuple[str, str]]):
    """Tier 3: Key punctuation mark counts must be identical between TSV and XLSX."""
    for mark in ("。", "！", "？", "：", ".", "!", "?", ":"):
        tsv_c = sum(zh.count(mark) + vi.count(mark) for zh, vi in tsv_pairs)
        xlsx_c = sum(zh.count(mark) + vi.count(mark) for zh, vi in xlsx_pairs)
        assert tsv_c == xlsx_c, f"Punctuation '{mark}' count mismatch: TSV={tsv_c}, XLSX={xlsx_c}"


def test_parity_leading_trailing_whitespace_consistency(
    tsv_pairs: list[tuple[str, str]], xlsx_pairs: list[tuple[str, str]]
):
    """Tier 3: Leading and trailing whitespace must be preserved consistently in both formats."""
    assert len(tsv_pairs) == len(xlsx_pairs), (
        f"Row count mismatch: TSV has {len(tsv_pairs)} rows, XLSX has {len(xlsx_pairs)} rows."
    )
    for idx, ((t_zh, t_vi), (x_zh, x_vi)) in enumerate(zip(tsv_pairs, xlsx_pairs)):
        assert (len(t_zh) - len(t_zh.strip())) == (len(x_zh) - len(x_zh.strip())), (
            f"Row {idx + 1} Chinese whitespace difference between TSV and XLSX."
        )
        assert (len(t_vi) - len(t_vi.strip())) == (len(x_vi) - len(x_vi.strip())), (
            f"Row {idx + 1} Vietnamese whitespace difference between TSV and XLSX."
        )


def test_parity_order_of_pairs_identical(tsv_pairs: list[tuple[str, str]], xlsx_pairs: list[tuple[str, str]]):
    """Tier 3: The sequential ordering of all rows must be strictly preserved."""
    assert len(tsv_pairs) == len(xlsx_pairs), (
        f"Cannot verify ordering: row counts differ ({len(tsv_pairs)} vs {len(xlsx_pairs)})."
    )
    # Compare first 20 characters of each row at 10 sample indices
    sample_indices = [int(i * (len(tsv_pairs) - 1) / 9) for i in range(10)] if len(tsv_pairs) >= 10 else range(len(tsv_pairs))
    for idx in sample_indices:
        assert tsv_pairs[idx] == xlsx_pairs[idx], f"Row order divergence at index {idx}."


def test_parity_cell_types_are_strings(xlsx_pairs: list[tuple[str, str]]):
    """Tier 3: All data cells extracted from XLSX must be of string type."""
    for idx, (zh, vi) in enumerate(xlsx_pairs):
        assert isinstance(zh, str), f"Row {idx + 1} Col A is not a str: {type(zh)}"
        assert isinstance(vi, str), f"Row {idx + 1} Col B is not a str: {type(vi)}"


def test_parity_hash_match(tsv_pairs: list[tuple[str, str]], xlsx_pairs: list[tuple[str, str]]):
    """Tier 3: SHA-256 hash of serialized pairs must be identical between TSV and XLSX."""
    tsv_canonical = "\n".join(f"{zh}\t{vi}" for zh, vi in tsv_pairs).encode("utf-8")
    xlsx_canonical = "\n".join(f"{zh}\t{vi}" for zh, vi in xlsx_pairs).encode("utf-8")
    hash_tsv = hashlib.sha256(tsv_canonical).hexdigest()
    hash_xlsx = hashlib.sha256(xlsx_canonical).hexdigest()
    assert hash_tsv == hash_xlsx, f"Canonical hash mismatch:\nTSV:  {hash_tsv}\nXLSX: {hash_xlsx}"


def test_parity_no_extra_rows_in_tsv(tsv_pairs: list[tuple[str, str]], xlsx_pairs: list[tuple[str, str]]):
    """Tier 3: TSV must have no extra dangling rows compared to XLSX."""
    assert len(tsv_pairs) <= len(xlsx_pairs), (
        f"TSV has {len(tsv_pairs) - len(xlsx_pairs)} extra dangling rows."
    )


def test_parity_no_extra_rows_in_xlsx(tsv_pairs: list[tuple[str, str]], xlsx_pairs: list[tuple[str, str]]):
    """Tier 3: XLSX must have no extra dangling rows compared to TSV."""
    assert len(xlsx_pairs) <= len(tsv_pairs), (
        f"XLSX has {len(xlsx_pairs) - len(tsv_pairs)} extra dangling rows."
    )
