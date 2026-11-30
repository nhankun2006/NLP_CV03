"""
Tests for Chinese and Vietnamese sentence segmentation fidelity.
Validates strict splitting on terminators (。！？：.!?:), quote attachment (」”’"]),
dialog colon handling, number protection, and cross-page continuity.
Covers Tier 1, Tier 2, and Tier 3.
"""

import re
import pytest


# Reference regex matching the project specification:
# Splits strictly on terminators and keeps trailing closing quotes/brackets attached
CHINESE_SEG_REGEX = re.compile(r"([^。！？：.!?:]*?[。！？：.!?:][」”\"\'』〕）)]*)")
VIETNAMESE_SEG_REGEX = re.compile(r"([^.!?:]*?[.!?:][\"”’\'\)\]]*)")


# ==============================================================================
# Tier 1: Primary Terminator Splitting Behavior
# ==============================================================================

def test_chinese_terminator_ideographic_period():
    """Tier 1: Chinese full stop (。) must split sentences."""
    text = "按，三國時。王姓士名燮。"
    matches = [s.strip() for s in CHINESE_SEG_REGEX.findall(text) if s.strip()]
    assert len(matches) == 2
    assert matches[0] == "按，三國時。"
    assert matches[1] == "王姓士名燮。"
    from src.clean_chinese import segment_chinese_sentences
    assert segment_chinese_sentences(text) == matches


def test_chinese_terminator_exclamation():
    """Tier 1: Chinese exclamation mark (！) must split sentences."""
    text = "碑豈足以盡形容也哉！其後子孫蕃衍。"
    matches = [s.strip() for s in CHINESE_SEG_REGEX.findall(text) if s.strip()]
    assert len(matches) == 2
    assert matches[0] == "碑豈足以盡形容也哉！"
    assert matches[1] == "其後子孫蕃衍。"
    from src.clean_chinese import segment_chinese_sentences
    assert segment_chinese_sentences(text) == matches


def test_chinese_terminator_question_mark():
    """Tier 1: Chinese question mark (？) must split sentences."""
    text = "何待贅於碑？其德不可誣也。"
    matches = [s.strip() for s in CHINESE_SEG_REGEX.findall(text) if s.strip()]
    assert len(matches) == 2
    assert matches[0] == "何待贅於碑？"
    assert matches[1] == "其德不可誣也。"
    from src.clean_chinese import segment_chinese_sentences
    assert segment_chinese_sentences(text) == matches


def test_chinese_terminator_colon():
    """Tier 1: Chinese full-width colon (：) must split sentences (introducing dialogues or tags)."""
    text = "予應曰：王以汶陽魯國之宗。"
    matches = [s.strip() for s in CHINESE_SEG_REGEX.findall(text) if s.strip()]
    assert len(matches) == 2
    assert matches[0] == "予應曰："
    assert matches[1] == "王以汶陽魯國之宗。"
    from src.clean_chinese import segment_chinese_sentences
    assert segment_chinese_sentences(text) == matches


def test_chinese_terminator_ascii_period():
    """Tier 1: ASCII period (.) must be recognized as a valid sentence terminator."""
    text = "參見本館藏書. 原文脫漏。"
    matches = [s.strip() for s in CHINESE_SEG_REGEX.findall(text) if s.strip()]
    assert len(matches) == 2
    assert matches[0] == "參見本館藏書."
    assert matches[1] == "原文脫漏。"
    from src.clean_chinese import segment_chinese_sentences
    assert segment_chinese_sentences(text) == matches


def test_vietnamese_terminator_period():
    """Tier 1: Vietnamese period (.) must split sentences."""
    text = "Sĩ Vương là bậc hiền tài. Người người đều tôn kính."
    matches = [s.strip() for s in VIETNAMESE_SEG_REGEX.findall(text) if s.strip()]
    assert len(matches) == 2
    assert matches[0] == "Sĩ Vương là bậc hiền tài."
    assert matches[1] == "Người người đều tôn kính."
    from src.clean_vietnamese import segment_vietnamese_sentences
    assert segment_vietnamese_sentences(text) == matches


