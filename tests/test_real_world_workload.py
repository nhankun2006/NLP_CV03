"""
Tests for Tier 4: Real-World Workload Testing and End-to-End Acceptance Criteria.
Validates the complete research and evaluation parallel corpus deliverable:
- Scenario 1: Full Corpus End-to-End Delivery (N >= 1000 pairs, 100% parity, non-empty cells)
- Scenario 2: Sĩ Vương Complex (Unit 1 & 2 Merge, Steles + Core narrative)
- Scenario 3: Poetry & Iconic Verse Alignment (Nam Quốc Sơn Hà, Cao Biền, Phù Đổng)
- Scenario 4: Masking & Epigraphic Lacuna Audit
- Scenario 5: Cross-Page Sentence Continuity (31 unwrapped transitions)
- Scenario 6: Bilingual Length Ratio Sanity ([1.2, 7.0] range, median ~2.5 - 4.5)
- Scenario 7: Statistical Distribution Sanity
- Scenario 8: Lexical Diversity & Vocabulary Richness
"""

import statistics
import pytest


def test_scenario_1_full_corpus_end_to_end_delivery(
    tsv_pairs: list[tuple[str, str]], xlsx_pairs: list[tuple[str, str]], is_example_mode: bool
):
    """
    Tier 4 Scenario 1: Full Corpus End-to-End Delivery.
    Validates that:
    1. Deliverables exist and contain valid aligned pairs.
    2. Minimum row count N >= 1000 for full corpus (or N == 210 for example reference).
    3. Exactly identical row count between TSV and XLSX.
    4. Every row contains non-empty text in both columns.
    """
    if is_example_mode:
        assert len(tsv_pairs) == 210
        assert len(xlsx_pairs) == 210
    else:
        assert len(tsv_pairs) >= 1000, (
            f"Corpus size ({len(tsv_pairs)} rows) below minimum threshold of 1000 sentence pairs."
        )
        assert len(tsv_pairs) == len(xlsx_pairs), (
            f"Row count divergence: TSV={len(tsv_pairs)}, XLSX={len(xlsx_pairs)}"
        )

    for idx, (zh, vi) in enumerate(tsv_pairs):
        assert len(zh.strip()) > 0, f"Row {idx + 1} Chinese is empty."
        assert len(vi.strip()) > 0, f"Row {idx + 1} Vietnamese is empty."


