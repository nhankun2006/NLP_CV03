"""
Tests for Chinese character masking fidelity and zero character hallucination.
Validates [MASK] replacement for unreadable glyphs (◇ and epigraphic 缺),
preservation of authentic rare Han ideographs (𨻻, 䵋), and non-masking of normal words.
Covers Tier 1, Tier 2, and Tier 3.
"""

import re
import pytest


# ==============================================================================
# Tier 1: Mask Token Format & Glyph Replacement
# ==============================================================================

def test_mask_token_format_is_exact(chinese_ocr_text: str, tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 1: Mask token must strictly equal '[MASK]' (uppercase, enclosed in square brackets)."""
    from src.clean_chinese import mask_unreadable_characters
    cleaned = mask_unreadable_characters(chinese_ocr_text)
    bracketed = re.findall(r"\[[^\]]*\]", cleaned)
    for b in bracketed:
        if "mask" in b.lower():
            assert b == "[MASK]", f"Cleaner pipeline produced non-standard mask token: '{b}'"

    if not is_example_mode:
        masks_found = []
        for idx, (zh, vi) in enumerate(tsv_pairs):
            bracketed_row = re.findall(r"\[[^\]]*\]", zh) + re.findall(r"\[[^\]]*\]", vi)
            for b in bracketed_row:
                if "mask" in b.lower():
                    masks_found.append((idx + 1, b))
                    assert b == "[MASK]", f"Row {idx + 1} contains non-standard mask token: '{b}'"
        assert len(masks_found) >= 2, f"Target corpus must contain standard [MASK] tokens, found {len(masks_found)}"


def test_unreadable_glyph_diamond_is_masked(chinese_ocr_text: str, tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 1: White diamond '◇' (U+25C7) on p. 135 must be identified and masked."""
    assert "◇" in chinese_ocr_text, "Source OCR text does not contain expected '◇' on page 135."
    from src.clean_chinese import mask_unreadable_characters
    cleaned = mask_unreadable_characters(chinese_ocr_text)
    assert "李濟川等[MASK]撰" in cleaned, "Cleaner pipeline failed to mask ◇ on p. 135"
    assert "◇" not in cleaned
    if not is_example_mode:
        found = any("李濟川等[MASK]撰" in zh for zh, _ in tsv_pairs)
        assert found, "Target corpus does not contain masked title '李濟川等[MASK]撰'"


def test_stele_lacuna_is_masked(chinese_ocr_text: str, tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 1: Epigraphic lacuna '缺' on p. 54 stele must be identified and masked."""
    assert "都龍編卽其地。缺後於此建陵焉" in chinese_ocr_text, "Source OCR missing p. 54 stele lacuna context."
    from src.clean_chinese import mask_unreadable_characters
    cleaned = mask_unreadable_characters(chinese_ocr_text)
    assert "[MASK]後於此建陵焉" in cleaned, "Cleaner pipeline failed to mask epigraphic lacuna on p. 54"
    assert "都龍編卽其地。缺後於此建陵焉" not in cleaned
    if not is_example_mode:
        found = any("[MASK]後於此建陵焉" in zh for zh, _ in tsv_pairs)
        assert found, "Target corpus does not contain masked stele sentence '[MASK]後於此建陵焉'"


def test_no_raw_unreadable_glyph_diamond_in_corpus(tsv_pairs: list[tuple[str, str]]):
    """Tier 1: Raw white diamond '◇' (U+25C7) must NEVER appear unmasked in the Chinese corpus."""
    diamond_found = []
    for idx, (zh, _) in enumerate(tsv_pairs):
        if "◇" in zh:
            diamond_found.append((idx + 1, zh))
    assert not diamond_found, f"Found unmasked '◇' at rows: {diamond_found}"


def test_no_unicode_replacement_character_in_corpus(tsv_pairs: list[tuple[str, str]]):
    """Tier 1: Unicode replacement character U+FFFD must NEVER appear in the corpus."""
    replacement_found = []
    for idx, (zh, vi) in enumerate(tsv_pairs):
        if "\ufffd" in zh or "\ufffd" in vi:
            replacement_found.append(idx + 1)
    assert not replacement_found, f"Found U+FFFD replacement char at rows: {replacement_found}"


def test_cjk_unified_ideographs_integrity(tsv_pairs: list[tuple[str, str]]):
    """Tier 1: Chinese text should consist of valid CJK ideographs, punctuation, or [MASK]."""
    # Exclude standard ASCII punctuation, quotes, fullwidth punctuation, and [MASK]
    pattern = re.compile(
        r"[\u4e00-\u9fff"        # CJK Unified Ideographs
        r"\u3400-\u4dbf"        # CJK Extension A
        r"\U00020000-\U0002A6DF"# CJK Extension B
        r"\u3000-\u303f"        # CJK Symbols and Punctuation
        r"\uff00-\uffef"        # Halfwidth and Fullwidth Forms
        r"\s\d\w\.,!?:;\"'()\[\]「」『』【】〔〕《》“”‘’]"
    )
    for idx, (zh, _) in enumerate(tsv_pairs):
        cleaned = zh.replace("[MASK]", "")
        for char in cleaned:
            assert pattern.match(char), (
                f"Row {idx + 1} contains unexpected character: {repr(char)} (U+{ord(char):04X})"
            )


# ==============================================================================
# Tier 2: Boundary Preservation, Rare Han Glyphs, Zero Hallucination
# ==============================================================================

def test_authentic_rare_character_preserving_lui_lau(chinese_ocr_text: str, tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: Authentic rare glyph 𨻻 (U+28EFB) on p. 144 must NOT be masked or hallucinated."""
    char_rare = "\U00028EFB"
    assert char_rare in chinese_ocr_text, "Source OCR missing authentic rare glyph 𨻻 on p. 144."
    context = f"王治贏{char_rare}"
    assert context in chinese_ocr_text
    if not is_example_mode:
        found = any(char_rare in zh for zh, _ in tsv_pairs)
        assert found, f"Target deliverable missing authentic rare glyph {char_rare} (U+28EFB)"


def test_authentic_rare_character_preserving_si_dan(chinese_ocr_text: str, tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: Authentic rare glyph 䵋 (U+4D4B) on p. 145 must NOT be masked or hallucinated."""
    char_rare = "\u4D4B"
    assert char_rare in chinese_ocr_text, "Source OCR missing authentic rare glyph 䵋 on p. 145."
    context = f"{char_rare}領九真太守"
    assert context in chinese_ocr_text
    if not is_example_mode:
        found = any(char_rare in zh for zh, _ in tsv_pairs)
        assert found, f"Target deliverable missing authentic rare glyph {char_rare} (U+4D4B)"


def test_regular_que_character_not_overmasked(chinese_ocr_text: str, tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: Regular narrative occurrences of 缺 (deficiency/omission) must NOT be masked."""
    # Find all occurrences of 缺 in source
    que_indices = [m.start() for m in re.finditer("缺", chinese_ocr_text)]
    assert len(que_indices) >= 5, f"Expected at least 5 narrative occurrences of 缺, found {len(que_indices)}"
    from src.clean_chinese import mask_unreadable_characters
    cleaned = mask_unreadable_characters(chinese_ocr_text)
    cleaned_que_count = cleaned.count("缺")
    assert cleaned_que_count >= 5, f"Expected at least 5 narrative '缺' preserved by cleaner, found {cleaned_que_count}"
    if not is_example_mode:
        deliverable_que_count = sum(zh.count("缺") for zh, _ in tsv_pairs)
        assert deliverable_que_count >= 1, "Narrative character '缺' was wiped out from deliverable!"


def test_zero_hallucinated_characters_in_mask_slots(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: Pipeline must not fabricate or hallucinate characters for unreadable slots."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference without mask slots.")
    found_title = False
    found_stele = False
    for zh, _ in tsv_pairs:
        if "李濟川等" in zh and "撰" in zh:
            assert "李濟川等[MASK]撰" in zh, f"Title page did not mask unreadable character: {zh}"
            assert "◇" not in zh
            found_title = True
        if "建陵焉" in zh:
            assert "[MASK]後於此建陵焉" in zh, f"Stele lacuna did not mask character: {zh}"
            found_stele = True
    assert found_title, "Target deliverable missing title row '李濟川等[MASK]撰'"
    assert found_stele, "Target deliverable missing stele row '[MASK]後於此建陵焉'"


def test_mask_token_not_broken_across_tokens(tsv_pairs: list[tuple[str, str]]):
    """Tier 2: Mask token must not be split with internal whitespace (e.g. '[ MASK ]')."""
    broken_patterns = re.compile(r"\[\s+MASK\s+\]|\[\s+mask\s+\]|\(MASK\)|\(mask\)|\[ MASK\]|\[MASK \]")
    for idx, (zh, vi) in enumerate(tsv_pairs):
        assert not broken_patterns.search(zh), f"Row {idx + 1} Col 1 has broken mask token: {zh}"
        assert not broken_patterns.search(vi), f"Row {idx + 1} Col 2 has broken mask token: {vi}"


def test_mask_token_count_positive_in_target_corpus(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: Target corpus must contain [MASK] token where lacunae/unreadable characters occurred."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference without mask tokens.")
    total_masks = sum(zh.count("[MASK]") for zh, _ in tsv_pairs)
    assert total_masks >= 1, f"Expected at least 1 [MASK] token in full corpus, found {total_masks}"


def test_masking_does_not_alter_adjacent_characters(chinese_ocr_text: str, tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: Masking must preserve preceding and succeeding characters byte-for-byte."""
    from src.clean_chinese import mask_unreadable_characters
    cleaned = mask_unreadable_characters(chinese_ocr_text)
    assert "李濟川等[MASK]撰" in cleaned
    assert "都龍編卽其地。[MASK]後於此建陵焉" in cleaned
    if not is_example_mode:
        title_rows = [zh for zh, _ in tsv_pairs if "李濟川等" in zh]
        assert title_rows, "No row containing '李濟川等' found in corpus."
        for zh in title_rows:
            assert "李濟川等[MASK]撰" in zh, f"Corpus row altered adjacent characters: {zh}"


def test_vietnamese_column_does_not_contain_raw_mask_token(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: Vietnamese column should not contain raw Han ideographs inside mask tokens."""
    for idx, (_, vi) in enumerate(tsv_pairs):
        assert "[MASK: " not in vi, f"Row {idx + 1} Col 2 contains unrendered mask tag: {vi}"


def test_mask_token_not_used_as_padding(tsv_pairs: list[tuple[str, str]]):
    """Tier 2: [MASK] must not be repeated multiple consecutive times as synthetic padding."""
    consecutive_mask = "[MASK][MASK][MASK]"
    for idx, (zh, _) in enumerate(tsv_pairs):
        assert consecutive_mask not in zh, f"Row {idx + 1} contains suspicious padding of masks: {zh}"


# ==============================================================================
# Tier 3: Cross-Feature Alignment of Masked Rows
# ==============================================================================

def test_mask_token_bilingual_row_alignment(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 3: Aligned row containing [MASK] must have valid non-empty translation in Col 2."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    masked_pairs = [(idx + 1, zh, vi) for idx, (zh, vi) in enumerate(tsv_pairs) if "[MASK]" in zh]
    assert masked_pairs, "No masked pairs found in corpus."
    for row_idx, zh, vi in masked_pairs:
        assert len(vi.strip()) > 0, f"Row {row_idx} Col 2 is empty for masked Chinese sentence: {zh}"


def test_stele_lacuna_alignment(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 3: Row with stele lacuna must align with corresponding Vietnamese translation."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    found = False
    for zh, vi in tsv_pairs:
        if "建陵" in zh and "[MASK]" in zh:
            found = True
            # Translation on p. 24: "sau này lăng cũng xây ở đấy, đền thờ cũng dựng ở đấy"
            assert any(word in vi.lower() for word in ("lăng", "đền thờ", "xây")), (
                f"Stele lacuna alignment divergence: ZH={zh} vs VI={vi}"
            )
            break
    assert found, "Stele lacuna on p. 54 ('[MASK]後於此建陵焉') was not found with [MASK] in tsv_pairs!"


def test_rare_han_characters_in_aligned_corpus(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 3: Aligned rows for Sĩ Vương core story must retain rare Han characters."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    zh_corpus = " ".join(zh for zh, _ in tsv_pairs)
    assert "\U00028EFB" in zh_corpus, "Sĩ Vương story missing authentic rare Han character 𨻻 (U+28EFB)."
    assert "\u4D4B" in zh_corpus, "Sĩ Vương story missing authentic rare Han character 䵋 (U+4D4B)."