def test_vietnamese_terminator_exclamation():
    """Tier 1: Vietnamese exclamation mark (!) must split sentences."""
    text = "Nam quốc sơn hà Nam đế cư! Thiên thư đã định."
    matches = [s.strip() for s in VIETNAMESE_SEG_REGEX.findall(text) if s.strip()]
    assert len(matches) == 2
    assert matches[0] == "Nam quốc sơn hà Nam đế cư!"
    assert matches[1] == "Thiên thư đã định."
    from src.clean_vietnamese import segment_vietnamese_sentences
    assert segment_vietnamese_sentences(text) == matches


def test_vietnamese_terminator_question_mark():
    """Tier 1: Vietnamese question mark (?) must split sentences."""
    text = "Há phải đợi khắc vào bia đá sao? Lòng người đã ghi khắc."
    matches = [s.strip() for s in VIETNAMESE_SEG_REGEX.findall(text) if s.strip()]
    assert len(matches) == 2
    assert matches[0] == "Há phải đợi khắc vào bia đá sao?"
    assert matches[1] == "Lòng người đã ghi khắc."
    from src.clean_vietnamese import segment_vietnamese_sentences
    assert segment_vietnamese_sentences(text) == matches


def test_vietnamese_terminator_colon():
    """Tier 1: Vietnamese colon (:) must split sentences (introducing speech)."""
    text = "Ta bằng lòng. Văn rằng: Sĩ Vương dòng dõi Vấn Dương."
    matches = [s.strip() for s in VIETNAMESE_SEG_REGEX.findall(text) if s.strip()]
    assert len(matches) == 3
    assert matches[0] == "Ta bằng lòng."
    assert matches[1] == "Văn rằng:"
    assert matches[2] == "Sĩ Vương dòng dõi Vấn Dương."
    from src.clean_vietnamese import segment_vietnamese_sentences
    assert segment_vietnamese_sentences(text) == matches


def test_attached_quotes_preservation_chinese():
    """Tier 1: Closing quotes (」 and ”) must remain attached to the preceding Chinese sentence."""
    text = "號曰「官郎」。蠻俗今存。"
    matches = [s.strip() for s in CHINESE_SEG_REGEX.findall(text) if s.strip()]
    assert len(matches) == 2
    assert matches[0] == "號曰「官郎」。"
    assert matches[1] == "蠻俗今存。"


def test_attached_quotes_preservation_vietnamese():
    """Tier 1: Closing quotes (\", ”, ’) must remain attached to the preceding Vietnamese sentence."""
    text = 'Vua ban: “Ngươi có công lớn”. Sau đó phong thưởng.'
    matches = [s.strip() for s in VIETNAMESE_SEG_REGEX.findall(text) if s.strip()]
    assert len(matches) == 3
    assert matches[0] == "Vua ban:"
    assert matches[1] == '“Ngươi có công lớn”.'
    assert matches[2] == "Sau đó phong thưởng."


def test_no_segmentation_on_commas():
    """Tier 1: Commas (， and ,) and semicolons (； and ;) must NOT split sentences."""
    zh_text = "家資豪右，力甚驍勇，能搏虎排牛；其弟亦壯。"
    vi_text = "Nhà giàu có, sức vóc khoẻ mạnh, bắt được hổ; em cũng rất khoẻ."
    zh_matches = [s.strip() for s in CHINESE_SEG_REGEX.findall(zh_text) if s.strip()]
    vi_matches = [s.strip() for s in VIETNAMESE_SEG_REGEX.findall(vi_text) if s.strip()]
    # Text with internal commas/semicolons and one final terminator must yield exactly 1 sentence
    assert len(zh_matches) == 1
    assert zh_matches[0] == zh_text
    assert len(vi_matches) == 1
    assert vi_matches[0] == vi_text


# ==============================================================================
# Tier 2: Boundary Cases, Numbers, Protection & Corpus Verification
# ==============================================================================

