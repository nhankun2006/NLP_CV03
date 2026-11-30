"""
Unit and integration tests for src/align_corpus.py.
Covers:
- Phonetic anchor mapping and Vietnamese normalization.
- Hierarchical 38-unit partitioning.
- Dynamic programming sentence alignment (M-to-N candidate transitions).
- Zero unsplit internal terminators in merged sentences.
- CorpusAligner class and CLI invocation.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

from src.align_corpus import (
    CorpusAligner,
    align_unit_dp,
    compute_pair_score,
    get_sino_vietnamese_anchors,
    merge_vi_sentences,
    merge_zh_sentences,
    normalize_vietnamese,
    partition_thematic_units,
)


def test_normalize_vietnamese():
    raw = "Việt Điện U Linh Tập — Lý Tế Xuyên ĐÔ THỐNG"
    norm = normalize_vietnamese(raw)
    assert "viet" in norm
    assert "dien" in norm
    assert "u" in norm
    assert "linh" in norm
    assert "tap" in norm
    assert "do thong" in norm
    assert "đ" not in norm
    assert "Đ" not in norm


def test_get_sino_vietnamese_anchors():
    zh = "嘉應善感靈武大王士名燮"
    anchors = get_sino_vietnamese_anchors(zh)
    assert "gia" in anchors
    assert "ung" in anchors
    assert "thien" in anchors
    assert "cam" in anchors
    assert "linh" in anchors
    assert "vu" in anchors
    assert "dai" in anchors
    assert "vuong" in anchors
    assert "si" in anchors
    assert "nhiep" in anchors


def test_merge_zh_sentences_replaces_internal_terminator():
    sents = ["家資豪右，力甚驍勇，能搏虎排牛。", "諸夷僚皆畏其名焉。"]
    merged = merge_zh_sentences(sents)
    assert merged == "家資豪右，力甚驍勇，能搏虎排牛，諸夷僚皆畏其名焉。"
    assert "。" not in merged[:-1]


def test_merge_zh_sentences_handles_attached_quotes():
    sents = ["獻帝聞之，賜玉璽書曰：", "「交州鎮城，南帶山海。」", "王喜之。"]
    merged = merge_zh_sentences(sents)
    assert "。「" not in merged
    assert "。」" not in merged
    assert merged.endswith("王喜之。")


def test_merge_vi_sentences_replaces_internal_terminator():
    sents = ["Vương gia tư hào hữu, sức lực dũng mãnh.", "Các man liêu đều sợ phục tiếng."]
    merged = merge_vi_sentences(sents)
    assert merged == "Vương gia tư hào hữu, sức lực dũng mãnh; Các man liêu đều sợ phục tiếng."
    assert "." not in merged[:-1]


def test_partition_thematic_units_count_and_keys(chinese_ocr_path: Path, vietnamese_pdf_path: Path):
    units = partition_thematic_units(chinese_text_path=chinese_ocr_path, vietnamese_pdf_path=vietnamese_pdf_path)
    assert len(units) == 38
    for idx, u in enumerate(units):
        assert u["idx"] == idx + 1
        assert "title_zh" in u and u["title_zh"]
        assert "title_vi" in u and u["title_vi"]
        assert "zh_kw" in u and u["zh_kw"]
        assert "vi_kw" in u and u["vi_kw"]
        assert "zh_sentences" in u and len(u["zh_sentences"]) > 0
        assert "vi_sentences" in u and len(u["vi_sentences"]) > 0


def test_align_unit_dp_empty_handling():
    assert align_unit_dp([], []) == []
    assert align_unit_dp(["你好。"], []) == [("你好。", "")]
    assert align_unit_dp([], ["Xin chào."]) == [("", "Xin chào.")]


def test_align_unit_dp_candidate_transitions():
    zh = ["王姓馮名興。", "世襲唐林州邊庫夷酋長。", "家資豪右。"]
    vi = ["Vương họ Phùng tên Hưng, thế tập tù trưởng.", "Gia tư hào phú."]
    aligned = align_unit_dp(zh, vi)
    assert len(aligned) > 0
    for z, v in aligned:
        assert len(z) > 0
        assert len(v) > 0


def test_corpus_aligner_instantiation_and_alignment(chinese_ocr_path: Path, vietnamese_pdf_path: Path):
    aligner = CorpusAligner(chinese_text_path=str(chinese_ocr_path), vietnamese_pdf_path=str(vietnamese_pdf_path))
    pairs = aligner.align_corpus()
    assert len(pairs) >= 1000
    assert pairs[0][0] == "李濟川等[MASK]撰。"
    assert pairs[0][1] == "Lý Tế Xuyên và các tác giả soạn."
    for zh, vi in pairs:
        assert len(zh.strip()) > 0
        assert len(vi.strip()) > 0
        assert "\t" not in zh and "\n" not in zh
        assert "\t" not in vi and "\n" not in vi


def test_align_corpus_cli(tmp_path: Path):
    out_file = tmp_path / "cli_aligned.tsv"
    cmd = [
        sys.executable,
        "-m",
        "src.align_corpus",
        "--output",
        str(out_file),
        "--stats",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    assert out_file.exists()
    assert out_file.stat().st_size > 0
    assert "Total Aligned Sentence Pairs" in res.stderr
    assert re.search(r"Saved \d+ pairs", res.stderr)
