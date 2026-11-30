"""
Tests for 38 Thematic Units Story Coverage and Scholarly Noise/Footnote Filtering.
Validates presence of all 38 units (Stories 1-35, Steles, and Postface),
and complete absence of modern noise (Dẫn Nhập pp.1-18, 【校勘記】, 〔一〕..〔二六〕,
running headers, footers, and in-text footnote numbers).
Covers Tier 1, Tier 2, Tier 3, and Tier 4.
"""

import re
import pytest


# ==============================================================================
# Tier 1: Core Story Presence & Scholarly Noise Filtering
# ==============================================================================

def test_absence_of_dan_nhap_scholarly_introduction(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 1: Modern academic introduction (Dẫn Nhập pp. 1-18 by Lê Hữu Mục 1959) must be excluded."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    vi_corpus = " ".join(vi for _, vi in tsv_pairs).lower()
    assert "dẫn nhập" not in vi_corpus, "Found 'Dẫn Nhập' scholarly introduction in Vietnamese corpus."
    assert "lê hữu mục" not in vi_corpus, "Found modern translator name 'Lê Hữu Mục' in corpus."
    assert "huế, ngày 24-11-1959" not in vi_corpus, "Found Dẫn Nhập signature date in corpus."


def test_absence_of_chinese_collation_notes(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 1: Modern collation notes (【校勘記】) must be filtered from Chinese data rows."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    collation_rows = []
    for idx, (zh, _) in enumerate(tsv_pairs):
        if "【校勘記】" in zh or "校勘記" in zh:
            collation_rows.append((idx + 1, zh))
    assert not collation_rows, f"Found collation notes in Chinese column at rows: {collation_rows}"


def test_absence_of_collation_footnote_anchors(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 1: Chinese collation anchor tags (〔一〕 to 〔二六〕) must be stripped."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    anchor_pattern = re.compile(r"〔[一二三四五六七八九十百]+〕")
    anchors_found = []
    for idx, (zh, _) in enumerate(tsv_pairs):
        if anchor_pattern.search(zh):
            anchors_found.append((idx + 1, zh[:30]))
            if len(anchors_found) >= 5:
                break
    assert not anchors_found, f"Found unstripped Chinese footnote anchors at rows: {anchors_found}"


def test_absence_of_vietnamese_page_running_headers(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 1: Vietnamese PDF running header 'Việt Điện U Linh Tập – Lý Tế Xuyên' must be stripped."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    for idx, (_, vi) in enumerate(tsv_pairs):
        assert "Việt Điện U Linh Tập – Lý Tế Xuyên" not in vi, (
            f"Row {idx + 1} Col 2 contains unstripped page header."
        )


def test_absence_of_vietnamese_page_running_footers(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 1: Vietnamese PDF running footer 'http://www.lichsuvietnam.info' and 'Page N' must be stripped."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    footer_pattern = re.compile(r"lichsuvietnam\.info|Page \d+", re.IGNORECASE)
    for idx, (_, vi) in enumerate(tsv_pairs):
        assert not footer_pattern.search(vi), f"Row {idx + 1} Col 2 contains unstripped footer: {vi}"


def test_story_coverage_si_vuong_present(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 1: Story 1 (Sĩ Vương / Sĩ Nhiếp) narrative must be present in the parallel corpus."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    zh_corpus = " ".join(zh for zh, _ in tsv_pairs)
    vi_corpus = " ".join(vi for _, vi in tsv_pairs).lower()
    assert "士名燮" in zh_corpus or "嘉應善感" in zh_corpus
    assert "sĩ nhiếp" in vi_corpus or "sĩ vương" in vi_corpus


def test_story_coverage_bo_cai_dai_vuong_present(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 1: Story 2 (Bố Cái Đại Vương - Phùng Hưng) must be present."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    zh_corpus = " ".join(zh for zh, _ in tsv_pairs)
    vi_corpus = " ".join(vi for _, vi in tsv_pairs).lower()
    assert "馮興" in zh_corpus or "布蓋大王" in zh_corpus
    assert "phùng hưng" in vi_corpus or "bố cái" in vi_corpus


def test_story_coverage_trieu_viet_vuong_present(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 1: Story 3 (Triệu Việt Vương, Lý Nam Đế) must be present."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    zh_corpus = " ".join(zh for zh, _ in tsv_pairs)
    vi_corpus = " ".join(vi for _, vi in tsv_pairs).lower()
    assert "趙越王" in zh_corpus or "趙光復" in zh_corpus
    assert "triệu việt vương" in vi_corpus or "triệu quang phục" in vi_corpus


def test_story_coverage_nhi_trung_phu_nhan_present(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 1: Story 5 (Nhị Trưng Phu Nhân - Hai Bà Trưng) must be present."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    zh_corpus = " ".join(zh for zh, _ in tsv_pairs)
    vi_corpus = " ".join(vi for _, vi in tsv_pairs).lower()
    assert "二徵夫人" in zh_corpus or "徵側" in zh_corpus
    assert "trưng trắc" in vi_corpus or "nhị trưng" in vi_corpus


def test_story_coverage_ly_thuong_kiet_present(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 1: Story 9 (Thái Úy Lý Thường Kiệt) must be present."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    zh_corpus = " ".join(zh for zh, _ in tsv_pairs)
    vi_corpus = " ".join(vi for _, vi in tsv_pairs).lower()
    assert "李常傑" in zh_corpus
    assert "lý thường kiệt" in vi_corpus


# ==============================================================================
# Tier 2: Boundary Cleansing & Detailed Thematic Units
# ==============================================================================

def test_absence_of_in_text_footnote_callout_numbers(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: In-text footnote superscript numbers (36 to 145) must be stripped from Vietnamese."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    # Footnote numbers attached directly to words or punctuation like 'hoạn.142' or 'Quảng Tín 36'
    callout_pattern = re.compile(r"[a-zà-ỹ]\.(?:3[6-9]|[4-9]\d|1[0-4]\d)\b")
    for idx, (_, vi) in enumerate(tsv_pairs):
        assert not callout_pattern.search(vi), f"Row {idx + 1} Col 2 has attached footnote number: {vi}"


def test_absence_of_page_boundary_markers(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: Page boundary markers (========== PAGE N ==========) must be completely stripped."""
    for idx, (zh, vi) in enumerate(tsv_pairs):
        assert "==========" not in zh and "PAGE" not in zh, f"Row {idx + 1} Col 1 has page marker: {zh}"
        assert "==========" not in vi, f"Row {idx + 1} Col 2 has page marker: {vi}"


def test_stele_1706_nguyen_hau_present(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: Sĩ Vương 1706 Stele inscription by Nguyễn Hầu must be present."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    zh_corpus = " ".join(zh for zh, _ in tsv_pairs)
    vi_corpus = " ".join(vi for _, vi in tsv_pairs).lower()
    assert "阮侯" in zh_corpus or "皇圖鞏固" in zh_corpus
    assert "nguyễn hầu" in vi_corpus or "hoàng đồ bền vững" in vi_corpus


def test_stele_1779_nguyen_dinh_gian_present(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: Sĩ Vương 1779 Stele inscription by Nguyễn Đình Giản must be present."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    zh_corpus = " ".join(zh for zh, _ in tsv_pairs)
    vi_corpus = " ".join(vi for _, vi in tsv_pairs).lower()
    assert "阮廷簡" in zh_corpus or "汶陽魯國" in zh_corpus
    assert "nguyễn đình giản" in vi_corpus or "vấn dương" in vi_corpus


def test_story_coverage_phu_dong_thien_vuong_present(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: Phù Đổng Thiên Vương (Xung Thiên Dũng Liệt) story must be present."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    zh_corpus = " ".join(zh for zh, _ in tsv_pairs)
    vi_corpus = " ".join(vi for _, vi in tsv_pairs).lower()
    assert "扶董" in zh_corpus or "衝天勇烈" in zh_corpus
    assert "phù đổng" in vi_corpus or "xung thiên" in vi_corpus


def test_story_coverage_tan_vien_son_thanh_present(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: Tản Viên Sơn Thánh (Sơn Tinh) story must be present."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    zh_corpus = " ".join(zh for zh, _ in tsv_pairs)
    vi_corpus = " ".join(vi for _, vi in tsv_pairs).lower()
    assert "傘圓" in zh_corpus or "佑聖匡國" in zh_corpus
    assert "tản viên" in vi_corpus or "sơn tinh" in vi_corpus


def test_story_coverage_tran_hung_dao_present(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: Trần Hưng Đạo story (Phụ lục) must be present."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    zh_corpus = " ".join(zh for zh, _ in tsv_pairs)
    vi_corpus = " ".join(vi for _, vi in tsv_pairs).lower()
    assert "陳朝興道大王" in zh_corpus or "國峻" in zh_corpus
    assert "trần triều hưng đạo" in vi_corpus or "hưng đạo" in vi_corpus


def test_story_coverage_tu_dao_hanh_present(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: Từ Đạo Hạnh story (Phụ lục) must be present."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    zh_corpus = " ".join(zh for zh, _ in tsv_pairs)
    vi_corpus = " ".join(vi for _, vi in tsv_pairs).lower()
    assert "徐道行" in zh_corpus
    assert "từ đạo hạnh" in vi_corpus


def test_postface_ngo_giap_dau_present(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 2: 1919 Postface by Ngô Giáp Đậu (Trùng Bổ Bạt) must be present."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    zh_corpus = " ".join(zh for zh, _ in tsv_pairs)
    vi_corpus = " ".join(vi for _, vi in tsv_pairs).lower()
    assert "吳甲豆" in zh_corpus or "三清觀道人" in zh_corpus
    assert "ngô giáp đậu" in vi_corpus or "tam thanh quán" in vi_corpus


def test_all_38_thematic_units_comprehensive_check(
    tsv_pairs: list[tuple[str, str]], thematic_38_units: list[dict[str, any]], is_example_mode: bool
):
    """Tier 2: All 38 thematic units must have detectable keyword footprint, bilingual correspondence, and at least 3 narrative pairs in corpus."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")

    missing_units = []
    misaligned_units = []
    empty_narrative_units = []

    # Map header positions for all 38 thematic units
    headers = {}
    for unit in thematic_38_units:
        prefix = unit["title_zh"][:4]
        for idx, (zh, _) in enumerate(tsv_pairs):
            if zh.startswith(prefix) or unit["title_zh"] in zh:
                headers[unit["idx"]] = idx
                break

    for unit in thematic_38_units:
        idx = unit["idx"]
        zh_kw = unit["zh_kw"]
        vi_kw = unit["vi_kw"].lower()
        zh_rows = [r + 1 for r, (zh, _) in enumerate(tsv_pairs) if zh_kw in zh]
        vi_rows = [r + 1 for r, (_, vi) in enumerate(tsv_pairs) if vi_kw in vi.lower()]
        if not zh_rows or not vi_rows:
            missing_units.append((idx, unit["title_zh"], bool(zh_rows), bool(vi_rows)))
        else:
            min_dist = min(abs(z - v) for z in zh_rows for v in vi_rows)
            if min_dist > 15:
                misaligned_units.append((idx, unit["title_zh"], min_dist, zh_rows[:2], vi_rows[:2]))

        # Assert every unit contains at least 3 narrative sentence pairs between section boundaries
        h_start = headers.get(idx)
        h_end = headers.get(idx + 1, len(tsv_pairs)) if idx < 38 else len(tsv_pairs)
        narrative_count = h_end - h_start - 1 if (h_start is not None and h_end is not None) else 0
        if narrative_count < 3:
            empty_narrative_units.append((idx, unit["title_zh"], narrative_count))

    assert not missing_units, f"Missing thematic units in corpus: {missing_units}"
    assert not misaligned_units, f"Thematic units with bilingual alignment divergence: {misaligned_units}"
    assert not empty_narrative_units, (
        f"Thematic units with fewer than 3 narrative pairs between unit boundaries: {empty_narrative_units}"
    )


# Parameterized individual unit tests (38 tests)
@pytest.mark.parametrize("unit_idx", range(1, 39))
def test_individual_thematic_unit_presence(
    unit_idx: int, tsv_pairs: list[tuple[str, str]], thematic_38_units: list[dict[str, any]], is_example_mode: bool
):
    """Tier 2: Verify presence, bilingual correspondence, and at least 3 narrative pairs of each individual thematic unit 1 through 38."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    unit = next(u for u in thematic_38_units if u["idx"] == unit_idx)
    zh_kw = unit["zh_kw"]
    vi_kw = unit["vi_kw"].lower()

    zh_rows = [idx + 1 for idx, (zh, _) in enumerate(tsv_pairs) if zh_kw in zh]
    vi_rows = [idx + 1 for idx, (_, vi) in enumerate(tsv_pairs) if vi_kw in vi.lower()]

    assert zh_rows, f"Unit {unit_idx} ('{unit['title_zh']}') Chinese keyword '{zh_kw}' not found in any row."
    assert vi_rows, f"Unit {unit_idx} ('{unit['title_vi']}') Vietnamese keyword '{unit['vi_kw']}' not found in any row."

    min_dist = min(abs(z - v) for z in zh_rows for v in vi_rows)
    assert min_dist <= 15, (
        f"Unit {unit_idx} ('{unit['title_zh']}') bilingual alignment divergence: "
        f"Chinese keyword '{zh_kw}' at rows {zh_rows[:3]}, "
        f"Vietnamese keyword '{unit['vi_kw']}' at rows {vi_rows[:3]} (min distance: {min_dist} rows)."
    )

    # Narrative pairs existence assertion (N_k >= 3)
    prefix = unit["title_zh"][:4]
    header_idx = next(
        (i for i, (zh, _) in enumerate(tsv_pairs) if zh.startswith(prefix) or unit["title_zh"] in zh),
        None,
    )
    assert header_idx is not None, f"Unit {unit_idx} section header not found in corpus."

    if unit_idx < 38:
        next_unit = next(u for u in thematic_38_units if u["idx"] == unit_idx + 1)
        next_prefix = next_unit["title_zh"][:4]
        next_header_idx = next(
            (i for i, (zh, _) in enumerate(tsv_pairs) if zh.startswith(next_prefix) or next_unit["title_zh"] in zh),
            len(tsv_pairs),
        )
    else:
        next_header_idx = len(tsv_pairs)

    narrative_count = next_header_idx - header_idx - 1
    assert narrative_count >= 3, (
        f"Unit {unit_idx} ('{unit['title_zh']}') has only {narrative_count} narrative sentence pairs "
        f"between headers (expected >= 3)."
    )


def test_bilingual_row_level_correspondence_anchors(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 3: Core story anchor titles must align directly within adjacent rows (distance <= 3)."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    anchors = [
        ("士名燮", "sĩ"),
        ("布蓋大王", "bố cái"),
        ("二徵夫人", "trưng"),
        ("趙越王", "triệu"),
        ("李常傑", "lý thường kiệt"),
        ("徐道行", "từ đạo hạnh"),
    ]
    for zh_anchor, vi_anchor in anchors:
        zh_rows = [idx + 1 for idx, (zh, _) in enumerate(tsv_pairs) if zh_anchor in zh]
        vi_rows = [idx + 1 for idx, (_, vi) in enumerate(tsv_pairs) if vi_anchor in vi.lower()]
        assert zh_rows, f"Chinese anchor '{zh_anchor}' not found."
        assert vi_rows, f"Vietnamese anchor '{vi_anchor}' not found."
        min_dist = min(abs(z - v) for z in zh_rows for v in vi_rows)
        assert min_dist <= 3, (
            f"Anchor '{zh_anchor}' / '{vi_anchor}' not aligned in same/adjacent row: "
            f"ZH rows={zh_rows[:2]}, VI rows={vi_rows[:2]}, distance={min_dist}"
        )


# ==============================================================================
# Tier 3: Chronological Order & Cross-Lingual Alignment Consistency
# ==============================================================================

def test_story_chronological_ordering(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 3: Major story milestones must appear in forward chronological/document order."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    milestones = [
        ("布蓋大王", "Bố Cái Đại Vương"),
        ("趙越王", "Triệu Việt Vương"),
        ("二徵夫人", "Nhị Trưng"),
        ("李常傑", "Lý Thường Kiệt"),
        ("扶董", "Phù Đổng"),
        ("傘圓", "Tản Viên"),
        ("陳朝興道大王", "Hưng Đạo"),
        ("吳甲豆", "Ngô Giáp Đậu"),
    ]
    zh_corpus = [zh for zh, _ in tsv_pairs]
    indices = []
    for zh_kw, _ in milestones:
        pos = next((i for i, zh in enumerate(zh_corpus) if zh_kw in zh), None)
        if pos is not None:
            indices.append((zh_kw, pos))

    for i in range(len(indices) - 1):
        assert indices[i][1] < indices[i + 1][1], (
            f"Ordering violation: '{indices[i][0]}' (idx {indices[i][1]}) "
            f"appears after '{indices[i+1][0]}' (idx {indices[i+1][1]})"
        )


def test_si_vuong_unit_merge_integrity(tsv_pairs: list[tuple[str, str]], is_example_mode: bool):
    """Tier 3: Sĩ Vương narrative (pp. 144-145) and Steles (pp. 54-55) must both exist in corpus."""
    if is_example_mode:
        pytest.skip("example.tsv is format reference.")
    zh_corpus = " ".join(zh for zh, _ in tsv_pairs)
    # Check both the narrative and the stele
    has_narrative = "士名燮" in zh_corpus
    has_stele = "士王祠" in zh_corpus or "皇圖鞏固" in zh_corpus or "汶陽魯國" in zh_corpus
    assert has_narrative, "Sĩ Vương core narrative missing from corpus."
    assert has_stele, "Sĩ Vương stele inscriptions missing from corpus."
