"""
tests/test_clean_vietnamese.py
==============================
Comprehensive unit and regression tests for Vietnamese translation extraction from PDF,
running header/footer cleansing, bottom footnote removal, in-text call stripping,
and strict sentence segmentation.
"""

import json
import os
import subprocess
import sys
import unittest

from src.clean_vietnamese import (
    FOOTER_URL,
    RUNNING_HEADER,
    VietnameseCleaner,
    clean_intext_footnote_calls,
    clean_single_page,
    extract_raw_pages_from_pdf,
    segment_vietnamese_sentences,
    separate_bottom_footnotes,
    strip_headers_and_footers,
)

PDF_FILE = "/home/nhankuun2006/Documents/NLP/Project_CV03/viet-dien-u-linh-tap-ly-te-xuyen.pdf"


class TestCleanVietnamese(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cleaner = VietnameseCleaner(start_page=19, end_page=110)
        cls.results = cls.cleaner.process_pdf(PDF_FILE)

    def test_pdf_extraction_page_range(self):
        raw_pages = self.results["raw_pages"]
        # PDF has 109 physical pages, with footer numbering through Page 110
        self.assertEqual(len(raw_pages), 91, "Pages 19 through 110 should yield 91 pages")
        page_nums = sorted(raw_pages.keys())
        self.assertEqual(page_nums[0], 19, "First extracted page must be 19")
        self.assertEqual(page_nums[-1], 109, "Last extracted page must be 109")

        # Verify front matter (pp. 1-18) is excluded:
        # Check that translator Lê Hữu Mục's introduction date is not in extracted text
        full_raw = "\n".join(raw_pages.values())
        self.assertNotIn("Huế, ngày 24-11-1959", full_raw)
        self.assertNotIn("DẪN NHẬP", full_raw)

    def test_header_and_footer_stripping(self):
        cleaned_pages = self.results["cleaned_pages"]
        for p_num, content in cleaned_pages.items():
            self.assertNotIn(RUNNING_HEADER, content, f"Header found on page {p_num}")
            self.assertNotIn(FOOTER_URL, content, f"Footer URL found on page {p_num}")
            self.assertNotRegex(content, r"^\s*Page \d+\s*$", f"Footer page number found on page {p_num}")

    def test_bottom_footnote_separation(self):
        fn_count = self.results["footnotes_removed_count"]
        fn_numbers = self.results["footnote_numbers"]
        self.assertEqual(fn_count, 110, "Must detect and strip exactly 110 bottom footnotes")
        self.assertEqual(min(fn_numbers), 36, "First footnote must be 36 (p. 19)")
        self.assertEqual(max(fn_numbers), 145, "Last footnote must be 145 (p. 83)")

        # Verify footnote text is absent from cleaned body
        body = self.results["combined_body"]
        self.assertNotIn("Quảng Tín là một trong mười huyện của quận Thương Ngô", body)
        self.assertNotIn("Thái Thú điều khiển một quận, chia quyền với một Thứ Sử", body)
        self.assertNotIn("Maurice Durand đã dịch ra Pháp văn", body)

    def test_intext_footnote_cleaning_and_number_preservation(self):
        # 1. Test specific attached in-text footnote calls
        sample_text = (
            "phòng bị hầu khỏi hậu hoạn.142 Vua tỉnh dậy cũng chưa lấy làm tin.\n"
            "mảy lông sợi tóc chẳng sai.135 Niên hiệu Trùng Hưng năm đầu\n"
            "tuy Đậu Dung 48 giữ Hà Tây\n"
            "Vương mất, thọ chín mươi tuổi, ở châu 48 năm."
        )
        cleaned = clean_intext_footnote_calls(sample_text, [48, 135, 142])
        self.assertIn("hậu hoạn. Vua tỉnh dậy", cleaned)
        self.assertIn("chẳng sai. Niên hiệu", cleaned)
        self.assertIn("tuy Đậu Dung giữ Hà Tây", cleaned)
        self.assertIn("ở châu 48 năm", cleaned, "'48 năm' must be preserved as genuine quantity")

        # 2. Check full body: verify genuine numbers preserved
        body = self.results["combined_body"]
        self.assertIn("ở châu 48 năm", body)
        self.assertIn("1706", body)
        self.assertIn("1779", body)
        self.assertIn("1691", body)

        # 3. Check footnote call numbers are stripped
        self.assertNotIn("hoạn.142", body)
        self.assertNotIn("sai.135", body)
        self.assertNotIn("Đậu Dung 48", body)

    def test_strict_sentence_segmentation_terminators(self):
        sentences = self.results["sentences"]
        self.assertEqual(len(sentences), 1361, "Must segment into exactly 1,361 Vietnamese sentences")

        # Check dialogue colon and attached quotation marks
        dialogue_sample = 'Lời chiếu rằng: “Giao Châu ở về tuyệt thực, nhã hóa thấm xa.”'
        segs = segment_vietnamese_sentences(dialogue_sample)
        self.assertEqual(len(segs), 2)
        self.assertEqual(segs[0], 'Lời chiếu rằng:')
        self.assertEqual(segs[1], '“Giao Châu ở về tuyệt thực, nhã hóa thấm xa.”')

        # Check sentence integrity: no newlines, no tabs, non-empty, proper terminators
        for s in sentences:
            self.assertNotIn("\n", s, f"Sentence contains newline: {repr(s)}")
            self.assertNotIn("\t", s, f"Sentence contains tab: {repr(s)}")
            self.assertTrue(len(s.strip()) > 0, "Sentence must not be empty")
            # Must end with terminator or quote/bracket attached to terminator
            last_char = s[-1]
            self.assertIn(last_char, ".!?:\"”’')]", f"Sentence has invalid ending: {repr(s[-5:])}")

    def test_cli_execution(self):
        cmd = [sys.executable, "src/clean_vietnamese.py", "--stats"]
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.assertEqual(p.returncode, 0)
        self.assertIn("Pages Extracted: 91", p.stderr)
        self.assertIn("Footnotes Removed: 110", p.stderr)
        self.assertIn("Vietnamese Sentences Segmented: 1361", p.stderr)


if __name__ == "__main__":
    unittest.main()