def test_dialog_colon_introducer_splitting():
    """Tier 2: Dialogue introducers followed by colons must form separate sentences."""
    dialog_sample = "王問曰：何人作崇？鬼答曰：我係水神。"
    matches = [s.strip() for s in CHINESE_SEG_REGEX.findall(dialog_sample) if s.strip()]
    assert len(matches) == 4
    assert matches[0] == "王問曰："
    assert matches[1] == "何人作崇？"
    assert matches[2] == "鬼答曰："
    assert matches[3] == "我係水神。"
    from src.clean_chinese import segment_chinese_sentences
    assert segment_chinese_sentences(dialog_sample) == matches


def test_corpus_chinese_no_unsplit_internal_terminators(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: Chinese sentences in deliverable must not contain un-split internal terminators (。！？：)."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference without strict sentence segmentation.")
    unsplit_violations = []
    for idx, (zh, _) in enumerate(tsv_pairs):
        stripped = re.sub(r"[。！？：.!?:」”\"\'』〕）)]+$", "", zh.strip())
        for term in ("。", "！", "？", "："):
            if term in stripped:
                unsplit_violations.append((idx + 1, term, zh))
                if len(unsplit_violations) >= 5:
                    break
    assert not unsplit_violations, (
        f"Corpus Chinese rows contain un-split internal terminators at rows: {unsplit_violations}"
    )


def test_corpus_vietnamese_no_unsplit_internal_terminators(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: Vietnamese sentences in deliverable must not contain un-split internal terminators (.!?:)."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference without strict sentence segmentation.")
    unsplit_violations = []
    for idx, (_, vi) in enumerate(tsv_pairs):
        stripped = re.sub(r"[.!?:\"”’\'\)\]…」]+$", "", vi.strip())
        # Protect decimal numbers (e.g. 3.5)
        stripped = re.sub(r"(?<=\d)\.(?=\d)", "", stripped)
        # Protect abbreviations (e.g. A.751, GS., NXB.)
        stripped = re.sub(r"\b[A-Za-zĐđ]\.[A-Za-z0-9]+\b", "", stripped)
        for term in (".", "!", "?", ":"):
            if term in stripped:
                unsplit_violations.append((idx + 1, term, vi))
                if len(unsplit_violations) >= 5:
                    break
    assert not unsplit_violations, (
        f"Corpus Vietnamese rows contain un-split internal terminators at rows: {unsplit_violations}"
    )