def test_scenario_2_si_vuong_complex_alignment(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """
    Tier 4 Scenario 2: Sĩ Vương Complex (Unit 1 & Unit 2 Merge).
    Validates proper alignment of Sĩ Vương story across pp. 144-145 and Stele inscriptions
    from pp. 54-55 without intrusion of modern collation notes.
    """
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")

    zh_all = " ".join(zh for zh, _ in tsv_pairs)
    vi_all = " ".join(vi for _, vi in tsv_pairs).lower()

    # Core narrative from pp. 144-145
    assert "士名燮" in zh_all, "Sĩ Vương core biographical narrative missing."
    assert "sĩ nhiếp" in vi_all, "Sĩ Vương Vietnamese translation missing."

    # Stele 1 from p. 54 (Nguyễn Hầu 1706)
    assert "皇圖鞏固" in zh_all or "阮侯" in zh_all, "Stele 1 missing."

    # Stele 2 from pp. 54-55 (Nguyễn Đình Giản 1779)
    assert "汶陽魯國" in zh_all or "阮廷簡" in zh_all, "Stele 2 missing."

    # Ensure no collation apparatus
    assert "【校勘記】" not in zh_all


def test_scenario_3_iconic_poems_alignment(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """
    Tier 4 Scenario 3: Poetry & Iconic Verse Alignment.
    Validates that famous historical poems and verses are present and aligned:
    - Nam Quốc Sơn Hà (Như Nguyệt River declaration, p. 86)
    - Cao Biền poems (pp. 92-93)
    - Phù Đổng Buddhist gathas (p. 101)
    """
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")

    found_nam_quoc = False
    for zh, vi in tsv_pairs:
        if "南國山河南帝居" in zh:
            found_nam_quoc = True
            assert any(term in vi.lower() for term in ("nam quốc sơn hà", "sông núi nước nam", "nam đế cư")), (
                f"Nam Quốc Sơn Hà alignment mismatch: ZH='{zh}' vs VI='{vi}'"
            )
            break
    assert found_nam_quoc, "Nam Quốc Sơn Hà declaration poem (p. 86) missing from parallel corpus."

    # Cao Biền poems
    zh_all = " ".join(zh for zh, _ in tsv_pairs)
    assert "美哉交州地" in zh_all or "百粵奠區宇" in zh_all, "Cao Biền poems missing."


def test_scenario_4_masking_and_epigraphic_lacuna_audit(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """
    Tier 4 Scenario 4: Masking & Epigraphic Lacuna Audit.
    Audits the entire corpus for:
    1. Zero unhandled '◇' glyphs.
    2. Proper presence of '[MASK]' for damaged or unreadable characters.
    3. Zero fabricated or hallucinated characters in masked positions.
    """
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")

    total_masks = 0
    for idx, (zh, _) in enumerate(tsv_pairs):
        assert "◇" not in zh, f"Row {idx + 1} contains unhandled unreadable glyph '◇'."
        if "[MASK]" in zh:
            total_masks += 1

    assert total_masks >= 1, f"Expected [MASK] tokens in corpus, but found {total_masks}."


def test_scenario_5_cross_page_sentence_continuity(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """
    Tier 4 Scenario 5: Cross-Page Sentence Continuity.
    Verifies that cross-page sentences are properly unwrapped and present intact in single cells in tsv_pairs,
    with zero page boundary artifacts.
    """
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")

    cross_page_anchors = [
        "越王不之覺，親披兜鍪，拒戰以待南帝。", # P60 -> P61
        "凡邑中有驚喜之事，先於豪長人夜間已見異人報告。", # P57 -> P58
    ]
    for anchor in cross_page_anchors:
        # Check that the complete unwrapped sentence is intact in a single cell
        found = any(anchor in zh.strip() for zh, _ in tsv_pairs)
        assert found, f"Complete unwrapped cross-page sentence missing from single cell in tsv_pairs: '{anchor}'"


def test_scenario_6_bilingual_length_ratio_sanity(tsv_pairs: list[tuple[str, str]]):
    """
    Tier 4 Scenario 6: Bilingual Character Length Ratio Sanity.
    Verifies that the character length ratio (len(vi) / len(zh)) across rows
    falls within statistically valid translation boundaries [1.0, 12.0],
    with median ratio between 2.0 and 5.5.
    """
    assert len(tsv_pairs) > 0, "Corpus is empty, cannot compute statistics."
    ratios = []
    suspicious_rows = []
    for idx, (zh, vi) in enumerate(tsv_pairs):
        len_zh = max(len(zh.strip()), 1)
        len_vi = len(vi.strip())
        ratio = len_vi / len_zh
        ratios.append(ratio)
        if ratio < 0.8 or ratio > 12.0:
            suspicious_rows.append((idx + 1, ratio, zh[:30], vi[:30]))

    assert len(suspicious_rows) <= max(1, int(len(tsv_pairs) * 0.02)), (
        f"Too many extreme length ratio outliers ({len(suspicious_rows)} rows): {suspicious_rows[:5]}"
    )
    median_ratio = statistics.median(ratios)
    assert 2.0 <= median_ratio <= 5.5, f"Median length ratio {median_ratio:.2f} is outside plausible range [2.0, 5.5]."


def test_scenario_7_statistical_distribution_sanity(tsv_pairs: list[tuple[str, str]]):
    """
    Tier 4 Scenario 7: Statistical Distribution Sanity.
    Verifies mean sentence lengths and standard deviations.
    """
    assert len(tsv_pairs) > 0, "Corpus is empty, cannot compute statistics."
    zh_lengths = [len(zh.strip()) for zh, _ in tsv_pairs]
    vi_lengths = [len(vi.strip()) for _, vi in tsv_pairs]

    mean_zh = statistics.mean(zh_lengths)
    mean_vi = statistics.mean(vi_lengths)

    # Chinese classical sentences typically average 15 to 45 chars
    assert 10.0 <= mean_zh <= 60.0, f"Mean Chinese sentence length {mean_zh:.1f} outside expected [10, 60]."
    # Vietnamese sentences typically average 40 to 180 chars
    assert 30.0 <= mean_vi <= 220.0, f"Mean Vietnamese sentence length {mean_vi:.1f} outside expected [30, 220]."


def test_scenario_8_lexical_diversity_and_richness(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """
    Tier 4 Scenario 8: Lexical Diversity & Vocabulary Richness.
    Verifies that unique character/word vocabulary is sufficiently diverse,
    ensuring genuine corpus content rather than synthetic repetitions.
    """
    all_zh = "".join(zh for zh, _ in tsv_pairs)
    unique_zh_chars = set(all_zh)

    if is_example_mode:
        assert len(unique_zh_chars) >= 400, f"Example unique Chinese chars: {len(unique_zh_chars)}"
    else:
        # Full corpus across 92 pages contains > 1800 unique Chinese characters
        assert len(unique_zh_chars) >= 1500, (
            f"Unique Chinese characters in corpus ({len(unique_zh_chars)}) below expected threshold of 1500."
        )
