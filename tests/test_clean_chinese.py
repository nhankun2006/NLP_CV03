"""
tests/test_clean_chinese.py
===========================
Comprehensive unit and regression tests for Classical Chinese text processing,
lacuna masking, collation separation, and sentence segmentation.
"""

import json
import os
import subprocess
import sys
import unittest

from src.clean_chinese import (
    ChineseCleaner,
    clean_chinese_text,
    extract_collation_notes,
    find_cross_page_transitions,
    load_raw_chinese_text,
    mask_unreadable_characters,
    parse_chinese_pages,
    segment_chinese_sentences,
    strip_collation_anchors,
    unwrap_cross_page_text,
)

SOURCE_FILE = "/home/nhankuun2006/Documents/NLP/Project_CV03/VN_VietNam_HanVan_TieuThuyet_TapThanh_ChiVer_02_OCR_pages_54_to_145.txt"


class TestCleanChinese(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw_text = load_raw_chinese_text(SOURCE_FILE)
        cls.cleaner = ChineseCleaner()
        cls.results = cls.cleaner.process_text(cls.raw_text)

    def test_load_and_parse_all_92_pages(self):
        pages = parse_chinese_pages(self.raw_text)
        self.assertEqual(len(pages), 92, "Must parse exactly 92 pages")
        page_numbers = sorted(pages.keys())
        self.assertEqual(page_numbers, list(range(54, 146)), "Page numbers must run continuously from 54 to 145")
        # Check blank pages identified in survey
        self.assertEqual(pages[134].strip(), "", "Page 134 must be blank")
        self.assertEqual(pages[136].strip(), "", "Page 136 must be blank")

    def test_cross_page_transitions_count_and_unwrapping(self):
        pages = parse_chinese_pages(self.raw_text)
        transitions = find_cross_page_transitions(pages)
        self.assertEqual(len(transitions), 31, "Must detect exactly 31 cross-page mid-sentence transitions")

        # Verify specific known cross-page transitions
        trans_dict = {t[0]: t[1] for t in transitions}
        self.assertIn(57, trans_dict, "Transition P57 -> P58 must exist")
        self.assertIn(60, trans_dict, "Transition P60 -> P61 must exist")
        self.assertIn(67, trans_dict, "Transition P67 -> P68 must exist")
        self.assertIn(144, trans_dict, "Transition P144 -> P145 must exist")

        # Verify unwrapped sentences have no breaks and form complete continuous sentences
        sentences = self.results["narrative_sentences"]
        p57_sentences = [s for s in sentences if "凡邑中有驚喜之事" in s]
        self.assertTrue(len(p57_sentences) > 0)
        p57_sent = p57_sentences[0]
        self.assertTrue(p57_sent.startswith("凡邑中有驚喜之事，先於豪長人夜間已見異人報告。"))
        self.assertNotIn("\n", p57_sent)

        p60_sentences = [s for s in sentences if "越王不之覺" in s]
        self.assertTrue(len(p60_sentences) > 0)
        p60_sent = p60_sentences[0]
        self.assertTrue(p60_sent.startswith("越王不之覺，親披兜鍪，拒戰以待南帝。"))
        self.assertNotIn("\n", p60_sent)

    def test_mask_unreadable_characters_fidelity(self):
        # 1. Test glyph ◇ masking on p. 135
        p135_text = "李濟川等◇撰\n粵甸幽靈\n謝超凡◎校點"
        p135_masked = mask_unreadable_characters(p135_text)
        self.assertIn("李濟川等[MASK]撰", p135_masked)
        self.assertNotIn("◇", p135_masked)

        # 2. Test epigraphic lacuna 缺 on p. 54
        p54_snippet = "順安府嘉定縣三桱社，士王祠在焉。王初守我越，都龍編卽其地。缺後於此建陵焉，又於此立祠以祀之。"
        p54_masked = mask_unreadable_characters(p54_snippet)
        self.assertIn("都龍編卽其地。[MASK]後於此建陵焉", p54_masked)

        # 3. Test that regular occurrences of 缺 are preserved untouched
        regular_que_snippets = [
            "有久戀袵席之私情，乍缺晨昏之甘旨。",
            "知王幹當公事無缺，政令一新，更委本路節鉞。",
            "三島乃名山，而祀屬缺典，今宜致禮祭。",
            "姓氏失傳，謂何史氏多缺略也哉。",
            "今李公集錄，蓋陳朝祀典所載耳，餘皆未及，缺略頗多。",
        ]
        for snippet in regular_que_snippets:
            masked = mask_unreadable_characters(snippet)
            self.assertEqual(masked, snippet, f"Regular 缺 in '{snippet}' must NOT be masked")

        # 4. In full processed narrative sentences: exactly 5 regular 缺 and 1 masked lacuna
        sentences = self.results["narrative_sentences"]
        que_sentences = [s for s in sentences if "缺" in s]
        self.assertEqual(len(que_sentences), 5, "Exactly 5 narrative sentences must retain regular 缺")
        mask_sentences = [s for s in sentences if "[MASK]" in s]
        self.assertTrue(any("[MASK]後於此建陵焉" in s for s in mask_sentences))

    def test_separate_collation_notes(self):
        narrative, collation = extract_collation_notes(self.raw_text)
        self.assertEqual(len(collation), 21, "Must separate exactly 21 collation apparatus blocks")
        self.assertNotIn("【校勘記】", narrative, "Cleaned narrative text must contain zero collation markers")

        # Collation notes sentences count
        col_cleaner = ChineseCleaner()
        res = col_cleaner.process_text(self.raw_text)
        self.assertEqual(res["collation_blocks_count"], 21)
        self.assertEqual(res["collation_sentences_count"], 95)
        self.assertEqual(res["narrative_sentences_count"], 1544)
        self.assertEqual(res["all_sentences_count"], 1639)

    def test_strip_collation_anchors(self):
        anchors_sample = "王治贏𨻻〔七〕。其先魯國汶陽人〔一〕，值莽亂，避地於此〔二〕。"
        stripped = strip_collation_anchors(anchors_sample)
        self.assertEqual(stripped, "王治贏𨻻。其先魯國汶陽人，值莽亂，避地於此。")

        # Verify no bracketed collation anchors remain in narrative sentences
        for s in self.results["narrative_sentences"]:
            self.assertNotRegex(s, r"〔[一二三四五六七八九〇]+〕")

    def test_strict_sentence_segmentation_terminators(self):
        sentences = self.results["narrative_sentences"]
        self.assertGreater(len(sentences), 1500)

        # Check closing quotes stay attached to preceding sentence
        quoted_speech = '予應曰：「王以汶陽魯國之宗，爲我越文獻之祖。」'
        segs = segment_chinese_sentences(quoted_speech)
        self.assertEqual(len(segs), 2)
        self.assertEqual(segs[0], '予應曰：')
        self.assertEqual(segs[1], '「王以汶陽魯國之宗，爲我越文獻之祖。」')

        # Check that no sentences contain internal newlines or tabs
        for s in sentences:
            self.assertNotIn("\n", s, f"Sentence contains newline: {repr(s)}")
            self.assertNotIn("\t", s, f"Sentence contains tab: {repr(s)}")
            self.assertTrue(len(s.strip()) > 0, "Sentence must not be empty")
            # Sentence must end in a recognized terminator or closing quote/bracket
            self.assertIn(s[-1], "。！？：.!?:」”』〕）)", f"Sentence has invalid ending: {repr(s[-5:])}")

    def test_cli_execution(self):
        cmd = [sys.executable, "src/clean_chinese.py", "--stats"]
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.assertEqual(p.returncode, 0)
        self.assertIn("Total Pages Parsed: 92", p.stderr)
        self.assertIn("Cross-Page Sentence Breaks Unwrapped: 31", p.stderr)
        self.assertIn("Narrative Sentences: 1544", p.stderr)


if __name__ == "__main__":
    unittest.main()