def test_corpus_chinese_dialog_colons_split(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: Chinese dialogue colons (曰：, 云：, 問曰：) must split rather than retain quoted speech in same row."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    unsplit_colons = []
    for idx, (zh, _) in enumerate(tsv_pairs):
        for marker in ("曰：", "云：", "問曰：", "答曰："):
            if marker in zh:
                post_marker = zh.split(marker, 1)[1].strip(" 」”\"'』〕）)")
                if len(post_marker) > 0:
                    unsplit_colons.append((idx + 1, zh))
                    if len(unsplit_colons) >= 5:
                        break
    assert not unsplit_colons, f"Chinese dialogue colons not split into separate rows: {unsplit_colons}"


def test_corpus_vietnamese_dialog_colons_split(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: Vietnamese dialogue colons (rằng:, nói:) must split rather than retain quoted speech in same row."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    unsplit_colons = []
    for idx, (_, vi) in enumerate(tsv_pairs):
        for marker in ("rằng:", "nói:", "hỏi:", "đáp:"):
            if marker in vi.lower():
                post_marker = re.split(re.escape(marker), vi, flags=re.IGNORECASE)[1].strip(' "”’\')')
                if len(post_marker) > 0:
                    unsplit_colons.append((idx + 1, vi))
                    if len(unsplit_colons) >= 5:
                        break
    assert not unsplit_colons, f"Vietnamese dialogue colons not split into separate rows: {unsplit_colons}"


def test_corpus_exclamation_marks_split(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: Sentences with exclamation marks (！ and !) must split into individual rows."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    unsplit_exclamations = []
    for idx, (zh, vi) in enumerate(tsv_pairs):
        stripped_zh = re.sub(r"[。！？：.!?:」”\"\'』〕）)]+$", "", zh.strip())
        if "！" in stripped_zh or "!" in stripped_zh:
            unsplit_exclamations.append((idx + 1, "ZH", zh))
        stripped_vi = re.sub(r"[.!?:\"”’\'\)\]…」]+$", "", vi.strip())
        if "!" in stripped_vi or "！" in stripped_vi:
            unsplit_exclamations.append((idx + 1, "VI", vi))
        if len(unsplit_exclamations) >= 5:
            break
    assert not unsplit_exclamations, f"Exclamation marks were not split in corpus rows: {unsplit_exclamations}"


def test_no_split_in_middle_of_abbreviations():
    """Tier 2: Abbreviations with periods like A.751 should not produce orphan single-letter sentences."""
    text = "Theo bản A.751, truyện này có thêm đoạn văn."
    # With whitespace lookahead or abbreviation protection:
    clean = re.sub(r"\b([A-Z])\.(\d+)\b", r"\1_\2", text)
    matches = [s.strip() for s in VIETNAMESE_SEG_REGEX.findall(clean) if s.strip()]
    assert len(matches) == 1


def test_no_split_in_middle_of_numbers():
    """Tier 2: Decimals like 3.14 or dates should not trigger an independent sentence split."""
    text = "Trị giá 3.5 lượng vàng. Vua rất mừng."
    # Protect decimal numbers
    clean = re.sub(r"(?<=\d)\.(?=\d)", "@@DECIMAL@@", text)
    matches = [s.strip() for s in VIETNAMESE_SEG_REGEX.findall(clean) if s.strip()]
    assert len(matches) == 2
    assert "3@@DECIMAL@@5" in matches[0]


def test_nested_quotes_and_brackets_preservation():
    """Tier 2: Nested quote brackets (『 』) and tortoise brackets (〕) must not orphan."""
    text = "此即所謂『忠臣不事二君』也！夫復何言。"
    matches = [s.strip() for s in CHINESE_SEG_REGEX.findall(text) if s.strip()]
    assert len(matches) == 2
    assert matches[0] == "此即所謂『忠臣不事二君』也！"
    assert matches[1] == "夫復何言。"


def test_corpus_chinese_sentences_end_with_valid_terminator(tsv_pairs: list[tuple[str, str]]):
    """Tier 2: Every Chinese sentence in corpus should end in valid punctuation or quote."""
    valid_endings = ("。", "！", "？", "：", ".", "!", "?", ":", "」", "”", "'", "』", "〕", "）", "…")
    invalid_rows = []
    for idx, (zh, _) in enumerate(tsv_pairs):
        trimmed = zh.strip()
        if not trimmed.endswith(valid_endings):
            invalid_rows.append((idx + 1, trimmed[-10:]))
            if len(invalid_rows) >= 5:
                break
    assert not invalid_rows, f"Corpus Chinese sentences missing valid terminator at rows: {invalid_rows}"


def test_corpus_vietnamese_sentences_end_with_valid_terminator(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: Every Vietnamese sentence in corpus should end in valid punctuation or quote."""
    if is_example_mode:
        pytest.skip("example.tsv contains clause fragments ending in commas/semicolons; target corpus strictly enforces R2 terminators.")
    valid_endings = (".", "!", "?", ":", '"', "”", "'", "’", ")", "]", "…", "」")
    invalid_rows = []
    for idx, (_, vi) in enumerate(tsv_pairs):
        trimmed = vi.strip()
        if not trimmed.endswith(valid_endings):
            invalid_rows.append((idx + 1, trimmed[-10:]))
            if len(invalid_rows) >= 5:
                break
    assert not invalid_rows, f"Corpus Vietnamese sentences missing valid terminator at rows: {invalid_rows}"


def test_no_orphan_closing_quotes_at_line_start(tsv_pairs: list[tuple[str, str]]):
    """Tier 2: No sentence may begin with a closing quotation mark (」, ”, \", ’)."""
    orphan_starts = ("」", "”", "’", "』", "〕", "）", ")", "]")
    for idx, (zh, vi) in enumerate(tsv_pairs):
        trimmed_zh = zh.strip()
        trimmed_vi = vi.strip()
        assert not trimmed_zh.startswith(orphan_starts), (
            f"Row {idx + 1} Col 1 starts with orphan closing quote: {trimmed_zh[:20]}"
        )
        assert not trimmed_vi.startswith(orphan_starts), (
            f"Row {idx + 1} Col 2 starts with orphan closing quote: {trimmed_vi[:20]}"
        )


def test_no_orphan_punctuation_only_sentences(tsv_pairs: list[tuple[str, str]]):
    """Tier 2: No row may contain solely punctuation marks without alphanumeric/CJK content."""
    cjk_or_word = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf\wÀ-ỹ]|\[MASK\]")
    for idx, (zh, vi) in enumerate(tsv_pairs):
        assert cjk_or_word.search(zh), f"Row {idx + 1} Col 1 contains only punctuation: {repr(zh)}"
        assert cjk_or_word.search(vi), f"Row {idx + 1} Col 2 contains only punctuation: {repr(vi)}"


def test_consecutive_terminators_handling():
    """Tier 2: Ellipsis or consecutive punctuation (... or ?!) must not yield empty segments."""
    sample = "Trời ơi! Sao lại như vậy?! Thật khó hiểu..."
    matches = [s.strip() for s in VIETNAMESE_SEG_REGEX.findall(sample) if s.strip()]
    assert len(matches) >= 2
    for m in matches:
        assert len(m) > 0


def test_whitespace_after_terminator_stripped():
    """Tier 2: Leading whitespace in following sentences must be stripped."""
    sample = "Câu thứ nhất.     Câu thứ hai."
    matches = [s.strip() for s in VIETNAMESE_SEG_REGEX.findall(sample) if s.strip()]
    assert matches[1] == "Câu thứ hai."
    assert not matches[1].startswith(" ")


# ==============================================================================
# Tier 3: Cross-Feature Interactions & Continuity
# ==============================================================================

def test_bilingual_colon_alignment(tsv_pairs: list[tuple[str, str]]):
    """Tier 3: Sentences ending in colons (dialogue tags) should have high bilingual concordance."""
    # When Chinese ends in colon, Vietnamese typically ends in colon
    colon_pairs = [(idx + 1, zh, vi) for idx, (zh, vi) in enumerate(tsv_pairs) if zh.strip().endswith(("：", ":"))]
    if colon_pairs:
        # Check that at least some aligned Vietnamese sentences also end with colon
        vi_colon_count = sum(1 for _, _, vi in colon_pairs if vi.strip().endswith((":")))
        assert vi_colon_count > 0, "Zero Vietnamese sentences ended in colon despite Chinese colon endings."


def test_cross_page_sentence_unwrapping():
    """Tier 3: Sentences broken across page boundaries must be joined without fragmentation."""
    # Test vector from Chinese OCR P60 -> P61:
    p60_tail = "越王不之覺，親披兜鍪，拒戰"
    p61_head = "以待南帝。"
    unwrapped = p60_tail + p61_head
    matches = [s.strip() for s in CHINESE_SEG_REGEX.findall(unwrapped) if s.strip()]
    assert len(matches) == 1
    assert matches[0] == "越王不之覺，親披兜鍪，拒戰以待南帝。"
    from src.clean_chinese import segment_chinese_sentences
    assert segment_chinese_sentences(unwrapped) == ["越王不之覺，親披兜鍪，拒戰以待南帝。"]


def test_cross_page_phung_hung_unwrapping():
    """Tier 3: Test vector from Chinese OCR P57 -> P58 unwrapping."""
    p57_tail = "凡邑中有驚喜之事，先"
    p58_head = "於豪長人夜間已見異人報告。"
    unwrapped = p57_tail + p58_head
    matches = [s.strip() for s in CHINESE_SEG_REGEX.findall(unwrapped) if s.strip()]
    assert len(matches) == 1
    assert matches[0] == "凡邑中有驚喜之事，先於豪長人夜間已見異人報告。"
    from src.clean_chinese import segment_chinese_sentences
    assert segment_chinese_sentences(unwrapped) == ["凡邑中有驚喜之事，先於豪長人夜間已見異人報告。"]
